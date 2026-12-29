# -*- coding: utf-8 -*-
"""Вычитка 29 декабря 2026, партия o1229b: правки, которые таблица FIXES не принимает (точечная замена в прозе
«Цели сделки», снятие date_basis, заметки приемки). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_29_o1229b.py; тексты статей — data/inbox/triage/sources_2026-12-29_o1229b.json.

    python3 pipeline/archive/2026-12/reread_o1229b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_o1229b.py --write

Факты (FACT_FIELDS fact_edit_guard) не меняются: «Цель сделки», date_basis и заметки приемки к ним не относятся, поэтому
fact_edit_guard.log здесь не нужен; fact_edit_guard.unbacked всё равно сверяется перед записью.
"""

DAY = '2026-12-29'
BY = 'вычитка o1229b'

# ------------------------------------------------------------------ g44155306 («Т-Технологии» / Selectel)
# Пресс-релиз «Т-Технологий» 29.12.2026 (в src; тот же текст — Коммерсантъ, Frank Media): синергии названы
# «потенциальными» и касаются совместного развития сервисов и вовлеченности клиентов, а не того, что покупатель
# «намерен совместить» инфраструктуру и платформы. Первая половина фразы (рост Selectel за счет синергии — релиз
# Selectel: «Сделка направлена на ускорение роста компании Selectel за счет потенциальной синергии с экосистемой «Т»»)
# верна и остается.
SEL_RAT_OLD = ('покупатель намерен совместить с Selectel инфраструктуру и платформы, включая сервисы для ИИ, и предлагать '
               'корпоративным клиентам продукты обеих компаний.')
SEL_RAT_NEW = ('покупатель видит возможную выгоду в совместном развитии инфраструктурных и платформенных сервисов, включая '
               'сервисы для ИИ, и в том, что корпоративные клиенты станут пользоваться продуктами обеих компаний.')
SEL_RAT_Q = ('Дополнительным стимулом для совместного роста Т-Технологий и Selectel в среднесрочной перспективе также станет '
             'реализация потенциальных синергий в развитии инфраструктурных и платформенных сервисов, в том числе для '
             'работы с ИИ, и в повышении вовлеченности В2В-клиентов в использование продуктов обеих компаний. || Сделка '
             'направлена на ускорение роста компании Selectel за счет потенциальной синергии с экосистемой «Т».')
# Заметка приемки отстала от правки темы «Клод» 29.12.2026 (дата 2026-12-25, date_basis closing по п. 2.9 раскрытия).
SEL_NOTE_OLD = ('Дата 29 декабря 2026 — день сообщения «Т-Технологий» и Selectel (date_basis publication): день перехода '
                'акций не назван.')
SEL_NOTE_NEW = ('Дата 25 декабря 2026 — день перехода акций (п. 2.9 сообщений о существенных фактах «Т-Технологий» и АО '
                '«Селектел» на e-disclosure, date_basis closing); сообщения вышли 29 декабря (вычитка o1229b).')
SEL_NOTE_ADD = (' ООО «СелектелИнвест» (так в проспекте облигаций; оно же ООО «Селектел-Инвест») — подконтрольное АО '
                '«Селектел» общество, администратор программы облигаций, сторона сделки не он (вычитка o1229b).')

# ------------------------------------------------------------------ g15971164 (Филева / S7 Group)
# date_basis «publication» сайт подписывает «— дата сообщения о закрытии», а дата карточки — год 2024 (выход между
# концом 2023 года, когда пакет был у Татьяны Филевой по Forbes/НГС, и декабрем 2024 года — «более двух лет назад»,
# Sostav 15.12.2026); сообщение вышло 15 декабря 2026 года. Подпись неверна — снимается; дата не меняется. Запись
# FIXES, поставившая publication (zzzzzzzzzzr_owner_questions_2026_12_27.py, тогда дата была днем сообщения), чужая —
# не правится, ее отпечаток кладется в proofread_absorbed.
S7_NOTE_OLD = 'дата карточки — день сообщения.'
S7_NOTE_NEW = ('дата карточки — год выхода, 2024, без date_basis: подпись «дата сообщения» у года была бы неверной '
               '(вычитка o1229b).')

# ------------------------------------------------------------------ gfb1e90dc (Parus / склад)
PAR_NOTE_ADD = (' ООО «Агентство Бизнес Новостей» — издатель АБН, названо в подвале страницы, к сделке не относится '
                '(вычитка o1229b).')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _replace(c, path, old, new):
    import proofread
    head, tail = path.split('.') if '.' in path else (None, path)
    box = c[head] if head else c
    if new in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(old, new)
    proofread.absorb_fixes(c, {path})
    return 1


def _notes(c, old=None, new=None, add=None):
    box = c.setdefault('accepted_notes', {})
    text = box.get('notes') or ''
    n = 0
    if old is not None and new not in text:
        assert text.count(old) == 1, (c['id'], text)
        text = text.replace(old, new)
        n += 1
    if add and add.strip() not in text:
        text = text.rstrip() + add
        n += 1
    box['notes'] = text
    return n


def _apply(data):
    import proofread
    n = 0

    c = _card(data, 'g44155306')
    n += _replace(c, 'eco.rationale', SEL_RAT_OLD, SEL_RAT_NEW)
    n += _notes(c, SEL_NOTE_OLD, SEL_NOTE_NEW, SEL_NOTE_ADD)

    c = _card(data, 'g15971164')
    assert c['date'] == '2024', c['date']
    if c.get('date_basis') is not None:
        assert c['date_basis'] == 'publication', c['date_basis']
        del c['date_basis']
        proofread.absorb_fixes(c, {'date_basis'})
        n += 1
    n += _notes(c, S7_NOTE_OLD, S7_NOTE_NEW)

    c = _card(data, 'gfb1e90dc')
    n += _notes(c, add=PAR_NOTE_ADD)
    return n


def _prose_checks():
    import prose_gate
    bad = prose_gate.prose_problems(SEL_RAT_NEW, SEL_RAT_Q, 'eco.rationale')
    assert not bad, bad


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    _prose_checks()
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок карточек. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок карточек.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
