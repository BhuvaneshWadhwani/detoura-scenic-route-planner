# Part 2: GIS & viewshed (my working guide)

**Branch:** `satellite-analysis` · **Folder:** `pipelines/part2_gis_viewshed/` · **DB table:** `edge_gis`

**What Part 2 answers:** *"What can we see geographically along each road?"*
For every road segment from Part 1, Part 2 computes:
- how green, forested, watery or built-up its surroundings are (Urban Atlas)
- how much vegetation there is (Sentinel-2 NDVI)
- its elevation and climb (Copernicus DEM)
- whether it has good views (viewshed)

These numbers go into the `edge_gis` table. Later they're combined with Parts 1 and 3 into the scenic score.

**Current phase: testing the datasets.** The goal is to prove each dataset downloads, opens, covers Heidelberg and looks plausible.
The per-road calculations (step 3 below) come later, once Part 1 has produced roads.

---

## 1. Starting again next time (checklist)

1. **Start Docker Desktop.** Wait until it says "Engine running".
2. **Open a terminal at the repo root** (the folder with `docker-compose.yml`).
   In VS Code: *Terminal → New Terminal* opens there.
3. **Make sure you're on your branch:**
   ```powershell
   git checkout satellite-analysis
   git pull                     # get your latest pushed work
   git pull origin main         # get the latest shared setup (sometimes)
   ```
4. **Then do one of these:**

