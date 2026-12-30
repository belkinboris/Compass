# -*- coding: utf-8 -*-
"""Карточка gddbebff2 (Akzo Nobel продала российские компании) — третий круг второго чтения,
18 декабря 2026.

eco.context: временное управление компаниями Akzo Nobel уже прекращено — прошедшее время.
law.struct: о Panter B.V. сказано прямо, что ее принадлежность и судьба доли не раскрыты.

Запуск: python3 pipeline/ingest/review.py --write
"""
import importlib.util
import os

ID = 'gddbebff2'
_D = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(_D, name + '.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return {f['field']: f for f in m.FIXES if f['id'] == ID}


_V = _load('zzzzv_second_reading_2026_12_18_gddbebff2')
_W = _load('zzzzw_second_reading_2026_12_18_gddbebff2_b')

C_OLD = _V['eco.context']['new']
A = ('АО «Развитие строительных активов», временный управляющий российскими компаниями Akzo Nobel, управляет '
     'также ООО «Роквул»')
assert C_OLD.count(A) == 1, C_OLD
C_NEW = C_OLD.replace(A, 'АО «Развитие строительных активов», которое до отмены указа было временным управляющим '
                         'российских компаний Akzo Nobel, по-прежнему управляет ООО «Роквул»')

S_OLD = _W['law.struct']['new']
B = 'у которой почти весь уставный капитал, и Panter B.V.'
assert S_OLD.count(B) == 1, S_OLD
S_NEW = S_OLD.replace(B, B + ' Чья компания Panter B.V. и продана ли ее доля, в сообщениях о сделке не сказано.')

FIXES = [
    {'id': ID, 'field': 'eco.context', 'old': C_OLD, 'new': C_NEW, 'quote': _V['eco.context']['quote'],
     'url': _V['eco.context']['url'], 'why': 'второе чтение: управление компаниями Akzo Nobel прекращено — прошедшее время'},
    {'id': ID, 'field': 'law.struct', 'old': S_OLD, 'new': S_NEW, 'quote': _W['law.struct']['quote'],
     'url': _W['law.struct']['url'], 'why': 'второе чтение: принадлежность Panter B.V. источники не называют — сказано прямо'},
]
