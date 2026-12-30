# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаги 6–7 и 16): карточка ge816c5b4
(«Софтэкс» / НКО «Вестерн Юнион ДП Восток») стояла «Согласование получено» с
28 сентября. 8 декабря Финмаркет сообщил о закрытии по данным ЕГРЮЛ; реестр
(pipeline/fns_owners.py 1037739616122 --write) показывает переход 100% доли к
ООО «Софтэкс» (ИНН 3906370038, Калининград) 7 декабря 2026 года. Ворота завели
на новость «Газеты.Ru» вторую карточку g59204de7 — она снимается
drop_pending.py, факты закрытия идут сюда.

Почему не FIXES: этап в events[], проза переписывается (время глагола,
покупатель теперь установлен), заметка accepted_notes.no_profile.buyer.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard   # noqa: E402
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'ge816c5b4'
DAY = '2026-12-07'

FM = ['Финмаркет', 'https://www.finmarket.ru/currency/news/6766150']
GZ = ['Газета.Ru', 'https://www.gazeta.ru/business/news/2026/12/08/29917903.shtml']
EGR = 'https://projectcompass.ru/api/companies/ga8981f42/fns'

Q_FM = ('Wеstern Union закрыла сделку по продаже своей "дочки" в России, свидетельствуют данные ЕГРЮЛ. '
        'Новым владельцем НКО "Вестерн Юнион ДП Восток" стала калининградская IT-компания "Софтэкс".')
Q_EGR = '2026-12-07 | было: КОМПАНИЯ "ФИНАНСОВЫЕ СЛУЖБЫ ВЕСТЕРН ЮНИОН ВОСТОЧНАЯ ЕВРОПА ЛЛК" 100% | стало: ООО "СОФТЭКС" (ИНН 3906370038) 100%'

OLD_TITLE = '«Софтэкс» покупает российскую «дочку» Western Union'
TITLE = '«Софтэкс» купил российскую «дочку» Western Union'
OLD_STATUS, STATUS = 'Согласование получено', 'Закрыта'
OLD_DATE = '2026-09-28'

OLD_STRUCT = ('ООО «Софтэкс» покупает 100% доли НКО у ее владельца — Western Union Financial Services '
              'Eastern Europe LLC.')
STRUCT = ('Калининградское ООО «Софтэкс» купило 100% доли НКО у ее прежнего владельца — Western Union '
          'Financial Services Eastern Europe LLC. В ЕГРЮЛ смена участника записана 7 декабря 2026 года.')

OLD_CTX_TAIL = ('Какой именно «Софтэкс» покупает НКО, в распоряжении не сказано: в ЕГРЮЛ несколько ООО '
                'с таким названием.')
CTX_TAIL = ('Покупатель — калининградское ООО «Софтэкс», зарегистрированное в июле 2018 года. Компания '
            'автоматизирует бизнес-процессы и внедряет ИТ-системы для финансовых организаций, в том числе '
            'автоматизированные банковские системы; за 2025 год она получила 101,6 млн ₽ чистой прибыли. '
            'В распоряжении президента покупатель был назван только по имени, а ООО с таким названием в '
            'ЕГРЮЛ несколько; какое из них стало владельцем НКО, показала запись реестра.')

OLD_NOTE_HEAD = 'ООО «Софтэкс»: в ЕГРЮЛ несколько ООО с таким названием'
NOTE = ('ООО «Софтэкс» — калининградское, ИНН 3906370038 (участник НКО по ЕГРЮЛ с 7 декабря 2026 года; '
        'до закрытия юрлицо установить было нельзя — в ЕГРЮЛ несколько ООО с таким названием). Профиль '
        'еще не заведен: строка реестра ФНС и профиль — отдельным шагом (бэклог).')

EVENT = {
    'kind': 'closed', 'date': DAY, 'title': 'Сделка закрыта',
    'historicalTitle': TITLE,
    'note': ('В ЕГРЮЛ записано, что 100% доли НКО «Вестерн Юнион ДП Восток» перешло от Western Union '
             'Financial Services Eastern Europe LLC к калининградскому ООО «Софтэкс».'),
    'facts': [['Статус', 'Сделка закрыта'],
              ['Покупатель', 'ООО «Софтэкс» (Калининград)'],
              ['Предмет', '100% доли в ООО «НКО «Вестерн Юнион ДП Восток»»']],
    'sources': [list(FM), list(GZ)],
}


def edit(card):
    assert card['title'] in (OLD_TITLE, TITLE), card['title']
    assert card['status'] in (OLD_STATUS, STATUS), card['status']
    assert card['date'] in (OLD_DATE, DAY), card['date']
    assert card['law']['struct'] in (OLD_STRUCT, STRUCT), card['law']['struct']
    ctx = card['eco']['context']
    assert ctx.endswith(OLD_CTX_TAIL) or ctx.endswith(CTX_TAIL), ctx[-200:]
    note = card['accepted_notes']['no_profile']['buyer']
    assert note.startswith(OLD_NOTE_HEAD) or note == NOTE, note
    if card['title'] != TITLE:
        card['title'] = TITLE
        fact_edit_guard.log(card, 'title', TITLE, Q_FM, FM[1], 'intake_oneoff')
    if card['status'] != STATUS:
        card['status'] = STATUS
        fact_edit_guard.log(card, 'status', STATUS, Q_FM, FM[1], 'intake_oneoff')
    if card['date'] != DAY:
        card['date'] = DAY
        fact_edit_guard.log(card, 'date', DAY, Q_EGR, EGR, 'intake_oneoff')
    card['date_basis'] = 'registry'
    card['law']['struct'] = STRUCT
    if ctx.endswith(OLD_CTX_TAIL):
        card['eco']['context'] = ctx[:-len(OLD_CTX_TAIL)] + CTX_TAIL
    card['accepted_notes']['no_profile']['buyer'] = NOTE
    ev = card['events']
    assert [e['kind'] for e in ev][:1] == ['approval'], ev
    if not any(e.get('kind') == 'closed' for e in ev):
        ev.append(json.loads(json.dumps(EVENT, ensure_ascii=False)))
    have = {s[1] for s in card['src']}
    for s in (FM, GZ):
        if s[1] not in have:
            card['src'].append(list(s))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    import proofread
    proofread.absorb_fixes(card, {'title', 'status', 'date', 'law.struct', 'eco.context'})
    print('%s: %s | %s | %s | этапов: %d | источников: %d' % (
        CID, card['title'], card['status'], card['date'], len(card['events']), len(card['src'])))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
