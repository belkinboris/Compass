# -*- coding: utf-8 -*-
"""Профиль g690e043b «Издательский холдинг «Просвещение»» — описание.

Второе чтение карточки g61390795 (18 декабря 2026): в посте строка покупателя
берется из описания профиля, а «издательство учебной литературы и
образовательных платформ» — не по-русски (издательство платформ). Факты те же.

Без ключа — сухой прогон, запись — с --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g690e043b'
OLD = 'Издательство учебной литературы и образовательных платформ для школ.'
NEW = 'Издатель школьных учебников и владелец образовательных онлайн-платформ.'


def main(argv):
    data = json.load(open(DATA, encoding='utf-8'))
    comp = data['companies'][CID]
    if comp['desc'] == NEW:
        print('уже применено')
        return 0
    assert comp['desc'] == OLD, comp['desc']
    print('%s desc: %r -> %r' % (CID, OLD, NEW))
    if '--write' in argv:
        comp['desc'] = NEW
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
