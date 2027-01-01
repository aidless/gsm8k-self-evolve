# 五问：gsm8k-self-evolve（2026-12-04）

题面：`.agent-memory/prompts/five-questions.md`（唯一载体）。本轮**只审不改**：不修改项目源码/数据，不提交，不 push。
底物：`git -C gsm8k-self-evolve status --porcelain` 无输出；`git -C gsm8k-self-evolve rev-parse HEAD` → `6a5d8afc6af3e72918b80d67ae5034ede804bcae`（`git -C gsm8k-self-evolve log -1 --oneline` → `6a5d8af feat(ability-b): token上限96→256可证伪实测 → MIXED(截断塌缩+退化并存)`）。

verifier（本轮实跑，命令原文 + 关键输出原文；下列每行数字均附命令或路径作为 source）：
- `python3 scripts/resource-guard.py --check` → `EXIT=1`；`python3 scripts/resource-guard.py --once --json` → `"level":"warn"`，`"mem_avail_gb":1.08`，`"cpu_temp":91.0`，`"gpu_util":96.0`，`"gpu_mem_free_pct":23.55`，原因含 `"可用内存 1.08G (7.21%) < 8.0%"`、`"CPU Tctl 91.0°C ≥ 88.0°C"`（`scripts/resource-guard.py`）。据此重活全部 `nice -n 10`。
- `cd gsm8k-self-evolve && nice -n 10 timeout 300 python3 -m pytest -q` → `256 passed in 182.54s (0:03:02)`，`PYTEST_EXIT=0`（命令输出）。
- `cd gsm8k-self-evolve && nice -n 10 timeout 120 python3 tools/verify_evidence_chain.py` → `ALL CHECKS PASSED: step-calc@ad35903f5cb4 ... p=1.0844e-06`，`VERIFY_EXIT=0`（命令输出）。
- `cd gsm8k-self-evolve && nice -n 10 timeout 120 python3 tools/verify_question_provenance.py` → 无 stdout，`PROV_EXIT=124`（命令输出；网络依赖见 `tools/verify_question_provenance.py:36-39`）。
- `cd gsm8k-self-evolve && nice -n 10 python3 scripts/audit_gate_rules.py` → `AUDIT PASS: all 340 recomputed figures equal the committed ablation.json (exit 0)`，`wall=5.27 s user=4.03 sys=0.47 maxrss=188436 KB`（命令输出）。
- `cd gsm8k-self-evolve && python3 -m pytest --version` → `pytest 7.4.4`；`python3 -c 'import cryptography; print(cryptography.__version__)'` → `50.0.2`；`python3 -V` → `Python 3.12.3`（命令输出）。
- `cd gsm8k-self-evolve && find evokit examples scripts tools jobs -name '*.py' -not -path '*/__pycache__/*' -print0 | xargs -0 wc -l | tail -1` → `11388 total`；`find tests -name '*.py' -not -path '*/__pycache__/*' -print0 | xargs -0 wc -l | tail -1` → `5031 total`（命令输出）。
- `python3 /tmp/gsm8k_dead_scan3.py gsm8k-self-evolve evokit examples scripts tools jobs` → `DIRS=evokit,examples,jobs,scripts,tools FILES=62 DEFS=355 ZERO_NAME_USE=11`（本轮临时 AST 扫描脚本 `/tmp/gsm8k_dead_scan3.py`，非项目文件）。

---

## 1. 把这段代码的性能提升 100 倍（题面 `.agent-memory/prompts/five-questions.md:29`）

**裁决：不采纳（本轮只审不改；实测提升 0 倍，且 100 倍目标与底物量纲不匹配）。** 证据：未改任何代码，`git -C gsm8k-self-evolve status --porcelain` 仍无输出（命令）；基线见 verifier 中 `verify_evidence_chain.py` 的 `wall=0.32 s` 与 `audit_gate_rules.py` 的 `wall=5.27 s`（`/usr/bin/time` 输出）。

