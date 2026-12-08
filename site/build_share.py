"""Render the twelve social cards with Pillow. Pass font paths for Linux or macOS."""
import argparse
import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from i18n import place_label

SITE = Path(__file__).resolve().parent
DATA = SITE.parent / "data"
INK, MUTED, GREEN = "#193e36", "#49645c", "#126e56"
COPY = {
    "en": {
        "annual": ("Annual comfort rankings", "Highest annual scores among 689 urban areas"),
        "night": ("Nighttime outdoor thermal comfort", "Joint annual leaders among 689 urban areas"),
        "night_hours": "2006–2025   /   20:00–02:00 local time",
        "monthly": ("Calendar-month rankings", "June · highest scores among 689 urban areas"),
        "seasonal": ("Warm winters & cool summers", "Highest scores for the default seasonal preferences"),
        "method": ("How the scores work", "Hourly points at three UTCI reference values"),
        "aims": ("Winter warmth", "Summer coolness"),
        "bottom": "2006–2025   /   07:00–22:00 local time", "points":"POINTS / 100",
    },
    "es": {
        "annual": ("Clasificación anual", "Las puntuaciones anuales más altas entre 689 áreas urbanas"),
        "night": ("Confort térmico nocturno al aire libre", "Primer puesto anual compartido entre 689 áreas urbanas"),
        "night_hours": "2006–2025   /   20:00–02:00, hora local",
        "monthly": ("Clasificación por mes", "Junio · las puntuaciones más altas entre 689 áreas urbanas"),
        "seasonal": ("Inviernos suaves y veranos frescos", "Primeros puestos con las preferencias estacionales predeterminadas"),
        "method": ("Cómo se calculan los puntos", "Puntos por hora en tres valores de referencia del UTCI"),
        "aims": ("Invierno suave", "Verano fresco"),
        "bottom": "2006–2025   /   07:00–22:00, hora local", "points":"PUNTOS / 100",
    },
    "zh-Hans": {
        "annual": ("全年热舒适度排名", "689 个城市地区中，全年综合得分最高的三地"),
        "night": ("城市夜间户外热舒适榜", "全年并列第一的城市 · 共 689 个样本"),
        "night_hours": "2006–2025 年   /   当地 20:00 至次日 02:00",
        "monthly": ("逐月热舒适度排名", "以 6 月为例 · 689 个城市地区中得分最高的三地"),
        "seasonal": ("暖冬凉夏榜", "按默认季节偏好，比较各地最冷与最热的三个月"),
        "method": ("评分方法", "三个 UTCI 参考值对应的小时得分"),
        "aims": ("暖冬第一", "凉夏第一"),
        "bottom": "2006–2025 年   /   当地时间 07:00–22:00", "points":"得分 / 100",
    },
}


def rows(file):
    with file.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main(args):
    names = json.loads((SITE / "locales/places.json").read_text(encoding="utf-8"))["cities"]
    annual = rows(DATA / "ranking.csv")[:3]
    night = [r for r in rows(DATA / "night_rankings.csv") if r["period"] == "annual" and r["rank"] == "1"]
    june = [r for r in rows(DATA / "calendar_rankings.csv") if r["calendar_month"] == "6"][:3]
    seasonal = {r["aim"]:r for r in rows(DATA / "seasonal/preference-2.csv")
                if r["period"] == "local_quarter" and r["rank"] == "1"}
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    for lang, labels in COPY.items():
        def name(row):
            return place_label(names[row["city_id"]]["names"], lang, row["city"])

        def score(row):
            text = f"{float(row['comfort_score']):.2f}"
            return text.replace(".", ",") if lang == "es" else text

        for page in ([args.page] if args.page else ("annual", "monthly", "seasonal", "night", "method")):
            image = Image.new("RGB", (1200, 630), "#faf9f2")
            draw = ImageDraw.Draw(image)
            def label(x, y, text, size, color=INK, width=1080, bold=False, anchor="lm"):
                path = args.cjk if lang == "zh-Hans" else args.bold if bold else args.font
                font = ImageFont.truetype(path, size)
                while draw.textlength(text, font=font) > width and size > 16:
                    size -= 1
                    font = ImageFont.truetype(path, size)
                draw.text((x, y), text, fill=color, font=font, anchor=anchor)

            draw.rectangle((0, 0, 16, 630), fill=GREEN)
            label(60, 54, "Global City Thermal Comfort", 26, GREEN, bold=True)
            title, sub = labels[page]
            label(58, 137, title, 67, bold=True)
            label(60, 215, sub, 30, MUTED)
            label(1140, 269, labels["points"], 20, GREEN, anchor="rm")
            if page == "method":
                items = [("−40 °C UTCI", "0"), ("9–26 °C UTCI", "100"), ("46 °C UTCI", "0")]
            elif page == "seasonal":
                items = [(caption + " · " + name(seasonal[aim]), score(seasonal[aim]))
                         for caption, aim in zip(labels["aims"], ("winter_warmth", "summer_coolness"))]
            elif page == "night":
                items = [(r["rank"] + "   " + name(r), score(r)) for r in night]
            else:
                items = [(r["rank"] + "   " + name(r), score(r)) for r in (annual if page == "annual" else june)]
            for line, (caption, value) in enumerate(items):
                y = 313 + line * 76
                draw.line((60, y-27, 1140, y-27), "#c6d6cd", 2)
                label(65, y+6, caption, 38, width=800)
                label(1140, y+6, value, 42, GREEN, bold=True, anchor="rm")
            draw.rectangle((16, 537, 1200, 630), fill="#193e36")
            label(60, 582, labels["night_hours" if page == "night" else "bottom"], 26, "#ffffff")
            label(1140, 582, "CC BY 4.0", 22, "#d4e8dc", anchor="rm")
            image.save(output / f"{lang.lower()}-{page}.png", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", choices=["annual", "monthly", "seasonal", "night", "method"])
    parser.add_argument("--output", type=Path, default=SITE / "share", help="Destination for the legacy social cards")
    parser.add_argument("--font", default="segoeui.ttf")
    parser.add_argument("--bold", default="segoeuib.ttf")
    parser.add_argument("--cjk", default="msyh.ttc")
    main(parser.parse_args())
