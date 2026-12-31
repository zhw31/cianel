"""Release verification, Typst Universe sync/export, and PyPI artifact checks for cianel.

Subcommands:
    sync-typst
        Copy bundled @cianel/core and @cianel/compat sources into typst-package/src/
        and regenerate typst-package/thumbnail.png from the standalone template.
    check [--tag TAG] [--skip-build | --dist-dir DIR]
        Verify version lockstep, Typst Universe package rules (mirroring
        typst/package-check), clean PDF and HTML compilation, and PyPI wheel/sdist
        contents.
    export-universe <dest_dir> [--bundle-tar <tar_path>]
        Run version and Typst Universe checks, then copy the exact submission tree
        into <dest_dir>/packages/preview/cianel/<ver>/ (and optionally tar.gz it).
    stage-local-preview
        Copy the exact submission tree into the OS Typst preview cache so
        `typst init @preview/cianel:<ver>` can be tested locally.

This script intentionally uses only the Python standard library so it can run in
minimal CI environments before project dependencies are installed.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TYPST_PACKAGE_DIR = "typst-package"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MIN_THUMBNAIL_LONG_EDGE = 1080
MAX_THUMBNAIL_BYTES = 3 * 1024 * 1024
MAX_SDIST_BYTES = 350_000

# Official category allowlist enforced by typst/package-check.
ALLOWED_CATEGORIES = frozenset(
    {
        "components",
        "visualization",
        "model",
        "layout",
        "text",
        "languages",
        "scripting",
        "integration",
        "utility",
        "book",
        "report",
        "paper",
        "thesis",
        "poster",
        "presentation",
        "cv",
        "office",
        "flyer",
    }
)

REQUIRED_PACKAGE_KEYS = (
    "name",
    "version",
    "entrypoint",
    "authors",
    "license",
    "description",
    "categories",
    "compiler",
)
REQUIRED_TEMPLATE_KEYS = ("path", "entrypoint", "thumbnail")

# Exact whitelist of files/directories submitted to packages/preview/cianel/<ver>/.
SUBMISSION_ITEMS = (
    "typst.toml",
    "lib.typ",
    "LICENSE",
    "README.md",
    "thumbnail.png",
    "src",
    "template",
)

_INIT_VERSION_RE = re.compile(r'(?m)^__version__\s*=\s*["\']([^"\']+)["\']\s*$')
_FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\r\n]*`")
_MARKDOWN_LINK_RE = re.compile(r"\]\(([^)\r\n]+)\)")
_TYPST_LINE_COMMENT_RE = re.compile(r"(?m)//[^\n]*")
_TYPST_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_TYPST_IMPORT_RE = re.compile(r'(?m)(?:^\s*|[;{#])\s*(?:import|include)\s+"([^"]*)"')


@dataclass(frozen=True)
class CheckResult:
    """Outcome of a single named release verification check."""

    name: str
    ok: bool
    detail: str = ""


def read_toml(path: Path) -> dict[str, Any]:
    """Parse a TOML file using stdlib tomllib."""
    with path.open("rb") as fh:
        return tomllib.load(fh)


def read_project_version(repo_root: Path = REPO_ROOT) -> str:
    """Read the canonical release version from pyproject.toml."""
    data = read_toml(repo_root / "pyproject.toml")
    version = data.get("project", {}).get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("pyproject.toml is missing a non-empty [project].version")
    return version.strip()


def read_init_version(repo_root: Path = REPO_ROOT) -> str:
    """Extract __version__ from src/cianel/__init__.py."""
    init_path = repo_root / "src" / "cianel" / "__init__.py"
    text = init_path.read_text(encoding="utf-8")
    match = _INIT_VERSION_RE.search(text)
    if match is None:
        raise ValueError(f"Could not find __version__ assignment in {init_path}")
    return match.group(1).strip()


def get_png_size(data_or_path: bytes | Path) -> tuple[int, int, int]:
    """Validate PNG signature and IHDR header; return (width, height, byte_len).

    Reading the IHDR header directly avoids pulling in Pillow for a CI check.
    """
    data = data_or_path.read_bytes() if isinstance(data_or_path, Path) else data_or_path
    if len(data) < 24 or data[:8] != PNG_SIGNATURE:
        raise ValueError("Invalid PNG: missing or truncated PNG signature")
    if data[12:16] != b"IHDR":
        raise ValueError("Invalid PNG: first chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid PNG dimensions: {width}x{height}")
    return width, height, len(data)


def validate_thumbnail(path: Path) -> tuple[int, int, int]:
    """Verify thumbnail.png exists, is a valid PNG, meets 1080px minimum, and fits 3 MiB."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing thumbnail file: {path}")
    width, height, size_bytes = get_png_size(path)
    if max(width, height) < MIN_THUMBNAIL_LONG_EDGE:
        raise ValueError(
            f"Thumbnail resolution {width}x{height} is below the {MIN_THUMBNAIL_LONG_EDGE}px long-edge minimum"
        )
    if size_bytes > MAX_THUMBNAIL_BYTES:
        raise ValueError(
            f"Thumbnail size {size_bytes} bytes exceeds Typst Universe limit of {MAX_THUMBNAIL_BYTES} bytes"
        )
    return width, height, size_bytes


