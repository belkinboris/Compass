# -*- coding: utf-8 -*-
"""White Square и Б1 — консультанты «Циана» в карточке `g9b4c2e71`
(«Т-Технологии» собираются купить до 100% «Циана»).

ОТКУДА ФАКТ. «Коммерсантъ», 30.11.2026 (адрес — в SRC), со ссылкой на
пресс-службу «Циана»: совет директоров сформировал специальный комитет для
оценки оферты, «к процессу привлекли юридического и финансового консультантов
— White Square и Б1». Новость пришла притоком как сомнительное сырье
(d27525196), статья прочитана целиком.

ЧТО ДЕЛАЕМ. Две строки в `law.adv` (элемент списка — не через review.py,
docs/card_editing_scripts.md), источник в `src`, цитата в `fact_log`.
Проза `law.appr` — записью FIXES
(pipeline/ingest/fixes/tsian_committee_advisers_2026_11_30.py).

ЧЕГО НЕ ДЕЛАЕМ. `eco.finadv` остается прочерком: финансовый консультант
записан строкой «Команды сделки» с названной стороной, как у geb343fe1.

Запуск:
    python3 pipeline/fix_g9b4c2e71_cian_committee_advisers_2026_11_30.py            # сухой прогон
    python3 pipeline/fix_g9b4c2e71_cian_committee_advisers_2026_11_30.py --write    # запись
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'g9b4c2e71'
URL = 'https://www.kommersant.ru/doc/9145698'
SRC = ['Коммерсантъ', URL]
QUOTE = ('Совет директоров МКПАО «ЦИАН» сформировал специальный комитет для оценки предложения '
         '«Т-Технологий» о выкупе акций компании. К процессу привлекли юридического и финансового '
         'консультантов — White Square и Б1, сообщила пресс-служба ЦИАН.')
NOTE = ('Совет директоров «Циана» привлек фирму к оценке добровольного предложения «Т-Технологий» '
        '(по данным пресс-службы «Циана»). Источник: ' + URL)
ROWS = [['Юридический консультант «Циана»', 'White Square', NOTE],
        ['Финансовый консультант «Циана»', 'Б1', NOTE]]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if all(r in adv for r in ROWS):
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert len(adv) == 1 and adv[0][1] == 'ККМП', 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Т-Технологии' in deal['title'] and 'Циан' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    for r in ROWS:
        print('law.adv += %r' % r)
    print('src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    adv.extend(ROWS)
    if src_new:
        deal['src'].append(SRC)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fix_g9b4c2e71_cian_committee_advisers_2026_11_30')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')  # файл в git кончается переводом строки
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
