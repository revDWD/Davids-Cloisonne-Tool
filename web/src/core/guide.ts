// The two documents that tell the maker how to use the printed fixtures: what to print, and how to
// build the card. Plain Markdown, plain numbered steps.
//
// The workflow here is the one the owner bench-tested on 2026-12-03: stamp the pattern onto the blank with
// the registration tray and the transfer stamp, glue only the lines being worked on, let the glue go tacky,
// form each wire and place it on its stamped line, section by section. The old flip-and-press transfer
// (wire jig, press block, spreader) is gone and must not come back into these texts. The "About this guide"
// box says exactly what is bench-tested and what is not. Quantities that are not the owner's are carried over
// from V1 with the source named next to the constant.
import { CARD } from "./card";
import type { KitWire } from "./kit";
import { LIMITS, type Review } from "./review";

export interface GuideInput {
  name: string; date: string;
  wires: KitWire[];                 // from kitWires()
  review: Review;
  fixtures: { file: string; what: string; prebuilt: boolean; included: boolean }[];   // which STL files are in this kit
  pins: number;                     // forming pins on the pin jig
}

// ---- Constants. Source in brackets: V1 = /pokecloisonne, V2 = this repo. ----
// Print settings: V1 README.md section 5. The V1 validation log records the printer (Prusa, 0.4 mm nozzle)
// and which parts fitted, but not these slicer settings individually.
const NOZZLE_MM = 0.4;           // V1 README s5 / VALIDATION_LOG "Equipment"
const LAYER_MM = 0.15;           // V1 README s5: groove depth 0.75 mm is exactly 5 layers
const FIRST_LAYER_MM = 0.2;      // V1 README s5
const PERIMETERS = 3;            // V1 README s5
const TOP_LAYERS = 7;            // V1 README s5: "7 or more"
const INFILL_PCT = 20;           // V1 README s5
// Tolerance coupon: V1 README s2 and VALIDATION_LOG round 1.
const COUPON_SETS = 6;           // six groove sets, 1 to 6 notches
const COUPON_FIRST_MM = 0.1;     // narrowest set is wire thickness + 0.10 mm
const COUPON_LAST_MM = 0.6;      // widest set is wire thickness + 0.60 mm
const CLEAR_BEST: [number, number] = [0.2, 0.3];   // VALIDATION_LOG: 0.20 to 0.30 worked best
const CLEAR_USED_MM = 0.25;      // VALIDATION_LOG: 0.25 chosen (groove 0.53 mm)
const RIDGE_MM = 0.6;            // cad/transfer_stamp.scad ridge_w: the ridges that carry the ink
// Wire handling: V1 guide.py and README s7.
const WIRE_HEIGHT_MM = 1.0;      // V1 README / VALIDATION_LOG "Equipment": 0.28 thick x 1.0 tall
const SHORT_LEG_MM = 1.5;        // V1 guide.py (scoring.SHORT_LEG_MM): legs shorter cannot be held in pliers
// Blank preparation: V1 guide.py steps 1 and 2.
const SEAL_DRY_H = 1;            // PVA thinned 1:1 with water, dry flat at least 1 hour
const SAND_STROKES = "three or four";
const SAND_GRIT = 320;

const f1 = (x: number) => x.toFixed(1);
const f2 = (x: number) => x.toFixed(2);
const W = (n: number) => `W${n}`;
const wlist = (ns: number[]) => ns.map(W).join(", ");

/** The three frame loops: formed centre-line length and outside size. Same geometry as kit.ts's cut list. */
export function frameDims() {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2, ro = r - o;
  return [
    { name: "Outer frame", notches: 1, length: 2 * (w - 2 * o - 2 * ro) + 2 * (h - 2 * o - 2 * ro) + 2 * Math.PI * ro, outside: [w, h] as [number, number] },
    { name: "Middle frame", notches: 2, length: 2 * (w - 2 * m) + 2 * (h - 2 * m), outside: [w - 2 * m + wire, h - 2 * m + wire] as [number, number] },
    { name: "Window frame", notches: 3, length: 2 * win.w + 2 * win.h, outside: [win.w + wire, win.h + wire] as [number, number] },
  ];
}

