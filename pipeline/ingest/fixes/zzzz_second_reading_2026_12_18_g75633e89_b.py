# -*- coding: utf-8 -*-
"""Карточка g75633e89 (здание «Галактики развлечений», торги Росимущества) — правки по второму
кругу второго чтения, 18 декабря 2026.

eco.val: оценка 2023 года — с датой и про комплекс с участком, а не про проданный лот. law.struct:
сказано, чей указ («президентский указ № 693» — слова «указ президента» словарь тем читает как
разрешение на сделку и возвращает снятую тему). eco.context: у Александра и Андрея Махониных —
та же пометка, что ставит источник.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'g75633e89'
_D = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(_D, name + '.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return {f['field']: f for f in m.FIXES if f['id'] == ID}


_W = _load('written_2026_12_18_vm')
_A = _load('zzzv_acceptance_2026_12_18_g75633e89')
_S = _load('zzzx_second_reading_2026_12_18_g75633e89')

Q_2023 = ('ранее «Галактику развлечений» пытались продать в рамках банкротства прежнего юрлица — в январе 2023 '
          'года комплекс вместе с земельным участком выставляли на торги за 265,2 миллиона рублей')
Q_MARK = 'признаны экстремистами, деятельность запрещена в РФ'


def _rep(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)


VAL = _rep(_W['eco.val']['new'],
           'Ранее, в деле о банкротстве ООО «Реси», это здание вместе с участком 14 тыс. кв. м было оценено '
           'в 265 млн ₽.',
           'В январе 2023 года, в деле о банкротстве ООО «Реси», комплекс вместе с участком 14 тыс. кв. м '
           'оценили в 265 млн ₽.')
STRUCT = _rep(_S['law.struct']['new'], '(указ № 693)', '(президентский указ № 693)')
CTX = _rep(_A['eco.context']['new'], 'среди участников которого были Александр и Андрей Махонины.',
           'среди участников которого были Александр и Андрей Махонины (признаны экстремистами).')

FIXES = [
    {'id': ID, 'field': 'eco.val', 'old': _W['eco.val']['new'], 'new': VAL,
     'quote': _W['eco.val']['quote'] + ' … ' + Q_2023,
     'why': 'второе чтение: дата оценки; оценивали комплекс с участком, а не проданный лот'},
    {'id': ID, 'field': 'law.struct', 'old': _S['law.struct']['new'], 'new': STRUCT,
     'quote': _S['law.struct']['quote'], 'why': 'второе чтение: чей указ'},
    {'id': ID, 'field': 'eco.context', 'old': _A['eco.context']['new'], 'new': CTX,
     'quote': _A['eco.context']['quote'] + ' … ' + Q_MARK,
     'why': 'пометка у названных людей — как в источнике'},
]
