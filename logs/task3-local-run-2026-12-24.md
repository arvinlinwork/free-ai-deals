# 任务 3 本地闭环运行记录（2026-12-24 11:01 +0800）

## 运行范围

- 本地环境：Linux，Python 3.12.11。
- 输入：`data/tools/` 中 3 个采集产出的真实 JSON。
- 流水线：采集 → 本地校验 → 分级 → 静态页生成 → 本地静态服务访问。
- 本地流水线总耗时：5.001 秒（含网络采集）。

## 步骤结果

| 步骤 | 命令 | 结果 |
| --- | --- | --- |
| 采集 | `python scripts/collect.py` | 通过；写出 OpenRouter、Ollama、Open WebUI 三份 JSON。 |
| 校验 | `python scripts/validate.py data/tools` | 通过；本地结构化校验共检查 3 个工具文件。 |
| 分级 | `python scripts/classify_changes.py --old-dir data/manual_v1 --new-dir data/tools` | 通过；结果保存在 `logs/classify_latest.json`。 |
| 生成 | `python scripts/generate_pages.py` | 通过；生成 3 个单工具页、聚合页、分类页和 sitemap。 |
| 本地访问 | `python3 -m http.server 8765 --directory dist` | 以下页面 HTTP 状态均为 200。 |

## 分级行为

| 工具 | 本地判断 | 依据 |
| --- | --- | --- |
| OpenRouter | `auto_merge` | 常规字段变动，硬性校验通过后可自动合并。 |
| Ollama | `auto_merge` | 常规字段变动，硬性校验通过后可自动合并。 |
| Open WebUI | `needs_review` | 数据源标记为人工复核，不能自动合并。 |

## 页面核对

### 单工具页

本地核对项：名称、canonical、SEO title、SEO description、claim URL、最后核验时间、JSON-LD 均存在，且与 JSON 一致。

- `/tools/openrouter/`
- `/tools/ollama/`
- `/tools/open-webui/`

### 聚合页与分类页

| 页面 | 工具数 | noindex | 说明 |
| --- | --- | --- | --- |
| `/free-now/` | 3 | 否 | 达到 3 项，可索引。 |
| `/limited/` | 0 | 是 | 少于 3 项，noindex。 |
| `/new/` | 0 | 是 | 少于 3 项，noindex。 |
| `/category/api-aggregator/` | 1 | 是 | 少于 3 项，noindex。 |
| `/category/local-models/` | 1 | 是 | 少于 3 项，noindex。 |
| `/category/self-hosted-ui/` | 1 | 是 | 少于 3 项，noindex。 |

所有分类和限免聚合页均少于 5 个工具，未生成对比榜单页。

## sitemap 与可索引性

- `dist/sitemap.json` 只包含可索引页面：首页、3 个单工具页、`/free-now/`。
- noindex 的聚合页和分类页未进入 sitemap。
- 单工具页 canonical、title、description 来自 JSON 的 SEO 字段。
- 单工具页源码存在 `application/ld+json`；本轮只做存在性检查，未做细粒度结构化数据校验。

## 尚未完成的真实上线验证

当前环境没有 GitHub CLI 登录态、没有已绑定远程仓库，也没有 Cloudflare Pages / GitHub Pages 部署凭证，因此以下事项尚未在真实 CI 和线上域名中验证：

1. GitHub Actions 尚未被真实 push 触发。
2. 分支保护、PR 自动合并权限、`GITHUB_TOKEN` 写权限尚未在真实仓库验证。
3. 线上页面尚未由真实托管服务发布，无法确认线上 URL 与线上内容。
4. 真实 PR 中 Open WebUI 是否自动生成带人工复核标记的评审项，尚未验证。
5. 线上域名、canonical base URL、sitemap 线上可达性尚未验证。

## 需要手工补操作清单

1. 创建 GitHub 仓库并完成首次 push。
2. 在仓库中启用 GitHub Pages，或配置 Cloudflare Pages 与部署 token。
3. 首次 Actions 运行后核对日志：采集、校验、分级、生成、部署每一步退出码。
4. 人工复核 Open WebUI LICENSE / LICENSE_NOTICE 条款后，再决定是否转为可自动更新源。
5. 线上页面发布后，逐页复核线上额度、许可证、链接、最后核验时间与 JSON 一致。
6. 将 `BASE_URL` 从占位域名 `https://example.com` 替换为正式线上域名。

## 本轮已修正的流水线问题

- 分级脚本跳过空 JSON 或非工具 JSON，避免备份目录中的记录文件导致解析失败。
- 分类 URL 使用独立 `category_slug`，避免中文分类名进入 URL。
- CI 工作流先保存基线数据，再采集和分级，避免旧版本与新版本同目录导致无法 diff。
- 生成脚本输出真实静态 HTML，而不是仅保留模板占位文件。
