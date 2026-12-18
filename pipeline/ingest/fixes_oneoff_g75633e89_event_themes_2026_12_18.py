# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, приемка), очередь pending.json.

g75633e89 (здание «Галактики развлечений», торги Росимущества):
1) events[0].note нес подзаголовок статьи 74.RU («Кому достался один из старейших центров
   Челябинска») — это не факт; пересказано своими словами по статье («Итоги торгов подвели в
   среду, 16 декабря.»; «ее признали победителем аукциона»).
2) themes: «Правкомиссия / указ президента» поставлена словарем по словам «указ президента № 693»,
   а это указ об ускоренной продаже госимущества, не разрешение на сделку — снята. Здание изъято
   по иску Генпрокуратуры — тема «Национализация / иск Генпрокуратуры», как у ga402c91b.

Почему не FIXES: review.py не правит элементы events[] и темы только дописывает.
Карточка ищется и в очереди, и в базе: публикация могла ее перенести. Без ключа — сухой прогон.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ID = 'g75633e89'
OLD_NOTE = 'Кому достался один из старейших центров Челябинска'
NEW_NOTE = 'Итоги торгов подведены 16 декабря 2026 года, победитель — Ирина Горбунова.'
BAD = 'Правкомиссия / указ президента'
GOOD = ['Продажа с торгов', 'Национализация / иск Генпрокуратуры']


def main(write):
    for name in ('pending.json', 'deals_promoted.json'):
        path = os.path.join(ROOT, 'static', 'data', name)
        data = json.load(open(path, encoding='utf-8'))   # перечитано прямо перед записью
        for card in data.get('cards') or data.get('deals') or []:
            if card.get('id') != ID:
                continue
            ev = card['events'][0]
            if ev['note'] == NEW_NOTE and card.get('themes') == GOOD:
                print('%s: уже актуально' % ID)
                return 0
            assert len(card['events']) == 1 and ev['kind'] == 'closed', ev
            assert ev['note'] in (OLD_NOTE, NEW_NOTE), ev['note']
            assert set(card.get('themes') or []) <= set(GOOD) | {BAD}, card.get('themes')
            print('%s %s: note -> %r; themes %r -> %r' % (name, ID, NEW_NOTE, card.get('themes'), GOOD))
            if write:
                ev['note'] = NEW_NOTE
                card['themes'] = list(GOOD)
                json.dump(data, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                print('Записано.')
            return 0
    print('карточка не найдена')
    return 1


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
