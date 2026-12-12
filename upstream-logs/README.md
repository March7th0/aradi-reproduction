# upstream-logs · 出处说明

本目录中的 6 个 `.log` 文件**来自 MiniMax 官方开源仓库**，不是本仓库的复现产物：

- 出处：`MiniMax-AI/Research` → `Cryptography/ARADI/artifacts/logs/`
- 许可：Apache License 2.0（MiniMax 自撰材料），见 `../vendor/minimax-research-aradi/LICENSE`
- 用途：作为上游作者预生成的参考基线（`run_demo.log` 为 5R–8R 演示，`run_full.log` 为全量统计基准等）

**我自己这次复现的运行输出在上一级 `../logs/` 目录**，文件名前缀为 `01`–`07`，由 `../scripts/reproduce.ps1` 生成。

两者不要混淆：引用复现结论时只引用 `../logs/`。