# 任务 4A 首次真实部署记录（2026-12-24）

## 远程仓库

- 仓库：https://github.com/arvinlinwork/free-ai-deals
- 分支：`main`
- 可见性：public
- 默认分支：`main`
- 远程推送：已完成，首次提交 `cdb7f23`，部署提交 `a5d8958`。

## GitHub Actions 运行

- 运行记录：https://github.com/arvinlinwork/free-ai-deals/actions/runs/51565142068
- 触发方式：push 到 `main`
- 状态：success
- 开始时间：2026-12-24T10:24:59Z
- 结束时间：2026-12-24T10:25:35Z
- 总耗时：约 36 秒

### 步骤结果

| Job | 结论 | 耗时 | 说明 |
| --- | --- | --- | --- |
| build | success | 约 8 秒 | Checkout、Python 3.12、保存 baseline、采集、校验、分级、生成静态页、上传 Pages artifact 均通过。 |
| deploy | success | 约 10 秒 | GitHub Pages 部署完成。 |

### 流水线步骤

1. Checkout：成功。
2. Setup Python 3.12：成功。
3. Preserve baseline data：成功。
4. Collect source data：成功。
5. Validate structured data：成功。
6. Classify changes for PR gate：成功。
7. Generate static pages：成功。
8. Upload Pages artifact：成功。
9. Deploy to GitHub Pages：成功。

### 非阻断告警

- Actions 提示部分 action 当前基于 Node.js 20，runner 强制使用 Node.js 24；未影响本次构建和部署。
- Cloudflare Pages 未接入；本次先使用 GitHub Pages 完成首次真实闭环。

## 线上地址

- 首页：https://arvinlinwork.github.io/free-ai-deals/
- 单工具页：
  - https://arvinlinwork.github.io/free-ai-deals/tools/openrouter/
  - https://arvinlinwork.github.io/free-ai-deals/tools/ollama/
  - https://arvinlinwork.github.io/free-ai-deals/tools/open-webui/
- 聚合页：https://arvinlinwork.github.io/free-ai-deals/free-now/
- Sitemap：https://arvinlinwork.github.io/free-ai-deals/sitemap.json

## 线上核对结果

### 单工具页

| 页面 | HTTP | 名称 | canonical | SEO title/description | claim URL | JSON-LD | 最后核验时间 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OpenRouter | 200 | 是 | 是 | 是 | 是 | 是 | 页面显示 CI 采集时间 | 通过 |
| Ollama | 200 | 是 | 是 | 是 | 是 | 是 | 页面显示 CI 采集时间 | 通过 |
| Open WebUI | 200 | 是 | 是 | 是 | 是 | 是 | 页面显示 CI 采集时间 | 通过 |

说明：线上由 Actions 重新执行采集，因此页面上的最后核验时间为 CI 运行时间，与本地后续复跑记录不同；这是预期行为。

### 关键内容

- OpenRouter 页面显示：免费额度 `50 requests`，重置周期 `daily`，适用条件为免费账户；官方定价页 Free 档。
- Ollama 页面显示 MIT License 对应的自部署项目信息，无云端额度数字。
- Open WebUI 页面保留人工复核提示：多许可证、品牌保留条款和再分发条件需人工合规复核；页面披露已说明以官方 LICENSE/LICENSE_NOTICE 为准。

### 聚合页与 noindex

| 页面 | HTTP | 工具数 | 索引规则 | 是否进入 sitemap |
| --- | --- | --- | --- | --- |
| `/free-now/` | 200 | 3 | 可索引 | 是 |
| `/limited/` | 200 | 0 | `noindex, follow` | 否 |
| `/new/` | 200 | 0 | `noindex, follow` | 否 |
| `/category/api-aggregator/` | 200 | 1 | `noindex, follow` | 否 |
| `/category/local-models/` | 200 | 1 | `noindex, follow` | 否 |
| `/category/self-hosted-ui/` | 200 | 1 | `noindex, follow` | 否 |

Sitemap 仅包含首页、3 个单工具页和 `/free-now/`；noindex 页面未进入 sitemap。

## 权限与分支配置

- 工作流默认权限：`write`
- 可批准 PR 评审：是
- `main` 分支保护：未开启（按任务 4A 阶段建议，待 4B PR 分级验证完成后再评估保护规则）。

## 分级行为说明

本次为 push 触发的首次部署，未构造真实 PR。Actions 中分级脚本执行通过；本地基线对比结果为：OpenRouter、Ollama `auto_merge`，Open WebUI `needs_review`。真实 PR 上下文内的自动合并、PR 标注和分支保护行为留待任务 4B 验证。

## 仍需处理

- Open WebUI 许可证、品牌保留和再分发限制仍需具备法律判断能力的人员复核。
- Cloudflare Pages 迁移未完成：当前控制台触发安全验证且未配置 API Token；GitHub Pages 已作为首个可访问线上环境。
- 任务 5 所需的 4 类真实 PR 场景尚未构造。
