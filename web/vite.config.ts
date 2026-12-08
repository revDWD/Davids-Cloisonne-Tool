import { defineConfig } from "vite";

// Everything runs in the browser: no API, no proxy.
export default defineConfig({
  worker: { format: "es" },          // the fixture builder is a module worker
});
