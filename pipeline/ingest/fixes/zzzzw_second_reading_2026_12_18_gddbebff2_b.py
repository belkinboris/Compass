# -*- coding: utf-8 -*-
"""Карточка gddbebff2 (Akzo Nobel продала российские компании) — второй круг второго чтения,
18 декабря 2026.

law.struct: абзац о реестре спорил со статусом «Закрыта» — сказано прямо, что о продаже сообщил
продавец, а запись о новых участниках в ЕГРЮЛ на 18 декабря еще не внесена.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'gddbebff2'
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zzzzv_second_reading_2026_12_18_gddbebff2.py')
_s = importlib.util.spec_from_file_location('zzzzv_second_reading_2026_12_18_gddbebff2', _p)
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_P = {f['field']: f for f in _m.FIXES if f['id'] == ID}

OLD = _P['law.struct']['new']
A = 'По данным ЕГРЮЛ на 18 декабря 2026 года, участники обоих ООО прежние: в каждом их двое — '
assert OLD.count(A) == 1
NEW = OLD.replace(A, 'О продаже сообщил продавец, а в ЕГРЮЛ смена владельцев на 18 декабря 2026 года еще не '
                     'записана. Поэтому участники обоих ООО в реестре пока прежние: в каждом их двое — ')
Q_IF = ('Контрагента компания не назвала, в ЕГРЮЛ изменения в структуре владения бывших российских "дочек" '
        'Akzo Nobel на данный момент не отразились.')

FIXES = [
    {'id': ID, 'field': 'law.struct', 'old': OLD, 'new': NEW,
     'quote': _P['law.struct']['quote'] + ' … ' + Q_IF, 'url': _P['law.struct']['url'],
     'why': 'второе чтение: данные реестра спорили со статусом — объяснено, что запись еще не внесена'},
]
