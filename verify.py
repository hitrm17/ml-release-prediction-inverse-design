"""Check the saved report and notebooks with the Python standard library."""
import json
import math
import re
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Report(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = set()
        self.plots = []
        self.images = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("type") == "radio":
            self.groups.add(attrs["id"])
        if tag == "polyline":
            self.plots.append(attrs["points"])
        if tag == "img":
            self.images += 1
        for key in ("src", "href"):
            ref = attrs.get(key, "")
            if ref and not ref.startswith(("https://", "#")):
                require((DOCS / ref).is_file(), f"Missing local asset {ref}")


def verify():
    report = (DOCS / "index.html").read_text(encoding="utf-8")
    archive = json.loads((DOCS / "results.json").read_bytes())
    parser = Report()
    parser.feed(report)
    require(parser.images == 6, "Expected six archived figures")
    notebooks = sorted(ROOT.glob("0?_*.ipynb"))
    require(len(notebooks) == 9, "Expected notebooks 00 to 08")
    summaries = {}
    for i, file in enumerate(notebooks):
        require(file.name.startswith(f"{i:02}_"), f"Unexpected notebook {file.name}")
        obj = json.loads(file.read_bytes())
        cells = obj["cells"]
        require(obj["nbformat"] == 4 and any(
            c["cell_type"] == "code" and c["source"] for c in cells
        ), f"Missing code in {file.name}")
        summaries[i] = "\n".join(
            "".join(out.get("text", out.get("data", {}).get("text/plain", [])))
            for c in cells for out in c.get("outputs", [])
        )
    for link in re.findall(r'\]\(([^)]+)\)', (ROOT / 'README.md').read_text(encoding='utf-8')):
        if not link.startswith("https://"):
            require((ROOT / link).is_file(), f"Missing README target {link}")
    ev = archive["evaluation"]
    require(ev["development_profiles"] + ev["held_out_profiles"] == 181, "Split count")
    require(f"MAE (pp): {ev['mae_pp']:.4f}" in summaries[5], "MAE mismatch")
    require(f"R2: {ev['r2']:.4f}" in summaries[5], "R2 mismatch")
    require(f"{ev['r2']:.4f}" in report and f"{ev['mae_pp']:.2f} pp" in report, "Report metrics")
    rows = ev["held_out_rows"] + ev["development_rows"]
    require(rows * archive["shap"]["n_features"] == archive["shap"]["contributions"], "SHAP count")
    design = archive["inverse_design"]
    cases = design["scenarios"]
    require(len(cases) == 4 and len(parser.plots) == 8, "Expected four curve pairs")
    require(sum(s["eligible"] for s in cases) == design["evaluations"] == 84, "Pair count")
    require(design["evaluations"] * 5 == design["target_points"], "Target count")
    require({s["id"] for s in cases} == parser.groups, "Selector mismatch")
    for i, case in enumerate(cases):
        key = case["id"]
        picks = case["shortlist"]
        curve = case["top_curve"]
        require(len(picks) == 3 and len(curve) == 5, key)
        errors = [row["mae_pp"] for row in picks]
        require(errors == sorted(errors), f"Unsorted ranking in {key}")
        for rank, row in enumerate(picks, 1):
            cid, score = row["id"], row["mae_pp"]
            require(f"<td>{rank}</td><td>{cid}</td><td>{score:.4f}</td>" in report, f"Rank in {key}")
            require(re.search(rf"{key}\s+{rank}\s+{cid}\s+\S+\s+{score:.4f}", summaries[8]), f"Archive rank in {key}")
        times = [x["day"] for x in curve]
        require(times == sorted(set(times)) and times[-1] == case["days"], key)
        vals = [x["prediction_pct"] for x in curve]
        require(vals == sorted(vals) and min(vals) >= 0 and max(vals) <= 100, key)
        mae = mean(abs(x["target_pct"] - x["prediction_pct"]) for x in curve)
        require(math.isclose(mae, errors[0], abs_tol=0.00011), f"Target MAE for {key}")
        for j, field in enumerate(("target_pct", "prediction_pct")):
            plot = parser.plots[2 * i + j].split()
            require(len(plot) == 5, f"Curve size for {key}")
            for k, point in enumerate(plot):
                x, y = map(float, point.split(","))
                require(x == 63 + 122 * k and abs((222 - y) / 2 - curve[k][field]) < 0.001, key)
        print(f"{key}  {picks[0]['id']}  target MAE {mae:.4f} pp")
    print("Passed: notebook structure, report links, figures, saved metrics and four target comparisons.")


if __name__ == "__main__":
    verify()
