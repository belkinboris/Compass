# -*- coding: utf-8 -*-
"""Вычитка 19 декабря 2026, партия f1219a: правки, которые таблица FIXES не принимает (сумма по оценке экспертов,
кусок прозы, заметки). Было → стало и доказательства — докстрока pipeline/ingest/fixes/reread_2026_12_19_f1219a.py;
тексты статей — data/inbox/triage/sources_2026-12-19_f1219a.json.

    python3 pipeline/archive/2026-12/reread_f1219a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_f1219a.py --write
"""

DAY = '2026-12-19'
BY = 'вычитка f1219a'

# ---------------------------------------------------------------- адреса и цитаты
VED_PROSV = 'https://www.vedomosti.ru/media/articles/2026/12/18/1421858-gk-prosveschenie-priobretaet'
Q_PROSV = ('С учетом потенциального дисконта за бизнес Ultimate Education из-за динамики его финансовых показателей '
           'и снижения спроса в сегменте ДПО он оценил сделку в 2–2,5 млрд руб. … Сумма сделки могла составить '
           '2,5–3 млрд руб., оценивает Царевская-Дякина.')
SUM_PROSV = '2–3 млрд ₽ (по оценке)'

# ---------------------------------------------------------------- факты (поле целиком)
# g61390795: цену стороны не раскрыли; два названных эксперта оценивают цену ЭТОЙ сделки — Сергей Суверов
# (УК «Арикапитал») в 2–2,5 млрд ₽, Наталья Царевская-Дякина в 2,5–3 млрд ₽ («Ведомости», 18.12.2026). Правило
# владельца 18 ноября 2026 (docs/card_money.md, «Что идет в сумму»): оценка цены сделки экспертом с именем — в сумму
# с «(по оценке)», разброс и авторы — в eco.val (там уже стоят оба). Оценки смыкаются на 2,5 млрд ₽ — в сумму общий
# диапазон обеих оценок. sum в карточке отсутствовал (None).
FIELD_EDITS = [
 ('g61390795', 'sum', None, SUM_PROSV, Q_PROSV, VED_PROSV),
 ('g61390795', 'eco.sum', '—', SUM_PROSV, Q_PROSV, VED_PROSV),
]

PLAIN = []
RETRACT = []
SRC_ADD = []

# ---------------------------------------------------------------- проза (кусок поля)
TEXT_EDITS = [
 # g290a0a0e: у АО — акции, а не доля; термин — «обратил в доход государства», не «изъял»
 # (Право.ру 18.12.2026: «Суд удовлетворил требования прокуратуры и обратил в доход государства акции компаний …,
 # включая … банк «Агропромкредит»»; «Коммерсантъ» 8230117: «В качестве третьих лиц выступают 16 компаний, включая
 # … КБ «Агропромкредит»»; WRITING_BRIEF, «Стиль фразы» — термины точно).
 ('g290a0a0e', 'law.struct',
  'Банк «Агропромкредит» вошел в число 16 третьих лиц, а суд изъял долю собственников в нем.',
  'Банк «Агропромкредит» был одним из 16 третьих лиц; его акции суд обратил в доход государства.'),
]

# ---------------------------------------------------------------- профили
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
NOTES = {
 'g61390795': {'checked': {'sum_estimate': (
     'Вычитка f1219a, 19 декабря 2026: сумма «2–3 млрд ₽ (по оценке)» — общий диапазон двух оценок цены этой сделки '
     'названными экспертами в «Ведомостях» 18.12.2026: Сергей Суверов (УК «Арикапитал») — 2–2,5 млрд ₽, Наталья '
     'Царевская-Дякина — 2,5–3 млрд ₽; стороны цену не раскрыли. Заметка приемки «sum пуст» шла мимо правила '
     'владельца 18 ноября 2026 (docs/card_money.md, «Что идет в сумму»). Разбор оценок — в eco.val.')}},
}
DROP_NOTES = []
REGISTRY_ROWS = ()


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _get(c, field):
    cur = c
    for p in field.split('.'):
        if isinstance(cur, list):
            cur = cur[int(p)]
        else:
            cur = (cur or {}).get(p)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for p in parts[:-1]:
        cur = cur[int(p)] if isinstance(cur, list) else cur.setdefault(p, {})
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    elif value is None:
        cur.pop(last, None)
    else:
        cur[last] = value


