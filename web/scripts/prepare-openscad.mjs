// Copies the OpenSCAD wasm build from the npm package into web/public/openscad/ so the site stays
// static. Only needed to upgrade the build: the copied files are checked in.
//   npm i --no-save openscad-playground@2.4.0 && node scripts/prepare-openscad.mjs
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const src = resolve(root, "node_modules/openscad-playground/dist/wasm");
const dst = resolve(root, "public/openscad");
mkdirSync(dst, { recursive: true });
for (const f of ["openscad.js", "openscad.wasm"]) copyFileSync(resolve(src, f), resolve(dst, f));
console.log("copied openscad.js + openscad.wasm to", dst, "(keep NOTICE.txt, fonts.conf and NotoSans-Regular.ttf)");
