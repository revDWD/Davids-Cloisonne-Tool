import {
  STORAGE_KEY,
  buildSources,
  toSourceList,
  normalizeManifest,
  summarizeMeta,
  makeRecord,
  validateChoice,
  upsertRecord,
  buildExport,
} from './logic.mjs';

const STYLE_LABELS = { minimalist: 'Minimalist', japanese: 'Japanese-inspired', nouveau: 'Art Nouveau' };
const styleLabel = (s) => STYLE_LABELS[s] || s;

const state = { sourceList: [], records: loadRecords(), objectUrls: [], manifestSummary: null };

const el = {
  pickDir: document.getElementById('pick-dir'),
  pickManifest: document.getElementById('pick-manifest'),
  status: document.getElementById('import-status'),
  reviewer: document.getElementById('reviewer'),
  grid: document.getElementById('grid'),
  exportBtn: document.getElementById('export-btn'),
  clearBtn: document.getElementById('clear-btn'),
  recordCount: document.getElementById('record-count'),
};

function loadRecords() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveRecords() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.records));
  } catch {
    /* localStorage unavailable (private mode, quota); the JSON download still works. */
  }
  el.recordCount.textContent = String(state.records.length);
}

function revokeObjectUrls() {
  for (const u of state.objectUrls) URL.revokeObjectURL(u);
  state.objectUrls = [];
}

function refFor(ref) {
  if (!ref) return null;
  if (typeof ref === 'string') return ref; // manifest.json path/URL, used as-is
  const url = URL.createObjectURL(ref); // browser File from a directory import
  state.objectUrls.push(url);
  return url;
}

async function readText(ref) {
  if (!ref) return null;
  if (typeof ref === 'string') {
    try {
      const resp = await fetch(ref);
      return resp.ok ? await resp.text() : null;
    } catch {
      return null;
    }
  }
  return ref.text();
}

async function readMeta(candidate) {
  if (!candidate || !candidate.meta) return null;
  if (typeof candidate.meta === 'object') return summarizeMeta(candidate.meta); // manifest.json inline meta
  try {
    const text = await readText(candidate.meta);
    return text ? summarizeMeta(JSON.parse(text)) : null;
  } catch {
    return null;
  }
}

function setStatus(msg) {
  el.status.textContent = msg;
}

async function handleDirectoryFiles(fileList) {
  const files = Array.from(fileList || []);
  if (!files.length) return;
  const entries = files.map((f) => ({ path: f.webkitRelativePath || f.name, ref: f }));
  const { sources, ignored } = buildSources(entries);
  state.sourceList = toSourceList(sources);
  state.manifestSummary = { kind: 'directory', files: files.length, ignored, sources: state.sourceList.length };
  setStatus(`Loaded ${state.sourceList.length} source(s) from a local folder (${files.length} files read, ${ignored} not recognised).`);
  await renderGrid();
}

async function handleManifestFile(file) {
  if (!file) return;
  try {
    const text = await file.text();
    const json = JSON.parse(text);
    state.sourceList = normalizeManifest(json);
    state.manifestSummary = { kind: 'manifest', file: file.name, sources: state.sourceList.length };
    setStatus(`Loaded ${state.sourceList.length} source(s) from manifest "${file.name}".`);
    await renderGrid();
  } catch (err) {
    setStatus(`Could not read manifest.json: ${err.message}`);
  }
}

function recordFor(sourceId) {
  return state.records.find((r) => r.sourceId === sourceId) || null;
}

function onChoiceMade(source, choice) {
  if (!validateChoice(source, choice)) return;
  const record = makeRecord({ sourceId: source.id, choice, reviewer: el.reviewer.value.trim() });
  state.records = upsertRecord(state.records, record);
  saveRecords();
}

