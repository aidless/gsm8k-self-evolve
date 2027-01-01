# RESULTS — 全链结果与诚实边界

> 本文件把 Round 1–4 的结果按"门控三方向"组织：真增益被接受、负结果被拒绝、无增益被拒绝。
> 结论段（C11–C13）是 **inconclusive**，而非"自进化有效/无效"的强断言。
> 所有数字可从 `results/`、`registry/version-registry.json`、`signed/bundle.json` 重算。

## 0. 题目集来源（2026-09-12 核验，C21）

`examples/{gsm8k40,heldout40,heldout-batch2-160}.json` 共 240 题，经
`tools/verify_question_provenance.py` 逐题核对：

| 项 | 结果 |
| --- | --- |
| 与官方 GSM8K **test** split（n=1319）逐字匹配 | **240 / 240** |
| 与官方 GSM8K **train** split（n=7473）重叠 | **0**（无污染） |
| 在 test split 中的位置分布 | 均匀散布：mean 644.7（均匀期望 659.0），四分位 344/630/947，前半 126 / 后半 114，非连续块 |

即：这些题目**不是自造**，而是标准 GSM8K test 原题，且与训练集零重叠——数字因此可与
GSM8K 文献口径对话。范围说明：仅覆盖 1319 题中的 240 题子集，**不可**称"完整 GSM8K test 分数"。
GSM8K 的 MIT 归属见 `THIRD_PARTY_NOTICES.md`（C22）。

## 1. 门控接受真增益：Round 1–2（晋升 stable）

后端 qwen2.5:7b, temperature 0。配对口径精确 McNemar。

| 阶段 | 对比 | 准确率 | better : worse | McNemar p | 判定 |
| --- | --- | --- | --- | --- | --- |
| round1 (train 40) | `direct` → `concise-reason` | 0.15 → 0.65 | 20 : 0 | 1.9e-06 | provisional |
| round2 (train 40) | `concise-reason` → `step-calc` | 0.75 → 0.95 | 9 : 1 | 0.022 | provisional |
| **盲留出 200 合并** | `concise-reason` → `step-calc` | **0.780 → 0.925** | **33 : 4** | **1.08e-06** | **stable** |

来源：`bundle.json` `heldout_evidence`；`version-registry.json` `eecacc0312d7` stable evidence；
账本恒等式 185−156 = 33−4 = 29 成立（`verify_evidence_chain.py:101`）。

## 2. 门控拒绝负结果：Round 3（STOP，incumbent 保持 stable）

来源：`version-registry.json` history 的 `provisional-rejected`；`results/rounds/round3/`。

| 挑战者 | 分数 | better : worse | McNemar p | gain | 结论 |
| --- | --- | --- | --- | --- | --- |
| `reflect-retry` | 36/40 | 1 : 1 | 1.0 | 0.0 | gate fail |
| `textgrad-prompt` | 37/40 | 2 : 1 | 1.0 | 0.025 | gate fail |

两个挑战者均未达 p < 0.05 → 不晋升，`step-calc` 保持 stable。门控正确拒绝了把随机波动当提升。

> **溯源已补齐（2026-10-05 追补，2026-09-10 当时未记录）**：round3 的 `textgrad-prompt`
> 产物当时未记录 sha256。现已补记为
> `557084fd15ef7cc8ebb954c6526200ae5c00df208428988d8b968ab54b095c03`
> （`registry/version-registry.json` 的 `provisional-rejected` 条目）。三条独立证据：
> ① 生成该结果的 runner 读的就是这个路径（`scripts/run_heldout_round3.py:57` 的
> `TEXTGRAD_PROMPT = ROOT / "examples" / "prompts" / "textgrad-prompt.txt`，
> 并以 `prompt_file` 传入 `answer_policy: textgrad`，见 `:150-151`）；
> ② `git log --follow examples/prompts/textgrad-prompt.txt` **只有一个 commit**
> `c8651e5`，即该文件自 round3 那一臂运行以来未被改动，其在该 commit 的 sha256
> 即上值；
> ③ 该值与 round5 两次运行各自记录的 `meta.proposer.product_sha256`
> **逐字相同**。
> 故 round3 与 round5 两臂**可证明消费了同一份字节**，缺口是「没记录」而非「不是同一份」。
> 本行读法不变：门控拒绝了一次晋升尝试，**不是**「文本梯度式指引无效」——
> 该产物另已证实为空臂（见 §5 前的改判框）。
> 另注：round3 记 `textgrad-prompt` gain=+0.025（b:c=2:1），round5 记同一策略名 gain=−0.025
> （b=1、c=2）。两者方向相反，疑为 AMENDMENT §1.1 方向约定**之前/之后**的口径差异；
> 本次未追查，登记为待办。

