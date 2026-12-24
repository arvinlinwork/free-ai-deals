# 任务 1：真实数据源核验记录

核验时间：2026-12-24 10:53:52（Asia/Shanghai）

| 工具 | 类别 | 官网/来源 URL | 信息位置 | 解析类型 | 更新频率 | 核验结论 |
| --- | --- | --- | --- | --- | --- | --- |
| OpenRouter | API 聚合 | https://openrouter.ai/pricing | 定价页 Free 档表格：25+ 免费模型、4 个免费提供方、聊天/API 访问、50 requests/day | 静态页面可读，浏览器渲染后可取 | 按官方定价页和账号层级变化 | 本地结构化校验通过；免费请求数来自官方定价页 |
| Ollama | 本地模型运行 | https://github.com/ollama/ollama | GitHub 仓库首页、LICENSE 标识、README 主题 | 浏览器可读 GitHub 页面；后续可接 GitHub 静态页面/API | 随仓库提交和模型清单变化 | 本地结构化校验通过；开源可自部署，无云端额度数字 |
| Open WebUI | 自托管界面 | https://github.com/open-webui/open-webui | GitHub 仓库首页、LICENSE/LICENSE_NOTICE、self-hosted 主题、README 描述 | 浏览器可读 GitHub 页面；后续可接 GitHub 静态页面/API | 随仓库提交和依赖后端变化 | 本地结构化校验通过；自托管界面，无云端额度数字 |

## 本轮校验结果

- 已生成 3 份真实 JSON：`openrouter.json`、`ollama.json`、`open-webui.json`。
- `validate.py data/tools` 本地结构化校验通过。
- 暂未发现必须新增的 schema 字段；`quota_value = null` 已能表达“开源自部署、无云端额度”。
- 待后续任务验证：GitHub 页面是否可稳定用脚本解析，OpenRouter 定价表格字段是否会调整。

## Open WebUI 许可证人工复核（2026-12-24）

复核文件：`https://github.com/open-webui/open-webui` 仓库的 `LICENSE` 与 `LICENSE_NOTICE`。

- 仓库为分阶段多许可证：早期代码分别受 MIT、BSD 3-Clause 覆盖；较新代码受 Open WebUI License 约束。
- Open WebUI License 要求再分发保留版权、条款和免责声明；不得将版权方或贡献者姓名用于背书。
- 品牌名称、标识或界面标识在滚动 30 天内终端用户超过 50 人，或未取得版权方书面许可、未取得企业许可时，不得移除、遮蔽或替换。
- 结论：Open WebUI 不能按宽松开源项目处理；本站保留 `needs_review`，`confidence` 调整为 0.55，disclosure 已补充许可证与品牌限制提示。正式上线前仍建议由具备法律判断能力的人员复核具体使用场景。
