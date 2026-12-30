# -*- coding: utf-8 -*-
"""Приемка 25 декабря 2026, карточка g5a92ec0e (имущество трех винодельческих компаний в Крыму
национализировано).

Не ложится в таблицу FIXES:
  no_parties — национализация по закону Крыма, покупателя и продавца нет, имущество перешло
               Республике Крым (образец — карточки изъятия по суду: ga60008a8, g034e6e72).

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g5a92ec0e'
NO_PARTIES = 'Национализация по закону Крыма: покупателя и продавца нет, имущество перешло Республике Крым.'


def main():
    with open(PENDING, encoding='utf-8') as f:
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == ID)
    out = []
    if c.get('no_parties') != NO_PARTIES:
        assert not c.get('no_parties') and not c.get('buyer') and not c.get('buyer_name') \
            and not c.get('seller') and not c.get('seller_id'), c
        c['no_parties'] = NO_PARTIES
        out.append('no_parties')
    print('\n'.join(out) or 'нечего править')
    if '--write' in sys.argv and out:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
