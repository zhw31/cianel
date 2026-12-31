"""200-page synthetic benchmark comparing cold parallel, cold bundle, incremental 1-edit, and warm builds."""

from __future__ import annotations

import shutil
import tempfile
import time
from pathlib import Path

from cianel.engine.builder import SiteBuilder

PAGE_COUNT = 200


def create_synthetic_site(root: Path) -> Path:
    (root / "site.toml").write_text(
        '[site]\ntitle = "Bench200"\nurl = "https://example.com"\n'
        '[build]\nbundle_threshold = 32\nbundle_batch_size = 24\n'
        '[plugins.search]\nenabled = true\nengine = "builtin"\n',
        encoding="utf-8",
    )
    content = root / "content"
    shared = root / "shared"
    shared.mkdir(parents=True, exist_ok=True)
    (shared / "common.typ").write_text('#let note-prefix = "笔记"\n', encoding="utf-8")
    for i in range(PAGE_COUNT):
        folder = content / f"topic-{i % 10:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"doc-{i:03d}.typ").write_text(
            '#import "@cianel/core:0.1.0": doc\n'
            '#import "/shared/common.typ": note-prefix\n'
            f'#show: doc.with(title: "第 {i} 篇合成文档", date: "2026-{(i % 12) + 1:02d}-{(i % 28) + 1:02d}", '
            f'order: {i}, tags: ("topic/{i % 10}", "bench/typst"))\n\n'
            f'= #note-prefix 概述\n\n'
            f'这是一篇用于性能测试的中文与 English 混排文档，包含公式 $E_({i}) = m c^2 + sum_(k=1)^n k$。\n\n'
            f'```rust\nfn work_{i}(x: usize) -> usize {{ x * 2 + {i} }}\n```\n',
            encoding="utf-8",
        )
    return content / "topic-00" / "doc-000.typ"


def run() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="cianel_bench_"))
    try:
        target_doc = create_synthetic_site(tmp)
        builder = SiteBuilder(tmp)

        # 1. Cold bundle build (optional batch mode)
        t0 = time.perf_counter()
        s_bun = builder.build(compiler_mode="bundle", no_cache=True)
        t_bun = time.perf_counter() - t0
        print(f"[1] Cold bundle   ({PAGE_COUNT} pages): {t_bun:.2f}s  batches={s_bun.bundle_batches} fallbacks={s_bun.bundle_fallbacks} compiled={s_bun.compiled}  errors={len(s_bun.errors)}  timings={ {k: round(v,1) for k,v in s_bun.timings_ms.items()} }")

        # 2. Cold parallel build (default mode, exact per-page --deps)
        t0 = time.perf_counter()
        s_par = builder.build(compiler_mode="parallel", no_cache=True)
        t_par = time.perf_counter() - t0
        print(f"[2] Cold parallel ({PAGE_COUNT} pages): {t_par:.2f}s  compiled={s_par.compiled}  errors={len(s_par.errors)}  timings={ {k: round(v,1) for k,v in s_par.timings_ms.items()} }")

        # 3. Warm full build (0 edits, default parallel mode)
        t0 = time.perf_counter()
        s_warm = builder.build(compiler_mode="parallel")
        t_warm = time.perf_counter() - t0
        print(f"[3] Warm build    (0 edits):   {t_warm:.2f}s  hits={s_warm.cache_hits} compiled={s_warm.compiled} hit_rate={s_warm.hit_rate:.1f}%  timings={ {k: round(v,1) for k,v in s_warm.timings_ms.items()} }")

        # 4. Incremental build (1 edit, default parallel mode)
        target_doc.write_text(target_doc.read_text(encoding="utf-8") + "\n追加一行测试增量。\n", encoding="utf-8")
        t0 = time.perf_counter()
        s_inc = builder.build(compiler_mode="parallel")
        t_inc = time.perf_counter() - t0
        print(f"[4] Incremental   (1 edit):    {t_inc:.2f}s  hits={s_inc.cache_hits} compiled={s_inc.compiled} hit_rate={s_inc.hit_rate:.1f}%  timings={ {k: round(v,1) for k,v in s_inc.timings_ms.items()} }")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    run()
