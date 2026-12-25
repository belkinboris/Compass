# -*- coding: utf-8 -*-
"""Разовая правка, 25 декабря 2026 (приемка карточки g5a866fd1 — ВТБ может купить брокера БКС).

У профиля gc2d91a68 («БКС») стояла заглушка «Описание компании пока не добавлено.» — пост канала
и страница компании брали бы ее как есть, а приемка дописала бы к заглушке «Юрлицо — …».
Описание написано по карточке g5a866fd1 (docs/company_profiles.md, «Описание профиля»): род
занятий, год основания, число клиентов, группа, юрлицо. Первое предложение короткое — его берет
пост. Юрлицо — ООО «Компания Брокеркредитсервис», ИНН 5406121446 (раскрытие «Эксперт РА»,
https://raexpert.ru/releases/2026/jul24b); тезка с ИНН 7814705041 — не брокер.

Почему не FIXES и не ответ приемки: review.py правит поля сделок, а ответ приемки задает описание
только новому профилю. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'gc2d91a68'
OLD = 'Описание компании пока не добавлено.'
NEW = ('Крупнейший по выручке российский брокер. Работает с 1995 года, обслуживает более 1,5 млн '
       'клиентов; входит в «БКС Холдинг» вместе с банком, страховой и управляющими компаниями. '
       'Юрлицо — ООО «Компания Брокеркредитсервис».')


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))   # перечитано прямо перед записью
    comp = data['companies'][CID]
    assert comp['name'] == 'БКС', comp['name']
    if comp.get('desc') == NEW:
        print(CID, 'desc: уже актуально')
        return
    assert comp.get('desc') == OLD, comp.get('desc')
    print(CID, 'desc: %r -> %r' % (OLD, NEW))
    if write:
        comp['desc'] = NEW
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
