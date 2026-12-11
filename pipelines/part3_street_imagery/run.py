"""Part 3: street-level panoramas (Apple Look Around via streetlevel) + SegFormer segmentation
-> Green View Index, sky share and vehicle share per edge.

Placeholder: only checks the DB connection. Replace with the real pipeline.
Inputs: /data/raw   Outputs: /data/processed and the `edge_imagery` table.
"""
import os

import psycopg


def main():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("SELECT 1")
    print("part3_street_imagery: ok")


if __name__ == "__main__":
    main()
