# -*- coding: utf-8 -*-
"""Вычитка 18 декабря 2026, партия e1218a: правки, которые таблица FIXES не принимает (сумма по оценке консультанта,
куски прозы, заметки о реестре). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_18_e1218a.py; тексты статей — data/inbox/triage/sources_2026-12-18_e1218a.json;
реестр — API-ФНС через pipeline/fns_owners.py (18 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_e1218a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_e1218a.py --write
"""

DAY = '2026-12-18'
BY = 'вычитка e1218a'

# ---------------------------------------------------------------- адреса и цитаты
DP_AKV = 'https://www.dp.ru/a/2026/12/07/gruppa-akvilon-kupila-u'
Q_LEHMUS = ('Если исходить из того, что участок с разрешением на строительство стоит до 15 тыс. рублей за м² '
            'продаваемой площади, то есть суммарно около 0,5 млрд рублей, а затраты на социальную инфраструктуру и '
            'сети — примерно по 20 тыс. рублей за м², то при цене продаж 160–170 тыс. рублей за 1 м² сумма выглядит '
            'вполне рыночно. Проектом планировки на этой территории предусмотрен паркинг на 500 машиномест. '
            'Возможно, его также должен будет построить "Аквилон", и эти обязательства могли быть учтены при оценке '
            'сделки')
SUM_AKV = '0,5 млрд ₽ (по оценке)'

# ---------------------------------------------------------------- факты (поле целиком)
# gb2fc85d3: оценка цены участка названным консультантом (Лехмус, Rusland SP) — в сумму с «(по оценке)»
# (docs/card_money.md, «Что идет в сумму», владелец 18 ноября 2026). sum в карточке отсутствовал (None).
FIELD_EDITS = [
 ('gb2fc85d3', 'sum', None, SUM_AKV, Q_LEHMUS, DP_AKV),
 ('gb2fc85d3', 'eco.sum', '—', SUM_AKV, Q_LEHMUS, DP_AKV),
]

# ---------------------------------------------------------------- проза (поле целиком)
# gb2fc85d3 eco.rationale — мотив продавца словами ЦДС («Деловой Петербург», 07.12.2026: «ЦДС давно и успешно
# реализует свои участки с разрешениями на строительство … другим девелоперам, что позволяет диверсифицировать доходы
# компании. Это такой же востребованный товар, как и квартиры», — Наталья Кукушкина).
# g2fef089c eco.rationale — мотива сделки стороны не называли; мнение Орлова об использовании здания — в eco.val.
PLAIN = [
 ('gb2fc85d3', 'eco.rationale', '—',
  'ЦДС давно продает другим девелоперам участки с разрешением на строительство: так компания разнообразит доходы, '
  'объяснила начальник отдела продукта и аналитики ЦДС Наталья Кукушкина. По ее словам, такие участки пользуются '
  'не меньшим спросом, чем квартиры.'),
 ('g2fef089c', 'eco.rationale',
  'Причин сделки стороны не назвали. Антон Орлов из Nikoliers допускает, что офис — не лучшее применение для здания '
  'с таким расположением и видами.',
  '—'),
]
RETRACT = []
SRC_ADD = []

