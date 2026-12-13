"""Step 5: build REPORT.md.
Every number in the report is filled in from the output files by this code. The wording lives in
REPORT.template.md. {{name}} in the template is replaced by the value of `name` below.
If the template uses a name this file does not make, the run stops. So no number can be typed in by hand.
"""
import json
import re

import pandas as pd

from common import CLEAN, OUT, ROOT


def n0(x):
    return f"{int(round(float(x))):,}"


def build_numbers():
    nat = pd.read_csv(OUT / "01_national_trend.csv", parse_dates=["month"])
    spec = pd.read_csv(OUT / "02_specialty_change.csv")
    elig = pd.read_csv(OUT / "03_trust_eligibility.csv")
    chg = pd.read_csv(OUT / "05_trust_change.csv")
    pri = pd.read_csv(OUT / "06_priority_trusts.csv")
    hot = pd.read_csv(OUT / "07_hotspots.csv")
    tests = pd.read_csv(OUT / "trust_trend_tests.csv")
    sens = pd.read_csv(OUT / "sensitivity_size_rule.csv")
    chk = pd.read_csv(OUT / "checks_results.csv")
    raw_tot = pd.read_csv(CLEAN / "raw_totals.csv", parse_dates=["month"]).iloc[-1]
    notc = pd.read_csv(OUT / "trusts_not_comparable.csv")

    f, l = nat.iloc[0], nat.iloc[-1]
    # the gap between the file's Total rows and our total must be exactly the NONC people, or we explain nothing
    assert raw_tot.total_rows - l.waiting == raw_tot.nonc_total_rows, "NONC does not explain the gap"
    n = {
        "m0": f"{f.month:%B %Y}", "m1": f"{l.month:%B %Y}", "n_months": len(nat),
        "pct0": f"{f.pct_within_18:.1f}", "pct1": f"{l.pct_within_18:.1f}",
        "change_pp": f"{l.pct_within_18 - f.pct_within_18:+.1f}",
        "waiting_m1": n0(l.waiting), "over52_0": n0(f.over_52), "over52_1": n0(l.over_52),
        "n_matches": int((nat.diff_vs_published == 0).sum()),
        "naive_total": n0(raw_tot.all_rows), "naive_ratio": f"{raw_tot.all_rows / l.waiting:.1f}",
        "nonc_m1": n0(raw_tot.nonc_total_rows),
    }

    s = spec.sort_values("pct_within_18_1")
    n["n_spec"] = len(spec)
    n["n_spec_improved"] = int((spec.change_pp > 0).sum())
    low = s.head(3)
    n["lowest3"] = ", ".join(f"{spec_name(r.specialty_name).lower()} ({r.pct_within_18_1:.1f}%)"
                             for r in low.itertuples())
    big = spec.sort_values("over_18_1", ascending=False).iloc[0]
    n["biggest_backlog_name"] = spec_name(big.specialty_name)
    n["biggest_backlog_n"] = n0(big.over_18_1)

    e = chg[chg.eligible].merge(tests, on="provider_code")
    n["n_tested"] = len(tests)
    n["n_worse"] = int((e.change_pp < 0).sum())
    n["n_improving_sig"] = int(((e.mk_q_value < 0.05) & (e.slope_pp_per_month > 0)).sum())
    n["n_flagged"] = len(pri)
    n["expected_false"] = f"{0.05 * len(pri):.1f}"
    n["n_trust_codes"] = len(elig)
    n["share_covered"] = f"{100 * e.waiting_1.sum() / l.waiting:.0f}"
    n["n_not_comparable"] = len(notc)
    n["nc_waiting"] = n0(notc.waiting_last_seen.sum())
    n["nc_missing"] = int((notc.status == "missing months").sum())
    n["nc_jump"] = int(notc.status.str.startswith("one-month jump").sum())

    worst = e.sort_values("change_pp").iloc[0]
    n["naive_top_name"] = short(worst.provider_name)
    n["naive_top_pp"] = f"{worst.change_pp:.1f}"
    n["naive_top_q"] = f"{worst.mk_q_value:.2f}"
    tm = pd.read_csv(OUT / "04_trust_month.csv")
    series = tm[tm.provider_code == worst.provider_code].pct_within_18
    n["naive_top_min"], n["naive_top_max"] = f"{series.min():.1f}", f"{series.max():.1f}"
    clean = pd.read_csv(CLEAN / "rtt_incomplete_clean.csv", usecols=["month", "provider_code", "specialty_code"])
    n["naive_top_nspec"] = int(clean[(clean.provider_code == worst.provider_code)
                                     & (clean.month == clean.month.max())].specialty_code.nunique())
    n["nc_jump_name"] = ", ".join(short(x) for x in notc[notc.status.str.startswith("one-month jump")].provider_name)
    n["naive_top_flagged"] = "no" if worst.provider_code not in set(pri.provider_code) else "yes"

    rows = ["| Rank | Trust | Waiting now | % within 18 weeks, before and now | Extra people past 18 weeks | Over 52 weeks, before and now | Trend test q-value |",
            "|---:|---|---:|---|---:|---|---:|"]
    for r in pri.itertuples():
        rows.append(f"| {r.rank} | {short(r.provider_name)} | {n0(r.waiting_now)} | {r.pct_within_18_0:.1f} to {r.pct_within_18_1:.1f} "
                    f"| {n0(r.excess_late_patients)} | {n0(r.over_52_0)} to {n0(r.over_52_1)} | {qfmt(r.mk_q_value)} |")
    n["priority_table"] = "\n".join(rows)

    lines = []
    for rank, g in hot.groupby("rank"):
        g = g.sort_values("excess_late_patients", ascending=False).head(2)
        parts = "; ".join(f"{spec_name(r.specialty_name)} {r.pct_within_18_0:.1f}% to {r.pct_within_18_1:.1f}% "
                          f"({n0(r.excess_late_patients)} extra late)" for r in g.itertuples())
        lines.append(f"- **{short(g.provider_name.iloc[0])}:** {parts}.")
    n["hotspot_lines"] = "\n".join(lines)

    top = pri.iloc[0]
    n["top_name"] = short(top.provider_name)
    n["top_jump"] = f"{top.max_monthly_jump_pct:.1f}"
    n["top_over52_0"], n["top_over52_1"] = n0(top.over_52_0), n0(top.over_52_1)
    n["top_excess"] = n0(top.excess_late_patients)
    n["top_extra_late_total"] = n0(pri.excess_late_patients.sum())
    n["top2_excess"] = n0(pri.excess_late_patients.head(2).sum())
    n["top2_over52_rise"] = n0(pri.change_over_52.head(2).sum())
    n["top2_names"] = " and ".join(short(x) for x in pri.provider_name.head(2))
    n["names_flagged"] = ", ".join(short(x) for x in pri.provider_name)
    n["jump_flags"] = "; ".join(f"{short(r.provider_name)} ({r.max_monthly_jump_pct:.1f}%)"
                                for r in pri.itertuples() if r.max_monthly_jump_pct >= 15)

    k = {r.min_waiting: r for r in sens.itertuples()}
    n["sens_lo_size"], n["sens_lo_flagged"] = n0(sens.min_waiting.min()), int(sens.trusts_flagged.iloc[0])
    n["sens_hi_size"], n["sens_hi_flagged"] = n0(sens.min_waiting.max()), int(sens.trusts_flagged.iloc[-1])
    n["sens_lo_overlap"] = int(sens.top10_overlap_with_5000_rule.iloc[0])
    n["sens_hi_overlap"] = int(sens.top10_overlap_with_5000_rule.iloc[-1])

    data_chk = chk[~chk.id.str.startswith("X")]
    cross_chk = chk[chk.id.str.startswith("X")]
    n["checks_total"] = len(data_chk)
    n["checks_pass"] = int((data_chk.result == "PASS").sum())
    n["checks_fail"] = int((data_chk.result == "FAIL").sum())
    n["cross_total"] = len(cross_chk)
    n["cross_pass"] = int((cross_chk.result == "PASS").sum())
    n["checks_blocking_fail"] = int(((chk.result == "FAIL") & (chk.blocking)).sum())
    n["r11_rows"] = n0(chk.loc[chk.id == "R11", "rows_checked"].iloc[0])
    n["raw_rows"] = n0(chk.loc[chk.id == "R01", "rows_checked"].iloc[0])
    return n


def spec_name(name):
    return re.sub(r" Service$", "", name)


def qfmt(q):
    return f"{q:.3f}" if q >= 0.001 else "<0.001"


def short(name):
    for suffix in (" NHS FOUNDATION TRUST", " NHS TRUST"):
        name = name.replace(suffix, "")
    words = name.title().split()
    return " ".join(w.lower() if w.lower() in {"and", "of", "the", "on", "upon"} and i else w
                    for i, w in enumerate(words))


def write_report():
    numbers = build_numbers()
    (OUT / "report_numbers.json").write_text(json.dumps(numbers, indent=2, default=str), encoding="utf-8")
    text = (ROOT / "REPORT.template.md").read_text(encoding="utf-8")
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", text)) - set(numbers))
    if missing:
        raise KeyError(f"REPORT.template.md uses names with no value: {missing}")
    for key, value in numbers.items():
        text = text.replace("{{" + key + "}}", str(value))
    (ROOT / "REPORT.md").write_text(text, encoding="utf-8")
    return numbers


if __name__ == "__main__":
    print(json.dumps(write_report.__doc__))