| I want to… | Command |
|---|---|
| Get data + prepare all datasets (the pipeline) | `docker compose run --rm --no-deps part2_gis_viewshed python run.py prepare` |
| Look at the data in the notebook | see [section 4](#4-the-exploration-notebook) |
| Only check which data is downloaded / missing | `docker compose run --rm --no-deps part2_gis_viewshed python download_data.py` |
| Run the full pipeline incl. writing to the DB (later) | `docker compose run --rm part2_gis_viewshed python run.py` |
| Rebuild after changing `requirements.txt` / `Dockerfile` | `docker compose build part2_gis_viewshed` |

What the parts of the command mean:
- `docker compose run`: start a fresh container from the Part 2 image and run one command in it.
- `--rm`: delete the container afterwards. The outputs are kept, because they're written to `data/`.
- `--no-deps`: don't start the database. Steps 1–2 don't need it.
- `part2_gis_viewshed`: which service from `docker-compose.yml` to use (your image).
- `python run.py prepare`: the command to run inside it.

Your code folder is mounted into the container. **After editing a `.py` file, just run the command again; no rebuild needed.**
Rebuild only when `requirements.txt` or `Dockerfile` change.

---

## 2. Files in my folder (in pipeline order)

| File | Role | Status |
|---|---|---|
| `config.py` | **All settings in one place:** study area, CRS, resolutions, data URLs, every file path | done |
| `run.py` | **Entry point:** runs the steps below in order | done |
| `download_data.py` | Step 1: download the DEM, check the manual downloads | done |
| `elevation.py` | Step 2: `prepare_dem()` · Step 3: `compute()` elevation per road | prepare done, compute TODO |
| `ndvi.py` | Step 2: `build_ndvi_raster()` · Step 3: `compute()` NDVI per road | prepare done, compute TODO |
| `land_cover.py` | Step 2: `prepare_urban_atlas()` · Step 3: `compute()` land-cover shares per road | prepare done, compute TODO |
| `viewshed.py` | `run_viewshed()` for one viewpoint · Step 3: viewpoints + `compute()` | run_viewshed done, rest TODO |
| `edges.py` | Step 3: load Part 1's roads · Step 4: save to `edge_gis` | loading tested with two temporary roads, saving untested |
| `explore_datasets.ipynb` | **Exploration only**, not part of the app pipeline | done |
| `requirements.txt`, `Dockerfile` | What gets installed in the Part 2 container | done |
| `readme_steps.md` | This guide | |

Shared files outside my folder that matter to me:
- `docker-compose.yml`, section `part2_gis_viewshed`: how my container is started (data mount, Jupyter port).
- `db/init/01_schema.sql`, table `edge_gis`: the columns my results go into.

---

## 3. The pipeline, step by step

`run.py` runs everything in this order:

```
step 1  download_data.main()          raw data present?
step 2  elevation.prepare_dem()       raw DEM        -> dem_heidelberg_utm.tif
        ndvi.build_ndvi_raster()      B04 + B08      -> ndvi_heidelberg.tif
        land_cover.prepare_urban_atlas()  city .fgb  -> urban_atlas_heidelberg.gpkg
------- `python run.py prepare` stops here -------
step 3  edges.load_edges()            roads from Part 1 (DB table `edges`)
        edges.edge_buffers()          50 m buffer around each road
        land_cover.compute()          -> green/forest/water/built shares     (TODO)
        ndvi.compute()                -> ndvi_mean                            (TODO)
        elevation.compute()           -> elevation_mean, elevation_gain       (TODO)
        viewshed.compute()            -> viewpoint_score                      (TODO)
step 4  edges.save_indicators()       -> DB table `edge_gis`
```

### Where data lives

`./data` in the repo appears as `/data` inside the container. Git ignores it, so data is never committed.

```
data/raw/part2/                       INPUTS (downloaded)
├── dem/copdem_n49_e008.tif           automatic (step 1)
├── urban_atlas/<anything>/*.fgb      manual, see section 5
├── sentinel2/*_B04_10m.jp2, *_B08_10m.jp2   manual, see section 5
└── pilot_osm.json                   automatic, only for the notebook's pilot study (OpenStreetMap)

data/processed/part2/                 OUTPUTS (created by step 2 / notebook)
├── dem_heidelberg_utm.tif
├── ndvi_heidelberg.tif
├── urban_atlas_heidelberg.gpkg
└── viewsheds/*.tif                   from the notebook's viewshed test
```

Everything in `processed/` can be deleted and recreated by running step 2 again.

### Step 1: get data (`download_data.py`)
- **DEM:** downloads `config.DEM_URL` to `config.DEM_TIF`. It downloads to a `.part` file first and renames it at the end, so a broken download never looks finished. If the file already exists it skips the download.
- **Urban Atlas / Sentinel-2:** these need a login, so the script only *checks* the folders and prints `[ok]` or `[todo] … download from <link>`.
- It reminds you to record the Sentinel-2 product name in `config.SENTINEL2_PRODUCT` (for reproducibility).

### Step 2a: prepare the DEM (`elevation.prepare_dem`)
The raw tile is 1°×1° (about 110 × 70 km) in degrees, which is useless for distances.
This step runs `gdalwarp` with:
- `-t_srs EPSG:25832`: reproject to UTM 32N, so pixels are in metres.
- `-te <BBOX> -te_srs EPSG:4326`: cut to the Heidelberg study area.
- `-tr 30 30 -r bilinear`: 30 m pixels with smooth resampling.

Result: a raster of 436 × 295 pixels, elevation 96–587 m (tested ✅).

### Step 2b: prepare NDVI (`ndvi.build_ndvi_raster`)
- Finds the `B04` (red) and `B08` (near infrared) 10 m `.jp2` files.
- Reads **only the window covering Heidelberg**, not the whole 110 km tile.
- Computes NDVI = (B08 − B04) / (B08 + B04).
  - Healthy vegetation reflects a lot of NIR and absorbs red, so it's high (forest > 0.6).
  - Built-up areas are around 0–0.2, and water is below 0.
- Before that it subtracts **1000 from the pixel values**. Scenes processed since 2022 (product names with `N0400` or higher) carry this offset. Without removing it, NDVI comes out too low.
- Saves a float GeoTIFF. It stays in the scene's own CRS (EPSG:32632), which differs from EPSG:25832 by less than 1 m.
- Tested ✅ with the real scene from 13 Aug 2026 (`config.SENTINEL2_PRODUCT`):

  | Place | NDVI |
  |---|---|
  | Odenwald near Königstuhl | 0.91 |
  | Philosophenweg forest | 0.83 |
  | Old town | 0.23 |
  | Bismarckplatz | 0.22 |
  | Neckar | −0.10 to −0.31 |
  | Rhine-plain fields (harvested in August) | 0.19 |

  Mean over the study area: 0.56. Half the pixels have dense vegetation (> 0.6).

### Step 2c: prepare Urban Atlas (`land_cover.prepare_urban_atlas`)
- Finds the `.fgb` file (FlatGeobuf, Urban Atlas **2021**, columns `code_2021` and `class_2021`).
- Reads only polygons inside the study area. `bbox=` is reprojected automatically from lon/lat to the file's CRS (EPSG:3035).
- Converts to EPSG:25832, cuts polygons at the study area border and saves the result.
- `CLASS_GROUPS` at the top of `land_cover.py` says which Urban Atlas codes count as green / forest / water / built-up. In 2021, green urban areas are split into `14110` / `14120` / `14130` (public / private / unknown access). 2018 used a single `14100`.
- **Decision:** open countryside counts as scenic, so arable land (`21000`) and pastures (`23000`) are part of `green_share`, together with parks.
- Tested ✅ with the real file (1772 polygons), cross-checked against NDVI:

  | Group | Area | Mean NDVI |
  |---|---|---|
  | Forest | 46.89 km² | 0.86 |
  | Green (total) | 24.31 km² | 0.35 |
  | – parks | 1.31 km² | 0.62 |
  | – pastures | 7.44 km² | 0.43 |
  | – arable land | 15.56 km² | 0.29 |
  | Built-up | 25.47 km² | 0.40 |
  | Water | 2.24 km² | 0.16 |

- **Coverage gap:** the file covers 108 of 116 km². The north-west and south-west corners of the study area lie outside the Heidelberg urban area and have no land cover.
- **Low NDVI on arable land** is probably because many fields are already harvested in mid-August. `ndvi_mean` will therefore rate farmland roads lower than `green_share` does.
- **Not in any group:** sports areas (3.0 km²), roads, railways and a few small classes.

### Viewshed (`viewshed.run_viewshed`)
- Runs `gdal_viewshed` on the prepared DEM for one observer point (x/y in UTM metres).
  - Observer 2 m above ground.
  - Looks up to 15 km.
- Output raster: 255 = visible, 0 = hidden.
- Tested: from the open Philosophenweg it sees the old town, as expected ✅. From the Königstuhl summit, with trees all around, it sees almost nothing (0.1%) ⚠️. From the official viewpoint 250 m away it sees 46%, but not the old town.
- **Limitation (for the report):** the Copernicus DEM is a *surface* model. It includes treetops and buildings, averaged to 30 m pixels. In forest, the observer stands at canopy level and the trees around them block the view, so places with trees all around are underestimated. Viewpoints at the edge of a forest work well (see the pilot study in the notebook, section 6).

### Steps 3–4: per-road values (later, needs Part 1)
- `edges.load_edges()` reads Part 1's `edges` table (`id` becomes `edge_id`) and converts it to metres. `edge_buffers()` puts a 50 m buffer around each road.
- Each module's `compute()` will return one row per road (`edge_id` + its columns). The TODO comments in each file say how.
- `run.py` merges them on `edge_id`, and `edges.save_indicators()` writes them to `edge_gis`.
  The column names must match `db/init/01_schema.sql`.

---

## 4. The exploration notebook

`explore_datasets.ipynb` is for **looking at** the data. The app never runs it.
It calls the same pipeline functions, so what you see is what the pipeline produces.

**Start it**

1. Run this at the repo root:
   ```powershell
   docker compose run --rm --no-deps --service-ports part2_gis_viewshed jupyter lab --ip=0.0.0.0 --allow-root --no-browser --IdentityProvider.token=
   ```
2. Open **http://localhost:8888** in your browser, then double-click `explore_datasets.ipynb`.
3. Run everything with *Run → Run All Cells*.

**Don't press Run in VS Code with your normal Windows Python.** It has no GDAL tools, and `/data` would mean `C:\data` instead of the repo's `data` folder. The first cell stops with "Wrong kernel" if that happens. Just looking at the saved results in VS Code is fine.

**Stop it:** press `Ctrl + C` in the terminal (twice if asked).

`--service-ports` opens port 8888. The empty token means no password; the port is only reachable from your own computer.

**What each section shows**

| Section | Shows | Works now? |
|---|---|---|
| 1 Data status | which datasets are downloaded / missing | ✅ |
| 2 Elevation | the downloaded tile, a height map of Heidelberg, a 3D view, a cut through the valley | ✅ |
| 3 Viewshed | what is visible from Philosophenweg and Königstuhl | ✅ |
| 4 Land cover | all original classes, map and area of our groups | ✅ |
| 5 Vegetation | NDVI map, and a check that NDVI and land cover agree | ✅ |
| 6 Zoom in | the datasets up close around the old town, and a scoring test on three real streets, and a pilot study of all roads there with a scorecard | ✅ |
| 7 What this means | what each road will get, and the limits of each dataset | ✅ |
| 8 Summary figure | one picture of everything, for the project update | ✅ |
| 9 My own notes | write down your findings | |
| 10 Summary | what we found, limitations with possible solutions, next steps | ✅ |

The figures are also saved as PNGs for slides in `data/processed/part2/figures/`.

On a computer without the manual downloads, the land cover and vegetation sections print "not downloaded yet" or stay empty.

Notebook outputs (images) make git diffs big. Before committing, use *Edit → Clear Outputs of All Cells*.

---

## 5. Manual downloads (one time)

### Urban Atlas 2021
1. Go to https://browser.dataspace.copernicus.eu and log in (same account as Sentinel-2).
2. In **Search**, look for `CLMS_UA_LCU_S2021_V025ha_DE522L1_HEIDELBERG_03035_V01_R01_20260831` and download it (about 15 MB).
3. Unzip it into `data\raw\part2\urban_atlas\`. Subfolders are fine.
4. Check: run `python download_data.py` (command in section 1). It should show `[ok] Urban Atlas`.

### Sentinel-2 L2A
1. Go to https://browser.dataspace.copernicus.eu and log in. A free account is enough.
2. Zoom to Heidelberg and open **Search**:
   - Data source: *Sentinel-2 → MSI → L2A*
   - Time range: a summer month (June–August)
   - Cloud cover: max 10%
3. Pick a scene that covers Heidelberg with no clouds over the city, then click **Download**. It's a zip of about 1 GB.
4. In the zip, go to `GRANULE\<name>\IMG_DATA\R10m\`. Copy **only** the files ending in `_B04_10m.jp2` and `_B08_10m.jp2` into `data\raw\part2\sentinel2\`.
5. Copy the product name (the zip name without `.zip`, starting with `S2A_MSIL2A_…` or `S2B_MSIL2A_…`) into `SENTINEL2_PRODUCT` in `config.py`.
6. Check: run `python download_data.py`. It should show `[ok]` for both bands.

---

## 6. Today's test checklist

- [x] DEM downloads and prepares (96–587 m)
- [x] Viewshed runs: good from open viewpoints, almost blind where trees stand all around (see section 3)
- [x] Urban Atlas 2021 downloaded → notebook section 4: classes look right, green codes corrected
- [x] Sentinel-2 downloaded → notebook section 5: forest 0.83–0.91, town ~0.22, river negative
- [ ] Notes written in notebook section 9

---

## 7. Changing things

| Change | Where | Then |
|---|---|---|
| Study area, buffer size, resolution, paths | `config.py` | rerun |
| Which Urban Atlas codes count as green etc. | `CLASS_GROUPS` in `land_cover.py` | rerun |
| New Python package | `requirements.txt` | `docker compose build part2_gis_viewshed` |
| New / renamed output column | `edge_gis` in `db/init/01_schema.sql` | `docker compose down -v` (resets the DB) |

## 8. If something fails

| Message | Meaning / fix |
|---|---|
| `Cannot connect to the Docker daemon` / `dockerDesktopLinuxEngine` | Docker Desktop isn't running |
| `[skip] …` / `[todo] …` | a dataset isn't downloaded or not in the right folder (see section 5) |
| `ModuleNotFoundError` | package missing: add it to `requirements.txt`, then rebuild |
| `port is already allocated` (Jupyter) | a notebook server is still running: stop it, or run `docker ps` and then `docker stop <id>` |
| Notebook can't find files | run the command from the **repo root**, not from inside the part2 folder |
