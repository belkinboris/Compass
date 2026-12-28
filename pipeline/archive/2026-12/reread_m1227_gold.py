# -*- coding: utf-8 -*-
"""Вычитка 27 декабря 2026 (партия m1227a), карточка золотой выборки gdf51a7ca (Arenadata / «Убик»).

Вычитка поменяла заголовок («Arenadata приобрела разработчика решений для конфиденциальных вычислений «Убик»» →
«Arenadata купила 100% «Убика»») и форму доли (eco.share → «100% доли в ООО «Убик»»). Значение доли (100%), ее объект
(ООО «Убик») и цитата CNews не изменились, но отпечаток факта stake считается по title и eco.share — факт стал stale,
и test_gold_multiple_shown_matches_verified_facts[gdf51a7ca] покраснел. Путь — docs/analytics_acceptance.md,
«Правка карточки золотой выборки»: те же два чтения заново через facts_confirm.write_readings(asked=('stake',)),
строка выборки — новый заголовок.

    python3 pipeline/archive/2026-12/reread_m1227_gold.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_m1227_gold.py --write
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (ROOT, os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'pipeline', 'ingest')):
    sys.path.insert(0, p)
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
GOLD = os.path.join(ROOT, 'pipeline', 'gold', 'analytics_gold.json')
CID = 'gdf51a7ca'
GOLD_OLD = 'Arenadata приобрела разработчика «Убик»'
GOLD_NEW = 'Arenadata купила 100% «Убика»'
FIELDS = ('value', 'object', 'event', 'quote', 'source')


def main(argv):
    write = '--write' in argv
    import facts
    import facts_confirm
    data = json.load(open(DATA, encoding='utf-8'))
    card = {d['id']: d for d in data['deals']}[CID]
    assert card['title'] == GOLD_NEW, card['title']
    fact = card['facts']['stake']
    gold = json.load(open(GOLD, encoding='utf-8'))
    row = {r['id']: r for r in gold['deals']}[CID]
    if fact.get('basis') == 'verified' and fact.get('card_hash') == facts.card_hash(card, 'stake') and row['title'] == GOLD_NEW:
        print('Уже сделано.')
        return 0
    readings = fact.get('readings') or []
    assert len({r['reader'] for r in readings}) >= 2
    assert all(r['value'] == 100.0 and r['object'] == 'ООО «Убик»' for r in readings)
    print('stake %s: повторное подтверждение двумя чтениями; выборка title %r → %r' % (CID, row['title'], GOLD_NEW))
    if not write:
        return 0
    tmp = tempfile.mkdtemp(prefix='m1227_')
    paths = []
    for r in readings[:2]:
        rec = {'id': CID, 'reader': r['reader'], 'unreadable': False,
               'notes': 'повторное подтверждение после правки формулировки (вычитка m1227a)',
               'stake': None, 'price': None, 'date': None, 'nature': None, 'perimeter': None}
        rec['stake'] = {k: r[k] for k in FIELDS if k in r}
        p = os.path.join(tmp, 'read-stake-%s.json' % r['reader'])
        json.dump([rec], open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        paths.append(p)
    code = facts_confirm.write_readings(paths, write=True, asked=('stake',))
    assert code == 0, 'facts_confirm отказал'
    if row['title'] != GOLD_NEW:
        assert row['title'] == GOLD_OLD, row['title']
        row['title'] = GOLD_NEW
        json.dump(gold, open(GOLD, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Записано.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
