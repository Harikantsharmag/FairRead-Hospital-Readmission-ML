"""The website must show the same numbers as the saved results."""
import csv
import json
import re
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent.parent
METRICS = ROOT / "results" / "metrics"
PAGE = (ROOT / "index.html").read_text(encoding="utf-8")
NUMBERS = (ROOT / "site" / "src" / "numbers.js").read_text(encoding="utf-8")


def rows(name):
    with open(METRICS / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def number(name):
    return int(re.search(rf"\b{name} = (\d+)", NUMBERS).group(1))


def test_forty_calls_reach_seven_of_eleven():
    model = next(r for r in rows("test_metrics.csv") if r["model"] == "xgboost")
    stays = sum(int(model[k]) for k in ("tp", "fp", "fn", "tn"))
    back = int(model["tp"]) + int(model["fn"])
    assert number("BACK") == round(100 * back / stays)
    assert number("CALLS") == round(100 * float(model["share_flagged"]))
    assert number("FOUND") == round(100 * int(model["tp"]) / stays)
    assert f"{stays:,}" in PAGE


def test_the_two_groups():
    recall = {(r["method"], r["group"]): float(r["recall"]) for r in rows("fairness_by_group.csv") if r["attribute"] == "race"}
    before = {g: v for (m, g), v in recall.items() if m == "No mitigation"}
    assert max(before, key=before.get) == "Hispanic" and min(before, key=before.get) == "Unknown"
    assert number("GROUP_A") == round(100 * before["Hispanic"])
    assert number("GROUP_B") == round(100 * before["Unknown"])
    assert number("GROUP_B_AFTER") == round(100 * recall["Group thresholds", "Unknown"])


def test_the_two_rules():
    cut = json.loads((METRICS / "group_thresholds.json").read_text())
    assert round(100 * cut["Hispanic"]) == 12 and round(100 * cut["Unknown"]) == 10


def test_the_ten_runs():
    saved = rows("fairness_stability.csv")
    pick = lambda method: [100 * float(r["eo_gap_race"]) for r in saved if r["method"] == method]  # noqa: E731
    before, after = pick("No mitigation"), pick("Group thresholds")
    shown = json.loads(re.search(r"RUNS = (\[\[.*?\]\])", NUMBERS).group(1))
    assert shown == [[round(a, 1), round(b, 1)] for a, b in zip(before, after)]
    assert all(b < a for a, b in zip(before, after))
    assert (round(median(before)), round(median(after))) == (18, 8)
    table = [[int(n) for n in re.findall(r"<td>(\d+)</td>", line)] for line in re.findall(r'<th scope="row">(?:Before|After)</th>(.*?)</tr>', PAGE)]
    assert table == [[round(n) for n in before], [round(n) for n in after]]


def test_the_model_table():
    for r in rows("test_metrics.csv"):
        cells = [f"{float(r[k]):.3f}" for k in ("roc_auc", "pr_auc", "recall", "precision")] + [f"{float(r['share_flagged']):.0%}"]
        assert "".join(f"<td>{c}</td>" for c in cells) in PAGE


def test_every_file_the_page_asks_for_exists():
    for path in re.findall(r'(?:src|srcset|href)="((?:site|docs)/[^"?]+)', PAGE):
        assert (ROOT / path).exists(), path


def test_credits_and_search():
    assert "Aastha Mistry" in PAGE and "Harikant Sharma" in PAGE and 'href="https://harikant.net/"' in PAGE
    title = re.search(r"<title>(.*?)</title>", PAGE).group(1)
    description = re.search(r'name="description" content="(.*?)"', PAGE).group(1)
    assert len(title) <= 65 and 120 <= len(description) <= 180 and "Humber Polytechnic" in description
    json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', PAGE, re.S).group(1))
