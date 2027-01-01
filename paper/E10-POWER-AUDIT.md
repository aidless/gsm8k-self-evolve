# E10 模板 · gsm8k-self-evolve 40 条声明功效审计（MDE80 + 任务级 cluster CI）

> 复算入口：`python scripts/power_audit.py`（只读本仓落盘结果，零网络、零模型调用）。
> 结果 JSON：`paper/e10-power/results.json`。本表的所有数字由脚本从原始结果文件重算，不抄 E10 的判决。

## 口径

- MDE80：`(z0.975+z0.80)*sqrt(2*mean_var/n)`，`mean_var=0.18160416666666668`，
  来源 `paper/e10-power/mean_var_reference.json`（E2 语料 mean_var；n=45 的 MDE80 对表值 25.169551829527453pp）。
- cluster CI：任务级配对 bootstrap，重采样单位 = 题，2000 次，种子 20261211，
  报 2.5/97.5 百分位。只在源文件有逐题 `passed` 行时计算；只有 discordant 计数的卡标「不可算」并写明原因。
- 判决：|差值| > MDE80 且有配对证据 → SUPPORTED；否则 UNDERPOWERED；
  无同集合同 n 载体或币种不匹配 → NOT_AUDITABLE。判决规则沿用 E10，不另设新阈值。
- 40 行 = 35 条经验性对比（G01–G35）+ 5 条机制/范围声明（C1/C2/C4/C5/C8，MDE/CI 不适用）。

## 计数

- 经验性 35 条：SUPPORTED 11 / UNDERPOWERED 21 / NOT_AUDITABLE 3
- 机制性 5 条：不适用（无任务准确率轴）

## 逐卡表

