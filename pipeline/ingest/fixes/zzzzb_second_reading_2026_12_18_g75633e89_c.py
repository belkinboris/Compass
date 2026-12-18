# -*- coding: utf-8 -*-
"""Карточка g75633e89 (здание «Галактики развлечений», торги Росимущества) — правка по третьему
кругу второго чтения, 18 декабря 2026.

eco.context: снято то, что не про эту сделку, — абзац о других лотах тех же торгов и решение по
второму иску (здание изъято по первому решению, в 2025 году).

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'g75633e89'
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zzzz_second_reading_2026_12_18_g75633e89_b.py')
_s = importlib.util.spec_from_file_location('zzzz_second_reading_2026_12_18_g75633e89_b', _p)
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_P = {f['field']: f for f in _m.FIXES if f['id'] == ID}

OLD = _P['eco.context']['new']
A = ('Это решение суд вынес в ноябре 2025 года, а в феврале 2026 года по второму иску обратил в доход '
     'государства имущество еще на 1,3 млрд ₽.')
B = ('\n\nРосимущество продает и другое имущество, полученное по этим искам. Часть лотов продана, в их числе '
     'здание торгового комплекса «Юрьевский» за 68 млн ₽, а на гаражи и автомастерские на улице Линейной '
     'заявок не поступило.')
assert OLD.count(A) == 1 and OLD.endswith(B), OLD
NEW = OLD[:-len(B)].replace(A, 'Это решение суд вынес в ноябре 2025 года.')

FIXES = [
    {'id': ID, 'field': 'eco.context', 'old': OLD, 'new': NEW, 'quote': _P['eco.context']['quote'],
     'why': 'второе чтение: соседние лоты и второй иск — не об этой сделке'},
]
