# -*- coding: utf-8 -*-
"""Разовая правка, 28 декабря 2026 (приток): gddbebff2 (ООО «Глобал Энерджи» купило российские
компании Akzo Nobel). enrich.py по статье «Коммерсанта» от 28 декабря записал сумму
«€60 млн (по оценке)». Это не оценка цены сделки, а балансовая оценка продавца: «В отчетности
за третий квартал 2026 года Akzo Nobel классифицировала доли в российских компаниях как
предназначенные для продажи и оценила их стоимость в €60 млн». Карточка это уже объясняет в
eco.val («балансовая оценка продавца, а не цена сделки»), цена не раскрыта. Сумма снимается,
число записывается в retracted.sum, чтобы статья не вернула его
(docs/intake_run_known.md, «Шаг 13: откат значения»).
Без ключа — сухой прогон, запись — --write.
"""
import json, sys, os
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'deals_promoted.json')
VALUE = '€60 млн (по оценке)'
URL = 'https://www.kommersant.ru/doc/9225830'


def main():
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    deal = next(d for d in base['deals'] if d['id'] == 'gddbebff2')
    if not deal.get('sum') and VALUE in (deal.get('retracted') or {}).get('sum', []):
        print('gddbebff2: уже снято')
        return
    assert deal.get('sum') == VALUE, deal.get('sum')
    assert deal['eco'].get('sum') == VALUE, deal['eco'].get('sum')
    deal.pop('sum')
    deal['eco']['sum'] = '—'
    before = len(deal.get('fact_log') or [])
    deal['fact_log'] = [f for f in deal.get('fact_log') or []
                        if not (f.get('field') == 'sum' and f.get('by') == 'enrich' and f.get('url') == URL)]
    assert before - len(deal['fact_log']) == 1
    gone = deal.setdefault('retracted', {}).setdefault('sum', [])
    for v in (VALUE, '€60 млн'):
        if v not in gone:
            gone.append(v)
    print('gddbebff2: sum снята, retracted.sum =', gone)
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