## 3. 门控拒绝"无增益"：Round 4 真基线对照（inconclusive）

预注册：`results/rounds/round4/PREREG-round4.md`（冻结）。n=200 合并盲集，逐题配对四策略。

| 策略 | 正确数 | 正确率 |
| --- | --- | --- |
| `direct` | 27 | 0.135 |
| `step-calc`（incumbent） | 184 | 0.920 |
| `cot-zero`（零样本 CoT） | 186 | 0.930 |
| `few-shot`（冻结 4-shot） | 179 | 0.895 |

Headline 门禁（p < 0.05 且 gain ≥ 0.02 且 lat_ratio ≤ 2.0）：

| 配对 | better : worse | McNemar p | gain | 判定 |
| --- | --- | --- | --- | --- |
| step-calc vs cot-zero | 9 : 7 | 0.8036 | +0.010 | gate FAIL（不显著） |
| step-calc vs few-shot | 9 : 14 | 0.4049 | −0.025 | gate FAIL（不显著） |

来源：`trackA-merged.json`（`scripts/merge_trackA.py` 纯 recompute，重跑一致）。

## 3b. Track C — 跨模型验证（2026-09-12，n=40 × 3 模型）

按 `PREREG-round4.md` 第 15–16 行设计，在另外 3 个模型族上重跑同一门控：

| 模型（族） | direct | step-calc | concise-reason | cot-zero | few-shot |
| --- | --- | --- | --- | --- | --- |
| qwen2.5:7b（阿里）· n=200 合并盲集 | .135 | .920 | — | .930 | .895 |
| gemma3:4b（谷歌） | .025 | .850 | .775 | **.900** | .450 |
| qwen2:7b（阿里） | .050 | .875 | **.925** | .850 | .850 |
| llama3.1:8b（Meta） | .000 | .900 | .875 | **.950** | .700 |

Headline 配对（精确 McNemar）：

| 配对 | qwen2.5:7b | gemma3:4b | qwen2:7b | llama3.1:8b |
| --- | --- | --- | --- | --- |
| step-calc vs cot-zero | p=0.804 | p=0.500 | p=1.000 | p=0.500 |
| step-calc vs concise-reason | p=1.08e-06（Round-2, n=200） | p=0.453 | p=0.688 | p=1.000 |

扩展判定：三个新模型 p 均 ≥ 0.45（>0.2）→ 按预注册 weak-signal 规则均不扩展。

来源：`trackC-*-heldout40.json`（`scripts/summarize_trackC.py` 重算并断言一致）；
完整判定见 `ROUND4-TRACKC-RESULT.md`。

## 4. 结论（诚实，含边界）

- **C10（fail-closed）成立**：门控在三个方向上行为正确——接受真增益(p=1.08e-06)、
  拒绝负结果(round3 p=1.0)、拒绝无增益(round4 p=0.80/0.40)。
- **C11 成立**：`step-calc` 与标准零样本 CoT **统计不可区分**（n=200）。
- **C12（caveated）成立**：0.125 → 0.925 的跳跃，**主要来自 `direct` → CoT 式提示**那一跳
  （direct 27 vs cot-zero 186，gain +0.795）；`step-calc` 相对 `cot-zero` 无独特增量。
  早先 Round-2 的对照基线 `direct`（number-only）是 weak strawman，未包含 cot-zero。
  **溯源注记（2026-09-15 核验）**：旧 headline「0.125 → 0.925」的两个端点来自**不同集合**——
  0.125 = `direct` 在 held1-40（5/40，`results/heldout-result.json`），0.925 = `step-calc` 在
  merged-200（185/200，签名 bundle）；Round-2 时期**不存在** `direct` 在 merged-200 上的运行。
  同集比较应取 Round-4 的 0.135 → 0.920（direct 27/200 vs step-calc 184/200），实质结论不变。
  又：§1 晋升评估（185/200）与 §3 重跑（184/200）是同一策略在同一盲集上的两次独立
  temperature-0 运行，1 题之差在 §5 量化过的运行间方差之内。
- **C13 成立**："无显著差异"**不是**"证明等价"——未预注册等价边际，n=200 对 ±2 题效应功效不足，
  temperature 0 无种子控制、单次运行。**禁止**把本结论演绎为"自进化无效"。
