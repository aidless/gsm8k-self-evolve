#!/usr/bin/env python3
"""E10-template power audit for gsm8k-self-evolve claims.

For each of the 35 empirical claim cards in paper/e10-power/claims_registry.json:
  - recompute the paired counts from the raw result file in this repo;
  - add MDE80 (E2 corpus mean_var caliber);
  - add a task-level cluster CI (paired bootstrap, resampling unit = question);
  - assign SUPPORTED / UNDERPOWERED / NOT_AUDITABLE with the E10 decision rule.

The five mechanism/scope claims in the same paper (C1, C2, C4, C5, C8) have no
task accuracy axis; they are listed in the report as N/A with the reason, so the
report covers 40 rows without pretending they are accuracy comparisons.

Zero network, zero model calls.  Run:
    python scripts/power_audit.py
    python scripts/power_audit.py --check   # exit 2 if a recomputed count drifts
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "paper" / "e10-power" / "claims_registry.json"
MEAN_VAR_REF = ROOT / "paper" / "e10-power" / "mean_var_reference.json"
OUT_JSON = ROOT / "paper" / "e10-power" / "results.json"
OUT_MD = ROOT / "paper" / "E10-POWER-AUDIT.md"

Z_975 = 1.959963984540054
Z_80 = 0.8416212335729143
BOOT_N = 2000
BOOT_SEED = 20261211

# Mechanism / scope claims from paper/CLAIM_LEDGER.md that are not task accuracy
# contrasts.  They are reported as N/A rather than forced through a power formula.
MECHANISM_CLAIMS = [
    (
        "C1",
        "精确 McNemar（双侧二项，非卡方）",
        "机制存在性：evokit/stats.py 的实现与手算夹具一致；无两条策略的任务准确率差，MDE/CI 不适用。",
    ),
    (
        "C2",
        "账本一致性断言（total_b - total_a == better - worse）",
        "机制存在性：断言在晋升/合并/验证三处执行；无任务准确率轴，MDE/CI 不适用。",
    ),
    (
        "C4",
        "晋升需 5 个证据键同时为 true",
        "机制存在性：五键布尔条件；无任务准确率轴，MDE/CI 不适用。",
    ),
    (
        "C5",
        "Ed25519 自签名绑定 manifest",
        "机制存在性：签名/验签代码与 bundle 哈希；无任务准确率轴，MDE/CI 不适用。",
    ),
    (
        "C8",
        "回滚可用（round1 原件已备份）",
        "机制存在性：回滚目录与 registry 字段；无任务准确率轴，MDE/CI 不适用。",
    ),
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def mde80_pp(n: int, mean_var: float) -> float:
    se = math.sqrt(2.0 * mean_var / n)
    return (Z_975 + Z_80) * se * 100.0


def n_required(mean_var: float, diff_pp: float) -> int | None:
    if not diff_pp:
        return None
    frac = abs(diff_pp) / 100.0
    return math.ceil(2.0 * mean_var * ((Z_975 + Z_80) / frac) ** 2)


def bootstrap_paired_ci(diffs: list[int]) -> dict:
    """Task-level percentile bootstrap CI; the resampling unit is the question."""
    n = len(diffs)
    rng = random.Random(BOOT_SEED)
    boot = []
    for _ in range(BOOT_N):
        boot.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    boot.sort()
    lo_idx = min(BOOT_N - 1, max(0, int(0.025 * BOOT_N)))
    hi_idx = min(BOOT_N - 1, max(0, int(0.975 * BOOT_N) - 1))
    return {
        "mean_diff_pp": 100.0 * sum(diffs) / n,
        "ci_low_pp": 100.0 * boot[lo_idx],
        "ci_high_pp": 100.0 * boot[hi_idx],
        "n_tasks": n,
        "n_boot": BOOT_N,
        "seed": BOOT_SEED,
        "cluster": "question",
    }


def pairs_from_details(details: dict, a: str, b: str):
    """Return (diffs, a_passed, b_passed, excluded_ids) from per-question details."""
    diffs: list[int] = []
    ta = tb = 0
    excluded: list[str] = []
    for tid in sorted(details):
        entry = details[tid]
        ea, eb = entry.get(a), entry.get(b)
        if (
            not isinstance(ea, dict)
            or not isinstance(eb, dict)
            or "passed" not in ea
            or "passed" not in eb
            or "error" in ea
            or "error" in eb
        ):
            excluded.append(tid)
            continue
        va, vb = bool(ea["passed"]), bool(eb["passed"])
        ta += va
        tb += vb
        diffs.append(int(vb) - int(va))
    return diffs, ta, tb, excluded


def map_from_detail_list(block: dict) -> dict[str, bool]:
    return {row["id"]: bool(row["passed"]) for row in block["details"]}


def diffs_from_maps(amap: dict, bmap: dict):
    ids = sorted(set(amap) & set(bmap))
    return ids, [int(bmap[i]) - int(amap[i]) for i in ids]


def discordant(diffs: list[int]) -> dict:
    return {
        "a_only": sum(1 for d in diffs if d == -1),
        "b_only": sum(1 for d in diffs if d == 1),
        "both_same": sum(1 for d in diffs if d == 0),
    }


def resolve_file(rel: str) -> Path:
    prefix = "gsm8k-self-evolve/"
    if rel.startswith(prefix):
        rel = rel[len(prefix) :]
    return ROOT / rel


def extract(claim: dict):
    """Recompute one claim from raw repo files.  Returns a dict of raw quantities."""
    ex = claim["extractor"]
    a, b = claim.get("policy_a"), claim.get("policy_b")
    r = {
        "a_passed": claim.get("claimed_a_passed"),
        "b_passed": claim.get("claimed_b_passed"),
        "n": claim.get("claimed_n"),
        "diffs": None,
        "discordant": None,
        "paired_evidence": "none",
        "notes": [],
        "forced_na_reason": None,
        "carrier_ok": False,
        "flip": "未测",
    }

    if ex == "pairs_details":
        data = load_json(resolve_file(claim["file"]))
        diffs, ta, tb, excluded = pairs_from_details(data["details"], a, b)
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=len(diffs),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        src_totals = data.get("totals") or {}
        ok = bool(src_totals.get(a) == ta and src_totals.get(b) == tb) if src_totals else True
        if not src_totals:
            r["notes"].append("源文件无 totals/pairs 块，计数由 details 直接重算")
        pair = (data.get("pairs") or {}).get(claim["pair_key"])
        if pair is not None:
            d = r["discordant"]
            ok = ok and pair.get("better") == d["b_only"] and pair.get("worse") == d["a_only"]
            if diffs:
                ok = ok and abs(pair.get("gain", 0) - (tb - ta) / len(diffs)) < 1e-12
        r["carrier_ok"] = bool(ok)
        if excluded:
            r["notes"].append(f"排除 {len(excluded)} 个含 error 格任务: {excluded}")

    elif ex == "details_list_round3":
        data = load_json(ROOT / "results/rounds/round3/heldout40-round3.json")
        amap, bmap = map_from_detail_list(data[a]), map_from_detail_list(data[b])
        ids, diffs = diffs_from_maps(amap, bmap)
        r.update(
            a_passed=sum(amap[i] for i in ids),
            b_passed=sum(bmap[i] for i in ids),
            n=len(ids),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        src = (data.get("paired") or {}).get(b)
        ok = data[a]["passed"] == r["a_passed"] and data[b]["passed"] == r["b_passed"]
        if src is not None:
            ok = ok and src.get("better") == r["discordant"]["b_only"]
            ok = ok and src.get("worse") == r["discordant"]["a_only"]
        r["carrier_ok"] = bool(ok)

    elif ex == "details_list_heldout_round2":
        data = load_json(ROOT / "results/heldout-round2-result.json")
        amap, bmap = map_from_detail_list(data[a]), map_from_detail_list(data[b])
        ids, diffs = diffs_from_maps(amap, bmap)
        r.update(
            a_passed=sum(amap[i] for i in ids),
            b_passed=sum(bmap[i] for i in ids),
            n=len(ids),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        r["carrier_ok"] = bool(
            data[a]["passed"] == r["a_passed"] and data[b]["passed"] == r["b_passed"]
        )
        r["notes"].append("G01 合并 200 的 batch1 子集；与 G01/G04 不独立")

    elif ex == "merged_bundle":
        batch1 = load_json(ROOT / "results/heldout-round2-result.json")
        batch2 = load_json(ROOT / "results/heldout-batch2-result.json")
        bundle = load_json(ROOT / "signed/bundle.json")
        ta = batch1["concise_reason"]["passed"] + batch2["concise_reason"]["passed"]
        tb = batch1["step_calc"]["passed"] + batch2["step_calc"]["passed"]
        n = batch1["concise_reason"]["total"] + batch2["concise_reason"]["total"]
        ev = bundle["manifest"]["heldout_evidence"]
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=n,
            discordant={"b_only": ev["paired_better"], "a_only": ev["paired_worse"]},
            paired_evidence="discordant_counts_only",
        )
        r["carrier_ok"] = bool(
            ev["concise_reason_passed"] == ta
            and ev["step_calc_passed"] == tb
            and ev["n"] == n
            and ev["paired_better"] - ev["paired_worse"] == tb - ta
        )
        r["notes"].append("batch2 未落盘逐题行，合并集只能报 discordant 计数，不能算 cluster CI")

    elif ex == "batch2_counts":
        batch2 = load_json(ROOT / "results/heldout-batch2-result.json")
        ta, tb, n = batch2[a]["passed"], batch2[b]["passed"], batch2[a]["total"]
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=n,
            discordant={
                "b_only": batch2["paired"]["step_better"],
                "a_only": batch2["paired"]["concise_better"],
            },
            paired_evidence="discordant_counts_only",
        )
        r["carrier_ok"] = bool(
            tb - ta == batch2["paired"]["step_better"] - batch2["paired"]["concise_better"]
        )
        r["notes"].append("batch2 逐题行未落盘，只有权威 paired 计数，不能算 cluster CI")

    elif ex == "cross_set_old":
        held = load_json(ROOT / "results/heldout-result.json")
        bundle = load_json(ROOT / "signed/bundle.json")
        ev = bundle["manifest"]["heldout_evidence"]
        r.update(
            a_passed=held["direct-baseline"]["passed"],
            b_passed=ev["step_calc_passed"],
            n=None,
            discordant={"b_only": ev["paired_better"], "a_only": ev["paired_worse"]},
            paired_evidence="none",
        )
        r["carrier_ok"] = bool(
            held["direct-baseline"]["passed"] == claim["claimed_a_passed"]
            and ev["step_calc_passed"] == claim["claimed_b_passed"]
        )
        r["forced_na_reason"] = (
            "跨集对比：两端点分属 held40（n=40）与 merged200（n=200），"
            "无同集合同 n 的对比载体；跨集相减不可判（源 RESULTS.md §4 溯源注记）。"
        )

    elif ex == "variance_rep":
        data = load_json(resolve_file(claim["file"]))
        diffs, ta, tb, excluded = pairs_from_details(data["details"], a, b)
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=len(diffs),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
            flip="同配置 3 次重复（rep1-3）逐题 passed 序列；按 E14 的 R=10 标准，R=3 只作描述性稳定性检查，不作显著性判定。",
        )
        r["carrier_ok"] = bool(
            (data.get("totals") or {}).get(a) == ta and (data.get("totals") or {}).get(b) == tb
        )
        if excluded:
            r["notes"].append(f"排除 {len(excluded)} 个含 error 格任务: {excluded}")

    elif ex == "proposer_rep1":
        data = load_json(ROOT / "results/rounds/round5/proposer-arm-qwen38-27b-run2.json")
        diffs, ta, tb, excluded = pairs_from_details(data["details"], a, b)
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=len(diffs),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        hl = data["headline"]
        agree = data["repeats"]["agreement_vs_rep1"]["2"]
        r["carrier_ok"] = bool(
            data["totals"].get(a) == ta
            and data["totals"].get(b) == tb
            and hl["total_inc"] == ta
            and hl["total_chal"] == tb
            and agree[a]["rep1_pass"] == ta
            and agree[b]["rep1_pass"] == tb
        )
        r["notes"].append("空臂：注入正文 == BASE_PROMPT + 换行；数值只作对照健全性检查")
        r["flip"] = (
            f"R=2：rep2 无逐题行，按 agreement 计数折算；cot-zero disagree "
            f"{agree[a]['disagree']}/{agree[a]['n']}，textgrad disagree "
            f"{agree[b]['disagree']}/{agree[b]['n']}"
        )

    elif ex == "excerpt_details":
        # E10 used a passed-flag excerpt to avoid copying >200KB ASDiv files.
        # Here the full source file is already in this repo; read it directly.
        rel = claim["file"].replace(".excerpt.jsonl", ".json")
        data = load_json(resolve_file(rel))
        diffs, ta, tb, excluded = pairs_from_details(data["details"], a, b)
        r.update(
            a_passed=ta,
            b_passed=tb,
            n=len(diffs),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        src_totals = data.get("totals") or {}
        # Amendment files may carry only details (no totals/pairs).  In that case
        # the recomputation is the carrier check itself; do not call it a mismatch.
        r["carrier_ok"] = (
            bool(src_totals.get(a) == ta and src_totals.get(b) == tb) if src_totals else True
        )
        if not src_totals:
            r["notes"].append("源文件无 totals/pairs 块，计数由 details 直接重算")
        if excluded:
            r["notes"].append(f"排除 {len(excluded)} 个含 error 格任务: {excluded}")

    elif ex == "ability_details":
        data = load_json(ROOT / "results/qlora-ability-b/ability_report.json")
        amap = {row["id"]: bool(row["correct"]) for row in data["details"]["base"]}
        bmap = {row["id"]: bool(row["correct"]) for row in data["details"]["adapter"]}
        ids, diffs = diffs_from_maps(amap, bmap)
        r.update(
            a_passed=sum(amap[i] for i in ids),
            b_passed=sum(bmap[i] for i in ids),
            n=len(ids),
            diffs=diffs,
            discordant=discordant(diffs),
            paired_evidence="per_task_rows",
        )
        r["carrier_ok"] = bool(
            data["base"]["passed"] == r["a_passed"] and data["adapter"]["passed"] == r["b_passed"]
        )
        r["notes"].append("last_int 口径的 GAIN 是输出形状收敛伪影；显式 Answer 口径符号翻转")

    elif ex == "ability_parser_totals":
        sens = load_json(ROOT / "results/qlora-ability-b/parser_sensitivity.json")
        pp = sens["per_parser"]["first_answer"]
        r.update(
            a_passed=pp["sft_passed"],
            b_passed=pp["dpo_passed"],
            n=pp["total"],
            paired_evidence="none",
        )
        r["carrier_ok"] = bool(
            abs(pp["delta"] - (pp["dpo_passed"] - pp["sft_passed"]) / pp["total"]) < 1e-4
        )
        r["notes"].append("源文件只有解析器总计，无逐题行，不能算 cluster CI")

    elif ex == "ablation_fpr":
        data = load_json(ROOT / "results/rounds/round5/ablation.json")
        pooled = data["fpr"]["pooled"]
        key_b = "R7" if b == "R7@8" else b
        ea, eb = pooled[a], pooled[key_b]
        n = ea.get("total") or sum(p["rules"][a]["total"] for p in data["fpr"]["per_source_pool"])
        r.update(a_passed=ea["promoted"], b_passed=eb["promoted"], n=n, paired_evidence="none")
        r["carrier_ok"] = True
        r["forced_na_reason"] = (
            "币种不匹配：这是 800 个置换零池上的 FPR 差（零池共享题目、非独立），"
            "不是同组任务上两系统的成功率差；E2 的任务 MDE 与逐题配对 CI 不适用。"
            "保留源文件的配对 McNemar 操作性读法。"
        )
        r["flip"] = "未测：零模型调用，无重复运行"

    else:
        raise SystemExit(f"unknown extractor: {ex}")

    return r


def build_card(claim: dict, mean_var: float) -> dict:
    raw = extract(claim)
    n = raw["n"]
    diff_pp = None
    if raw["a_passed"] is not None and raw["b_passed"] is not None and n:
        diff_pp = 100.0 * (raw["b_passed"] - raw["a_passed"]) / n
    # Currency-mismatched cards (FPR on permutation nulls) do not get an
    # accuracy-scale MDE; showing one would invite the exact misreading E10 warns
    # about.  Keep the observed difference, mark the power column N/A.
    mde = None if raw["forced_na_reason"] else (mde80_pp(n, mean_var) if n else None)

    ci = None
    if raw["forced_na_reason"]:
        ci_basis = "不适用：币种不匹配（置换零池 FPR，非任务准确率对比）"
    elif not raw["diffs"]:
        ci_basis = "不可算：无逐题行"
    else:
        ci_basis = None
    if raw["diffs"]:
        ci = bootstrap_paired_ci(raw["diffs"])
        ci_basis = "任务级配对 bootstrap（重采样单位=题，2000 次，种子 20261211）"

    if raw["forced_na_reason"]:
        verdict = "NOT_AUDITABLE"
        reason = raw["forced_na_reason"]
    elif diff_pp is None or mde is None:
        verdict = "NOT_AUDITABLE"
        reason = "无同集合同 n 的对比载体，MDE/CI 不可定义"
    elif abs(diff_pp) > mde and raw["paired_evidence"] != "none":
        verdict = "SUPPORTED"
        reason = f"|差| {abs(diff_pp):.2f}pp > MDE80 {mde:.2f}pp，且有配对证据"
    else:
        verdict = "UNDERPOWERED"
        reason = (
            f"|差| {abs(diff_pp):.2f}pp 未超过 MDE80 {mde:.2f}pp"
            if abs(diff_pp) <= mde
            else "差值超过 MDE80 但没有配对证据，不能判 SUPPORTED"
        )

    return {
        "id": claim["id"],
        "title": claim["title"],
        "direction": claim.get("direction") or f"{claim.get('policy_b')} - {claim.get('policy_a')}",
        "a_passed": raw["a_passed"],
        "b_passed": raw["b_passed"],
        "n": n,
        "diff_pp": diff_pp,
        "mde80_pp": mde,
        "n_required_mde80_le_diff": (
            n_required(mean_var, diff_pp) if diff_pp and not raw["forced_na_reason"] else None
        ),
        "paired_ci_95_pp": ci,
        "paired_ci_basis": ci_basis,
        "paired_evidence": raw["paired_evidence"],
        "discordant": raw["discordant"],
        "flip": raw["flip"],
        "verdict": verdict,
        "verdict_reason": reason,
        "carrier_ok": raw["carrier_ok"],
        "notes": raw["notes"],
        "source_refs": claim.get("source_refs", []),
    }


def fmt_ci(card: dict) -> str:
    ci = card["paired_ci_95_pp"]
    if not ci:
        return "不可算"
    return f"[{ci['ci_low_pp']:+.1f}, {ci['ci_high_pp']:+.1f}]"


def render_md(cards: list[dict], mechanism: list[tuple], mean_var: float) -> str:
    counts = {"SUPPORTED": 0, "UNDERPOWERED": 0, "NOT_AUDITABLE": 0}
    for c in cards:
        counts[c["verdict"]] += 1
    lines = [
        "# E10 模板 · gsm8k-self-evolve 40 条声明功效审计（MDE80 + 任务级 cluster CI）",
        "",
        "> 复算入口：`python scripts/power_audit.py`（只读本仓落盘结果，零网络、零模型调用）。",
        "> 结果 JSON：`paper/e10-power/results.json`。本表的所有数字由脚本从原始结果文件重算，不抄 E10 的判决。",
        "",
        "## 口径",
        "",
        f"- MDE80：`(z0.975+z0.80)*sqrt(2*mean_var/n)`，`mean_var={mean_var:.17g}`，",
        "  来源 `paper/e10-power/mean_var_reference.json`（E2 语料 mean_var；n=45 的 MDE80 对表值 25.169551829527453pp）。",
        "- cluster CI：任务级配对 bootstrap，重采样单位 = 题，2000 次，种子 20261211，",
        "  报 2.5/97.5 百分位。只在源文件有逐题 `passed` 行时计算；只有 discordant 计数的卡标「不可算」并写明原因。",
        "- 判决：|差值| > MDE80 且有配对证据 → SUPPORTED；否则 UNDERPOWERED；",
        "  无同集合同 n 载体或币种不匹配 → NOT_AUDITABLE。判决规则沿用 E10，不另设新阈值。",
        "- 40 行 = 35 条经验性对比（G01–G35）+ 5 条机制/范围声明（C1/C2/C4/C5/C8，MDE/CI 不适用）。",
        "",
        "## 计数",
        "",
        f"- 经验性 35 条：SUPPORTED {counts['SUPPORTED']} / UNDERPOWERED {counts['UNDERPOWERED']} / NOT_AUDITABLE {counts['NOT_AUDITABLE']}",
        f"- 机制性 5 条：不适用（无任务准确率轴）",
        "",
        "## 逐卡表",
        "",
        "| 卡 | 对比（B−A） | 声称差值 | n | MDE80 | cluster CI95 (pp) | 判决 |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in cards:
        diff = "—" if c["diff_pp"] is None else f"{c['diff_pp']:+.2f}pp"
        n = "—" if c["n"] is None else str(c["n"])
        mde = "—" if c["mde80_pp"] is None else f"{c['mde80_pp']:.2f}"
        lines.append(
            f"| {c['id']} | {c['title']} | {diff} | {n} | {mde} | {fmt_ci(c)} | {c['verdict']} |"
        )
    for cid, title, reason in mechanism:
        lines.append(f"| {cid} | {title} | 不适用 | — | 不适用 | 不适用 | N/A（机制） |")

    lines += ["", "## 逐卡原因与不能算 CI 的卡", ""]
    for c in cards:
        note = f" 注：{'；'.join(c['notes'])}" if c["notes"] else ""
        lines.append(
            f"- **{c['id']}**：{c['verdict_reason']}；CI {fmt_ci(c)}（{c['paired_ci_basis']}）。{note}"
        )
    for cid, title, reason in mechanism:
        lines.append(f"- **{cid}**：{reason}")

    lines += [
        "",
        "## 复现",
        "",
        "```bash",
        "python scripts/power_audit.py          # 写 results.json 与本文件",
        "python scripts/power_audit.py --check  # 只复算，计数漂移即 exit 2",
        "```",
        "",
        "## 边界",
        "",
        "- MDE80 是「换一批同分布题」的分辨尺，不是重跑翻转风险的估计；两条线的真实重跑噪声见各自 variance/flip 记录。",
        "- 子集重叠：G03/G04 是 G01 的构成批次，G22–G24 是同一 40 题的三次重复，卡间不独立。",
        "- G32/G33 的 800 个置换零池共享题目，Wilson 区间只作保守描述界；操作性读法是源文件的配对 McNemar。",
        "- 机制类 5 条不是准确率对比；把它们算成 MDE 会是币种错误，本表明确标 N/A。",
        "- 账本另有 26 条机制/范围/数据溯源/消融操作声明（C3、C6、C7、C9–C31），同样没有任务准确率轴，未进本表；这是口径选择，不是漏算。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="recompute only; exit 2 on drift")
    args = parser.parse_args()

    registry = load_json(REGISTRY)
    ref = load_json(MEAN_VAR_REF)
    mean_var = float(ref["mean_var_corpus"])

    cross = mde80_pp(45, mean_var)
    expected = float(ref["provenance"]["crosscheck_n45_mde80_pp"])
    if abs(cross - expected) > 1e-9:
        print(f"FAIL: mean_var crosscheck n=45 MDE80 {cross} != {expected}", file=sys.stderr)
        return 2

    cards = [build_card(c, mean_var) for c in registry["claims"]]
    if len(cards) != 35:
        print(f"FAIL: expected 35 empirical cards, got {len(cards)}", file=sys.stderr)
        return 2

    counts = {"SUPPORTED": 0, "UNDERPOWERED": 0, "NOT_AUDITABLE": 0}
    for c in cards:
        counts[c["verdict"]] += 1

    # E10 reference counts for the same 35 gsm claims.  This is a cross-check that
    # our raw-file loaders reproduce the audit, not a copied verdict.
    e10_counts = {"SUPPORTED": 11, "UNDERPOWERED": 21, "NOT_AUDITABLE": 3}
    counts_match = counts == e10_counts

    carriers_ok = all(c["carrier_ok"] for c in cards if c["verdict"] != "NOT_AUDITABLE")

    result = {
        "audit": "gsm8k-self-evolve E10-template power audit",
        "generated_by": "scripts/power_audit.py",
        "mean_var_corpus": mean_var,
        "mean_var_source": ref["provenance"],
        "protocol": {
            "mde80": ref["formula"],
            "cluster_ci": f"paired percentile bootstrap, unit=question, n_boot={BOOT_N}, seed={BOOT_SEED}",
            "decision_rule": "|diff| > MDE80 and paired_evidence != none => SUPPORTED; else UNDERPOWERED; no same-set carrier => NOT_AUDITABLE",
        },
        "claims": cards,
        "mechanism_claims": [
            {"id": cid, "title": title, "verdict": "N/A", "reason": reason}
            for cid, title, reason in MECHANISM_CLAIMS
        ],
        "counts_empirical": counts,
        "counts_mechanism": len(MECHANISM_CLAIMS),
        "e10_reference_counts": e10_counts,
        "counts_match_e10": counts_match,
        "carriers_ok": carriers_ok,
    }

    if args.check:
        print(
            json.dumps(
                {"counts": counts, "e10": e10_counts, "match": counts_match}, ensure_ascii=False
            )
        )
        return 0 if counts_match and carriers_ok else 2

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_md(cards, MECHANISM_CLAIMS, mean_var), encoding="utf-8")
    print(f"wrote {OUT_JSON.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}")
    print(
        json.dumps(
            {"counts": counts, "match_e10": counts_match, "carriers_ok": carriers_ok},
            ensure_ascii=False,
        )
    )
    return 0 if counts_match and carriers_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
