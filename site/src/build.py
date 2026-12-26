"""Builds index.html and the pictures in site/art/ for the FairRead website.

Run from the project folder:  python site/src/build.py
The page's words live in site/src/page.html, its style and behaviour in site/site.css and site/site.js.
"""
import csv
import os
import random

from town import (DEFS, VAN, cloud, hillpath, hospital, house, live_town, palette_css, stars, town, tree)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PAPER, NIGHT = "#efe8fa", "#14143c"

# One example of 100 people drawn to match the test results: 11 go back to hospital,
# 40 phone calls reach 4 of them at random and 7 of them with FairRead's list.
BACK = [41, 43, 47, 56, 73, 80, 81, 84, 85, 87, 98]
FAIRREAD = [2, 4, 5, 11, 14, 15, 18, 19, 20, 23, 29, 30, 41, 44, 45, 50, 54, 55, 56, 59, 60, 62, 66, 67, 73, 74, 75, 76, 78, 79, 80, 85, 87, 88, 89, 90, 93, 94, 97, 98]
RANDOM = [0, 2, 4, 6, 10, 11, 12, 16, 18, 24, 25, 26, 28, 33, 34, 40, 41, 44, 46, 49, 50, 51, 54, 55, 58, 61, 64, 66, 71, 72, 73, 74, 75, 78, 80, 82, 87, 91, 95, 96]
# Windows lit per street, out of 10: one rule for everyone, then a rule for each street
STREETS = [("Hispanic", 7, 7), ("Caucasian", 6, 6), ("African American", 6, 6), ("Other", 5, 7), ("Not recorded", 5, 6)]


def torn(width, height, color, seed, n=22):
    r = random.Random(seed)
    pts = [(width * i / n, height - 10 - r.uniform(0, 12)) for i in range(n + 1)]
    d = f"M-5 {height + 5}L-5 {pts[0][1]:.0f}"
    for (a, b), (x, y) in zip(pts, pts[1:]):
        d += f"Q{(a + x) / 2 + r.uniform(-9, 9):.0f} {(b + y) / 2 + r.uniform(-7, 7):.0f} {x:.0f} {y:.0f}"
    return f'<path d="{d}L{width + 5} {height + 5}Z" fill="{color}"/>'


def tear(seed, where, color=PAPER):
    """A strip of torn paper for the top or bottom of a section."""
    flip = f'<g transform="scale(1 -1) translate(0 -30)">{torn(1440, 30, color, seed)}</g>' if where == "top" else torn(1440, 30, color, seed)
    return f'<svg class="tear {where}" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true">{flip}</svg>'


