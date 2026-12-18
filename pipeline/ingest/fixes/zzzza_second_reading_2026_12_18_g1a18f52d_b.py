# -*- coding: utf-8 -*-
"""Карточка g1a18f52d (ООО «Мосэлектрощит» / ООО «Спецэнерго») — правка по второму кругу второго
чтения, 18 декабря 2026.

eco.context: слова «управляющая структура группы НЭК» об АО «Энергия Инноваций» ни один источник
не подтверждает (реестр называет только участника и долю) — сняты.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'g1a18f52d'
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zzzy_second_reading_2026_12_18_g1a18f52d.py')
_s = importlib.util.spec_from_file_location('zzzy_second_reading_2026_12_18_g1a18f52d', _p)
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_P = {f['field']: f for f in _m.FIXES if f['id'] == ID}

OLD = _P['eco.context']['new']
A = ' — АО «Энергия Инноваций», управляющая структура группы НЭК; акционеров'
assert OLD.count(A) == 1
NEW = OLD.replace(A, ' — АО «Энергия Инноваций»; акционеров')

FIXES = [
    {'id': ID, 'field': 'eco.context', 'old': OLD, 'new': NEW, 'quote': _P['eco.context']['quote'],
     'why': 'второе чтение: характеристика общества не подтверждена источниками'},
]
