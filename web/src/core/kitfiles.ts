// The build package: everything a maker needs to build a pattern at full size, as a map of file name to bytes.
// Pure TypeScript, no DOM. The date is injected, so the same inputs always give the same files.
// DCT makes no fixtures: at 300 mm nothing fits a printer bed. The pattern line on the piece is the
// construction reference; wires are bent to it and placed (stamp-and-place, FIRST_BUILD.md).
import type { Design, EditState } from "./graph";
import type { Piece } from "./piece";
import { buildWires, WIRE_LIMITS, type WiresResult } from "./wires";
import { fullsizePdf, patternSvg, tilesPdf, LINE_MM, OVERLAP_MM, type PatternInfo } from "./fullsize";
import { ASSUME, buildSheetPdf, colourPlan } from "./buildsheet";

export interface KitInput {
  name: string;
  date: string;                 // ISO date, injected by the caller
  design: Design;
  state: EditState;
  piece: Piece;
  previewJpeg?: Uint8Array;
}

export const KIT_FILES = ["README.txt", "pattern_fullsize.pdf", "pattern_letter_tiles.pdf", "pattern.svg", "build_sheet.pdf", "package.json"] as const;

const enc = new TextEncoder();
type Ev = "measured in software" | "calculated" | "ASSUMED" | "SUGGESTION" | "from the editor";
const ev = <T>(value: T, evidence: Ev, unit?: string) => (unit ? { value, unit, evidence } : { value, evidence });
const r = (v: number, n = 2) => Math.round(v * 10 ** n) / 10 ** n;

