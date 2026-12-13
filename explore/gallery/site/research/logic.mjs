/**
 * Pure, DOM-free grouping and record-keeping logic for the research compare-and-choose page.
 * Kept free of File/DOM APIs so it can run identically in the browser and under plain Node for
 * the smoke test in test/smoke.mjs. "ref" values below are opaque: a browser File object when
 * importing a directory, or a plain string (path/URL) when importing a manifest.json.
 */

export const STORAGE_KEY = 'dct_research_compare_v1';
export const SCHEMA_VERSION = 1;

const SOURCE_FILE_RE = /^source\.(png|jpe?g|webp)$/i;
const RENDER_FILE_RE = /^plate_render\.(png|jpe?g|webp)$/i;
const WIRE_FILE_RE = /^plate_wire\.(png|jpe?g|webp)$/i;
const META_FILE_RE = /^plate\.json$/i;

/** Split a (possibly OS-separated) relative path into clean, forward-slash segments. */
export function pathSegments(relPath) {
  return String(relPath || '')
    .replace(/\\/g, '/')
    .split('/')
    .filter(Boolean);
}

/**
 * Classify one file's relative path against the phase4 on-disk layout:
 *   .../testset/<id>/source.(png|jpg|webp)
 *   .../plates/<style>/<id>/plate_render.(png|jpg|webp)
 *   .../plates/<style>/<id>/plate_wire.(png|jpg|webp)
 *   .../plates/<style>/<id>/plate.json
 * Matches from the end of the path so the depth of the picked root folder does not matter.
 * Returns null for anything that does not match (code files, READMEs, fixtures, etc.).
 */
export function classifyEntry(relPath) {
  const parts = pathSegments(relPath);
  if (parts.length < 3) return null;
  const file = parts[parts.length - 1];
  const parent = parts[parts.length - 2];
  const grandparent = parts[parts.length - 3];

  if (grandparent === 'testset' && SOURCE_FILE_RE.test(file)) {
    return { type: 'source', id: parent };
  }

  if (parts.length >= 4) {
    const style = parts[parts.length - 3];
    const greatgrandparent = parts[parts.length - 4];
    if (greatgrandparent === 'plates') {
      if (RENDER_FILE_RE.test(file)) return { type: 'render', id: parent, style };
      if (WIRE_FILE_RE.test(file)) return { type: 'wire', id: parent, style };
      if (META_FILE_RE.test(file)) return { type: 'meta', id: parent, style };
    }
  }
  return null;
}

function emptySource(id) {
  return { id, source: null, candidates: {} };
}

function candidateSlot(source, style) {
  if (!source.candidates[style]) {
    source.candidates[style] = { style, id: source.id, render: null, wire: null, meta: null };
  }
  return source.candidates[style];
}

/**
 * Group a flat list of {path, ref} entries (one per imported file) into a sources map.
 * Unmatched files are counted but otherwise ignored; this never throws on an unexpected layout.
 */
export function buildSources(entries) {
  const sources = {};
  let ignored = 0;
  for (const entry of entries || []) {
    const info = classifyEntry(entry.path);
    if (!info) { ignored += 1; continue; }
    const source = sources[info.id] || (sources[info.id] = emptySource(info.id));
    if (info.type === 'source') {
      source.source = entry.ref;
    } else {
      const slot = candidateSlot(source, info.style);
      slot[info.type] = entry.ref;
    }
  }
  return { sources, ignored };
}

/** Turn the sources map into a stable, sorted array suitable for rendering. */
export function toSourceList(sources) {
  return Object.keys(sources)
    .sort()
    .map((id) => {
      const s = sources[id];
      const candidates = Object.keys(s.candidates)
        .sort()
        .map((style) => s.candidates[style]);
      return { id: s.id, source: s.source, candidates };
    });
}

/**
 * Normalise a hand-written manifest.json into the same shape toSourceList() produces, so the
 * app can render either import path identically. Expected shape:
 * { "sources": [ { "id": "...", "source": "path-or-url", "candidates": [
 *     { "style": "minimalist", "render": "path", "wire": "path", "meta": { ... } }, ... ] } ] }
 */
export function normalizeManifest(manifest) {
  const list = Array.isArray(manifest && manifest.sources) ? manifest.sources : [];
  return list
    .filter((s) => s && s.id)
    .map((s) => ({
      id: s.id,
      source: s.source || null,
      candidates: (Array.isArray(s.candidates) ? s.candidates : [])
        .filter((c) => c && c.style)
        .map((c) => ({
          style: c.style,
          id: s.id,
          render: c.render || null,
          wire: c.wire || null,
          meta: c.meta || null,
        })),
    }));
}

/** Extract a small, defensive summary from a parsed plate.json for display; never throws. */
export function summarizeMeta(meta) {
  if (!meta || typeof meta !== 'object') return null;
  const out = {};
  if (meta.status) out.status = meta.status;
  if (meta.style) out.style = meta.style;
  if (meta.kind) out.kind = meta.kind;
  if (meta.label) out.label = meta.label;
  if (meta.stats && typeof meta.stats.wires === 'number') out.wires = meta.stats.wires;
  if (meta.reason) out.reason = meta.reason;
  return out;
}

/** Build a review record. `now` is injectable for deterministic tests. */
export function makeRecord({ sourceId, choice, note = '', reviewer = '' }, now = () => new Date().toISOString()) {
  if (!sourceId) throw new Error('sourceId is required');
  if (!choice) throw new Error('choice is required');
  return { sourceId, choice, note, reviewer, recordedAt: now() };
}

/** `choice` must be 'none' or the style key of a candidate that actually exists for that source. */
export function validateChoice(source, choice) {
  if (choice === 'none') return true;
  if (!source) return false;
  return source.candidates.some((c) => c.style === choice);
}

/** Replace any existing record for the same source, keeping records ordered by first recording. */
export function upsertRecord(records, record) {
  const next = records.filter((r) => r.sourceId !== record.sourceId);
  next.push(record);
  return next;
}

/** Shape of the downloadable JSON export. */
export function buildExport(records, meta = {}) {
  return {
    schemaVersion: SCHEMA_VERSION,
    kind: 'dct-research-compare-export',
    purpose: 'usability research only (reviewer preference), not generator-quality evidence',
    exportedAt: typeof meta.now === 'function' ? meta.now() : new Date().toISOString(),
    manifestSummary: meta.manifestSummary || null,
    reviewer: meta.reviewer || '',
    records,
  };
}
