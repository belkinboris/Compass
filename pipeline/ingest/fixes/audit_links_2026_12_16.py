# -*- coding: utf-8 -*-
"""Очередь аудита 16 декабря 2026 (рутина «качество», шаг 5): две стороны, записанные текстом,
привязаны к профилям, которые в базе уже есть (имя совпадает дословно).

mercedes   — продавец «Mercedes-Benz Group» → профиль g1eafcea0 (Mercedes-Benz Group, бывшая Daimler AG).
g1b5e8ab8  — предмет «АО «Райффайзенбанк»» → профиль g39cb6128 (Райффайзенбанк, дочерний банк RBI).

Текст карточек не меняется; меняются только ссылки на профили.
Запуск: python3 pipeline/ingest/fixes/audit_links_2026_12_16.py [--write]
"""

CARDS = []
FIXES = []  # правок текста нет; ссылки ставит _oneoff_apply

LINKS = [
    ('mercedes', 'seller', 'Mercedes-Benz Group', 'seller_id', 'g1eafcea0'),
    ('g1b5e8ab8', 'asset', 'АО «Райффайзенбанк»', 'target', 'g39cb6128'),
]


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _oneoff_apply(data):
    n = 0
    for cid, text_field, text, link_field, pid in LINKS:
        assert pid in data['companies'], pid
        c = _card(data, cid)
        if c.get(link_field) == pid:
            continue
        assert not c.get(link_field) and (c.get(text_field) or '').strip() == text, (
            cid, c.get(link_field), c.get(text_field))
        c[link_field] = pid
        n += 1
    return n


def _oneoff_main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _oneoff_apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()
    fresh = json.loads(fresh_raw)
    _oneoff_apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