def _strip_markdown_code(text: str) -> str:
    """Remove fenced and inline code spans before scanning Markdown links."""
    stripped = _FENCED_CODE_RE.sub("", text)
    return _INLINE_CODE_RE.sub("", stripped)


def _strip_typst_code_and_comments(text: str) -> str:
    """Remove fenced code blocks and comments before scanning Typst imports."""
    stripped = _FENCED_CODE_RE.sub("", text)
    stripped = _TYPST_BLOCK_COMMENT_RE.sub("", stripped)
    return _TYPST_LINE_COMMENT_RE.sub("", stripped)


def _normalize_relative_link(raw_target: str) -> str | None:
    """Return a clean relative path target, or None for external/anchor-only links."""
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        target = target[1 : target.index(">")].strip()
    else:
        # Drop optional Markdown link title after whitespace (e.g. `path.md "title"`).
        target = target.split(None, 1)[0] if target else ""
    if not target or target.startswith(("#", "http://", "https://", "mailto:")):
        return None
    target = target.split("#", 1)[0].split("?", 1)[0]
    return target or None


def _copy_submission_items(
    src_pkg_dir: Path,
    dest_dir: Path,
    *,
    include_thumbnail: bool = True,
    require_all: bool = True,
) -> None:
    """Replace dest_dir with the exact Typst Universe submission tree."""
    items = [item for item in SUBMISSION_ITEMS if include_thumbnail or item != "thumbnail.png"]
    if require_all:
        missing = [item for item in items if not (src_pkg_dir / item).exists()]
        if missing:
            raise FileNotFoundError(
                f"Missing required Typst package submission item(s) in {src_pkg_dir}: {', '.join(missing)}"
            )

    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    for item in items:
        src = src_pkg_dir / item
        if not src.exists():
            continue
        dst = dest_dir / item
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)


def stage_preview_package(
    pkg_dir: Path,
    cache_root: Path,
    version: str,
    *,
    include_thumbnail: bool = True,
    require_all: bool = False,
) -> Path:
    """Stage typst-package/ into <cache_root>/preview/cianel/<version>/ for isolated compilation."""
    staged = cache_root / "preview" / "cianel" / version
    _copy_submission_items(pkg_dir, staged, include_thumbnail=include_thumbnail, require_all=require_all)
    return staged


def _check_toml_version(
    check_name: str,
    path: Path,
    expected: str,
    *,
    table: str | None = None,
) -> CheckResult:
    """Verify a TOML file exists and its version field matches expected."""
    if not path.is_file():
        return CheckResult(check_name, False, f"missing file: {path}")
    try:
        data = read_toml(path)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return CheckResult(check_name, False, str(exc))
    actual = data.get(table, {}).get("version") if table else data.get("version")
    ok = actual == expected
    return CheckResult(check_name, ok, str(actual) if ok else f"expected {expected}, got {actual!r}")


def _check_file_contains(check_name: str, path: Path, needle: str) -> CheckResult:
    """Verify a text file exists and contains the required substring."""
    if not path.is_file():
        return CheckResult(check_name, False, f"missing file: {path}")
    ok = needle in path.read_text(encoding="utf-8")
    return CheckResult(check_name, ok, f"contains {needle!r}" if ok else f"missing {needle!r} in {path.name}")


def _check_no_thumbnail_ref(check_name: str, path: Path) -> CheckResult:
    """Verify a text file exists and does not reference thumbnail.png."""
    if not path.is_file():
        return CheckResult(check_name, False, f"missing file: {path}")
    has_ref = "thumbnail.png" in path.read_text(encoding="utf-8").lower()
    return CheckResult(check_name, not has_ref, "clean" if not has_ref else f"{path.name} references thumbnail.png")


