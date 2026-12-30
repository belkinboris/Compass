# -*- coding: utf-8 -*-
"""Карточка gbdbb72e9: текст `extra`, `eco.context` и `law.struct` после двух кругов второго
чтения 4 декабря 2026 (во втором круге: прежний акционер в выписке ЕГРЮЛ назван прямо —
Российская Федерация в лице Росимущества, 26.08.2025–01.12.2026, data/inbox/fns_cache).

Итоговый текст и цитаты лежат в таблице правок
(`pipeline/ingest/fixes/written_2026_12_04_vm.py`, записи этой карточки): на одно поле
одной карточки — одна запись, поэтому правки приемки и второго чтения сведены туда, а
поле приводится к `new` этой записи здесь. Проверки записи — `review.check`.

Без ключа — сухой прогон; запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
sys.path.insert(0, ROOT)
ID = 'gbdbb72e9'
FIELDS = ('extra', 'eco.context', 'law.struct')
OLD_STARTS = {'extra': ('У «Лесты» и АО «Айти Технологии», которое до недавнего времени',
                        '«Промышленные сооружения», которым с октября 2026 года принадлежит «Леста», теперь владеют и ее'),
              'law.struct': 'С 2 декабря 2026 года единственным акционером АО «Айти Технологии» в ЕГРЮЛ значится',
              'eco.context': 'АО «Айти Технологии» — управляющая компания, зарегистрированная 1 июля 2025 года'}


def main(write):
    import review
    final = {f['field']: f['new'] for f in review.FIXES if f['id'] == ID and f['field'] in FIELDS}
    assert set(final) == set(FIELDS), final.keys()
    path = os.path.join(ROOT, 'static', 'data', 'pending.json')
    data = json.load(open(path, encoding='utf-8'))      # читаем прямо перед записью
    card = [c for c in data['cards'] if c['id'] == ID][0]
    changed = 0
    for field in FIELDS:
        cur = review.get_field(card, field)
        if cur == final[field]:
            continue
        assert cur.startswith(OLD_STARTS[field]), (field, cur)
        review.set_field(card, field, final[field])
        print('%s %s -> %r' % (ID, field, final[field][:90]))
        changed += 1
    if not changed:
        print('уже применено')
        return 0
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(data, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('Записано.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
