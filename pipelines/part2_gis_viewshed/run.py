"""Part 2 pipeline: GIS + viewshed indicators for every road segment.

  python run.py prepare   steps 1-2 only (works now, no database needed)
  python run.py           all steps (needs the database and Part 1's edges)

Steps:
  1. get data           download_data.py   DEM download + check manual files
  2. prepare datasets   elevation.py       DEM clipped to Heidelberg, in metres
                        ndvi.py            NDVI raster from Sentinel-2
                        land_cover.py      Urban Atlas clipped to Heidelberg
  3. per-edge values    land_cover / ndvi / elevation / viewshed .compute()   (TODO)
  4. save               edges.py           write to the `edge_gis` table
"""
import sys

import download_data
import elevation
import land_cover
import ndvi
import viewshed


def prepare():
    print("--- step 1: get data")
    download_data.main()
    print("--- step 2: prepare datasets")
    elevation.prepare_dem()
    ndvi.build_ndvi_raster()
    land_cover.prepare_urban_atlas()


def per_edge():
    import edges   # only needed here: connects to the database

    print("--- step 3: per-edge indicators")
    road_edges = edges.load_edges()
    print(f"loaded {len(road_edges)} edges")
    if road_edges.empty:
        print("no edges yet: Part 1 has to fill the `edges` table first")
        return
    buffers = edges.edge_buffers(road_edges)

    results = [
        land_cover.compute(buffers),
        ndvi.compute(buffers),
        elevation.compute(road_edges),
        viewshed.compute(road_edges),
    ]
    indicators = results[0]
    for df in results[1:]:
        indicators = indicators.merge(df, on="edge_id", how="outer")

    print("--- step 4: save")
    edges.save_indicators(indicators)
    print(f"saved indicators for {len(indicators)} edges")


if __name__ == "__main__":
    prepare()
    if "prepare" not in sys.argv[1:]:
        per_edge()
