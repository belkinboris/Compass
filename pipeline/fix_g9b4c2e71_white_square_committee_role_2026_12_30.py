# -*- coding: utf-8 -*-
"""White Square в карточке `g9b4c2e71` («Т-Технологии» / «Циан»): клиент —
специальный комитет совета директоров «Циана», а не «Циан» вообще.

ОТКУДА ФАКТ. Владелец переслал в тему «Клод» пост фирмы (30.12.2026,
message_id 5476, адрес — в URL): «на счету команды White Square также
консультирование специального комитета Совета директоров Циан в рамках
добровольного предложения «Т-Технологий»». На вопрос «уточнить формулировку?»
владелец ответил «Уточнить» (message_id 5481).

ЧТО ДЕЛАЕМ. Роль строки White Square в `law.adv`: «Юридический консультант
«Циана»» -> «Юридический консультант специального комитета совета директоров
«Циана»»; в пояснении — то же, со ссылкой на сообщение фирмы; пост фирмы — в
`src`. Сторона на карточке остается прежней (имя «Циан» в роли).

ЧЕГО НЕ ДЕЛАЕМ. Строка Б1 не меняется: о себе писала только White Square.

Не через review.py: `law.adv` — элемент списка (docs/card_editing_scripts.md).
Без ключа — сухой прогон, запись по --write.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'g9b4c2e71'
URL = 'https://t.me/whitesquarenews/1743'
SRC = ['White Square (Telegram)', URL]
QUOTE = ('Среди публикуемых сделок за 2026 год на счету команды White Square также '
         'консультирование специального комитета Совета директоров Циан в рамках '
         'добровольного предложения «Т-Технологий»')
OLD_ROLE = 'Юридический консультант «Циана»'
NEW_ROLE = 'Юридический консультант специального комитета совета директоров «Циана»'
OLD_NOTE_HEAD = 'Совет директоров «Циана» привлек фирму к оценке добровольного предложения «Т-Технологий»'
NEW_NOTE = ('Консультировала специальный комитет совета директоров «Циана», который оценивал '
            'добровольное предложение «Т-Технологий» (по сообщению фирмы и пресс-службы «Циана»). '
            'Источники: https://www.kommersant.ru/doc/9145698, ' + URL)


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # читаем прямо перед записью
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal['law']['adv']
    rows = [r for r in adv if r[1] == 'White Square']
    assert len(rows) == 1, 'строк White Square: %d' % len(rows)
    row = rows[0]
    if row[0] == NEW_ROLE and row[2] == NEW_NOTE:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert row[0] == OLD_ROLE, 'роль изменилась, перепроверьте: %r' % row[0]
    assert row[2].startswith(OLD_NOTE_HEAD), 'пояснение изменилось: %r' % row[2]
    assert 'Т-Технологии' in deal['title'] and 'Циан' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('роль:      %r\n        -> %r' % (row[0], NEW_ROLE))
    print('пояснение: %r\n        -> %r' % (row[2], NEW_NOTE))
    print('src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    row[0], row[2] = NEW_ROLE, NEW_NOTE
    if src_new:
        deal['src'].append(SRC)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fix_g9b4c2e71_white_square_committee_role_2026_12_30')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
