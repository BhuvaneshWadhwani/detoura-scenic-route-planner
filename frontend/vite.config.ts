import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // polling so file changes from Windows bind mounts are picked up inside Docker
  server: { host: true, port: 5173, watch: { usePolling: true } },
});