export function dctKit(inp: KitInput): Record<string, Uint8Array> {
  const { name, date, design, state, piece } = inp, panel = design.window_mm;
  const wr: WiresResult = buildWires(design, state, { panel });
  const plan = colourPlan(design, state);
  const info: PatternInfo = { name, title: name, panel, wires: wr.wires };
  const full = fullsizePdf(info);
  const tiles = tilesPdf(info);
  const svg = patternSvg(info);
  const sheet = buildSheetPdf({ name, title: name, date, design, state, piece, wires: wr, plan, previewJpeg: inp.previewJpeg });
  const L = WIRE_LIMITS, T = wr.totals;
  const sand1 = plan.jars.reduce((s, j) => s + j.g_per_mm, 0), sandG = plan.jars.reduce((s, j) => s + j.grams, 0);

  const pkg = {
    name, date, generator: "David's Cloisonne Tool",
    status: "Nothing here is bench-tested. Each number carries its evidence: measured in software, calculated, ASSUMED, SUGGESTION, or from the editor.",
    piece: { id: piece.id, name: piece.name, panel_mm: ev(panel, "from the editor", "mm"), sheet_mm: ev(piece.sheet_mm, "ASSUMED", "mm"), frame_wire: ev(piece.frame, "ASSUMED") },
    totals: {
      cells: ev(plan.cells, "measured in software"), jars: ev(plan.jars.length, "measured in software"), wires_including_frame: ev(T.wires, "measured in software"),
      short_wires_under_10_mm: ev(T.short, "measured in software"),
      short_pieces_joined_by_a_fold: ev(T.folded, "measured in software"),
      loops_too_small_to_bend: ev(T.tiny_loops, "measured in software"),
      wire_measured_mm: ev(r(T.measured_mm, 1), "measured in software", "mm"),
      wire_cut_mm: ev(r(T.cut_mm, 1), "ASSUMED", "mm"), wire_to_buy_mm: ev(r(T.buy_mm, 1), "ASSUMED", "mm"),
      sand_g_per_1mm_depth: ev(r(sand1, 1), "calculated", "g"), sand_g_at_assumed_depth: ev(r(sandG, 1), "ASSUMED", "g"),
      smallest_cell_mm2: ev(plan.smallest_mm2 === null ? null : r(plan.smallest_mm2, 2), "measured in software", "mm2"),
      narrowest_cell_mm: ev(sheet.narrowest_cell_mm === null ? null : r(sheet.narrowest_cell_mm, 2), "measured in software", "mm"),
    },
    assumptions: {
      fill_depth_mm: ev(ASSUME.fill_depth_mm, "ASSUMED", "mm"), bulk_density_g_cm3: ev(ASSUME.bulk_g_cm3, "ASSUMED", "g/cm3"),
      cut_allowance_pct: ev(L.cut_pct * 100, "ASSUMED", "%"), cut_allowance_add_mm: ev(L.cut_add_mm, "ASSUMED", "mm"), wire_buy_margin_pct: ev(L.buy_margin * 100, "ASSUMED", "%"),
      wire_height: "not specified: sand scales with fill depth; fill to just below the top of the wire; the sand table assumes a 1.5 mm fill depth, so the wire should stand at least about that tall (SUGGESTION)",
      short_wire_mm: ev(L.short_mm, "ASSUMED", "mm"), tiny_loop_perimeter_mm: ev(L.tiny_loop_mm, "ASSUMED", "mm"),
      print_line_width_mm: ev(LINE_MM, "calculated", "mm"),
    },
    wire_building: {
      wall_total_mm: ev(r(wr.wall_total_mm, 1), "measured in software", "mm"), wire_total_mm_without_frame: ev(r(wr.wire_total_mm, 1), "measured in software", "mm"),
      chain_deviation_deg: ev(L.max_dev_deg, "calculated", "deg"), junction_merge_mm: ev(L.merge_mm, "calculated", "mm"),
      pieces_under_2_mm_joined: wr.absorbed.map((a) => ({ length_mm: r(a.length_mm, 2), at_mm: [r(a.at[0], 1), r(a.at[1], 1)], how: a.via })),
      short_pieces_folded_onto_a_neighbour: wr.folded.map((a) => ({ length_mm: r(a.length_mm, 2), at_mm: [r(a.at[0], 1), r(a.at[1], 1)], how: a.via })),
      notes: wr.notes,
    },
    tiles: { page: "US Letter portrait", tiles: tiles.layout.tiles.map((t) => t.id), cols: tiles.layout.cols, rows: tiles.layout.rows, tile_mm: [r(tiles.layout.tw, 2), r(tiles.layout.th, 2)], overlap_mm: OVERLAP_MM, evidence: "calculated" },
    jars: plan.jars.map((j) => ({ letter: j.letter, hex: j.hex, name: j.name, cells: j.cells, area_cm2: ev(r(j.area_cm2, 2), "measured in software", "cm2"), sand_g_per_1mm_depth: ev(r(j.g_per_mm, 2), "calculated", "g"), sand_g_at_assumed_depth: ev(r(j.grams, 2), "ASSUMED", "g") })),
    wires: wr.wires.map((w) => ({
      number: w.n, id: w.id, group: w.group, closed: w.closed, walls: w.walls,
      length_mm: ev(r(w.length_mm, 2), "measured in software", "mm"), cut_mm: ev(r(w.cut_mm, 1), "ASSUMED", "mm"),
      tightest_bend: w.bend, min_radius_mm: w.min_radius_mm === null ? null : ev(r(w.min_radius_mm, 2), "measured in software", "mm"),
      ring_mm_across: w.ring_mm === null ? null : r(w.ring_mm, 2), ends: w.ends, short: w.short, too_small_to_bend: w.tiny_loop,
    })),
    files: [...KIT_FILES],
  };

  const readme = [
    `${name}: build package`,
    `Made ${date} with David's Cloisonne Tool. Panel ${panel[0]} x ${panel[1]} mm.`,
    "",
    "FILES",
    "  pattern_fullsize.pdf       The pattern at exactly 100% on one 13 x 19 in page. Print at ACTUAL SIZE. Use this for transfer.",
    "  pattern_letter_tiles.pdf   The same pattern on US Letter pages with 15 mm overlaps, and an assembly page. For a printer with no large format.",
    "  pattern.svg                The pattern in millimetres, for a plotter, cutter or other software.",
    "  build_sheet.pdf            Cover and materials, colour plan (a jar letter per cell), wire map and wire table in placement order, build steps.",
    "  package.json               Every number, each with its evidence label.",
    "",
    "HOW IT WORKS",
    "  There are no 3D-printed parts: at this size nothing fits a printer bed. Transfer the pattern to the copper with graphite paper;",
    "  the line on the copper is the reference. Bend each wire against a second paper copy and place it, in the order numbered on the build sheet.",
    "",
    "CHECK THE SCALE",
    `  Every page has a 100 mm and a 4 in bar. Measure them after printing. The frame is ${panel[0]} x ${panel[1]} mm.`,
    "",
    "EVIDENCE",
    "  Nothing here is bench-tested. Lengths, areas and bends are measured in software. Cut allowance, sand depth and density,",
    "  and every build step are ASSUMED or SUGGESTIONS and the sheets say so. Wire height is not specified.",
    "",
    `TOTALS  ${plan.cells} cells, ${plan.jars.length} jars, ${T.wires} wires including the frame (${T.short} short), ${r(T.measured_mm / 1000, 2)} m of wire measured.`,
    ...(wr.notes.length ? ["", "NOTES", ...wr.notes.map((n) => "  " + n)] : []),
    "",
  ].join("\n");

  return {
    "README.txt": enc.encode(readme),
    "pattern_fullsize.pdf": full,
    "pattern_letter_tiles.pdf": tiles.pdf,
    "pattern.svg": enc.encode(svg),
    "build_sheet.pdf": sheet.pdf,
    "package.json": enc.encode(JSON.stringify(pkg, null, 1) + "\n"),
  };
}