- 快路径基线：`/usr/bin/time -f 'wall=%e s user=%U sys=%S maxrss=%M KB' nice -n 10 python3 tools/verify_evidence_chain.py` → `ALL CHECKS PASSED ... wall=0.32 s user=0.07 sys=0.05 maxrss=23816 KB`（命令输出）。其工作是一次 manifest 规范化哈希 + 五文件哈希 +  McNemar 重算（`tools/verify_evidence_chain.py:55-65`、`:75-122`）；0.32 s 已接近 CPython + `cryptography` 冷启动，100 倍目标即约 3.2 ms（由前述 `wall=0.32 s` 除以题面目标 `100`，题面 `.agent-memory/prompts/five-questions.md:29`），低于当前解释器启动成本，做不到。
- 重路径基线：`/usr/bin/time -f 'wall=%e s user=%U sys=%S maxrss=%M KB' nice -n 10 python3 scripts/audit_gate_rules.py` → `audit: recomputed 340 figures ... wall=5.27 s user=4.03 sys=0.47 maxrss=188436 KB`（命令输出；`README.md:323` 给出 800 个 null pools 的底物规模）。
- 瓶颈依据（profile，不是猜测）：`nice -n 10 python3 -m cProfile -s cumulative scripts/audit_gate_rules.py` → `19667835 function calls ... in 85.301 seconds`，`gate_rules.py:181(decide)` 调用 `18420` 次累计 `77.921 s`，`gate_rules.py:79(_totals)` 调用 `62453` 次累计 `65.887 s`，`gate_rules.py:86(_gain)` 调用 `60852` 次累计 `64.803 s`，`gate_rules.py:81(<genexpr>)` 调用 `8149847` 次（`cProfile` 输出）。`scripts/gate_rules.py:79-93` 每个 pool 反复线性扫 `items`；`scripts/audit_gate_rules.py:99-121` 在七规则重算中重复调用 `decide`。profile 本身比直跑慢（85.301 s vs 5.27 s，两个命令输出），只用于定位热点，不当作加速比。
- 真实可达收益：本轮未实施优化，实测倍数 `0`（`git status` 无变更）；若做「每个 pool 缓存 `_totals`/`_gain`/`_items_bc`」，预计是常数级而非 100 倍，**该预计未测量**，不写为收益。

## 2. 删掉一半代码，同时保留所有功能（题面 `.agent-memory/prompts/five-questions.md:33`）

**裁决：不采纳（可证安全删除量为 0 行；能删的都在承担功能或证据链）。** 证据：`wc -l` 与测试输出见 verifier；`git status --porcelain` 无输出（命令），没有删任何代码。

- 规模：`find evokit examples scripts tools jobs -name '*.py' ... | xargs -0 wc -l` → `11388 total`（生产/工具代码）；`find tests -name '*.py' ... | xargs -0 wc -l` → `5031 total`（测试）；全仓 Python `17883 total`（`find . -name '*.py' -not -path './.git/*' -print0 | xargs -0 wc -l | tail -1` 输出）。
- 功能保全判据：`nice -n 10 timeout 300 python3 -m pytest -q` → `256 passed in 182.54s (0:03:02)`（命令输出）；没有删测试、没有改断言（`git status --porcelain` 无输出）。
- 死符号扫描：`python3 /tmp/gsm8k_dead_scan3.py gsm8k-self-evolve evokit examples scripts tools jobs` → `FILES=62 DEFS=355 ZERO_NAME_USE=11`（命令输出）。逐个看这 11 处，例如 `evokit/lever_selector.py:127` 的 `interleaved_plan`、`evokit/weight_updater.py:128` 的 `cloud_lora_command`、`scripts/trackB_power.py:97` 的 `min_imbalance_to_fire`，均为公开 API 或规划/分析入口；无调用不等于无人使用，保守可证安全删除量为 0 行（判定依据：`nl -ba evokit/lever_selector.py | sed -n '127,141p'` 与 `nl -ba evokit/weight_updater.py | sed -n '128,140p'` 的命令输出）。
- 重复代码：`wc -l examples/gsm8k_evaluator.py signed/artifacts/gsm8k_evaluator.py results/rollback-before-round2/evaluator.round1.py` → `235 + 103 + 85 = 423` 行；`SequenceMatcher.ratio()` 三者两两为 `0.5917 / 0.4938 / 0.8617`（本轮 `python3 - <<'PY'` 使用 `difflib.SequenceMatcher` 的输出）。`signed/artifacts/` 是验签所依赖的字节副本（`tools/verify_evidence_chain.py:35-45`），`results/rollback-before-round2/` 是回滚证据（`README.md:204`）；删掉会破坏功能/证据，不是瘦身的合法来源。

