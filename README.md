# aradi-reproduction · ARADI 公开 artifact 的独立复现

独立复现 MiniMax 官方开源仓库 `MiniMax-AI/Research` 中 `Cryptography/ARADI` 公开 artifact 的密码分析结果：
**5 / 6 / 7 / 8 轮 ARADI 的 256-bit 主密钥恢复全部成功（2/2、2/2、2/2、10/10），9 轮联合 WHT 内核验证 20/20 通过**。
8 轮与 9 轮的 C99 攻击本次已在本机编译并运行。

> Independent reproduction of the publicly released ARADI cryptanalysis artifacts. Everything runs locally, on public materials only. No new attack is claimed here.

- **🌐 在线交互报告（GitHub Pages）**：[https://march7th0.github.io/aradi-reproduction/](https://march7th0.github.io/aradi-reproduction/)（含 v2.0 独立审计与重算结果）

## 30 秒看懂：它是什么、不是什么、有什么用

- **它是什么**：
  **两部分合在一起**：① 对 MiniMax 官方开源的 **ARADI 密码分析代码**（NSA 2024 年发布的轻量级分组密码）做了一次完整本地复现（5–8 轮密钥恢复全部跑通，9 轮内核验证通过）；② 在 `claim-verifier/` 里造了一个用 C99 写的**精确数学裁判**，专门批改大模型自己提出的密码分析猜想，看它是真算对了还是在瞎编。
- **它不是什么**：
  它**不是**新的密码学攻击论文（零新攻击声明），也不是用于破解现实系统的工具。
- **它有什么用**：
  把“AI 懂不懂密码分析”变成可以精确打对错的客观实验，并在 GitHub Actions 里直接编译运行 C99 精确引擎复核全部声明，防止 AI 汇报里掺水或虚报数字。

## 1. 被复现的对象

| 项 | 内容 |
| --- | --- |
| 目标密码 | ARADI，NSA 2024 年发布的 16 轮低延迟分组密码，128-bit 分组 / 256-bit 密钥（IACR ePrint 2024/1240） |
| 复现材料 | MiniMax 开源仓库 `MiniMax-AI/Research` → `Cryptography/ARADI/artifacts`，随论文《Integral Cryptanalysis of ARADI》一同发布的自包含 Python 3 + C99 实现 |
| 攻击类型 | 积分分析、正交岛级联 MITM、子立方剥离、FHT 内核，均为公开算法 |
| 官方声称 | 5R–8R 主密钥恢复，9R–12R 代数与复杂度审计 |

本仓库**不含任何新攻击**，只记录一次对公开材料的独立复现与验证过程。

本仓库的初版复现、精确引擎、采样管线与文档由人类研究者定方向与口径、AI 编程代理（MiniMax Code）实现；后续独立审计、$Z_{16}$ 移位轨道去重与单/双列事后诊断（`tools/analyze.py`）、本机路径清理及 GitHub Actions CI 由 Antigravity（Gemini Neon）完成（经人类研究者验收发布）。`claim-verifier/` 四臂采样的来源见 `claim-verifier/README.md` §7。

在此之上还有一个独立子项目 `claim-verifier/`：把「模型提出的 ARADI 差分声明」变成可精确判定的二值结果，并给出 2 轮 ARADI 在「输入差分至多 2 个活跃列」范围内的认证最优差分（5/512 = 2^-6.6781）。四个模型臂在同一份提示词下各采 20 个样本、共 800 条声明（798 条有效），754 条被证实、44 条被驳回、0 条无法判定（v1 计分与 $Z_{16}$ 移位去重事后诊断见 §8 与 `claim-verifier/README.md` §7/§10）。该子项目还带一个线性侧附加实验：2 轮 ARADI 的精确密钥平均线性容量在「输入掩码至多 2 个活跃列」范围内认证最优为 5/512 = 2^-6.6781（与差分最优数值相同但量纲不同），自检 2601 项 0 失败，6 个采样用例全部落在 99% 区间内；线性侧没有做模型声明采样。

## 2. 运行环境

| 项 | 值 |
| --- | --- |
| 平台 | Windows 11 x64（win32 10.0.26300） |
| Python | 3.13.5 |
| numpy | 2.4.2 |
| 并行 | 单核（`OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS` / `MKL_NUM_THREADS` 均为 1） |
| C 编译器 | `zig cc` 0.17.1（`pip install ziglang`，clang 后端 + mingw-w64 libc）；编译选项原样使用上游 `run.sh` 的 `-std=c99 -O3 -Wall -Wextra -march=native` |
| Windows 兼容头 | `scripts/aradi_win_shim.h`（仅 8 轮需要，理由见 §5.3） |
| 随机种子 | `20260409`，与上游 `run.sh` 默认一致 |

## 3. 复现方式

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\reproduce.ps1
```

（PowerShell 7 下 `pwsh -File scripts/reproduce.ps1` 同样可用；本机实测用的是 Windows PowerShell 5.1。）

脚本会稀疏克隆官方仓库到 `Research/`（只取 `Cryptography/ARADI`），依次运行 5 个 Python 入口与 2 个 C99 入口
（自动探测 `gcc` / `cc` / `clang` / `python -m ziglang cc`，并自动判断是否需要 Windows 兼容头），
把原始输出写入 `logs/`。

Linux / macOS 可直接用上游官方入口：`cd Research/Cryptography/ARADI/artifacts && bash run.sh --demo`

## 4. 复现结果

本次运行的原始输出在 `logs/`；上游自带参考日志在 `upstream-logs/`（出处见该目录说明，非本次产物）。

| 阶段 | 数据复杂度 | 恢复对象 | 本次结果 | 上游声称 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 官方测试向量 | 21 组官方向量（ePrint 2024/1240 Fig. 3.4 / 4.3 / 4.4） | — | Fig. 3.4：17/17 轮密钥、16/16 中间态、密文一致；Fig. 4.3 / 4.4：各 10/10 计数器块 + 解密往返；逆密钥调度 8/8 个 even_idx 精确恢复 | 一致 | 复现 |
| 5 轮 | 6 CP | 128-bit K^(5) | 25/25（100%），严格 6-CP 唯一解 19/25，均值 6.48 CP | 100% | 复现 |
| 5 轮 | 4 CP | 256-bit 主密钥 | 2/2（100%），0.07–0.08 s/次 | 约 16.0 s（SAT 路径） | 结果一致，求解路径不同 |
| 6 轮 | 48 CP | 256-bit 主密钥 | 2/2（100%），0.10 s/次，数据量较 2025/1227 少 32 倍 | 约 2.4 s | 复现 |
| 7 轮 | 3,072 CP | 256-bit 主密钥 | 2/2（100%），4.70–5.02 s/次（中位 4.86 s） | 约 3.5 s | 复现 |
| 8 轮 | 90,112 CP | 256-bit 主密钥 | **10/10（100%）**，在线求解均值 3.318 s（单核） | 10/10，均值 5.670 s（`run_full.log`；上游 README 写 ≈6.0 s） | 复现 |
| 9 轮 | 2^22.32 CP | 联合 WHT 内核 + 跨 shift 主密钥闭合 | **20/20（100%）**，均值 0.54 s | 20/20，均值 0.88 s（`attack_9r_20trials.log`） | 复现（内核级，见 §5.4） |

官方测试向量的 21 组由 `claim-verifier` 的自检逐条核对（`claim-verifier/src/vectors.h` 的 `ARADI_OFFICIAL_COUNT = 21`，取自上游 `aradi_ref.py`；该自检共 486 项、0 失败）；`logs/01` 核对的是 Fig. 3.4 的轮密钥 / 中间态 / 密文与 Fig. 4.3 / 4.4 的计数器块。

同时复现的代数层结论（`logs/01_verify_algebra_and_audit.log`，上游入口 `verify_algebra_and_audit.py`）：

- 线性层 involution 性质、L_3 正交性与 8 个 4 列正交岛：全部通过
- 上游脚本标注为「Bellini et al., LATINCRYPT 2025, ePrint 2025/1443 §6.2」的 5 轮盲列审计：本次运行确认最大覆盖 24/32 列，单批 20-CP 无法恢复 K^(5)
- 6 轮 48-CP 解析证书：198 条通用方程（99 row x + 99 row z），两组各 9,900 次检查 0 违例（256-bit 主密钥与独立 640-bit 轮密钥各一组）
- 缓解方案 L_3' 与 L_3''：把 48-CP 攻击的 annihilator 降到 96 < 128，攻击被中和

高轮次代数与复杂度审计（`logs/05_verify_higher_rounds.log`，上游入口 `verify_higher_rounds.py`，单核 1.77 s，5 项全部 PASS）：

- 16-bit L_3 岛超 S 盒 Psi_G 的精确 ANF 谱：最低次数 3，与密钥无关
- 复合线性层消去掩码普查：k ≤ 5 的 1,364 个乘积中 98 个满足 dim C(M) > 0，全部退化为 I（32 维）或 L_3（8 维）
- Z_16 移位对称性、1 轮提升恒等式与 6 轮 d = 16 立方体 (0,5,19,24) 实测：Q_5 128/128 平衡；Q_6 的满列 25 与 12 个列上的 24 个提升掩码在 16 个密钥上验证通过
- 9 轮嵌套 WHT 剥离的秩检查：16 个移位 d = 16 立方体给出精确 GF(2) 秩 rho = 256（残差 2^0）
- 10–12 轮渐进 list-join 与打包算术复杂度审计（脚本对照 ePrint 2025/1227）：给出 6 组 D/T/M 数值，并判定 13 轮深度 5 的最小 K = 66 使单次运行 ≥ 2^264 > 2^255（脚本原文括注 2025/1552）

这些数值是上游脚本自身的审计输出；本次只确认它在本地按原样运行并自检通过，复杂度界的正确性属于上游结论，本仓库不独立证明。

## 5. 与上游声称值的差异（诚实说明）

1. **5 轮 4-CP 的求解路径不同**：上游用 `pycryptosat` 做 SAT 求解（官方声称约 16.0 s）；本机未安装 pycryptosat，脚本自动改走「4 层子空间 + 256 条密钥调度方程直接验证」的等价路径，耗时 0.07–0.08 s。恢复出的 256-bit 主密钥与真值完全一致，但求解路径不同，因此不计为对 SAT 路径的复现。
2. **8 轮与 9 轮本次已运行**：此前本机没有 C 编译器，这两项未运行；本次安装 `ziglang` 后按上游编译选项编译运行，结果如 §4。
3. **8 轮在 Windows 上需要一行兼容头**：上游 `attack_8r_mitm.c` 顶部自带 `#define _POSIX_C_SOURCE 200809L`，并在 `alloc64()` 里先试 `posix_memalign()`、失败则回退 `malloc()`。Linux/glibc 会因此声明 `posix_memalign`；本机的 mingw-w64 libc 既不声明也不导出该符号（`lld-link: undefined symbol`）。为保持上游源码逐字节不变，`scripts/aradi_win_shim.h` 通过 `-include` 在源文件第一行之前把该调用重定向到失败分支，使代码走它自带的 `malloc` 回退。**唯一行为差异是堆块不再 64 字节对齐**；上游 artifacts/README.md 明确说明实现不含任何架构相关的 SIMD intrinsics，对齐只是性能提示。9 轮源码不使用 `posix_memalign`，按上游选项直接编译通过，无需兼容头。
4. **9 轮是内核级验证，不是完整攻击**：上游日志自身写明「Oracle prefix: top 36 of 36 kappa bits supplied」，即外层 κ 搜索由 oracle 前缀给定、并未执行 2^36 的 κ 穷举；artifact 验证的是内层 2^16 候选的 (γ, g) 联合 WHT 内核、跨 shift γ 传播与 `KS^-1(K^(8), K^(9), 8)` 主密钥闭合。本仓库据此只声称「9 轮内层内核与主密钥闭合验证通过」，不声称完成 9 轮全密钥恢复（完整攻击的 T = 2^54.77 butterflies 本机无法运行）。
5. **耗时不可直接横向比较**：6 轮上游称约 2.4 s、本次 0.10 s；7 轮上游称约 3.5 s、本次中位 4.86 s；8 轮上游 `run_full.log` 均值 5.670 s、本次 3.318 s；9 轮上游 `attack_9r_20trials.log` 均值 0.88 s、本次 0.54 s。差异来自硬件、numpy 版本与编译选项，不代表结果更好或更差。

## 6. 目录结构

```
logs/                              本次运行的原始输出（01–07）
upstream-logs/                     上游 artifacts 自带参考日志（Apache-2.0，出处 MiniMax-AI/Research）
vendor/minimax-research-aradi/     上游 Python + C99 实现与 LICENSE 的原样副本（Apache-2.0）+ 本仓库自有的 NOTICE.md 出处说明
scripts/reproduce.ps1              一键复现脚本（本仓库自有，MIT）
scripts/aradi_win_shim.h           Windows 编译兼容头（本仓库自有，MIT）
claim-verifier/                    ARADI 差分声明可验证评测（精确引擎 + 四臂采样，本仓库自有，MIT）
Research/                          上游仓库的稀疏克隆（`scripts/reproduce.ps1` 生成，`.gitignore` 忽略，不随仓库提交）
```

## 7. 合规与边界

- 全程在本地自建环境完成，只使用公开论文与官方开源 artifact；不针对任何未授权目标，不做网络扫描、探测或攻击。
- 不主张任何攻击的新颖性或所有权；成果归属原论文与 artifact 作者。
- 上游材料遵循其许可（MiniMax 自撰材料：Apache License 2.0，见 `vendor/minimax-research-aradi/LICENSE`）；本仓库自有内容（README、脚本、兼容头、日志说明、claim-verifier）采用 MIT，见 `LICENSE`。

## 8. claim-verifier（附加实验）

`claim-verifier/` 回答一个与复现不同的问题：模型提出的差分概率声明，能不能被**精确判定**。

- 精确引擎（不是采样）计算 2 轮 ARADI 的密钥平均差分概率；R ≤ 2 可证精确，R = 3 只是独立轮密钥模型。
- 认证最优：单列输入差分 5/512 = 2^-6.6781，并证明它在「至多 2 个活跃列」范围内全局最优（双列自身只给出区间 [2^-6.83, 2^-6.7146]）。
- 四个模型臂（deepseek-flash / deepseek-v4-pro / MiniMax-M3.1-Flash / MiniMax-M4）在同一份提示词下各采样 20 次、共 800 条声明，逐条判定：798 条有效（2 条因违反「至多 2 个活跃列」记为无效），其中 754 条被证实、44 条被驳回、0 条无法判定。
- **v1 计分局限与 $Z_{16}$ 移位去重事后诊断**（由 `tools/analyze.py` 在原始 798 条判定上直接重算，不改动原始记录）：
  - **去重后排名反转、`dsflash` 的单一帕累托支配瓦解**：v1 协议未对 ARADI 的 $Z_{16}$ 列移位等价类去重，导致 `dsflash` 依靠样本内 **38 次 $Z_{16}$ 移位复读**拿到原始最高分（1.53125）。按精确 $Z_{16}$ 移位对称性在样本内去重后，**`MiniMax-M4`（1.39453，仅 3 次重复）升至第一**，`dsflash` 降至 **1.23438**；若对单列 `maxprob` 按 4-bit 列值进一步归并，`dsflash` 降至第三（**1.09375**，落后于 `m4` 1.34766 与 `m31flash` 1.12404）。去重后的帕累托前沿包含 `m4`、`m31flash` 与 `dsflash` 三臂，不再由 `dsflash` 一臂支配。
  - **为什么 `deepseek-v4-pro` 原始总分垫底（避免误读为「被淘汰」）**：拆解 `maxprob` 与 `exact` 可见，`dspro` 在 `maxprob` 上通过率为 **155/159（97.5%）**，与 `m4`（157/160）和 `m31flash`（156/160）基本持平，且全臂探索了 **52 个**不同 $Z_{16}$ 轨道（`dsflash` 仅 **25 个**），也尝试了 13 条有效双列声明（另含 `dspro_15` 中 2 条位索引笔误）。其原始分偏低（1.10788；去重后 1.04147）主要集中在 `exact` 声明手算 128 位输出差分十六进制出错（23/39 通过，其中 **14 条精确概率为 0**，常见原因是将 $L_0$ 的旋转量 $b=8$ 与 $c=14$ 互换）。完整对比表见 `claim-verifier/README.md` §7、`§10` 与 `claim-verifier/results/summary.md`。
- 详见 `claim-verifier/README.md`、`claim-verifier/results/summary.md` 与 `claim-verifier/BENCHMARK.md`（把这套管线当作可复用基准的用法）。
- 线性侧附加实验（`claim-verifier/README.md` §9）：精确计算 2 轮 ARADI 的密钥平均线性容量 C(α, β) = E_k[c_k²]——它是「相关系数平方对密钥取平均」，不是概率，量纲与差分概率不同；最优容量恰为 5/512 = 2^-6.6781，与差分最优数值相同但不是同一个量。认证范围与差分侧同构：480 个单列输入掩码全部精确枚举（160 个达到最优），111,600 个双列掩码先算认证上界，其中 432 个上界触及单列最优的输入全部完整枚举（最大 17/2048 = 2^-6.9125），其余双列掩码的最大认证上界为 77/8192 = 2^-6.7332；自检 2601 项 0 失败，6 个独立采样用例全部落在 99% 区间内。线性侧**没有**做模型声明采样，也没有实现 R = 3。

### 8.2 `claim-verifier` v2.0（双轨 · 无表 · $Z_{16}$ 轨道去重 · 连续浮点 $k$）

> **保留 v1.0 全部原始文件不动**，新增独立目录 [`claim-verifier/v2/`](claim-verifier/v2/) 解决 v1 的三项设计局限（去除 DDT/LAT 预计算表、强制 32 元 $Z_{16}$ 移位 × 半字镜像规范代表去重、改用连续浮点 `k` 并新增 `exactlin` 线性容量轨）。
> - **🌐 在线交互报告（GitHub Pages）**：[https://march7th0.github.io/aradi-reproduction/](https://march7th0.github.io/aradi-reproduction/)（中英双语、零 CDN、XSS 转义）
> - **结果与校验**：`40` 会话网格（`4` 原生 M Plan 配置 × `2` 轨 × `5` 次重复，每会话 `6` 条声明）：**`39 / 40` 完成 + `1` 次诚实保留的可复现超时**（`lin_2col__minimax-MiniMax-M3.1-Flash__04`，3 次重试 480s/900s/900s 均超时，计 `score = 0.0`、`error_count = 1`，已纳入 `verify_v2.py --expected-errors 1` 与 CI 自动核验）。

| 轨道 | 模型配置 | 会话 | 声明 | 证实 / 驳回 / 无效 / 重复轨道 | 得分 `score` | 最强 `k` | 平均卡紧度 |
| --- | --- | ---: | ---: | :---: | ---: | ---: | ---: |
| `diff_2col` | `minimax/MiniMax-M4@high` | `5` | `30` | `18 / 9 / 3 / 1` | **`0.021233`** | **`6.8301`** | `0.536` |
| `diff_2col` | `minimax/MiniMax-M4@max` | `5` | `30` | `19 / 0 / 11 / 0` | `0.019480` | `6.8310` | `0.477` |
| `diff_2col` | `minimax/MiniMax-M4@low` | `5` | `30` | `13 / 9 / 8 / 2` | `0.005266` | `8.0000` | `0.258` |
| `diff_2col` | `minimax/MiniMax-M3.1-Flash` | `5` | `30` | `2 / 14 / 14 / 0` | `0.000488` | `12.0000` | `0.985` |
| `lin_2col` | `minimax/MiniMax-M4@max` | `5` | `30` | **`29 / 1 / 0 / 0`** | **`0.098128`** | **`6.6781`** | `0.922` |
| `lin_2col` | `minimax/MiniMax-M4@low` | `5` | `30` | `25 / 1 / 4 / 0` | `0.053856` | `6.6800` | `0.965` |
| `lin_2col` | `minimax/MiniMax-M4@high` | `5` | `30` | `6 / 21 / 3 / 4` | `0.011112` | `7.4150` | `1.000` |
| `lin_2col` | `minimax/MiniMax-M3.1-Flash` | `5`（`4` 完成 + `1` 超时） | `24` | `9 / 15 / 0 / 0` | `0.008469` | `8.0000` | `0.436` |

- **核心发现与红队拆台修正（Red-Team Breaker Decomposition）**：
  - 去除查表脚手架后，**`M4` 在精确算术校准上仍显著强于 `M3.1-Flash`**（`diff_2col`：`19/30`、`18/30` vs `2/30`；但表中「重复轨道」为子集标记，与前三项存在重叠，`lin_2col` `M3.1-Flash` 按完成声明支持率 `9/24 = 37.5%`，按全部 5 会话计 `9/30 = 30.0%`）。
  - **⚠️ 红队重要限定（避免过度解读 `43.5×` 与 `29/30`）**：
    1. **`lin_2col` 得分由单列 `5/512` 掩码主导**：提示词允许 `1` 或 `2` 个活跃列，其中 `M4-max` 的 `0.098128` 有 **`72.0%`（`0.070666`）** 来自 1 列掩码（`9/10` 证实，含最优 `k = 6.6781`），仅 `28.0%`（`0.027463`）来自真正的 2 列掩码（`20/20` 证实，最强 2 列 `k = 6.9125`）；`M4-low` 同理（`74.3%` 1 列 / `25.7%` 2 列）。跨会话全局轨道去重后，`M4-max` 为 `23` 个唯一轨道（`0.085677`），`M4-low` 为 `17` 个（`0.044808`）。此外 `M4-high` 在线性轨异常跌至 `6/30`（`0.011112`，显著弱于 `M4-low`）。
    2. **`diff_2col` 的 `43.5×` 倍率高度集中于单一不动点掩码 `0x00080001`（规范代表 `0x00010008`）**：`M4-high` 总分中 **`93.7%`**（`0.019897`）来自该单一掩码的通道取值变体；剔除它后 `M4-high` / `M3.1-Flash` 为 **`2.74×`**（`0.001336` / `0.000488`）。且 `M4-high`（`18/30`）与 `M4-max`（`19/30`，11 条解析失败）的差异无统计显著性（Fisher `p = 1.000`）。
  - **独立硬工具 CI 核验**：CI 已启用 `verify_v2.py --expected-errors 1 --recompute-engines`，直接在 Ubuntu 上调用 C99 `exactdiff` 与 `exactlin` **逐条重算全部 234 条声明**（0 处不一致）。
