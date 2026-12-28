# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 15), очередь pending.json.

gb8e42aa0 («Черкизово» / «Останкино»): владелец утром придержал карточку «может купить»;
днем сделка закрылась, карточка обновлена, владельцу ушел вопрос
`gb8e42aa0-closed-held-2026-12-11` («Снять придержание и показать обновленную карточку?»).
Ответ владельца в консоли (заметка 2029, 14:46 UTC): «Покажи». Снимаем `held`; дальше —
второе чтение и повторный показ (`send_drafts.py --resend`).

Почему не FIXES: служебная отметка очереди, не поле карточки.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['gb8e42aa0']
    assert card['status'] == 'Закрыта', card['status']
    print('gb8e42aa0 held:', 'снимаем' if card.get('held') else 'уже снято')
    if card.get('held') and write:
        assert card['held'] is True
        del card['held']
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
