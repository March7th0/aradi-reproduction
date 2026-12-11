# aradi-reproduction · ARADI 公开 artifact 的独立复现

独立复现 MiniMax 官方开源仓库 `MiniMax-AI/Research` 中 `Cryptography/ARADI` 公开 artifact 的密码分析结果：**5 / 6 / 7 轮 ARADI 的 256-bit 主密钥恢复全部成功**；8 轮与 9 轮的 C99 攻击因本机无 C 编译器未运行，本仓库对这两项不作任何声称。

> Independent reproduction of the publicly released ARADI cryptanalysis artifacts. Everything runs locally, on public materials only. No new attack is claimed here.

## 1. 被复现的对象

| 项 | 内容 |
| --- | --- |
| 目标密码 | ARADI，NSA 2024 年发布的 16 轮低延迟分组密码，128-bit 分组 / 256-bit 密钥（IACR ePrint 2024/1240） |
| 复现材料 | MiniMax 开源仓库 `MiniMax-AI/Research` → `Cryptography/ARADI/artifacts`，随论文《Integral Cryptanalysis of ARADI》一同发布的自包含 Python 3 + C99 实现 |
| 攻击类型 | 积分分析、正交岛级联 MITM、子立方剥离、FHT 内核，均为公开算法 |
| 官方声称 | 5R–8R 主密钥恢复，9R–12R 代数与复杂度审计 |

本仓库**不含任何新攻击**，只记录一次对公开材料的独立复现与验证过程。

## 2. 运行环境

| 项 | 值 |
| --- | --- |
| 平台 | Windows 11 x64（win32 10.0.26300） |
| Python | 3.13.5 |
| numpy | 2.4.2 |
| 并行 | 单核（`OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS` / `MKL_NUM_THREADS` 均为 1） |
| C 编译器 | **无**（gcc / cc 均不存在），8 轮与 9 轮 C99 攻击未运行 |
| 随机种子 | `20260409`，与上游 `run.sh` 默认一致 |

## 3. 复现方式

```powershell
pwsh -File scripts/reproduce.ps1
```

脚本会稀疏克隆官方仓库到 `Research/`（只取 `Cryptography/ARADI`），依次运行 5 个 Python 入口，把原始输出写入 `logs/`。

Linux / macOS 可直接用上游官方入口：`cd Research/Cryptography/ARADI/artifacts && bash run.sh --demo`

## 4. 复现结果

本次运行的原始输出在 `logs/`；上游自带参考日志在 `upstream-logs/`（出处见该目录说明，非本次产物）。

| 阶段 | 数据复杂度 | 恢复对象 | 本次结果 | 上游声称 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 官方测试向量 | 21 组 NSA 向量 | — | 17/17 轮密钥、16/16 中间态、密文一致 | 一致 | 复现 |
| 5 轮 | 6 CP | 128-bit K^(5) | 25/25（100%），严格唯一解 19/25 | 100% | 复现 |
| 5 轮 | 4 CP | 256-bit 主密钥 | 2/2（100%），0.07–0.09 s/次 | 约 16.0 s（SAT 路径） | 结果一致，求解路径不同 |
| 6 轮 | 48 CP | 256-bit 主密钥 | 2/2（100%），0.10 s/次，数据量较 2025/1227 少 32 倍 | 约 2.4 s | 复现 |
| 7 轮 | 3,072 CP | 256-bit 主密钥 | 2/2（100%），4.37–4.38 s/次 | 约 3.5 s | 复现 |
| 8 轮 | 90,112 CP | 256-bit 主密钥 | 未运行（无 C 编译器） | 约 6.0 s | 未验证 |
| 9 轮 | 2^22.32 CP | 联合 WHT 内核 | 未运行（无 C 编译器） | — | 未验证 |

同时复现的代数层结论（`logs/01`、`logs/05`）：

- 线性层 involution 性质、L_3 正交性与 8 个 4 列正交岛：全部通过
- 对 LATINCRYPT 2025（ePrint 2025/1443）第 6.2 节的 20-CP 盲列审计：确认最大覆盖 24/32 列，单批 20-CP 无法恢复 K^(5)
- 6 轮 48-CP 解析证书：198 条通用方程（99 row x + 99 row z），9,900 次检查 0 违例
- 缓解方案 L_3' 与 L_3''：把 48-CP 攻击的 annihilator 降到 96 < 128，攻击被中和

## 5. 与上游声称值的差异（诚实说明）

1. **5 轮 4-CP 的求解路径不同**：上游用 `pycryptosat` 做 SAT 求解（官方声称约 16.0 s）；本机未安装 pycryptosat，脚本自动改走「4 层子空间 + 256 条密钥调度方程直接验证」的等价路径，耗时 0.07–0.09 s。恢复出的 256-bit 主密钥与真值完全一致，但求解路径不同，因此不计为对 SAT 路径的复现。
2. **8 轮与 9 轮未验证**：本机没有 C 编译器，这两项根本没有运行，本仓库不对其结果作任何声称。
3. **耗时不可直接横向比较**：6 轮上游称约 2.4 s、本次 0.10 s，7 轮上游称约 3.5 s、本次 4.38 s。差异来自硬件、numpy 版本与编译选项（上游固定单线程并关闭 BLAS 多线程），不代表结果更好或更差。

## 6. 目录结构

```
logs/                              本次运行的原始输出（01–05）
upstream-logs/                     上游 artifacts 自带参考日志（Apache-2.0，出处 MiniMax-AI/Research）
vendor/minimax-research-aradi/     上游 Python 实现与 LICENSE 的原样副本（Apache-2.0）
scripts/reproduce.ps1              一键复现脚本（本仓库自有，MIT）
```

## 7. 合规与边界

- 全程在本地自建环境完成，只使用公开论文与官方开源 artifact；不针对任何未授权目标，不做网络扫描、探测或攻击。
- 不主张任何攻击的新颖性或所有权；成果归属原论文与 artifact 作者。
- 上游材料遵循其许可（MiniMax 自撰材料：Apache License 2.0，见 `vendor/minimax-research-aradi/LICENSE`）；本仓库自有内容（README、脚本、日志说明）采用 MIT，见 `LICENSE`。
