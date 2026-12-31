# The website

`index.html` in the project folder holds all the words. The rest is here.

| File | What it holds |
|---|---|
| `site.css` | The look |
| `start.js` | Chooses between the moving model and the still pictures |
| `src/numbers.js` | Every number the model shows. `tests/test_site.py` compares them with `results/` |
| `src/machine.js`, `src/people.js` | The machine and the 100 figures |
| `src/scene.js`, `src/story.js` | What happens in each part of the page |
| `src/stage.js`, `src/geo.js`, `src/paint.js` | The studio light, the shapes and the printed text |
| `src/main.js` | Connects the page to the model |
| `app.js` | Made from `src/` and three.js. Don't edit it by hand |
| `stills/` | Pictures for visitors without 3D, or who asked for less motion |
| `tools/` | Makes the pictures and checks the page in 15 window sizes |

```bash
cd site && npm install && npm run build
python tools/pictures.py
python tools/check.py
```

The 100 figures are an example that matches the test results: 11 people come back, and FairRead's 40 calls reach 7 of them.
