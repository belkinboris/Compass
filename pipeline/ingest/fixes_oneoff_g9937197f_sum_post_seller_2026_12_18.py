# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 10, по итогам приемки).

g9937197f (RMP Avia Group / Volga-Dnepr Logistics B.V.):
  * sum и eco.sum — «Не раскрыта» (docs/card_money.md): «Условия сделки не раскрываются.»
    («Коммерсантъ», doc/9186857); покупатель цену тоже не назвал («Einen Kaufpreis nannte RMP Avia
    nicht.», airliners.de);
  * post_seller — «Алексей Исайкин и Сергей Шкляник (по неофициальным данным)»: продавцов называют
    только источники «Ъ» («Продавцами, по данным источников “Ъ”, выступили основатель группы
    «Волга-Днепр» Алексей Исайкин и его деловой партнер Сергей Шкляник»), покупатель говорит о
    «бывших владельцах группы». Поле читает pipeline/publish/deal_lines.py; seller не меняется.

Почему не FIXES: review.already_applied считает None, «—» и «Не раскрыта» одним пустым значением и
запись о сумме не применяет; post_seller с оговоркой не лежит в цитате дословно.
Карточка ищется и в очереди, и в базе. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SELLER = 'Алексей Исайкин и Сергей Шкляник'
POST_SELLER = SELLER + ' (по неофициальным данным)'
EMPTY = (None, '', '—')


def main(write):
    for name in ('pending.json', 'deals_promoted.json'):
        path = os.path.join(ROOT, 'static', 'data', name)
        data = json.load(open(path, encoding='utf-8'))   # перечитано прямо перед записью
        for card in data.get('cards') or data.get('deals') or []:
            if card.get('id') != 'g9937197f':
                continue
            eco = card.setdefault('eco', {})
            if (card.get('sum'), eco.get('sum'), card.get('post_seller')) == ('Не раскрыта', 'Не раскрыта', POST_SELLER):
                print('g9937197f sum, eco.sum, post_seller: уже актуально')
                return 0
            assert card.get('sum') in EMPTY + ('Не раскрыта',), card.get('sum')
            assert eco.get('sum') in EMPTY + ('Не раскрыта',), eco.get('sum')
            assert card.get('seller') == SELLER and card.get('post_seller') in (None, POST_SELLER), card.get('post_seller')
            print('%s g9937197f: sum %r -> «Не раскрыта»; eco.sum %r -> «Не раскрыта»; post_seller %r -> %r'
                  % (name, card.get('sum'), eco.get('sum'), card.get('post_seller'), POST_SELLER))
            if write:
                card['sum'] = 'Не раскрыта'
                eco['sum'] = 'Не раскрыта'
                card['post_seller'] = POST_SELLER
                json.dump(data, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                print('Записано.')
            return 0
    print('карточка не найдена')
    return 1


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
