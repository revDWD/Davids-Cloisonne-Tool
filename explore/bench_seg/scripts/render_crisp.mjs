import fs from "node:fs"; import { chromium } from "/tmp/claude-0/s/847422254891/scratchpad/dct/harness/node_modules/playwright/index.mjs";
const d="/tmp/claude-0/s/847422254891/scratchpad/dct/testset/svg", o="/tmp/claude-0/s/847422254891/scratchpad/dct/bench_seg/masks/svg_crisp";
fs.mkdirSync(o,{recursive:true});
const b=await chromium.launch();
for (const f of fs.readdirSync(d).filter(f=>f.endsWith(".svg"))) {
  const pg=await b.newPage({viewport:{width:900,height:900}});
  let s=fs.readFileSync(`${d}/${f}`,"utf8").replace("<svg ","<svg shape-rendering=\"crispEdges\" ");
  await pg.setContent(`<body style="margin:0">${s}</body>`);
  await (await pg.$("svg")).screenshot({path:`${o}/${f.replace(".svg",".png")}`}); await pg.close();
}
await b.close();
