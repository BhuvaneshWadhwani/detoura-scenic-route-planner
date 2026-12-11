"""Copernicus DEM: prepare the elevation raster, later terrain per edge."""
import subprocess

import geopandas as gpd
import pandas as pd

import config


def prepare_dem():
    """Clip the raw DEM tile to Heidelberg and reproject it to metres (UTM 32N, 30 m pixels).
    Output: config.DEM_UTM. Used by the viewshed and the elevation indicators."""
    if not config.DEM_TIF.exists():
        print("[skip] DEM: raw tile missing, run download_data.py first")
        return
    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    res = str(config.DEM_RESOLUTION_M)
    subprocess.run(
        ["gdalwarp", "-q", "-overwrite",
         "-t_srs", config.CRS_METRIC,                                  # to metres
         "-te", *map(str, config.BBOX), "-te_srs", config.CRS_WGS84,   # clip to study area
         "-tr", res, res, "-r", "bilinear",                            # 30 m pixels, smooth resampling
         str(config.DEM_TIF), str(config.DEM_UTM)],
        check=True,
    )
    print(f"[ok]   DEM prepared: {config.DEM_UTM}")


def compute(edges: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return edge_id + elevation_mean + elevation_gain along each segment."""
    # TODO (needs Part 1 edges): sample config.DEM_UTM at points along each line,
    #       compute mean elevation and total climb
    raise NotImplementedError