## 3. 找出所有潜在的边界条件和逻辑漏洞（题面 `.agent-memory/prompts/five-questions.md:37`）

**裁决：采纳（枚举六类，发现 3 条可复现真漏洞；本轮不修，列待办）。** 方法：按输入域 / 并发 / 失败注入 / 资源上限 / 时序 / 权限逐类扫；「所有」不可证，故只报可复现项与已查判据。

**3.1 推理策略解析 fail-open（输入域）— 真漏洞** — `examples/gsm8k_evaluator.py:160-165`、`:193`
```python
pool = lines[-1] if lines else text
m = NUM_RE.findall(pool)
if not m:
    m = NUM_RE.findall(text)
...
return float(m[-1] if policy in REASONING_POLICIES else m[0])
```
复现：`cd gsm8k-self-evolve && python3 - <<'PY' ... ev.extract_number("12 plus 18 is 30.\nI cannot finish the calculation.", "step-calc") ... PY` → `30.0`；第二条 `ev.extract_number("1+1=2\nAnswer: not a number", "step-calc")` → `2.0`（命令输出）。模型最后一行没有答案时，仍把中间步骤数字当成最终答案并按 `got == expected` 计分（`examples/gsm8k_evaluator.py:222-223`）。修法：末行缺数字且无 `Answer:` 时返回 `None`，不回退到全文。验证：上述两条输入必须返回 `None`，现有 `tests/test_no_skill_arm.py:106-111` 的正例仍需通过。

**3.2 亚秒超时被截断为 0（时序 / 输入域）— 真漏洞** — `scripts/llm_backends.py:252-253`、`examples/gsm8k_evaluator.py:122-123`
```python
env = {BACKEND_ENV: self.kind, REQUEST_TIMEOUT_ENV: str(int(self.timeout))}
...
timeout = int(float(os.environ.get("EVO_REQUEST_TIMEOUT", 90)))
```
`--request-timeout 0.5` 通过 `scripts/run_proposer_arm.py:640-641` 的正数校验，但复现 `cd gsm8k-self-evolve && python3 - <<'PY' ... BackendConfig(... timeout=0.5 ...).child_env() ... PY` → `{'EVO_BACKEND': 'ollama', 'EVO_REQUEST_TIMEOUT': '0', ...}`，`evaluator_int_timeout= 0`（命令输出）。子进程得到 0 秒超时，`urllib` 立即可失败，却被记录为模型/传输失败而非参数错误。修法：传 `repr(float(self.timeout))`，子进程解析 float；或禁止小于 1 秒的超时。验证：`timeout=0.5` 时 `child_env()['EVO_REQUEST_TIMEOUT'] == '0.5'`。

**3.3 负 retry-backoff 触发未处理 ValueError（失败注入）— 真漏洞** — `scripts/run_proposer_arm.py:617-620`、`:640-643`、`scripts/llm_backends.py:145-146`
复现：`cd gsm8k-self-evolve && python3 - <<'PY' ... 本地 HTTPServer 恒返回 HTTP 503；lb.request_json(..., retries=1, backoff_base=-1.0) ... PY` → stderr `[transport] retry 1/1 after HTTP 503 ... (backoff -1.0s)`，stdout `EXC ValueError sleep length must be non-negative`（命令输出）。CLI 对 `--request-timeout`、`--request-retries` 有校验（`scripts/run_proposer_arm.py:640-643`），对 `--retry-backoff` 没有（`scripts/run_proposer_arm.py:617-620`），`time.sleep(delay)` 在 `scripts/llm_backends.py:146` 抛裸 `ValueError`，绕过 `TransportError` 契约。修法：CLI 拒绝负数；`request_json` 对 `delay < 0` 归一为 0 或显式报错。验证：`--retry-backoff -1` 必须 exit 2 且不进入 HTTP。

