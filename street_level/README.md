# Street-level visual analysis — Apple Look Around (Heidelberg)

Part of the **Scenic Route Planner** project. We use Apple Look Around street panoramas to estimate how scenic a place looks.
The shares of greenery, sky, water and vehicles in the image give a `visual_score` **V ∈ [0, 1]**.

```
V = 0.45·G + 0.20·S + 0.20·W + 0.15·(1 − C)
G = greenery (Green View Index)   S = min(sky, 0.4)/0.4
W = min(water, 0.3)/0.3           C = cars/buses/trucks/motorcycles
```
Pixel shares are averaged over the 4 side faces of a panorama (back, left, front, right).
Segmentation uses SegFormer-B2 (ADE20K) on CPU.

## What is in this folder

| path | what it is | in git? |
|---|---|---|
| `lookaround_demo.ipynb` | self-contained demo notebook, saved with outputs | yes |
| `compare_lookaround_mapillary.ipynb` | Look Around vs Mapillary: coverage, capture time, image quality, V at three places | yes |
| `common.py` | shared functions for the comparison notebook (cache, segmentation, formula) | yes |
| `outputs/figures/*.png` | figures for slides, with small image previews (`cmp_*` = comparison) | yes |
| `outputs/pano_scores.csv`, `outputs/summary.json` | G/S/W/C/V per panorama, and a summary | yes |
| `outputs/compare_summary.json` | comparison numbers | yes |
| `mapillary_token.txt` | personal Mapillary token | **no** |
| `cache/` | Apple and Mapillary images, masks, coverage tiles, HTML maps with previews | **no** |
| `.venv/` | virtual environment | **no** |

## How to run (Windows, PowerShell, from the `street_level` folder)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
.venv\Scripts\python -m pip install --no-deps streetlevel==0.13.0
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --sys-prefix --name street-level --display-name "Python 3.12 (street_level .venv)"
```
Then open `lookaround_demo.ipynb` in VS Code, select the `.venv` kernel and click **Run All**.

Or without VS Code:
```powershell
$env:JUPYTER_PATH = "$PWD\.venv\share\jupyter"
.venv\Scripts\jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 --ExecutePreprocessor.kernel_name=street-level lookaround_demo.ipynb
```
The first run takes 10–15 minutes. Tiles, faces and masks are cached in `cache/`, so a re-run takes a minute or two and
downloads nothing from Apple again.

**Why `--no-deps`:** otherwise pip tries to build `pyfrpc`, a dependency for Mapy.cz that needs a C++ compiler on Windows.
Look Around does not use it.

## Comparison with Mapillary

1. Get a token: mapillary.com/dashboard/developers → Register application (READ scope) → **Client Token** (`MLY|…`).
2. Put it on one line in `street_level/mapillary_token.txt` (git-ignored), or set the `MAPILLARY_TOKEN` environment variable.
3. Run `lookaround_demo.ipynb` first, because the comparison uses its cache. Then run `compare_lookaround_mapillary.ipynb`.

## Limitations

- `streetlevel` is **unofficial**, reverse-engineered access to Apple Look Around. We use it only for a student demo:
  a small area, pauses between requests, and a cache so nothing is downloaded twice. Raw images and HEIC files are never committed.
- Look Around imagery here is car-only, so many pedestrian streets are not covered.
- V is **one** scenic indicator, not the whole scenic score. More greenery does not always mean more beautiful.

**Credits:** Imagery © Apple (Look Around), accessed via streetlevel · Imagery © Mapillary contributors, CC BY-SA 4.0 ·
Map data © OpenStreetMap contributors.
