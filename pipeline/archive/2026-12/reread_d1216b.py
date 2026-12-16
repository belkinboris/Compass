# -*- coding: utf-8 -*-
"""Вычитка 16 декабря 2026, партия d1216b: правки, которые таблица FIXES не принимает («Не раскрыта», «—» в цели
сделки, замена куска прозы, отрасль). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_16_d1216b.py; тексты статей — data/inbox/triage/sources_2026-12-16_d1216b.json;
реестр — API-ФНС через pipeline/fns_owners.py и party_legal_names.py (16 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_d1216b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_d1216b.py --write
"""

DAY = '2026-12-16'
BY = 'вычитка d1216b'

# ---------------------------------------------------------------- адреса и цитаты
AM_SOFT = 'https://www.anti-malware.ru/news/2023-04-07-118537/40902'
Q_SOFT_SUM = 'Сумма договоренностей не раскрывается.'
KOM_TZT = 'https://kommersant.ru/doc/7738635'
Q_TZT = ('получил 30% ООО «Евразия Трейдинг», которое контролирует Таганрогский зерновой терминал (ТЗТ), следует '
         'из ЕГРЮЛ')
DOMRF = ('https://xn--d1aqf.xn--p1ai/media/news/imperatorskie-konyushni-v-petergofe-prodany-na-torgakh-dom-rf-za-'
         '584-05-mln-rubley/')
Q_OZ8 = 'местная компания «Оз8» предложила 584,05 млн рублей'
AGRO = 'https://www.agroinvestor.ru/investments/news/46848-efko-priobrela-brend-moya-semya/'
Q_EFKO = '«Эфко» приобрела бренд растительных масел, соусов и маргарина «Моя семья» у «Петропродукт-Отрадное»'

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('gf0c9d4d1', 'asset', '30% и 10% долей в ООО «Евразия Трейдинг»', 'ООО «Евразия Трейдинг»', Q_TZT, KOM_TZT),
 ('gb88e1cdc', 'title', '«Оз8» купила на торгах ДОМ.РФ императорские конюшни в Петергофе за 584 млн ₽',
  '«Оз8» купил на торгах ДОМ.РФ императорские конюшни в Петергофе за 584 млн ₽', Q_OZ8, DOMRF),
 ('gd3822922', 'title', '«Эфко» купила марку «Моя семья» у «Петропродукт-Отрадное»',
  '«Эфко» купил марку «Моя семья» у «Петропродукт-Отрадное»', Q_EFKO, AGRO),
]
PLAIN = [
 ('g93c93cbc', 'ind', 'Транспорт и логистика', 'Строительство'),
 ('g5d88c3ed', 'eco.rationale',
  'Стороны цель не называли. «Куйбышевазот» — крупный потребитель промышленных газов, которые выпускают заводы '
  '«Праксэа Рус», и ее партнер по двум дочерним компаниям в Самаре и Тольятти.', '—'),
]
# снятые значения — в retracted, чтобы обогащение их не вернуло (docs/card_editing.md)
RETRACT = [
]
SRC_ADD = []

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 # Интерфакс 11.08.2026: активы Linde «перешла к крупному потребителю их продукции» — факт о покупателе, а не
 # мотив, названный стороной; из «Цели сделки» — в «Контекст».
 ('g5d88c3ed', 'eco.context',
  'и 50% ООО «Праксайр азот Тольятти», второй участник которого — тоже «Куйбышевазот».',
  'и 50% ООО «Праксайр азот Тольятти», второй участник которого — тоже «Куйбышевазот». «Куйбышевазот» — крупный '
  'потребитель промышленных газов, которые выпускают заводы «Праксэа Рус».'),
 # «Покупатель меньше покупки» — наше сравнение, а не факт источника (Ведомости дают только числа).
 ('gc22a59b1', 'eco.fin_context',
  'Покупатель меньше покупки: по СПАРК, выручка ФХ «Фирма Сатурн» за 2025 год — 3,38 млрд ₽, чистая прибыль — '
  '136,8 млн ₽. У него две производственные базы',
  'По СПАРК, выручка ФХ «Фирма Сатурн» за 2025 год — 3,38 млрд ₽, чистая прибыль — 136,8 млн ₽. У «Фирмы Сатурн» '
  'две производственные базы'),
]

PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 16 декабря 2026 года (вычитка d1216b): '
NOTES = {
 'ge341b8c9': {'checked': {'registry_owners_buyer': REG + (
     'ООО «Место встречи» (ИНН 9728101145): у ООО «СБК МБ» (15%) дата окончания участия в выписке — 28.04.2026, у '
     'Константина Эрнста (49%) и Александра Тобака (7,95%) — 07.05.2026; 29.04.2026 доля Григория Печерского — '
     '43,05%; 08.05.2026 — 100% у ПИФ под управлением ООО «Парус Управление активами» (ИНН 9725033031; datanewton '
     'называет фонд ЗПИФ «Парус — Место встречи»). Строки «2024-11-06» и «2026-03-20» в разборе party_legal_names — '
     'записи о залогах долей, а не выход участников; контекст карточки (апрель и май 2026 года) верен.')}},
 'gf0c9d4d1': {'checked': {'registry_owners_api': REG + (
     'ООО «Евразия Трейдинг» (ИНН 9717158090): 2025-04-08 | было: Желнов 1%, ООО «ЕВЛ» 99% | стало: Курдюмов 10%, '
     'ООО «ЕВЛ» 59%, Халилов 30% (Желнов 1% остался в выписке). Дата 08.04.2025 и продавец подтверждены; строка '
     '«2024-09-04» в разборе party_legal_names — дата текущего состава, а не перехода.')}},
 'g5d88c3ed': {'checked': {'registry_owners_api': REG + (
     'ООО «Праксэа Рус» (ИНН 7709804318): 27.07.2026 Linde UK Holdings No.2 → ООО «РусХимАльянс» 100%; 10.08.2026 → '
     'ПАО «Куйбышевазот» 100%; 10.11.2026 → АО «Флюмен» (ИНН 9723271418) 100%; 07.12.2026 Сергею Гусарову — '
     '0,725%. Datanewton 16.12.2026 отдает историю закрашенной (защита от роботов).')}},
 'g1bf7b54e': {'checked': {'registry_owners_api': REG + (
     'ООО «Новая Горная УК» (ИНН 4217055884): 2026-11-24 | было: Завриев 33,333%, Кобяков 33,334%, Кровнов 33,333% '
     '| стало: ПИФ под управлением АО «УК Молния» (ИНН 9703096422) 100% — как в карточке.')}},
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
    out = ['# Вычитка d1216b — 2026-12-16 (pipeline/archive/2026-12/reread_d1216b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-16\'},')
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
