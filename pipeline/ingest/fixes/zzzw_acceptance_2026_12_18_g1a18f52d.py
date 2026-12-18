# -*- coding: utf-8 -*-
"""Карточка g1a18f52d (ООО «МЭЩ» / ООО «Спецэнерго») — правки по итогам приемки, 18 декабря 2026.

Сумма: цена не раскрыта, в sum и eco.sum — оценка экспертов из статьи «Делового Петербурга»
с пометкой «(по оценке)» (docs/card_money.md, «Что идет в сумму»). eco.context: снята фраза о
записи о недостоверности 2019 года (касалась прежнего адреса, держалась месяц, к сделке не
относится), «ЖБИ» раскрыто словами. Прежний текст — дневная партия written_2026_12_18_vm.py.
Продавец словами и день события — разовый скрипт fixes_oneoff_g1a18f52d_seller_event_2026_12_18.py.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'g1a18f52d'
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'written_2026_12_18_vm.py')
_s = importlib.util.spec_from_file_location('written_2026_12_18_vm', _p)
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
_W = {f['field']: f for f in _m.FIXES if f['id'] == ID}

Q_EST = 'С учётом обязательств компании, эксперты оценивают сумму сделки в 316–800 млн рублей.'


def _rep(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)


CTX = _W['eco.context']['new']
CTX = _rep(CTX, ' В ЕГРЮЛ у «Спецэнерго» с 2019 года есть запись о недостоверности сведений.', '')
CTX = _rep(CTX, 'своей линией ЖБИ для бетонных блоков подстанций',
           'своей линией железобетонных изделий для бетонных блоков подстанций')

FIXES = [
    {'id': ID, 'field': 'sum', 'old': None, 'new': '316–800 млн ₽ (по оценке)', 'quote': Q_EST,
     'why': 'цена не раскрыта; оценка экспертов с учетом обязательств компании'},
    {'id': ID, 'field': 'eco.sum', 'old': '—', 'new': '316–800 млн ₽ (по оценке)', 'quote': Q_EST,
     'why': 'то же, что в sum'},
    {'id': ID, 'field': 'eco.context', 'old': _W['eco.context']['new'], 'new': CTX,
     'quote': _W['eco.context']['quote'],
     'why': 'приемка: запись 2019 года о прежнем адресе к сделке не относится; сокращение раскрыто'},
]
