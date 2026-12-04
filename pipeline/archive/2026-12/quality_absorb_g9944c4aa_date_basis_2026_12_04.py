# -*- coding: utf-8 -*-
"""Качество 4 декабря 2026, g9944c4aa («Принт-Эксперт»): основание даты стало registry.

Запись reading_2026_11_27_printexpert_second.py ставила date_basis None → announcement;
партия reading_2026_12_04_b01.py по ЕГРЮЛ (переход 100% 27.11.2026) сменила его на registry.
Прежняя запись теперь «поле уже другое» — она применена и перекрыта, поэтому ее отпечаток
кладется в proofread_absorbed (docs/card_editing.md: правка поверх записи таблицы
синхронизирует ее отпечатком).

    python3 pipeline/archive/2026-12/quality_absorb_g9944c4aa_date_basis_2026_12_04.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
sys.path.insert(0, ROOT)
from review import fix_fingerprint  # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')


def main(write):
    raw = open(DATA, encoding='utf-8').read()          # перечитано прямо перед записью
    data = json.loads(raw)
    d = next(x for x in data['deals'] if x['id'] == 'g9944c4aa')
    assert d.get('date_basis') == 'registry', d.get('date_basis')
    fp = fix_fingerprint('announcement')
    lst = d.setdefault('proofread_absorbed', {}).setdefault('date_basis', [])
    if fp in lst:
        print('Уже применено.')
        return 0
    if not write:
        print('Сухой прогон: 1 отпечаток. Запись — с ключом --write.')
        return 0
    lst.append(fp)
    with open(DATA, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    print('ЗАПИСАНО: 1 отпечаток.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
