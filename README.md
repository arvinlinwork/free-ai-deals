# Free AI Deals：AI 免费额度与开源工具聚合站

基于 DeepSeek《副业》问答结论搭建的垂直 AI 免费额度、免费计划和开源自托管工具聚合静态 SEO 站。

## 路线定稿

做一个垂直“AI 免费额度/福利聚合”静态 SEO 站：GitHub Actions 定时采集 → 标准化 JSON → 自动生成单工具页与聚合页 → GitHub Pages 部署（Cloudflare Pages 为后续可选迁移目标）；PR 分级闸门控制质量；页面只展示已核验的工具信息与邮件订阅入口，不展示佣金、联盟、推广或广告承诺。

## 目录结构

```text
free-ai-deals/
├─ schema/tool.schema.json
├─ data/tools/
├─ data/manual_v1/
├─ scripts/
│  ├─ collect.py
│  ├─ generate_pages.py
│  ├─ validate.py
│  └─ classify_changes.py
├─ src/templates/
│  ├─ ToolPage.astro
│  └─ AggregatePage.astro
├─ .github/workflows/collect-build-deploy.yml
└─ README.md
```

## 数据原则

- 额度、价格、链接、状态必须结构化；AI 只写短说明，不编造额度。
- 单工具页：卡片 + 120–500 字短说明。
- 聚合页：同一份 JSON 按类别、限免、新收录、榜单维度生成。
- 聚合页少于 3 个工具时 noindex；少于 5 个不生成对比榜单页。
- 当前收录 10 个工具，覆盖聊天助手、API 与开发者、本地推理、自托管应用 4 个分类。

## 本地校验

```bash
# 采集真实数据源（--dry-run 只打印不写文件）
python scripts/collect.py --dry-run
python scripts/collect.py

# 本地结构化校验
python scripts/validate.py data/tools

# 如需检查链接可达性（CI 或上线前使用）
python scripts/validate.py data/tools --check-urls

# 生成静态页、聚合页清单和 sitemap 清单；线上域名/子路径通过环境变量注入
FREE_AI_DEALS_BASE_URL=https://arvinlinwork.github.io FREE_AI_DEALS_BASE_PATH=/free-ai-deals python scripts/generate_pages.py

# 对比新旧数据，判断自动合并或人工 review
python scripts/classify_changes.py --old-dir old/ --new-dir data/tools
```

## 自动校验与 PR 闸门

### 硬性校验

1. JSON Schema 字段完整。
2. slug 唯一、全小写 kebab-case。
3. website、claim_url、source.url 为有效 URL。
4. quota_value 为数字时落在 0–100000。
5. expires_at 已过期但 status 不是 expired，直接失败。
6. claim_steps 1–6 条，不能包含 TODO、待补充等占位词。
7. short_description 120–500 字，不能出现“保证免费”“永久免费”等无来源绝对化表述。
8. source.checked_at 超过 72 小时，标记需人工确认，不自动合并。
9. 同名或同 website 重复，直接失败。

### 分级触发

| 变更类型 | 处理 |
| --- | --- |
| 常规字段小变动、校验全通过 | 自动 merge |
| 新增工具或新增数据源 | 开 PR 人工 merge |
| 额度变化超过 20% | 开 PR |
| 价格变化超过 20% | 开 PR |
| 链接失效或来源超过 72 小时 | 人工确认 |

## 第 1 周执行清单

1. 建仓库，放入 `tool.schema.json` 和示例 JSON。
2. 完善 `validate.py`，先跑通硬性校验。
3. 实现 `ToolPage.astro` 与 `AggregatePage.astro` 模板。
4. 配置 GitHub Actions：采集 → 校验 → 生成静态页 → GitHub Pages 部署；Cloudflare Pages 作为后续可选迁移目标。
5. 第 1 天先上线工具信息页与邮件订阅入口占位。
6. 用 2–3 个真实数据源跑通“采集 → 校验 → PR → 合并 → 部署”闭环。

## 当前进度

- 早期闭环：本地采集 → 校验 → 分级 → 静态页生成 → GitHub 仓库 → GitHub Pages 部署已跑通，历史记录见 `logs/` 目录。
- 当前收录 10 个已核验工具：Claude、HuggingChat、OpenRouter、Groq、Ollama、llama.cpp、LocalAI、Open WebUI、LibreChat、AnythingLLM。
- 页面已包含首页、分类总览、4 个分类页、榜单/对比清单、3 个选型指南页、咨询代跑说明页、单工具详情页和当前可免费聚合页。
- 新增工具与既有分类调整按 PR 分级规则进入人工复核；本地结构化校验与 URL 可达性校验已通过。
- 流量路径评估见 `logs/traffic-paths-2026-12-25.md`；国内服务型验证计划见 `logs/monetization-plan-2026-12-26.md`，同类服务原始数据记录表见 `logs/market-validation-template.csv`。
- 国内冷启动分发执行手册见 `logs/distribution-playbook-2026-12-26.md`，外部发布记录见 `logs/distribution-log.csv`。

## 线上地址

- 首页：https://arvinlinwork.github.io/free-ai-deals/
- 分类总览：https://arvinlinwork.github.io/free-ai-deals/categories/
- 选型指南：https://arvinlinwork.github.io/free-ai-deals/guides/
- 咨询代跑：https://arvinlinwork.github.io/free-ai-deals/services/
- 榜单清单：https://arvinlinwork.github.io/free-ai-deals/compare/
- 当前可免费聚合页：https://arvinlinwork.github.io/free-ai-deals/free-now/
- 工具页：
  - https://arvinlinwork.github.io/free-ai-deals/tools/claude/
  - https://arvinlinwork.github.io/free-ai-deals/tools/huggingchat/
  - https://arvinlinwork.github.io/free-ai-deals/tools/openrouter/
  - https://arvinlinwork.github.io/free-ai-deals/tools/groq/
  - https://arvinlinwork.github.io/free-ai-deals/tools/ollama/
  - https://arvinlinwork.github.io/free-ai-deals/tools/llama-cpp/
  - https://arvinlinwork.github.io/free-ai-deals/tools/localai/
  - https://arvinlinwork.github.io/free-ai-deals/tools/open-webui/
  - https://arvinlinwork.github.io/free-ai-deals/tools/librechat/
  - https://arvinlinwork.github.io/free-ai-deals/tools/anything-llm/
- Sitemap：https://arvinlinwork.github.io/free-ai-deals/sitemap.json

## 后续优先级

- 优先按 5 小时/周、国内市场验证选型咨询与单工具代跑：先收集有效咨询问题，再决定是否扩大服务范围。
- 补充部署指南、FAQ、对比表格和工具替代清单，提升页面深度与长尾覆盖。
- 把 URL 可达性检查接入定时巡检；当前本地已支持 `validate.py data/tools --check-urls`。
- 接入轻量访问统计、咨询表单和邮件订阅后，按真实访问数据调整 SEO 与内容分发方向。
- 保留 Cloudflare Pages 或正式域名迁移选项；当前线上托管在 GitHub Pages。
- Open WebUI 许可证、品牌保留和再分发限制需由具备法律判断能力的人员最终复核。
