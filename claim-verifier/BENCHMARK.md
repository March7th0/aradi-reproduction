# claim-verifier 作为可复用基准

这个目录原本是一次实验：让四个模型臂在**逐字相同的提示词**下提出 2 轮 ARADI 的差分声明，再由自建的精确引擎逐条判定。判定管线与模型无关，所以它可以当作可复用的基准：换一个模型、换一批回复，流程不变。

## 1. 基准测什么

提示词（`prompts/aradi_claim_prompt.txt`）写全了 2 轮 ARADI 的规格：S 盒、线性层、DDT、列的定义，以及要声明的量——在 256 位主密钥与明文均匀随机下的平均差分概率。模型要提出 10 条可判定的声明：

- 8 条 `maxprob`：对这个输入差分 din，存在输出差分 dout 使 p(din→dout) ≥ 2^-k；
- 2 条 `exact`：对这对 (din, dout)，p ≥ 2^-k。

每条声明由精确引擎判定为 SUPPORTED / REFUTED / INCONCLUSIVE。得分是 2^-k，被驳回或无法判定得 0。所以这个基准同时惩罚「乱说」和「说得太保守」：过度声明得 0 分，为真但 k 偏大的声明得分偏低。

## 2. 跑自己的模型

1. 把 `prompts/aradi_claim_prompt.txt` 原文交给模型，不改写、不附加提示。
2. 每个回复存成 `results/claims/<arm>_<n>.json`：`<arm>` 是臂名，`<n>` 是样本序号（1、2、3…）。文件内容可以直接是模型的原始回复（带信封、带一句寒暄都行），`tools/normalize_claims.py` 会把 JSON 对象抽出来，并把原文留档到 `results/claims/raw/`。
3. 建议每臂 20 个样本，样本之间互相独立（每次都是新会话）。
4. 跑管线：

   ```powershell
   python tools/run_benchmark.py
   ```

   它依次执行 `normalize_claims.py` → `check_protocol.py` → `verify_claims.py` → `analyze.py`，结果写在 `results/summary.md`。

5. 精确引擎要先编译（`scripts/run.ps1` 会做这一步）：

   ```powershell
   python -m ziglang cc -std=c99 -O3 -Wall -Wextra src/exactdiff.c -o src/exactdiff.exe -lm
   ```

## 3. 协议检查

`tools/check_protocol.py` 按提示词里的规则逐样本检查：10 条声明、8 条 maxprob + 2 条 exact、din 非零且至多 2 个活跃列、k 为 4..20 的整数、同一个 din 至多出现两次、note 至多 200 字符。违规只报告、不改判：`tools/verify_claims.py` 仍然判定它能解析的每一条声明，报告写进 `results/protocol_check.json`，并在 `results/summary.md` 里单列一节。

## 4. 采样条件核对（可选）

`tools/check_prompt_identity.py` 只读地核对「每个样本收到的第一句提示词是否逐字相同」：它从 `results/claims/manifest.json` 取子会话 id，读子会话日志的第一条 user 消息，剥掉运行时注入的 `<system-reminder>` 后比较，并可与 `prompts/wrapper_prompt.txt` 逐字比对。加 `--json` 打印逐样本记录（它从不写文件；想留档就把打印出的 JSON 存成 `results/prompt_identity.json`）。

它同时记录每个会话的 `user_message_count` 与 `extra_user_messages`。本次采样里有 6 个会话多出一条**完全由运行时注入的 system-reminder 组成**的 user 消息：6 条消息原文逐字相同（SHA-256 前 16 位 `7f497bd32c176128`，原文 417 字符），内容是模型在推理阶段撞到输出 token 上限、运行时要求它从断点继续；剥掉 system-reminder 后是空字符串，不含任何指令。这类样本不是「换了提示词」，但采样条件确实多了一次运行时追问，所以本仓库把它们排除后重算了一遍：

```powershell
python tools/analyze.py --exclude <arm>_<n>,<arm>_<n> --out results/summary_excl_nudge.md
```

`--exclude` 接受 `arm_number` 列表，`--out` 让敏感性结果不覆盖主汇总。两份汇总一起看，才能判断结论是否依赖那几个被追问过的样本。注意：排除后各臂样本数不再相等，而得分是按声明求和的，所以 `results/summary_excl_nudge.md` 里**不能**跨臂比较得分，只能看每臂相对主汇总的变化、以及排序是否改变（该文件开头会写明这一点）。

## 5. 怎么读结果

`results/summary.md` 的几张表：

- **Ground truth**：R=2、至多 2 个活跃列下的最优差分概率。单列最优 5/512 已认证在 ≤2 活跃列范围内全局最优；双列最优只给出区间（只有争议输入被完整枚举）。
- **Claims per arm**：每臂的样本数、声明数、SUPPORTED / REFUTED / INCONCLUSIVE、得分、最强被证实的 k、平均余量、落在认证最优 din 上的声明数。
- **Pareto view**：v1 原始规则下四个目标（得分↑、被驳回↓、卡紧↑、命中认证最优↑）上的支配关系。**得分是按声明求和的，只有各臂样本数相同才可比；解读时必须结合下一节的 $Z_{16}$ 移位去重诊断。**
- **Post-hoc diagnostic: Z_16 shift-orbit deduplication & claim anatomy**：在不改动原始判定的前提下，按 ARADI 精确 $Z_{16}$ 移位对称性在样本内去重重算得分（并附单列 4-bit 值等价去重得分），同时拆分全臂独立轨道数、双列声明数、`maxprob` / `exact` 通过率与 `p=0` 驳回数，并给出移位去重后的事后帕累托前沿。
- **Per-sample detail**：逐条声明的判定。
- **Sampling protocol check**：协议检查结果，违规样本逐条列出（只报告、不改判）。
- **Session audit**：每个样本的模型、供应商、工具调用次数与角色计数。

## 6. 边界

- 判定只在 R=2、至多 2 个活跃列的范围内是精确的；R=3 是独立轮密钥模型下的预测，不是定理。
- 这是单任务、单提示词的观察，不是模型能力排名。
- `tools/audit_sessions.py` 依赖采样运行时的子会话日志（可通过环境变量 `MCODE_SESSIONS` 指定会话目录），换环境后可以跳过，`results/summary.md` 里对应列会显示 n/a。
- 本基准只使用公开规格与自建引擎，不针对任何未授权目标。
- 线性侧（`README.md` §9）只有精确引擎、自检、独立采样验证与「至多 2 个活跃列」的认证最优容量，**没有**做成可复用基准：没有线性声明提示词、没有线性判定器、没有四臂采样。
- **已知基准设计局限（v1）**：当前提示词直接提供完整 DDT 且 $k$ 为整数，480 个单列输入中有 224 个（46.7%）满足 $p \ge 2^{-7}$ 而全局最优 $5/512 < 2^{-6}$，导致 $k = 7$ 严重饱和（四臂 `maxprob` 通过率 97.5%–100%）；同时 v1 协议未对 ARADI 的 $Z_{16}$ 列移位等价类去重，实测 `dsflash` 样本内含 38 次移位复读，去重后 `m4` 升至第一（1.39453 vs 1.23438），而 `dspro` 低分主要来自 `exact` 声明手算 128 位 `dout` 十六进制出错（14 条 `p=0`）。解读结果时请结合 `results/summary.md` 的事后诊断表与 `README.md` §7/§10。