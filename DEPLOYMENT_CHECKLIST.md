# 部署检查清单

## 已完成

- [x] 3 个真实数据源 JSON 已由 `scripts/collect.py` 产出。
- [x] `scripts/validate.py data/tools` 本地结构化校验通过。
- [x] `scripts/classify_changes.py` 已完成真实 PR 闸门验证；未变化的人工复核源不单独阻断常规 PR。
- [x] `scripts/generate_pages.py` 生成单工具页、聚合页、分类页、订阅/推广位占位和 sitemap。
- [x] noindex 页面未进入 sitemap；少于 5 个工具未生成对比榜单页。
- [x] Open WebUI LICENSE/LICENSE_NOTICE 已人工复核，置信度调整为 0.55。
- [x] GitHub 远程仓库已创建，main 分支已推送。
- [x] Actions 工作流权限已设为写权限。

## 当前部署方式

当前使用 GitHub Pages：

- 仓库：`https://github.com/arvinlinwork/free-ai-deals`
- 线上域名：`https://arvinlinwork.github.io`
- 子路径：`/free-ai-deals`
- 构建产物目录：`dist`
- 工作流：`.github/workflows/collect-build-deploy.yml`

## 首次真实部署核对

1. push 后观察 Actions：采集、校验、分级、生成、部署。
2. 访问首页：`https://arvinlinwork.github.io/free-ai-deals/`。
3. 访问 3 个单工具页：
   - `/free-ai-deals/tools/openrouter/`
   - `/free-ai-deals/tools/ollama/`
   - `/free-ai-deals/tools/open-webui/`
4. 访问聚合页：`/free-ai-deals/free-now/`。
5. 逐页核对名称、额度、canonical、SEO 标题/描述、claim URL、最后核验时间、JSON-LD。
6. 确认 sitemap 使用正式域名，且 noindex 页面未进入 sitemap。

## 后续可选迁移到 Cloudflare Pages

Cloudflare 控制台当前触发安全验证且未配置 API Token；GitHub Pages 先用于完成首次真实闭环。后续如迁移：

1. 登录 Cloudflare 并创建 Pages 项目 `free-ai-deals`。
2. 配置 GitHub 仓库连接，输出目录为 `dist`。
3. 在 GitHub Secrets 配置 `CLOUDFLARE_API_TOKEN`、`CLOUDFLARE_ACCOUNT_ID`。
4. 将工作流部署步骤从 `actions/deploy-pages@v4` 切换为 Cloudflare Pages Action。
5. 更新 `FREE_AI_DEALS_BASE_URL` 与 `FREE_AI_DEALS_BASE_PATH`。

## 未决事项

- Open WebUI 的许可证、品牌保留和再分发限制仍需具备法律判断能力的人员做上线前复核。
- CI 默认未开启 URL 可达性检查；本地 `--check-urls` 已通过，定时链接巡检列为后续增强。
