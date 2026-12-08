# -*- coding: utf-8 -*-
"""Профиль g568bd37d (Департамент имущественных отношений ЯНАО), заведен приемкой
карточки ga2768fca 8 декабря 2026: имя с правовой формой (`legal_short`) — у
органа власти оно совпадает с именем, реестр формы не дает; из описания убрана
повторяющая имя фраза «Юрлицо — …».

    python3 pipeline/fix_yanao_dept_profile_2026_12_08.py            # сухой прогон
    python3 pipeline/fix_yanao_dept_profile_2026_12_08.py --write
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'static', 'data', 'deals_promoted.json')
CID = 'g568bd37d'
NAME = 'Департамент имущественных отношений ЯНАО'
TAIL = ' Юрлицо — Департамент имущественных отношений ЯНАО.'


def main(write):
    base = json.load(open(DATA, encoding='utf-8'))   # читается прямо перед записью
    c = base['companies'][CID]
    assert c['name'] == NAME, c['name']
    if c.get('legal_short') == NAME and not c['desc'].endswith(TAIL):
        print('уже применено')
        return
    assert not c.get('legal_short'), c.get('legal_short')
    assert c['desc'].endswith(TAIL), c['desc']
    c['legal_short'] = NAME
    c['desc'] = c['desc'][:-len(TAIL)]
    print('legal_short ->', NAME, '| desc ->', c['desc'])
    if write:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
