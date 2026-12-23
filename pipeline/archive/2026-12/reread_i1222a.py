# -*- coding: utf-8 -*-
"""Вычитка 22 декабря 2026, партия i1222a: правки, которые таблица FIXES не принимает (вырезать абзац или фразу из
прозы, элемент списка law.adv, заметки). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_22_i1222a.py; тексты статей — data/inbox/triage/sources_2026-12-22_i1222a.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (22 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_i1222a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_i1222a.py --write
"""

DAY = '2026-12-22'
BY = 'вычитка i1222a'

import json as _json, os as _os
_D = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'static', 'data',
                                   'deals_promoted.json'), encoding='utf-8'))
_C = {d['id']: d for d in _D['deals'] if d['id'] in ('ga7020b5e', 'gcd8fe39c', 'g604c00da')}

# ---------------------------------------------------------------- факты (поле целиком)
# g604c00da, law.adv: Maris — консультант продающей стороны. Пресс-релиз Maris 21.12.2026: «Maris реализовал продажу
#   имущественного комплекса на Уральской» / «выступила консультантом сделки по успешной реализации комплекса
#   помещений»; «ДП» 21.12.2026: «консультантом сделки по продаже имущественного комплекса», цена — «запрашиваемой
#   стоимости экспозиции» (лот выставлял продавец). Клиент выводится из сделки (docs/card_parties.md, «Команда
#   сделки», владелец 9 ноября 2026): брокер, который продавал объект, работал на продавцов — участников общества.
MARIS_URL = 'https://maris-spb.ru/news/sdelki/Maris-realizoval-prodazhu-imuschestvennogo-kompleksa-na-uralskoy'
Q_MARIS = ('Компания Maris выступила консультантом сделки по успешной реализации комплекса помещений площадью '
           '2 700 м² на ул. Уральская,17.')
ADV_OLD = [['Консультант сделки', 'Maris', 'Консультант продажи комплекса помещений на Уральской улице, 17.']]
ADV_NEW = [['Консультант продавцов', 'Maris', 'Консультант продажи комплекса помещений на Уральской улице, 17.']]
FIELD_EDITS = [
 ('g604c00da', 'law.adv', ADV_OLD, ADV_NEW, Q_MARIS, MARIS_URL),
]
PLAIN = []
RETRACT = []
SRC_ADD = []

