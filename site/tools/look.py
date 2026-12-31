"""Pictures of the real page: python site/tools/look.py /tmp/prefix 1440x900 0 1.1 2.1

Each number is a place in the story (0 to 5). 1g is the first round after 40 random calls and 30 days.
"""
import functools
import http.server
import os
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[2]
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
FLAGS = ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
GO = """(t) => { const V = innerHeight, P = [...document.querySelectorAll('.part')]; const i = Math.round(t), p = P[i], top = p.offsetTop, end = top + p.offsetHeight - p.querySelector('.hold').offsetHeight;
 let y; if (i === 0) y = t / 0.1 * end; else if (i === 5) y = top + (t - 4.86) / 0.14 * V * 0.3; else y = top + (t - i + 0.14) / 0.3 * (end - top);
 scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(folder=ROOT):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/"


def browser(p):
    return p.chromium.launch(args=FLAGS, **({"executable_path": CHROME} if Path(CHROME).exists() else {}))


def main():
    out, size, moments = sys.argv[1], sys.argv[2], sys.argv[3:]
    a = size.split("x")
    w, h, dpr = int(a[0]), int(a[1]), float(a[2]) if len(a) > 2 else 1
    with sync_playwright() as p:
        b = browser(p)
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr, has_touch=w < 600, is_mobile=w < 600)
        pg.set_default_timeout(280_000)
        pg.on("pageerror", lambda e: print("ERR", str(e)[:900]))
        pg.on("console", lambda m: print("LOG", m.text[:300]) if m.type == "error" else None)
        pg.goto(serve() + "?view=3d&pin")
        pg.wait_for_function("window.fair")
        pg.add_style_tag(content="*,*::before{transition:none!important}")
        for m in moments:
            t = float(m.rstrip("g"))
            pg.evaluate(GO, t)
            pg.wait_for_timeout(150)
            pg.evaluate("(t) => { fair.go(t, true); for (let i = 0; i < 70; i++) fair.step(0.1); fair.draw(0.05); }", t)
            if m.endswith("g"):
                pg.evaluate("() => { document.querySelector('#pick').click(); document.querySelector('#skip').click(); for (let i = 0; i < 70; i++) fair.step(0.1); fair.draw(0.05); }")
            pg.wait_for_timeout(300)
            pg.screenshot(path=f"{out}-{m}.png")
            print(m)
        b.close()


if __name__ == "__main__":
    main()
