# -*- coding: utf-8 -*-
"""Вычитка 24 декабря 2026, партия k1224b (тексты статей — data/inbox/triage/sources_2026-12-24_k1224b.json;
истории участников — pipeline/party_legal_names.py и pipeline/fns_owners.py <ИНН>, без --write).

Четыре карточки досье, последние ни разу не вычитанные: gdd0de3e8, gcc325315, g0a383a01, g3b409827. Все адреса
src открыты 24 декабря 2026 года (urllib с обычным браузерным User-Agent; посты Telegram — через t.me/s/).
Оригинал РБК к gdd0de3e8 (rbc.ru) скрипту рвет соединение — в src стоит его перепечатка на Рамблере, она открыта.

Было → стало:
gcc325315 («СЗ Селенга» / «Люсиновская 57»): во втором абзаце «Контекста» предложение повторяло построение
  поста «Стройки — и точка» («проект его реконструкции тянется с 2004 года. За это время город не раз передавал
  объект разным инвесторам. На его месте предлагали построить торгово развлекательный центр с кинотеатром и
  апартаментами или открыть центр КВН») — находка near_copy:eco.context, 75% основ в том же порядке; пересказано
  своими словами, факты те же.
gdd0de3e8, g0a383a01, g3b409827 — правок нет: стороны, предмет, дата, статус, доля, согласование и проза
  сверены со статьями и историей участников ЕГРЮЛ.

Таблица FIXES (pipeline/ingest/fixes/reread_2026_12_24_k1224b.py) не заведена: правка прозы — точечной заменой
куска этим скриптом, запись второго чтения этого поля синхронизируется (proofread_absorbed).

Запуск: python3 pipeline/archive/2026-12/reread_k1224b.py [--write]
"""

DAY = '2026-12-24'
BY = 'вычитка k1224b'

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 ('gcc325315', 'eco.context',
  'Реконструкция здания тянется с 2004 года. Город не раз передавал объект инвесторам: здесь планировали торговый '
  'центр с апартаментами, центр КВН, театр пародий Владимира Винокура, в 2013 году — гостиницу.',
  'Проект реконструкции обсуждается с 2004 года, и за это время город несколько раз отдавал площадку новым '
  'инвесторам. Они собирались построить здесь торговый центр с апартаментами, открыть центр КВН или театр пародий '
  'Владимира Винокура, в 2013 году — гостиницу.'),
]


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _get(c, field):
    cur = c
    for p in field.split('.'):
        cur = (cur or {}).get(p)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def _sync_fix_records(data, before):
    """Правка поля мимо таблицы синхронизирует запись тем же коммитом (docs/card_editing.md)."""
    import review
    n = 0
    comps = data.get('companies')
    for fx in review.FIXES:
        if fx.get('id') not in before or fx.get('field') == 'src':
            continue
        old_card, card = before[fx['id']], _card(data, fx['id'])
        if review.already_applied(dict(fx), old_card, comps) and not review.already_applied(dict(fx), card, comps):
            fp = review.fix_fingerprint(fx['new'])
            lst = card.setdefault('proofread_absorbed', {}).setdefault(fx['field'], [])
            if fp not in lst:
                lst.append(fp)
                n += 1
    return n


def _apply(data):
    import copy
    n = 0
    before = {cid: copy.deepcopy(_card(data, cid)) for cid in {e[0] for e in TEXT_EDITS}}
    for cid, field, old, new in TEXT_EDITS:
        c = _card(data, cid)
        cur = _get(c, field) or ''
        if new in cur and old not in cur:
            continue
        assert cur.count(old) == 1, (cid, field, cur[:200])
        _set(c, field, cur.replace(old, new))
        n += 1
    n += _sync_fix_records(data, before)
    return n


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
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
