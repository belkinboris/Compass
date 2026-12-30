# -*- coding: utf-8 -*-
"""Вычитка 17 декабря 2026, партия d1217a: правки, которые таблица FIXES не принимает (дата годом, описание профиля,
заметки о реестре). Было → стало и доказательства — докстрока pipeline/ingest/fixes/reread_2026_12_17_d1217a.py;
тексты статей — data/inbox/triage/sources_2026-12-17_d1217a.json; реестр — API-ФНС через pipeline/fns_owners.py
(17 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_d1217a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_d1217a.py --write
"""

DAY = '2026-12-17'
BY = 'вычитка d1217a'

# ---------------------------------------------------------------- адреса и цитаты
SABAH = 'https://www.dailysabah.com/business/economy/raiffeisen-fails-in-new-attempt-to-sell-stake-in-russia-sources/amp'
Q_RBI = ('by Reuters Oct 01, 2025 10:34 am Raiffeisen Bank International (RBI) has reportedly failed in another '
         'attempt to sell a stake in its Russian business, two people familiar with the situation said on Wednesday')

# ---------------------------------------------------------------- факты (поле целиком)
# g1b5e8ab8: «2025-10-01» — день заметки Reuters («said on Wednesday»), а не день срыва попытки; дня события
# ни один источник не называет (docs/card_status_dates.md, «Нет дня — только год»).
FIELD_EDITS = [
 ('g1b5e8ab8', 'date', '2025-10-01', '2025', Q_RBI, SABAH),
]
PLAIN = []
RETRACT = []
SRC_ADD = []
TEXT_EDITS = []

# g620a3108 (ЗТКТ): «по 50% у ООО «Деметра-холдинг» и ООО «Доставка морем»» устарело — с 10.12.2026 в головной
# компании МКООО «Тамань Грейн Терминал Холдингс» 51% у «Деметра-Холдинга» и 49% у ООО «Терминал ДМ» (API-ФНС,
# ИНН 3900032297; «Коммерсантъ» 13.12.2026, kommersant.ru/doc/9183785).
PROFILE_EDITS = [
 ('g620a3108', 'desc',
  'Зерновой терминал на Кубани; по 50% у ООО «Деметра-холдинг» и ООО «Доставка морем», купившей в 2023 году долю '
  'Viterra. Юрлицо — ООО «ЗТКТ».',
  'Зерновой терминал в Тамани мощностью 5,5 млн т в год. Головная компания — МКООО «Тамань Грейн Терминал '
  'Холдингс»: с 10 декабря 2026 года 51% у ООО «Деметра-Холдинг», 49% у ООО «Терминал ДМ» (холдинг «Доставка '
  'морем», в 2023 году купивший долю Viterra). Юрлицо — ООО «ЗТКТ».'),
]

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 17 декабря 2026 года (вычитка d1217a): '
NOTES = {
 'mercedes': {'checked': {'registry_owners': REG + (
     'бывшие общества Mercedes-Benz переименованы в «МБ Рус»: ООО «МБ Рус Капитал» (ИНН 7714951614) — 2023-04-18 '
     '«Мерседес-Бенц Мобилити АГ» 99,99% → АО «Автодом» 100%; ООО «МБ Рус Банк» (ИНН 7750004190) — 2023-04-21 '
     'Mercedes-Benz Group AG 100% → АО «Автодом» 100%. Дата 18 апреля в «Как устроена сделка» (Интерфакс по ЕГРЮЛ) '
     'подтверждена. Noerr называет днем закрытия всей сделки 24 апреля, «Автодом» объявил о нем 25 апреля — дата '
     'карточки не тронута (docs/card_status_dates.md, «Источники называют разные даты»).')}},
 'g1b5e8ab8': {'no_profile': {'buyer': (
     'Покупатель не назван: Reuters (перепечатка Daily Sabah, 01.10.2025) пишет, что RBI искал местного покупателя, '
     'и прямо говорит, что не смог установить, с какими потенциальными покупателями шли переговоры («Reuters could '
     'not establish which officials and potential buyers the RBI has talked to»); Интерфакс 30.01.2026 покупателя '
     'тоже не называет. Попытка сорвалась — покупателя нет.')}},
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
    out = ['# Вычитка d1217a — 2026-12-17 (pipeline/archive/2026-12/reread_d1217a.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-17\'},')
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
