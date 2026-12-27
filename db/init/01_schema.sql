CREATE EXTENSION IF NOT EXISTS postgis;

-- Part 1: route network (owner: part1_route_network)

-- Graph nodes (intersections / dead ends), one set per travel mode
CREATE TABLE IF NOT EXISTS nodes (
    mode  TEXT   NOT NULL CHECK (mode IN ('walk', 'bike', 'drive')),
    osmid BIGINT NOT NULL,
    geom  GEOMETRY(Point, 4326),
    PRIMARY KEY (mode, osmid)
);
CREATE INDEX IF NOT EXISTS nodes_geom_idx ON nodes USING GIST (geom);

-- Graph edges (road segments). (mode, u, v, key) identifies an edge,
-- so reloading the network updates rows and keeps their ids stable.
CREATE TABLE IF NOT EXISTS edges (
    id            BIGSERIAL PRIMARY KEY,
    mode          TEXT    NOT NULL CHECK (mode IN ('walk', 'bike', 'drive')),
    u             BIGINT  NOT NULL,
    v             BIGINT  NOT NULL,
    key           INTEGER NOT NULL DEFAULT 0,
    osmid         TEXT,               -- one or several OSM way ids (merged edges)
    highway       TEXT,               -- OSM road type(s)
    name          TEXT,
    length_m      DOUBLE PRECISION,
    travel_time_s DOUBLE PRECISION,
    geom          GEOMETRY(LineString, 4326),
    UNIQUE (mode, u, v, key)
);
CREATE INDEX IF NOT EXISTS edges_geom_idx ON edges USING GIST (geom);

-- Part 2: environmental + viewshed indicators per edge (owner: part2_gis_viewshed)
CREATE TABLE IF NOT EXISTS edge_gis (
    edge_id         BIGINT PRIMARY KEY REFERENCES edges(id) ON DELETE CASCADE,
    green_share     DOUBLE PRECISION,   -- Urban Atlas
    forest_share    DOUBLE PRECISION,
    water_share     DOUBLE PRECISION,
    built_share     DOUBLE PRECISION,
    ndvi_mean       DOUBLE PRECISION,   -- Sentinel-2
    elevation_mean  DOUBLE PRECISION,   -- Copernicus DEM
    elevation_gain  DOUBLE PRECISION,
    viewpoint_score DOUBLE PRECISION    -- viewshed
);

-- Part 3: street-level imagery indicators per edge (owner: part3_street_imagery)
CREATE TABLE IF NOT EXISTS edge_imagery (
    edge_id       BIGINT PRIMARY KEY REFERENCES edges(id) ON DELETE CASCADE,
    gvi           DOUBLE PRECISION,
    sky_share     DOUBLE PRECISION,
    vehicle_share DOUBLE PRECISION
);
