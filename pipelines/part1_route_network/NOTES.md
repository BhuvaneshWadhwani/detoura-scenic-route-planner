# Part 1 – Route network: working notes (temporary, delete before final submission)

Owner: Nastia · Branch: `route-optimisation` · Folder: `pipelines/part1_route_network/`

Purpose of this file: a chronological log of what we did in Part 1, why we chose it, what we verified for
Heidelberg, and what changes when we scale up. Kept for Q&A in presentations.

---

## 1. What Part 1 does

Turns OpenStreetMap data for Heidelberg into routable graphs (walk / bike / drive) and, later, computes routes
on them with a weighted Dijkstra that trades travel time against scenic quality.

- **Input:** OpenStreetMap road and path network (downloaded via OSMnx from the Overpass API).
- **Output:** `edges` table in PostGIS (one row per edge: nodes `u`/`v`, mode, length, travel time, geometry),
  later a routing function / backend endpoint.
- **Depends on:** scenic scores per edge from Part 2 (`edge_gis`) and Part 3 (`edge_imagery`).
- **Others depend on Part 1:** both other tables reference `edges(id)`, so Part 1 must be loaded first.

---

## 2. Chronological log

### 2026-12-11 — Step 1: environment

- Cloned the team repo **outside OneDrive** (`C:\Users\Lenovo\projects\...`).
  *Why:* OneDrive locked `backend/app` during `git checkout`; it also syncs large data files and locks files
  that Docker and Git need.
- Branch `route-optimisation`, merged latest `main` (fast-forward).
- `docker compose up --build`: PostGIS + FastAPI + React/MapLibre run. `part1_route_network` placeholder
  connects to the DB (`ok`).
- Local exploration env: conda env `detoura` (Python 3.12, OSMnx 2.2.0, ipykernel, matplotlib, conda-forge).
  *Gotcha (Windows):* the Jupyter kernel crashed on the first matplotlib plot when VS Code was started normally.
  The same code worked in an activated terminal. Fix: start VS Code from the activated env
  (`conda activate detoura` → `code .`) so the env's DLL folder is on PATH.

### 2026-12-11 — Step 2: first look at the data (`explore.ipynb`)

- Walking network within 800 m of Marktplatz (49.4120, 8.7100): **1,177 nodes, 2,996 edges**, downloaded in ~10 s.
- Structure (OSMnx returns a `MultiDiGraph`):
  - edge id = (`u`, `v`, `key`); `key` separates parallel edges between the same two nodes;
  - walking edges exist **in both directions** (e.g. Alte Brücke 36450847→36450860 and back, `reversed=True`),
    which is why there are ~2.5× more edges than nodes;
  - OSMnx **simplifies** the graph (nodes only at intersections / dead ends), so one edge can merge several OSM
    ways → list values in `osmid` / `highway` (e.g. `[footway, steps]`). These must be flattened before writing
    to PostGIS.
- Columns we keep: `u, v, key, osmid, highway, name, length (m), geometry (EPSG:4326)`; for driving also
  `maxspeed, oneway`; `bridge, tunnel` are potentially useful for scenery.
- `highway` mix is dominated by `footway`, `pedestrian`, `path`, `track` and many `steps` (400+ edges contain
  steps) → Heidelberg's hillside matters: steps/slopes slow walking, and steps must not appear in the bike network.

### 2026-12-11 — Step 2b: walk vs. bike vs. drive (same area, 800 m around Marktplatz)

Saved to `summary_modes.csv`:

| Mode | Nodes | Edges | Total edge length (km)* | Edges containing steps |
|---|---|---|---|---|
| walk | 1,177 | 2,996 | 116.4 | 436 |
| bike | 657 | 1,403 | 71.2 | 0 |
| drive | 87 | 167 | 21.8 | 0 |

\* Sum over directed edges: a two-way street is counted twice, so the physical network is shorter
(walk ≈ half, since every walking edge exists in both directions).

