// Deterministic smoke test for logic.mjs. No images, no DOM, no network: run with `node test/smoke.mjs`.
import assert from 'node:assert/strict';
import {
  classifyEntry,
  buildSources,
  toSourceList,
  normalizeManifest,
  summarizeMeta,
  makeRecord,
  validateChoice,
  upsertRecord,
  buildExport,
} from '../logic.mjs';

function check(name, fn) {
  try {
    fn();
    console.log(`ok   ${name}`);
  } catch (err) {
    console.error(`FAIL ${name}`);
    console.error(err);
    process.exitCode = 1;
  }
}

check('classifyEntry recognises the phase4 directory layout', () => {
  assert.deepEqual(classifyEntry('root/testset/heron_photo/source.png'), { type: 'source', id: 'heron_photo' });
  assert.deepEqual(classifyEntry('root/plates/minimalist/heron_photo/plate_render.png'), {
    type: 'render',
    id: 'heron_photo',
    style: 'minimalist',
  });
  assert.deepEqual(classifyEntry('root/plates/japanese/heron_photo/plate_wire.png'), {
    type: 'wire',
    id: 'heron_photo',
    style: 'japanese',
  });
  assert.deepEqual(classifyEntry('root/plates/nouveau/heron_photo/plate.json'), {
    type: 'meta',
    id: 'heron_photo',
    style: 'nouveau',
  });
});

check('classifyEntry ignores unrelated files instead of throwing', () => {
  assert.equal(classifyEntry('root/plates/minimalist/code/auto.py'), null);
  assert.equal(classifyEntry('root/README.md'), null);
  assert.equal(classifyEntry(''), null);
  assert.equal(classifyEntry(undefined), null);
});

check('buildSources groups a flat file list into sources with candidates', () => {
  const entries = [
    { path: 'root/testset/heron_photo/source.png', ref: 'SRC' },
    { path: 'root/plates/minimalist/heron_photo/plate_render.png', ref: 'M_RENDER' },
    { path: 'root/plates/minimalist/heron_photo/plate_wire.png', ref: 'M_WIRE' },
    { path: 'root/plates/minimalist/heron_photo/plate.json', ref: 'M_META' },
    { path: 'root/plates/japanese/heron_photo/plate_render.png', ref: 'J_RENDER' },
    { path: 'root/plates/minimalist/code/auto.py', ref: 'IGNORED' },
  ];
  const { sources, ignored } = buildSources(entries);
  assert.equal(ignored, 1);
  assert.equal(Object.keys(sources).length, 1);
  const list = toSourceList(sources);
  assert.equal(list.length, 1);
  assert.equal(list[0].id, 'heron_photo');
  assert.equal(list[0].source, 'SRC');
  const styles = list[0].candidates.map((c) => c.style);
  assert.deepEqual(styles, ['japanese', 'minimalist']); // sorted
  const minimalist = list[0].candidates.find((c) => c.style === 'minimalist');
  assert.equal(minimalist.render, 'M_RENDER');
  assert.equal(minimalist.wire, 'M_WIRE');
  assert.equal(minimalist.meta, 'M_META');
  const japanese = list[0].candidates.find((c) => c.style === 'japanese');
  assert.equal(japanese.wire, null); // only a render was provided for this one
});

check('normalizeManifest produces the same candidate shape as a directory import', () => {
  const manifest = {
    sources: [
      {
        id: 'owl_flat',
        source: 'owl/source.png',
        candidates: [
          { style: 'nouveau', render: 'owl/nouveau_render.png', wire: 'owl/nouveau_wire.png', meta: { status: 'ok' } },
        ],
      },
      { id: 'no-candidates-yet' }, // tolerate a source with nothing recorded yet
    ],
  };
  const list = normalizeManifest(manifest);
  assert.equal(list.length, 2);
  assert.equal(list[0].candidates[0].style, 'nouveau');
  assert.equal(list[1].candidates.length, 0);
});

check('summarizeMeta extracts fields defensively without throwing on odd input', () => {
  assert.equal(summarizeMeta(null), null);
  assert.equal(summarizeMeta('not an object'), null);
  assert.deepEqual(summarizeMeta({ status: 'ok', stats: { wires: 7 }, extra: 'ignored' }), { status: 'ok', wires: 7 });
  assert.deepEqual(summarizeMeta({ status: 'pipeline_failed', reason: 'subject drawing empty' }), {
    status: 'pipeline_failed',
    reason: 'subject drawing empty',
  });
});

check('validateChoice accepts none or an existing candidate style only', () => {
  const source = { id: 'x', candidates: [{ style: 'minimalist' }, { style: 'japanese' }] };
  assert.equal(validateChoice(source, 'none'), true);
  assert.equal(validateChoice(source, 'minimalist'), true);
  assert.equal(validateChoice(source, 'nouveau'), false);
  assert.equal(validateChoice(null, 'minimalist'), false);
});

check('makeRecord and upsertRecord keep one record per source, replacing on change', () => {
  const fixedNow = () => '2026-01-01T00:00:00.000Z';
  let records = [];
  records = upsertRecord(records, makeRecord({ sourceId: 'a', choice: 'minimalist' }, fixedNow));
  records = upsertRecord(records, makeRecord({ sourceId: 'b', choice: 'none' }, fixedNow));
  assert.equal(records.length, 2);
  records = upsertRecord(records, makeRecord({ sourceId: 'a', choice: 'japanese' }, fixedNow));
  assert.equal(records.length, 2);
  assert.equal(records.find((r) => r.sourceId === 'a').choice, 'japanese');
});

check('makeRecord rejects a missing sourceId or choice', () => {
  assert.throws(() => makeRecord({ sourceId: '', choice: 'minimalist' }));
  assert.throws(() => makeRecord({ sourceId: 'a', choice: '' }));
});

check('buildExport is a deterministic, labelled shape given an injected clock', () => {
  const out = buildExport([{ sourceId: 'a', choice: 'none', recordedAt: 't' }], {
    now: () => '2026-01-01T00:00:00.000Z',
    manifestSummary: { kind: 'manifest', sources: 1 },
    reviewer: 'abc',
  });
  assert.equal(out.schemaVersion, 1);
  assert.equal(out.kind, 'dct-research-compare-export');
  assert.match(out.purpose, /usability research/);
  assert.equal(out.exportedAt, '2026-01-01T00:00:00.000Z');
  assert.equal(out.records.length, 1);
  assert.equal(out.reviewer, 'abc');
});

if (process.exitCode) {
  console.error('\nSMOKE TEST FAILED');
  process.exit(1);
} else {
  console.log('\nAll smoke checks passed.');
}
