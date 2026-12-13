"""Shared settings for Part 2: study area, CRS, data sources and file paths.
Every other file imports this, so paths and numbers only live here."""
import os
from pathlib import Path

DATABASE_URL = os.environ.get("DATABASE_URL", "")

# ---------------------------------------------------------------- study area
# Heidelberg study area (WGS84): min lon, min lat, max lon, max lat
BBOX = (8.60, 49.37, 8.78, 49.45)

CRS_WGS84 = "EPSG:4326"
CRS_METRIC = "EPSG:25832"      # ETRS89 / UTM 32N: metres, used for buffers, distances, the DEM

DEM_RESOLUTION_M = 30          # pixel size of the prepared DEM
EDGE_BUFFER_M = 50             # buffer around each road segment when summarising rasters / land cover

# ---------------------------------------------------------------- folders
# ./data in the repo is mounted at /data inside the container
RAW = Path("/data/raw/part2")
PROCESSED = Path("/data/processed/part2")

# ---------------------------------------------------------------- raw inputs + where they come from
# Copernicus DEM GLO-30, tile N49 E008 (covers Heidelberg). Public, downloaded automatically.
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_10_N49_00_E008_00_DEM/Copernicus_DSM_COG_10_N49_00_E008_00_DEM.tif")
DEM_TIF = RAW / "dem" / "copdem_n49_e008.tif"

# Urban Atlas 2021, Heidelberg. Manual download (same Copernicus account as Sentinel-2).
# The .fgb (FlatGeobuf) file in this folder is used; subfolders are fine.
URBAN_ATLAS = RAW / "urban_atlas"
URBAN_ATLAS_PRODUCT = "CLMS_UA_LCU_S2021_V025ha_DE522L1_HEIDELBERG_03035_V01_R01_20260831"
URBAN_ATLAS_SOURCE = f"https://browser.dataspace.copernicus.eu (search for {URBAN_ATLAS_PRODUCT})"

# Sentinel-2 L2A, bands B04 (red) + B08 (near infrared) at 10 m. Manual download (needs Copernicus account).
SENTINEL2 = RAW / "sentinel2"
SENTINEL2_SOURCE = "https://browser.dataspace.copernicus.eu (Sentinel-2 L2A, summer, <10% cloud)"
# Paste the exact product name you used, e.g. "S2B_MSIL2A_20250715T103629_N0511_R008_T32UMV_20250715T140000"
SENTINEL2_PRODUCT = "S2A_MSIL2A_20260813T102701_N0512_R108_T32UMV_20260813T170810"

# ---------------------------------------------------------------- prepared outputs
DEM_UTM = PROCESSED / "dem_heidelberg_utm.tif"                  # DEM clipped to BBOX, in metres
URBAN_ATLAS_CLIPPED = PROCESSED / "urban_atlas_heidelberg.gpkg" # land cover clipped to BBOX
NDVI_TIF = PROCESSED / "ndvi_heidelberg.tif"                    # NDVI clipped to BBOX
VIEWSHED_DIR = PROCESSED / "viewsheds"                          # one visibility raster per viewpoint