def _normalize_tarinfo(tarinfo: tarfile.TarInfo) -> tarfile.TarInfo:
    """Normalize POSIX permissions and ownership for deterministic tar archives."""
    tarinfo.mode = 0o755 if tarinfo.isdir() else 0o644
    tarinfo.uid = 0
    tarinfo.gid = 0
    tarinfo.uname = ""
    tarinfo.gname = ""
    return tarinfo


def check_version_lockstep(repo_root: Path = REPO_ROOT, *, tag: str | None = None) -> list[CheckResult]:
    """Verify every package manifest, source constant, changelog, and doc references the same version."""
    results: list[CheckResult] = []
    try:
        version = read_project_version(repo_root)
        results.append(CheckResult("version.pyproject", True, version))
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        results.append(CheckResult("version.pyproject", False, str(exc)))
        return results

    try:
        init_ver = read_init_version(repo_root)
        ok = init_ver == version
        results.append(
            CheckResult(
                "version.cianel_init",
                ok,
                init_ver if ok else f"expected {version}, got {init_ver}",
            )
        )
    except (OSError, ValueError) as exc:
        results.append(CheckResult("version.cianel_init", False, str(exc)))

    toml_targets = (
        (
            "version.bundled_core",
            repo_root / "src" / "cianel" / "typst_pkgs" / "cianel" / "core" / version / "typst.toml",
            "package",
        ),
        (
            "version.bundled_compat",
            repo_root / "src" / "cianel" / "typst_pkgs" / "cianel" / "compat" / version / "typst.toml",
            "package",
        ),
        ("version.typst_package", repo_root / TYPST_PACKAGE_DIR / "typst.toml", "package"),
        ("version.theme._base", repo_root / "src" / "cianel" / "themes" / "_base" / "theme.toml", None),
        ("version.theme.qianmo", repo_root / "src" / "cianel" / "themes" / "qianmo" / "theme.toml", None),
        ("version.theme.cactus", repo_root / "src" / "cianel" / "themes" / "cactus" / "theme.toml", None),
    )
    for check_name, path, table in toml_targets:
        results.append(_check_toml_version(check_name, path, version, table=table))

    text_targets = (
        ("version.changelog", repo_root / "CHANGELOG.md", f"## [{version}]"),
        (
            "version.typst_readme",
            repo_root / TYPST_PACKAGE_DIR / "README.md",
            f"@preview/cianel:{version}",
        ),
        (
            "version.typst_template",
            repo_root / TYPST_PACKAGE_DIR / "template" / "main.typ",
            f"@preview/cianel:{version}",
        ),
    )
    for check_name, path, needle in text_targets:
        results.append(_check_file_contains(check_name, path, needle))

    if tag is not None:
        ok = tag == version or tag == f"v{version}"
        results.append(
            CheckResult(
                "version.git_tag",
                ok,
                f"{tag} == {version}" if ok else f"tag {tag!r} does not match version {version!r}",
            )
        )

    return results


