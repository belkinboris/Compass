# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 10а), очередь pending.json.

g9f87ccde (Chevron / «Западная Курна — 2»): текст о том, куда идут деньги от продажи (заблокированный
счет), перенесен в «Форму расчетов» (eco.fin) записью write_card.py; здесь снимается его копия из
eco.fin_context — поле о финансах сторон, а не о расчетах по сделке (замечание второго чтения).

Почему не FIXES: write_card.py заполненное поле не стирает. Запись eco.fin_context из
fixes/written_2026_12_11_vm.py убрана — иначе таблица возвращала бы поле при каждом запуске review.py.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
HEAD = 'Деньги от продажи активов, не вошедших в сделку'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    eco = {c['id']: c for c in data['cards']}['g9f87ccde']['eco']
    if 'fin_context' not in eco:
        print('g9f87ccde eco.fin_context: уже снято')
        return
    assert eco['fin_context'].startswith(HEAD) and 'заблокированные счета' in eco['fin'], (eco['fin_context'], eco['fin'])
    print('g9f87ccde eco.fin_context: снимаем копию (текст — в eco.fin)')
    if write:
        del eco['fin_context']
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
