# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приток, приемка), очередь pending.json.

g637f3d90: «Медси» купила по 51% в трех обществах, а профиль предмета у карточки один
(ООО «ПМЛ СМП»). Как у пышечных Ginza (g1c060772) и g7cc7660e: `target_label` перечисляет
все общества — схема, шапка и пост называют все три, а не одно.

Почему не FIXES: `target_label` таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
LABEL = 'ООО «ПМЛ СМП», ООО «Клиника на Варшавской» и ООО «Клиника в Павлово»'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = [d for d in data['cards'] if d['id'] == 'g637f3d90']
    assert card, 'карточки g637f3d90 в очереди нет'
    c = card[0]
    for name in ('ПМЛ СМП', 'Клиника на Варшавской', 'Клиника в Павлово'):
        assert name in str(c.get('asset')), c.get('asset')
    if c.get('target_label') == LABEL:
        print('уже применено')
        return
    assert not c.get('target_label'), c.get('target_label')
    c['target_label'] = LABEL
    print('target_label ->', LABEL)
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
