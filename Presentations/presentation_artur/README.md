# Street-level visual analysis: slide brief (3 slides)

**Stage now:** working prototype for the old town. The whole chain runs, from image to score.
The scores are not attached to the street network yet.

**Decision:** Apple Look Around is our image source. Mapillary was tested as the alternative.

---

## Slide 1 — Image source: why Apple Look Around

**Goal:** show that we tested two sources on real data and chose one on evidence.

**Left, the facts:**

- Test area: Heidelberg old town and both Neckar banks, about 1 km².
- The score needs the **full 360° view**. A single photo depends on where the camera happened to point.
- Mapillary has five times more images, but only 14 % are 360° panoramas, and few of those are recent.

| | Look Around | Mapillary, all | Mapillary, 360° only |
|---|---|---|---|
| Images | 5,020 | 25,629 | about 3,500 |
| Roads covered | **75 %** | 85 % | 47 % |
| Footpaths covered | 32 % | **82 %** | 60 % |
| Roads covered, last 2 years | **71 %** | 38 % | 11 % |
| Taken in summer | **100 %** | 60 % | 62 % |
| Cameras | one system | 40 contributors | 3 contributors |

**Decision line:** we chose Look Around because it is recent, uniform and always 360°. The price is weaker footpath coverage.

**Right, the figure:** the same spot at Alte Brücke, one Look Around panorama and two Mapillary images.

![Same spot, two sources](slide1_same_spot.png)

**Optional second figure**, if the coverage numbers should be a map instead of a table:

![Coverage maps](slide1_coverage_maps.png)

**Small print:** Covered = an image within 15 m of the street. Imagery © Apple (Look Around), accessed via streetlevel · © Mapillary contributors, CC BY-SA 4.0 · Streets © OpenStreetMap contributors.

---

## Slide 2 — From image to visual score: method and first results

**Goal:** the key moment, a real score from real images.

**The formula, large:** `V = 0.45·G + 0.20·S + 0.20·W + 0.15·(1 − C)`

- G = greenery, S = open sky, W = water, C = vehicles. Each comes from the share of pixels in the image.
- V runs from 0 to 1. It is our visual part of the scenic score S in the routing formula. (That S is not the sky term here.)

**How it works:** panorama → 4 side views → SegFormer-B2 labels every pixel → average of the 4 views → V

**Large figure:** forest, river and old town, with what the model sees below each photo. It already shows V, so the small table can be dropped if space is tight.

![Three places and their masks](slide2_three_places.png)

**Alternative figure**, to explain the formula step by step on one panorama:

![How one score is built](slide2_score_breakdown.png)

**Small table:**

| Place | Greenery G | Visual score V |
|---|---|---|
| Forest road | 0.78 | 0.54 |
| Neckar bank | 0.20 | 0.46 |
| Altstadt (Kornmarkt) | 0.17 | 0.39 |

**What works:** trees, sky, buildings and cars are recognised well by eye, with no training on Heidelberg.

**Optional:** map of the first scores.

![Score map](slide2_score_map.png)

**Small print:** 36 panoramas, 144 views, V from 0.15 to 0.54 · 1.7 s per view on a laptop CPU · Imagery © Apple (Look Around), accessed via streetlevel.

---

## Slide 3 — Limitations and next steps

**Limitations:**

- **Car-only images.** Look Around covers 32 % of footpaths here, but our main travel mode is walking. Philosophenweg has no images, and Alte Brücke is only seen from the road below.
- **V does not see beauty as such.** It misses architecture and views. None of the 4 riverside places we checked scored above the median, because the river fills only about 1 % of the image.
- **Distant forest is not counted as greenery.** The model labels the wooded hills across the river as "mountain", so river views score lower than they look.
- **The weights are our own choice.** With other weights, only 1 or 2 of the top 5 places stay the same.
- **Unofficial access.** Apple has no public API for this, so access can break, and we do not share the raw images.

**Next steps:**

1. Attach V to the edges of the walking network (nearest edge within 30 m) and store how many images support it.
2. Agree on a rule for edges without images: leave them empty, rely on the satellite indicators, or fill gaps with Mapillary panoramas.
3. Extend from the old town to the whole city, with one panorama every 25–50 m of street.
4. Replace the placeholder scenic score in the routing, together with the satellite indicators.
5. Check V against ratings from real people and adjust the weights.

**Figure:** the gap in the pedestrian old town.

![Footpaths without Look Around images](slide3_footpath_gap.png)

Alte Brücke is drawn as a road here, because OpenStreetMap classes it as one. It has no images from the bridge itself.

---

## Backup (only if asked)

**Mapillary covers more. Why not use it?**
Most of it is single photos from different cameras and years (median year 2019). At the same three places it gave lower scores than Look Around, by 0.09 to 0.18, so the two cannot be mixed without calibration. Its panoramas do cover more footpaths than Look Around (60 % against 32 %), which makes them a good candidate for filling gaps.

**If the main mode is walking, why use car images?**
On roads they are a fair view of what a pedestrian sees. Pedestrian-only streets are the real gap, and closing it is next step 2.

**How long would the whole city take?**
About 7 s per panorama on the laptop, so 10,000 panoramas take roughly 19 hours. This is an estimate; we have not run it.

**Do not quote the kilometre labels on `cmp_02_network_coverage.png`.** They count two-way streets twice. The percentages are fine.

The slide images are in this folder. The analysis figures are in `street_level/outputs/figures/`.
