# -*- coding: utf-8 -*-
"""g984757b2, второе чтение 14 декабря 2026: «Ведомости» не называют «Ирмет» продавцом
(«Как именно товарные знаки перешли во владение S7, представитель компании не сообщил») —
по правилу «владелец без слова „продал“ — не продавец» роль снята, профиль «Ирмет»
(gc430a235, ИНН выведен по совпадению имени) убран из базы и реестра ИНН. Заодно сняты
law.terms (свойства предмета, не условия сделки) и extra (повтор контекста) — их текст
перенесен в eco.share и eco.context через write_card.py. Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = '--write' in sys.argv
ID, PID = 'g984757b2', 'gc430a235'
pp = os.path.join(ROOT, 'static', 'data', 'pending.json')
bp = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
rp = os.path.join(ROOT, 'pipeline', 'fns_registry.py')

pend = json.load(open(pp, encoding='utf-8'))
card = [c for c in pend['cards'] if c.get('id') == ID][0]
done = 'seller' not in card or card.get('seller') is None
if not done:
    assert card['seller'] == 'Ирмет' and card.get('seller_id') == PID, (card.get('seller'), card.get('seller_id'))
    card['seller'] = None
    card.pop('seller_id', None)
    card.setdefault('retracted', []).append(
        {'field': 'seller', 'value': 'Ирмет', 'date': '2026-12-14',
         'why': 'источник называет «Ирмет» прежним владельцем знаков, но не продавцом: как знаки перешли к S7, не сообщается'})
    assert card['law']['terms'].startswith('Четыре знака охраняются'), card['law']['terms'][:40]
    card['law']['terms'] = '—'
    assert card.get('extra', '').startswith('S7 получила бренд'), card.get('extra')
    card.pop('extra', None)
    for k in ('accepted', 'accepted_hash'):
        card.pop(k, None)
    print('pending: seller снят, law.terms и extra сняты, штамп приемки снят')

base = json.load(open(bp, encoding='utf-8'))
used = [d['id'] for d in base['deals'] if PID in json.dumps(d, ensure_ascii=False)]
assert not used, used
used_p = [c['id'] for c in pend['cards'] if PID in json.dumps(c, ensure_ascii=False)]
assert not used_p, used_p
base_changed = False
if PID in base['companies']:
    assert base['companies'][PID]['name'] == 'Ирмет'
    del base['companies'][PID]
    base['match_keys'].pop(PID, None)
    base_changed = True
    print('база: профиль', PID, 'и его match_keys убраны')

reg = open(rp, encoding='utf-8').read()
i = reg.find("    {\"company_id\": 'gc430a235'")
reg_new = reg
if i >= 0:
    start = reg.rfind('# Приемка карточки g984757b2', 0, i)
    end = reg.find(']\n', i) + 2
    assert start >= 0 and end > i
    reg_new = reg[:start] + reg[end:].lstrip('\n')
    print('реестр ИНН: запись', PID, 'убрана')

if W:
    # перечитать прямо перед записью: чужие правки не затирать
    if base_changed:
        fresh = json.load(open(bp, encoding='utf-8'))
        fresh['companies'].pop(PID, None); fresh['match_keys'].pop(PID, None)
        json.dump(fresh, open(bp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if not done:
        json.dump(pend, open(pp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if reg_new != reg:
        open(rp, 'w', encoding='utf-8').write(reg_new)
    print('ЗАПИСАНО')
