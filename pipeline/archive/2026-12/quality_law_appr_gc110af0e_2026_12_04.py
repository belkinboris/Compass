# -*- coding: utf-8 -*-
"""Качество 4 декабря 2026, gc110af0e (камчатское пароходство): итог апелляции — в «Согласования».

Помощник нашел, что Приморский краевой суд в январе 2026 года оставил решение в силе
(«Коммерсантъ», https://www.kommersant.ru/doc/8379584, источник добавлен в src через review.py),
но записал факт в extra: review.py не дописывает в law.appr, где числа старого текста
из других статей. Апелляция — место в law.appr; дописка разовым скриптом.

Цитата: «Приморский краевой суд признал законным решение Ленинского районного суда Владивостока
об изъятии имущества чиновников и бизнесменов Камчатского края … Решение суда вступило в силу».

    python3 pipeline/archive/2026-12/quality_law_appr_gc110af0e_2026_12_04.py           # сухо
    python3 pipeline/archive/2026-12/quality_law_appr_gc110af0e_2026_12_04.py --write   # запись
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD_END = 'Иск подан 9 декабря 2024 года.'
ADD = ' В январе 2026 года Приморский краевой суд признал решение законным, и оно вступило в силу.'


def main(write):
    raw = open(DATA, encoding='utf-8').read()          # перечитано прямо перед записью
    data = json.loads(raw)
    d = next(x for x in data['deals'] if x['id'] == 'gc110af0e')
    cur = d['law']['appr']
    if cur.endswith(ADD.strip()):
        print('Уже применено.')
        return 0
    assert cur.endswith(OLD_END), cur[-80:]
    if not write:
        print('Сухой прогон: 1 правка. Запись — с ключом --write.')
        return 0
    d['law']['appr'] = cur + ADD
    with open(DATA, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    print('ЗАПИСАНО: 1 правка.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