**已查无命中的类（给判据，不是「无需修改」）：**
- 并发：`scripts/run_proposer_arm.py` 用子进程 + 本地 HTTP stub 做端到端测试，`tests/test_run_proposer_arm.py:148-177` 对慢响应有断开与 quiet 处理；本轮 `pytest -q` → `256 passed`（命令输出），未发现共享可变全局状态（grep `grep -n 'global ' scripts/*.py evokit/*.py` 无命中，命令输出）。
- 资源上限：`--cap`/`--attempts-cap` 有显式预算字段与测试 `tests/test_run_proposer_arm.py:492-493`（`grep -n 'attempts-cap\|CALL_CAP' scripts/run_proposer_arm.py | head` 输出指向 `scripts/run_proposer_arm.py:184,626-632,767`）；本机重活因 `resource-guard --check` 的 `EXIT=1` 已 `nice -n 10`。
- 权限：评测器只读 `EVO_CANDIDATE`/`EVO_INPUT` 并输出 JSON（`examples/gsm8k_evaluator.py:198-231`）；本轮未发现以 root/写系统路径为前提的运行路径（`grep -n 'chmod|sudo|rm -rf' scripts/*.py tools/*.py` 无命中，命令输出）。
- 失败注入：HTTP 503/连接错误重试契约有单测（`tests/test_run_proposer_arm.py:313-346`），但负 backoff 未覆盖（3.3 复现）。
- 做不到：`nice -n 10 timeout 120 python3 tools/verify_question_provenance.py` → `PROV_EXIT=124` 且无 stdout（命令输出）；脚本在 `tools/verify_question_provenance.py:36-39` 用 `timeout=90` 访问 GitHub raw 两次以上（`:75-79` 再取一次 test split），本环境网络不通，无法本轮复核题目来源数字，不把缓存 JSON 当本次实测。

## 4. 假设你有无限时间，重新审视整个技术方案（题面 `.agent-memory/prompts/five-questions.md:41`）

**裁决：采纳 1 条真该改的方向（把「证据重算」从重复线性扫描改成缓存/一次性预聚合），不采纳整体重写。** 证据如下。

- 当前方案最贵的决定：每个分析脚本各自从原始 JSON 重算所有数字，并用自签名 bundle 冻结证据（`tools/verify_evidence_chain.py:1-23`、`:68-122`）。代价就是第 1 条的 `gate_rules.py:81(<genexpr>)` `8149847` 次调用与第 2 条的 `235 + 103 + 85 = 423` 行 evaluator 三份拷贝（分别来自 `cProfile` 输出和 `wc -l` 输出）：重算正确性靠处处重复扫描换来的。
- 如果今天重做：把 pool 的 `_totals`/`_gain`/`_items_bc` 作为 `pools.json` 的派生字段一次算好并校验（`scripts/gate_rules.py:79-93` 是瓶颈），`decide` 只读派生字段；evaluator 的签名版保留为只读 artifact，新增策略放独立模块，`tools/verify_evidence_chain.py:35-45` 继续只验字节。这不是把研究结论改掉，只改计算路径。
- 迁移成本与回滚点：影响面为 `11388 total` 行生产/工具代码与 `5031 total` 行测试（`wc -l` 输出），工作树干净（`git status --porcelain` 无输出），回滚为单个 commit `git revert`（底物 HEAD `6a5d8afc6af3e72918b80d67ae5034ede804bcae`，`git rev-parse HEAD` 输出）。人力和墙钟**未测量**，不写估算数字。
- 真该改 vs 更优雅：真该改 = 3.1–3.3 的 fail-open/边界问题 + 上述缓存；只更优雅 = 把五轮实验脚本合并成一个大 CLI，会破坏 `README.md:196-211` 的布局与可复算性，不采纳。
- 交叉检查：方案层的缓存只会改变第 1 条的计算成本，实测收益未测量，不能声称 100 倍（`git status` 无变更、无优化实测）；第 2 条的「删一半」仍然不成立，因为签名 artifact 与回滚副本必须保留（`tools/verify_evidence_chain.py:35-45`、`README.md:204`）。

## 5. 以顶级工程师的标准，把这个项目重新打磨一遍（题面 `.agent-memory/prompts/five-questions.md:45`）

