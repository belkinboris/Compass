# -*- coding: utf-8 -*-
"""Вычитка 1 января 2027, партия r0101b: точечные правки прозы, которые таблица FIXES не принимает (заменить
кусок в середине поля, вырезать предложение из поля, у которого уже есть записи приемки и второго чтения).
Было → стало и доказательства — докстрока pipeline/ingest/fixes/reread_2027_01_01_r0101b.py; тексты статей —
data/inbox/triage/sources_2027-01-01_r0101b.json; реестр — pipeline/party_legal_names.py (API-ФНС, 01.01.2027).

Поля-факты (fact_edit_guard.FACT_FIELDS) партия не меняет: только eco.context g9cf55eed и law.struct g0f983067.
Отпечатки прежних записей таблицы — proofread.absorb_fixes.

    python3 pipeline/archive/2027-01/reread_r0101b.py            # сухой прогон
    python3 pipeline/archive/2027-01/reread_r0101b.py --write
"""

BY = 'reread_2027_01_01_r0101b'

# ------------------------------------------------------------------ g9cf55eed (Лорс Мизаев / «Агроном-Сад»)
# 1. «Складывался с 2014 года» — во всех трех статьях комплекс создан в 2014 году: «был сформирован в 2014 году»
#    (Бизнес Журнал. Центр fn_2030369), «„Агроном-Сад“ создали в 2014 году» (newslipetsk fn_2030404), «Комплекс
#    появился в Липецкой области в 2014 году» (lipetsknews 75621).
AS_CTX1_OLD = 'садоводческий комплекс складывался с 2014 года.'
AS_CTX1_NEW = 'садоводческий комплекс создан в 2014 году.'
AS_CTX1_Q = ('Садоводческий комплекс полного цикла, объединяющий интенсивные сады, центр хранения, автоматизированные '
             'линии сортировки и упаковки яблок, был сформирован в 2014 году в Липецкой области.')
# 2. «Ранее она вышла из „Бипласта“: 100% долей купило ООО „ПластКапитал“» — две ошибки. «Ранее» в newslipetsk и
#    lipetsknews — о том, что новость вышла раньше их заметок (29 декабря), а сама продажа «Бипласта» была позже
#    этой сделки: «Агроном-Сад» перешел 24 декабря (ЕГРЮЛ), «Бипласт» — 28 декабря («до 28 декабря 2026 года ей
#    принадлежали все 100% компании», Абирег 120815; карточка g0f983067). Покупатель — акционерное общество, а не
#    ООО: «АО "ПластКапитал" приобрело у Ольги Белявцевой 100% уставного капитала ООО "Бипласт"» (сообщение
#    стороны, Интерфакс 1139548), в реестре — АО "ПЛАСТКАПИТАЛ", ИНН 9703259412 (party_legal_names.py g0f983067);
#    ООО «ПластКапитал» у lipetsknews — ошибка издания (заметка приемки g0f983067).
AS_CTX2_OLD = 'Ранее она вышла из «Бипласта»: 100% долей купило ООО «ПластКапитал».'
AS_CTX2_NEW = 'В конце декабря 2026 года она вышла и из «Бипласта»: 100% долей купило АО «ПластКапитал».'
AS_CTX2_Q = ('АО "ПластКапитал" приобрело у Ольги Белявцевой 100% уставного капитала ООО "Бипласт". … до 28 декабря '
             '2026 года ей принадлежали все 100% компании.')

# ------------------------------------------------------------------ g0f983067 («ПластКапитал» / «Бипласт»)
# «Как устроена сделка» — механика, а не очевидное «стал единственным участником» после покупки 100%
# (WRITING_BRIEF.md, «Задание пишущему»; вопрос placement досье), а «напрямую» нет ни в одном источнике. Покупка
# 100% у Белявцевой стоит в заголовке, строках «Продавец» и «Предмет / доля»; остальное поле без изменений.
PK_STRUCT_CUT = ('АО «ПластКапитал» купило 100% ООО «Бипласт» напрямую у Ольги Белявцевой и стало единственным '
                 'участником общества. ')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _box(c, path):
    head, tail = path.split('.') if '.' in path else (None, path)
    return (c[head] if head else c), tail


def _replace(c, path, old, new):
    import proofread
    box, tail = _box(c, path)
    if new in box[tail] and old not in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(old, new)
    proofread.absorb_fixes(c, {path})
    return 1


def _cut(c, path, cut):
    import proofread
    box, tail = _box(c, path)
    if cut not in box[tail]:
        return 0
    assert box[tail].count(cut) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(cut, '')
    proofread.absorb_fixes(c, {path})
    return 1


def _check_prose(field, new, quote):
    import prose_gate
    bad = prose_gate.prose_problems(new, quote, field)
    assert not bad, (field, bad)


def _apply(data):
    n = 0
    c = _card(data, 'g9cf55eed')
    n += _replace(c, 'eco.context', AS_CTX1_OLD, AS_CTX1_NEW)
    n += _replace(c, 'eco.context', AS_CTX2_OLD, AS_CTX2_NEW)
    c = _card(data, 'g0f983067')
    n += _cut(c, 'law.struct', PK_STRUCT_CUT)
    return n


def _prose_checks():
    _check_prose('eco.context', AS_CTX1_NEW, AS_CTX1_Q)
    _check_prose('eco.context', AS_CTX2_NEW, AS_CTX2_Q)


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
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
