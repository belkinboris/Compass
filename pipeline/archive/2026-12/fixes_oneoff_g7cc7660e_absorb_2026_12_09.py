# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, 21:20), очередь pending.json.

g7cc7660e: fixes_oneoff_g7cc7660e_meltek_2026_12_09.py дописал абзац к
eco.fin_context поверх записи таблицы FIXES — отпечаток прежнего текста
кладется в proofread_absorbed, иначе review.py считает поле «уже другим»
(docs/card_editing.md). Текст карточки не меняется. Без ключа — сухой прогон.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import review  # noqa: E402

PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
TAIL = '\n\n«Мелтэк» в 2025 году отгрузил'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    c = [d for d in data['cards'] if d['id'] == 'g7cc7660e'][0]
    cur = c['eco']['fin_context']
    assert TAIL in cur, cur
    prior = cur[:cur.index(TAIL)]
    fp = review.fix_fingerprint(prior)
    absorbed = c.setdefault('proofread_absorbed', {}).setdefault('eco.fin_context', [])
    if fp in absorbed:
        print('уже применено')
        return
    absorbed.append(fp)
    print('proofread_absorbed.eco.fin_context +=', fp)
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
