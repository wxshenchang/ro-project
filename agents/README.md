# 手动选择 Codex 或 AGY

平台由用户指定，可以连续使用同一平台。00 至 09 是岗位分类，各岗位只指定 Codex 型号和 AGY 模型系列，AGY 思考强度由用户手动选择，见 policy.json。Codex 使用 Astra 6.3 或 Luna 6，AGY 使用 Neon 或 Hydrogen。

在主工作区用 --status 查看配置，不消耗模型额度。派单时按需选用最后两条命令中的一条。

```bash
python3 agents/dispatch.py --status
python3 agents/dispatch.py 08 --status
printf '%s\n' '请根据以下脱敏的改动整理回归测试用例……' | python3 agents/dispatch.py 08 --platform codex
printf '%s\n' '请根据以下脱敏的改动整理回归测试用例……' | python3 agents/dispatch.py 08 "${AGY_MODEL:?请先按 agy models 手动选择完整型号}" --platform agy
```

- 省略 --platform 时拒绝派单。任务按项目锁串行执行，排队期间保留所选平台。使用 AGY 客户端时沿用用户选择。通过脚本调用 AGY 时，CLI 把强度写在型号中，因此第二个位置参数须由用户提供完整型号，缺失则不启动。Codex 的第二个参数仍可省略。
- 旧 rotation.json 已停用。任务成功、失败、超时或达到限额均不会触发转派或重试。日志在 runtime/logs/dispatch.jsonl，不保存提示词和回答。
- 两边沿用只读候选方案模式，由主会话复核并集成。接手时提供已脱敏的最新变更与待验证项。工作树分别是 .worktrees/codex 和 .worktrees/agy。新克隆可用 `git worktree add -b worker/codex .worktrees/codex main` 和 `git worktree add -b worker/agy .worktrees/agy main` 创建。后续在工作树干净且上轮已集成时，用 `git -C .worktrees/codex merge --ff-only main` 同步，AGY 同理。
- 调度器不会读取服务商剩余额度，也无法保证五小时内不触发限额。直接使用平台或当前主会话的消耗不受脚本控制。不要将密钥、玩家信息或商业资源作为任务输入。
