# -*- coding: utf-8 -*-
"""Вычитка 1 января 2027, партия r0101a: правки, которые таблица FIXES не принимает (дата карточки и дата этапа в
списке events, основание даты, замена фразы внутри абзаца «Как устроена сделка», accepted_notes). Было → стало и
доказательства — докстрока pipeline/ingest/fixes/reread_2027_01_01_r0101a.py; тексты статей и сообщений раскрытия —
data/inbox/triage/sources_2027-01-01_r0101a.json; раскрытие — pipeline/ingest/disclosure.py (лента ПРАЙМ).

Поле-факт: date у ga7020b5e — подтверждено fact_edit_guard.log цитатой раскрытия. Остальное — проза (law.struct),
date_basis, дата этапа и заметка.

Сначала таблица: python3 pipeline/ingest/review.py --write (src), потом:

    python3 pipeline/archive/2027-01/reread_r0101a.py            # сухой прогон
    python3 pipeline/archive/2027-01/reread_r0101a.py --write
"""
BY = 'вычитка r0101a, 01.01.2027'
DAY = '2027-01-01'

# ------------------------------------------------------------------ ga7020b5e («Т-Технологии» / «Точка»)
# 21.12.2026 — день сообщения группы. Раскрытие «Т-Технологий» 21.12.2026 о приобретении 100% АО «Точка»: «Дата
# наступления события (совершения действия)…: 18 декабря 2026 года». День карточки — день сделки
# (docs/card_status_dates.md, «Дата — день события»).
TT_URL = ('https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=2540283195&guid='
          '%7BD8FA4360-5B0A-46AC-B0F2-1D08A3C82F8F%7D')
TT_DATE_OLD, TT_DATE_NEW = '2026-12-21', '2026-12-18'
TT_DATE_Q = ('объявляет о приобретении 100% АО «Точка», одного из крупнейших в России цифровых банков для '
             'предпринимателей. … 2.5. Дата наступления события (совершения действия), а если событие наступает в '
             'отношении третьего лица (действие совершается третьим лицом) - также дата, в которую эмитент узнал или '
             'должен был узнать о наступлении события (совершении действия): 18 декабря 2026 года.')
TT_BASIS_OLD, TT_BASIS_NEW = 'announcement', 'closing'
TT_STRUCT_OLD = '21 декабря 2026 года «Т-Технологии» сообщили, что завершили консолидацию 100% «Точки».'
TT_STRUCT_NEW = 'Покупку 100% «Точки» группа завершила 18 декабря 2026 года, а сообщила о ней 21 декабря.'
TT_STRUCT_Q = (TT_DATE_Q + ' || Москва. 21 декабря. INTERFAX.RU - МКПАО "Т-Технологии" завершило консолидацию 100% '
               'АО "Точка", говорится в сообщении группы')
TT_DISCLOSURE = (
    'сообщения о существенных фактах с 2026-12-07 по 2026-12-28, disclosure.1prime.ru: АО «Точка» (ИНН 9705120864) — 0, '
    'прочитано 0; Группа Т-Технологии (ИНН 2540283195) — 26, прочитано 12; о сделке в них: 21.12.2026 — группа '
    'объявляет о приобретении 100% АО «Точка», дата наступления события — 18 декабря 2026 года (день карточки); '
    '15.12.2026 — совет директоров 14.12.2026 одобрил участие МКПАО «Т-Технологии» в АО «Точка». Цены, долей и '
    'продавцов в сообщениях нет. Вычитка r0101a.')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _replace(c, path, old, new):
    import proofread
    head, tail = path.split('.') if '.' in path else (None, path)
    box = c[head] if head else c
    if new in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, old)
    box[tail] = box[tail].replace(old, new)
    proofread.absorb_fixes(c, {path})
    return 1


def _note(c, kind, key, text):
    box = c.setdefault('accepted_notes', {}).setdefault(kind, {})
    if box.get(key) == text:
        return 0
    assert not box.get(key), (c['id'], kind, key, box.get(key))
    box[key] = text
    return 1


def _date(c, old, new, quote, url):
    import fact_edit_guard
    import proofread
    if c['date'] == new:
        return 0
    assert c['date'] == old, (c['id'], c['date'])
    c['date'] = new
    fact_edit_guard.log(c, 'date', new, quote, url, BY, DAY)
    proofread.absorb_fixes(c, {'date'})
    return 1


def _check_prose(field, new, quote):
    import prose_gate
    bad = prose_gate.prose_problems(new, quote, field)
    assert not bad, (field, new, bad)


def _apply(data):
    import proofread
    n = 0
    c = _card(data, 'ga7020b5e')
    n += _date(c, TT_DATE_OLD, TT_DATE_NEW, TT_DATE_Q, TT_URL)
    if c.get('date_basis') != TT_BASIS_NEW:
        assert c.get('date_basis') == TT_BASIS_OLD, c.get('date_basis')
        c['date_basis'] = TT_BASIS_NEW
        proofread.absorb_fixes(c, {'date_basis'})
        n += 1
    ev = [e for e in c.get('events') or [] if e.get('kind') == 'closed']
    assert len(ev) == 1, ev
    if ev[0]['date'] != TT_DATE_NEW:
        assert ev[0]['date'] == TT_DATE_OLD, ev[0]['date']
        ev[0]['date'] = TT_DATE_NEW
        n += 1
    n += _replace(c, 'law.struct', TT_STRUCT_OLD, TT_STRUCT_NEW)
    n += _note(c, 'checked', 'disclosure', TT_DISCLOSURE)
    return n


def _prose_checks():
    _check_prose('law.struct', TT_STRUCT_NEW, TT_STRUCT_Q)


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
