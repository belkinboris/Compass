# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, шаг 9), очередь pending.json.

g35a99cfa (ЛСР / здание Минмонтажспецстроя): этап events[0] черновик поставил
днем статьи (9 декабря) и заметкой — обрезанным куском статьи. День закрытия по
«Ведомостям» — 7 декабря (Asseto), заметка переписана своими словами.

g737fd52c («ПР-Лизинг» / портфель «Райффайзен-Лизинга»): первоисточник —
«Коммерсантъ», Frank Media его пересказывает; «Коммерсантъ» ставится первым в src.

Почему не FIXES: элемент списка events[] и порядок src таблицей не правятся.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

OLD_NOTE_HEAD = 'Входящее в группу ЛСР АО «СЗ «ЛСР. Недвижимость-М» стало владельцем'
NOTE_V1 = ('Здание на Большой Садовой перешло к АО «СЗ «ЛСР. Недвижимость-М» из группы ЛСР. День закрытия '
           'сделки — по данным сервиса Asseto; покупку подтвердил представитель ЛСР.')
NOTE = ('Здание на Большой Садовой перешло к АО «СЗ „ЛСР. Недвижимость-М“» из группы ЛСР. День закрытия '
        'сделки — по данным сервиса Asseto; покупку подтвердил представитель ЛСР.')
KOMM = 'https://www.kommersant.ru/doc/9166536'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    cards = {c['id']: c for c in data['cards']}
    changed = 0
    ev = cards['g35a99cfa']['events'][0]
    assert ev['kind'] == 'closed' and ev['date'] in ('2026-12-09', '2026-12-07'), ev
    assert ev['note'].startswith(OLD_NOTE_HEAD) or ev['note'] in (NOTE, NOTE_V1), ev['note']
    if ev['date'] != '2026-12-07' or ev['note'] != NOTE:
        ev['date'], ev['note'] = '2026-12-07', NOTE
        changed += 1
    src = cards['g737fd52c']['src']
    assert [s[1] for s in src].count(KOMM) == 1, src
    if src[0][1] != KOMM:
        src.sort(key=lambda s: s[1] != KOMM)
        changed += 1
    th = cards['g737fd52c']
    # тема прицепилась к словам о правкомиссии в «Согласованиях», хотя этой сделке согласование не нужно;
    # текст поля переписан, тема снимается (add_themes сам только дописывает)
    assert th.get('themes') in (['Правкомиссия / указ президента'], [], None), th.get('themes')
    if th.get('themes'):
        th['themes'] = []
        changed += 1
    # второе чтение: «Дополнительно» повторяло «Как устроена сделка» и «Согласования»; единственное новое
    # (покупатель подтвердил сделку) перенесено в «Контекст», поле очищается
    OLD_EXTRA = '«ПР-Лизинг» покупает не компанию, а договоры: по 18 договорам лизинга'
    ex = th.get('extra')
    assert ex in (None, '', '—') or ex.startswith(OLD_EXTRA), ex
    if ex and ex != '—':
        assert '«ПР-Лизинг» сделку подтвердил.' in th['eco']['context']
        th['extra'] = '—'
        changed += 1
    # второе чтение, круг 2: в «Оценке и дисконте» ЛСР стояли затраты на реконструкцию, а не оценка
    # здания; они перенесены в «Зачем сделка», поле очищается
    lsr = cards['g35a99cfa']
    val = lsr['eco'].get('val')
    assert val in (None, '', '—') or val.startswith('Цена сделки не раскрывалась. Известны только оценки затрат'), val
    if val and val != '—':
        assert '6,5 млрд ₽' in lsr['eco']['rationale']
        lsr['eco']['val'] = '—'
        changed += 1
    print('изменений: %d' % changed)
    if write and changed:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('записано')


if __name__ == '__main__':
    main('--write' in sys.argv)
