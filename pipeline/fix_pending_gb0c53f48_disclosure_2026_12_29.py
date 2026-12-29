# -*- coding: utf-8 -*-
"""«Медси» / Альфа-Банк (gb0c53f48, в очереди): сообщения сторон о существенных фактах прочитаны
(disclosure.py) — первоисточник доли и дня в источники, цена новых акций «Медси» в «Оценку».

    python3 pipeline/fix_pending_gb0c53f48_disclosure_2026_12_29.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'data', 'pending.json')
BANK = 'https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7728168971&guid=%7B55D4DDC7-48CD-413C-9623-1197C388990A%7D'
MEDSI = 'https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7710641442&guid=%7B634CA5C6-A060-445E-AFD7-305F3567F3B7%7D'
KOMM = 'https://www.kommersant.ru/doc/9165065'
OLD_VAL = ('Цену пакета стороны не назвали. Ориентир — цена новых акций «Медси»: 22 декабря 2026 года совет директоров '
           'установил ее на уровне 1 257,02 ₽ за акцию. Эти акции компания размещает по закрытой подписке.')
NEW = {
    'asset': 'около 2,2% акций «Медси»',
    'eco.share': 'около 2,2% акций АО «Группа компаний «Медси»»',
    'eco.val': ('Цену пакета стороны не назвали. Ориентир — цена, которую совет директоров «Медси» 22 декабря 2026 года '
                'установил для новых акций по закрытой подписке: 1 257,02 ₽ за акцию. По расчету «Компаса», при такой цене '
                'пакет из 1,8 млн акций стоил бы около 2,3 млрд ₽, а вся компания до выпуска новых акций — около 103 млрд ₽.\n\n'
                'В предложении инвесторам перед IPO компания оценена в 8,3x EV/OIBDA 2026 года.'),
    'eco.context': ('В октябре 2026 года Альфа-Банк купил у АФК «Система» первые 4,85% «Медси», сумма не раскрывалась.\n\n'
                    'В начале декабря 2026 года банк вместе с УК «Альфа-Капитал» открыл состоятельным клиентам со статусом '
                    'квалифицированного инвестора покупку акций «Медси» перед IPO. По неофициальным данным, для них отведено '
                    'около 5% акций. IPO «Медси» обсуждается с 2014 года и откладывалось.'),
}
WHY = {'asset': (BANK, '3 977 661 голос / 4,8544% … 5 781 586 голосов / 7,0559%'),
       'eco.share': (BANK, '3 977 661 голос / 4,8544% … 5 781 586 голосов / 7,0559%'),
       'eco.val': (MEDSI, 'определить цену размещения дополнительных обыкновенных акций … размещаемых по закрытой подписке … '
                          '– 1 257 (Одна тысяча двести пятьдесят семь) рублей 02 копейки'),
       'eco.context': (KOMM, 'Альфа-банк совместно с УК «Альфа-Капитал» запустил инвестиционную стратегию по доверительному '
                             'управлению, ориентированную на акции сети клиник «Медси»')}

q = json.load(open(PENDING, encoding='utf-8'))
card = next(c for c in q['cards'] if c['id'] == 'gb0c53f48')
assert card['eco']['val'] in (OLD_VAL, NEW['eco.val']) or card['eco']['val'].startswith('Цену пакета стороны не назвали.')
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), x) for x in ('ingest', 'publish', '')]
import accept_card  # noqa: E402

card['fact_log'] = [f for f in card.get('fact_log') or [] if f.get('by') != 'fix_pending_gb0c53f48']
for field, new in NEW.items():
    box, key = (card, field) if '.' not in field else (card['eco'], field.split('.')[1])
    box[key] = new
    accept_card._absorb_direct_write(card, field, new)
    card['fact_log'].append({'field': field, 'new': new, 'quote': WHY[field][1], 'url': WHY[field][0],
                             'by': 'fix_pending_gb0c53f48', 'date': '2026-12-29'})
card['events'][0]['date'] = '2026-12-25'
have = {s[1] for s in card['src']}
card['src'] += [x for x in (['Раскрытие Альфа-Банка', BANK], ['Раскрытие «Медси»', MEDSI], ['Коммерсантъ', KOMM]) if x[1] not in have]
print(json.dumps({k: card[k] for k in ('asset', 'eco')}, ensure_ascii=False, indent=1), len(card['src']))
if '--write' in sys.argv:
    json.dump(q, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
