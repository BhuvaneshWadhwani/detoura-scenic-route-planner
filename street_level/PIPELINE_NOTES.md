# PIPELINE NOTES — street-level visual analysis (temporary file, delete after the presentation)

Prep notes for the presentation. They cover what the pipeline does step by step, why each choice was made,
whether the tools work for Heidelberg, and what to consider when scaling up.
All numbers come from the notebook outputs of `lookaround_demo.ipynb` and `compare_lookaround_mapillary.ipynb`
(`outputs/summary.json`, `outputs/compare_summary.json`). None are made up.

---

## 0. Goal in one sentence
Use street-level photos to estimate how a place **looks**: greenery, sky, water, cars.
The result is a `visual_score` V ∈ [0, 1] per point (later per road-graph edge):

```
V = 0.45·G + 0.20·S + 0.20·W + 0.15·(1 − C)
G = share of greenery (Green View Index)   S = min(sky, 0.4) / 0.4
W = min(water, 0.3) / 0.3                  C = share of cars/buses/trucks/motorcycles
```
V is **one** scenic indicator. The other indicators (NDVI, Urban Atlas, viewshed, DEM) come from the rest of the team.

---

## 1. Pipeline, step by step (`lookaround_demo.ipynb`)

### Step 1. Setup
- Python 3.12, CPU only (Ryzen 5 5625U, 6 threads: `torch.set_num_threads(6)`).
- Library: `streetlevel` 0.13.0, an open-source and **unofficial** (reverse-engineered) client for Apple Look Around.
- **Why `pip install --no-deps`:** `streetlevel` depends on `pyfrpc`, which it only uses for Mapy.cz. On Windows `pyfrpc` needs a C++ compiler, and Look Around does not use it. So `streetlevel` is installed without it, and the remaining dependencies are installed by hand.
- Every download is cached in `cache/`, so a re-run sends no requests to Apple.

### Step 2. GO / NO-GO test on one panorama
- Fetch the z=17 coverage tile (standard XYZ grid) at Alte Brücke → **261 panoramas** in one tile.
- The capture time is given to the second (UTC), so we can filter by season and hour.
- `Authenticator()` → one face → HEIC → decoded with `pillow-heif`.
- Face size and download time per zoom level (0 = highest detail, 7 = lowest):

  | zoom | size | download |
  |---|---|---|
  | 2 | 2208×1872 | 1.52 s |
  | **4** | **1104×944** | **0.26 s** |
  | 6 | 560×480 | 0.17 s |

- **Why zoom 4:** SegFormer resizes its input to 512×512 anyway, so bigger faces only cost bandwidth and time. Zoom 6 is too small to keep detail.

### Step 3. Coverage
- Bbox 8.700–8.715 E, 49.408–49.416 N (Altstadt, Alte Brücke and both river banks) → **35 tiles** → **5,020 panoramas**.
- Capture dates:

  | month | panoramas |
  |---|---|
  | 2026-07 | 4,505 |
  | 2019-08 | 388 |
  | 2024-06 | 125 |
  | 2022-05 | 2 |

- All panoramas were taken by **car** (coverage type CAR).
- Most were taken between 09:00 and 12:00; about 20 % between 12:00 and 15:00.
- We pause 0.4 s between requests and cache every response, to go easy on Apple's servers.

### Step 4. Sampling
Funnel: 5,020 → 5,018 summer → 280 after thinning → **36 panoramas**.
- The pool is summer panoramas only (June–August), an idea from our notes: same foliage and light for all places.
- Priority goes to panoramas captured 12:00–15:00, then to the newest ones.
- Thinning keeps panoramas at least 25 m apart. Distances are computed in **EPSG:25832** (UTM 32N, metres); degrees cannot be used as metres.
- From the thinned set we pick 36 points spread evenly over the area (farthest-point sampling, starting at Alte Brücke).
- **4 side faces:** 0 back, 1 left, 2 front, 3 right (indices checked against `lookaround.Face`). Top and bottom are skipped. The top is almost only sky, and the bottom is asphalt plus the Apple car, so both would distort the shares.

### Step 5. Segmentation
- Model: **SegFormer-B2, ADE20K** (`nvidia/segformer-b2-finetuned-ade-512-512`), 150 classes, **1.69 s per face** on CPU.
- **Why not the alternatives:**
  - b0 is faster (0.33 s) but clearly less accurate.
  - The Cityscapes model has **no water class**, so it labels the Neckar as road (see slide 03).
  - Mask2Former and other large models are too slow on CPU.
- Class names come **only from `model.config.id2label`**. Groups are built by keyword:
  - green: tree, grass, plant, field, flower, palm
  - sky: sky
  - water: water, sea, river, waterfall, lake
  - clutter: car, bus, truck, van, minibike
