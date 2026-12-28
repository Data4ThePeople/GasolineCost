"""The six charts in posts/gasoline-share-of-income, redrawn in the new site design (December 28, 2026).

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart": only the look changes.
data/processed/model.json and the EIA file move to a new pump price every week, so this script reads
both as they stood when the post was written (commit 75ee20b, the week of September 21, 2026, $4.478).

Each chart writes a PNG, a CSV (date, value, series) and a .meta.json to images/v2/.

    .venv/bin/python src/charts_v2.py
"""
import csv
import json
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

import cex  # noqa: E402
import charts  # noqa: E402
import model  # noqa: E402
from common import ROOT  # noqa: E402
from tax import after_tax  # noqa: E402

COMMIT = "75ee20b"
OUT = ROOT / "posts" / "gasoline-share-of-income" / "images" / "v2"
METHOD = "https://github.com/Data4ThePeople/GasolineCost/blob/main/DATASETS.md"
BLUE, ORANGE, GRAY = d4.SERIES[0], d4.SERIES[1], d4.CONTEXT
BOLD = {"fontweight": "semibold"}
FIFTHS = ["Lowest fifth", "Second fifth", "Middle fifth", "Fourth fifth", "Highest fifth"]
CEX = "BLS Consumer Expenditure Survey"
d4.use()


def frozen(path):
    return json.loads(subprocess.run(["git", "-C", str(ROOT), "show", f"{COMMIT}:{path}"],
                                     check=True, capture_output=True, text=True).stdout)