def save(name, w, h, inner):
    with open(os.path.join(ROOT, "site", "art", name), "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{DEFS}</defs>{inner}</svg>')


def night_pictures():
    back = set(BACK)
    for name, calls, sky in (("random", RANDOM, 3), ("fairread", FAIRREAD, 8)):
        inner = stars(720, 260, 46, sky, 470) + town(720, 10, 262, 44.5, .72, .94, "night", set(calls), back, per=10, pad=34, tail=140, amp=8, grow=.075)
        save(f"night-{name}.svg", 720, 880, inner + torn(720, 880, PAPER, sky))
        inner = stars(390, 230, 38, sky, 326) + town(390, 10, 235, 49, .68, .82, "night", set(calls), back, per=10, pad=6, tail=110, amp=7, grow=.02)
        save(f"night-{name}-phone.svg", 390, 850, inner + torn(390, 850, NIGHT if name == "random" else PAPER, sky + 1, 9))


def dawn_pictures():
    for name, w, h, base, small, step, amps, n in (("dawn.svg", 1440, 1190, 1030, .56, 28, (7, 10), 22), ("dawn-phone.svg", 390, 1130, 950, .42, 35, (4, 5), 9)):
        back, f = hillpath(-20, w + 20, base - 9, amps[0], 2.2, h + 20)
        front, _ = hillpath(-20, w + 20, base + 10, amps[1], .7, h + 20)
        r = random.Random(4)
        row = "".join(house(x, f(x) + 3, small, x * 3 + 1, r.random() < .25) for x in range(14, w, step))
        sky = cloud(1180, 170, 1.1, "#ffd9cf", .5) if w > 1000 else ""
        save(name, w, h, sky + f'<circle cx="{w * .86:.0f}" cy="{base - 30}" r="{300 if w > 1000 else 150}" fill="url(#sun)"/><path d="{back}" fill="#8d86b4"/>{row}<path d="{front}" fill="#5b6f86"/>' + torn(w, h, PAPER, 9, n))


def day_pictures():
    sky = cloud(1010, 110, 1.1, "#fff", .85) + cloud(840, 250, .7, "#fff", .6) + '<circle cx="1260" cy="150" r="230" fill="url(#sun)"/>'
    save("day.svg", 1440, 860, sky + hospital(1010, 470, 1, "day") + town(1440, 4, 480, 84, .98, 1.34, "day", per=18, tail=140))
    sky = cloud(80, 400, .6, "#fff", .8) + '<circle cx="330" cy="385" r="110" fill="url(#sun)"/>'
    save("day-phone.svg", 390, 930, sky + hospital(120, 560, .62, "day") + town(390, 4, 570, 58, .72, .92, "day", per=9, pad=6, tail=130, amp=8))
    line = '<path d="M96 96Q720 210 1344 96" fill="none" stroke="#4a3f73" stroke-width="3.5"/><path d="M96 88V470M1344 88V470" stroke="#5b3f45" stroke-width="11" stroke-linecap="round"/>'
    ground = f'<path d="{hillpath(-20, 1460, 478, 9, 1, 600)[0]}" fill="#86a58c"/>'
    save("washing-line.svg", 1440, 560, line + tree(40, 480, 2.1, 3) + tree(1398, 482, 2.3, 7) + ground + torn(1440, 560, PAPER, 12))


def hero():
    """The dusk town: scenery for wide screens and phones, and 100 houses that work as buttons."""
    wide, spots = live_town(1440, 5, 570, 76, .92, 1.28, 20, 40, 120, 13, .10, 1100)
    phone, small = live_town(390, 10, 190, 48, .7, .84, 10, 6, 120, 8, .03, 860)
    r = random.Random(5)  # stars keep clear of the title on the left
    night_sky = "".join(f'<circle cx="{r.uniform(760, 1440):.0f}" cy="{r.uniform(0, 430):.0f}" r="{r.choice([1, 1.3, 1.8, 2.4])}" fill="#fff6d8" opacity="{r.uniform(.4, .95):.2f}"/>' for _ in range(60))
    sun = '<circle cx="{}" cy="{}" r="{}" fill="url(#sun)"/>'
    scene = (f'<svg class="sky wide" viewBox="0 0 1440 1090" preserveAspectRatio="xMidYMin slice">{sun.format(905, 478, 330)}</svg>'
             f'<svg class="sky phone" viewBox="0 0 390 850" preserveAspectRatio="xMidYMin slice">{sun.format(285, 135, 210)}</svg>'
             '<i class="dark"></i>'
             f'<svg class="sky star" viewBox="0 0 1440 480" preserveAspectRatio="xMidYMin slice">{night_sky}</svg>'
             f'<svg class="hills wide" viewBox="0 0 1440 1090" preserveAspectRatio="none"><g class="puff">{cloud(900, 96, .9, "#f7c9c0", .5)}</g><g class="hosp">{hospital(790, 572, .95)}</g>{wide}</svg>'
             f'<svg class="hills phone" viewBox="0 0 390 850" preserveAspectRatio="none"><g class="hosp">{hospital(100, 176, .62)}</g>{phone}</svg>')
    van = f'<g class="van">{VAN}</g>'
    houses = ""
    for i, ((x, y, s), (px, py, ps)) in enumerate(zip(spots, small)):
        color, shape = house(0, 0, 1, i * 13 + 7, time="live")
        houses += (f'<button type="button" class="h p{color}" style="--x:{x:.2f};--y:{y:.1f};--z:{s:.3f};--px:{px:.2f};--py:{py:.1f};--pz:{ps:.3f}" '
                   f'aria-pressed="false" aria-label="House {i + 1}" tabindex="{0 if i == 0 else -1}"><svg viewBox="-34 -92 68 100">{shape}{van}</svg></button>')
    return scene, houses


def streets():
    out = ""
    ring = '<circle class="ring" cy="-31" r="43" fill="none" stroke="#fff3c4" stroke-width="3" stroke-dasharray="6 5"/>'
    grounds = ("#3a3f7c", "#35457a", "#403c7c", "#32487a", "#3d3a74")
    for g, (name, one, each) in enumerate(STREETS):
        order = random.Random(g + 3).sample(range(10), 10)
        always, added = set(order[:one]), set(order[one:each])
        d, f = hillpath(-10, 830, 92, 5, g * 1.3, 116, 8)
        row = ""
        for i in range(10):
            color, shape = house(0, 0, 1, g * 31 + i * 7 + 2, time="live")
            row += (f'<svg class="p{color}{" on" if i in always else " new" if i in added else ""}" viewBox="-34 -92 68 100" '
                    f'style="--dy:{(f(82 * (i + .5)) - 92) / 112 * 100:.1f}%">{shape}{ring if i in added else ""}</svg>')
        out += (f'<li class="night" data-one="{one}" data-each="{each}"><h3>{name}</h3><div class="street" aria-hidden="true">'
                f'<svg class="ground" viewBox="0 0 820 112" preserveAspectRatio="none"><path d="{d}" fill="{grounds[g]}"/></svg>{row}</div>'
                f'<p><b>{each}</b> of 10 called<em>{f"was {one}" if each != one else ""}</em></p></li>')
    return out


def lamps():
    """The race gap over ten training runs, from results/metrics/fairness_stability.csv."""
    with open(os.path.join(ROOT, "results", "metrics", "fairness_stability.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    gap = {m: [round(100 * float(r["eo_gap_race"])) for r in rows if r["method"] == m] for m in ("No mitigation", "Group thresholds")}
    before, after = gap["No mitigation"], gap["Group thresholds"]
    out = ""
    for cls, w, h, base, k, x0, dx, s in (("wide", 1440, 1190, 1030, 19, 300, 100, 1), ("phone", 390, 1130, 950, 15, 52, 33.2, .62)):
        size, goal = (22, base - 5 * k) if w > 1000 else (14, base - 5 * k)
        o = f'<path d="M{x0 - dx * .55:.0f} {goal}H{x0 + dx * 9.55:.0f}" stroke="#2a2046" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>'
        for i, (b, a) in enumerate(zip(before, after)):
            x, top, low = round(x0 + dx * i, 1), base - b * k, base - a * k
            body = lambda t, y: (f'<path d="M{x - 11 * t:.1f} {y - 13 * t:.1f}H{x + 11 * t:.1f}L{x + 8 * t:.1f} {y + 13 * t:.1f}H{x - 8 * t:.1f}Z"', f'<path d="M{x - 14 * t:.1f} {y - 13 * t:.1f}L{x} {y - 24 * t:.1f}L{x + 14 * t:.1f} {y - 13 * t:.1f}Z"')  # noqa: E731, B023
            p, c = body(s, top)
            o += (f'<path d="M{x} {base + 14}V{top + 13}" stroke="#4a3f73" stroke-width="{5 * s + 1:.1f}"/><path d="M{x - 10 * s:.1f} {base + 16}h{20 * s:.1f}" stroke="#4a3f73" stroke-width="{9 * s:.1f}"/>'
                  f'{p} fill="#8f86b8" stroke="#4a3f73" stroke-width="{2.4 * s:.1f}" stroke-linejoin="round"/>{c} fill="#4a3f73"/>')
            p, c = body(s * 1.12, low)
            o += (f'<g class="lamp" style="--up:{top - low}px;--i:{i}"><circle cx="{x}" cy="{low}" r="{51 * s:.0f}" fill="url(#glow)"/>{p} fill="#ffdf7d" stroke="#2a2046" stroke-width="{2.9 * s:.1f}" stroke-linejoin="round"/>{c} fill="#2a2046"/></g>'
                  f'<text x="{x}" y="{top - 34 * s:.0f}" class="n dim" font-size="{size}">{b}</text><text x="{x}" y="{base + (54 if w > 1000 else 40)}" class="n" font-size="{size + 4}">{a}</text>')
        o += (f'<text x="{x0 - dx * .72:.0f}" y="{goal + 7}" class="g" text-anchor="end" font-size="21">Our goal: 5</text>' if w > 1000
              else f'<text x="{w - 14}" y="{base + 68}" class="g" text-anchor="end" font-size="15">Dotted line: our goal, 5</text>')
        out += f'<svg class="lamps {cls}" viewBox="0 0 {w} {h}" aria-hidden="true">{o}</svg>'
    cells = "".join(f"<tr><th scope=row>{i + 1}</th><td>{b}</td><td>{a}</td></tr>" for i, (b, a) in enumerate(zip(before, after)))
    return out + f'<table class="vh"><caption>The gap in each of the ten runs</caption><tr><th>Run</th><th>Before the fix</th><th>After the fix</th></tr>{cells}</table>'


def results():
    names = {"logistic_regression": "Logistic regression", "random_forest": "Random forest", "xgboost": "XGBoost (FairRead)"}
    with open(os.path.join(ROOT, "results", "metrics", "test_metrics.csv"), encoding="utf-8") as f:
        return "".join(f'<tr><th scope="row">{names[r["model"]]}</th>' + "".join(f"<td>{float(r[k]):.3f}</td>" for k in ("roc_auc", "pr_auc", "recall", "precision"))
                       + f'<td>{100 * float(r["share_flagged"]):.0f}%</td></tr>' for r in csv.DictReader(f))


def main():
    night_pictures()
    dawn_pictures()
    day_pictures()
    scene, houses = hero()
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        page = f.read()
    parts = {"SCENE": scene, "HOUSES": houses, "STREETS": streets(), "LAMPS": lamps(), "PALETTE": palette_css(), "DEFS": f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{DEFS}</defs></svg>', "RESULTS": results()}
    parts |= {f"TOP{i}": tear(i, "top") for i in (31, 33, 35)} | {"BOTTOM1": tear(1, "bottom")}
    for key, value in parts.items():
        assert page.count("{{" + key + "}}") == 1, key
        page = page.replace("{{" + key + "}}", value)
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)


if __name__ == "__main__":
    main()
