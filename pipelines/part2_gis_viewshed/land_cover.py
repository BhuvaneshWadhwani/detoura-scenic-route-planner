"""Urban Atlas land cover: share of green / forest / water / built-up around each edge."""
import geopandas as gpd
import pandas as pd
from shapely.geometry import box

import config

# Column names in the Urban Atlas 2021 file
CODE_COL = "code_2021"
CLASS_COL = "class_2021"

# Urban Atlas 2021 class codes grouped into scenic categories (checked against the Heidelberg file).
# All other classes (sports areas, roads, ...) are not counted in any group.
CLASS_GROUPS = {
    "green_share": ["14110", "14120", "14130",      # green urban areas: public / private / unknown access
                    "21000", "23000"],              # open countryside: arable land, pastures
    "forest_share": ["31000"],                      # forests
    "water_share": ["50000"],                       # water
    "built_share": ["11100", "11210", "11220", "11230", "11240", "12100"],
}


def find_file():
    """Path of the Urban Atlas FlatGeobuf file in config.URBAN_ATLAS, or None."""
    files = sorted(config.URBAN_ATLAS.rglob("*.fgb"))
    return files[0] if files else None


def load_urban_atlas() -> gpd.GeoDataFrame:
    """Read Urban Atlas polygons, cut at the study area border, in config.CRS_METRIC."""
    study_area = gpd.GeoSeries([box(*config.BBOX)], crs=config.CRS_WGS84)
    gdf = gpd.read_file(find_file(), bbox=study_area)         # only polygons touching the study area
    return gpd.clip(gdf.to_crs(config.CRS_METRIC), study_area.to_crs(config.CRS_METRIC))


def prepare_urban_atlas():
    """Clip Urban Atlas to Heidelberg and save it. Output: config.URBAN_ATLAS_CLIPPED."""
    if find_file() is None:
        print("[skip] Urban Atlas: no .fgb in", config.URBAN_ATLAS)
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
