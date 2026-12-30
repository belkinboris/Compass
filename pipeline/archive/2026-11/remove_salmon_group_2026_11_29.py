# -*- coding: utf-8 -*-
"""Снять карточку g32cfa1d4 (раунд филиппинского финтеха Salmon Group, $140 млн).

Владелец, 29 ноября 2026 (ответ в консоли на вопрос о заголовке): «эту карту надо
убрать в ней недостаточно российского элемента». Инвесторы иностранные (Spice
Expeditions, WashU, Moore), компания филиппинская; российская связь — только
основатели, выходцы из «Тинькофф».

Что делает: убирает карточку из `deals`. Запись в `telegram_posts` остается — это
история канала (пост 213 выходил), публикация не выпустит его повторно; ссылка из
поста откроет ленту сделок. `consumed_urls` остается — приток не соберет карточку
заново. Профиль `g0abf7319` (Salmon Group) не трогаем: профили без разбора не чистим.
Записи FIXES снимает `pipeline/remove_fixes_for_id.py g32cfa1d4 --write` тем же коммитом.

    python3 pipeline/archive/2026-11/remove_salmon_group_2026_11_29.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
REMOVE = {'g32cfa1d4': 'Salmon Group'}


def check(data):
    found = {d['id']: d for d in data['deals'] if d['id'] in REMOVE}
    if not found:
        print('Карточки уже нет в базе.')
        return False
    for cid, expect in REMOVE.items():
        t = str(found[cid].get('title'))
        assert expect in t, (cid, t)
        assert cid not in (data.get('merged') or {}).values(), '%s — цель слияния' % cid
        print('  СНИМАЕМ %s %s' % (cid, t[:70]))
    return True


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))
    if not check(data):
        return 0
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))   # свежий снимок прямо перед записью
    if not check(data):
        return 0
    data['deals'] = [d for d in data['deals'] if d['id'] not in REMOVE]
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО: снято %d.' % len(REMOVE))
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
