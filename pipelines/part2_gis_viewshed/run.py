"""Part 2: environmental indicators per edge (Urban Atlas land cover, Sentinel-2 NDVI,
Copernicus DEM elevation) and viewshed analysis (GDAL).

Placeholder: only checks the DB connection. Replace with the real pipeline.
Inputs: /data/raw   Outputs: /data/processed and the `edge_gis` table.
"""
import os

import psycopg


def main():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("SELECT 1")
    print("part2_gis_viewshed: ok")


if __name__ == "__main__":
    main()
