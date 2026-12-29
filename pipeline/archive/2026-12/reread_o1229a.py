# -*- coding: utf-8 -*-
"""Вычитка 29 декабря 2026, партия o1229a: точечные правки прозы и заметка о ИНН, которые таблица FIXES не
принимает (замена слов внутри абзаца, дописка внутри абзаца, accepted_notes). Было → стало и доказательства —
докстрока pipeline/ingest/fixes/reread_2026_12_29_o1229a.py; тексты статей —
data/inbox/triage/sources_2026-12-29_o1229a.json; реестр — pipeline/fns_owners.py и pipeline/party_legal_names.py
(API-ФНС, 29.12.2026, без --write).

Поля-факты (fact_edit_guard.FACT_FIELDS) партия не меняет: только law.struct, eco.context, eco.rationale и
accepted_notes, поэтому fact_edit_guard.log не нужен; fact_edit_guard.unbacked проверяется все равно.

    python3 pipeline/archive/2026-12/reread_o1229a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_o1229a.py --write
"""

# ------------------------------------------------------------------ gmru-vim-poklonka («ВИМ Недвижимость» / «Поклонка плейс»)
# Типографика: ЗПИФ без «комбинированный» (docs/card_parties.md, «ЗПИФ без буквы типа», владелец 02.12.2026).
# Ведомости 01.12.2026: «Закрытый паевой инвестиционный комбинированный фонд «Вим недвижимость» под управлением
# компании «Вим сбережения» приобрел деловой квартал».
VIM_STRUCT_OLD = 'Покупатель — комбинированный ЗПИФ «ВИМ Недвижимость» под управлением «ВИМ Сбережений»'
VIM_STRUCT_NEW = 'Покупатель — ЗПИФ «ВИМ Недвижимость» под управлением «ВИМ Сбережений»'
# Находка inn_missing:buyer: у паевого фонда нет ИНН — он не юрлицо (ст. 10 закона 156-ФЗ «Об инвестиционных
# фондах»: ПИФ — обособленный имущественный комплекс без образования юридического лица); у фонда есть только номер
# регистрации правил доверительного управления, ИНН — у управляющей компании. Так же записано для продавца-ЗПИФ.
VIM_NO_INN = ('ЗПИФ «ВИМ Недвижимость» — паевой инвестиционный фонд, а не юрлицо (ст. 10 закона 156-ФЗ: '
              'имущественный комплекс без образования юридического лица); своего ИНН и записи в ЕГРЮЛ у фонда нет, '
              'есть только регистрационный номер правил доверительного управления. ИНН есть у управляющей компании '
              'АО «ВИМ Сбережения», но сторона сделки — фонд (Ведомости и РИА Недвижимость 01.12.2026: фонд '
              '«приобрел» квартал). Вычитка o1229a, 29.12.2026.')

# ------------------------------------------------------------------ gddbebff2 («Глобал Энерджи» / Akzo Nobel)
# 1. «своими партнерами она называет» — источник говорит безлично, не утверждая, кто называет: Коммерсантъ
#    28.12.2026 «В числе ее партнеров названы «Удоканская медь», «Полюс», «Ростех», СИБУР»; Абирег 29.12.2026
#    «Среди ее партнеров названы «Удоканская медь», «Полюс», «Ростех» и СИБУР».
AKZO_ALP_OLD = 'своими партнерами она называет «Удоканскую медь», «Полюс», «Ростех» и СИБУР.'
AKZO_ALP_NEW = 'среди ее партнеров названы «Удоканская медь», «Полюс», «Ростех» и СИБУР.'
AKZO_ALP_Q = ('Среди ее партнеров названы «Удоканская медь», «Полюс», «Ростех» и СИБУР.')
# 2. Новый факт из источников, добавленных после прошлой вычитки (Коммерсантъ 28.12.2026, Абирег 29.12.2026):
#    «Согласно ЕГРЮЛ, РСА на 28 декабря остается управляющей компанией бывших российских структур Akzo Nobel».
AKZO_RSA_AFTER = 'по-прежнему управляет ООО «Роквул» группы Rockwool A/S.'
AKZO_RSA_ADD = (' По ЕГРЮЛ, на 28 декабря 2026 года оно оставалось управляющей компанией бывших российских '
                'обществ Akzo Nobel.')
AKZO_RSA_Q = ('Согласно ЕГРЮЛ, РСА на 28 декабря остается управляющей компанией бывших российских структур Akzo '
              'Nobel. || 2026')

# ------------------------------------------------------------------ g5a866fd1 (ВТБ / БКС)
# «Цель сделки» начиналась выводом без автора («Покупка БКС позволила бы ВТБ быстро нарастить клиентскую базу» —
# авторская фраза газеты). Вопрос motive: мотив — со сторонами или с названным аналитиком. Коммерсантъ 25.12.2026:
# «Покупателю брокерское направление интересно прежде всего из-за широкой аудитории, поясняет директор Национальной
# ассоциации специалистов финансового планирования Андрей Паранич».
BKS_RAT_OLD = 'Покупка БКС позволила бы ВТБ быстро нарастить клиентскую базу.'
BKS_RAT_NEW = ('Андрей Паранич, директор Национальной ассоциации специалистов финансового планирования, считает, что '
               'покупателя в БКС привлекает прежде всего большая клиентская база.')
BKS_RAT_Q = ('Покупателю брокерское направление интересно прежде всего из-за широкой аудитории, поясняет директор '
             'Национальной ассоциации специалистов финансового планирования Андрей Паранич.')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _replace(c, path, old, new):
    import proofread
    head, tail = path.split('.') if '.' in path else (None, path)
    box = c[head] if head else c
    if new in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(old, new)
    proofread.absorb_fixes(c, {path})
    return 1


def _note(c, kind, key, text):
    box = c.setdefault('accepted_notes', {}).setdefault(kind, {})
    if box.get(key) == text:
        return 0
    assert key not in box, (c['id'], kind, key, box.get(key))
    box[key] = text
    return 1


def _check_prose(field, new, quote):
    import prose_gate
    bad = prose_gate.prose_problems(new, quote, field)
    assert not bad, (field, bad)


def _apply(data):
    n = 0
    c = _card(data, 'gmru-vim-poklonka')
    n += _replace(c, 'law.struct', VIM_STRUCT_OLD, VIM_STRUCT_NEW)
    n += _note(c, 'no_inn', 'buyer', VIM_NO_INN)
    c = _card(data, 'gddbebff2')
    n += _replace(c, 'eco.context', AKZO_ALP_OLD, AKZO_ALP_NEW)
    n += _replace(c, 'eco.context', AKZO_RSA_AFTER, AKZO_RSA_AFTER + AKZO_RSA_ADD)
    c = _card(data, 'g5a866fd1')
    n += _replace(c, 'eco.rationale', BKS_RAT_OLD, BKS_RAT_NEW)
    return n


def _prose_checks():
    _check_prose('eco.context', AKZO_ALP_NEW[0].upper() + AKZO_ALP_NEW[1:], AKZO_ALP_Q)
    _check_prose('eco.context', AKZO_RSA_ADD.strip(), AKZO_RSA_Q)
    _check_prose('eco.rationale', BKS_RAT_NEW, BKS_RAT_Q)


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    _prose_checks()
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок карточек. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок карточек.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
