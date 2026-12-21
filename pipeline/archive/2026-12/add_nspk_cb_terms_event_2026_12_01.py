# -*- coding: utf-8 -*-
"""Приток 1 декабря 2026: карточке gmru-nspk-privatization (продажа миноритарного
пакета НСПК) дописан этап переговоров — Эльвира Набиуллина на форуме ВТБ «Россия
зовет!» назвала, чем ЦБ привлекает покупателей (тарифы минус 12% с начала 2027 года,
50% прибыли акционерам), и допустила биржевое размещение вторым этапом (РБК, 01.12.2026;
то же о дивидендах — РИА Новости и ПРАЙМ). Источник добавлен партией
fixes/intake_2026_12_01_nspk.py (поле src).

Запуск: python3 pipeline/add_nspk_cb_terms_event_2026_12_01.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'static', 'data', 'deals_promoted.json')
ID = 'gmru-nspk-privatization'
URL = 'https://www.rbc.ru/finances/01/12/2026/6b0e8ad0e1276171d31a3b7d'
EVENT = {
    'kind': 'negotiations',
    'date': '2026-12-01',
    'title': 'ЦБ назвал условия для инвесторов и допустил IPO',
    'note': 'Эльвира Набиуллина на форуме ВТБ «Россия зовет!» сказала, что с начала 2027 года тарифы НСПК '
            'для банков станут ниже на 12%, а в дивидендной политике компании ЦБ готовится закрепить: '
            'половина прибыли идет акционерам. Пакет сначала продадут участникам рынка, а следующим шагом '
            'регулятор допускает выход НСПК на биржу, как это было с Московской биржей.',
    'source': ['РБК', URL],
}


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитываем прямо перед записью
    card = next(d for d in data['deals'] if d['id'] == ID)
    events = card.setdefault('events', [])
    if any(e.get('date') == EVENT['date'] and e.get('title') == EVENT['title'] for e in events):
        print('Уже записано.')
        return
    assert events and events[-1]['date'] == '2026-11-27', events[-1:]
    assert card['status'] == 'Обсуждается', card['status']
    events.append(EVENT)
    if write:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
