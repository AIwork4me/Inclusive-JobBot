"""Build the FIN01.2 F07.2 evaluation roster DRAFT (not frozen):
60 PDF/image documents x 4 tiers + 6 native XML slots, with per-slot
authorization status derived from the current registry state."""
import json
import pathlib
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parents[2]
src = json.loads((REPO / 'datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json').read_text(encoding='utf-8'))
docs = src['documents']
pdf_img = [d for d in docs if d.get('parse_route') != 'NATIVE_XML']
native = [d for d in docs if d.get('parse_route') == 'NATIVE_XML']


def dataset_of(d):
    p = d['path'].replace(chr(92), '/').split('/')
    if 'raw' in p:
        return p[p.index('raw') + 1]
    if 'official' in p:
        return p[p.index('official') + 1]
    if 'dev_docs' in p and 'synthetic' in p:
        return 'synthetic'
    return ''


TIERS = ['flash', 'basic', 'standard', 'advanced']
slots = []
sid = 0
for d in pdf_img:
    ds = dataset_of(d)
    for t in TIERS:
        sid += 1
        slots.append({'slot_id': sid, 'doc_path': d['path'], 'tier': t,
                      'dataset': ds,
                      'authorization_status': 'AUTHORIZED_TECHNICAL_DEBUG' if ds == 'synthetic' else 'PENDING_REVIEW',
                      'oracle_status': 'NOT_PREPARED'})
for d in native:
    sid += 1
    slots.append({'slot_id': sid, 'doc_path': d['path'], 'tier': 'native_xml',
                  'dataset': dataset_of(d),
                  'authorization_status': 'GOVERNANCE_EXCEPTION_RECORDED',
                  'oracle_status': 'ARELLE_INDEPENDENT_VALIDATOR'})
out = {
    'schema_version': 1,
    'artifact_id': 'FIN012_EVAL_ROSTER_DRAFT_V1',
    'state': 'DRAFT - NOT FROZEN (authorization + oracle availability pending; mission F07.2 requires verification before freeze)',
    'composition': {'pdf_image_docs': len(pdf_img), 'tiers_per_doc': len(TIERS),
                    'pdf_image_slots': len(pdf_img) * len(TIERS),
                    'native_xml_slots': len(native), 'total_slots': sid},
    'documents': slots,
}
p = REPO / 'datasets/fin001_fin012_roster_draft.json'
p = REPO / 'datasets/FIN001/fin012/FIN012_EVAL_ROSTER_DRAFT.json'
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(out, indent=1, ensure_ascii=True) + '\n', encoding='utf-8')
print('slots:', sid, '| by tier:', dict(Counter(s['tier'] for s in slots)),
      '| by authz:', dict(Counter(s['authorization_status'] for s in slots)))
print('wrote', p)