- **C17 成立**：`step-calc` 相对 `cot-zero` 无显著优势，**4 个模型一致**（p=0.804/0.500/1.000/0.500）。
- **C18（caveated）成立**：Round-2 的自进化增益（step-calc ≫ concise-reason）在 3 个新模型上**均未复现**
  （p ≥ 0.45，方向不一致）。n=40 功效不足，故只报"未复现"，不报"不存在"。
- **C19 成立**：唯一稳健的正效应是「CoT 式提示 ≫ 纯数字作答」，跨 4 个模型 p ≈ 1e-9…1e-48。
- **C20 成立**：fail-closed 门控在 4 个模型上行为一致（3 个新模型全部拒绝、均不扩展）。

## 5. 运行间方差（2026-09-12，C23/C24）

3 次重复、360 次调用（qwen2.5:7b, heldout40, `{step-calc, cot-zero, concise-reason}`）：

| 策略 | rep1 | rep2 | rep3 | 极差 |
| --- | --- | --- | --- | --- |
| concise-reason | .850 | .850 | .850 | 0.000 |
| cot-zero | .950 | .950 | .950 | 0.000 |
| step-calc | .900 | .925 | .925 | 0.025 |

- **显著性判定翻转的配对数 = 0**：step-calc vs cot-zero（p=.625/1.00/1.00）、
  vs concise-reason（p=.500/.250/.250）三轮均不显著。
- **R=3 只是描述性稳定性检查（2026-12-11 注记）**：三重复不能当显著性设计。
  E14 显示 R=3 时任务级 pairwise CI 仍重叠，R=10 才分辨同一对模型
  （`agent-eval-lab/experiments/e14-hard-v31-r10/`）。本节的 p 值与"零翻转"
  保留为历史记录，不用来支撑任何显著性结论；未来复现应走 R=10 + 任务级 cluster CI。
  本条不把 R=3 的数字升级成 R=10 的结果。
- 跨环境差异同量级：同模型同 40 题，云端 cot-zero 39/40 vs 本地 38/40（差 1 题）。
- 故单次 40 题结果只应在 **±0.025–0.05** 内解读；定性结论稳健。
- 完整记录：`ROUND4-VARIANCE.md`；复算：`scripts/variance_report.py`。

## 6. 决策规则消融（2026-09-12，新颖性 head-to-head，C25–C30）

**问题**：门控的"拒绝假增益"能力，到底来自哪一步？我们把晋升决策抽象成 7 种**决策程序**
（R1–R7，`PREREG-round5.md` §2），在**同一批置换零**上比较它们的假阳性率（FPR）。
置换零的构造：对真实配对池的 `d` 道 discordant 题**逐题独立**以概率 0.5 交换 challenger/incumbent
标签，真处理效应恒为 0 而 discordance 结构保留；`SEED=20260912`，每源池 200 个零、共 4 源池 × 200 = 800 零
（`PREREG-round5.md` §1）。**零模型调用**：全部数字由 `scripts/ablation_gate.py` 从
`results/rounds/round5/pools.json` 重算。

| 规则 | 语义（简化） | 假阳性 FPR（800 零池） |
| --- | --- | --- |
| **R1 `gate`** | **本工作五键门控**（盲配对精确 McNemar p<0.05 **且** gain≥0.02，α=0.05, ε=0.02, 盲集） | **10 / 800 = 0.0125** |
| R2 `point` | 仅 `gain > 0`（无任何检验） | 330 / 800 = 0.4125 |
| R3 `unpaired` | 非配对两比例检验 p<0.05 且 gain≥0.02 | 12 / 800 = 0.015 |
| R5 `loose` | 门控但 α=0.20 | 33 / 800 = 0.04125 |
| R6 `no-stat` | 保留 gain≥ε=0.02、去掉显著性检验（AMENDMENT 1 语义） | 217 / 800 = 0.27125 |
| **R7 `bestofk`@8** | k=8 个候选取点估计最优即晋升（选择压力） | **786 / 800 = 0.9825** |

**判定分支 = (i)「门控价值成立」**（`ablation.json` `verdict_branch="i"`，`verdict_meaning="gate value established"`）：

- **(a) Wilson 95% 区间不重叠且 R1 在下方**（保守描述界）：WilsonUpper95(R1) = 0.0228557… <
  WilsonLower95(R2) = 0.3788842…，且 < WilsonLower95(R7@8) = 0.9708409…。
