# -*- coding: utf-8 -*-
"""Приток 19 декабря 2026, карточка g034e6e72 (акции АО «Уральские заводы» обращены в доход государства).

Не ложится в таблицу FIXES:
  no_parties — изъятие по суду, покупателя и продавца нет (образец gb03ecf13, gf2b576fb);
  status «Обсуждается» -> «Закрыта» — иск удовлетворен полностью 18 декабря 2026 (Ведомости, Коммерсантъ);
               словарь статусов review.py слов «обратил в доход государства» не знает, у прежних
               карточек об изъятии по суду статус тот же.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g034e6e72'
NO_PARTIES = 'Изъятие по решению суда: покупателя и продавца нет, акции перешли государству.'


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
    if c.get('status') != 'Закрыта':
        assert c.get('status') == 'Обсуждается', c.get('status')
        c['status'] = 'Закрыта'
        out.append('status: Обсуждается -> Закрыта')
    print('\n'.join(out) or 'нечего править')
    if '--write' in sys.argv and out:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
