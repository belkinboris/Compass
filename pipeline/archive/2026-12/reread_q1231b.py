# -*- coding: utf-8 -*-
"""Вычитка 31 декабря 2026, партия q1231b: точечные правки, которые таблица FIXES не принимает (вырезать
предложение из середины поля, переставить предложения, заголовок своей фразой без продавца-частного лица,
описание профиля, заметка приемки). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_31_q1231b.py; тексты статей — data/inbox/triage/sources_2026-12-31_q1231b.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (API-ФНС, 31.12.2026, без --write).

Поле-факт (fact_edit_guard.FACT_FIELDS) партия меняет одно — заголовок g1c9d62dd: для него fact_edit_guard.log(...)
с цитатой «Коммерсанта». Остальное — проза (law.struct, eco.rationale, eco.context), accepted_notes и desc профиля.

    python3 pipeline/archive/2026-12/reread_q1231b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_q1231b.py --write
"""

BY = 'reread_2026_12_31_q1231b'
KOMM_MOT = 'https://www.kommersant.ru/doc/9227283'

# ------------------------------------------------------------------ g1c9d62dd («Моторика» / РРЦ)
# Заголовок: «У Z — только если продавца знает читатель; частное лицо в заголовок не тянуть» (владелец, 9 ноября
# 2026, «Медприбор»; docs/card_title.md, pipeline/title_standard.RULES). Владимир Пашаян — частное лицо, продавец
# остается в строке «Продавец» и в карточке.
MOT_TITLE_OLD = '«Моторика» купила Региональный реабилитационный центр в Ставрополе у Владимира Пашаяна'
MOT_TITLE_NEW = '«Моторика» купила Региональный реабилитационный центр в Ставрополе'
MOT_TITLE_Q = ('Группа «Моторика» выкупила ООО «Региональный реабилитационный центр» (РРЦ), рассказали “Ъ” в '
               'компании. … ООО РРЦ зарегистрировано в 2022 году в Ставрополе.')
# «Как устроена сделка» — механика, а не кто сообщил (вопрос law.struct); то, что закрытие известно со слов
# покупателя, записано в заметке приемки и видно из «В ЕГРЮЛ новый участник еще не записан».
MOT_STRUCT_CUT = ' О сделке известно по сообщению «Моторики».'
# Цель: статья пишет об интересе к расширению, а не о том, что группа уже расширяется (вопрос modality):
# «В самой «Моторике» говорят об интересе к расширению бизнеса именно на юге России в свете роста здесь спроса на
# протезирование и реабилитацию».
MOT_RAT_OLD = '«Моторика» расширяется на юге России: там растет спрос на протезирование и реабилитацию.'
MOT_RAT_NEW = ('«Моторика» объясняет покупку интересом к расширению на юге России, где растет спрос на '
               'протезирование и реабилитацию.')
MOT_RAT_Q = ('В самой «Моторике» говорят об интересе к расширению бизнеса именно на юге России в свете роста здесь '
             'спроса на протезирование и реабилитацию.')
# Заметка приемки отстала: eco.share после второго чтения называет 100% («выкупила ООО «РРЦ»», единственный
# участник по ЕГРЮЛ), а заметка говорит, что размер доли «не назван».
MOT_NOTE_OLD = 'Размер купленной доли не назван — в карточке так и написано.'
MOT_NOTE_NEW = ('Размер доли числом не назван; «выкупила ООО «РРЦ»» при единственном участнике по ЕГРЮЛ записано '
                'как 100% (второе чтение 30.12.2026), заголовок с вычитки q1231b — без имени продавца-частного лица.')

# ------------------------------------------------------------------ gf29a1c64 (фонд Т-Банка / Target AI)
# Решения владельца 31.12.2026 (title, buyer_name — zzzzzzzzzzzzzx_owner_2026_12_31_gf29a1c64_post.py) не трогаются.
# «Как устроена сделка» — механика, а не кто сообщил (вопрос law.struct).
TAI_STRUCT_CUT = ' О закрытии сделки сообщил Т-Банк.'

# ------------------------------------------------------------------ gee5db8cb (ЮМГ / «Семейный доктор»)
# Год основания сети источники называют по-разному: 2001 — «Ведомости» 08.06.2026 («АО «Семейный доктор» было
# основано в 2001 г.») и канал ЮМГ (t.me/emcinvestor/118: «работающая на рынке медицинских услуг с 2001 года»);
# 2002 — Интерфакс 01.11.2025 («работает на рынке медуслуг с 2002 года»), «Коммерсантъ» 8178089 («основана в 2002
# году»), РБК 31.12.2026 («работает на рынке медицинских услуг с 2002 года»). Обе версии рядом (docs/card_prose.md).
SD_CTX_OLD = 'Клиники «Семейного доктора» работают в Москве с 2001 года и рассчитаны'
SD_CTX_NEW = 'Клиники «Семейного доктора» работают в Москве с 2001 года (по другим данным — с 2002 года) и рассчитаны'
SD_CTX_Q = ('АО «Семейный доктор» было основано в 2001 г. … Компания работает на рынке медуслуг с 2002 года')
# «Цель сделки»: первое предложение — мотив (вопрос eco.rationale). Мотив, названный ЮМГ, ставится первым, сравнение
# сегментов («Сеть работает в массовом сегменте, тогда как EMC — в премиальном», «Коммерсантъ» 8231432) — вторым;
# слова не меняются.
SD_RAT_OLD = ('«Семейный доктор» лечит массового пациента, ЕМС — премиального. Своей целью ЮМГ называет медицинский '
              'бизнес сразу в нескольких ценовых сегментах и профилях и лидерство в частной медицине страны; этой же '
              'стратегией она объясняет и выкуп остатка акций.')
