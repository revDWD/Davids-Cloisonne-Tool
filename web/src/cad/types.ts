export interface BuildJob {
  id: number;
  part: string;                       // part name from parts.json, for messages
  scadFile: string;                   // e.g. "wire_set_jig.scad"
  defines: Record<string, unknown>;
  patternDependent: boolean;
  patternData: string;
  quality: "final" | "preview";
  base: string;                       // where /openscad/ is served from
}

export type WorkerIn =
  | { type: "init"; sources: Record<string, string>; base: string }
  | { type: "build"; job: BuildJob };

export type WorkerOut =
  | { type: "loading"; id: number }
  | { type: "building"; id: number }
  | { type: "done"; id: number; stl: Uint8Array; ms: number; log: string[]; heap?: number }
  | { type: "error"; id: number; message: string; log: string[] };
