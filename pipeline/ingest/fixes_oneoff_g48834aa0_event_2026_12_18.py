# -*- coding: utf-8 -*-
"""Приток 18 декабря 2026: g48834aa0 (раунд Lork.dev) — событие карточки.

Черновик поставил событие «Переговоры» с обрезанным текстом поста в note.
Источник пишет о раунде как о состоявшемся, статус уже «Закрыта» (review.py):
событие — «Раунд закрыт», note своими словами. Тема «Венчур / раунд».

Без ключа — сухой прогон, запись — с --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g48834aa0'
NOTE = ('Двое частных инвесторов, Виктор Христенко и Борис Курбатов, вместе дали проекту 5 млн ₽; '
        'саму платформу при этом оценили в 50 млн ₽.')
THEME = 'Венчур / раунд'


def main():
    data = json.load(open(PENDING, encoding='utf-8'))
    card = [c for c in data['cards'] if c['id'] == CID]
    assert len(card) == 1, 'карточки нет в очереди'
    card = card[0]
    ev = card['events']
    assert len(ev) == 1 and ev[0]['kind'] == 'negotiations' and ev[0]['note'].endswith('…'), ev
    assert card['status'] == 'Закрыта' and card['type'] == 'Инвестиция'
    ev[0].update(kind='closed', title='Раунд закрыт', note=NOTE)
    if THEME not in card.get('themes', []):
        card.setdefault('themes', []).append(THEME)
    print(json.dumps(ev, ensure_ascii=False, indent=1), card['themes'])
    if '--write' in sys.argv:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('ЗАПИСАНО')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
