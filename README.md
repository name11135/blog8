# BLOG 8 — Firefly + 工程师知识库

`blog8.cc.cd` 的静态站点源码：主站使用 [Firefly](https://github.com/CuteLeaf/Firefly)（Astro 7），`/os/` 为完整迁移的 [工程师知识库](https://github.com/X-Gen-Lab/knowledge-os)（MkDocs Material）。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `src/` | Firefly 主站源码（Astro + Svelte + Tailwind） |
| `src/content/posts/` | 10 篇旧站文章，文件名即文章 slug（如 `2026-07-28-uds.md` → `/posts/2026-07-28-uds/`） |
| `src/content/spec/about.md` | `/about/` 页面内容 |
| `public/images/imported/` | 旧站文章原始图片（230 个文件，沿用 `/images/imported/<hash>.png` 路径） |
| `public/images/cover-workspace.jpg` | 首页横幅封面（旧站原图） |
| `public/favicon*` | 旧站橙色「B」图标的多尺寸版本 |
| `os-src/knowledge/` | 知识库全部 Markdown 源文件（1,153 篇，含 230 个 `.pages` 导航文件） |
| `os-src/mkdocs.yml` | MkDocs 配置：`site_url=https://blog8.cc.cd/os/`，`site_dir=../dist/os` |
| `os-src/requirements.txt` | 知识库构建依赖（mkdocs-material、awesome-pages、pymdown-extensions、jieba） |
| `tools/import_legacy.py` | 旧站 HTML → Firefly Markdown 的迁移脚本（含图片下载），可重复运行 |
| `tools/build-os.mjs` | 构建 `/os/` 并压缩搜索索引 |
| `tools/compact-os-search.py` | 将 4.6 万条标题级搜索条目合并为 1,146 条整页条目（66 MB → 6.2 MB），避免超过 Cloudflare Pages 25 MiB 单文件限制 |
| `tools/legacy-import-report.json` | 逐篇导入统计（字符数、图片数） |

## 本地构建

环境：Node.js ≥ 22.23.4、pnpm 12.23.0、Python 3.12+。

```bash
pnpm install            # 安装 Astro 依赖（由 packageManager 字段固定 pnpm 版本）
pnpm build              # 只构建主站到 dist/
pnpm build:os           # 只构建知识库到 dist/os/（自动 pip install -r os-src/requirements.txt）
pnpm build:cloud        # 主站 + 知识库 -> dist/（部署用完整产物）
pnpm preview            # 本地预览 dist/
```

`pnpm build:os` 识别 `python3` / `python` / `py`；设置 `SKIP_PIP_INSTALL=1` 可跳过 pip 安装（依赖已就绪时）。

`dist/` 结构（部署根目录）：

```
dist/
├── index.html, about/, archive/, posts/<slug>/ ...   # Firefly 主站
├── _astro/, images/, favicon*, pagefind/             # 主站资源
├── rss.xml, atom.xml, sitemap-index.xml, robots.txt, llms.txt
└── os/                                               # 工程师知识库（MkDocs Material）
    ├── index.html, 404.html, sitemap.xml
    ├── 01-foundations/, 02-technologies/, ...         # 1,146 个页面
    ├── assets/, stylesheets/, javascripts/, search/
```

## 路由与链接兼容

- 文章：`/posts/2026-08-15-knowledge-os/`、`/posts/2026-08-12-ptc/`、`/posts/2026-08-06-8kw/`、`/posts/2026-07-28-/`、`/posts/2026-07-28--1/`、`/posts/2026-07-28-adc/`、`/posts/2026-07-28-uds/`、`/posts/welcome/`、`/posts/static-blog/`、`/posts/small-tools/` —— 与旧站 URL 完全一致。
- 图片：正文里的 `/images/imported/<hash>.png` 原路径未改。
- 知识库：`/os/` 及全部子路径与旧站一致；MkDocs 原配置用 ASCII slugify，中文标题锚点形如 `#_20`。用户指定的深层链接：
  `/os/02-technologies/embedded/01-hardware-layer/02-hardware-design-fundamentals/advanced/01-usb-interface-project/#_20`
  构建后对应文件 `dist/os/02-technologies/embedded/01-hardware-layer/02-hardware-design-fundamentals/advanced/01-usb-interface-project/index.html`，已确认存在 `<h3 id="_20">`。
- 旧站导航「首页 / 知识库 / 归档 / 关于 / GitHub」在 `src/config/navBarConfig.ts` 中还原；首页主标题为「把想明白的事，认真写下来。」，主题色相 `hue: 9` 对应旧站橙红 `#d45f4b`。
- 订阅：Firefly 生成 `/rss.xml`、`/atom.xml`；`/rss/` 与 `/atom/` 为订阅说明页。

## Cloudflare Pages 部署

1. 把本目录推送到 GitHub 仓库（默认分支 `main`）。
2. Cloudflare Dashboard → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**，选择仓库。
3. 构建设置：

   | 项目 | 值 |
   | --- | --- |
   | Framework preset | `Astro`（或 None） |
   | Build command | `pnpm build:cloud` |
   | Build output directory | `dist` |
   | Root directory | `/`（若仓库根即本项目） |

4. 环境变量（**Settings → Variables and Secrets**，Production 与 Preview 都配置）：

   | 变量 | 值 | 说明 |
   | --- | --- | --- |
   | `NODE_VERSION` | `22.23.4` | 仓库已有 `.node-version`，与之保持一致 |
   | `PNPM_VERSION` | `12.23.0` | 与 `package.json#packageManager` 一致 |
   | `PYTHON_VERSION` | `3.12` | 与 `.python-version` 一致 |
   | `SKIP_DEPENDENCY_INSTALL` | `1` | **必须**：Cloudflare 默认用 npm 安装，而本项目 `preinstall` 强制要求 pnpm；改为在 Build command 中自己安装 |

   此时 Build command 改为：

   ```bash
   pnpm install --frozen-lockfile && pnpm build:cloud
   ```

   （如果不设置 `SKIP_DEPENDENCY_INSTALL`，Cloudflare 的自动 `npm install` 会被 `only-allow pnpm` 拦截导致构建失败。）
5. 自定义域：**Custom domains** 添加 `blog8.cc.cd`，DNS 指向 Pages 项目（CNAME `blog8.cc.cd` → `<project>.pages.dev`，或由 Cloudflare 自动创建）。旧站如果仍占用该域名，需先停用旧站或调整 DNS 记录。
6. `public/_headers` 已随构建复制到 `dist/_headers`：为 `/_astro/*`、`/assets/*`、`/os/assets/*` 设置一年不可变缓存，为 `/os/search/*` 设置 1 小时缓存，并附加 `X-Content-Type-Options` 与 `Referrer-Policy`。

### 备选：Wrangler 直接上传（不接 Git）

```bash
pnpm build:cloud
pnpm exec wrangler pages deploy dist --project-name blog8
```

需要先 `pnpm exec wrangler login` 或在环境变量中提供 `CLOUDFLARE_API_TOKEN`（权限：Cloudflare Pages: Edit）与 `CLOUDFLARE_ACCOUNT_ID`。

### 已知构建注意事项

- `pnpm build` 里的 `generate-github-card-data.ts` 只处理正文中的 `::github{repo="..."}` 指令（迁移后的文章已无此指令，不会访问 GitHub）；`generate-vndb-covers.ts` 在 `siteConfig.pages.vndb === false` 时直接跳过。
- `fontConfig.enable = false`：主站不加载外部字体，改用系统字体栈，构建过程不访问字体 CDN。
- 知识库原配置中的 `navigation.expand` 与 `navigation.tabs.sticky` 在 1,153 篇文档下会让每页 HTML 膨胀到 1.5–1.9 MB；已改为 `navigation.prune` 并按整页索引搜索（`tools/compact-os-search.py`），产物由 1,133 MB 降到约 206 MB（含页面与静态资源后 dist/ 约 273 MB），最大单文件 6.2 MB。
- MkDocs 构建时输出的 “unrecognized relative link / link does not contain an anchor” 来自上游知识库仓库本身的失效链接，不是构建错误；页面与文章数量不受影响（1,153 个 `.md` 中有 6 个 `templates/*.md` 是模板，被排除导航，不生成页面）。

## 迁移说明

- 10 篇文章来自旧站渲染后的 HTML（`tools/import_legacy.py` 解析标题、元信息、表格、列表、代码块与图片，再输出 Firefly Markdown）。`tools/legacy-import-report.json` 记录每篇字符数和下载图片数。
- 旧站 `/about/` 文案已写入 `src/content/spec/about.md`；旧站公告、评论、相册、动态、项目、友链、音乐等模块均未启用（对应页面已从源码中移除，`siteConfig.pages` 全部为 `false`）。
- 旧站页脚为 `© 2026 BLOG 8`，Firefly 页脚会显示 `© <当前年份> BLOG 8. All Rights Reserved.` 并保留 “Powered by Astro & Firefly” 署名。
