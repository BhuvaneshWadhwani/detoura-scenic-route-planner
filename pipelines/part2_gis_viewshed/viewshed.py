"""Viewshed analysis on the prepared DEM: which places can be seen from a viewpoint.

Uses the `gdal_viewshed` command-line tool (installed in the Docker image).
"""
import subprocess

import geopandas as gpd
import pandas as pd

import config


def run_viewshed(x, y, name, observer_height_m=2.0, max_distance_m=15000):
    """Compute what is visible from one observer point.

    x, y: observer position in config.CRS_METRIC (UTM metres).
    Output raster: config.VIEWSHED_DIR / f"{name}.tif", 255 = visible, 0 = hidden.
    Note: the Copernicus DEM is a surface model (includes treetops and buildings, averaged to 30 m).
    In forest the observer stands at canopy level, so places with trees all around (such as the
    Koenigstuhl summit) see almost nothing. Open viewpoints and forest edges work well."""
    config.VIEWSHED_DIR.mkdir(parents=True, exist_ok=True)
    out = config.VIEWSHED_DIR / f"{name}.tif"
    subprocess.run(
        ["gdal_viewshed", "-q",
         "-ox", str(x), "-oy", str(y),
         "-oz", str(observer_height_m),   # eye height above ground
         "-md", str(max_distance_m),      # how far to look
         str(config.DEM_UTM), str(out)],
        check=True,
    )
    return out


def candidate_viewpoints(edges: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Pick observer points to test, e.g. high points along edges or sampled every N metres."""
    # TODO (needs Part 1 edges): sample points along edges, keep the highest ones (from the DEM)
    raise NotImplementedError


def compute(edges: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return edge_id + viewpoint_score (e.g. visible area from the edge's best viewpoint)."""
    # TODO (needs Part 1 edges): run_viewshed for each viewpoint, measure visible area,
    #       assign the score to the nearest edge
    raise NotImplementedError