| 卡 | 对比（B−A） | 声称差值 | n | MDE80 | cluster CI95 (pp) | 判决 |
|---|---|---|---|---|---|---|
| G01 | Round2盲留出合并200: step-calc vs concise-reason | +14.50pp | 200 | 11.94 | 不可算 | SUPPORTED |
| G02 | 旧headline跨集对比: direct(held40 5/40) -> step-calc(merged200 185/200) | — | — | — | 不可算 | NOT_AUDITABLE |
| G03 | Round2 batch1 held40: step-calc vs concise-reason | +7.50pp | 40 | 26.70 | [+0.0, +17.5] | UNDERPOWERED |
| G04 | Round2 batch2 held160: step-calc vs concise-reason | +16.25pp | 160 | 13.35 | 不可算 | SUPPORTED |
| G05 | Round3 held40: reflect-retry vs step-calc(incumbent) | +0.00pp | 40 | 26.70 | [-7.5, +7.5] | UNDERPOWERED |
| G06 | Round3 held40: textgrad-prompt vs step-calc(incumbent) | +2.50pp | 40 | 26.70 | [-5.0, +12.5] | UNDERPOWERED |
| G07 | TrackA merged200: cot-zero vs step-calc | +1.00pp | 200 | 11.94 | [-3.0, +5.0] | UNDERPOWERED |
| G08 | TrackA merged200: few-shot vs step-calc | -2.50pp | 200 | 11.94 | [-7.5, +2.0] | UNDERPOWERED |
| G09 | TrackA merged200: step-calc vs direct | +78.50pp | 200 | 11.94 | [+72.5, +84.0] | SUPPORTED |
| G10 | TrackA merged200: cot-zero vs direct | +79.50pp | 200 | 11.94 | [+74.0, +85.0] | SUPPORTED |
| G11 | TrackA merged200: few-shot vs direct | +76.00pp | 200 | 11.94 | [+69.5, +82.0] | SUPPORTED |
| G12 | TrackA merged200: few-shot vs cot-zero | -3.50pp | 200 | 11.94 | [-7.5, +0.0] | UNDERPOWERED |
| G13 | TrackC gemma3:4b held40: cot-zero vs step-calc | +5.00pp | 40 | 26.70 | [+0.0, +12.5] | UNDERPOWERED |
| G14 | TrackC gemma3:4b held40: concise-reason vs step-calc | -7.50pp | 40 | 26.70 | [-20.0, +5.0] | UNDERPOWERED |
| G15 | TrackC qwen2:7b held40: cot-zero vs step-calc | -2.50pp | 40 | 26.70 | [-15.0, +10.0] | UNDERPOWERED |
| G16 | TrackC qwen2:7b held40: concise-reason vs step-calc | +5.00pp | 40 | 26.70 | [-7.5, +17.5] | UNDERPOWERED |
| G17 | TrackC llama3.1:8b held40: cot-zero vs step-calc | +5.00pp | 40 | 26.70 | [+0.0, +12.5] | UNDERPOWERED |
| G18 | TrackC llama3.1:8b held40: concise-reason vs step-calc | -2.50pp | 40 | 26.70 | [-15.0, +7.5] | UNDERPOWERED |
| G19 | TrackC gemma3:4b held40: cot-zero vs direct | +87.50pp | 40 | 26.70 | [+75.0, +97.5] | SUPPORTED |
| G20 | TrackC qwen2:7b held40: cot-zero vs direct | +80.00pp | 40 | 26.70 | [+65.0, +92.5] | SUPPORTED |
| G21 | TrackC llama3.1:8b held40: cot-zero vs direct | +95.00pp | 40 | 26.70 | [+87.5, +100.0] | SUPPORTED |
| G22 | 运行间方差rep1 held40: cot-zero vs step-calc | +5.00pp | 40 | 26.70 | [-5.0, +15.0] | UNDERPOWERED |
| G23 | 运行间方差rep2 held40: cot-zero vs step-calc | +2.50pp | 40 | 26.70 | [-5.0, +12.5] | UNDERPOWERED |
| G24 | 运行间方差rep3 held40: cot-zero vs step-calc | +2.50pp | 40 | 26.70 | [-5.0, +12.5] | UNDERPOWERED |
| G25 | TrackB SVAMP1000: step-calc vs direct | +27.30pp | 1000 | 5.34 | [+24.4, +30.3] | SUPPORTED |
| G26 | TrackB MultiArith180: step-calc vs direct | +51.67pp | 180 | 12.58 | [+44.4, +58.9] | SUPPORTED |
| G27 | TrackB ASDiv2249: step-calc vs direct | +19.43pp | 2249 | 3.56 | [+17.6, +21.4] | SUPPORTED |
| G28 | TrackB Amendment SVAMP999有效子集: cot-zero vs step-calc | +1.40pp | 999 | 5.34 | [+0.1, +2.7] | UNDERPOWERED |
| G29 | TrackB Amendment MultiArith180: cot-zero vs step-calc | +0.00pp | 180 | 12.58 | [+0.0, +0.0] | UNDERPOWERED |
| G30 | TrackB Amendment ASDiv2248: cot-zero vs step-calc | +0.18pp | 2248 | 3.56 | [-0.6, +0.9] | UNDERPOWERED |
| G31 | Task6提议器臂rep1 held40(Qwen3.8-27B AWQ): textgrad产物 vs cot-zero | -2.50pp | 40 | 26.70 | [-10.0, +5.0] | UNDERPOWERED |
| G32 | Round5消融FPR: R2(仅gain>0) vs R1(五键门控) | +40.00pp | 800 | — | 不可算 | NOT_AUDITABLE |
| G33 | Round5消融FPR: R7@8(best-of-8) vs R1(五键门控) | +97.00pp | 800 | — | 不可算 | NOT_AUDITABLE |
| G34 | QLoRA ability-b last_int口径: DPO adapter vs SFT base | +13.33pp | 60 | 21.80 | [-3.3, +30.0] | UNDERPOWERED |
| G35 | QLoRA ability-b first_answer口径: DPO adapter vs SFT base | -16.67pp | 60 | 21.80 | 不可算 | UNDERPOWERED |
| C1 | 精确 McNemar（双侧二项，非卡方） | 不适用 | — | 不适用 | 不适用 | N/A（机制） |
| C2 | 账本一致性断言（total_b - total_a == better - worse） | 不适用 | — | 不适用 | 不适用 | N/A（机制） |
| C4 | 晋升需 5 个证据键同时为 true | 不适用 | — | 不适用 | 不适用 | N/A（机制） |
| C5 | Ed25519 自签名绑定 manifest | 不适用 | — | 不适用 | 不适用 | N/A（机制） |
| C8 | 回滚可用（round1 原件已备份） | 不适用 | — | 不适用 | 不适用 | N/A（机制） |

## 逐卡原因与不能算 CI 的卡

