"""ids to run: every manifest id that has a subject drawing (phase4/subjects/<id>/minimalist.json).
Until the phase-4 manifest exists, the four phase-3 pictures under their phase-4 names (fallback paths in auto.py)."""
import json, os
P4 = '/tmp/claude-0/s/847422254891/scratchpad/dct/phase4'
man = P4 + '/testset/manifest.json'
ids = []
if os.path.exists(man):
    ids = [e['id'] for e in json.load(open(man)) if os.path.exists(f"{P4}/subjects/{e['id']}/minimalist.json")]
else:
    ids = ['leopard_painting', 'squirrel_photo', 'heron_flat', 'fox_flat']
print('\n'.join(ids))
