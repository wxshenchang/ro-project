# Codex 与 AGY 轮流开发

项目只设两个开发席位。首次由 Codex 接任务，下一单交给 AGY，之后按任务交替。原来的 00 至 09 是岗位分类，每个岗位都有两边对应的固定型号，见 policy.json。Codex 使用 Astra 6.3 或 Luna 6，AGY 使用 Neon 或 Hydrogen。

在主工作区运行以下命令。查看轮次不会消耗模型额度。

```bash
python3 agents/dispatch.py --status
python3 agents/dispatch.py 08 --status
printf '%s\n' '请根据以下脱敏的改动整理回归测试用例……' | python3 agents/dispatch.py 08
```

- 同一时间只运行一单，后来的调用等待项目锁，拿到锁后才确定平台。可选第二个参数只能核对本轮型号，不能强制插队。
- 轮次保存在 runtime/logs/rotation.json。实际发起的命令即使超时、失败或触发限额，也会交棒，不会自动把同一份任务再发一次。空任务、错误型号或 CLI 未能启动不占轮次。日志在 runtime/logs/dispatch.jsonl，不保存提示词和回答。
- 两边沿用只读候选方案模式，由主会话复核并集成。接手时提供已脱敏的最新变更与待验证项。工作树分别是 .worktrees/codex 和 .worktrees/agy。新克隆可用 `git worktree add -b worker/codex .worktrees/codex main` 和 `git worktree add -b worker/agy .worktrees/agy main` 创建。后续在工作树干净且上轮已集成时，用 `git -C .worktrees/codex merge --ff-only main` 同步，AGY 同理。
- 按任务轮换不会读取服务商剩余额度，也无法保证五小时内不触发限额。直接使用平台或当前主会话的消耗不受脚本控制。不要将密钥、玩家信息或商业资源作为任务输入。