def _run_typst(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Invoke the typst CLI with UTF-8 decoding."""
    typst_bin = shutil.which("typst")
    if typst_bin is None:
        raise FileNotFoundError("`typst` executable not found on PATH")
    return subprocess.run(
        [typst_bin, *args],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def compile_typst_package_checks(pkg_dir: Path, version: str) -> list[CheckResult]:
    """Compile the staged @preview/cianel template to both paged PDF and HTML."""
    results: list[CheckResult] = []
    manifest_path = pkg_dir / "typst.toml"
    template_rel = Path("template") / "main.typ"
    if manifest_path.is_file():
        try:
            tmpl = read_toml(manifest_path).get("template", {})
            t_path = tmpl.get("path")
            t_entry = tmpl.get("entrypoint")
            if isinstance(t_path, str) and isinstance(t_entry, str) and t_path and t_entry:
                template_rel = Path(t_path) / t_entry
        except (OSError, tomllib.TOMLDecodeError):
            pass

    with tempfile.TemporaryDirectory(prefix="cianel_universe_check_") as tmp_str:
        tmp = Path(tmp_str)
        try:
            staged = stage_preview_package(pkg_dir, tmp, version, include_thumbnail=True, require_all=False)
        except OSError as exc:
            return [CheckResult("typst.stage_preview", False, str(exc))]

        template_main = staged / template_rel
        if not template_main.is_file():
            return [CheckResult("typst.compile_template_missing", False, f"missing {template_rel}")]

        # 1. Paged PDF compile WITHOUT --features html: catches accidental html.* leaks and warnings.
        out_pdf = tmp / "out.pdf"
        try:
            pdf_proc = _run_typst(
                [
                    "compile",
                    "--ignore-system-fonts",
                    "--package-cache-path",
                    str(tmp),
                    str(template_main),
                    str(out_pdf),
                ]
            )
            pdf_ok = (
                pdf_proc.returncode == 0
                and pdf_proc.stderr.strip() == ""
                and out_pdf.is_file()
                and out_pdf.stat().st_size > 0
            )
            pdf_detail = (
                f"{out_pdf.stat().st_size} bytes, clean stderr"
                if pdf_ok
                else f"exit={pdf_proc.returncode}, stderr={pdf_proc.stderr.strip()!r}"
            )
            results.append(CheckResult("typst.compile_pdf", pdf_ok, pdf_detail))
        except FileNotFoundError as exc:
            results.append(CheckResult("typst.compile_pdf", False, str(exc)))
            results.append(CheckResult("typst.compile_html", False, str(exc)))
            return results

        # 2. HTML compile WITH --features html: confirms @cianel metadata injection works via @preview.
        out_html = tmp / "out.html"
        html_proc = _run_typst(
            [
                "compile",
                "--ignore-system-fonts",
                "--features",
                "html",
                "--format",
                "html",
                "--package-cache-path",
                str(tmp),
                str(template_main),
                str(out_html),
            ]
        )
        html_text = out_html.read_text(encoding="utf-8") if out_html.is_file() else ""
        has_meta = '<meta name="cianel-meta"' in html_text
        html_ok = html_proc.returncode == 0 and has_meta
        if html_ok:
            html_detail = "exit=0, cianel-meta emitted"
        elif html_proc.returncode != 0:
            html_detail = f"exit={html_proc.returncode}, stderr={html_proc.stderr.strip()!r}"
        else:
            html_detail = 'compiled HTML is missing <meta name="cianel-meta"'
        results.append(CheckResult("typst.compile_html", html_ok, html_detail))

    return results


def validate_typst_package(
    repo_root: Path = REPO_ROOT,
    *,
    version: str | None = None,
    require_thumbnail: bool = True,
    compile_check: bool = False,
) -> list[CheckResult]:
    """Validate typst-package/ against Typst Universe (typst/package-check) rules."""
    results: list[CheckResult] = []
    ver = version or read_project_version(repo_root)
    pkg_dir = repo_root / TYPST_PACKAGE_DIR
    manifest_path = pkg_dir / "typst.toml"

    if not manifest_path.is_file():
        return [CheckResult("universe.manifest_exists", False, f"missing {manifest_path}")]

    try:
        manifest = read_toml(manifest_path)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [CheckResult("universe.manifest_parse", False, str(exc))]

    pkg = manifest.get("package")
    tmpl = manifest.get("template")
    if not isinstance(pkg, dict):
        results.append(CheckResult("universe.package_table", False, "missing [package] table"))
        pkg = {}
    if not isinstance(tmpl, dict):
        results.append(CheckResult("universe.template_table", False, "missing [template] table"))
        tmpl = {}

    missing_pkg_keys = [k for k in REQUIRED_PACKAGE_KEYS if not pkg.get(k)]
    results.append(
        CheckResult(
            "universe.package_required_keys",
            not missing_pkg_keys,
            "all present" if not missing_pkg_keys else f"missing/empty: {', '.join(missing_pkg_keys)}",
        )
    )
    missing_tmpl_keys = [k for k in REQUIRED_TEMPLATE_KEYS if not tmpl.get(k)]
    results.append(
        CheckResult(
            "universe.template_required_keys",
            not missing_tmpl_keys,
            "all present" if not missing_tmpl_keys else f"missing/empty: {', '.join(missing_tmpl_keys)}",
        )
    )

    # Typst Universe allows 1..3 categories chosen from the official enum.
    categories = pkg.get("categories")
    if isinstance(categories, list) and 1 <= len(categories) <= 3 and all(isinstance(c, str) for c in categories):
        invalid_cats = [c for c in categories if c not in ALLOWED_CATEGORIES]
        cats_ok = not invalid_cats
        cats_detail = ", ".join(categories) if cats_ok else f"invalid categories: {', '.join(invalid_cats)}"
    else:
        cats_ok = False
        cats_detail = f"expected non-empty list of <= 3 strings, got {categories!r}"
    results.append(CheckResult("universe.categories", cats_ok, cats_detail))

    # Universe description rules: non-empty, <= 120 chars, and must not contain the word "typst".
    description = pkg.get("description")
    if isinstance(description, str) and description.strip():
        desc_problems: list[str] = []
        if len(description) > 120:
            desc_problems.append(f"length {len(description)} > 120")
        if "typst" in description.lower():
            desc_problems.append('must not contain "typst"')
        results.append(
            CheckResult(
                "universe.description",
                not desc_problems,
                f"len={len(description)}" if not desc_problems else "; ".join(desc_problems),
            )
        )
    else:
        results.append(CheckResult("universe.description", False, f"expected non-empty string, got {description!r}"))

    # Excluding thumbnail.png breaks Universe preview rendering.
    exclude = pkg.get("exclude")
    if exclude is None:
        results.append(CheckResult("universe.exclude_thumbnail", True, "no exclude list"))
    elif isinstance(exclude, list):
        bad_excludes = [
            str(item)
            for item in exclude
            if str(item).replace("\\", "/").lstrip("./") == "thumbnail.png"
        ]
        results.append(
            CheckResult(
                "universe.exclude_thumbnail",
                not bad_excludes,
                "thumbnail.png not excluded" if not bad_excludes else f"forbidden exclude entry: {bad_excludes}",
            )
        )
    else:
        results.append(CheckResult("universe.exclude_thumbnail", False, f"exclude must be a list, got {exclude!r}"))

    # LICENSE must exist and be non-empty for Universe redistribution.
    license_path = pkg_dir / "LICENSE"
    license_ok = license_path.is_file() and bool(license_path.read_text(encoding="utf-8").strip())
    results.append(
        CheckResult(
            "universe.license",
            license_ok,
            "present and non-empty" if license_ok else f"missing or empty: {license_path}",
        )
    )

    readme_path = pkg_dir / "README.md"
    template_main = pkg_dir / str(tmpl.get("path", "template")) / str(tmpl.get("entrypoint", "main.typ"))

    # README and template must not reference thumbnail.png directly.
    results.append(_check_no_thumbnail_ref("universe.readme_no_thumbnail_ref", readme_path))
    results.append(_check_no_thumbnail_ref("universe.template_no_thumbnail_ref", template_main))

    # Relative Markdown links in README must resolve inside typst-package/.
    if readme_path.is_file():
        readme_clean = _strip_markdown_code(readme_path.read_text(encoding="utf-8"))
        pkg_root_resolved = pkg_dir.resolve()
        bad_links: list[str] = []
        for raw_target in _MARKDOWN_LINK_RE.findall(readme_clean):
            rel_target = _normalize_relative_link(raw_target)
            if rel_target is None:
                continue
            resolved = (pkg_dir / rel_target).resolve()
            try:
                resolved.relative_to(pkg_root_resolved)
            except ValueError:
                bad_links.append(f"{rel_target} (escapes typst-package/)")
                continue
            if not resolved.exists():
                bad_links.append(f"{rel_target} (missing)")
        results.append(
            CheckResult(
                "universe.readme_links",
                not bad_links,
                "all relative links resolve inside typst-package/"
                if not bad_links
                else f"broken/escaping links: {', '.join(bad_links)}",
            )
        )
    else:
        results.append(CheckResult("universe.readme_links", False, f"missing file: {readme_path}"))

    # Vendored Universe sources must stay byte-for-byte identical to the bundled @cianel/* sources.
    for module in ("core", "compat"):
        src_path = repo_root / "src" / "cianel" / "typst_pkgs" / "cianel" / module / ver / "lib.typ"
        dst_path = pkg_dir / "src" / f"{module}.typ"
        check_name = f"universe.sync_{module}"
        if not src_path.is_file() or not dst_path.is_file():
            missing_side = str(src_path) if not src_path.is_file() else str(dst_path)
            results.append(CheckResult(check_name, False, f"missing file: {missing_side}"))
            continue
        identical = src_path.read_bytes() == dst_path.read_bytes()
        results.append(
            CheckResult(
                check_name,
                identical,
                "byte-for-byte identical" if identical else f"{dst_path} differs from {src_path}",
            )
        )

    # Standalone template must import the versioned @preview package without escaping relative imports.
    if template_main.is_file():
        tmpl_text = template_main.read_text(encoding="utf-8")
        expected_import = f'#import "@preview/cianel:{ver}"'
        has_preview_import = expected_import in tmpl_text
        results.append(
            CheckResult(
                "universe.template_preview_import",
                has_preview_import,
                f"found {expected_import}" if has_preview_import else f"missing {expected_import}",
            )
        )
        cleaned_tmpl = _strip_typst_code_and_comments(tmpl_text)
        parent_imports = [
            target for target in _TYPST_IMPORT_RE.findall(cleaned_tmpl) if target.startswith("../") or "/../" in target or target == ".."
        ]
        results.append(
            CheckResult(
                "universe.template_no_parent_imports",
                not parent_imports,
                "no relative ../ imports" if not parent_imports else f"forbidden ../ import(s): {', '.join(parent_imports)}",
            )
        )
    else:
        results.append(CheckResult("universe.template_preview_import", False, f"missing file: {template_main}"))
        results.append(CheckResult("universe.template_no_parent_imports", False, f"missing file: {template_main}"))

    # Validate thumbnail PNG header, resolution, and byte cap.
    thumb_path = pkg_dir / str(tmpl.get("thumbnail", "thumbnail.png"))
    if thumb_path.is_file() or require_thumbnail:
        try:
            width, height, size_bytes = validate_thumbnail(thumb_path)
            results.append(CheckResult("universe.thumbnail", True, f"{width}x{height} px, {size_bytes} bytes"))
        except (OSError, ValueError) as exc:
            results.append(CheckResult("universe.thumbnail", False, str(exc)))
    else:
        results.append(CheckResult("universe.thumbnail", True, "skipped (not yet generated)"))

    if compile_check:
        results.extend(compile_typst_package_checks(pkg_dir, ver))

    return results


def _validate_dist_artifacts(dist_dir: Path, ver: str) -> list[CheckResult]:
    """Validate the wheel and sdist present in dist_dir."""
    results: list[CheckResult] = []
    required_wheel_entries = (
        "cianel/__init__.py",
        f"cianel/typst_pkgs/cianel/core/{ver}/lib.typ",
        f"cianel/typst_pkgs/cianel/compat/{ver}/lib.typ",
        "cianel/themes/_base/theme.toml",
        "cianel/themes/qianmo/theme.toml",
        "cianel/themes/cactus/theme.toml",
        f"cianel-{ver}.dist-info/entry_points.txt",
        f"cianel-{ver}.dist-info/licenses/LICENSE",
    )

    wheels = sorted(dist_dir.glob("*.whl"))
    if len(wheels) != 1:
        results.append(CheckResult("pypi.wheel_contents", False, f"expected 1 wheel, found {len(wheels)}"))
    else:
        with zipfile.ZipFile(wheels[0]) as zf:
            names = set(zf.namelist())
        missing = [entry for entry in required_wheel_entries if entry not in names]
        results.append(
            CheckResult(
                "pypi.wheel_contents",
                not missing,
                f"{wheels[0].name}: all {len(required_wheel_entries)} required entries present"
                if not missing
                else f"missing wheel entries: {', '.join(missing)}",
            )
        )

    sdists = sorted(dist_dir.glob("*.tar.gz"))
    if len(sdists) != 1:
        results.append(CheckResult("pypi.sdist_contents", False, f"expected 1 sdist, found {len(sdists)}"))
        results.append(CheckResult("pypi.sdist_size", False, f"expected 1 sdist, found {len(sdists)}"))
    else:
        sdist_path = sdists[0]
        forbidden: list[str] = []
        with tarfile.open(sdist_path, "r:gz") as tf:
            for member in tf.getmembers():
                norm = "/" + member.name.replace("\\", "/").lstrip("./")
                if "/docs/assets/" in norm or "/.github/" in norm:
                    forbidden.append(member.name)
        results.append(
            CheckResult(
                "pypi.sdist_contents",
                not forbidden,
                f"{sdist_path.name}: no /docs/assets/ or /.github/ entries"
                if not forbidden
                else f"forbidden sdist entries: {', '.join(forbidden[:10])}",
            )
        )
        size_bytes = sdist_path.stat().st_size
        size_ok = size_bytes < MAX_SDIST_BYTES
        results.append(
            CheckResult(
                "pypi.sdist_size",
                size_ok,
                f"{size_bytes} bytes (< {MAX_SDIST_BYTES})"
                if size_ok
                else f"{size_bytes} bytes exceeds {MAX_SDIST_BYTES}-byte budget",
            )
        )

    return results


def check_pypi_dist(
    repo_root: Path = REPO_ROOT,
    version: str | None = None,
    *,
    dist_dir: Path | None = None,
) -> list[CheckResult]:
    """Verify wheel and sdist contents/size from dist_dir, or build into a temp dir with `uv build`."""
    ver = version or read_project_version(repo_root)
    if dist_dir is not None:
        resolved = dist_dir.resolve()
        if not resolved.is_dir():
            return [CheckResult("pypi.dist_dir", False, f"missing directory: {resolved}")]
        return _validate_dist_artifacts(resolved, ver)

    uv_bin = shutil.which("uv")
    if uv_bin is None:
        return [CheckResult("pypi.uv_build", False, "`uv` executable not found on PATH")]

    with tempfile.TemporaryDirectory(prefix="cianel_dist_") as tmp_str:
        tmp_dist = Path(tmp_str)
        proc = subprocess.run(
            [uv_bin, "build", "--out-dir", str(tmp_dist)],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            return [CheckResult("pypi.uv_build", False, f"exit={proc.returncode}: {detail}")]
        return [
            CheckResult("pypi.uv_build", True, "wheel and sdist built cleanly"),
            *_validate_dist_artifacts(tmp_dist, ver),
        ]


def _print_results(results: list[CheckResult]) -> bool:
    """Print `[PASS]` / `[FAIL]` summary lines and return True iff all passed."""
    for item in results:
        status = "PASS" if item.ok else "FAIL"
        suffix = f" — {item.detail}" if item.detail else ""
        print(f"[{status}] {item.name}{suffix}")
    failed = sum(1 for item in results if not item.ok)
    print(f"\nSummary: {len(results) - failed}/{len(results)} checks passed.")
    return failed == 0


def _os_typst_preview_cache_dir(version: str) -> Path:
    """Resolve the platform's default Typst @preview package cache directory for cianel."""
    if os.name == "nt":
        local_appdata = os.environ.get("LOCALAPPDATA")
        if not local_appdata:
            raise EnvironmentError("LOCALAPPDATA environment variable is not set")
        base = Path(local_appdata) / "typst" / "packages"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches" / "typst" / "packages"
    else:
        xdg_cache = os.environ.get("XDG_CACHE_HOME")
        base = (Path(xdg_cache) if xdg_cache else Path.home() / ".cache") / "typst" / "packages"
    return base / "preview" / "cianel" / version


def cmd_sync_typst(_args: argparse.Namespace) -> int:
    """Copy bundled core/compat lib.typ files into typst-package/src/ and render thumbnail.png."""
    version = read_project_version(REPO_ROOT)
    pkg_dir = REPO_ROOT / TYPST_PACKAGE_DIR
    src_dir = pkg_dir / "src"
    src_dir.mkdir(parents=True, exist_ok=True)

    for module in ("core", "compat"):
        src = REPO_ROOT / "src" / "cianel" / "typst_pkgs" / "cianel" / module / version / "lib.typ"
        if not src.is_file():
            print(f"[FAIL] Missing bundled source: {src}", file=sys.stderr)
            return 1
        dst = src_dir / f"{module}.typ"
        shutil.copy2(src, dst)
        print(f"[SYNC] {src.relative_to(REPO_ROOT)} -> {dst.relative_to(REPO_ROOT)}")

    template_main = pkg_dir / "template" / "main.typ"
    if not template_main.is_file():
        print(f"[FAIL] Missing template entrypoint: {template_main}", file=sys.stderr)
        return 1
    thumbnail_dst = pkg_dir / "thumbnail.png"

    with tempfile.TemporaryDirectory(prefix="cianel_thumb_") as tmp_str:
        tmp = Path(tmp_str)
        # Stage without thumbnail.png so the render never depends on or reuses an existing thumbnail.
        stage_preview_package(pkg_dir, tmp, version, include_thumbnail=False, require_all=False)
        tmp_thumb = tmp / "thumbnail.png"
        proc = _run_typst(
            [
                "compile",
                "--ignore-system-fonts",
                "--package-cache-path",
                str(tmp),
                "--pages",
                "1",
                "--ppi",
                "250",
                "--format",
                "png",
                str(template_main),
                str(tmp_thumb),
            ]
        )
        if proc.returncode != 0 or proc.stderr.strip() != "":
            print(
                f"[FAIL] Thumbnail render failed (exit={proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}",
                file=sys.stderr,
            )
            return 1
        try:
            width, height, size_bytes = validate_thumbnail(tmp_thumb)
        except (OSError, ValueError) as exc:
            print(f"[FAIL] Generated thumbnail is invalid: {exc}", file=sys.stderr)
            return 1
        shutil.copy2(tmp_thumb, thumbnail_dst)
        print(f"[SYNC] {thumbnail_dst.relative_to(REPO_ROOT)} ({width}x{height} px, {size_bytes} bytes)")

    return 0


def cmd_check(args: argparse.Namespace) -> int:
    """Run version lockstep, Typst Universe checks, and optional PyPI build checks."""
    results = check_version_lockstep(REPO_ROOT, tag=args.tag)
    results.extend(validate_typst_package(REPO_ROOT, require_thumbnail=True, compile_check=True))
    if not args.skip_build:
        dist_dir = Path(args.dist_dir) if args.dist_dir else None
        results.extend(check_pypi_dist(REPO_ROOT, dist_dir=dist_dir))
    return 0 if _print_results(results) else 1


def cmd_export_universe(args: argparse.Namespace) -> int:
    """Verify release checks and export the exact Universe directory (and optional tar.gz)."""
    version = read_project_version(REPO_ROOT)
    results = check_version_lockstep(REPO_ROOT)
    results.extend(validate_typst_package(REPO_ROOT, version=version, require_thumbnail=True, compile_check=True))
    if not _print_results(results):
        return 1

    pkg_dir = REPO_ROOT / TYPST_PACKAGE_DIR
    dest_root = Path(args.dest_dir).resolve()
    rel_prefix = Path("packages") / "preview" / "cianel" / version
    target_dir = dest_root / rel_prefix
    _copy_submission_items(pkg_dir, target_dir, include_thumbnail=True, require_all=True)
    print(f"[EXPORT] Copied submission tree to {target_dir}")

    if args.bundle_tar:
        tar_path = Path(args.bundle_tar).resolve()
        tar_path.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tar_path, "w:gz") as tf:
            for item_path in sorted(target_dir.rglob("*")):
                if item_path.is_file():
                    arcname = (rel_prefix / item_path.relative_to(target_dir)).as_posix()
                    tf.add(item_path, arcname=arcname, filter=_normalize_tarinfo)
        print(f"[EXPORT] Wrote archive {tar_path}")

    return 0


