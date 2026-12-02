"""gmru-vim-poklonka: продавец — «ЗПИФ «Бизнес – проспект»» вместо «ЗПИФК …» (владелец, 2 декабря
2026: «Что такое зпифк? Можно просто зпиф оставить»), и снимок этапа «закрыта» получает стороны
из карточки: пост об этапе вышел 2 декабря с «Продавец: не раскрыт», а продавец в источнике назван
(«Ведомости», 1 декабря, по данным Asseto). Владелец: «Измени этот пост в тг раз уж есть продавец».
    python3 pipeline/archive/2026-12/poklonka_seller_zpif.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard  # noqa: E402
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'ЗПИФК «Бизнес – проспект»'
NEW = 'ЗПИФ «Бизнес – проспект»'
URL = 'https://www.vedomosti.ru/realty/articles/2026/12/01/1416881-kompaniya-vim-sberezheniya'
QUOTE = 'По данным сервиса Asseto, продавцом комплекса выступил ЗПИФК «Бизнес – проспект».'
data = json.load(open(DATA, encoding='utf-8'))       # перечитывается прямо перед записью
card = next(d for d in data['deals'] if d['id'] == 'gmru-vim-poklonka')
assert card['seller'] == OLD, card['seller']
assert card['eco']['context'].count(OLD) == 1
ev = next(e for e in card['events'] if e.get('id') == 'gmru-vim-poklonka-closed')
assert ev['snapshot']['seller'] is None
comps = data['companies'] if isinstance(data['companies'], dict) else {c['id']: c for c in data['companies']}
buyer = comps[card['buyer']]['name']
print('seller ->', NEW, '| snapshot buyer ->', buyer)
if '--write' in sys.argv:
    card['seller'] = NEW
    card['eco']['context'] = card['eco']['context'].replace(OLD, NEW)
    fact_edit_guard.log(card, 'seller', NEW, QUOTE, URL, 'owner_chat')
    ev['snapshot']['seller'] = NEW
    ev['snapshot']['buyer'] = buyer
    ev['snapshot_edited'] = {'at': '2026-12-02', 'by': 'owner_chat',
                             'why': 'продавец назван в источнике этапа; пост в канале поправлен'}
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
