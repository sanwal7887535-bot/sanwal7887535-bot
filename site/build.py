"""Build one self-contained page with the same art and public data as the README."""
import base64
import calendar
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
ART = SITE.parent / "assets" / "v5"


def build():
    report = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
    months = report["months"]
    totals = [sum(m["counts"]) for m in months]
    if len(months) != 12 or sum(totals) != report["total"]:
        raise ValueError("Activity history does not match the public total")
    active = sum(n > 0 for m in months for n in m["counts"])
    best = months[totals.index(max(totals))]["month"]
    content = (SITE / "index.html").read_text(encoding="utf-8")
    for tag, path in [("style", "profile.css"), ("profile", "profile.js"), ("activity", "activity.js")]:
        content = content.replace("{{"+tag+"}}", (SITE / path).read_text(encoding="utf-8"))
    fields = {
        "total": f'{report["total"]:,}', "period": report["label"],
        "active": str(active), "days": "day" if active == 1 else "days",
        "best": calendar.month_name[best] if active else "—",
        "data": json.dumps(report, separators=(",", ":")).replace("<", r"\u003c"),
    }
    for tag, value in fields.items():
        content = content.replace("{{"+tag+"}}", value)

    def embed(match):
        svg = (ART / match[1]).read_bytes()
        return "data:image/svg+xml;base64," + base64.b64encode(svg).decode("ascii")

    content = re.sub(r"{{art/([a-z0-9-]+\.svg)}}", embed, content)
    if "{{" in content:
        raise ValueError("Unresolved page template variable")
    return content


if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else SITE.parent / "_site"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "index.html").write_bytes(build().encode("utf-8"))
