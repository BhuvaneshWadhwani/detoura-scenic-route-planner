"""Part 1: route network for Heidelberg -> PostGIS.

For each travel mode: load the saved OSM snapshot (GraphML), add travel times from a
constant speed, and upsert nodes and edges into PostGIS. Re-running updates rows in place
(keyed on mode + u + v + key), so edge ids stay stable for Parts 2 and 3.

Inputs:  /data/raw/heidelberg_<mode>.graphml
         (if missing: downloaded once via OSMnx inside /data/raw/aoi_heidelberg.geojson)
Outputs: tables `nodes` and `edges`, /data/processed/part1_summary.json
"""
import ast
import json
import os
import time
from pathlib import Path

import geopandas as gpd
import networkx as nx
import osmnx as ox
from sqlalchemy import create_engine, text

RAW = Path("/data/raw")
PROCESSED = Path("/data/processed")
AOI_FILE = RAW / "aoi_heidelberg.geojson"

# Travel modes and constant speeds in km/h (driving is an extension, not loaded for now)
MODES = {"walk": 5, "bike": 15}

EDGE_COLUMNS = ["mode", "u", "v", "key", "osmid", "highway", "name",
                "length_m", "travel_time_s", "geometry"]


def get_engine():
    url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://")
    return create_engine(url)


def load_graph(mode: str):
    """Load the saved snapshot; download and save it only if it does not exist yet."""
    path = RAW / f"heidelberg_{mode}.graphml"
    if path.exists():
        print(f"[{mode}] loading snapshot {path.name}")
        return ox.io.load_graphml(path)

    print(f"[{mode}] no snapshot found, downloading from Overpass (can take several minutes)")
    aoi = gpd.read_file(AOI_FILE).to_crs(4326)
    G = ox.graph.graph_from_polygon(aoi.geometry.union_all(), network_type=mode)
    ox.io.save_graphml(G, path)
    return G


def flatten(value):
    """Merged edges can carry lists, which GraphML stores as strings like "['footway', 'steps']".
    Store them as 'footway;steps' so they fit in one text column."""
    if isinstance(value, str) and value.startswith("["):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return value
    if isinstance(value, (list, tuple, set)):
        return ";".join(str(v) for v in value)
    if value is None or (isinstance(value, float) and value != value):  # None or NaN
        return None
    return str(value)


def to_frames(G, mode: str, speed_kph: float):
    """Graph -> (nodes, edges) GeoDataFrames with the columns of the database tables."""
    nx.set_edge_attributes(G, speed_kph, "speed_kph")
    G = ox.routing.add_edge_travel_times(G)
    nodes, edges = ox.convert.graph_to_gdfs(G)

    nodes = nodes.reset_index()[["osmid", "geometry"]]
    nodes.insert(0, "mode", mode)

    edges = edges.reset_index()
    for col in ["osmid", "highway", "name"]:
        if col not in edges.columns:
            edges[col] = None
        edges[col] = edges[col].map(flatten)
    edges = edges.rename(columns={"length": "length_m", "travel_time": "travel_time_s"})
    edges["mode"] = mode
    edges = edges[EDGE_COLUMNS]

    return (gpd.GeoDataFrame(nodes, geometry="geometry", crs=4326),
            gpd.GeoDataFrame(edges, geometry="geometry", crs=4326))


def upsert(engine, nodes: gpd.GeoDataFrame, edges: gpd.GeoDataFrame):
    """Write via staging tables, then insert-or-update, so existing edge ids are kept."""
    with engine.begin() as conn:
        nodes.rename_geometry("geom").to_postgis("nodes_staging", conn, if_exists="replace", index=False)
        edges.rename_geometry("geom").to_postgis("edges_staging", conn, if_exists="replace", index=False)

        conn.execute(text("""
            INSERT INTO nodes (mode, osmid, geom)
            SELECT mode, osmid, geom FROM nodes_staging
            ON CONFLICT (mode, osmid) DO UPDATE SET geom = EXCLUDED.geom
        """))
        conn.execute(text("""
            INSERT INTO edges (mode, u, v, key, osmid, highway, name, length_m, travel_time_s, geom)
            SELECT mode, u, v, key, osmid, highway, name, length_m, travel_time_s, geom
            FROM edges_staging
            ON CONFLICT (mode, u, v, key) DO UPDATE SET
                osmid = EXCLUDED.osmid,
                highway = EXCLUDED.highway,
                name = EXCLUDED.name,
                length_m = EXCLUDED.length_m,
                travel_time_s = EXCLUDED.travel_time_s,
                geom = EXCLUDED.geom
        """))
        conn.execute(text("DROP TABLE nodes_staging"))
        conn.execute(text("DROP TABLE edges_staging"))


def main():
    engine = get_engine()
    t_start = time.time()
    summary = {"speeds_kph": MODES, "modes": {}}

    for mode, speed in MODES.items():
        t0 = time.time()
        G = load_graph(mode)
        nodes, edges = to_frames(G, mode, speed)
        upsert(engine, nodes, edges)
        summary["modes"][mode] = {
            "nodes": len(nodes),
            "edges": len(edges),
            "total_edge_km": round(edges["length_m"].sum() / 1000, 1),
            "seconds": round(time.time() - t0, 1),
        }
        print(f"[{mode}] {len(nodes)} nodes, {len(edges)} edges written")

    # What is actually in the database now (checks the upsert, not just what we sent)
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT mode, count(*) AS n FROM edges GROUP BY mode ORDER BY mode"))
        summary["edges_in_db"] = {r.mode: r.n for r in rows}
    summary["total_seconds"] = round(time.time() - t_start, 1)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = PROCESSED / "part1_summary.json"
    out.write_text(json.dumps(summary, indent=2))
    print(f"part1_route_network: done, summary saved to {out}")


if __name__ == "__main__":
    main()