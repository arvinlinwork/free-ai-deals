# 任务 4B PR 分级闸门验证记录（2026-12-24）

## 目标

在真实 GitHub PR 环境中验证四类闸门行为：常规小变动可自动合并；新增工具、额度大幅变化、链接风险必须人工复核。PR 事件只运行 `pr-gate`，不触发 `build` 和 `deploy`；`push` 到 `main` 才执行构建与 GitHub Pages 部署。

## 本轮修复

1. **未变化的人工复核源不再阻断整体自动合并**
   - 初始 PR-1 的 OpenRouter 单项为 `auto_merge`，但 Open WebUI 原有人工复核标记导致整体 `auto_merge=false`。
   - 已调整 `scripts/classify_changes.py`：只有新增人工复核标记才触发人工复核；旧版本已存在且未变化的复核标记不阻断常规 PR。
   - 提交：`fix: 未变化的人工复核源不阻断自动合并`。

2. **兑换链接和引流链接纳入人工复核**
   - `free_offer.claim_url`、`affiliate_url` 发生变化时，闸门输出链接风险原因，不能自动合并。
   - 提交：`fix: 兑换与引流链接变化纳入人工复核闸门`。

## 真实 PR 验证结果

| PR | 场景 | 期望行为 | Actions 运行 | 分级结果 | 自动合并 | 最终处理 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [#1](https://github.com/arvinlinwork/free-ai-deals/pull/1) | OpenRouter 标签补充一个词，常规小变动 | 结构化校验通过后自动 squash 合并 | [51567165223](https://github.com/arvinlinwork/free-ai-deals/actions/runs/51567165223) | OpenRouter `auto_merge`；整体 `auto_merge=true` | 是，自动合并 | 已合并，merge commit `75259cd` | 通过 |
| [#2](https://github.com/arvinlinwork/free-ai-deals/pull/2) | 新增测试候选工具 | `needs_review`，不自动合并 | [51567533410](https://github.com/arvinlinwork/free-ai-deals/actions/runs/51567533410) | 新增工具 `needs_review`；整体 `auto_merge=false` | 否，跳过自动合并 | 验证后关闭，未合并 | 通过 |
| [#3](https://github.com/arvinlinwork/free-ai-deals/pull/3) | OpenRouter 额度 50 → 80，变化率 60%，超过 20% 阈值 | `needs_review`，不自动合并 | [51567678278](https://github.com/arvinlinwork/free-ai-deals/actions/runs/51567678278) | 额度超阈值 `needs_review`；整体 `auto_merge=false` | 否，跳过自动合并 | 验证后关闭，未合并 | 通过 |
| [#4](https://github.com/arvinlinwork/free-ai-deals/pull/4) | 兑换链接改为不可达域名示例 | `needs_review`，不自动合并 | [51567829800](https://github.com/arvinlinwork/free-ai-deals/actions/runs/51567829800) | 兑换链接变化 `needs_review`；整体 `auto_merge=false` | 否，跳过自动合并 | 验证后关闭，未合并 | 通过 |

## 各 PR 闸门明细

### PR-1：常规小变动

- 分支：`pr-1-routine-tag`
- PR 状态：`MERGED`
- 合并时间：2026-12-24T10:37:52Z
- 闸门结论：`pr-gate` 成功；`build`、`deploy` 在 PR 事件中按条件跳过。
- 分级原因：常规字段变动，硬性校验通过后可自动合并。
- 自动合并命令：`gh pr merge "$PR_NUMBER" --auto --squash`。

### PR-2：新增工具

- 分支：`pr-2-new-tool`
- PR 状态：`CLOSED`，未合并。
- 分级原因：新增工具，需人工确认数据源、额度和链接。
- 说明：测试 JSON 使用 `example.com` 示例地址，仅用于闸门验证；正式收录前必须补充真实官方来源和链接核验。

### PR-3：额度变化超阈值

- 分支：`pr-3-quota-change`
- PR 状态：`CLOSED`，未合并。
- 分级原因：额度变化超过 20%，需人工确认。
- 对比字段：`quota_value` 从 `50` 到 `80`，变化率 `60%`。

### PR-4：链接风险

- 分支：`pr-4-broken-link`
- PR 状态：`CLOSED`，未合并。
- 分级原因：兑换链接发生变化，需人工确认链接风险。
- 对比字段：`claim_url` 从 OpenRouter 聊天页改为 `https://example.invalid/pr-4-broken-link`。

## 仓库清理

- PR-1 合并后，远程与本地分支已删除。
- PR-2、PR-3、PR-4 验证完成后已留言说明并关闭，远程与本地测试分支已删除。
- `main` 不保留测试候选工具、测试额度数字和测试失效链接。

## 未完成事项

- `main` 分支保护尚未开启：4B 闸门行为已在无保护状态验证；后续可再加保护规则并复测自动合并。
- 当前 CI 默认未对 URL 做可达性检查；结构化校验只确认 URL 形态，链接可达性需要在后续正式收录流程中加 `--check-urls` 或接入定时链接巡检。
- Cloudflare Pages 迁移、Open WebUI 合规复核仍按 4A 记录保留为后续事项。
