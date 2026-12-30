# -*- coding: utf-8 -*-
"""Карточка g1a18f52d (ООО «Мосэлектрощит» / ООО «Спецэнерго») — правка по третьему кругу второго
чтения, 18 декабря 2026.

eco.context: сайт завода место производства не называет — там только адрес компании; фраза о
месте разделена на то, что говорит НЭК, что писала пресса и что стоит на сайте.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'g1a18f52d'
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zzzza_second_reading_2026_12_18_g1a18f52d_b.py')
_s = importlib.util.spec_from_file_location('zzzza_second_reading_2026_12_18_g1a18f52d_b', _p)
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_P = {f['field']: f for f in _m.FIXES if f['id'] == ID}

OLD = _P['eco.context']['new']
A = ('Группа НЭК и «Спецэнерго» называют местом производства Санкт-Петербург (на сайте завода — '
     'ул. Минеральная, 13, лит. А), в прессе упоминался Всеволожск.')
assert OLD.count(A) == 1
NEW = OLD.replace(A, 'Группа НЭК называет местом производства Санкт-Петербург, в прессе упоминался Всеволожск. '
                     'Адрес компании на ее сайте — Санкт-Петербург, ул. Минеральная, 13, лит. А.')

FIXES = [
    {'id': ID, 'field': 'eco.context', 'old': OLD, 'new': NEW, 'quote': _P['eco.context']['quote'],
     'why': 'второе чтение: сайт называет адрес компании, а не место производства'},
]
