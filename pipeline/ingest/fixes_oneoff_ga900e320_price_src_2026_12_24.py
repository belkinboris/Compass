# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток, второе чтение), очередь pending.json.

ga900e320 («Глоракс», выкуп собственных акций):
- eco.price_per_share = «44,57 ₽ за акцию» (docs/card_money.md, «Цена за акцию»).
  «Коммерсантъ»: «Цена выкупа у несогласных акционеров составляет 44,57 руб. за
  акцию». Почему не FIXES: в цитате «руб.», а поле пишется со знаком ₽.
- подпись источника interfax.ru/business/1037913: заметка июля 2025 года о другом
  выкупе, из нее взято только описание компании — подпись говорит об этом.

Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
PRICE = '44,57 ₽ за акцию'
IF_URL = 'https://www.interfax.ru/business/1037913'
IF_LABEL = 'Интерфакс (о компании, июль 2025)'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['ga900e320']
    assert card['eco'].get('price_per_share') in (None, '—', PRICE), card['eco'].get('price_per_share')
    src = [s for s in card['src'] if s[1] == IF_URL]
    assert len(src) == 1 and src[0][0] in ('Интерфакс', IF_LABEL), src
    changed = card['eco'].get('price_per_share') != PRICE or src[0][0] != IF_LABEL
    print('ga900e320 цена за акцию и подпись источника:', 'правим' if changed else 'уже актуально')
    if changed and write:
        card['eco']['price_per_share'] = PRICE
        src[0][0] = IF_LABEL
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
