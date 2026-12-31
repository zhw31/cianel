<div align="center">

# Cianel（浅墨）

**基于 Typst 0.15+ 的极速、可扩展静态个人主页与技术博客引擎**

*轻量 Python（`uv`）微内核，内置共享 `_base` 核心与声明式继承的 **`qianmo`（浅墨，默认）** HCI 阅读主题及经典 **`cactus`** 主题。同一个仓库同时充当 **本地文档库**、**个人博客** 与 **指南网站** —— 私有笔记仅在 `cianel dev` 可见，公开页面纯净发布，需要时在任意单篇或目录按需开启 **`↓ PDF`** 下载按钮。*

<p>
  <a href="./README.md">English</a> ·
  <a href="./README_zh.md"><strong>简体中文</strong></a>
</p>

<p>
  <a href="https://github.com/zhw31/cianel/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/zhw31/cianel/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/typst/typst"><img alt="Typst 0.15+" src="https://img.shields.io/badge/Typst-0.15%2B-239dad?logo=typst&logoColor=white"></a>
  <a href="https://www.python.org/"><img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white"></a>
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-a63d2f"></a>
</p>

<p>
  <a href="#快速开始">快速开始</a> ·
  <a href="#完整文档中英文">文档（中/英）</a> ·
  <a href="#性能基准">性能基准</a> ·
  <a href="#主题定制css-first">主题定制</a> ·
  <a href="#typst-包与插件系统">插件系统</a> ·
  <a href="#cli-命令一览">CLI</a> ·
  <a href="#致谢">致谢</a>
</p>

</div>

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/preview-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/preview-light.png">
    <img alt="Cianel 中英文文档首页暖纸浅色与炭墨深色预览" src="./docs/assets/preview-light.png" width="760">
  </picture>
</p>

<details>
<summary><strong>展开查看多层文档页效果（多级手风琴侧栏、MathML 公式、overline 与右侧表注）</strong></summary>
<p align="center">
  <img alt="Cianel 文档页预览" src="./docs/assets/guide-light.png" width="840">
</p>
</details>

<details>
<summary><strong>展开查看 Tufted 风格宽屏右侧边注、图注与表注效果</strong></summary>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/margin-notes-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/margin-notes-light.png">
    <img alt="Cianel Tufted 风格宽屏边注预览" src="./docs/assets/margin-notes-light.png" width="840">
  </picture>
</p>
</details>

## 完整文档（中英文）

