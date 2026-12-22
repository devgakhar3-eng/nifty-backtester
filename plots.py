"""Charts saved as PNG files in results/."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

COLORS = {"Buy and hold": "#257de0", "Hold + ATM put": "#f47230",
          "Book at +2%": "#00b894", "Trend filter": "#f2a600"}


def _axes(title):
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#222")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#666", length=0)
    return fig, ax


def growth(curves):
    fig, ax = _axes("Value of Rs 1 lakh invested in November 1995 (log scale)")
    for name, eq in curves.items():
        value = eq / eq.iloc[0]
        ax.plot(value, color=COLORS[name], linewidth=1.6, label=name)
        ax.annotate(f"{name}  {value.iloc[-1]:.1f} lakh", (value.index[-1], value.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color="#333")
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 5, 10, 20])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} lakh"))
    ax.minorticks_off()
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.subplots_adjust(left=0.08, right=0.79, top=0.92, bottom=0.07)
    fig.savefig("results/growth.png")
    plt.close(fig)


def drawdowns(curves):
    fig, ax = _axes("Fall from the previous peak")
    for name, eq in curves.items():
        ax.plot((eq / eq.cummax() - 1) * 100, color=COLORS[name], linewidth=1.4, label=name)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.tight_layout()
    fig.savefig("results/drawdown.png")
    plt.close(fig)
