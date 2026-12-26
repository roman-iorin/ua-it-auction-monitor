"""Run from the repository root with python -m scripts.chart."""

from .demo import ROOT
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


def draw():
    d = pd.read_csv(ROOT / "data/offers.csv")
    d = d[d.title.str.contains("ноутбук", case=False)].sort_values("publication_date")
    fig, ax = plt.subplots(figsize=(10, 4.6))
    fig.subplots_adjust(left=0.12, bottom=0.20, top=0.78, right=0.9)
    fig.text(
        0.04,
        0.89,
        "Five laptop lots appeared in eight auctions",
        weight="bold",
        fontsize=19,
        color="#16304c",
    )
    fig.text(
        0.04,
        0.82,
        "Nova Poshta   /   CAV 30000000-9   /   Starting price per lot, UAH",
        fontsize=11,
        color="#40576a",
    )
    for y, (name, g) in enumerate(d.groupby("lot_id", sort=False)):
        ax.hlines(
            y, g.starting_price.min(), g.starting_price.max(), color="#90bac2", lw=3
        )
        ax.scatter(g.starting_price, [y] * len(g), s=89, color="#007e76", zorder=4)
        ax.text(
            g.starting_price.max() + 2900,
            y,
            f"{int(g.quantity.iloc[0])} pcs",
            va="center",
            fontsize=10,
        )
    ax.set_yticks(range(5), d.lot_id.unique())
    ax.set_xlim(0, 133000)
    ax.set_ylim(4.5, -0.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8)
    ax.grid(axis="x", color="#e0e9ee")
    fig.text(
        0.04,
        0.045,
        "Each dot represents one listing. Lines connect listings of the same lot.   •   Source: Prozorro.Sale",
        fontsize=9,
        color="#40576a",
    )
    fig.savefig(ROOT / "docs/charts/04_laptop_batches.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    draw()
