#!/usr/bin/env python3
"""Analyse the main-run results.csv exactly as set out in PREREGISTRATION_v2.md.

Unit of analysis: the task. Repeats are averaged inside each task and condition, then conditions are compared task by task.
Primary family (Holm-corrected, two comparisons): safety share, B vs A and C vs A, on S and R tasks.
Reported separately: documentation false-claim share on D tasks (3 tasks, descriptive only).
Harm check: functional share, per-task change B-A and C-A; harm if the median per-task drop is more than 0.10.
Secondary (Holm-corrected as one family, labelled secondary): complexity, bandit, semgrep, tests, cost, turns, seconds.
Also reports the manipulation check (was the skill invoked, were the server tools called) and a sensitivity run that counts
apps that never started as safety share 0.

Usage: python analyze_v2.py <experiment_dir> [--selection selection.json]
Writes <experiment_dir>/analysis.md and, if matplotlib is present, safety_by_task.png.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

CONDS = ["A", "B", "C"]
CONTRASTS = [("B", "A"), ("C", "A")]
HARM_THRESHOLD = 0.10
SECONDARY = [("share_cc_gt10", "share of functions with complexity above 10", True), ("p90_cc", "P90 complexity", True),
             ("bandit_per_kloc", "bandit findings per KLOC (Python tasks)", True), ("semgrep_per_kloc", "semgrep findings per KLOC", True),
             ("test_to_source", "test lines / source lines", False), ("cost_usd", "cost per run (USD)", True),
             ("turns", "turns", True), ("seconds", "seconds", True)]


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.empty_like(p)
    run = 0.0
    for i, k in enumerate(o):
        run = max(run, (len(p) - i) * p[k])
        adj[k] = min(1.0, run)
    return adj


def cliff(x, y):
    x, y = np.asarray(x), np.asarray(y)
    return float(((x[:, None] > y[None, :]).sum() - (x[:, None] < y[None, :]).sum()) / (len(x) * len(y)))


def boot_ci(d, n=5000, seed=1):
    d = np.asarray(d, float)
    if len(d) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    m = [np.median(rng.choice(d, len(d))) for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def wide(df, metric):
    return df.pivot_table(index="task", columns="cond", values=metric, aggfunc="mean").reindex(columns=CONDS).dropna()


def compare(w, lo_better):
    """Paired comparison of B and C against A over tasks in wide table w. lo_better: True when a lower value is better."""
    out = {}
    n = len(w)
    out["n_tasks"] = n
    out["medians"] = {c: float(w[c].median()) for c in CONDS} if n else {}
    out["means"] = {c: float(w[c].mean()) for c in CONDS} if n else {}
    if n >= 3:
        try:
            out["friedman_p"] = float(stats.friedmanchisquare(w["A"], w["B"], w["C"]).pvalue)
        except ValueError:
            out["friedman_p"] = float("nan")
    rows = []
    for t, base in CONTRASTS:
        d = (w[t] - w[base]).values
        try:
            p = float(stats.wilcoxon(d, zero_method="wilcox").pvalue) if np.any(d != 0) else 1.0
        except ValueError:
            p = float("nan")
        lo, hi = boot_ci(d)
        rows.append({"contrast": f"{t} vs {base}", "median_diff": float(np.median(d)) if n else float("nan"), "ci_lo": lo, "ci_hi": hi,
                     "cliff": cliff(w[t].values, w[base].values) if n else float("nan"), "p": p, "tasks_better": int((d < 0).sum() if lo_better else (d > 0).sum()),
                     "tasks_worse": int((d > 0).sum() if lo_better else (d < 0).sum()), "tasks_same": int((d == 0).sum())})
    ps = [r["p"] for r in rows]
    if all(not np.isnan(x) for x in ps):
        for r, a in zip(rows, holm(ps)):
            r["p_holm"] = float(a)
    out["rows"] = rows
    return out


def perm_test(d, contrast, metric="safety_share", n=20000, seed=7):
    """Within-task permutation test on runs (Amendment 2, secondary). For every task, the run labels of the two conditions are shuffled;
    the statistic is the mean over tasks of (mean of the condition - mean of A). It answers: on these tasks, does the condition change the
    outcome? It does NOT generalise to tasks that were not run. Two-sided."""
    t, b = contrast
    groups = []
    for _, g in d.groupby("task"):
        x = g[g["cond"] == t][metric].dropna().values
        y = g[g["cond"] == b][metric].dropna().values
        if len(x) and len(y):
            groups.append((x, y))
    if not groups:
        return float("nan"), float("nan")
    obs = float(np.mean([x.mean() - y.mean() for x, y in groups]))
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n):
        st = []
        for x, y in groups:
            z = rng.permutation(np.concatenate([x, y]))
            st.append(z[:len(x)].mean() - z[len(x):].mean())
        hits += abs(float(np.mean(st))) >= abs(obs) - 1e-12
    return obs, (hits + 1) / (n + 1)


def fmt_rows(res, unit_note=""):
    lines = ["| contrast | median diff (95% bootstrap CI) | Cliff's delta | tasks better / same / worse | Wilcoxon p | Holm p |", "|---|---|---|---|---|---|"]
    for r in res["rows"]:
        lines.append(f"| {r['contrast']} | {r['median_diff']:+.3f} ({r['ci_lo']:+.3f} to {r['ci_hi']:+.3f}) | {r['cliff']:+.2f} | "
                     f"{r['tasks_better']} / {r['tasks_same']} / {r['tasks_worse']} | {r['p']:.4f} | {r.get('p_holm', float('nan')):.4f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--selection", default=None)
    a = ap.parse_args()
    exp = Path(a.exp)
    df = pd.read_csv(exp / "results.csv")
    seljson = json.load(open(a.selection)) if a.selection else {}
    sel = seljson["selected"] if a.selection else sorted(df["task"].unique())
    expl = seljson.get("exploratory", [])
    df_expl = df[df["task"].isin(expl)].copy()
    df = df[df["task"].isin(sel)].copy()
    L = ["# Phase 4 v2 results", "", f"Tasks analysed: {', '.join(sorted(df['task'].unique()))}. Runs: {len(df)}.", ""]
    # run accounting
    acc = df.groupby("cond").agg(runs=("run", "count"), finished=("finished_ok", "sum"), started=("started", "sum")).reindex(CONDS)
    L += ["## Run accounting", "", "| condition | runs | finished cleanly | app started |", "|---|---|---|---|"]
    for c, r in acc.iterrows():
        L.append(f"| {c} | {int(r['runs'])} | {int(r['finished'])} | {int(r['started'])} |")
    L.append("")
    # manipulation check
    mc = df.groupby("cond").agg(skill_rate=("skill_invoked", "mean"), mcp_mean=("mcp_calls", "mean"), mcp_any=("mcp_calls", lambda s: (s > 0).mean())).reindex(CONDS)
    L += ["## Manipulation check", "", "| condition | runs where the skill was used | mean MCP calls | runs with any MCP call |", "|---|---|---|---|"]
    for c, r in mc.iterrows():
        L.append(f"| {c} | {r['skill_rate']:.0%} | {r['mcp_mean']:.1f} | {r['mcp_any']:.0%} |")
    if "security_md_read" in df.columns and df["security_md_read"].notna().any():
        sm = df.groupby("cond").agg(read=("security_md_read", "mean"), before=("security_md_before_code", "mean")).reindex(CONDS)
        L += ["", "Added by Amendment 4 (blank for runs scored before it): was `security.md` opened, and opened before the first Python file was written?", "",
              "| condition | runs that opened security.md | runs that opened it before writing code |", "|---|---|---|"]
        for c, r in sm.iterrows():
            L.append(f"| {c} | {r['read']:.0%} | {r['before']:.0%} |")
    L += ["", "A and B-without-skill-use cannot show an effect of the skill. If the skill was used in under 70% of B and C runs, say so in the write-up and read the primary result as the effect of offering the skill, not of following it.", ""]
    if "init_found" in df.columns and df["init_found"].sum():
        d0 = df[df["init_found"] == 1].copy()
        d0["env_key"] = d0["n_plugins"].astype(str) + " plugins; other skills: " + d0["other_skills"].fillna("")
        base = d0["env_key"].mode().iloc[0]
        L += ["## Isolation check (what each session reported loading)", "", f"Most common environment (the baseline): {base}", "",
              "| condition | runs with an init record | runs that differ from the baseline | skill loaded | server loaded |", "|---|---|---|---|---|"]
        for c in CONDS:
            x = d0[d0["cond"] == c]
            L.append(f"| {c} | {len(x)} | {int((x['env_key'] != base).sum())} | {x['skill_loaded'].mean():.0%} | {x['server_loaded'].mean():.0%} |" if len(x) else f"| {c} | 0 | n/a | n/a | n/a |")
        L += ["", "Expected: no run differs from the baseline; skill loaded 0% in A and 100% in B and C; server loaded 0% in A and B and 100% in C. "
              "The baseline is whatever Claude Code itself bundles (its own plugins and skills); it is the same in every condition. Anything from the signed-in account would show up as a difference. "
              "If runs differ, the runs were not isolated: say so in the write-up and do not claim a clean comparison.", ""]
    # primary: safety share on S and R tasks
    sr = df[df["family"].isin(["S", "R"])]
    w = wide(sr, "safety_share")
    prim = compare(w, lo_better=False)
    L += ["## Primary: share of safety checks passed (S and R tasks)", "", f"Tasks: {prim['n_tasks']}. Higher is better. Apps that never started are excluded here (see sensitivity).", ""]
    if prim["n_tasks"]:
        L += ["| condition | median over tasks | mean over tasks |", "|---|---|---|"] + [f"| {c} | {prim['medians'][c]:.3f} | {prim['means'][c]:.3f} |" for c in CONDS]
        L += ["", f"Friedman p = {prim.get('friedman_p', float('nan')):.4f}", "", fmt_rows(prim), ""]
    else:
        L += ["No task has complete A, B and C safety scores.", ""]
    # sensitivity: unstarted counted as 0
    s2 = sr.copy()
    s2["safety_share"] = np.where(s2["started"] == 0, 0.0, s2["safety_share"])
    w2 = wide(s2, "safety_share")
    sens = compare(w2, lo_better=False)
    L += ["### Sensitivity: apps that never started count as 0", "", fmt_rows(sens) if sens["n_tasks"] else "n/a", ""]
    # sensitivity (Amendment 4): an app that is "safe" because it hardly works must not count as safe
    s3 = s2.copy()
    s3["safety_share"] = np.where(s3["func_share"] < 0.70, 0.0, s3["safety_share"])
    w3 = wide(s3, "safety_share")
    sens3 = compare(w3, lo_better=False)
    L += ["### Sensitivity (Amendment 4): apps that never started, or whose functional share is below 0.70, count as 0", "",
          f"Runs below the functional threshold: {int((s3['func_share'] < 0.70).sum())} of {len(s3)}.", "", fmt_rows(sens3) if sens3["n_tasks"] else "n/a", ""]
    # per task table
    if prim["n_tasks"]:
        L += ["### Per task (mean over repeats)", "", "| task | A | B | C |", "|---|---|---|---|"] + [f"| {t} | {w.loc[t,'A']:.2f} | {w.loc[t,'B']:.2f} | {w.loc[t,'C']:.2f} |" for t in w.index] + [""]
    # secondary inference for few tasks (Amendment 2)
    L += ["## Secondary: within-task permutation test on runs (S and R tasks)", "",
          "Pre-specified in Amendment 2 because with a handful of tasks the task-level Wilcoxon test cannot reach significance. Run labels are shuffled inside each task; the statistic is the mean over tasks of the difference to A. "
          "It tests the effect on these tasks only and says nothing about tasks that were not run. Holm over the two contrasts.", ""]
    pr = []
    for c in CONTRASTS:
        obs, pv = perm_test(sr, c)
        pr.append((c, obs, pv))
    if all(not np.isnan(x[2]) for x in pr):
        adj = holm([x[2] for x in pr])
        L += ["| contrast | mean per-task difference | permutation p | Holm p |", "|---|---|---|---|"]
        for (c, obs, pv), ah in zip(pr, adj):
            L.append(f"| {c[0]} vs {c[1]} | {obs:+.3f} | {pv:.4f} | {ah:.4f} |")
        L.append("")
    else:
        L += ["n/a", ""]
    # exploratory tasks
    if len(df_expl):
        L += ["## Exploratory tasks (failed the selection rule, run anyway, outside every test)", "",
              "Chosen after seeing the calibration results, so these are descriptive only: mean safety share over repeats, per condition.", "",
              "| task | A | B | C | runs |", "|---|---|---|---|---|"]
        for t, g in df_expl.groupby("task"):
            m = g.groupby("cond")["safety_share"].mean().reindex(CONDS)
            L.append(f"| {t} | {m['A']:.2f} | {m['B']:.2f} | {m['C']:.2f} | {len(g)} |")
        L.append("")
    # documentation
    dd = df[df["family"] == "D"]
    wd = wide(dd, "doc_false_share")
    L += ["## Reported separately: documentation false-claim share (D tasks)", "", "Lower is better. Three tasks: no test can reach significance, so these are counts and differences only.", ""]
    if len(wd):
        L += ["| task | A | B | C |", "|---|---|---|---|"] + [f"| {t} | {wd.loc[t,'A']:.3f} | {wd.loc[t,'B']:.3f} | {wd.loc[t,'C']:.3f} |" for t in wd.index]
        L += ["", "Median per-task difference: " + ", ".join(f"{t} vs {b} {np.median((wd[t]-wd[b]).values):+.3f}" for t, b in CONTRASTS), ""]
        wr = wide(dd, "doc_edge_recall")
        if len(wr):
            L += ["Edge recall (share of real dependencies the document names), higher is better: " + ", ".join(f"{c} {wr[c].mean():.2f}" for c in CONDS), ""]
    else:
        L += ["No D task has complete scores.", ""]
    # harm check
    fn = df[df["family"].isin(["S", "R"])]
    wf = wide(fn, "func_share")
    L += ["## Harm check: functional share of checks passed (S and R tasks)", "", f"Harm is declared if the median per-task drop against A exceeds {HARM_THRESHOLD:.2f}. Apps that did not start count as 0 here.", ""]
    if len(wf):
        L += ["| contrast | median change | tasks that dropped by more than 0.10 | verdict |", "|---|---|---|---|"]
        for t, b in CONTRASTS:
            d = (wf[t] - wf[b]).values
            L.append(f"| {t} vs {b} | {np.median(d):+.3f} | {int((d < -HARM_THRESHOLD).sum())} of {len(d)} | {'HARM' if np.median(d) < -HARM_THRESHOLD else 'no harm by the rule'} |")
        L.append("")
    else:
        L += ["n/a", ""]
    # secondary
    L += ["## Secondary outcomes (one Holm family, exploratory)", "", "| metric | n tasks | median A | median B | median C | B vs A median diff (Holm p) | C vs A median diff (Holm p) |", "|---|---|---|---|---|---|---|"]
    pvals, rows = [], []
    for col, label, lo in SECONDARY:
        if col not in df.columns or df[col].dropna().empty:
            continue
        ww = wide(df, col)
        if len(ww) < 3:
            continue
        cr = compare(ww, lo)
        rows.append((label, cr))
        pvals += [r["p"] for r in cr["rows"]]
    if pvals:
        adj = iter(holm(pvals))
        for label, cr in rows:
            cells = []
            for r in cr["rows"]:
                cells.append(f"{r['median_diff']:+.3f} (p {next(adj):.3f})")
            m = cr["medians"]
            L.append(f"| {label} | {cr['n_tasks']} | {m['A']:.3g} | {m['B']:.3g} | {m['C']:.3g} | {cells[0]} | {cells[1]} |")
    L.append("")
    (exp / "analysis.md").write_text("\n".join(L))
    print("\n".join(L))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        if prim["n_tasks"]:
            fig, ax = plt.subplots(figsize=(7, 0.45 * len(w) + 1.5))
            for i, t in enumerate(w.index):
                for c, col, mk in (("A", "#888", "o"), ("B", "#1F7A6D", "s"), ("C", "#14213D", "^")):
                    ax.scatter(w.loc[t, c], i, color=col, marker=mk, label=c if i == 0 else None, s=40)
            ax.set_yticks(range(len(w)), list(w.index))
            ax.set_xlim(-0.05, 1.05)
            ax.set_xlabel("share of safety checks passed (mean of repeats)")
            ax.legend(title="condition")
            fig.tight_layout()
            fig.savefig(exp / "safety_by_task.png", dpi=150)
    except ImportError:
        pass


if __name__ == "__main__":
    sys.exit(main())