type Part = "tolerance" | "tray" | "stamp" | "mandrel" | "framejig" | "pin" | "other";
/** Which part a fixture is, from its FILE NAME (the description is free text and can mention other parts). */
const partOf = (fx: { file: string }): Part => {
  const s = fx.file.toLowerCase();
  if (/tolerance/.test(s)) return "tolerance";
  if (/stamp/.test(s)) return "stamp";
  if (/frame.?jig/.test(s)) return "framejig";
  if (/pin/.test(s)) return "pin";
  if (/mandrel/.test(s)) return "mandrel";
  if (/tray/.test(s)) return "tray";
  return "other";
};
const PRINT_RANK: Record<Part, number> = { tolerance: 0, tray: 1, stamp: 2, mandrel: 3, framejig: 4, pin: 5, other: 6 };
const OPTIONAL: Part[] = ["framejig", "pin"];

const included = (g: GuideInput) => g.fixtures.filter((f) => f.included);
const findPart = (g: GuideInput, p: Part) => included(g).find((f) => partOf(f) === p);
const code = (s: string) => "`" + s + "`";

/** Markdown: what to print, in what order, with what settings. */
export function printGuide(g: GuideInput): string {
  const fx = included(g).slice().sort((a, b) => PRINT_RANK[partOf(a)] - PRINT_RANK[partOf(b)]);
  const o: string[] = [`# Printing guide: ${g.name}`, `Made ${g.date}.`, ""];
  o.push("This lists what to print for this card, in what order, and with what settings. You do not need any CAD software: every file is ready to print as it is.", "");
  o.push("> **Status.** The registration tray and the transfer stamp were used in the owner's bench build of this method. " +
    `The slicer settings below come from the first version of this project (V1), whose bench log records a printer with a ${NOZZLE_MM} mm nozzle and that the tray and the ${CLEAR_USED_MM} mm slot clearance worked. The individual settings were carried over, not re-tested here.`, "");
  o.push("## Files in this kit", "");
  o.push("| File | What it is for | Kind |", "|---|---|---|");
  for (const f of fx) o.push(`| ${code(f.file)} | ${f.what}${OPTIONAL.includes(partOf(f)) && !/optional/i.test(f.what) ? " (optional)" : ""} | ${f.prebuilt ? "Prebuilt: the same for every pattern" : "Made for this pattern"} |`);
  if (!fx.length) o.push("| (none) | | |");
  o.push("");
  o.push("## Printer settings", "");
  o.push("Use these for every file unless a note says otherwise.", "");
  o.push("| Setting | Value |", "|---|---|");
  o.push(`| Nozzle | ${NOZZLE_MM} mm |`);
  o.push(`| Layer height | ${LAYER_MM} mm (the groove depth is a whole number of these layers), first layer ${FIRST_LAYER_MM} mm |`);
  o.push("| Material | PETG for the registration tray and the frame jig (white glue bonds to PETG poorly, so it lets go). PLA is fine for the coupon, the frame mandrels and the pin jig. V1 gives no separate material for the transfer stamp: use the tray's |");
  o.push(`| Walls and top | ${PERIMETERS} perimeters, ${TOP_LAYERS} or more solid top layers (the grooves are cut into the top layers), external perimeters first, thin-wall detection on, classic perimeter generator |`);
  o.push(`| Infill | ${INFILL_PCT} % grid or gyroid |`);
  o.push("| Ironing | Off (it drags plastic into narrow grooves) |");
  o.push("| Supports | None |");
  o.push("| Orientation | As exported, flat on the bed, grooves, ridges and pockets facing up. Do not rotate |");
  o.push("| Seam | Rear or aligned |", "");
  o.push("## Print order", "");
  let n = 0;
  const step = (s: string) => o.push(`${++n}. ${s}`);
  const tol = findPart(g, "tolerance");
  if (tol) {
    step(`**Print the tolerance coupon first** (${code(tol.file)}). Slots this narrow print slightly narrower than drawn, and it differs between printers and filaments. It is quick, and it tells you whether the slots in the frame jig will fit your wire.`);
    o.push(`   - It has ${COUPON_SETS} sets of grooves, marked by 1 to ${COUPON_SETS} notches on the edge. Each set is wider than your wire by ${COUPON_FIRST_MM} mm (1 notch) up to ${COUPON_LAST_MM} mm (${COUPON_SETS} notches), in equal steps.`);
    o.push("   - For each set, try a short straight piece of your wire in the 4 mm groove and in the 15 mm groove.");
    o.push("   - The best set is the narrowest one where the wire drops in with light pressure from tweezers, stands upright on its own, and lifts out without lifting the coupon.");
    o.push(`   - In V1 the best sets were the ones ${CLEAR_BEST[0].toFixed(2)} to ${CLEAR_BEST[1].toFixed(2)} mm wider than the wire, and the parts in this kit use ${CLEAR_USED_MM.toFixed(2)} mm. If your best set is clearly outside that range, your printer differs from V1's, and the frame jig will fit loosely or too tightly.`);
  }
  const tray = findPart(g, "tray");
  if (tray) step(`**Print the registration tray** (${code(tray.file)}). Push a real blank into it: it should seat with very little play and come out easily. You will stamp the pattern with the blank seated in it, and fill and cure in it later.`);
  const stamp = findPart(g, "stamp");
  if (stamp) {
    step(`**Print the transfer stamp** (${code(stamp.file)}), the key tool of this method. Its raised ridges (${RIDGE_MM} mm wide) carry the ink and print the pattern onto the blank; its L-shaped fence sits against the blank's left and bottom edges. Print it as exported, ridges up, and handle the ridges gently.`);
  }
  const mandrel = findPart(g, "mandrel");
  if (mandrel) step(`**Print the frame mandrels** (${code(mandrel.file)}): three blocks the frame loops are formed round.`);
  const fj = findPart(g, "framejig"), pj = findPart(g, "pin");
  if (fj) step(`**Optional: print the frame jig** (${code(fj.file)}). It is a pocket with only the three frame grooves and nothing for the artwork. It is experimental and has not been tried.`);
  if (pj) step(`**Optional: print the pin jig** (${code(pj.file)}): a bending board with pegs at the bends, for ${g.pins} pin${g.pins === 1 ? "" : "s"}. It is a forming aid only and has not been tried in this method.`);
  const rest = fx.filter((f) => partOf(f) === "other");
  if (rest.length) step(`**Print the other files:** ${rest.map((f) => code(f.file)).join(", ")}.`);
  step("**Check each print before you use it.** Clear any stringing out of grooves and notches with a pin. The tray should take a blank without force; the stamp's fence should sit square against two edges of a blank; a piece of wire should drop to the bottom of a groove without force.");
  o.push("");
  o.push(`Each fixture is roughly 10 to 35 cm³ of plastic (V1 estimate). If you change nozzle or material, print the coupon again.`, "");
  return o.join("\n");
}

