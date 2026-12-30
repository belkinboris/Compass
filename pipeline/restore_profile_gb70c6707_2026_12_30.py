# -*- coding: utf-8 -*-
"""Профиль ООО «Агроном-Сад» (gb70c6707) — предмет карточки очереди g9cf55eed.
Прогон притока 30.12 (09:20 UTC) завел профиль у себя и показал карточку владельцу,
но базу не запушил: в origin/main профиля нет, карточка стала «stale».
Факты описания — из eco.context карточки (Абирег, ЕГРЮЛ). ИНН 4811012438.
Без ключа — сухой прогон; запись — --write."""
import json, sys
P = 'static/data/deals_promoted.json'
CID = 'gb70c6707'
PROFILE = {
    'name': '«Агроном-Сад»',
    'ind': 'Агро',
    'desc': 'Производитель яблок из Липецкой области: интенсивные сады, хранение, сортировка и упаковка урожая; продает яблоки в федеральных сетях под брендом «Собрано в саду». Юрлицо — ООО «Агроном-Сад».',
    'kpi': [],
    'legal_short': 'ООО «Агроном-Сад»',
}
KEYS = ['агроном-сад', 'агроном сад']
base = json.load(open(P, encoding='utf-8'))  # читаем прямо перед записью
assert CID not in base['companies'], 'профиль уже есть'
assert CID not in base['match_keys'], 'ключи уже есть'
for cid, ks in base['match_keys'].items():
    assert not set(ks) & set(KEYS), f'ключ занят: {cid}'
for cid, c in base['companies'].items():
    assert 'агроном-сад' not in (c.get('name') or '').lower(), f'близнец: {cid}'
base['companies'][CID] = PROFILE
base['match_keys'][CID] = KEYS
print('добавить профиль', CID, PROFILE['name'])
if '--write' in sys.argv:
    json.dump(base, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('записано')