- **Deliberately left out:**
  - `hill` and `mountain` are not counted as green, even though the hills above the Neckar are forested.
  - `person` is not counted as clutter.

  These choices can be revisited.

### Step 6. Formula
- Pixel shares are averaged over the 4 faces.
- **Caps:**
  - S is maxed out at 40 % sky, so an empty square does not win on sky alone.
  - W is maxed out at 30 % water.
- Results:
  - V ranges from 0.15 to 0.54; mean 0.367, median 0.38.
  - Mean G / S / W / C = 0.20 / 0.63 / 0.02 / 0.03.
- Key slide: the breakdown for one panorama near Alte Brücke gives V = 0.46.

### Steps 7–9. Map, best and worst places, weight sensitivity
- The V map uses the Esri Dark Gray basemap. CARTO tiles now require an API key.
- Best places are green roads on the hillside. Worst places are a tunnel and narrow Altstadt streets.
- Weight sensitivity:
  - The rankings from the "water-first" and "equal" weight sets correlate with the default ranking (Spearman ρ = 0.86 and 0.78).
  - But the top-5 overlap is only 2/5 and 1/5. **The weights strongly affect which places come out on top.**

### Step 10. Sanity check at famous places
We wrote down two hypotheses **before** computing anything: riverside places score above the sample median, and Bismarckplatz scores below it. **Neither held.**
- Riverside places above the median: 0 of 4. Bismarckplatz: V = 0.42, above the median of 0.38.
- Reasons:
  - From the car roof the Neckar is a thin strip at the horizon: 1–1.5 % of pixels.
  - The "castle" panorama is a forest road 130 m from the castle.
  - The Alte Brücke panorama was taken under the gate arch.
  - Philosophenweg has no Apple panoramas at all.
- **Takeaway:** V counts pixels; it does not see architecture or views.

### Step 11. How the model sees three typical places
Altstadt (Karlstor), forest and river: image → mask → classes → indicator → V. See slide `10_how_the_model_sees.png`.

---

## 2. Comparison with Mapillary (`compare_lookaround_mapillary.ipynb`)

Mapillary is accessed through the official Graph API v4 with a free token. Imagery is licensed CC BY-SA 4.0.
A bbox search returns at most 5,000 images and has no paging, so the area is split into cells.

| criterion | Look Around | Mapillary |
|---|---|---|
| images in study area | 5,020 | 25,629 |
| car roads covered (image ≤ 15 m) | 75 % | 85 % |
| **footpaths covered** | **32 %** | **82 %** |
| landmarks with an image ≤ 50 m | 6 / 11 | 10 / 11 |
| captured in the last 2 years | **90 %** | 8 % (median year 2019) |
| summer images | **100 %** | 60 % |
| source | one camera system, 360° | 40 contributors, phones, action cams |
| model confidence (median) | 0.90 | 0.92 |

V at the same three places:

| place | Look Around | Mapillary |
|---|---|---|
| forest | 0.54 | 0.45 |
| Altstadt | 0.39 | 0.21 |
| near water | 0.46 | 0.37 |

The ranking of the places is the same, but Mapillary's V is lower every time. Reasons:
- a narrower field of view, so less sky;
- many images taken from bikes;
- the river is rarely in frame.

**Conclusion:** the sources complement each other. Use Look Around on roads (fresh, uniform, 360°) and Mapillary on footpaths, bridges and squares. **But** V must be calibrated before mixing the two sources.

Data quirk: 84 of 28k Mapillary images have impossible capture years (1994, 2009) because of wrong camera clocks.

---

## 3. Do the tools work for Heidelberg?

| tool | works in Heidelberg? | evidence / caveat |
|---|---|---|
| `streetlevel` + Apple Look Around | **yes** | 5,020 panoramas in the old town, summer 2026. **But** it is car-only: 32 % of footpaths covered, Philosophenweg 0 |
| `pillow-heif` | yes | all 200 faces decoded |
| SegFormer-B2 ADE20K | yes, with caveats | masks look plausible: trees, sky, buildings, water. Water at the horizon is only a thin strip; forested hills → `hill` (not in G) |
| SegFormer Cityscapes | **no**, for our task | no water class; the Neckar becomes road |
| OSMnx (street graph, water) | yes | streets and the Neckar polygon load |
| Nominatim (geocoding via OSMnx) | yes | 11 of 11 places found |
| Mapillary Graph API | **yes** | 25,629 images, 82 % of footpaths. Image quality varies |
| folium + CARTO basemap | **no** (not Heidelberg-specific) | CARTO needs an API key → replaced with Esri Dark Gray |

---

## 4. What to consider when scaling up (all of Heidelberg and beyond)