# Проза — замена части поля (assert: старый кусок встречается ровно один раз):
# ga7020b5e, eco.context: абзац о «расхождении» сумм ложный — 84,9 млрд ₽ стоит только в заголовке «Коммерсанта»,
#   а в тексте той же заметки: «Сумма сделки составила 84,8 млрд руб., сообщила пресс-служба группы.» Те же 84,8 —
#   Интерфакс, «Ведомости», Frank Media, Абирег 21.12.2026. Заодно уходит находка приемки press:eco.context
#   («издания передали»). Число из заголовка — не сумма (READING_BRIEF.md, «Число из подзаголовка»).
# gcd8fe39c, law.struct: фраза «на 15 декабря … еще принадлежит «Флекс Капиталу»» устарела — API-ФНС 22.12.2026,
#   ООО «Мультиспейс Скайлайн» (ИНН 9727100660): «2026-12-18 | было: ООО "ФЛЕКС КАПИТАЛ" (ИНН 9727134853) 100% |
#   стало: АО "А СПЭЙС" (ИНН 9702082272) 100%». Подсказка досье предлагала перенести фразу в контекст как событие
#   позже закрытия; но это не поздняя судьба актива, а второе юридическое закрытие той же покупки (продавец один,
#   общества переходили в разные дни — хронология в law.struct, docs/card_parties.md), поэтому фраза
#   заменена итогом, а не перенесена. Дата карточки (14.12.2026, первые три общества) не меняется.
# gcd8fe39c, eco.context: доли владельцев АО «А Спэйс» в источнике («Ъ» 9023921: «75% долей … 15% долей напрямую
#   принадлежат Сергею Седову, остальные 12,75% — Ивану Гуськову») в сумме дают 102,75% — число, спорящее с
#   соседними, не вносится (docs/card_money.md); остается то, что не противоречит: основной владелец «Мера
#   недвижимости» с 75%, совладельцы — Седов и Гуськов. «Напрямую» в карточке стояло не при том владельце.
#   «Квадратов» в кавычках — разговорное, источник пишет «кв. м»; «по оценке CMWP» → «по данным CMWP» (так в «Ъ»).
# g604c00da, eco.target_fin: «по последней отчетности» → «за 2025 год» (СБИС/saby.ru: выручка 20,7 млн ₽ за 2025 год,
#   «20 698 тыс ₽»).
TEXT_EDITS = [
 ('ga7020b5e', 'eco.context',
  '\n\nСумму сделки при закрытии издания передали по-разному, оба со ссылкой на группу: ТАСС — 84,8 млрд ₽, '
  '«Коммерсантъ» — 84,9 млрд ₽.',
  ''),
 ('gcd8fe39c', 'law.struct',
  'Четвертое общество сети, ООО «Мультиспейс Скайлайн», на 15 декабря 2026 года по реестру еще принадлежит '
  '«Флекс Капиталу».',
  'Четвертое общество сети, ООО «Мультиспейс Скайлайн», перешло от «Флекс Капитала» к АО «А Спэйс» 18 декабря '
  '2026 года.'),
 ('gcd8fe39c', 'eco.context',
  'В октябре 2026 года у Aspace в управлении было 43,7 тыс. «квадратов» сервисных офисов; по оценке CMWP, это второй '
  'по размеру портфель среди операторов коворкингов в Москве после Space1. Управляющей компанией, АО «А Спэйс», '
  'напрямую владеет АО «Мера недвижимости» — ей принадлежит 75% долей; еще 15% — у Сергея Седова, 12,75% — у Ивана '
  'Гуськова.',
  'В октябре 2026 года у Aspace в управлении было 43,7 тыс. кв. м сервисных офисов; по данным CMWP, это второй '
  'по размеру портфель среди операторов коворкингов в Москве после Space1. Основным владельцем управляющей компании, '
  'АО «А Спэйс», тогда было АО «Мера недвижимости» с 75%; совладельцами назывались также Сергей Седов и Иван '
  'Гуськов.'),
 ('g604c00da', 'eco.target_fin',
  'Выручка ООО «Мануфактура» по последней отчетности — 20,7 млн ₽.',
  'Выручка ООО «Мануфактура» за 2025 год — 20,7 млн ₽.'),
]
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
_REG_OLD = _C['gcd8fe39c']['accepted_notes']['checked']['registry_owners']
_REG_ADD = (' Сверка 22 декабря 2026 года (API-ФНС): 18.12.2026 100% ООО «Мультиспейс Скайлайн» перешли от ООО «Флекс '
            'Капитал» к АО «А Спэйс» — все четыре общества сети у покупателя.')
NOTES = {
 'gcd8fe39c': {'checked': {'registry_owners': _REG_OLD if _REG_ADD in _REG_OLD else _REG_OLD + _REG_ADD}},
 'ga7020b5e': {'checked': {'seller_registry_unchecked': (
    'АО «Точка» — акционеров ЕГРЮЛ не показывает: API-ФНС 22.12.2026 называет учредителей при создании (Каталитик '
    'Пипл Лимитед, ФК «Открытие», Киви ПЛС), истории смены акционеров нет. Продавцы — по сообщению группы '
    '(Интерфакс, «Коммерсантъ», Frank Media 21.12.2026), см. no_profile.seller.')}},
}
DROP_NOTES = []
REGISTRY_ROWS = ()
del _D, _C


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
    out = ['# Вычитка i1222a — 2026-12-22 (pipeline/archive/2026-12/reread_i1222a.py).', 'REGISTRY += [']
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
