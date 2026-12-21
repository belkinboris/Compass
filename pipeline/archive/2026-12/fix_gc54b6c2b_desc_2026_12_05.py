# -*- coding: utf-8 -*-
"""Профиль АО «Плаза Групп» (gc54b6c2b), заведен приемкой карточки gb276639b 5 декабря 2026.

Второе предложение описания начиналось с имени в кавычках («АО «Плаза Групп»
зарегистрировано…»), и строка поста брала его вместо первого: выходило «Покупатель:
АО «Плаза Групп» зарегистрировано в марте 2024 года в Новоселье.» Имя из второго
предложения убрано, юрлицо названо реестровой пометкой, которую пост в строку не берет.

Без ключа — сухой прогон; запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')

CID = 'gc54b6c2b'
OLD = ('Компания из Ленинградской области, по реестру занимается управленческим консультированием. '
       'АО «Плаза Групп» зарегистрировано в марте 2024 года в Новоселье.')
NEW = ('Компания из Ленинградской области, по реестру занимается управленческим консультированием. '
       'Зарегистрирована в марте 2024 года в Новоселье. Юрлицо — АО «Плаза Групп».')


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))
    comp = data['companies'][CID]
    if comp['desc'] == NEW:
        print('уже применено')
        return 0
    assert comp['desc'] == OLD, comp['desc']
    print('%s: desc -> %r' % (CID, NEW))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    comp = data['companies'][CID]
    assert comp['desc'] == OLD, comp['desc']
    comp['desc'] = NEW
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('Записано.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