- **G01**：|差| 14.50pp > MDE80 11.94pp，且有配对证据；CI 不可算（不可算：无逐题行）。 注：batch2 未落盘逐题行，合并集只能报 discordant 计数，不能算 cluster CI
- **G02**：跨集对比：两端点分属 held40（n=40）与 merged200（n=200），无同集合同 n 的对比载体；跨集相减不可判（源 RESULTS.md §4 溯源注记）。；CI 不可算（不适用：币种不匹配（置换零池 FPR，非任务准确率对比））。
- **G03**：|差| 7.50pp 未超过 MDE80 26.70pp；CI [+0.0, +17.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。 注：G01 合并 200 的 batch1 子集；与 G01/G04 不独立
- **G04**：|差| 16.25pp > MDE80 13.35pp，且有配对证据；CI 不可算（不可算：无逐题行）。 注：batch2 逐题行未落盘，只有权威 paired 计数，不能算 cluster CI
- **G05**：|差| 0.00pp 未超过 MDE80 26.70pp；CI [-7.5, +7.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G06**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-5.0, +12.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G07**：|差| 1.00pp 未超过 MDE80 11.94pp；CI [-3.0, +5.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G08**：|差| 2.50pp 未超过 MDE80 11.94pp；CI [-7.5, +2.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G09**：|差| 78.50pp > MDE80 11.94pp，且有配对证据；CI [+72.5, +84.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G10**：|差| 79.50pp > MDE80 11.94pp，且有配对证据；CI [+74.0, +85.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G11**：|差| 76.00pp > MDE80 11.94pp，且有配对证据；CI [+69.5, +82.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G12**：|差| 3.50pp 未超过 MDE80 11.94pp；CI [-7.5, +0.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G13**：|差| 5.00pp 未超过 MDE80 26.70pp；CI [+0.0, +12.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G14**：|差| 7.50pp 未超过 MDE80 26.70pp；CI [-20.0, +5.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G15**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-15.0, +10.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G16**：|差| 5.00pp 未超过 MDE80 26.70pp；CI [-7.5, +17.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G17**：|差| 5.00pp 未超过 MDE80 26.70pp；CI [+0.0, +12.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G18**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-15.0, +7.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G19**：|差| 87.50pp > MDE80 26.70pp，且有配对证据；CI [+75.0, +97.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G20**：|差| 80.00pp > MDE80 26.70pp，且有配对证据；CI [+65.0, +92.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G21**：|差| 95.00pp > MDE80 26.70pp，且有配对证据；CI [+87.5, +100.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G22**：|差| 5.00pp 未超过 MDE80 26.70pp；CI [-5.0, +15.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G23**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-5.0, +12.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G24**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-5.0, +12.5]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G25**：|差| 27.30pp > MDE80 5.34pp，且有配对证据；CI [+24.4, +30.3]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G26**：|差| 51.67pp > MDE80 12.58pp，且有配对证据；CI [+44.4, +58.9]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G27**：|差| 19.43pp > MDE80 3.56pp，且有配对证据；CI [+17.6, +21.4]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G28**：|差| 1.40pp 未超过 MDE80 5.34pp；CI [+0.1, +2.7]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。 注：源文件无 totals/pairs 块，计数由 details 直接重算；排除 1 个含 error 格任务: ['chal-513']
- **G29**：|差| 0.00pp 未超过 MDE80 12.58pp；CI [+0.0, +0.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G30**：|差| 0.18pp 未超过 MDE80 3.56pp；CI [-0.6, +0.9]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。
- **G31**：|差| 2.50pp 未超过 MDE80 26.70pp；CI [-10.0, +5.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。 注：空臂：注入正文 == BASE_PROMPT + 换行；数值只作对照健全性检查
- **G32**：币种不匹配：这是 800 个置换零池上的 FPR 差（零池共享题目、非独立），不是同组任务上两系统的成功率差；E2 的任务 MDE 与逐题配对 CI 不适用。保留源文件的配对 McNemar 操作性读法。；CI 不可算（不适用：币种不匹配（置换零池 FPR，非任务准确率对比））。
- **G33**：币种不匹配：这是 800 个置换零池上的 FPR 差（零池共享题目、非独立），不是同组任务上两系统的成功率差；E2 的任务 MDE 与逐题配对 CI 不适用。保留源文件的配对 McNemar 操作性读法。；CI 不可算（不适用：币种不匹配（置换零池 FPR，非任务准确率对比））。
- **G34**：|差| 13.33pp 未超过 MDE80 21.80pp；CI [-3.3, +30.0]（任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211））。 注：last_int 口径的 GAIN 是输出形状收敛伪影；显式 Answer 口径符号翻转
- **G35**：|差| 16.67pp 未超过 MDE80 21.80pp；CI 不可算（不可算：无逐题行）。 注：源文件只有解析器总计，无逐题行，不能算 cluster CI
- **C1**：机制存在性：evokit/stats.py 的实现与手算夹具一致；无两条策略的任务准确率差，MDE/CI 不适用。
- **C2**：机制存在性：断言在晋升/合并/验证三处执行；无任务准确率轴，MDE/CI 不适用。
- **C4**：机制存在性：五键布尔条件；无任务准确率轴，MDE/CI 不适用。
- **C5**：机制存在性：签名/验签代码与 bundle 哈希；无任务准确率轴，MDE/CI 不适用。
- **C8**：机制存在性：回滚目录与 registry 字段；无任务准确率轴，MDE/CI 不适用。

## 复现

```bash
python scripts/power_audit.py          # 写 results.json 与本文件
python scripts/power_audit.py --check  # 只复算，计数漂移即 exit 2
```

## 边界

- MDE80 是「换一批同分布题」的分辨尺，不是重跑翻转风险的估计；两条线的真实重跑噪声见各自 variance/flip 记录。
- 子集重叠：G03/G04 是 G01 的构成批次，G22–G24 是同一 40 题的三次重复，卡间不独立。
- G32/G33 的 800 个置换零池共享题目，Wilson 区间只作保守描述界；操作性读法是源文件的配对 McNemar。
- 机制类 5 条不是准确率对比；把它们算成 MDE 会是币种错误，本表明确标 N/A。
- 账本另有 26 条机制/范围/数据溯源/消融操作声明（C3、C6、C7、C9–C31），同样没有任务准确率轴，未进本表；这是口径选择，不是漏算。
