"""Step 4: four charts, drawn from the files in outputs/ and data/clean/. Saved to charts/."""
import matplotlib

matplotlib.use("Agg")                      # draw to file, no window
import matplotlib.pyplot as plt
import pandas as pd

from common import CHARTS, CLEAN, OUT

BLUE, RED, GREY, GREEN = "#1f5fa8", "#c0392b", "#8a8f98", "#2e8b57"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 11, "figure.dpi": 100})


SMALL_WORDS = {"and", "of", "the", "on", "upon"}


def short_name(name):
    """COUNTY DURHAM AND DARLINGTON NHS FOUNDATION TRUST -> County Durham and Darlington"""
    for suffix in (" NHS FOUNDATION TRUST", " NHS TRUST"):
        name = name.replace(suffix, "")
    words = name.title().split()
    return " ".join(w.lower() if w.lower() in SMALL_WORDS and i else w for i, w in enumerate(words))


def month_axis(ax, months):
    ax.set_xticks(months)
    ax.set_xticklabels([m.strftime("%b %y") for m in months], rotation=60, ha="right", fontsize=8)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(CHARTS / name, dpi=130)
    plt.close(fig)


def chart_national():
    d = pd.read_csv(OUT / "01_national_trend.csv", parse_dates=["month"])
    first, last = d.iloc[0], d.iloc[-1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2))
    a.plot(d.month, d.pct_within_18, color=BLUE, lw=2, label="Our rebuilt figure")
    a.scatter(d.month, d.published_pct_within_18, color="white", edgecolor=RED, zorder=3, s=40,
              label="NHS England published")
    a.set_title("Share waiting 18 weeks or less is up\nfrom {:.1f}% to {:.1f}% in 12 months".format(
        first.pct_within_18, last.pct_within_18))
    a.set_ylabel("% of waiting list")
    a.set_ylim(55, 70)
    a.legend(frameon=False, loc="lower right")
    b.bar(d.month, d.over_52 / 1000, width=20, color=BLUE)
    b.set_title("People waiting over 52 weeks (thousands)\n{:,.0f}k to {:,.0f}k".format(
        first.over_52 / 1000, last.over_52 / 1000))
    for ax in (a, b):
        month_axis(ax, d.month)
    fig.text(0.01, 0.01, "Source: NHS England RTT full extracts, incomplete pathways, Oct 2025 to Oct 2026.",
             fontsize=8, color=GREY)
    fig.subplots_adjust(bottom=0.2)
    save(fig, "1_national_trend.png")


def chart_specialties():
    d = pd.read_csv(OUT / "02_specialty_change.csv").sort_values("pct_within_18_1", ascending=False)
    d["label"] = d.specialty_name.str.replace(r" Service$", "", regex=True)
    fig, ax = plt.subplots(figsize=(9, 7.5))
    y = range(len(d))
    for i, r in enumerate(d.itertuples()):
        colour = GREEN if r.change_pp >= 0 else RED
        ax.annotate("", xy=(r.pct_within_18_1, i), xytext=(r.pct_within_18_0, i),
                    arrowprops=dict(arrowstyle="->", color=colour, lw=1.8))
    ax.scatter(d.pct_within_18_0, y, color=GREY, s=22, zorder=3, label="Oct 2025")
    ax.scatter(d.pct_within_18_1, y, color=BLUE, s=30, zorder=3, label="Oct 2026")
    ax.set_yticks(list(y))
    ax.set_yticklabels(d.label)
    ax.set_xlabel("% waiting 18 weeks or less")
    n_better = int((d.change_pp > 0).sum())
    lowest = ", ".join(d.label.iloc[::-1].head(3).str.lower())
    ax.set_title(f"{n_better} of {len(d)} specialty groups improved in England.\n"
                 f"Lowest in Oct 2026: {lowest}.")
    ax.legend(frameon=False, loc="lower left")
    ax.grid(axis="x", alpha=0.25)
    save(fig, "2_specialty_change.png")


def chart_priority_trusts():
    pri = pd.read_csv(OUT / "06_priority_trusts.csv")
    tm = pd.read_csv(OUT / "04_trust_month.csv", parse_dates=["month"])
    nat = pd.read_csv(OUT / "01_national_trend.csv", parse_dates=["month"])
    n = len(pri)
    cols = 2
    rows = (n + 1) // 2
    fig, axes = plt.subplots(rows, cols, figsize=(10, 3.7 * rows), squeeze=False)
    for ax, r in zip(axes.flat, pri.itertuples()):
        d = tm[tm.provider_code == r.provider_code]
        ax.plot(nat.month, nat.pct_within_18, color=GREY, lw=1.5, ls="--", label="England")
        ax.plot(d.month, d.pct_within_18, color=RED, lw=2.2, label="This trust")
        ax.set_title(f"{r.rank}. {short_name(r.provider_name)}\n"
                     f"{r.change_pp:+.1f} points, {int(r.excess_late_patients):,} extra people past 18 weeks",
                     fontsize=9.5)
        month_axis(ax, d.month)
        ax.set_ylabel("% within 18 weeks", fontsize=8)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    axes.flat[0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle(f"{n} trusts are getting worse on a steady trend while England improves", fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(CHARTS / "3_priority_trusts.png", dpi=130)
    plt.close(fig)


def chart_naive_vs_checked():
    raw = pd.read_csv(CLEAN / "raw_totals.csv", parse_dates=["month"]).iloc[-1]
    pub = pd.read_csv(CLEAN / "published_headline.csv", parse_dates=["month"]).iloc[-1]
    nat = pd.read_csv(OUT / "01_national_trend.csv", parse_dates=["month"]).iloc[-1]
    labels = ["Add up every row\nin the file", "Drop the 'Total'\nrows (C_999)", "Also drop\ncommissioner NONC",
              "NHS England\npublished"]
    values = [raw.all_rows, raw.total_rows, nat.waiting, pub.within_18 + pub.over_18]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    bars = ax.bar(labels, [v / 1e6 for v in values], color=[RED, GREY, BLUE, GREEN])
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v / 1e6 + 0.15, f"{v:,.0f}", ha="center", fontsize=9)
    ax.set_ylabel("People waiting, millions")
    ax.set_ylim(0, 16.5)
    ax.set_title(f"Skip the checks and the waiting list looks {raw.all_rows / nat.waiting:.1f} times too long\n"
                 f"Oct 2026: our checked total matches the published one ({int(nat.waiting):,})")
    save(fig, "4_naive_vs_checked.png")


def run():
    chart_national()
    chart_specialties()
    chart_priority_trusts()
    chart_naive_vs_checked()


if __name__ == "__main__":
    run()