def out(fig, stem, rows, **meta):
    d4.save(fig, OUT / f"{stem}.png")
    plt.close(fig)
    with open(OUT / f"{stem}.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "value", "series"])
        w.writerows(rows)
    d4.write_meta(OUT / stem, method_link=METHOD, **meta)


def timeline():
    """(year, words, row, side of the stem). Row 0 is next to the line, row 1 is farther out."""
    music = [(1979, "Sony\nWalkman", 0, "center"), (1983, "CDs reach\nthe U.S.", 1, "center"),
             (1999, "Napster\nand MP3s", 1, "center"), (2001, "iPod", 0, "center"), (2007, "iPhone", 0, "center"),
             (2011, "Spotify\nin the U.S.", 1, "center")]
    cpi = [(1978, "Item and\noutlet sample\ndesign", 0, "center"), (1983, "Rental equivalence\nfor homeowners", 1, "center"),
           (1999, "Geometric\nmean formula", 0, "right"), (2002, "Chained CPI\npublished", 1, "center"),
           (2021, "Gas prices from\noutside data", 0, "right"), (2023, "Annual weight\nupdates", 1, "center")]
    fig = plt.figure(figsize=(8, 6), dpi=d4.DPI)
    ax = fig.add_axes([0.015, 0.09, 0.97, 0.89])
    for y, name, events, slot, s in [(1, "Recorded music", music, 1, 1), (0, "The CPI", cpi, 0, -1)]:
        color = d4.SERIES[slot]
        ax.plot([1974, 2028], [y, y], color=color, lw=3.5)
        for yr, words, row, side in events:
            reach = y + s * (0.20 if row == 0 else 0.80)
            ax.plot([yr, yr], [y, reach], color=color, lw=1.4, zorder=2)
            ax.plot(yr, y, "o", ms=10, mfc=color, mec=d4.BG, mew=2, zorder=3)
            ax.text(yr + (1.1 if side == "right" else 0), reach + s * 0.03, f"{yr}\n{words}", ha=side,
                    va="bottom" if s > 0 else "top", fontsize=13, linespacing=1.2)
        ax.text(1974, y - s * 0.14, name, color=d4.SERIES_TEXT[slot], fontsize=17, ha="left", va="center", **BOLD)
    ax.set_xlim(1972.4, 2029.4)
    ax.set_ylim(-1.42, 2.36)
    ax.grid(False)
    ax.set_yticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([1980, 1990, 2000, 2010, 2020, 2026])
    out(fig, "01-timeline", [(yr, w.replace("\n", " "), n) for n, ev in (("Recorded music", music), ("The CPI", cpi))
                             for yr, w, _, _ in ev],
        title="Same starting line, 1978", width="wide",
        caption="Music dates are the year each format arrived for American listeners. CPI dates are when each change took effect.",
        source="BLS CPI Handbook of Methods and BLS announcements; company and industry records for the music dates",
        alt="Two timelines since 1978. Recorded music, in orange: Sony Walkman 1979, CDs reach the U.S. 1983, Napster and "
            "MP3s 1999, iPod 2001, iPhone 2007, Spotify in the U.S. 2011. The CPI, in blue: item and outlet sample design "
            "1978, rental equivalence for homeowners 1983, geometric mean formula 1999, chained CPI published 2002, gas "
            "prices from outside data 2021, annual weight updates 2023.")


def distribution(m):
    d = cex.read("cu-income-deciles-before-taxes", 2023)
    p23 = [p for dt, p in frozen("data/raw/eia_gasoline_regular_weekly.json")["data"] if dt.startswith("2023")]
    k = m["price"] / (sum(p23) / len(p23))
    names = [n for n in d if n != "All consumer units"][1:-1]
    assert len(names) == 8, names
    shares = [100 * d[n]["gas"] / d[n]["income_after"] * k for n in names]
    cpi = model.cpi_weight_at(m["price"], m["cpi"])
    xs, ranks = list(range(2, 10)), ["2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"]
    fig, ax = d4.figure()
    ax.axhline(cpi, color=GRAY, lw=2.2, zorder=2)
    ax.plot(xs, shares, color=BLUE, lw=3.2, marker="o", ms=8, zorder=3)
    ax.annotate(f"What the CPI\nreports: {cpi:.1f}%", (9.5, cpi), xytext=(8, 0), textcoords="offset points", va="center",
                fontsize=d4.TICK_PT, color=d4.TEXT_MUTED, linespacing=1.2, annotation_clip=False, **BOLD)
    for i, xy, ha in ((0, (8, 9), "left"), (7, (0, -13), "center")):
        ax.annotate(f"{shares[i]:.1f}%", (xs[i], shares[i]), xytext=xy, textcoords="offset points", ha=ha,
                    va="bottom" if i == 0 else "top", fontsize=d4.LABEL_PT, color=BLUE, **BOLD)
    ax.set_xlim(1.5, 9.5)
    ax.set_ylim(0, max(shares) * 1.2)
    ax.set_xticks(xs, ranks)
    ax.set_yticks([0, 2, 4, 6, 8], ["0%", "2%", "4%", "6%", "8%"])
    ax.set_xlabel("Households ranked by income, in tenths", labelpad=8)
    out(fig, "02-distribution", [(m["price_date"], v, f"{r} tenth by income") for r, v in zip(ranks, shares)]
        + [(m["price_date"], cpi, "What the CPI reports")],
        title="One number, eight very different experiences", source=CEX + " 2023; EIA; BLS CPI",
        caption=f"Gasoline as a share of take-home pay at ${m['price']:.2f} a gallon. The top and bottom tenths are left out. "
                "Their reported income is the least reliable part of the survey, and the pattern is clear without them.",
        data_through=m["price_date"],
        alt="Line chart of gasoline as a share of take-home pay at $4.48 a gallon, for households ranked by income in "
            f"tenths. The blue line falls from {shares[0]:.1f}% for the second tenth to {shares[-1]:.1f}% for the ninth. It "
            f"crosses the gray line for what the CPI reports, {cpi:.1f}%, between the seventh and eighth tenths.")


def hbars(labels, sets, ref, words, *, height, top):
    """Bars from the top down, one or two per label, with the CPI weight as a gray line."""
    fig, ax = d4.figure(1600, height)
    n = len(sets)
    h = 0.6 if n == 1 else 0.36
    ax.axvline(ref, ymax=1, color=GRAY, lw=2.2, zorder=4)
    for j, vals in enumerate(sets):
        for i, v in enumerate(vals):
            y = i + (0 if n == 1 else (j - 0.5) * 0.4)
            ax.barh(y, v, height=h, color=d4.SERIES[j], zorder=3)
            # A number that would sit on the gray line steps over it, or goes inside its own bar if the step is long.
            hits = v < ref < v + 0.105 * max(max(s) for s in sets)
            inside = hits and ref - v > 0.4
            ax.annotate(f"{v:.1f}%", (ref if hits and not inside else v, y), xytext=(-7 if inside else 7, 0),
                        textcoords="offset points", va="center", ha="right" if inside else "left", zorder=6,
                        fontsize=d4.TICK_PT, **BOLD)
    ax.annotate(words, (ref, -top + 0.05), xytext=(8, 0), textcoords="offset points", va="top", fontsize=d4.NOTE_PT,
                color=d4.TEXT_MUTED, linespacing=1.2, **BOLD)
    ax.set_yticks(range(len(labels)), labels)
    ax.tick_params(axis="y", labelcolor=d4.TEXT)
    ax.set_ylim(len(labels) - 0.5, -top)
    ax.set_xlim(0, max(max(s) for s in sets) * 1.15)
    ax.set_xticks([])
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    return fig, ax


def households(m):
    names, vals = [p["name"] for p in m["profiles"]], [p["share"] for p in m["profiles"]]
    cpi = m["cpi"]["now"]
    fig, _ = hbars([n.replace("three-car", "three-car\n").replace("\n ", "\n") for n in names], [vals], cpi,
                   f"CPI gasoline weight at\n${m['price']:.2f} (est.): {cpi:.1f}%", height=1080, top=1.3)
    out(fig, "03-share-by-household", [(m["price_date"], v, n) for n, v in zip(names, vals)]
        + [(m["price_date"], cpi, "CPI gasoline weight at this price (estimate)")],
        title="Gasoline as a share of take-home pay", source="EIA; BLS; Census Bureau; FHWA; IRS",
        caption="At $4.48 a gallon. Take-home pay counts federal income and payroll taxes only. The CPI weight is the July "
                "2026 figure, 3.8%, moved to the September 21, 2026 pump price.", data_through=m["price_date"],
        alt="Bar chart of gasoline as a share of take-home pay for six households at $4.48 a gallon. "
            + " ".join(f"{n}: {v:.1f}%." for n, v in zip(names, vals))
            + f" A gray line marks the CPI gasoline weight, {cpi:.1f}%. The retired couple is the only one below it.")


def two_incomes(m):
    pct, gal = dict(model.INC_PCTL), 20_000 / 25
    xs = [2 + i * 0.05 for i in range(101)]
    low, high = ([100 * gal * x / after_tax("mfj", pct[p])["after_tax"] for x in xs] for p in (20, 80))
    cpi = [model.cpi_weight_at(x, m["cpi"]) for x in xs]
    fig, ax = d4.figure(1600, 1100)
    ax.axvline(m["price"], color=GRAY, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.annotate(f"Sep. 21: ${m['price']:.2f}", (m["price"], 17.6), xytext=(-8, 0), textcoords="offset points", ha="right",
                va="center", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED)
    for ys, c, tc, words, dy in (
            (low, BLUE, d4.SERIES_TEXT[0], f"Lower-income\nhousehold,\n${pct[20]:,} income", 0),
            (cpi, GRAY, d4.TEXT_MUTED, "What the CPI\nreports", 8),
            (high, ORANGE, d4.SERIES_TEXT[1], f"Higher-income\nhousehold,\n${pct[80]:,} income", -15)):
        ax.plot(xs, ys, color=c, lw=3.2, zorder=3)
        ax.annotate(words, (7, ys[-1]), xytext=(9, dy), textcoords="offset points", va="center", fontsize=d4.TICK_PT,
                    color=tc, linespacing=1.15, annotation_clip=False, **BOLD)
    ax.set_xlim(2, 7)
    ax.set_ylim(0, low[-1] * 1.08)
    ax.set_xticks(range(2, 8), [f"${x}" for x in range(2, 8)])
    ax.set_yticks([0, 5, 10, 15], ["0%", "5%", "10%", "15%"])
    ax.set_xlabel("Price of regular gasoline, dollars per gallon", labelpad=8)
    out(fig, "04-lines-two-incomes", [(f"${x:.2f} a gallon", v, n) for n, ys in (
        ("Lower-income household", low), ("Higher-income household", high), ("What the CPI reports", cpi))
        for x, v in zip(xs, ys)],
        title="Same car, same commute, two incomes",
        source="EIA; BLS; Census Bureau (2025 income percentiles, 20th and 80th); IRS", data_through=m["price_date"],
        caption="Gasoline as a share of take-home pay. Married couple with no children in both cases, 20,000 miles a year at "
                "25 miles per gallon. Only income differs.",
        alt="Line chart of gasoline as a share of take-home pay at prices from $2 to $7 a gallon, for the same driving at two "
            f"incomes. The blue line, a household with $35,800 of income, climbs from {low[0]:.1f}% to {low[-1]:.1f}%. The "
            f"orange line, $182,400 of income, goes from {high[0]:.1f}% to {high[-1]:.1f}%. The gray line, what the CPI "
            f"reports, runs between them from {cpi[0]:.1f}% to {cpi[-1]:.1f}%.")


def fifths(key):
    d = cex.read("cu-income-quintiles-before-taxes", 2023)
    names = [n for n in d if n != "All consumer units"]
    assert len(names) == 5, names
    return [100 * d[n]["gas"] / d[n][key] for n in names]


def by_income(ri):
    vals = fifths("income_after")
    fig, _ = hbars(FIFTHS, [vals], ri, f"CPI gasoline weight,\n2023 average: {ri:.1f}%", height=1000, top=1.25)
    out(fig, "05-cex-by-income", [("2023", v, n) for n, v in zip(FIFTHS, vals)]
        + [("2023", ri, "CPI gasoline weight, 2023 average")],
        title="What households actually spent on gas in 2023", source=CEX + " 2023; BLS CPI relative importance",
        caption="Gasoline and other fuels as a share of take-home pay, by fifth of pretax income. From the Consumer "
                "Expenditure Survey, the last year the BLS published income after taxes. Means per consumer unit.",
        data_through="2023-12-31", cadence="yearly",
        alt="Bar chart of gasoline as a share of take-home pay in 2023, by fifth of household income. "
            + " ".join(f"{n}: {v:.1f}%." for n, v in zip(FIFTHS, vals))
            + f" A gray line marks the CPI gasoline weight, which averaged {ri:.1f}% that year.")


def denominator(ri):
    pay, spend = fifths("income_after"), fifths("spending")
    fig, ax = hbars(FIFTHS, [pay, spend], ri, f"CPI gasoline weight, 2023 average: {ri:.1f}%", height=1200, top=1.05)
    for x, (words, slot) in zip((0, 0.44), (("Share of take-home pay", 0), ("Share of total spending", 1))):
        ax.annotate(words, (x, 1.02), xycoords="axes fraction", fontsize=d4.TICK_PT, color=d4.SERIES_TEXT[slot],
                    va="bottom", annotation_clip=False, **BOLD)
    out(fig, "06-denominator", [("2023", v, f"{n}: share of {w}") for w, vs in (("take-home pay", pay), ("total spending", spend))
                                for n, v in zip(FIFTHS, vs)] + [("2023", ri, "CPI gasoline weight, 2023 average")],
        title="Same gas, two denominators", source=CEX + " 2023; BLS CPI relative importance",
        caption="Gasoline spending in 2023 by fifth of household income. The CPI measures against total spending. The two "
                "measures agree in the middle of the income range and part company at the ends.",
        data_through="2023-12-31", cadence="yearly",
        alt="Paired bar chart of gasoline in 2023 by fifth of income, as a share of take-home pay (blue) and of total "
            "spending (orange). " + " ".join(f"{n}: {a:.1f}% and {b:.1f}%." for n, a, b in zip(FIFTHS, pay, spend))
            + f" A gray line marks the CPI gasoline weight, {ri:.1f}%.")


def main():
    m = frozen("data/processed/model.json")
    assert (m["price"], m["price_date"]) == (4.478, "2026-09-21")
    ri = charts.ri_2023()
    timeline()
    distribution(m)
    households(m)
    two_incomes(m)
    by_income(ri)
    denominator(ri)


if __name__ == "__main__":
    main()
