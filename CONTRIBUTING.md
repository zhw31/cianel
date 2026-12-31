# Contributing to Cianel

Thank you for your interest in contributing to **Cianel**! Contributions of bug reports, documentation improvements, themes, plugins, and pull requests are welcome.

## Development Setup

Requirements:
- Python `>= 3.11`
- [`uv`](https://docs.astral.sh/uv/)
- [`typst >= 0.15`](https://github.com/typst/typst)

```bash
git clone https://github.com/zhw31/cianel.git
cd cianel
uv sync --extra dev
```

## Running Tests & Benchmarks

```bash
# Run the full test suite
uv run pytest -v

# Run the 200-page synthetic build benchmark
uv run python tests/bench_200_pages.py
```

To test engine changes against a real site, point your local [`cianel-template`](https://github.com/zhw31/cianel-template) checkout's `pyproject.toml` at your local clone:

```toml
[tool.uv.sources]
cianel = { path = "../cianel", editable = true }
```

## Conventions

- Keep the core dependency footprint minimal (`jinja2`, `watchfiles`).
- Keep PDF downloads strictly opt-in (`[build].pdf = false` default, inheritable via `_meta.toml` and doc `pdf: true/false`); emit `.pdf` and `↓ PDF` buttons only when enabled, and orphan-prune them when disabled.
- Preserve HTML-target compatibility in `@cianel/core` (do not call `set document(...)` under HTML/bundle targets).
- Ensure changes pass `uv run pytest -v` on both Linux and Windows CI.

## Pull Requests

1. Open an issue first for larger architectural or CLI changes.
2. Keep PRs focused and include tests for behavioral changes.
3. Update `CHANGELOG.md` and docs (`README.md` / `README_zh.md`) when adding user-facing features.
