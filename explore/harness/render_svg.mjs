import fs from "node:fs"; import { chromium } from "playwright";
const d = process.argv[2], b = await chromium.launch();
for (const f of fs.readdirSync(d).filter((f) => f.endsWith(".svg"))) {
  const pg = await b.newPage({ viewport: { width: 1200, height: 1200 } });
  await pg.setContent(`<body style="margin:0">${fs.readFileSync(`${d}/${f}`, "utf8")}</body>`);
  await (await pg.$("svg")).screenshot({ path: `${d}/${f.replace(".svg", ".png")}` }); await pg.close();
}
await b.close();
