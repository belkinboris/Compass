"""Сводка за ноябрь 2026: «Самые дорогие» — выбор владельца (2 декабря 2026: «М.Видео не берем,
три других крупнейших выбирай и отправляй нам в консоль»). Ни одна закрытая сделка ноября не
прошла строгий допуск к «крупнейшим», поэтому сводка не вышла; допуск «Аналитики» не меняется.
    python3 pipeline/archive/2026-12/digest_2026_11_owner_top.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
TOP = ['g2ab91f78', 'gb88e1cdc', 'g85e07f6d']   # «Концентрация» 1,2 млрд; «Оз8» 584 млн; НПО «РТС» 59,8 млн
data = json.load(open(DATA, encoding='utf-8'))       # перечитывается прямо перед записью
ids = {d['id']: d for d in data['deals']}
for i in TOP:
    assert ids[i]['status'] == 'Закрыта' and str(ids[i]['date']).startswith('2026-11'), i
    print(i, ids[i]['title'], '—', ids[i]['sum'])
state = data.setdefault('telegram_digests', {}).setdefault('2026-11', {})
assert not state.get('message_id'), 'сводка за ноябрь уже вышла'
if '--write' in sys.argv:
    state['owner_top'] = TOP
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
