"""Load road segments from Part 1 (`edges` table) and write results to `edge_gis`."""
import geopandas as gpd
import pandas as pd
from sqlalchemy import create_engine

import config

engine = create_engine(config.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://"))


def load_edges() -> gpd.GeoDataFrame:
    """Read Part 1's road segments (edge_id + geometry), reprojected to the metric CRS."""
    edges = gpd.read_postgis("SELECT id AS edge_id, geom FROM edges", engine,
                             geom_col="geom", crs=config.CRS_WGS84)
    return edges.to_crs(config.CRS_METRIC)


def edge_buffers(edges: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Buffer each segment so we can summarise what surrounds it."""
    buffered = edges.copy()
    buffered["geom"] = buffered.geometry.buffer(config.EDGE_BUFFER_M)
    return buffered


def save_indicators(df: pd.DataFrame) -> None:
    """Write per-edge indicators to `edge_gis`. df must have an `edge_id` column
    plus one column per indicator (columns must also exist in db/init/01_schema.sql)."""
    # TODO: upsert instead of replace once the schema is final
    df.to_sql("edge_gis", engine, if_exists="append", index=False)