def cmd_stage_local_preview(_args: argparse.Namespace) -> int:
    """Opt-in helper to stage @preview/cianel:<ver> into the local OS Typst preview cache."""
    version = read_project_version(REPO_ROOT)
    pkg_dir = REPO_ROOT / TYPST_PACKAGE_DIR
    target_dir = _os_typst_preview_cache_dir(version)
    _copy_submission_items(pkg_dir, target_dir, include_thumbnail=True, require_all=True)
    print(f"[STAGE] Staged @preview/cianel:{version} at {target_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Sync, verify, export, and stage cianel releases (stdlib only)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync-typst", help="Sync core/compat sources and regenerate thumbnail.png.")
    p_sync.set_defaults(func=cmd_sync_typst)

    p_check = sub.add_parser("check", help="Run version, Typst Universe, and PyPI release checks.")
    p_check.add_argument("--tag", default=None, help="Verify release git tag matches pyproject version (e.g. v0.1.0).")
    p_check.add_argument("--skip-build", action="store_true", help="Skip `uv build` wheel/sdist inspection.")
    p_check.add_argument(
        "--dist-dir",
        default=None,
        help="Validate existing wheel and sdist artifacts in this directory instead of running `uv build`.",
    )
    p_check.set_defaults(func=cmd_check)

    p_export = sub.add_parser(
        "export-universe",
        help="Validate and export packages/preview/cianel/<ver>/ into <dest_dir>.",
    )
    p_export.add_argument("dest_dir", help="Destination root directory.")
    p_export.add_argument(
        "--bundle-tar",
        default=None,
        help="Optional output .tar.gz archive path rooted at packages/preview/cianel/<ver>/.",
    )
    p_export.set_defaults(func=cmd_export_universe)

    p_stage = sub.add_parser(
        "stage-local-preview",
        help="Copy typst-package/ into the local OS Typst @preview cache for `typst init` testing.",
    )
    p_stage.set_defaults(func=cmd_stage_local_preview)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
