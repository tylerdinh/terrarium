import react from "@vitejs/plugin-react";
import { createReadStream, existsSync, statSync } from "node:fs";
import { resolve, sep } from "node:path";
import { defineConfig, type Plugin } from "vite";

const RUNS_DIR = resolve(import.meta.dirname, "..", "runs");

/**
 * Serves the engine's run folder at /runs during development, so a log written by
 * `terrarium run` opens with `?log=/runs/<run-id>/log.jsonl`.
 *
 * @returns The Vite plugin.
 */
function serveRuns(): Plugin {
  return {
    name: "terrarium-serve-runs",
    configureServer(server) {
      server.middlewares.use("/runs", (request, response, next) => {
        const path = resolve(RUNS_DIR, "." + decodeURIComponent((request.url ?? "/").split("?")[0]));
        if (!path.startsWith(RUNS_DIR + sep) || !existsSync(path) || !statSync(path).isFile()) return next();
        response.setHeader("Content-Type", "application/x-ndjson; charset=utf-8");
        response.setHeader("Cache-Control", "no-store");
        createReadStream(path).pipe(response);
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), serveRuns()],
  server: { port: 5174 },
  build: { chunkSizeWarningLimit: 2500 },
});
