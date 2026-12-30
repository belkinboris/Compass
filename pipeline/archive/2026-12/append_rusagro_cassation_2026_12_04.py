# -*- coding: utf-8 -*-
"""Приток 4 декабря 2026: карточке g71657c36 (контрольный пакет «Русагро» обращен в
доход государства) дописан итог кассации — Второй кассационный суд общей юрисдикции
оставил решение Хамовнического суда и апелляционное постановление Мосгорсуда без
изменения; защита пойдет в Верховный суд (Интерфакс, 03.12.2026). День заседания
в заметке не назван, поэтому в тексте — день сообщения. Источник добавлен партией
fixes/intake_2026_12_04_rusagro.py (поле src). Черновик-дубль g3bceb6ef снят из очереди.

Запуск: python3 pipeline/append_rusagro_cassation_2026_12_04.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'static', 'data', 'deals_promoted.json')
ID = 'g71657c36'
OLD_TAIL = 'назначил ее рассмотрение на 26 ноября 2026 года (дело № 8Г-34767/2026).'
ADD = (' Кассация оставила решение Хамовнического суда и апелляционное постановление Мосгорсуда '
       'без изменения, а жалобы ответчиков отклонила — об этом стало известно 3 декабря 2026 года. '
       'Адвокаты ответчиков намерены добиваться отмены решения в Верховном суде.')


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитываем прямо перед записью
    card = next(d for d in data['deals'] if d['id'] == ID)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest'))
    import review
    appr = card['law']['appr']
    before = appr[:-len(ADD)] if appr.endswith(ADD) else appr
    assert before.endswith(OLD_TAIL), before[-120:]
    # прежний текст поля записан в FIXES: его отпечаток — в proofread_absorbed (docs/card_editing.md)
    absorbed = card.setdefault('proofread_absorbed', {}).setdefault('law.appr', [])
    mark = review.fix_fingerprint(before)
    if appr.endswith(ADD) and mark in absorbed:
        print('Уже записано.')
        return
    if mark not in absorbed:
        absorbed.append(mark)
    card['law']['appr'] = before + ADD
    print(card['law']['appr'])
    if write:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
