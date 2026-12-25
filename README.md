# Free AI Deals 初版

基于 DeepSeek《副业》问答结论搭建的垂直 AI 免费额度/福利聚合静态 SEO 站骨架。

## 路线定稿

做一个垂直“AI 免费额度/福利聚合”静态 SEO 站：GitHub Actions 定时采集 → 标准化 JSON → 自动生成单工具页与聚合页 → GitHub Pages 部署（Cloudflare Pages 为后续可选迁移目标）；PR 分级闸门控制质量；联盟/CPS 为主变现，付费推广位为第二轴，邮件订阅做长期资产，广告联盟保底。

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
- 单工具页：卡片 + 200–500 字短说明。
- 聚合页：同一份 JSON 按类别、限免、新收录、榜单维度生成。
- 聚合页少于 3 个工具时 noindex；少于 5 个不生成对比榜单页。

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
3. website、claim_url、source.url、affiliate_url 为有效 URL。
4. quota_value 为数字时落在 0–100000。
5. expires_at 已过期但 status 不是 expired，直接失败。
6. claim_steps 1–6 条，不能包含 TODO、待补充等占位词。
7. short_description 120–500 字，不能出现“保证免费”“永久免费”等无来源绝对化表述。
8. disclosure 必须存在。
9. source.checked_at 超过 72 小时，标记需人工确认，不自动合并。
10. 同名或同 website 重复，直接失败。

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
5. 第 1 天同时上线联盟链接、邮件订阅入口、推广位免费试投入口。
6. 用 2–3 个真实数据源跑通“采集 → 校验 → PR → 合并 → 部署”闭环。

## 当前进度

- 任务 3：本地采集 → 校验 → 分级 → 静态页生成 → 本地访问闭环已跑通，记录见 `logs/task3-local-run-2026-12-24.md`。
- 任务 4A：远程 GitHub 仓库、GitHub Actions 构建部署和 GitHub Pages 线上闭环已跑通，记录见 `logs/task4a-deployment-2026-12-24.md`。
- 任务 4B：常规小变动、新增工具、额度超阈值、链接风险四类真实 PR 闸门已验证；PR-1、PR-5 常规变更合并，PR-2 至 PR-4 按预期人工复核后关闭；`main` 已开启并要求 `pr-gate` 状态检查，记录见 `logs/task4b-pr-gate-2026-12-24.md`。
- 本地结构化校验与 URL 可达性校验均已通过；首页、工具详情页、聚合页、分类页、订阅入口占位和推广位占位已生成。

## 线上地址

- 首页：https://arvinlinwork.github.io/free-ai-deals/
- 工具页：
  - https://arvinlinwork.github.io/free-ai-deals/tools/openrouter/
  - https://arvinlinwork.github.io/free-ai-deals/tools/ollama/
  - https://arvinlinwork.github.io/free-ai-deals/tools/open-webui/
- 聚合页：https://arvinlinwork.github.io/free-ai-deals/free-now/
- Sitemap：https://arvinlinwork.github.io/free-ai-deals/sitemap.json

## 后续优先级

- 正式收录前把 URL 可达性检查接入定时巡检；当前本地已支持 `validate.py data/tools --check-urls`。
- 保留 Cloudflare Pages 迁移选项；当前线上托管在 GitHub Pages。
- Open WebUI 许可证、品牌保留和再分发限制需由具备法律判断能力的人员最终复核。