**Volume.** Heidelberg ≈ 109 km². A z17 tile at this latitude is ≈ 200 × 200 m, so the whole city is about 2,700 tiles. The old town has about 140 panoramas per tile, so the city has on the order of 10⁵ panoramas. We do not need all of them: thinning along the street network is enough, e.g. 1 panorama per 25–50 m of edge.

**CPU time.** Estimate from our measurements: 1.7 s × 4 faces ≈ 7 s per panorama.

| panoramas | time |
|---|---|
| 1,000 | ≈ 2 h |
| 10,000 | ≈ 19 h |

A GPU would be several times faster and would allow a heavier model (Mask2Former trained on Mapillary Vistas). We have not measured GPU speed.

**Storage.**
- A zoom-4 face is ≈ 0.2 MB as JPEG (200 faces = 39 MB), so ≈ 0.8 MB per panorama.
- 10,000 panoramas ≈ 8 GB.
- We could keep only masks or class shares and delete the images.

**Access and legal.**
- Look Around access is unofficial. The protocol can break at any time and bulk downloads may get blocked. Images are © Apple and may not be redistributed, so we keep only a cache and small previews.
- Mapillary has an official API with generous limits (per its docs; we did not test them). Showing its images requires CC BY-SA attribution.

**Coverage.**
- Look Around misses footpaths, so a full-city pipeline should combine sources: Look Around on roads, Mapillary on footpaths.
- Store per edge which source V came from and how many images (`n_panos`, confidence).

**Matching the sources.**
- At our three places, Mapillary's V was 0.09–0.18 lower than Look Around's.
- A calibration is needed, e.g. normalising on overlapping places. Otherwise routing will prefer edges from one source.

**Capture time.**
- Look Around is almost all July 2026; Mapillary spans 2013–2026 and all seasons.
- A fair comparison needs a season filter (summer) and a preference for recent images: trees grow, and construction changes streets.

**Viewing direction.** Look Around is 360° (4 faces), while a Mapillary image usually looks one way. Take several images per place in different directions, as the notebook does: up to 4, one per compass quadrant.

**Model.**
- The ADE20K model is not trained specifically on streets. Mapillary Vistas or Cityscapes are closer to our images, but Cityscapes has no water class.
- Class decisions (`hill`, `field`, `person`) need to be fixed and documented.

**Validation.**
- Nobody has labelled "beauty" for our places.
- Real validation needs human ratings: a small survey, or pairwise comparisons as in MIT Place Pulse. The weights could then be fitted to those ratings.
- Right now the weights are expert choices, and they change the top-5 a lot.

**Linking to the graph (next step).**
- For each panorama, take the nearest edge within 30 m (EPSG:25832) and average V per edge.
- Confidence: high if n ≥ 2, medium if n = 1, low (NaN) if n = 0.
- Agree with the team whether edges without data get the median or stay NaN.

**Reproducibility.**
- Versions are in `requirements.txt` (streetlevel 0.13.0, CPU torch, transformers).
- Downloads are cached, and the point selection is deterministic.
- The notebooks are saved with their outputs.

---

## 5. Likely presentation questions — short answers

**Why Look Around and not Google Street View?**
The Google Street View API is paid, and its terms forbid this kind of analysis and storing images. Look Around gives fresh (July 2026), uniform 360° imagery. The downside is unofficial access, which is why we also compared it with Mapillary, which has an official API.

**Is the model trained on Heidelberg?**
No. It is a pretrained SegFormer on ADE20K, with no fine-tuning. We checked mask quality by eye (slides 03 and 10). The classes that feed our indicators look plausible in Heidelberg.

**Why these weights?**
They are expert weights with a focus on greenery, in line with the Green View Index literature. We tested sensitivity: rankings are stable (ρ = 0.78–0.86), but the top-5 depends on the weights. The next step is to fit the weights to human ratings.

**Does a higher V mean more beautiful?**
Not necessarily. A wall of leaves gets a high G, while a historic square without trees gets a low one. V is one indicator among several.

**Why did the riverside places score low?**
From car height the river covers only 1–1.5 % of pixels at the horizon, and the pedestrian bridges and riverside paths are not covered. That is a limitation of the source.

**Why not use all 5,000 panoramas?**
For a CPU demo we used 36 evenly spread panoramas, about 4 minutes of segmentation. For the whole city we would thin along the street network and use a GPU.

**Is it legal to use Apple imagery?**
Only as a teaching demo: a small area, caching, pauses between requests, no raw images published, and small credited previews on slides. For production we would use Mapillary (CC BY-SA) or a paid source.

**How does it connect to routing?**
V is attached to graph edges: nearest edge within 30 m, averaged per edge, with a confidence level. Our teammates use that field in the edge weights, e.g. `length × (1 + λ·(1 − V))`.
