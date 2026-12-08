// The piece profile: what is being built and at what working resolution. DCT replaces the card
// app's fixed 47 x 36 mm window (engine/outline.ts WINDOW_MM, core/card.ts CARD) with this.
// Every number says where it came from (AGENTS.md rule 2).

export interface Piece {
  id: string;
  name: string;
  /** The pattern area: the outer frame wire's centre-line, millimetres. */
  panel_mm: [number, number];
  /** The sheet the pattern is transferred to, millimetres. */
  sheet_mm: [number, number];
  /** Engine working resolution. */
  px_per_mm: number;
  /** The pattern has a closed frame wire round the panel (sand needs a closed outer cell). */
  frame: boolean;
  /** Where each number came from. */
  evidence: Record<string, string>;
}

export const PANEL_300: Piece = {
  id: "panel-300",
  name: "300 x 300 mm panel on a 12 in copper sheet",
  panel_mm: [300, 300],
  sheet_mm: [305, 305],
  px_per_mm: 10,
  frame: true,
  evidence: {
    panel_mm: "owner's choice for the first heron plates (DCT5, DCT15)",
    sheet_mm: "12 in copper sheet, nominal (DCT5)",
    px_per_mm: "measured in software: 10 px/mm matches 20 px/mm on 99.6% of cells over 3 mm2 at 305 mm (docs/research/dct_scale.md)",
    frame: "assumed: coloured sand needs closed cells, so the panel edge is a wire",
  },
};

export const DEFAULT_PIECE = PANEL_300;

/** Engine working size in pixels for a piece. */
export const workPx = (p: Piece): [number, number] => [Math.round(p.panel_mm[0] * p.px_per_mm), Math.round(p.panel_mm[1] * p.px_per_mm)];
