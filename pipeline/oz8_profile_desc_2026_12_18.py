# -*- coding: utf-8 -*-
"""Разовая правка 18 декабря 2026: описание профиля АО «Оз8» (gac82e456).

Второе чтение карточки ge938abde: «производитель парфюмерии и косметики» — это вид деятельности
по ЕГРЮЛ, о производстве не пишет ни один источник; строка «Покупатель» в посте выдавала
реестровую запись за факт. Без ключа — сухой прогон, запись по --write.
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'static', 'data', 'deals_promoted.json')
OLD = ('Петербургский производитель парфюмерии и косметики. Юрлицо — АО «ОЗ8», зарегистрировано '
       'в декабре 2024 года в Санкт-Петербурге.')
NEW = ('Петербургская компания, по ЕГРЮЛ занимается производством парфюмерии и косметики. '
       'Юрлицо — АО «ОЗ8», зарегистрировано в декабре 2024 года в Санкт-Петербурге.')


def main():
    data = json.load(open(DATA, encoding='utf-8'))   # читаем прямо перед записью
    prof = data['companies']['gac82e456']
    if prof['desc'] == NEW:
        print('уже применено')
        return
    assert prof['desc'] == OLD, prof['desc']
    prof['desc'] = NEW
    print('gac82e456 desc: %s -> %s' % (OLD, NEW))
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')


if __name__ == '__main__':
    main()