- **(b) 同一批 800 零池上的配对精确 McNemar 一致**（操作性校验，配对单位 `(source_pool, null_index)`）：
  R1 vs R2 → better=0, worse=320 ⇒ **p = 2⁻³¹⁹ ≈ 9.3634e-97**；
  R1 vs R7@8 → better=0, worse=776 ⇒ **p = 2⁻⁷⁷⁵ ≈ 5.0321e-234**。四个源池方向全一致。
- **(c) R1 不掉真阳（sanity guard）**：TPR = 1/1（POSITIVE 分母 = 1，**无鉴别力**，
  不得据此声称 R1 在 TPR 上优于 R2/R7；该款仅防空转，见下）。

**关键自反性补充（不得省略）：R1 的相对 FPR 优势仅在对比「无错误控制」的规则时成立。**
对比另一条**同样有错误控制**、但用**非配对**检验的 R3 时，R1 并不显著更优：R1 = 10/800
（Wilson 95% [0.00680, 0.02286]）vs R3 = 12/800（[0.00860, 0.02603]），区间重叠，配对精确
McNemar **b=4、c=6、p=0.754 —— 不可区分**。而真正可测的杠杆是**检验的 α**：R5（同门、α=0.20）
= 0.0413，显著劣于 R1（b=0、c=23、p≈2.38e-7）。**因此本消融认证的是「有一个 α=0.05 的有效
显著性检验」，不是五键合取，也不是配对**——error control 是决策规则（含其检验）的属性，
不是门的存在本身。

**诚实边界（必须随正文披露）：**

1. **零来自 relabelling、非独立抽样**：同一源池的 200 个置换零共享该池的题目，不是独立 Bernoulli 试验。
   Wilson 区间只是**保守的描述界**，不是独立性假设成立下的推断；操作性结论由**配对 McNemar**承载
   （`ablation.json` `verdict.null_set.independence_note`，`PREREG-round5.md` §5.1 独立性保障）。
2. **R4 是定义性对照，非发现，且无 R4 FPR**：R4 = 在选择集（非盲）上计算配对检验。六个非盲选择集池
   上 R1 **按定义**拒绝全部（要求 `blind=True`），R4 晋升 2/6——这是门控盲约束的定义后果，分母 6，
   **不读作泛化发现**；无非盲零集，故不声称任何 R4 FPR。
3. **TPR 分母 = 1**：POSITIVE 池仅 1 个（cot-zero vs direct），每条规则的 TPR 都是单次 0/1 决定；
   clause (c) 是防空转 sanity guard，`no_discriminating_power=true`。
4. **比较的是决策程序，不是相关系统本身**：R1–R7 是与相关工作（REMO/SPHERE/TextGrad 等）公开描述一致的
   *idealised* 决策程序重实现，**不运行、不声称复现或击败任何系统**（`PREREG-round5.md` Global Constraints）。
5. R2 的 FPR 期望 = `(1 − P(tie))/2`（构造使然，非发现）；pooled 期望 0.43639（按各池 `d` 加权，
   `ablation.json` `pooled_r2_null_expectation`），观测 0.4125 与之同量级，符合"无错误控制"的定义。

**一句话定位**：本工作证明了一套**fail-closed 的审计门控**能诚实地区分真增益与假增益/无增益，
并在此过程中（i）发现其自身进化产物未显著超越标准 CoT 基线——一个**被诚实复现的边界结果**，
（ii）用同条件决策规则消融**实测并定位**了该拒绝能力的来源——是「有一个 α=0.05 的有效显著性
检验」，而非五键合取、也非配对（FPR 0.0125 vs 0.4125 vs 0.9825，McNemar p<1e-96；且 R1 与普通
非配对检验 R3 不可区分，p=0.754）——而非自我声明——因此它不是一个被夸大的 SOTA 声称。

## 7. 提议器替代臂（Task 6，2026-09-14 首跑 / 2026-09-16 重跑，新一代骨干，C31）

**问题**：门控的结论是否与提议器解耦？把「文本批判式提议器」的产物（TextGrad/Reflexion 风格：
对 cot-zero 输出按批判提示词反思改写）与其余 4 个策略同池、同指标比较，headline = 提议器产物 vs
零样本 CoT（`PREREG-round5.md` §6；骨干与预算见 `AMENDMENT-2-task6-backbone.md` 含 rev.1）。

**骨干与环境**：Qwen3.8-27B 的 AWQ-INT4 量化（自托管 vLLM，新一代骨干），heldout40（盲），温度 0，
2 重复 = 400 有效格（`results/rounds/round5/proposer-arm-qwen38-27b-run2.json`）。

