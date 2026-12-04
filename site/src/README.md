# Website source

- `main.js` builds `../app.js` (bundled with three.js). It imports `../hud.json`, so to rebuild, place `hud.json`
  one folder above `main.js`, or change the import path.
- `export_hud.py` writes `hud.json` from the project's own results (results/metrics, saved predictions).
  Run from the project root after a full pipeline run: `PYTHONPATH=. python site/src/export_hud.py`
  (change the output path at the bottom first).

```bash
npm install three esbuild
npx esbuild site/src/main.js --bundle --format=esm --minify --outfile=site/app.js
```
