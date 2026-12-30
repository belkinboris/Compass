"""Сводка за ноябрь 2026: вместо «самых дорогих» — «самые знаковые», без сумм (владелец,
2 декабря 2026: «Давай не самые дорогие, а самые знаковые без суммы. Как минимум Циан туда должен
попасть»). Прежний черновик в консоли заменяется: метка drafted_at снимается, и публикация
отправляет новый.
    python3 pipeline/archive/2026-12/digest_2026_11_notable.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
# «Циан» (52% голосующих акций), 30% Wildberries & Russ у ЗПИФов, ОМК — Волгореченский трубный завод у «Газпрома».
TOP = ['gd1bf6d5e', 'g73b6378c', 'g542addc3']
data = json.load(open(DATA, encoding='utf-8'))       # перечитывается прямо перед записью
ids = {d['id']: d for d in data['deals']}
for i in TOP:
    assert ids[i]['status'] == 'Закрыта', i
    print(i, ids[i]['title'])
state = data['telegram_digests']['2026-11']
assert not state.get('message_id'), 'сводка за ноябрь уже вышла'
if '--write' in sys.argv:
    state.update(owner_top=TOP, owner_top_heading='Самые знаковые сделки', owner_top_sums=False)
    state.pop('drafted_at', None)
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
