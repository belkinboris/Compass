# -*- coding: utf-8 -*-
"""Вычитка 20 декабря 2026, партия g1220b: правки, которые таблица FIXES не принимает (дописывание и замена
части прозы, порядок источников). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_20_g1220b.py; тексты статей — data/inbox/triage/sources_2026-12-20_g1220b.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (20 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_g1220b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_g1220b.py --write
"""

DAY = '2026-12-20'
BY = 'вычитка g1220b'

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = []

# Первоисточник первым в src (routines/reread.md, «первоисточник»; состав src не меняется):
# g8910e99a: «Деловой Петербург» пересказывает «Ъ» («Опрошенные "Ъ-СПб" эксперты оценивают сделку в 300–450 млн
#   рублей»), «Фонтанка» — тоже («Соответствующая запись внесена в ЕГРЮЛ двумя днями ранее, сообщает
#   «Коммерсантъ»»); «Коммерсантъ» сам узнал о сделке («…стало владельцем 100% долей в ООО «Порт-Дубровка»…, узнал
#   «Ъ Северо-Запад»») — первым он.
# gddbebff2: «Коммерсантъ» (doc/9203049), Интерфакс и Прайм передают сообщение самой Akzo Nobel («Как говорится в
#   сообщении компании, активы в РФ были проданы "в рамках частной двусторонней сделки"» — Интерфакс; «В своем
#   сообщении голландская компания это подтверждает» — «Ъ») — первым сообщение Akzo Nobel от 18 декабря 2026 года.
KM_VOD = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9187965']
DP_VOD = ['Деловой Петербург', 'https://www.dp.ru/a/2026/12/18/kompanija-vodohod-kupila']
VED_VOD = ['Ведомости', 'https://spb.vedomosti.ru/business/articles/2026/12/18/1421909-vodohod-kupil-port']
FON_VOD = ['Фонтанка.ру', 'https://www.fontanka.ru/2026/12/18/76842047/']
KM_AKZ = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9203049']
AKZ = ['Akzo Nobel', 'https://www.akzonobel.com/en/media/media-releases/akzonobel-exits-from-russia']
AKZ_REST = [['Интерфакс', 'https://www.interfax.ru/business/1137596'], ['Коммерсантъ (17 декабря 2026)', 'https://www.kommersant.ru/doc/9186835'], ['Фонтанка', 'https://www.fontanka.ru/2026/12/16/76838436/'], ['Прайм', 'https://1prime.ru/20261218/rynok-876177295.html'], ['Коммерсантъ (16 декабря 2026)', 'https://www.kommersant.ru/doc/9186581'], ['Akzo Nobel (13 июля 2026)', 'https://www.akzonobel.com/en/media/media-releases/akzonobel-russian-subsidiaries-placed-under-temporary-external-administration']]
PLAIN = [
 ('g8910e99a', 'src', [DP_VOD, KM_VOD, VED_VOD, FON_VOD], [KM_VOD, DP_VOD, VED_VOD, FON_VOD]),
 ('gddbebff2', 'src', [KM_AKZ, AKZ] + AKZ_REST, [AKZ, KM_AKZ] + AKZ_REST),
]
RETRACT = []
SRC_ADD = []

# Проза — замена части поля (assert: старый кусок встречается ровно один раз):
# g8910e99a, eco.context: Александр Замиралов вышел из общества не в ноябре 2021 года, а 25 ноября 2020 года —
#   реестр (fns_owners.py 4706019339): «2020-11-25 | было: Замиралов Александр Борисович (ИНН 781413047700) 44%;
#   Селезнев Павел Андреевич (ИНН 781408849699) 30% | стало: Селезнев Павел Андреевич (ИНН 781408849699) 56%»;
#   Галина Селезнева записана 03.11.2021 («2021-11-03 | … | стало: Селезнева Галина Альбертовна … 44%»).
# g471d1702, eco.context: «Деловой Петербург» 17.12.2026 — «Большинство построек находятся в полуразрушенном
#   состоянии», а не все постройки.
# g560d113d, law.struct: день записи в ЕГРЮЛ уже стоит в дате карточки (date_basis registry) — «Как устроена
#   сделка» говорит о механике: вместе с агентством к покупателю перешло второе общество. Sostav.ru 18.12.2026:
#   «Кроме того, АО «Альфа Капитал» получило 100% долей ООО «Рекламное Агентство ЛБЛ Сити Лайн», которым ранее
#   также владела Лифантьева.»
TEXT_EDITS = [
 ('g8910e99a', 'eco.context',
  'Галина Селезнева — в ноябре 2021 года, когда из общества вышел Александр Замиралов, до 2020 года крупнейший участник.',
  'Галина Селезнева — в ноябре 2021 года. Александр Замиралов, до 2020 года крупнейший участник, вышел из общества '
  'в ноябре 2020 года.'),
 ('g471d1702', 'eco.context',
  'Постройки полуразрушены, территория заросла лесом',
  'Большинство построек полуразрушены, территория заросла лесом'),
 ('g560d113d', 'law.struct',
  'Смена участника записана в ЕГРЮЛ 18 декабря 2026 года.',
  'Вместе с агентством АО «Альфа Капитал» получило 100% долей ООО «Рекламное Агентство ЛБЛ Сити Лайн», которое '
  'тоже принадлежало продавцу.'),
]
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
NOTES = {}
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
    out = ['# Вычитка g1220b — 2026-12-20 (pipeline/archive/2026-12/reread_g1220b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-20\'},')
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
