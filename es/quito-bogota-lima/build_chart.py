"""Rebuild the feature CSV and 1200 x 630 share graphic. Requires matplotlib and pandas."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
STYLES = {
    "Quito": ("#087458", "o", "-"),
    "Bogotá": ("#454E95", "s", "--"),
    "Lima": ("#AC4D26", "D", "-"),
}
MONTHS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
PAPER, INK, MUTED = "#FAF9F3", "#183E35", "#4D605A"


def load_series():
    scores = pd.read_csv(DATA / "ranking.csv").set_index("city").loc[list(STYLES)]
    months = pd.read_csv(DATA / "calendar_rankings.csv")
    months = months.loc[months.city_id.isin(scores.city_id), [
        "city", "city_id", "calendar_month", "valid_hours", "neutral_fraction",
    ]].sort_values(["calendar_month", "city_id"])
    months["no_stress_percent"] = 100 * months.pop("neutral_fraction")
    months["source_version"] = "v1.2.0"
    months["source_url"] = "https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.2.0"
    months.to_csv(HERE / "datos-mensuales.csv", index=False, float_format="%.8f")
    return scores, months


def draw_chart(scores, months):
    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=PAPER)
    def label(x, y, value, size, **style):
        fig.text(x, y, value, fontsize=size, color=style.pop("color", INK),
                 va="center", fontfamily=style.pop("family", "DejaVu Sans"), **style)

    label(.045, .925, "GLOBAL CITY THERMAL COMFORT     /     2006–2025", 14, weight="bold", color="#087458")
    label(.042, .808, "Quito, Bogotá y Lima", 47, family="DejaVu Serif")
    label(.045, .705, "Las tres primeras de 689 áreas urbanas por confort térmico al aire libre", 19)
    label(.045, .595, "PUNTUACIÓN ANUAL / 100", 12, weight="bold", color=MUTED)
    for (city, row), y in zip(scores.iterrows(), [.495, .390, .285]):
        color, marker, _ = STYLES[city]
        fig.add_artist(Line2D([.055], [y], transform=fig.transFigure,
                              marker=marker, markersize=10, color=color, linestyle="none"))
        label(.075, y, f"{int(row['rank'])}. {city}", 18, weight="bold")
        label(.323, y, f"{row.comfort_score:.2f}".replace(".", ","), 22, ha="right")

    label(.43, .595, "HORAS SIN ESTRÉS TÉRMICO (%)", 12, weight="bold", color=MUTED)
    ax = fig.add_axes([.47, .239, .478, .295], facecolor=PAPER)
    for city, (color, marker, line) in STYLES.items():
        series = months.loc[months.city == city]
        ax.plot(series.calendar_month, series.no_stress_percent, color=color,
                marker=marker, ls=line, lw=2.5, ms=5, clip_on=False)
    ax.set(xlim=(1, 12), ylim=(48, 101), xticks=range(1, 13), xticklabels=MONTHS,
           yticks=[50, 75, 100])
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#C9D3C9", lw=1)
    ax.tick_params(axis="both", labelsize=11, colors=MUTED, length=0, pad=5)
    for edge in ax.spines.values():
        edge.set_visible(False)
    fig.add_artist(Line2D([.045, .956], [.16, .16], transform=fig.transFigure, color="#B9CBBF", lw=1))
    label(.045, .116, "De 07:00 a 22:00, hora local · Horas válidas ponderadas por población · UTCI de 9 a 26 °C", 12)
    label(.045, .061, "Global City Thermal Comfort contributors (2026), datos v1.2.0 · CC BY 4.0", 11, color=MUTED)
    label(.956, .061, "github.com/lisiqi1983/global-city-thermal-comfort", 10, color=MUTED, ha="right")
    fig.savefig(HERE / "quito-bogota-lima.png", dpi=100, facecolor=PAPER)
    plt.close(fig)


if __name__ == "__main__":
    draw_chart(*load_series())
