# 部署前检查清单

## 本地已完成

- [x] 3 个真实数据源 JSON 已由 `scripts/collect.py` 产出。
- [x] `scripts/validate.py data/tools` 本地结构化校验通过。
- [x] `scripts/classify_changes.py` 输出：OpenRouter、Ollama 自动合并；Open WebUI 人工复核。
- [x] `scripts/generate_pages.py` 生成单工具页、聚合页、分类页和 sitemap。
- [x] noindex 页面未进入 sitemap；少于 5 个工具未生成对比榜单页。
- [x] Open WebUI LICENSE/LICENSE_NOTICE 已人工复核，置信度调整为 0.55。
- [x] 本地 Git 已提交。

## 首次真实部署前需要完成

1. 创建 GitHub 公开或私有仓库，加入当前本地提交。
2. 在仓库 Settings → Actions → General 中开启读写权限。
3. 配置 GitHub Secrets：
   - `FREE_AI_DEALS_BASE_URL`：正式线上域名。
   - `CLOUDFLARE_API_TOKEN`：Cloudflare API Token。
   - `CLOUDFLARE_ACCOUNT_ID`：Cloudflare 账号 ID。
4. 在 Cloudflare Pages 创建项目 `free-ai-deals`，连接 GitHub 仓库；生产分支为 `main`，输出目录为 `dist`。
5. 首次 push 后观察 Actions：采集、校验、分级、生成、部署。
6. 线上核对首页、3 个单工具页和 `/free-now/` 的名称、额度、canonical、SEO 字段、JSON-LD、最后核验时间。
7. 确认 sitemap 使用正式域名，且 noindex 页面未被收录。

## 未决事项

- Open WebUI 的许可证、品牌保留和再分发限制仍需具备法律判断能力的人员做上线前复核。
- 目前没有 GitHub 登录态、远程仓库和 Cloudflare 凭证，真实 Actions 和线上 URL 尚未验证。
