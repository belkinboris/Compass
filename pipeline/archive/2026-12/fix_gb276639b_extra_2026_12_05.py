# -*- coding: utf-8 -*-
"""gb276639b («Плаза Групп» / «Ланта», очередь): второе чтение — «Дополнительно»
целиком повторяет другие поля (единственный участник, третья попытка, 49% ниже
начальной, вторая жалоба). Поле снимается; запись о нем убрана из
fixes/written_2026_12_05_vm.py.

Без ключа — сухой прогон, запись — --write."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'gb276639b'
OLD = ('Долю купил единственный допущенный участник торгов с третьей попытки продажи, '
       'по цене на 49% ниже начальной. Исход второй жалобы на действия ПСБ неизвестен.')


def main():
    data = json.load(open(PENDING, encoding='utf-8'))      # читаем прямо перед записью
    card = next(c for c in data['cards'] if c['id'] == ID)
    if 'extra' not in card:
        print('уже снято')
        return
    assert card['extra'] == OLD, card['extra']
    print('extra: снимаем —', OLD)
    if '--write' in sys.argv:
        del card['extra']
        (card.get('proofread_absorbed') or {}).pop('extra', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