SD_RAT_NEW = ('Своей целью ЮМГ называет медицинский бизнес сразу в нескольких ценовых сегментах и профилях и '
              'лидерство в частной медицине страны; этой же стратегией она объясняет и выкуп остатка акций. '
              '«Семейный доктор» лечит массового пациента, ЕМС — премиального.')

# ------------------------------------------------------------------ g637f3d90 («Медси» / три клиники) — профиль g683338ac
# Описание профиля после сделки устарело («Новая сделка — перечитать описания сторон», docs/company_profiles.md):
# по ЕГРЮЛ (API-ФНС, 7726465249) с 24.12.2026 51% у АО «Группа компаний «Медси»», ООО «Профессиональная медицинская
# лига» участником общества не было; «Входит в сеть ПМЛ» — слова «Медси» о франшизе до сделки (Интерфакс: «приобрела
# у сети «Профессиональная медицинская лига» по 51% в трех юрлицах, через которые она развивала сеть клиник … по
# франшизе»).
PML_DESC_OLD = ('Московское общество, через которое работает клиника по франшизе «Медси» в Чертаново. Входит в сеть '
                '«Профессиональная медицинская лига». Юрлицо — ООО «ПМЛ СМП».')
PML_DESC_NEW = ('Московское общество, через которое работает клиника «Медси» в Чертаново. Клинику открыла по франшизе '
                '«Медси» сеть «Профессиональная медицинская лига»; с декабря 2026 года 51% общества у «Медси». '
                'Юрлицо — ООО «ПМЛ СМП».')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _box(c, path):
    head, tail = path.split('.') if '.' in path else (None, path)
    return (c[head] if head else c), tail


def _replace(c, path, old, new, absorb=True):
    import proofread
    box, tail = _box(c, path)
    if box[tail] == new or (new in box[tail] and old not in box[tail]):
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(old, new)
    if absorb:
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


def _title(c, old, new, quote, url):
    import fact_edit_guard
    import proofread
    if c['title'] == new:
        return 0
    assert c['title'] == old, (c['id'], c['title'])
    c['title'] = new
    proofread.absorb_fixes(c, {'title'})
    fact_edit_guard.log(c, 'title', new, quote, url, BY)
    return 1


def _note_replace(c, old, new):
    notes = c['accepted_notes']
    if new in notes['notes']:
        return 0
    assert notes['notes'].count(old) == 1, (c['id'], old)
    notes['notes'] = notes['notes'].replace(old, new)
    return 1


def _desc(data, cid, old, new):
    co = data['companies'][cid]
    if co.get('desc') == new:
        return 0
    assert co.get('desc') == old, (cid, co.get('desc'))
    co['desc'] = new
    return 1


def _check_prose(field, new, quote, allowed=()):
    import prose_gate
    bad = [b for b in prose_gate.prose_problems(new, quote, field) if b not in allowed]
    assert not bad, (field, bad)


def _apply(data):
    n = 0
    c = _card(data, 'g1c9d62dd')
    n += _title(c, MOT_TITLE_OLD, MOT_TITLE_NEW, MOT_TITLE_Q, KOMM_MOT)
    n += _cut(c, 'law.struct', MOT_STRUCT_CUT)
    n += _replace(c, 'eco.rationale', MOT_RAT_OLD, MOT_RAT_NEW)
    n += _note_replace(c, MOT_NOTE_OLD, MOT_NOTE_NEW)
    c = _card(data, 'gf29a1c64')
    n += _cut(c, 'law.struct', TAI_STRUCT_CUT)
    c = _card(data, 'gee5db8cb')
    n += _replace(c, 'eco.context', SD_CTX_OLD, SD_CTX_NEW)
    n += _replace(c, 'eco.rationale', SD_RAT_OLD, SD_RAT_NEW)
    n += _desc(data, 'g683338ac', PML_DESC_OLD, PML_DESC_NEW)
    return n


def _prose_checks():
    _check_prose('eco.rationale', MOT_RAT_NEW, MOT_RAT_Q)
    _check_prose('eco.context', '(по другим данным — с 2002 года)', SD_CTX_Q)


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
