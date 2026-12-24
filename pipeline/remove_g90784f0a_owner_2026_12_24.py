# -*- coding: utf-8 -*-
"""Снять с сайта карточку g90784f0a (детский лагерь у санатория «Усть-Качка»).

Владелец 24 декабря 2026 ответил «Снять» на вопрос консоли
g90784f0a-lot-2026-12-01: источник — пересказ частного объявления о продаже,
покупателя нет, о продаже никто не сообщал; такие объявления в базу не берем.
Не дубль — перенаправлять не на что; поста в канале не было (no_post,
telegram_posts[id] пуст), профилей сторон нет. Адрес источника остается в
consumed_urls, чтобы новость не вернулась.

    python3 pipeline/remove_g90784f0a_owner_2026_12_24.py            # сухой прогон
    python3 pipeline/remove_g90784f0a_owner_2026_12_24.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g90784f0a'
URL = 'https://ura.news/news/1053141355'


def main(write=False):
    data = json.load(open(DATA, encoding='utf-8'))   # читается прямо перед записью
    found = [d for d in data['deals'] if d['id'] == CID]
    if not found:
        print('Карточки %s в базе уже нет — делать нечего.' % CID)
        return 0
    card = found[0]
    assert 'Детский лагерь' in card['title'], card['title']
    assert card.get('no_post') is True and not data['telegram_posts'].get(CID), 'пост в канале был'
    assert not (card.get('target') or card.get('seller') or card.get('buyer')), 'есть профили сторон'
    rest = {k: v for k, v in data.items() if k not in ('deals', 'telegram_posts')}
    assert CID not in json.dumps(rest, ensure_ascii=False), 'на карточку есть ссылки вне deals'
    others = [d for d in data['deals'] if d['id'] != CID]
    # Единственное упоминание в чужой карточке — слова в заметке приемки gb50da782
    # («тот же класс, что …»), не ссылка.
    refs = [d['id'] for d in others if CID in json.dumps(d, ensure_ascii=False)]
    assert refs == ['gb50da782'], refs
    print('  СНИМАЕМ %s %s' % (CID, card['title']))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    data['deals'] = others
    data['telegram_posts'].pop(CID, None)
    if URL not in data['consumed_urls']:
        data['consumed_urls'].append(URL)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print('Записано. Сделок в базе: %d.' % len(others))
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
