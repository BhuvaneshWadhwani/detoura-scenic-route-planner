# Detoura: a scenic route planner

An interactive scenic route planner that combines GIS and computer vision to recommend routes based on travel time and scenic quality (Heidelberg).

## Structure

| Folder | What |
|---|---|
| `frontend/` | React + Vite + MapLibre map (http://localhost:5173) |
| `backend/` | FastAPI API (http://localhost:8000, docs at `/docs`) |
| `db/init/` | PostGIS schema, applied on the first start of the DB |
| `pipelines/part1_route_network/` | Part 1: OSMnx walk/bike/drive networks → `edges` table |
| `pipelines/part2_gis_viewshed/` | Part 2: Urban Atlas, Sentinel-2 NDVI, DEM viewshed → `edge_gis` table |
| `pipelines/part3_street_imagery/` | Part 3: Look Around + SegFormer → `edge_imagery` table |
| `data/raw`, `data/processed` | Input and output data (not committed to git) |

Each part writes to **its own table**. The backend joins them on `edge_id` to compute the scenic score.

## Quickstart

Requires Docker Desktop.

```bash
cp .env.example .env
docker compose up --build          # db + backend + frontend
```

Run a data pipeline (on demand):

```bash
docker compose run --rm part1_route_network
docker compose run --rm part2_gis_viewshed
docker compose run --rm part3_street_imagery
```

Pipeline code is mounted into the container, so after editing `run.py` you can rerun it without rebuilding. Rebuild (`--build`) only after changing `requirements.txt`.

Reset the database (e.g. after changing `db/init/01_schema.sql`): `docker compose down -v`.

## Workflow

- Each part has its own branch: `part1_route_network`, `part2_gis_viewshed`, `part3_street_imagery`.
- Work mainly in your own `pipelines/<part>/` folder and your own table in `db/init/01_schema.sql`.
- Merge `main` into your branch regularly. When a step works, open a pull request into `main`.