**首跑事故与重跑（2026-09-16）**：首跑进行到 call 140 时云端服务被外部 SIGTERM，其余 260 格
传输失败被旧版 runner 误记为数据 → 首跑产物整批隔离（`proposer-arm-qwen38-27b.QUARANTINE.md`，
原样保留、数字禁止引用）；runner 修复（传输失败≠数据、resume 重试、熔断）+ 预算修订（rev.1：
有效格 ≤400 + 总尝试 ≤800 + 熔断）后重跑。run2 通过全部验收门：valid=400 / failed=0 /
全格 latency>0（min 6.0s / max 366.5s / Σ 363.3min）/ attempts 660≤800。

| 策略 | passed（n=40）rep1 / rep2 |
| --- | --- |
| `direct`（纯数字） | 3 / 3 |
| `step-calc` | 37 / 37 |
| `cot-zero`（标准零样本 CoT） | 38 / 38 |
| `few-shot` | 34 / 36 |
| `textgrad`（文本批判提议器产物） | 37 / 37 |

**headline**（`textgrad` 为 challenger、`cot-zero` 为 incumbent，§1.1 方向）：b=1、c=2、
精确 McNemar **p=1.0**、gain=−0.025 —— **该产物不优于零样本 CoT**。

> **⚠ 空臂改判（2026-10-01）——本臂不是 guidance 检验。**
> `textgrad` 策略注入的 `examples/prompts/textgrad-prompt.txt`（sha256 `557084fd…03`，
> = run2 记录的 `meta.proposer.product_sha256`，即实验实际使用者）去掉首行 JSON 溯源头后，
> 正文 sha256 `4b5dd404…1c6a`、146 字符；`scripts/textgrad_rewrite.py:BASE_PROMPT`
> sha256 `834aca82…defb8`、145 字符；**正文 == BASE_PROMPT + 一个换行**。首行是溯源元数据，
> 不是方向性指引。
> 因此上表只支持「**一个语义为空的产物**不优于在位策略」——这是**对照健全性检查**，
> 既不支持也不反驳「把历史抽象成方向性指引再注入」。该臂**不承重**：N=3 新颖性建立在
> round5 决策规则消融（R1 FPR 0.0125 vs R2 0.4125 vs R7 0.9825）之上，与本臂无关。
> 详见 `paper/CLAIM_LEDGER.md` C31 改判。

**重复一致性**：**198/200 个（题×策略）对在两重复间同判**（仅 few-shot 2 对不一致，
34 vs 36 passes），与 §5 方差节的近确定性一致；**首跑 140 个有效格在 run2 中复现
0 不一致**（rev.1 复用合法性的实证）。

**诚实边界（随正文披露，不省略）**：
1. **单一骨干**——这是「结论在 27B 上复现」的单次观察，不构成"跨新一代模型都成立"的推广；
   27B 与 Track A/C 的 7B/4B/8B 混淆了代际与规模，**不可数值比**。
2. **AWQ-INT4 量化是仪器的一部分**（自托管压缩权重 ≠ 厂商全精度）。
3. 被平台政策叫停的 `qwen2.5:7b` 部分跑（263/400）**不可引用**，仅作审计痕迹保留
   （已入库，使排除本身可复核；登记于 `results/NONCITABLE.json`）。
4. **本臂为空臂**（2026-10-01 新增，见上方改判框）：处理组正文 == `BASE_PROMPT` + 换行，
   不含方向性指引。故 b=1/c=2/p=1.0 **只能**读作对照健全性检查，**不得**表述为
   「文本梯度式指引无效」。本臂不承重（N=3 新颖性在决策规则消融上）。
5. 溯源已补齐（2026-10-05）：round3 的 `textgrad-prompt` 产物 sha256 已追补为
   `557084fd…5c03`，与本臂实际使用的产物**同一份字节**——`git log --follow` 证明该
   文件自 round3 起只有一个 commit，且两个 round5 运行各自独立记录的
   `meta.proposer.product_sha256` 与之逐字相同（详见 §2 改判框）。
   登记于 `registry/version-registry.json` 的 `provisional-rejected` 条目。

**一句话定位**：主结论（CoT 式提示 ≫ 纯数字 = 3 vs 34–38）与 headline（提议器产物 ≈ 标准 CoT）
在**新一代 27B 骨干上复现**（干净 n=40）——门控的结论不随提议器类型与骨干代际而变。
