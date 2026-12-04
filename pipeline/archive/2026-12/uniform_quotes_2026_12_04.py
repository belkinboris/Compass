"""Вложенные «лапки» в тексте для читателя → «елочки» (владелец, 4 декабря 2026, пост «Индекс Групп»:
«Кавычки одинаковые сделай, красивее будет»). Меняются только поля, которые видит читатель
(заголовок, стороны, предмет, разделы «Экономиста» и «Юриста», ход сделки, профили компаний).
Дословные цитаты источников — fact_log, facts, src, party_evidence, заметки приемки — не трогаются.
    python3 pipeline/archive/2026-12/uniform_quotes_2026_12_04.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
from textutil import uniform_quotes  # noqa: E402
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')

DEAL_TOP = ('title', 'asset', 'seller', 'buyer_name', 'target_name', 'extra', 'sum', 'status_note')
DEAL_NESTED = ('eco', 'law')
EVENT_KEYS = ('title', 'note', 'headline')
SNAPSHOT_KEYS = ('title', 'buyer', 'seller', 'asset')
COMPANY_SKIP = {'src', 'sources', 'kpi', 'fact_log', 'facts', 'accepted_notes', 'party_evidence'}

changed = []


def fix(obj, key, where):
    v = obj.get(key)
    if isinstance(v, str):
        n = uniform_quotes(v)
        if n != v:
            obj[key] = n
            changed.append(where)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            if isinstance(x, str):
                n = uniform_quotes(x)
                if n != x:
                    v[i] = n
                    changed.append(where + '[%d]' % i)


PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def fix_deal(d):

    for k in DEAL_TOP:
        fix(d, k, '%s.%s' % (d['id'], k))
    for sec in DEAL_NESTED:
        part = d.get(sec)
        if isinstance(part, dict):
            for k in list(part):
                fix(part, k, '%s.%s.%s' % (d['id'], sec, k))
    for e in d.get('events') or []:
        if isinstance(e, dict):
            for k in EVENT_KEYS:
                fix(e, k, '%s.events.%s' % (d['id'], k))
            snap = e.get('snapshot')
            if isinstance(snap, dict):
                for k in SNAPSHOT_KEYS:
                    fix(snap, k, '%s.events.snapshot.%s' % (d['id'], k))


data = json.load(open(DATA, encoding='utf-8'))       # перечитывается прямо перед записью
for d in data['deals']:
    fix_deal(d)
pending = json.load(open(PENDING, encoding='utf-8'))
n_base = None
comps = data['companies']
for cid, c in (comps.items() if isinstance(comps, dict) else ((c.get('id'), c) for c in comps)):
    for k in list(c):
        if k not in COMPANY_SKIP:
            fix(c, k, 'company %s.%s' % (cid, k))

n_base = len(changed)
for d in pending.get('cards') or []:
    fix_deal(d)
print('полей поправлено:', len(changed), '(в очереди:', len(changed) - n_base, ')')
for w in changed[:40]:
    print('  ', w)
if '--write' in sys.argv and changed:
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
