# -*- coding: utf-8 -*-
"""Качество 3 декабря 2026: предмет g6e759772 начинался со строчной буквы.

review.py такую правку не берет: смену одного регистра он считает уже примененной
(сравнение без учета регистра). Предмет на карточке и в посте пишется с заглавной.

    python3 pipeline/archive/2026-12/quality_asset_case_g6e759772_2026_12_03.py           # сухо
    python3 pipeline/archive/2026-12/quality_asset_case_g6e759772_2026_12_03.py --write   # запись
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'здание развлекательного центра «Пятый элемент» с земельным участком в Тюмени'
NEW = 'Здание развлекательного центра «Пятый элемент» с земельным участком в Тюмени'


def main(write):
    raw = open(DATA, encoding='utf-8').read()          # перечитано прямо перед записью
    data = json.loads(raw)
    deal = next(d for d in data['deals'] if d['id'] == 'g6e759772')
    if deal.get('asset') == NEW:
        print('Уже применено.')
        return 0
    assert deal.get('asset') == OLD, deal.get('asset')
    if not write:
        print('Сухой прогон: 1 правка. Запись — с ключом --write.')
        return 0
    deal['asset'] = NEW
    with open(DATA, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    print('ЗАПИСАНО: 1 правка.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
