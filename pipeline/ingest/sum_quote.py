# -*- coding: utf-8 -*-
"""Сумма карточки против цитаты источника (вынесено из review.py 29 декабря 2026: файл у предела размера)."""
import re

import prose_gate
from estimate_words import ESTIMATE_WORDS, split_bound


def sum_is_supported(new, quote):
    """Сумма — сборка из чисел цитаты по нашему формату, а не дословный кусок.

    «370–430 млн ₽ (по оценке)» не лежит дословно в «могла составить от
    370 млн до 430 млн руб.» — мешают «от…до» и знак рубля, — но каждое ЧИСЛО
    и единица обязаны лежать. Проверяем: все числа нового значения стоят в
    цитате отдельными числами; единица названа (полные «миллиона»/«миллиарда»
    считаются); валюта в цитате названа; пометка «(по оценке)» стоит
    тогда и ТОЛЬКО тогда, когда цитата сама говорит об оценке («оценивает»,
    «могла составить», «по оценке») — записать оценку как факт нельзя, как и
    факт как оценку.

    Валюта — только значком (правило CLAUDE.md): ₽ ПОСЛЕ числа, $ и € ПЕРЕД
    числом — 156 карточек базы уже несут суммы в долларах, и правило обязано
    подтверждать их, а не только рублевую запись."""
    new, problem = split_bound(new, quote)
    if problem:
        return problem
    m = re.match(r'^(?:([$€])\s*)?(\d[\d\s,.]*?)(?:\s*[–—-]\s*(\d[\d\s,.]*?))?\s*'
                 r'(млн|млрд)(?:\s*(₽))?(\s*\(по оценке\))?$', str(new or ''))
    if not m or not (m.group(1) or m.group(5)):
        return ('формат суммы не разобран: ожидается «N[–M] млн|млрд ₽ '
                '[(по оценке)]» или «$/€N[–M] млн|млрд [(по оценке)]»')
    if m.group(1) and m.group(5):
        return 'сумма не может нести знак валюты дважды'
    quote = prose_gate.with_units(quote)
    for num in filter(None, (m.group(2), m.group(3))):
        if not re.search(r'(?<![\d,.])%s(?![\d])' % re.escape(num.strip()), quote):
            return 'числа «%s» нет в цитате' % num.strip()
    unit_rx = {'млн': r'млн|миллион', 'млрд': r'млрд|миллиард'}[m.group(4)]
    if not re.search(unit_rx, quote, re.I):
        return 'в цитате нет «%s»' % m.group(4)
    currency_rx = {'₽': r'руб|₽', '$': r'\$|доллар', '€': r'€|евро'}[m.group(5) or m.group(1)]
    if not re.search(currency_rx, quote, re.I):
        return 'в цитате нет валюты «%s»' % (m.group(5) or m.group(1))
    estimate = bool(ESTIMATE_WORDS.search(quote))
    if m.group(6) and not estimate:
        return 'пометка «(по оценке)» не подтверждена цитатой'
    if not m.group(6) and estimate:
        return 'цитата говорит об оценке — нужна пометка «(по оценке)»'
    return None