**裁决：采纳（列出 3 项有判据的差距；本轮只审不改，改动列待办）。**

| # | 现状证据 | 差距 | 改法 | 验证方式 |
|---|---|---|---|---|
| 5.1 | `README.md:129-143` 写 `make repro` "No model calls, no network"，但 `Makefile:12-16` 的 `verify` 调用 `python3 tools/verify_question_provenance.py`，该脚本 `tools/verify_question_provenance.py:36-39` 访问 GitHub raw；本轮 `nice -n 10 timeout 120 python3 tools/verify_question_provenance.py` → `PROV_EXIT=124` 且无 stdout（命令输出） | 复现脚本宣称离线可跑但实际依赖网络，离线用户按 README 做会被卡住 | 给 provenance 脚本加 `--offline`，默认读 `results/rounds/round4/QUESTION_PROVENANCE.json` 里的 sha256 并只对本地题目做比对；README 同步改口径 | 断网时 `make repro` 的 verify 段 exit 0；联网时 `verify` 仍能与远端 sha256 对账 |
| 5.2 | `examples/gsm8k_evaluator.py:160-165,193` 的 fail-open 解析；`tests/test_no_skill_arm.py:106-111` 只覆盖「末行有 Answer」正例；本轮 `ev.extract_number("12 plus 18 is 30.\nI cannot finish the calculation.", "step-calc")` → `30.0`（命令输出） | 解析边界无负例测试，截断输出会被当成正确答案 | 补两条末行无答案的输入断言必须返回 `None`，再修解析器 | 修前新测试红、修后 `pytest -q` 全绿；本轮基线 `256 passed in 182.54s` |
| 5.3 | `scripts/run_proposer_arm.py:640-643` 校验 timeout/retries，但 `:617-620` 的 `--retry-backoff` 无校验；复现得到 `EXC ValueError sleep length must be non-negative`（命令输出） | CLI 参数边界不完整，非法输入绕开 `TransportError` 契约 | 对 `--retry-backoff`、`--max-tokens` 加范围校验，并把 `time.sleep` 的 delay 钳为非负 | `--retry-backoff -1` → exit 2；本地 503 stub 不再抛裸 `ValueError` |

不属于本轮的差距：`requirements.txt:9` 写 `pytest>=8,<10`，本机 `python3 -m pytest --version` → `pytest 7.4.4`（命令输出）；这是环境不一致，项目测试仍 `256 passed`（命令输出），留待 CI 侧确认，不在「只审不改」的本轮改。CI 工作流存在（`find .github/workflows -maxdepth 1 -type f` → `ci.yml/verify.yml/publish.yml/packaging.yml/sast.yml/pr-checks.yml`，命令输出），本轮未验证远端 CI 实跑结果。

---

## 待办 / 未做

- **未做（本轮只审不改）**：3.1 解析 fail-open、3.2 timeout 截断、3.3 负 backoff 崩溃；5.1–5.3 的测试/文档/CLI 修补；第 4 条的 pool 派生字段缓存。建议顺序：先补 5.2 的两条负例测试，再修 3.1；然后 3.2、3.3、5.1、5.3；缓存最后做且必须与 `audit_gate_rules.py` 的 `340 figures` 对账（命令输出）。
- **做不到**：`100 倍` 性能目标（`verify_evidence_chain.py` 基线 `wall=0.32 s`，100 倍约 3.2 ms，低于解释器启动；`audit_gate_rules.py` 未实施优化，实测提升 `0 倍`，来源为 `git status` 无变更与两个 time 命令输出）；「找出所有边界」的穷尽性证明（六类已枚举，3 条可复现漏洞见上）；网络题目来源复核（`PROV_EXIT=124`，`tools/verify_question_provenance.py:36-39`）。
- **没做**：不改源码/数据、不提交、不 push（`git status --porcelain` 无输出；AGENTS.md 第 3 条）。
- **一句话总结**：先补末行无答案的解析负例测试并修 3.1 的 fail-open，因为它能把「模型没算完」静默计成正确答案（`examples/gsm8k_evaluator.py:160-165,193` + 复现输出 `30.0`）。
