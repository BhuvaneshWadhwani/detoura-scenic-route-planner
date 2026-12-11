"""Part 1: build walk / bike / drive networks from OpenStreetMap (OSMnx) and store them in PostGIS.

Placeholder: only checks the DB connection. Replace with the real pipeline.
Inputs: /data/raw   Outputs: /data/processed and the `edges` table.
"""
import os

import psycopg


def main():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("SELECT 1")
    print("part1_route_network: ok")


if __name__ == "__main__":
    main()
