# -*- coding: utf-8 -*-
"""Карточка g01ddb9cd (аутлет Zsar, в очереди): продавец — собственник недвижимости.

Второе чтение (два круга): продавцом стоял оператор Zsar Oy, а недвижимость аутлета
принадлежит его дочерней East Gate Development (Yle 17.10.2022: «ostoskylän omistaa sen
tytäryhtiö, kiinteistöyhtiö East Gate Development»; MTV 03.03.2026: объект в конкурсной
массе обеих компаний). Профиль g2bb9301d заведен этим же прогоном и нигде больше не
используется — переименовывается, а не плодится второй. Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PB = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PP = os.path.join(ROOT, 'static', 'data', 'pending.json')
PID, CID = 'g2bb9301d', 'g01ddb9cd'
NAME = 'East Gate Development'
DESC = ('Финская компания — собственник недвижимости аутлета Zsar Outlet Village у границы с Россией. '
        'Дочерняя компания оператора аутлета Zsar Oy (номер в финском реестре 2572242-1); обе — банкроты '
        'с октября 2022 года, их имуществом распоряжается конкурсный управляющий Матти Маннер.')
KEYS = ['east gate development', 'east gate development oy', 'zsar oy']
base = json.load(open(PB, encoding='utf-8'))
pend = json.load(open(PP, encoding='utf-8'))
prof = base['companies'][PID]
card = [c for c in pend['cards'] if c['id'] == CID][0]
if prof['name'] == NAME and card.get('seller') == NAME:
    print('уже применено'); sys.exit(0)
assert prof['name'] == 'Zsar Oy' and card.get('seller') == 'Zsar Oy' and card.get('seller_id') == PID, (prof['name'], card.get('seller'), card.get('seller_id'))
used = [d['id'] for d in base['deals'] if PID in json.dumps(d, ensure_ascii=False)]
used += [c['id'] for c in pend['cards'] if c['id'] != CID and PID in json.dumps(c, ensure_ascii=False)]
assert not used, used
print(PID, 'name: Zsar Oy ->', NAME); print(CID, 'seller: Zsar Oy ->', NAME)
if '--write' in sys.argv:
    prof['name'] = NAME; prof['desc'] = DESC
    base['match_keys'][PID] = KEYS
    card['seller'] = NAME
    json.dump(base, open(PB, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(pend, open(PP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
