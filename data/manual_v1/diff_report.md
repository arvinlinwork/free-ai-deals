# 任务 2：采集结果与手工 JSON 对比报告

采集时间：2026-12-24 10:57（Asia/Shanghai）

## 采集结论

| 数据源 | parser_id | 自动化状态 | 说明 |
| --- | --- | --- | --- |
| OpenRouter | openrouter_pricing_v1 | 自动产出成功 | 从官方定价页 HTML 提取 50 requests/day、25+ free models、4 free providers |
| Ollama | ollama_github_v1 | 自动产出成功 | 从 README 和 LICENSE raw 文件提取项目描述、MIT License 标识和仓库链接 |
| Open WebUI | open_webui_github_v1 | 自动产出，但标记人工复核 | README/LICENSE 可自动读取；许可证多条款、品牌保留和二次使用限制需要发布前人工核对 |

## 关键字段对比

### OpenRouter

一致字段：
- `slug`: `openrouter`
- `free_offer.offer_type`: `free_tier`
- `free_offer.quota_value`: `50`
- `free_offer.quota_unit`: `requests`
- `free_offer.reset_cycle`: `daily`
- `claim_url`: `https://openrouter.ai/chat`
- `pricing.free_plan`: `true`
- `status`: `free_now`

差异：
- `eligibility`：自动版不再把“50 requests/day”写进资格说明，额度数字放在 `quota_value`。
- `notes`：自动版补入页面提取到的“25+ free models、4 free providers”。
- `checked_at` / `last_verified_at`：更新为本次采集时间。

### Ollama

一致字段：
- `slug`: `ollama`
- `free_offer.offer_type`: `open_source_free`
- `free_offer.quota_value`: `null`
- `free_offer.quota_unit`: `unknown`
- `claim_url`: GitHub 仓库
- `pricing.free_plan`: `true`
- `status`: `free_now`

差异：
- `eligibility`：自动版从 LICENSE raw 文件读取首行，标注 `MIT License`。
- `alternatives` 顺序变化，不影响数据含义。
- `checked_at` / `last_verified_at`：更新为本次采集时间。

### Open WebUI

一致字段：
- `slug`: `open-webui`
- `free_offer.offer_type`: `open_source_free`
- `free_offer.quota_value`: `null`
- `free_offer.quota_unit`: `unknown`
- `claim_url`: GitHub 仓库
- `pricing.free_plan`: `true`
- `status`: `free_now`

差异：
- `eligibility`：自动版从 LICENSE raw 文件读取首行 `Open WebUI License`，并标注功能描述与二次使用条款需要人工复核。
- `notes`：自动版补入 README 中识别到的 Ollama、OpenAI 兼容 API 信息。
- `alternatives` 顺序变化，不影响数据含义。
- `checked_at` / `last_verified_at`：更新为本次采集时间。

## 异常与边界

- GitHub API 当前从脚本环境返回 403，因此未调用 `api.github.com`；改为读取 GitHub  raw README/LICENSE 文件，未解析 HTML 仓库主页。
- Open WebUI 不列为完全自动化可发布源；其 README 描述可自动提取，LICENSE_NOTICE 条款需人工复核后再进入正式发布。
- 本地 `validate.py` 已通过；`generate_pages.py` 已生成 3 个单工具页占位和聚合页清单。
