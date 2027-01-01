# PREREG — Same questions, two harnesses (24 × 2), 2026-12-11

> Status: **pre-registered design, not executed.** No model calls were made while
> writing this file. Run only after the preconditions in §4 pass.
> Owner: gsm8k-self-evolve line. Scope: this repo only; no edits to the five
> `agent-*-lab/` repos.
> Why this file exists: the most likely reviewer objection to any cross-model
> number is that the harness, not the model, produced the difference. E9 in
> `agent-eval-lab` already states that opencode and codex runs are not the same
> experiment (different harness, provider, and model string). This prereg turns
> that warning into a runnable contrast on this repo's own questions.

## 1. Question and claim boundary

**Question.** Holding the question set fixed at 24 items, does the same model
produce a different pass rate when invoked through harness A vs harness B?

**Claim this design can support.** A *screen* for a large harness-attributable
difference (≥ 34.5 pp at n = 24 under the E2 corpus caliber). It cannot detect
small effects: 10 pp would need n ≈ 286 (same formula). A null result is
"no large harness difference detected at n = 24", **not** "the harnesses are
equivalent".

**Claim this design must not support.** It must not be reported as a model
comparison, a ranking, or evidence that one harness is "better" in general.
If the model string or provider differs between harnesses, the contrast is a
**bundle** (harness + provider + model-string) and must be labelled as such.

## 2. Frozen question set

- Source: `examples/heldout-batch2-160.json` (160 GSM8K test items already used
  by the main line; never part of the evolve loop).
- Selection rule (deterministic, frozen now): take the case list in file order,
  `cases[::6]`, then the first 24. This yields exactly 24 IDs:
  `held2-001, 007, 013, 019, 025, 031, 037, 043, 049, 055, 061, 067, 073, 079,
  085, 091, 097, 103, 109, 115, 121, 127, 133, 139`.
- Payload hash (JSON of the 24 selected cases, `sort_keys=True`,
  `ensure_ascii=False`):
  `sha256 = 24788ebf7184cf1625dbb8eaecb3bdfd20cd49b043fd7836300c0ff0fac46697`.
- No item may be added, dropped, or replaced after this file is committed.
  If a harness cannot run an item, record it as a failure row, do not swap it.

## 3. Arms, repeats, and budget

| arm | harness | invocation (exact command family) | repeats |
|---|---|---|---|
| A | opencode | `opencode run --format json` (version recorded at run time) | 3 per item |
| B | codex | `codex exec` (version recorded at run time) | 3 per item |

- **24 items × 2 harnesses × 3 repeats = 144 runs.** Budget ceiling: 144 valid
  runs, 288 attempts (retry only transport failures; a transport failure is not
  data). Cost ceiling: report actual cost from each harness's JSON; stop if the
  projected cost exceeds the budget written in the run ticket.
- The same prompt text is used in both arms:
  `"<question>\nAnswer with only the number."` — no harness-specific hints,
  no tools, no system-prompt additions beyond what the harness injects.
- Temperature/reasoning controls are recorded per arm, not assumed equal. If a
  harness does not expose a control, that is a disclosed confound, not a
  reason to silently change the other arm.

## 4. Preconditions (fail-closed; any failure → do not run)

1. **Same model string, proven from the raw JSON.** `model` fields must be
   byte-identical across the two arms. If not, relabel the study as
   "harness+provider bundle" before running; do not call it a harness contrast.
2. **Same scoring function.** Strict full-string match after
   `strip().lower()` and trailing-period removal, identical to E5/E6/E9.
   A second normalized scorer is reported as sensitivity only.
3. **Raw outputs persisted.** Each run writes `task_id, repeat, harness,
   model, prompt_sha256, response_raw, correct, latency_s, effective_tokens,
   cost_usd, rc`. `effective_tokens = input_tokens + cache_read` when the
   harness reports cache reads (E9 semantics); otherwise record the raw fields
   and mark the derivation unavailable.
4. **No silent retries.** A non-zero rc/timeout is a failure row. Retries are
   allowed only for transport failures and are counted in `attempts`.

## 5. Decision rule (locked before data)

Let `p_A`, `p_B` be per-item mean pass over the 3 repeats, and
`Δ = p_B − p_A` in percentage points. The primary test is a **paired exact
McNemar** on the 24 item-level majorities (tie → not discordant), two-sided
α = 0.05. The power screen uses the E2 corpus caliber:

- `MDE80(n=24) = 34.46 pp` (mean_var = 0.18160416666666668; same formula as
  `scripts/power_audit.py`).
- **Screen positive:** `|Δ| ≥ 34.46 pp` **and** McNemar p < 0.05 **and** the
  task-level paired bootstrap 95% CI excludes 0.
- **Not detected:** otherwise. Report the CI and the observed discordant
  counts; do not describe a non-significant result as equivalence.
- Always report the per-arm effective tokens and cost; a harness difference in
  cost without a pass-rate difference is still a result, but it is a cost
  result, not a capability result.

## 6. What would make this design uninformative

- Both harnesses inject different system prompts/tool lists and the
  difference cannot be disabled → the contrast is a bundle, not a harness test.
- The 24 items saturate (both arms 24/24) → no discordant pairs; report the
  ceiling and do not compute McNemar (it would be vacuous).
- One arm has < 90% rc=0 rows after transport retries → report the failure
  rows and do not impute missing runs.

## 7. Outputs and registration

Planned output directory (created only when the run happens):
`results/harness-contrast/` with `raw.jsonl`, `summary.json`, and
`SUMMARY.md`. The summary must carry: model-string equality check, per-arm
rc/valid/total, `p_A`, `p_B`, Δ, McNemar b/c/p, bootstrap CI, MDE80, token and
cost totals, and the list of every dropped/failed row.

This prereg is frozen on 2026-12-11. Any change after the first model call is
an amendment with a date and reason; the original text stays in history.

## 8. Reproduction of the frozen set (no model calls)

```bash
python - <<'PY'
import json, hashlib
cases = json.load(open("examples/heldout-batch2-160.json"))["cases"]
sel = [c for c in cases][::6][:24]
payload = json.dumps(sel, ensure_ascii=False, sort_keys=True).encode()
print(len(sel), [c["id"] for c in sel])
print(hashlib.sha256(payload).hexdigest())
PY
```

Expected: 24 IDs listed in §2 and
`24788ebf7184cf1625dbb8eaecb3bdfd20cd49b043fd7836300c0ff0fac46697`.
