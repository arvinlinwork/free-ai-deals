# 成品收尾完善记录（2026-12-25）

## 本次改动

- 补充首页、工具详情页、聚合页的基础 CSS、导航和页脚。
- 首页与聚合页使用工具摘要卡片；工具详情页保留免费额度卡、领取步骤、价格/计划、短说明、替代工具和披露信息。
- 替代工具按 `slug` 映射显示工具名称，不再直接显示 slug。
- 工具页 JSON-LD 使用原始 JSON 输出，不再做 HTML 转义。
- 页面生成新增 `robots.txt`，并在其中引用正式 sitemap。
- 首页与详情页预留推广位、邮件订阅入口；未接入第三方服务前不保存邮箱地址，也不展示未核验广告。

## 本地校验

| 校验项 | 命令 | 结果 |
| --- | --- | --- |
| Python 语法 | `python -m py_compile scripts/*.py` | 通过 |
| 结构化校验 | `python scripts/validate.py data/tools` | 通过，3 个工具文件 |
| URL 可达性 | `python scripts/validate.py data/tools --check-urls` | 通过，3 个工具文件 |
| 变更分级 | `python scripts/classify_changes.py --old-dir HEAD 基线 --new-dir data/tools` | `auto_merge=true` |
| 静态生成 | `FREE_AI_DEALS_BASE_URL=https://arvinlinwork.github.io FREE_AI_DEALS_BASE_PATH=/free-ai-deals python scripts/generate_pages.py` | 通过 |

## PR 闸门与部署

- 页面完善 PR：https://github.com/arvinlinwork/free-ai-deals/pull/6
  - 标题：`feat: 完善静态页成品与 SEO 占位入口`
  - PR 闸门运行：`51698987877`，结论 success；`pr-gate` 通过，`post-merge` 成功 squash 合并。
  - main 构建部署运行：`51699267308`，结论 success；`build` 与 `deploy` 均完成。
  - 合并提交：`a1ba4e63854784eccb24c122bf07b348bdf1941d`
- 流水线自动触发 PR：https://github.com/arvinlinwork/free-ai-deals/pull/10
  - 标题：`fix: post-merge 补充 actions 权限`
  - 目标：approved PR 由 post-merge 合并后自动触发 main 的 build/deploy。
  - PR 闸门运行：`51700369961`，结论 success；`pr-gate` 通过，`post-merge` 成功 squash 合并。
  - 自动拉起的 main 构建部署运行：`51700435662`，结论 success；`build` 与 `deploy` 均完成。
  - 最终合并提交：`58b80b04371f7632b5bfe23c586c07722d6126a8`
- 已删除所有临时收尾分支。

## 线上核对

| 页面 | HTTP | 核对结果 |
| --- | --- | --- |
| 首页 `/free-ai-deals/` | 200 | 导航、工具摘要卡片、推广位占位、订阅占位、页脚正常 |
| 当前可免费 `/free-now/` | 200 | 3 个工具摘要卡片正常，进入 sitemap |
| OpenRouter `/tools/openrouter/` | 200 | 额度、claim URL、替代工具、JSON-LD 和来源链接正常 |
| Ollama `/tools/ollama/` | 200 | 开源自部署信息、替代工具和披露正常 |
| Open WebUI `/tools/open-webui/` | 200 | 保留许可证人工复核提示，未视为宽松开源许可 |
| `/robots.txt` | 200 | 允许抓取并引用正式 sitemap |
| `/sitemap.json` | 200 | 包含首页、3 个工具页和 `/free-now/` |

### noindex 页面

| 页面 | HTTP | 索引规则 | 是否进入 sitemap |
| --- | --- | --- | --- |
| `/limited/` | 200 | `noindex, follow` | 否 |
| `/new/` | 200 | `noindex, follow` | 否 |
| `/category/api-aggregator/` | 200 | `noindex, follow` | 否 |
| `/category/local-models/` | 200 | `noindex, follow` | 否 |
| `/category/self-hosted-ui/` | 200 | `noindex, follow` | 否 |

## 仍保留的后续事项

- Open WebUI 的许可证、品牌保留和再分发限制，仍需具备法律判断能力的人员做最终复核。
- CI 默认未开启 URL 可达性检查；本地 `--check-urls` 已通过，定时链接巡检列为后续增强。
- Cloudflare Pages 尚未接入；当前线上托管在 GitHub Pages。
- 邮件订阅与付费推广位需在形成流量基线后接入真实第三方服务。
