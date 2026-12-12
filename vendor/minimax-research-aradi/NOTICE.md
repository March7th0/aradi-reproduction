# NOTICE

本目录下的文件是 **MiniMax 官方开源仓库** `MiniMax-AI/Research`（路径 `Cryptography/ARADI/artifacts/`）中
`aradi_ref.py`、`attack_5r_lowdata.py`、`attack_6r_48cp.py`、`attack_7r_fht.py`、
`attack_8r_mitm.c`、`attack_9r_nested_fht.c` 的**原样副本**，未作修改。

- 上游仓库：`https://github.com/MiniMax-AI/Research`
- 上游许可：Apache License 2.0（MiniMax 自撰材料），全文见本目录 `LICENSE`
- 版权：Copyright (C) 2026 MiniMax

Apache License 2.0 允许再分发，条件是保留许可声明、版权声明与修改说明；本目录文件未作修改，因此不涉及修改说明。

保留这些副本只是为了让复现脚本在离线环境下也能运行；`scripts/reproduce.ps1` 默认从上游仓库现取，行为一致。

## 副本校验（SHA-256 前 16 位）

| 文件 | 字节 | SHA-256 前缀 |
| --- | --- | --- |
| `aradi_ref.py` | 17,826 | `68DABFB62F781D10` |
| `attack_5r_lowdata.py` | 39,859 | `97B5AF306F00C179` |
| `attack_6r_48cp.py` | 18,479 | `DE6758FCB28821BA` |
| `attack_7r_fht.py` | 15,735 | `DF0E7487EC7B531F` |
| `attack_8r_mitm.c` | 33,262 | `60EDB5CE5E149DAA` |
| `attack_9r_nested_fht.c` | 28,477 | `8A1C07E2056440C2` |

SHA-256 按**提交态**内容（LF 行尾）计算。Windows 工作区因 `core.autocrlf=true` 会显示成 CRLF，字节数与哈希因此不同，内容一致。

这两个 C99 文件在 Windows 工具链上编译 8 轮时需要 `scripts/aradi_win_shim.h`（本仓库自有，MIT）；
该头文件通过 `-include` 在源文件第一行之前注入，**不修改上游源码本身**。详见仓库 README §5.3。