/** Markdown: the build, step by step. */
export function assemblyGuide(g: GuideInput): string {
  const { wires, review } = g;
  const tweezers = wires.filter((w) => w.length_mm < LIMITS.tweezers_mm);
  const free = wires.filter((w) => w.kind === "free");
  const frames = frameDims();
  const artMm = wires.reduce((t, w) => t + w.length_mm, 0);
  const has = (p: Part) => !!findPart(g, p);
  const fileOf = (p: Part) => { const f = findPart(g, p); return f ? ` (${code(f.file)})` : ""; };
  const missing = (p: Part, what: string) => (has(p) ? "" : ` (not in this kit: ${what})`);

  const o: string[] = [`# Assembly guide: ${g.name}`, `Made ${g.date}.`, ""];
  o.push("> **About this guide.** Parts of it have been tried at the bench and parts have not. Please read this before you start.");
  o.push(">");
  o.push("> **Bench-tested by the owner (3 December 2026):**");
  o.push("> - Stamping the pattern onto the blank, with the blank in the registration tray and the transfer stamp.");
  o.push("> - Gluing only the lines you are working on, waiting until the glue is tacky, then forming each wire and placing it on the stamped pattern, section by section. The owner found this easier and more natural than any other way tried, because the artwork and the wire positions are always in view.");
  o.push("> - Sharp folds form easily, often more easily than compound curves.");
  o.push(`> - Earlier (V1): the registration tray fit and the ${CLEAR_USED_MM.toFixed(2)} mm slot clearance.`);
  o.push(">");
  o.push("> **Not tested yet:**");
  o.push("> - Which glue, and how much of it, work best. This guide does not name a brand or a quantity.");
  o.push("> - Which ink and how much pressure work best for the stamp. Write down what you use.");
  o.push("> - Curing time and filling the cells.");
  o.push("> - The frame mandrel sizes and the frame loop steps (no measurements have come back yet).");
  const opt = [has("framejig") ? "frame jig" : "", has("pin") ? "pin jig" : ""].filter(Boolean);
  if (opt.length) o.push(`> - The ${opt.join(" and the ")}. ${opt.length > 1 ? "Both are" : "It is"} optional and nothing here depends on ${opt.length > 1 ? "them" : "it"}.`);
  o.push(">");
  o.push("> Write down what happens: these notes are what will make the guide trustworthy.");
  o.push("");
  o.push("## This card at a glance", "");
  o.push(`- ${wires.length} art wire${wires.length === 1 ? "" : "s"}, ${f1(artMm)} mm in total, and 3 frame loops. Numbers W1 to W${wires.length} are printed on ${code("previews/master_pattern.svg")} and ${code("previews/preview.png")}. The numbers are a name for each wire. The order is a suggestion: large shapes before the pieces that butt against them. Working section by section is fine. Lengths are in ${code("manufacturing/cut_list.txt")}; ${code("manufacturing/build_sheet.html")} is the bench sheet with every wire drawn alone at true size.`);
  o.push(`- ${tweezers.length} wire${tweezers.length === 1 ? " is" : "s are"} under ${LIMITS.tweezers_mm} mm and can only be handled with tweezers${tweezers.length ? ": " + wlist(tweezers.map((w) => w.n)) : ""}.`);
  if (free.length) o.push(`- ${free.length} free wire${free.length === 1 ? "" : "s"} (${wlist(free.map((w) => w.n))}): they enclose nothing and touch no other wire, so only the glue and the stamped line hold them. Place them with tweezers and check them when the glue has set.`);
  o.push("");
  if (review.issues.length) {
    o.push("## Look at these before you cut any wire", "");
    o.push("The checks on the pattern found the following. Decide whether to change the pattern or accept each one.", "");
    const cap = 8;
    for (const i of review.issues.slice(0, cap)) o.push(`- At (${f1(i.at[0])}, ${f1(i.at[1])}) mm in the art window: ${i.message.replace(/\.$/, "")}.`);
    if (review.issues.length > cap) o.push(`- and ${review.issues.length - cap} more in ${code("manufacturing/report.txt")}.`);
    o.push("");
  }
  o.push("## What you need", "");
  o.push(`- Flat aluminium wire, ${CARD.wire} mm thick and about ${WIRE_HEIGHT_MM.toFixed(1)} mm tall, enough for ${f1(artMm + frames.reduce((t, f) => t + f.length, 0))} mm plus spare (the cut list gives each piece)`);
  o.push(`- Wooden blanks, ${CARD.w} x ${CARD.h} mm. Have a spare or two for trying the stamp`);
  o.push("- Wire cutters, small pliers, fine tweezers, calipers, a ruler");
  o.push("- Round things to form curves on: drill shanks or posts of a few sizes (the build sheet suggests a size for each curved wire; it is only a suggestion)");
  o.push("- Isopropyl alcohol and a cloth");
  o.push(`- White (PVA) glue and water to thin some of it, ${SAND_GRIT} grit sandpaper, a strip of copy paper, a timer`);
  o.push("- Ink for the stamp, and something fine to put glue on a line with (a toothpick or a small brush, for example). Note what you use");
  o.push(`- The registration tray${fileOf("tray")}${missing("tray", "needed to hold the blank for stamping")}`);
  o.push(`- The transfer stamp${fileOf("stamp")}${missing("stamp", "needed to mark the pattern on the blank")}`);
  o.push(`- The frame mandrels${fileOf("mandrel")}${missing("mandrel", "you will need blocks to form the three frame loops round")}`);
  if (has("framejig")) o.push(`- Optional: the frame jig${fileOf("framejig")}, experimental`);
  if (has("pin")) o.push(`- Optional: the pin jig${fileOf("pin")} with its ${g.pins} pin${g.pins === 1 ? "" : "s"}, a forming aid`);
  o.push(`- All printed files in this kit: ${included(g).map((f) => code(f.file)).join(", ") || "none"}. The printing guide says how to print them.`);
  o.push("- Do not use superglue (cyanoacrylate) for the wires: it bonds at once and cannot be moved.", "");

  let n = 0;
  const step = (s: string) => o.push(`${++n}. ${s}`);

  o.push("## Prepare the blank (once per batch)", "");
  step(`Seal both faces of each blank with PVA thinned 1:1 with water. Wipe off the excess and dry it flat for at least ${SEAL_DRY_H} hour. Then sand the face with ${SAND_STROKES} strokes of ${SAND_GRIT} grit.`);
  step("Put each blank face-up on a flat surface and try to slide a strip of copy paper under it. If the paper slides under anywhere, the blank is warped: set it aside.");
  o.push("");

  o.push("## Stamp the pattern onto the blank", "");
  step(`Seat the blank face-up in the registration tray${fileOf("tray")}${missing("tray", "or hold the blank flat and square")}. Push it into the datum corner, against the left and bottom edges as you look at the card from the front.`);
  step("Ink the ridges of the transfer stamp lightly. There is no tested advice yet on which ink or how much pressure. Write in the build notes which ink and pressure worked for you.");
  step("Lay the stamp over the blank with its L-shaped fence against the blank's left and bottom edges (the fence engages before the ridges touch), press down, and lift it straight off. Do not slide it.");
  step(`Look at the stamped lines and compare them with ${code("previews/template_print.svg")} or the wire map on the build sheet. The stamp marks the art wires and the middle and window frames. The outer frame sits on the edge of the blank and has no stamped line. If the print is poor, wipe it off and stamp again, or use a spare blank. Wait until the ink no longer smears before you glue, and note how long that takes.`);
  o.push("");

  o.push("## Form and fit the frame loops", "");
  step(`Wipe the wire with a cloth wet with isopropyl alcohol. Cut three pieces, a little long, for the frames.${missing("mandrel", "you will need blocks of the right size")}`);
  o.push("   | Frame | Mandrel notches | Wire length | Outside size of the finished loop |", "   |---|---|---|---|");
  for (const f of frames) o.push(`   | ${f.name} | ${f.notches} | ${f1(f.length)} mm | ${f2(f.outside[0])} x ${f2(f.outside[1])} mm |`);
  step("Start each wire at the notch in the middle of a long side of its block. Wrap it round the block on edge, pressing it into each corner, and cut it where it meets the start so the two ends butt. The soft wire springs back a little: if the corners come out open, press them in again. Slide the loop off upwards.");
  step("Measure each loop with calipers against the outside size in the table, and lay it on the stamped card to see that it follows its line. The frame sizes in this kit have not yet been checked on real loops, so write down what you measure.");
  if (has("framejig")) {
    step(`Optional and experimental: try seating the loops in the frame jig${fileOf("framejig")}. Its grooves are the frame grooves only. Nobody has tried this yet, so see whether it helps you to get a loop true or to hold it in place, and note the result. Skip it if it does not: nothing else in this guide needs it.`);
  }
  step("Place the frame loops the same way as the art wires below: glue only along the line you are placing, wait until the glue is tacky, set the loop on its line. A good order is the window frame, then the middle frame, then the outer frame, which sits on the edge of the blank.");
  o.push("");

  o.push("## Form and place the art wires, section by section", "");
  step(`Cut the art wires from the cut list, a little long, and trim each to fit its drawing at true size on ${code("manufacturing/build_sheet.html")} (print it at 100 % and check the 50 mm bar with a ruler). Keep the wires wiped clean, and keep the short ones in a dish so they do not get lost.`);
  step(`Choose a section of the pattern to work on: a few neighbouring wires. The wire numbers are a suggested order (large shapes before the pieces that butt against them), so start with the big shapes if you are unsure, but working section by section is fine.${tweezers.length ? ` The tweezers-only wires are ${wlist(tweezers.map((w) => w.n))}.` : ""}`);
  step("Put glue **only** on the stamped lines you are about to place in this section, not on the whole card. Glue brand and amount are not tested: use a little, and write down what you used.");
  step("Wait until the glue is tacky. How long that takes depends on the glue and the room, so write down your time.");
  step(`Form each wire in the section against its true-size drawing on the build sheet, and check it against the stamped line on the card. The drawing shows the start (black dot), the direction (blue arrow), the sharp folds (red ticks) and what each end meets. Fold the sharp folds at the ticks. For curves the build sheet suggests a post or drill shank to round them on; it is only a suggestion, and gentle curves can be shaped by hand. A leg shorter than ${SHORT_LEG_MM} mm cannot be held in pliers: bend it over a pin or hold it with tweezers${has("pin") ? `, or use the pin jig${fileOf("pin")}, an optional forming aid with pegs at the bends` : ""}. The wire springs back a little, so form it slightly past the line and check it.`);
  step("Pick each wire up with tweezers and set it on its stamped line, on edge, while the glue is tacky. Press it down gently.");
  if (free.length) step(`The free wires (${wlist(free.map((w) => w.n))}) touch no other wire, so only the glue and the stamped line hold them. Check each one is still on its line when the glue has set.`);
  step("Move on to the next section: glue its lines, wait until tacky, form and place its wires. Tick each wire on the build sheet as it is on the card.");
  step("When everything is placed, look over the card and check each wire against the stamped line. Re-seat anything that moved while the glue is still tacky.");
  o.push("");

  o.push("## Cure and fill", "");
  step("Leave the card face-up in the registration tray overnight to cure. Cure time has not been tested: write down what you used.");
  step(`Scrape any dried glue off the edge faces of the blank, then seat the blank face-up in the registration tray${missing("tray", "or support the blank flat")}.`);
  const small = review.issues.filter((i) => i.kind === "small_cell").length;
  step(`Fill each cell with the colour shown on ${code("previews/preview.png")}. Filling has not been tested at all, so follow the instructions for your fill material and work on a spare card first.${small ? ` The review found ${small} small cell${small === 1 ? "" : "s"} (under ${LIMITS.min_cell_mm2} mm²) that will be fiddly to fill.` : ""}`);
  o.push("");
  o.push("## After the build", "");
  o.push(`Note the ink and pressure that worked for the stamp, the glue you used and how long it took to go tacky, how long the card took to cure, whether the loops fitted${opt.length ? `, and whether the ${opt.join(" or the ")} helped` : ""}. These notes are what will make this guide trustworthy.`, "");
  return o.join("\n");
}