Cianel 的**官方中英文完整文档**直接托管在 [**`cianel-template`**](https://github.com/zhw31/cianel-template) 仓库中 —— 文档本身即由 Cianel 编译，既是手册也是可一键复用的模板站点：

- **在线双语文档：** [简体中文文档](https://zhw31.github.io/cianel-template/zh/) · [English Docs](https://zhw31.github.io/cianel-template/docs/)

| 章节 | 简体中文源码（`.typ`） | English Source (`.typ`) |
| :--- | :--- | :--- |
| 总览与阅读路径 | [`zh/index.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/index.typ) | [`docs/index.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/index.typ) |
| 快速开始与部署 | [`guide/01-getting-started.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/01-getting-started.typ) | [`guide/01-getting-started.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/01-getting-started.typ) |
| 写作指南与元素实测 | [`guide/02-writing-and-typst.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/02-writing-and-typst.typ) | [`guide/02-writing-and-typst.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/02-writing-and-typst.typ) |
| `site.toml` 全量配置参考 | [`guide/03-configuration.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/03-configuration.typ) | [`guide/03-configuration.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/03-configuration.typ) |
| 主题定制与对称响应布局 | [`customization/01-theming-and-layout.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/01-theming-and-layout.typ) | [`customization/01-theming-and-layout.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/01-theming-and-layout.typ) |
| 插件系统与 Typst 包生态 | [`customization/02-plugins-and-ecosystem.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/02-plugins-and-ecosystem.typ) | [`customization/02-plugins-and-ecosystem.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/02-plugins-and-ecosystem.typ) |
| CLI 参考与常见问题排错 | [`customization/03-cli-and-troubleshooting.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/03-cli-and-troubleshooting.typ) | [`customization/03-cli-and-troubleshooting.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/03-cli-and-troubleshooting.typ) |
| 交互式幻灯片演示 | [`slides/deck-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/slides/deck-demo.typ) | [`slides/deck-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/slides/deck-demo.typ) |
| 论文精读笔记演示 | [`slides/paper-note-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/slides/paper-note-demo.typ) | [`slides/paper-note-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/slides/paper-note-demo.typ) |

## 为什么选择 Cianel？

| 能力 | Cianel | 常见 Node/WASM 方案 | 单文件构建脚本 |
| :--- | :--- | :--- | :--- |
| 运行依赖 | **Python (`uv`) + 原生 `typst` CLI**（仅 `jinja2`, `watchfiles`） | Node.js + `node_modules` + WASM | Python + `typst` CLI |
| `@preview/*` 与 `.wasm` 插件 | **100% 原生兼容**（五层统一 `--package-path`） | 常落后于官方 CLI | 需手动处理 |
| 元数据提取 | **单次编译直出**（`<meta name="cianel-meta">`） | 需额外 AST/查询阶段 | 多用正则或二次 `typst query` |
| 增量构建 | **`--deps` JSON + 反向依赖图缓存** | 视实现而定 | 多为全站重编 |
| 内容组织 | 统一 `doc` + 独立 `page` + 递归目录树 + `slide` | 博客/文档割裂 | 扁平文章列表 |
| 网页幻灯片 | **`touying-html`** 或零依赖 **SVG 在线翻页器 + 左侧大纲** | 常嵌 PDF iframe | 提供 PDF 下载 |
| 上游升级 | **双仓库解耦**（`uv lock --upgrade-package`） | 易与内容冲突 | 手动对比合并 |

**核心设计原则：**
- **一仓多用（本地文档库 + 公开博客/指南站）**：两套对称三级继承开关（`site.toml` → `_meta.toml` → 单篇 `.typ`）分别控制 **`publish`**（仅本地目录/笔记在 `cianel dev` / `build --local` 显示 `[LOCAL]`，生产构建排除）与 **`pdf`**（默认 `[build].pdf = false`，按需开启带增量缓存的 `↓ PDF` 下载按钮）。
- **对称三栏布局与多级手风琴侧栏**：`1140px` 至 `2560px+` 超宽屏下页眉、正文与页脚严格锁定同一中心轴（加注与专注模式 `Z` 零偏移），目录树与嵌套 `h2`–`h4` 大纲合并为单一吸顶手风琴。
- **3D 等距几何 SVG 图标与配置文件字体**：默认使用纯代码 3D 等距 SVG 品牌标与自适应 `favicon.svg`，支持在 `site.toml` 通过 `logo` / `handle` 一键换成个人头像和用户 ID；字体统一由 `site.toml` 控制。
- **单文件全量配置与自动 RSS**：`site.toml` 收敛全部设置与 `[feeds]` 自动 RSS 2.0 / Atom 1.0 / Sitemap / `robots.txt`；`url = "auto"` 自动识别 `CNAME` 与 `GITHUB_REPOSITORY`。

## 快速开始

环境要求：Python `>= 3.11`、[`uv`](https://docs.astral.sh/uv/)、[`typst >= 0.15`](https://github.com/typst/typst)。

```bash
# 1. 从 https://github.com/zhw31/cianel-template 点击 "Use this template" 创建并克隆
git clone https://github.com/<you>/<your-site>.git
cd <your-site>

# 2. 安装依赖并自检
uv sync
uv run cianel doctor

# 3. 本地实时预览完整双语文档站（含草稿、CSS 无刷新热更）
uv run cianel dev
```

生产构建：`uv run cianel build --profile`（输出纯 HTML/SVG 至 `_site/`）。

## 性能基准

在 **200 篇中英混排合成 Typst 文档**（含共享 `#import`、数学公式与代码高亮）上实测（`tests/bench_200_pages.py`，Typst `0.15.1`，Windows，Python `3.13.9`）：

| 场景 | 总耗时 | 命中 / 重编 | 命中率 | 说明 |
| :--- | :---: | :---: | :---: | :--- |
| 冷构建（`--mode bundle`） | **1.76s** | `0 / 200` | `0.0%` | 9 批 0 回退，Typst 0.15 实验性批处理 |
| 冷构建（`--mode parallel`，默认） | **3.13s** | `0 / 200` | `0.0%` | 精确逐页 `--deps` + `ThreadPoolExecutor` |
| 热构建（0 修改，默认） | **0.48s** | `200 / 0` | **`100.0%`** | `os.scandir`、`auto_reload=False`、缓存 `ThemeBundle`、1s 安全窗口 |
| 增量构建（改 1 篇，默认） | **0.55s** | `199 / 1` | **`99.5%`** | 仅重编发生变动的 1 篇文档 |

## 主题定制（CSS-First）

基于共享核心 `themes/_base/` 声明式继承（`extends = "_base"`）：默认 **`qianmo`（浅墨）** 与备选 **`cactus`**。在 `site.toml` 或 `themes/override/override.css` 覆写 7 个 OKLCH 语义变量即可换肤：

`--color-global-bg` · `--color-global-text` · `--color-muted` · `--color-link` · `--color-accent` · `--color-accent-2` · `--color-quote`

## Typst 包与插件系统

- **五层统一 `--package-path`**（由低到高）：系统本地包 < `@cianel/*` < `@cianel-plugin/*` < `[[typst.local_packages]]` < 项目 `./packages/`（支持 `.wasm` 插件）；`@preview/*` 走官方缓存。
- **8 钩子插件系统**：内置 `docs`、`slides`、`archive`、`tags`、`search`、`backlinks`、`comments`。将 `.py` 文件放入 `plugins/` 或通过 `entry_points(group="cianel.plugins")` 分发即可加载。
- **零代码自定义类型**：在 `site.toml` 中添加 `[types.<name>]` 即可声明新的内容类型。

## CLI 命令一览

| 命令 | 说明 |
| :--- | :--- |
| `cianel build [--mode parallel\|auto\|bundle] [--local] [--site-url URL] [--only ...] [--changed] [--since REF] [--with-drafts] [--clean] [--no-cache] [--profile]` | 静态构建至 `_site/`（公开页面 + 按需开启的 `pdf: true` 下载；`--local` 包含本地库与草稿） |
| `cianel dev [--host ...] [--port ...] [--with-search] [--open]` | 启动 `watchfiles` + SSE 实时预览（含本地库与草稿，默认读取 `[dev]`） |
| `cianel publish <paths...> [--mark-published] [-m MSG] [--dry-run] [--push]` | 编译校验 + `--deps` 依赖收集 + 精准提交 |
| `cianel new <doc\|slide\|page> <path> [--title TITLE]` | 生成文档脚手架 |
| `cianel sync-packages [--update] [--dry-run]` | 拉取/更新 `[[typst.local_packages]]` |
| `cianel cache <stats\|clear\|prune>` | 查看或清理 `.cianel-cache/` |
| `cianel doctor [--json]` | 检查 Typst 版本、插件、包挂载台与 Pagefind |

## 致谢

感谢以下项目的作者与维护者。Cianel（浅墨）的许多设计，都受到了你们的启发。

- **[Typst](https://github.com/typst/typst)** —— 以原生速度、优雅的脚本语言以及持续演进的 HTML/MathML 支持，让技术写作与数学表达回归纯粹与愉悦。
- **[Astro Theme Cactus](https://github.com/chrismwilliams/astro-theme-cactus)** —— 以克制而耐看的极简骨架与 7 变量 OKLCH 配色接口，为 `cactus` 与 `qianmo` 主题奠定了温和沉静的视觉基线。
- **[Tufted-Blog-Template](https://github.com/Yousa-Mirage/Tufted-Blog-Template)** —— 轻量的 Python 与 Typst 构建流程、Tufte 风格的边注，以及模板同步方式，都给了我们许多启发。
- **[LXGW WenKai（霞鹜文楷）](https://github.com/lxgw/LxgwWenKai)**（SIL OFL-1.1）—— 为界面与正文提供温润耐读的开源中英文阅读字体。
- **[Maple Font（`Maple Mono NF CN`）](https://github.com/subframe7536/maple-font)** —— 让代码与中英文混排都清晰、耐读。
- **[Touying](https://github.com/touying-typ/touying)** —— 悉心耕耘 Typst 幻灯片生态，并探索面向网页端的交互式演示路径。
- **[`uv`](https://github.com/astral-sh/uv)、[Jinja2](https://github.com/pallets/jinja) 与 [watchfiles](https://github.com/samuelcolvin/watchfiles)** —— 让 Cianel 的 Python 微内核得以保持轻盈、快速与可靠。
- **[ScholarPhi](https://doi.org/10.1145/3411764.3445648)**（Head 等，CHI 2021）与 **[alphaXiv](https://www.alphaxiv.org/)** —— 启发了[`浅墨`](./src/cianel/themes/qianmo/README.md)的引用预览功能，让读者不必离开正文就能查阅出处。

## 贡献与协议

详见 [CONTRIBUTING.md](./CONTRIBUTING.md)、[SECURITY.md](./SECURITY.md) 与 [CHANGELOG.md](./CHANGELOG.md)。本项目基于 [MIT 协议](./LICENSE) 开源。
