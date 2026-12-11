import { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const HEIDELBERG: [number, number] = [8.6935, 49.4093];

export default function App() {
  const mapContainer = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState("checking backend...");

  useEffect(() => {
    const map = new maplibregl.Map({
      container: mapContainer.current!,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [{ id: "osm", type: "raster", source: "osm" }],
      },
      center: HEIDELBERG,
      zoom: 13,
    });
    return () => map.remove();
  }, []);

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((r) => r.json())
      .then((d) => setStatus(`backend ${d.status} · PostGIS ${d.postgis}`))
      .catch(() => setStatus("backend unreachable"));
  }, []);

  return (
    <>
      <div ref={mapContainer} style={{ height: "100vh" }} />
      <div
        style={{
          position: "absolute",
          top: 10,
          left: 10,
          background: "white",
          padding: "6px 10px",
          borderRadius: 6,
          fontFamily: "sans-serif",
        }}
      >
        <strong>Detoura</strong> · {status}
      </div>
    </>
  );
}
