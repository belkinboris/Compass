# -*- coding: utf-8 -*-
"""Приток 24 декабря 2026, второе чтение двух карточек очереди (pending.json).

g1f306a4e: первым источником — BigpowerNews (первая публикация сообщения ПСМ); пост канала
  Atomic Capital — обзор рынка, пересказ, уходит в конец списка.
g6f0439e1: почему статус «Закрыта» — в accepted_notes.checked.

    python3 pipeline/archive/2026-12/second_reading_pending_2026_12_24.py [--write]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
data = json.load(open(PENDING, encoding='utf-8'))    # читаем прямо перед записью
by = {c['id']: c for c in data['cards']}
changed = []
c = by['g1f306a4e']
if 'atomic_capital' in c['src'][0][1]:
    assert len(c['src']) == 4
    c['src'] = c['src'][1:] + c['src'][:1]
    changed.append('g1f306a4e: src — BigpowerNews первым')
c = by['g6f0439e1']
chk = c.setdefault('accepted_notes', {}).setdefault('checked', {})
if 'status' not in chk:
    assert c['status'] == 'Закрыта'
    chk['status'] = ('«Закрыта»: ТАСС 24.12.2026 — «ММК приобрел „Металлокомплект-М“» (заголовок; текст не скачивается), '
                     'ММК сообщает о приобретении бизнеса и уже действующем предписании ФАС России, которое выдается '
                     'вместе с согласованием; о будущем закрытии или отлагательных условиях источники не говорят')
    changed.append('g6f0439e1: accepted_notes.checked.status')
print('\n'.join(changed) or 'уже записано')
if '--write' in sys.argv and changed:
    json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Записано.')
