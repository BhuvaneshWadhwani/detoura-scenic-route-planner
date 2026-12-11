"""Sentinel-2 NDVI: vegetation around each edge.

NDVI = (NIR - Red) / (NIR + Red) = (B08 - B04) / (B08 + B04)
Range -1..1: water < 0, built-up ~0-0.2, grass ~0.3-0.6, dense forest > 0.6.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

import config

# Since processing baseline 04.00 (2022, product names with N0400 and higher), L2A pixel values
# carry a +1000 offset: reflectance = (DN - 1000) / 10000. Must be removed before computing NDVI.
BOA_OFFSET = 1000


def find_band(band):
    """Path of the 10 m .jp2 file for a band ('B04' or 'B08'), or None."""
    files = sorted(config.SENTINEL2.rglob(f"*{band}*10m*.jp2"))
    return files[0] if files else None


def build_ndvi_raster():
    """Compute NDVI over the study area from B04 + B08. Output: config.NDVI_TIF.
    Stays in the scene's own CRS (UTM 32N, EPSG:32632), which is < 1 m from config.CRS_METRIC."""
    red_path, nir_path = find_band("B04"), find_band("B08")
    if red_path is None or nir_path is None:
        print("[skip] NDVI: B04 and/or B08 missing in", config.SENTINEL2)
        return
    config.PROCESSED.mkdir(parents=True, exist_ok=True)

    with rasterio.open(red_path) as red_src, rasterio.open(nir_path) as nir_src:
        # only read the window that covers Heidelberg, not the whole 110 km tile
        bounds = transform_bounds(config.CRS_WGS84, red_src.crs, *config.BBOX)
        window = from_bounds(*bounds, transform=red_src.transform).round_offsets().round_lengths()
        red = red_src.read(1, window=window).astype("float32")
        nir = nir_src.read(1, window=window).astype("float32")
        profile = red_src.profile
        transform = red_src.window_transform(window)

    nodata = (red == 0) | (nir == 0)                    # 0 = no data in Sentinel-2
    red = np.clip(red - BOA_OFFSET, 0, None)            # remove offset (see BOA_OFFSET)
    nir = np.clip(nir - BOA_OFFSET, 0, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nir - red) / (nir + red)
    ndvi[nodata | ((nir + red) == 0)] = np.nan

    profile.update(driver="GTiff", dtype="float32", count=1, nodata=np.nan,
                   width=ndvi.shape[1], height=ndvi.shape[0], transform=transform)
    with rasterio.open(config.NDVI_TIF, "w", **profile) as dst:
        dst.write(ndvi, 1)
    print(f"[ok]   NDVI prepared: mean {np.nanmean(ndvi):.2f} -> {config.NDVI_TIF}")


def compute(buffers: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return edge_id + ndvi_mean (mean NDVI inside each edge buffer)."""
    # TODO (needs Part 1 edges): rasterstats.zonal_stats(buffers, config.NDVI_TIF, stats="mean")
    raise NotImplementedError
