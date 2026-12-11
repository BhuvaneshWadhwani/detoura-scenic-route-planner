CREATE EXTENSION IF NOT EXISTS postgis;

-- Part 1: route network (owner: part1_route_network)
CREATE TABLE IF NOT EXISTS edges (
    id            BIGSERIAL PRIMARY KEY,
    u             BIGINT,
    v             BIGINT,
    mode          TEXT CHECK (mode IN ('walk', 'bike', 'drive')),
    length_m      DOUBLE PRECISION,
    travel_time_s DOUBLE PRECISION,
    geom          GEOMETRY(LineString, 4326)
);
CREATE INDEX IF NOT EXISTS edges_geom_idx ON edges USING GIST (geom);

-- Part 2: environmental + viewshed indicators per edge (owner: part2_gis_viewshed)
CREATE TABLE IF NOT EXISTS edge_gis (
    edge_id BIGINT PRIMARY KEY REFERENCES edges(id) ON DELETE CASCADE
    -- add indicator columns here, e.g. green_share, ndvi_mean, viewpoint_score
);

-- Part 3: street-level imagery indicators per edge (owner: part3_street_imagery)
CREATE TABLE IF NOT EXISTS edge_imagery (
    edge_id       BIGINT PRIMARY KEY REFERENCES edges(id) ON DELETE CASCADE,
    gvi           DOUBLE PRECISION,
    sky_share     DOUBLE PRECISION,
    vehicle_share DOUBLE PRECISION
);