# ---------------------------------------------------------------- проза (кусок поля)
TEXT_EDITS = [
 # gb2fc85d3: ЦДС мотив продажи прокомментировала (статья обновлена после приемки)
 ('gb2fc85d3', 'eco.context', ' О сделке сообщил покупатель; ЦДС ее пока не комментировала.',
  ' О сделке сообщил покупатель.'),
 # gb2fc85d3: РИА Недвижимость по пресс-релизу — «36 тысяч квадратных метров жилой», dp.ru — 37,6 тыс. м²
 ('gb2fc85d3', 'eco.context', 'из них 37,6 тыс. м² — жилье (889 квартир)',
  'из них 37,6 тыс. м² (по другим данным — 36 тыс. м²) — жилье (889 квартир)'),
 # g4acdaa64: даты перехода по API-ФНС (2373002935 — 21.09; 2310176880 — 05.11; 2336018775 — 25.11;
 # 2310231058 — 26.11.2026); состояние реестра после закрытия — в контекст (подсказка досье)
 ('g4acdaa64', 'law.struct',
  'По ЕГРЮЛ доля в заводе МЖБК перешла к «Стройэнергоактиву» 21 сентября, в «Инжтехе» — в первых числах ноября, в '
  '«Инжгеопроме» — 26 ноября 2026 года. По «Мостобурстрою» на 15 декабря 2026 года запись о новом участнике не '
  'внесена. По трем остальным компаниям смена участника по реестру не проверена.',
  'По ЕГРЮЛ 100% завода МЖБК перешли к «Стройэнергоактиву» 21 сентября, «Инжтеха» — 5 ноября, «Красноармейского '
  'ДРСУ» — 25 ноября, «Инжгеопрома» — 26 ноября 2026 года.'),
 # g4acdaa64: API-ФНС 2312274610 («Мостобурстрой») и 2348033930 («Северское ДРСУ») — с 25.02.2026 участник «?»
 ('g4acdaa64', 'eco.context', '40% у Олега Александровича Фролова.',
  '40% у Олега Александровича Фролова. На 18 декабря 2026 года «Стройэнергоактив» еще не записан участником '
  '«Мостобурстроя» и «Северского ДРСУ»; переход «Основы» по реестру не проверен.'),
 # ga37b2764: «Коммерсантъ» 07.12.2026 — «В прошлом году … Выручка сократилась на 6,6%, до 198,27 млн руб.»
 ('ga37b2764', 'eco.target_fin', 'Прошлогодняя выручка «Западнодвинской ЛК» — 198,27 млн ₽',
  'Выручка «Западнодвинской ЛК» за 2025 год — 198,27 млн ₽'),
 # g2fef089c: мнение Орлова перенесено из «Цели сделки» («Деловой Петербург», 07.12.2026: «офисная функция может
 # быть не самым эффективным вариантом использования объекта, отмечает Антон Орлов»)
 ('g2fef089c', 'eco.val', 'около 500 тыс. ₽ и дороже.',
  'около 500 тыс. ₽ и дороже. Он же допускает, что офис — не лучшее применение для здания с таким расположением и '
  'видами.'),
]

# ---------------------------------------------------------------- профили
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 18 декабря 2026 года (вычитка e1218a): '
NOTES = {
 'g4acdaa64': {'checked': {'registry_owners': REG + (
     'ООО «Усть-Лабинский завод МЖБК» (ИНН 2373002935) — до 25.02.2026 Карпенко А. Н. 100%, с 21.09.2026 '
     '«Стройэнергоактив» 100%; ООО «Инжтех» (ИНН 2310176880) — с 05.11.2026 «Стройэнергоактив» 100%; ООО «Инжгеопром» '
     '(ИНН 2310231058) — до 25.02.2026 Фролов О. А. 100%, с 26.11.2026 «Стройэнергоактив» 100%; ООО «Красноармейское '
     'ДРСУ» (ИНН 2336018775) — до 25.02.2026 Афанасенков Н. В. 30%, Афанасенкова Т. В. 20%, Сария (Сердюк) Л. И. 50%, '
     'с 25.11.2026 «Стройэнергоактив» 100%; ООО «Мостобурстрой» (ИНН 2312274610) — до 25.02.2026 Фролов А. А. 60% и '
     'Фролов О. А. 40%, на 18.12.2026 участник не показан; ООО «Северское ДРСУ» (ИНН 2348033930) — до 25.02.2026 '
     'Дорошенко М. А. 100%, на 18.12.2026 участник не показан; «Основа» — ИНН не установлен (сотни одноименных '
     'обществ). Продажа долей государством на торгах, не вход через капитал.')}},
 'gb2fc85d3': {'checked': {'sum_estimate': (
     'Вычитка e1218a, 18 декабря 2026: сумма «0,5 млрд ₽ (по оценке)» — оценка цены участка партнером Rusland SP '
     'Дмитрием Лехмусом («Деловой Петербург», 07.12.2026); стороны цену не раскрыли. Заметка приемки «в сумму не идет» '
     'опиралась на решение 13 ноября 2026, отмененное владельцем 18 ноября (docs/card_money.md).')}},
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
    out = ['# Вычитка e1218a — 2026-12-18 (pipeline/archive/2026-12/reread_e1218a.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-18\'},')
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