- The bike network contains **no steps** → OSMnx's `bike` filter already excludes them. ✅
- The drive network is **~18× smaller** (edges) than the walking network in the old town: most of the Altstadt,
  the river banks and the hillside paths are not drivable.
- **Overpass reliability:** walk and bike downloaded in seconds, but `drive` hung for minutes on the main server;
  two mirrors (`overpass.kumi.systems`, now `overpass.private.coffee`) returned a server-side database error.
  A retry on `overpass-api.de` worked after ~1.5 min. → Public Overpass is not reliable enough for reproducible
  data; for the final dataset use a downloaded OSM extract (e.g. Geofabrik) or at least save GraphML snapshots.

**Decision (proposed, to confirm with the team; matches the teachers' advice to focus on 1–2 modes):**
**walk** = primary mode, **bike** = second mode, **drive** = possible extension. Reasons:
1. scenery is experienced at walking/cycling speed, not while driving;
2. the scenic parts of Heidelberg (Altstadt, Neckar banks, Philosophenweg, castle paths) are largely car-free
   (see the 18× difference above);
3. OSMnx/NetworkX do not model turn restrictions or traffic, so car routes would be the least realistic;
4. fewer modes → fewer duplicated edges for Parts 2 and 3 to score.

### 2026-12-11 — Step 3: study area = whole Heidelberg

- Team decision: work with the **whole city** (administrative boundary from OSM via
  `ox.geocoder.geocode_to_gdf("Heidelberg, Germany")`), **108.7 km²**.
- Saved for all parts as `data/raw/aoi_heidelberg.geojson`.
- Walking network of the whole city: **20,292 nodes, 54,400 edges**, download took **355 s** from Overpass.
  Visible: the Neckar, the dense Altstadt/Bergheim grid, and a dense network of forest paths on the eastern
  Odenwald slopes (likely the most scenic candidates).
- Snapshot saved as `data/raw/heidelberg_walk.graphml` → reload with `ox.io.load_graphml(...)` in seconds instead
  of 6 min from Overpass.
- Note for Part 3: a panorama every 50 m across 109 km² is a very large number of images → consider a coarser
  spacing or starting with the centre.

### 2026-12-11 — Step 4: baseline fastest route

- Walking speed 5 km/h on every edge (`speed_kph`), `ox.routing.add_edge_travel_times` → `travel_time` in s
  (check: 10.12 m → 7.29 s ✓).
- Hauptbahnhof (49.4037, 8.6757) → Castle (49.4106, 8.7153), points snapped with `ox.distance.nearest_nodes`.
- Dijkstra (`nx.shortest_path`, weight `travel_time`): **3,338 m, 40.1 min**, runtime **25 ms** on the whole-city graph.
- Saved: `results/route_fastest_hbf_castle.png`, `results/route_metrics.csv`.

**Why the fastest route is the baseline (Q&A):** weighted Dijkstra *is* our method; the fastest route is its
special case λ = 0, so there are not two different algorithms. The baseline is what a conventional navigation app
returns, which lets us quantify the trade-off ("+X min for +Y scenic"). A "balanced" route depends on our own
λ and scoring, so it cannot be a neutral reference. Literature on scenic/"beautiful" routing compares against the
shortest/fastest path in the same way (e.g. Quercia et al., "The Shortest Path to Happiness", 2014).

### 2026-12-11 — Step 5: weighted Dijkstra with a placeholder scenic score

- **Placeholder S** (clearly not the final method): derived from OSM `highway` type, e.g. path/track 0.8,
  footway 0.7, pedestrian/steps 0.6, residential/service 0.4, tertiary 0.2, primary/secondary 0.1; merged edges
  get the mean. Distribution over 54,400 edges: mean 0.59, median 0.7, max 0.8.
- Edge cost `travel_time · (1 + λ·(1 − S))`, λ ∈ {0, 0.5, 1, 2, 5}; route scenic score = **length-weighted mean** of S
  (so a route does not score higher just because it has more edges).
- Results (saved to `results/weighted_routes_hbf_castle.csv` / `.png`):

| λ | Length (m) | Time (min) | Extra time | Scenic (mean) |
|---|---|---|---|---|
| 0 | 3,338 | 40.1 | 0 | 0.552 |
| 0.5 | 3,360 | 40.3 | +0.2 | 0.594 |
| 1 | 3,373 | 40.5 | +0.4 | 0.602 |
| 2 | 3,663 | 44.0 | +3.9 (+10%) | 0.687 |
| 5 | 3,993 | 47.9 | +7.8 (+19%) | 0.731 |

- Interpretation: λ controls the trade-off as intended. Small λ gives "almost free" scenic gains
  (+0.05 for 24 s); returns then diminish (λ 2 → 5 doubles the extra time for +0.04). λ = 2 switches to a corridor
  through the Altstadt, λ = 5 to the Neckar riverside. All five routes are mutually non-dominated (Pareto-optimal)
  under the placeholder.
- **Caveats and how we handle them:**
  1. *Placeholder S* — the riverside wins because of footway tags, not because of the river view. We validated the
     **mechanism**, not route quality. → Replace with real scores; agree on the interface: **one `scenic` value
     in [0, 1] per edge**, so only the scoring cell changes.
  2. *Low contrast* (75 % of edges ≥ 0.4) — routes only diverge at large λ. → Normalise the final combined score
     over the city (e.g. percentile ranks) so it uses the full 0–1 range. Team question: who combines Part 2 and
     Part 3 indicators into one S?
  3. *λ depends on the S distribution* — "λ = 2 is balanced" only holds for this placeholder. → Don't fix λ;
     run a λ sweep, drop routes above a detour limit (e.g. +30 % time), then pick fastest / balanced / most scenic
     from the Pareto front (balanced = knee point). λ becomes an internal parameter.

- Slide figure (walk): `results/slide_routes_hbf_castle.png` — λ = 0 / 2 / 5 take three clearly different
  corridors (south through the centre / middle of the Altstadt / Neckar riverside).

### 2026-12-11 — Step 6: bike network for the whole city

- Whole-city bike network: **13,628 nodes, 33,523 edges**, 206 s from Overpass (~60 % of the walking graph: no steps,
  no pedestrian-only zones). Snapshot: `data/raw/heidelberg_bike.graphml`.
- Same route Hauptbahnhof → Castle, constant 15 km/h, same placeholder S and λ values
  (`results/weighted_routes_bike_hbf_castle.csv`, figure `results/slide_routes_bike_hbf_castle.png`):

| λ | Length (m) | Time (min) | Extra time | Scenic (mean) |
|---|---|---|---|---|
| 0 | 3,672 | 14.7 | 0 | 0.323 |
| 0.5 | 3,705 | 14.8 | +0.1 | 0.445 |
| 1 | 3,801 | 15.2 | +0.5 | 0.495 |
| 2 | 3,847 | 15.4 | +0.7 | 0.513 |
| 5 | 4,058 | 16.2 | +1.5 | 0.558 |

- Interpretation: the fastest bike route is longer than the walking one (bikes must avoid the pedestrian Altstadt
  and steps) and less scenic (0.32 vs 0.55: mostly ordinary streets). Scenic gain is cheap for bikes
  (+73 % for +1.5 min) because a detour costs little time at 15 km/h.
- But the bike routes overlap much more than the walking routes (only small local detours; the castle approach is
  shared by all). The bike network offers fewer scenic alternatives in the centre → the **walking figure is the
  main slide figure**, the bike figure is a backup.
- **New caveat:** constant 15 km/h is unrealistic in hilly Heidelberg (the climb to the castle). Slope matters even
  more for cycling than for walking → slope-dependent speeds using the DEM from Part 2 (walking: e.g. Tobler's
  hiking function).
- Drive: not extended to the whole city on purpose; the 800 m comparison (18× smaller network) already supports
  the decision, and another long Overpass download adds nothing for the presentation.

### 2026-12-15 — Follow-up presentation held
- Feedback: "you're moving well". All three branches merged into `main` (2026-12-15). Next update in ~3 weeks.

### 2026-12-27 — Step 7: network in PostGIS (`run.py`), unblocks Parts 2 and 3
- Parts 2 and 3 were blocked: Part 2's `run.py` stops with "Part 1 has to fill the `edges` table first", and Part 3
  needs edges to attach its Green View Index.
- **Schema (`db/init/01_schema.sql`, Part 1 block):**
  - `edges` gained `key`, `osmid`, `highway`, `name`, `NOT NULL` on `mode/u/v/key`, and `UNIQUE (mode, u, v, key)`.
  - New table `nodes (mode, osmid, geom)`, primary key `(mode, osmid)`, spatial index.
  - Applied with `docker compose down -v` + `up -d db` (init scripts only run on an empty database).
- **`run.py`:** for walk (5 km/h) and bike (15 km/h): load the GraphML snapshot from `data/raw` (no Overpass;
  downloads once from `aoi_heidelberg.geojson` only if the snapshot is missing) → `add_edge_travel_times` →
  flatten list attributes (`['footway', 'steps']` → `footway;steps`) → write via staging tables with
  `INSERT … ON CONFLICT (mode, u, v, key) DO UPDATE`.
  *Why upsert:* re-running updates rows in place, so `edges.id` stays stable and Part 2/3 rows referencing it
  (`ON DELETE CASCADE`) are not wiped. Tested on PostGIS: second run with changed speeds kept ids and an
  `edge_imagery` row.
- **Result:** walk 20,292 nodes / 54,400 edges, bike 13,628 nodes / 33,523 edges in the database (matches the
  notebook). Summary: `data/processed/part1_summary.json`.
- Known gap: edges that disappear from a newer OSM snapshot are not deleted yet (would need a cleanup step).

### Next (pending)
- Open PR `route-optimisation` → `main`; tell the team the `edges` table is ready.
- Agree with the team: who combines Part 2 + Part 3 indicators into one `scenic` (0–1 per edge), and whether
  Parts 2/3 score each directed edge or each physical segment (both directions × 2 modes = up to 4 rows per street).
- Week 2: real scenic score + λ sweep with detour limit and Pareto selection + backend `/route` endpoint.
- Week 3: evaluation on many start/end pairs (extra time vs. scenic gain, saved to files); slope-dependent speeds
  (note for Part 2: `elevation_gain` must be direction-dependent — uphill A→B is downhill B→A).

---

## 3. Heidelberg verification checklist (are the tools suitable for our city?)

| Check | Status | Result / note |
|---|---|---|
| OSMnx downloads a Heidelberg walking network | ✅ | 800 m around Marktplatz: 1,177 nodes / 2,996 edges, ~10 s |
| Network contains the paths we care about (river banks, bridges, hillside paths) | ✅ (visually) | Altstadt grid, Neckar banks/bridges and hillside paths visible in the plot |
| Bike network excludes steps | ✅ | 0 of 1,403 bike edges contain steps (walk: 436 of 2,996) |
| Drive network is meaningful in the scenic core | ❌ | Only 87 nodes / 167 edges within 800 m of Marktplatz → drive deprioritised |
| Public Overpass API is reliable enough | ❌ | Drive request hung; two mirrors failed with server errors → use an extract / saved snapshots |
| Full study area downloads in reasonable time / size | ⚠️ | Whole city (108.7 km²): 20,292 nodes / 54,400 edges, but 355 s from Overpass → save snapshots |
| Dijkstra on the full graph is fast enough for interactive use | ✅ | 25 ms per route on the whole-city walking graph; a sweep of 5 λ values is still well under 1 s |
| Points snap to sensible nodes (`nearest_nodes`) | ✅ | Hauptbahnhof and Castle snapped to plausible nodes; route looks realistic |
| Weighted Dijkstra changes routes as λ grows | ✅ | 5 λ values → 3 distinct corridors, +0–7.8 min, scenic 0.55 → 0.73 (placeholder S) |
| OSM completeness for cycling infrastructure | ⏳ | Spot-check known cycle routes (e.g. along the Neckar) |

---

## 4. Decisions and why

| Decision | Why |
|---|---|
| OpenStreetMap as the network source | Open data, covers walking/cycling/driving, attributes we can extend with our own scenic scores. Licence ODbL → attribution needed. |
| OSMnx to build graphs | Downloads OSM and returns routable graphs per mode (`walk`, `bike`, `drive`) directly compatible with NetworkX. |
| Walk + bike, drive only as extension | See Step 2b: scenery matters at low speed, scenic core is car-free (drive network 18× smaller), car routing least realistic with OSMnx, teachers advised 1–2 modes. |
| One graph per travel mode | Modes have different allowed ways (footpaths vs. roads, one-way streets). Separate graphs are simpler and easier to validate. |
| Save a snapshot (GraphML) instead of re-downloading | OSM changes daily; the whole team needs the same network, and results must be reproducible. |
| Travel time: walk ≈ 5 km/h, bike ≈ 15 km/h, drive from OSM `maxspeed` | OSMnx's speed imputation is designed for roads; for constant-speed modes the docs suggest setting speed directly. Slope-dependent walking speed (e.g. Tobler) is a possible extension using Part 2's DEM. |
| Weighted Dijkstra (teacher's suggestion) | Dijkstra already works with weights; our contribution is the weight. Candidate: `cost = travel_time · (1 + λ·(1 − S))`, S ∈ [0,1]. Stays in time units, always ≥ travel time ≥ 0 (Dijkstra needs non-negative weights). λ = 0 → fastest route; larger λ → more scenic. |
| Multiple λ values instead of one route | Gives a range of fastest → most scenic alternatives; Pareto filtering can later remove dominated ones. |

---

## 5. Open questions for the team

- ~~Stable edge ids~~ → done (Step 7): `UNIQUE (mode, u, v, key)` + upsert in `run.py`.
- **Duplicates:** one physical street appears up to 6× (3 modes × 2 directions). Parts 2/3 should score each
  physical segment once (e.g. shared `segment_id`).
- **CRS:** stored in EPSG:4326; metric work (buffers, distances) should use EPSG:25832 (UTM 32N) for Heidelberg.
- ~~Nodes table~~ → done (Step 7).
- ~~Study area~~ → decided: whole Heidelberg (`data/raw/aoi_heidelberg.geojson`).
- **Scenic score interface:** one `scenic` value in [0, 1] per edge; who combines Part 2 + Part 3 indicators,
  and how is it normalised?
- ~~Travel modes~~ → walk (primary) + bike in the database; drive as extension.

---

## 6. Scaling up: what to consider

- **Data acquisition:** OSMnx uses the Overpass API, which has rate limits and timeouts, and in our own test
  (2026-12-11) public servers hung or returned database errors even for an 800 m area. For large areas
  (whole city, region, several cities) download a Geofabrik `.osm.pbf` extract and build the graph locally
  (e.g. via osmium/pyrosm) instead of live queries.
- **Graph size:** edges grow roughly with the area (≈ radius²). Memory and load time matter if the backend keeps
  graphs in memory; load each graph once at startup, not per request.
- **Query cost:** Dijkstra is O(E + V log V) per query; running it for several λ values multiplies the cost.
  Options: A* with a straight-line heuristic (admissible here because cost ≥ travel time ≥ distance / max speed),
  bounding the search area around A and B, caching per-λ edge weights.
- **Speed-up techniques** like contraction hierarchies assume fixed weights; with user-adjustable λ they need
  re-preprocessing per λ, so they only pay off for a small fixed set of λ values.
- **Driving realism:** OSMnx/NetworkX do not model turn restrictions or traffic. If realistic car routing becomes
  important, a dedicated engine (e.g. Valhalla/OSRM) would be needed.
- **Data updates:** a new OSM snapshot changes node/edge ids → scenic scores must be re-matched to edges.
- **Multiple cities:** each region needs its own metric CRS (UTM zone) and its own scenic-score coverage
  (Look Around coverage varies by city).
- **Duplicate scoring work** (both directions, three modes) grows with the area → score physical segments once.
