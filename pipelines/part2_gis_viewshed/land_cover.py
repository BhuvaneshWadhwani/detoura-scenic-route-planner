"""Urban Atlas land cover: share of green / forest / water / built-up around each edge."""
import geopandas as gpd
import pandas as pd
import pyogrio
from shapely.geometry import box

import config

# Urban Atlas class codes grouped into scenic categories.
# TODO: confirm these codes against the real file (the notebook prints all codes present).
CLASS_GROUPS = {
    "green_share": ["14100"],                       # green urban areas
    "forest_share": ["31000"],                      # forests
    "water_share": ["50000"],                       # water
    "built_share": ["11100", "11210", "11220", "11230", "11240", "12100"],
}


def find_file():
    """Path of the Urban Atlas GeoPackage in config.URBAN_ATLAS, or None."""
    files = sorted(config.URBAN_ATLAS.rglob("*.gpkg"))
    return files[0] if files else None


def code_column(gdf):
    """Name of the land-use code column (e.g. 'code_2018')."""
    return next(c for c in gdf.columns if c.lower().startswith("code"))


def load_urban_atlas() -> gpd.GeoDataFrame:
    """Read Urban Atlas polygons inside the study area, in config.CRS_METRIC."""
    path = find_file()
    # the file also contains a 'Boundary' layer (city outline); we want the land-use layer
    layer = next(name for name, _ in pyogrio.list_layers(path) if "boundary" not in name.lower())
    study_area = gpd.GeoSeries([box(*config.BBOX)], crs=config.CRS_WGS84)
    gdf = gpd.read_file(path, layer=layer, bbox=study_area)   # bbox is reprojected automatically
    return gdf.to_crs(config.CRS_METRIC)


def prepare_urban_atlas():
    """Clip Urban Atlas to Heidelberg and save it. Output: config.URBAN_ATLAS_CLIPPED."""
    if find_file() is None:
        print("[skip] Urban Atlas: no .gpkg in", config.URBAN_ATLAS)
        return
    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    gdf = load_urban_atlas()
    gdf.to_file(config.URBAN_ATLAS_CLIPPED)
    print(f"[ok]   Urban Atlas prepared: {len(gdf)} polygons -> {config.URBAN_ATLAS_CLIPPED}")


def compute(buffers: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return edge_id + area share per category in CLASS_GROUPS."""
    # TODO (needs Part 1 edges): overlay buffers with config.URBAN_ATLAS_CLIPPED,
    #       sum area per class group, divide by buffer area
    raise NotImplementedError