def _sync_fix_records(data, before):
    """Правка поля мимо таблицы синхронизирует запись тем же коммитом (docs/card_editing.md)."""
    import review
    n = 0
    comps = data.get('companies')
    ids = set(before)
    for fx in review.FIXES:
        if fx.get('id') not in ids or fx.get('field') == 'src':
            continue
        old_card, card = before[fx['id']], _card(data, fx['id'])
        if review.already_applied(dict(fx), old_card, comps) and not review.already_applied(dict(fx), card, comps):
            fp = review.fix_fingerprint(fx['new'])
            lst = card.setdefault('proofread_absorbed', {}).setdefault(fx['field'], [])
            if fp not in lst:
                lst.append(fp)
                n += 1
    return n


def _oneoff_apply(data):
    import copy
    import fact_edit_guard
    n = 0
    ids = ({e[0] for e in FIELD_EDITS} | {e[0] for e in TEXT_EDITS} | set(NOTES) | {e[0] for e in PLAIN}
           | {e[0] for e in DROP_NOTES} | {e[0] for e in SRC_ADD} | {e[0] for e in RETRACT})
    before = {cid: copy.deepcopy(_card(data, cid)) for cid in ids}
    comps = data['companies']
    for pid, field, old, new in PROFILE_EDITS:
        p = comps[pid]
        if p.get(field) == new:
            continue
        assert p.get(field) == old, (pid, field, p.get(field))
        p[field] = new
        n += 1
    for cid, field, old, new, quote, url in FIELD_EDITS:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, copy.deepcopy(new))
        fact_edit_guard.log(c, field, copy.deepcopy(new), quote, url, BY, DAY)
        n += 1
    for cid, field, old, new in PLAIN:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, new)
        n += 1
    for cid, field, value in RETRACT:
        lst = _card(data, cid).setdefault('retracted', {}).setdefault(field, [])
        if value not in lst:
            lst.append(value)
            n += 1
    for cid, label, url in SRC_ADD:
        c = _card(data, cid)
        if not any(u == url for _l, u in c.get('src') or []):
            c.setdefault('src', []).append([label, url])
            n += 1
    for cid, field, old, new in TEXT_EDITS:
        c = _card(data, cid)
        cur = _get(c, field) or ''
        if cur == new or (new and new in cur and (old not in cur or old in new) and cur.count(old) <= new.count(old)) \
                or (not new and old not in cur):
            continue
        assert cur.count(old) == 1, (cid, field, cur[:200])
        _set(c, field, cur.replace(old, new).strip() or ('—' if field.startswith(('eco.', 'law.')) else ''))
        n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    for cid, sect, key in DROP_NOTES:
        an = _card(data, cid).setdefault('accepted_notes', {})
        if key in (an.get(sect) or {}):
            del an[sect][key]
            if not an[sect]:
                del an[sect]
            n += 1
    n += _sync_fix_records(data, before)
    return n


def _registry_block(root):
    """Строки реестра ИНН, которых еще нет (fns_registry.by_company_id)."""
    import importlib
    import sys
    sys.path.insert(0, root + '/pipeline')
    import fns_registry
    importlib.reload(fns_registry)
    have = fns_registry.by_company_id()
    rows = [r for r in REGISTRY_ROWS if r[0] not in have]
    if not rows:
        return ''
    out = ['# Вычитка f1219a — 2026-12-19 (pipeline/archive/2026-12/reread_f1219a.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-19\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


def _oneoff_main(write):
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
    n = _oneoff_apply(data)
    block = _registry_block(root)
    if not n and not block:
        print('Уже применено.')
        return 0
    if n:
        mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
        bad = fact_edit_guard.unbacked(old, data)
        assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок, строк реестра ИНН: %d. Запись — с ключом --write.'
              % (n, block.count('company_id')))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        _oneoff_apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    if block:
        reg = os.path.join(root, 'pipeline', 'fns_registry.py')
        src = open(reg, encoding='utf-8').read()
        anchor = 'def by_company_id('
        assert src.count(anchor) == 1
        with open(reg, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, block + anchor))
    print('ЗАПИСАНО: %d правок, строк реестра ИНН: %d.' % (n, block.count('company_id')))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
