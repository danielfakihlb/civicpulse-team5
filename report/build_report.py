"""Rebuild the numbers and charts in report/findings.md from the stored queries.

Run it after `python -m pipeline.run`:
    python -m report.build_report

Every number in the report comes from a query in report/queries/. This script runs them,
writes report/figures.json (the numbers) and report/charts/*.png (the four charts).
"""

import glob
import json
import os

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from pipeline.load import DB_PATH  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, LIGHT_BLUE, ORANGE = "#257de0", "#b6d5f8", "#f47230"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": TEXT, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "axes.axisbelow": True, "figure.dpi": 150,
})
lakh = FuncFormatter(lambda v, _: f"₹{v / 1e5:.0f}L")


def run_queries():
    if not os.path.exists(DB_PATH):
        raise SystemExit(
            f"No database found at {DB_PATH}.\n"
            "Run python -m pipeline.run first, then run this script again."
        )
    con = duckdb.connect(DB_PATH, read_only=True)
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "queries", "*.sql"))):
        name = os.path.splitext(os.path.basename(path))[0]
        out[name] = con.execute(open(path).read()).df()
    con.close()
    return out


def title(ax, text, sub):
    ax.set_title(text, loc="left", fontsize=13, fontweight="bold", color=TEXT, pad=22)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10, color=MUTED)


def chart_sites(df, path):
    df = df.sort_values("exposure")
    fig, ax = plt.subplots(figsize=(8, 5.6))
    y = range(len(df))
    ax.barh(y, df["exposure_before_cap"], color=LIGHT_BLUE, height=0.7, label="Before cap")
    ax.barh(y, df["exposure"], color=BLUE, height=0.7, label="After cap (what the contract allows)")
    ax.set_yticks(list(y), [s.title() for s in df["site"]])
    ax.xaxis.set_major_formatter(lakh)
    ax.grid(axis="y", visible=False)
    for i, v in zip(y, df["exposure"]):
        ax.text(v + 8000, i, f"₹{v / 1e5:.1f}L", va="center", fontsize=9, color=TEXT)
    ax.legend(loc="lower right", frameon=False)
    title(ax, "1. Penalty exposure by site", "Nov 2025 to Oct 2026, ₹ lakh. Light bar: before the monthly cap.")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_categories(df, path):
    df = df.sort_values("exposure")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    y = range(len(df))
    colors = [ORANGE if p == "P1" else BLUE for p in df["priority"]]
    ax.barh(y, df["exposure"], color=colors, height=0.7)
    ax.set_yticks(list(y), [f"{c.title()} ({p})" for c, p in zip(df["category"], df["priority"])])
    ax.xaxis.set_major_formatter(lakh)
    ax.grid(axis="y", visible=False)
    total = df["exposure"].sum()
    for i, v in zip(y, df["exposure"]):
        ax.text(v + 20000, i, f"₹{v / 1e5:.1f}L · {100 * v / total:.0f}%", va="center", fontsize=9, color=TEXT)
    ax.set_xlim(0, df["exposure"].max() * 1.25)
    title(ax, "2. Penalty exposure by category", "After caps, ₹ lakh and share of total. Orange: emergencies (P1).")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_months(df, path):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = range(len(df))
    ax.plot(x, df["exposure_before_cap"], color=LIGHT_BLUE, linewidth=2, marker="o", markersize=5,
            label="Before cap")
    ax.plot(x, df["exposure"], color=BLUE, linewidth=2, marker="o", markersize=5, label="After cap")
    ax.set_xticks(list(x), [m[2:].replace("-", "/") for m in df["month"]], rotation=0, fontsize=9)
    ax.yaxis.set_major_formatter(lakh)
    ax.set_ylim(0, df["exposure_before_cap"].max() * 1.15)
    ax.legend(loc="upper left", frameon=False)
    title(ax, "3. Penalty exposure by month", "All sites, ₹ lakh. July and August are the peak.")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_hold(df, path):
    df = df.sort_values("exposure_from_on_hold")
    fig, ax = plt.subplots(figsize=(8, 5.2))
    y = range(len(df))
    ax.barh(y, df["exposure_from_on_hold"], color=BLUE, height=0.7)
    ax.set_yticks(list(y), [s.title() for s in df["site"]])
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"₹{v / 1000:.0f}k"))
    for i, v, t in zip(y, df["exposure_from_on_hold"], df["exposure"]):
        ax.text(v + 800, i, f"₹{v:,.0f} · {100 * v / t:.0f}% of site", va="center", fontsize=9, color=TEXT)
    ax.set_xlim(0, df["exposure_from_on_hold"].max() * 1.45)
    title(ax, "4. Exposure from requests on hold, by site",
          "After caps, ₹. Only requests on hold now can be identified.")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    q = run_queries()
    charts = os.path.join(HERE, "charts")
    os.makedirs(charts, exist_ok=True)
    chart_sites(q["1_exposure_by_site"], os.path.join(charts, "1_exposure_by_site.png"))
    chart_categories(q["2_exposure_by_category"], os.path.join(charts, "2_exposure_by_category.png"))
    chart_months(q["4_exposure_by_month"], os.path.join(charts, "3_exposure_by_month.png"))
    chart_hold(q["5_exposure_by_site_on_hold"], os.path.join(charts, "4_exposure_from_on_hold.png"))

    figures = {name: json.loads(df.to_json(orient="records")) for name, df in q.items()}
    with open(os.path.join(HERE, "figures.json"), "w") as f:
        json.dump(figures, f, indent=1)
    print("Wrote report/figures.json and 4 charts in report/charts/")


if __name__ == "__main__":
    main()
