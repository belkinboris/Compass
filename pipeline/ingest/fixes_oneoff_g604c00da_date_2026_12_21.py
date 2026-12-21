# -*- coding: utf-8 -*-
"""Разовая правка, 21 декабря 2026 (приток, шаг 9), очередь pending.json.

g604c00da (ООО «Мануфактура», Уральская, 17): дата — день записи реестра о новом
владельце, 2 декабря 2026 (карточка общества в СБИС: «С 02.12.26 является
владельцем»; «ДП»: «в начале декабря состав владельцев общества полностью
сменился»), а не день статьи 21 декабря.

Почему не FIXES: review.py ищет в цитате «2 декабря» словами, в реестровой
карточке дата записана цифрами.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
NEW = '2026-12-02'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g604c00da']
    if card['date'] == NEW and card.get('date_basis') == 'registry':
        print('g604c00da date: уже актуально')
        return
    assert card['date'] == '2026-12-21' and not card.get('date_basis'), (card['date'], card.get('date_basis'))
    ev = [e for e in card.get('events') or [] if e.get('kind') == 'closed']
    assert len(ev) == 1 and ev[0]['date'] == '2026-12-21', ev
    print('g604c00da date: 2026-12-21 -> %s; date_basis: registry' % NEW)
    if write:
        card['date'] = ev[0]['date'] = NEW
        card['date_basis'] = 'registry'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)


# --- консультант сделки (список law.adv через FIXES не правится) ---
ADV = ['Консультант сделки', 'Maris', 'Консультант продажи комплекса помещений на Уральской улице, 17.']


def advisor(write):
    data = json.load(open(PENDING, encoding='utf-8'))
    card = {c['id']: c for c in data['cards']}['g604c00da']
    adv = card['law'].get('adv') or []
    if ADV in adv:
        print('g604c00da law.adv: уже актуально')
        return
    assert adv == [], adv
    print('g604c00da law.adv: + Maris')
    if write:
        card['law']['adv'] = [list(ADV)]
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    advisor('--write' in sys.argv)


# --- правки прозы по замечаниям приемки (proofread.py новых имен и чисел не принимает) ---
# Июнь, а не июль: «ДП» 8 июля — «состав владельцев общества сменился в начале июня».
# Район: Maris — «в Василеостровском районе» (Уральская улица — остров Декабристов).
# «вместе 100%»: пять долей по 20%, состав участников сменился полностью (ЕГРЮЛ, 02.12.2026).
# Те же замены сделаны в `new` записей fixes/written_2026_12_21_vm.py.
REPL = {
 'eco.context': [
  ('В июле 2026 года они выкупили доли в ООО «Квадрат»', 'В июне 2026 года они выкупили доли в ООО «Квадрат»'),
  ('Июльскую сделку Сергей Владимиров', 'Ту сделку Сергей Владимиров'),
  ('на Уральской улице, 17, корпус 1, на Васильевском острове',
   'на Уральской улице, 17, корпус 1, в Василеостровском районе Петербурга'),
  ('В корпусе офисы коридорно-кабинетного типа с высокими потолками и автономным отоплением, рядом',
   'В корпусе кабинетные офисы, свое отопление и высокие потолки; рядом')],
 'law.struct': [
  ('получили по 20% в ООО «Мануфактура».', 'получили по 20% в ООО «Мануфактура», вместе 100%.')],
}


def prose(write):
    data = json.load(open(PENDING, encoding='utf-8'))
    card = {c['id']: c for c in data['cards']}['g604c00da']
    n = 0
    for field, pairs in REPL.items():
        sec, key = field.split('.')
        for old, new in pairs:
            if old not in card[sec][key]:   # уже заменено (или поле позже переписано вычиткой)
                continue
            assert card[sec][key].count(old) == 1, (field, old)
            card[sec][key] = card[sec][key].replace(old, new); n += 1
    print('g604c00da проза: замен %d' % n)
    if write and n:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    prose('--write' in sys.argv)


# --- заголовок по замечанию второго чтения: куплены помещения, а не корпус целиком ---
# «ДП»: «В состав лота вошли помещения с офисами коридорно-кабинетного типа»; Maris: «комплекса помещений».
T_OLD = 'Пять частных инвесторов купили ООО «Мануфактура» с корпусом бывшей фабрики имени Желябова'
T_NEW = 'Пять частных инвесторов купили ООО «Мануфактура» с офисами в бывшей фабрике имени Желябова'


def title(write):
    data = json.load(open(PENDING, encoding='utf-8'))
    card = {c['id']: c for c in data['cards']}['g604c00da']
    if card['title'] == T_NEW:
        print('g604c00da title: уже актуально')
        return
    assert card['title'] == T_OLD, card['title']
    print('g604c00da title: -> %s' % T_NEW)
    if write:
        card['title'] = T_NEW
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    title('--write' in sys.argv)
