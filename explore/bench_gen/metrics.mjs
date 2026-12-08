// line-fitting metrics: engine output walls (smoothed) vs raw traced arcs, via pathMetrics. usage: npx tsx metrics.mjs ink1.png ink2.png ...  -> appends JSON lines to metrics.jsonl
import fs from "node:fs"; import path from "node:path"; import { PNG } from "pngjs";
const REPO = "/home/user/pokecloisonne_v2/web/src";
const { interpretOutline } = await import(`${REPO}/engine/outline.ts`);
const { pathMetrics } = await import(`${REPO}/engine/smooth.ts`);
const { traceArcs } = await import(`${REPO}/engine/arcs.ts`);
function resize(p, W, H) { const o = new Uint8Array(W*H), sx=p.width/W, sy=p.height/H;
  for (let y=0;y<H;y++) for (let x=0;x<W;x++){ const x0=Math.floor(x*sx),x1=Math.max(x0+1,Math.floor((x+1)*sx)),y0=Math.floor(y*sy),y1=Math.max(y0+1,Math.floor((y+1)*sy)); let s=0,n=0;
    for(let yy=y0;yy<y1;yy++)for(let xx=x0;xx<x1;xx++){const i=(yy*p.width+xx)*4; s+=(p.data[i]+p.data[i+1]+p.data[i+2])/3;n++;} o[y*W+x]= s/n<150?1:0;} return o; }
for (const f of process.argv.slice(2)) {
  const p = PNG.sync.read(fs.readFileSync(f)); const mm = 305 / 2000 * 1; const L=Math.max(p.width,p.height); const s=2000/L;
  const W=Math.round(p.width*s), H=Math.round(p.height*s); const ink={data:resize(p,W,H),width:W,height:H,mm_per_px:305/2000};
  try {
    const d = interpretOutline(ink, {});
    const agg=(items)=>{ let len=0,cor=0,tight=0,minr=1e9; let n=0; for(const [pts,closed] of items){ const m=pathMetrics(pts,closed); len+=m.length_mm;cor+=m.corners;tight+=m.tight_mm; minr=Math.min(minr,m.min_radius_mm); n++; } return {n,len:+len.toFixed(0),corners:cor,corners_per_m:+(cor/len*1000).toFixed(1),tight_mm:+tight.toFixed(0),tight_per_m:+(tight/len*1000).toFixed(1),min_r:+minr.toFixed(2)}; };
    const sm=agg(d.walls.filter(w=>!w.free&&w.points.length>2).map(w=>[w.points,w.closed]));
    const lm=d.label_map; const arcs=traceArcs(lm.labels,lm.width,lm.height).filter(a=>a.a!==0);
    const raw=agg(arcs.filter(a=>a.pts.length>2).map(a=>[a.pts.map(([x,y])=>[x*lm.mm_per_px,y*lm.mm_per_px]),a.island]));
    console.log(JSON.stringify({name:path.basename(f,".png"),smooth:sm,raw}));
  } catch(e){ console.log(JSON.stringify({name:path.basename(f,".png"),error:String(e.message)})); }
}
