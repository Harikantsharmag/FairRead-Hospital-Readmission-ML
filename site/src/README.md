# Website source

`index.html` and the pictures in `site/art/` are generated, so don't edit them by hand.

| File | What it holds |
|---|---|
| `page.html` | The words and structure of the page |
| `town.py` | Draws the houses, trees, hills and vans |
| `build.py` | Puts the page together and writes the pictures |
| `../site.css`, `../site.js` | Style and behaviour |

Rebuild from the project folder:

```bash
python site/src/build.py
```

The lamp posts read `results/metrics/fairness_stability.csv`, and the results table reads `results/metrics/test_metrics.csv`. The 100 example houses are a drawing that matches the test results: 11 people go back, 40 random calls reach 4 of them, and FairRead's 40 reach 7.
