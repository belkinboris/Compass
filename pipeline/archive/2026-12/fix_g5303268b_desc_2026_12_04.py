# -*- coding: utf-8 -*-
"""Профиль «Промышленные сооружения» (g5303268b): приемка карточки gbdbb72e9 дописала
«Юрлицо — …» второй раз (в описании оно уже стояло с заглавной «С»), а второе чтение
4 декабря 2026 отметило: «консорциум частных инвесторов» — самоназвание из сообщения
«Лесты», а не установленный факт (владельцы АО скрыты). Первая фраза теперь — что
о компании известно твердо (карточка gd09e0945: «Леста» куплена в октябре 2026).

Без ключа — сухой прогон; запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')

CID = 'g5303268b'
OLD = 'Консорциум частных инвесторов, зарегистрирован в ноябре 2024 года; структура владения не раскрывается, юрлицо — АО «Промышленные Сооружения». Юрлицо — АО «Промышленные сооружения».'
NEW = 'Владелец игровой студии «Леста» с октября 2026 года; общество зарегистрировано в ноябре 2024 года, его владельцы не раскрываются. Юрлицо — АО «Промышленные сооружения».'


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