function candidateCard(source, candidate, metaSummary) {
  const card = document.createElement('article');
  card.className = 'cand';
  const frame = document.createElement('div');
  frame.className = 'frame';
  const img = document.createElement('img');
  img.loading = 'lazy';
  let showingWire = false;
  const renderUrl = refFor(candidate.render);
  const wireUrl = refFor(candidate.wire);
  img.src = renderUrl || wireUrl || '';
  img.alt = `${styleLabel(candidate.style)}: ${renderUrl ? 'finished' : wireUrl ? 'wire-only' : 'image unavailable'} view`;
  frame.appendChild(img);
  card.appendChild(frame);

  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'toggle';
  toggle.textContent = wireUrl && renderUrl ? 'Show wire-only' : '';
  if (!(wireUrl && renderUrl)) { toggle.disabled = true; toggle.hidden = true; }
  toggle.addEventListener('click', () => {
    showingWire = !showingWire;
    img.src = showingWire ? wireUrl : renderUrl;
    img.alt = `${styleLabel(candidate.style)}: ${showingWire ? 'wire-only' : 'finished'} view`;
    toggle.textContent = showingWire ? 'Show finished' : 'Show wire-only';
  });

  const h = document.createElement('h4');
  h.textContent = styleLabel(candidate.style);
  const meta = document.createElement('p');
  meta.className = 'meta';
  if (metaSummary) {
    const bits = [];
    if (metaSummary.status) bits.push(metaSummary.status);
    if (typeof metaSummary.wires === 'number') bits.push(`${metaSummary.wires} wires`);
    meta.textContent = bits.join(' - ') || 'no plate.json summary';
  } else {
    meta.textContent = 'no plate.json found';
  }

  const label = document.createElement('label');
  label.className = 'pick';
  const radio = document.createElement('input');
  radio.type = 'radio';
  radio.name = `choice-${source.id}`;
  radio.value = candidate.style;
  radio.addEventListener('change', () => onChoiceMade(source, candidate.style));
  label.appendChild(radio);
  label.append(` Prefer ${styleLabel(candidate.style)}`);

  card.append(h, meta, toggle, label);
  return card;
}

async function sourceCard(source) {
  const wrap = document.createElement('section');
  wrap.className = 'source-card';
  const h3 = document.createElement('h3');
  h3.textContent = source.id;
  wrap.appendChild(h3);

  if (source.source) {
    const sframe = document.createElement('div');
    sframe.className = 'frame source-frame';
    const simg = document.createElement('img');
    simg.loading = 'lazy';
    simg.alt = `${source.id}: source image`;
    simg.src = refFor(source.source);
    sframe.appendChild(simg);
    wrap.appendChild(sframe);
  }

  const row = document.createElement('div');
  row.className = 'cand-row';
  for (const candidate of source.candidates) {
    const metaSummary = await readMeta(candidate);
    row.appendChild(candidateCard(source, candidate, metaSummary));
  }
  wrap.appendChild(row);

  const existing = recordFor(source.id);
  const noneLabel = document.createElement('label');
  noneLabel.className = 'pick none';
  const noneRadio = document.createElement('input');
  noneRadio.type = 'radio';
  noneRadio.name = `choice-${source.id}`;
  noneRadio.value = 'none';
  noneRadio.addEventListener('change', () => onChoiceMade(source, 'none'));
  noneLabel.appendChild(noneRadio);
  noneLabel.append(' None of these work');
  wrap.appendChild(noneLabel);

  if (existing) {
    const radios = wrap.querySelectorAll(`input[name="choice-${CSS.escape(source.id)}"]`);
    for (const r of radios) if (r.value === existing.choice) r.checked = true;
  }

  return wrap;
}

async function renderGrid() {
  revokeObjectUrls();
  el.grid.innerHTML = '';
  for (const source of state.sourceList) {
    el.grid.appendChild(await sourceCard(source));
  }
}

el.pickDir.addEventListener('change', (e) => handleDirectoryFiles(e.target.files));
el.pickManifest.addEventListener('change', (e) => handleManifestFile(e.target.files[0]));

el.exportBtn.addEventListener('click', () => {
  const data = buildExport(state.records, { manifestSummary: state.manifestSummary, reviewer: el.reviewer.value.trim() });
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `dct-research-compare-${new Date().toISOString().replace(/[:.]/g, '-')}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
});

el.clearBtn.addEventListener('click', () => {
  if (!confirm('Clear all locally recorded picks? This does not affect any already-downloaded JSON file.')) return;
  state.records = [];
  saveRecords();
  renderGrid();
});

saveRecords();
