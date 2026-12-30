# -*- coding: utf-8 -*-
"""Приток 4 декабря 2026: два дополнения известных карточек вместо новых.

g139db8c2 (S8 Capital купил долю в «Аквариусе») — к eco.context дописано, сколько новые
акционеры вложили в компанию после покупки (интервью Олега Копицына «Коммерсанту»,
03.12.2026; CNews пересказал). Черновик gd2ff6aab снят: это не новая сделка.

c51d0bb64 (ВТБ собирается купить долю в WB Банке) — событие: размещение допэмиссии
начинается 4 декабря (Интерфакс, РБК, 03.12.2026). Черновики gd4a39c0a, gfb785e50,
g4e958b82 сняты: историю допэмиссии ведет эта карточка.

Источники добавлены партией fixes/intake_2026_12_04_aquarius_vtb.py (поле src).
Запуск: python3 pipeline/append_intake_2026_12_04.py [--write]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(HERE), 'static', 'data', 'deals_promoted.json')

AQ_OLD_TAIL = 'а ключевые посты в компании, по неофициальным данным, заняли его представители.'
AQ_ADD = ('\n\nВ декабре 2026 года генеральный директор «Аквариуса» Олег Копицын сообщил, что новые '
          'акционеры в сумме вложили в компанию больше 10 млрд ₽ и около 65% этих денег понадобилось '
          'в 2025 году — на оборотный капитал и инвестиционные проекты. По его словам, вложения были '
          'оговорены еще при входе инвесторов в капитал, а из прежних акционеров остался только «Сбер».')

VTB_EVENT = {
    'kind': 'negotiations',
    'date': '2026-12-04',
    'title': 'ВТБ начал размещать допэмиссию',
    'note': 'Банк размещает до 6,29 млрд новых акций по 87 рублей вне биржи, без брокера и без '
            'предварительного сбора заявок. Размещение закончится, когда будет продана последняя акция, '
            'но не позже 25 декабря. ВТБ рассчитывает привлечь 300–400 млрд рублей, ближе к нижней '
            'границе; итоговую сумму назовет после завершения.',
    'source': ['Интерфакс', 'https://www.interfax.ru/business/1133231'],
}


def main(write):
    sys.path.insert(0, os.path.join(HERE, 'ingest'))
    import review
    data = json.load(open(BASE, encoding='utf-8'))   # перечитываем прямо перед записью
    cards = {d['id']: d for d in data['deals']}
    changed = 0

    aq = cards['g139db8c2']
    ctx = aq['eco']['context']
    if not ctx.endswith(AQ_ADD):
        assert ctx.endswith(AQ_OLD_TAIL), ctx[-120:]
        # прежний текст записан в FIXES/вычитке: отпечаток — в proofread_absorbed (docs/card_editing.md)
        absorbed = aq.setdefault('proofread_absorbed', {}).setdefault('eco.context', [])
        mark = review.fix_fingerprint(ctx)
        if mark not in absorbed:
            absorbed.append(mark)
        aq['eco']['context'] = ctx + AQ_ADD
        changed += 1

    vtb = cards['c51d0bb64']
    events = vtb['events']
    if not any(e.get('date') == VTB_EVENT['date'] and e.get('title') == VTB_EVENT['title'] for e in events):
        assert events[-1]['date'] == '2026-11-27', events[-1:]
        assert vtb['status'] == 'Обсуждается', vtb['status']
        events.append(VTB_EVENT)
        changed += 1

    print('Правок: %d' % changed)
    if not changed:
        return
    if write:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
