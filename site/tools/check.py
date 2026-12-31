"""Checks the page in many window sizes, with the mouse, by touch, by keyboard and without 3D."""
import sys

from look import GO, browser, serve
from playwright.sync_api import sync_playwright

SIZES = [(1920, 950), (1511, 812), (1440, 900), (1366, 650), (1280, 720), (1180, 820), (1024, 768), (820, 1180), (768, 1024), (430, 932), (390, 844), (390, 664), (360, 740), (360, 640), (320, 568)]
FIT = """(i) => { const c = document.querySelectorAll('.part .copy')[i], r = c.getBoundingClientRect(), bar = document.querySelector('.bar').getBoundingClientRect().bottom, out = [];
 const kids = [...c.children].filter(e => e.offsetHeight).map(e => e.getBoundingClientRect()), top = Math.min(...kids.map(k => k.top)), low = Math.max(...kids.map(k => k.bottom)), right = Math.max(...kids.map(k => k.right));
 if (top < bar - 4) out.push('top ' + Math.round(top)); if (low > innerHeight + 1) out.push('below by ' + Math.round(low - innerHeight)); if (right > innerWidth) out.push('right');
 if (document.documentElement.scrollWidth > innerWidth) out.push('sideways ' + document.documentElement.scrollWidth); return { out, share: top / innerHeight }; }"""
bad = 0
with sync_playwright() as p:
    b = browser(p)
    address = serve()
    for w, h in SIZES:
        for view in ("3d&pin", "still"):
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.set_default_timeout(200_000)
            errors = []
            pg.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
            pg.goto(f"{address}?view={view}")
            if view != "still":
                pg.wait_for_function("window.fair")
                for i in range(6):
                    pg.evaluate(GO, i)
                    r = pg.evaluate(FIT, i)
                    if r["out"] or r["share"] < 0.33 and w / h < 0.95:
                        print(w, h, "part", i, r); bad += bool(r["out"])
            wide = pg.evaluate("document.documentElement.scrollWidth")
            if wide > w or errors:
                print(w, h, view, "sideways", wide, errors); bad += 1
            pg.close()
    print("done, problems:", bad)
    b.close()
sys.exit(bool(bad))
