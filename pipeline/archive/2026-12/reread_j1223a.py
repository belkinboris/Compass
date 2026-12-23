# -*- coding: utf-8 -*-
"""Вычитка 23 декабря 2026, партия j1223a: правки, которые таблица FIXES не принимает (заголовок поверх записи
архива партий, заметки приемки). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_23_j1223a.py; тексты статей — data/inbox/triage/sources_2026-12-23_j1223a.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (23 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_j1223a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_j1223a.py --write
"""

DAY = '2026-12-23'
BY = 'вычитка j1223a'

import json as _json, os as _os
_D = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'static', 'data',
                                   'deals_promoted.json'), encoding='utf-8'))
_C = {d['id']: d for d in _D['deals'] if d['id'] in ('ca26e72c6', 'g1f402dc5', 'g93df6a58')}

# ---------------------------------------------------------------- факты (поле целиком)
# g1f402dc5, title: заголовок не по стандарту (находка title_standard держит отметку; docs/card_title.md):
#   M&A «Закрыта», покупатель не назван, продавец известен — «Z продал Y» (владелец и партнер, 19 ноября 2026).
#   Род — мужской: латинское название без рода («Kismet Capital Group купил…», docs/card_title.md).
#   WN Hub 14.03.2024: «Embracer Group продаст Beacon Interactive все студии, работающие под брендом Saber
#   Interactive» и «Все российские сотрудники были переведены в новые структуры»; Shazoo 14.03.2024: «Сотрудников
#   переведут в компании, которые оперируют внутри страны и принадлежат Saber/Beacon Interactive». Предмет
#   карточки («Российские студии и сотрудники Saber Interactive») не меняется. Слова заголовка с заголовком
#   WN Hub («Embracer Group продаст часть Saber Interactive и полностью уйдет из России») совпадают на 4 из 7.
WN_URL = 'https://wnhub.io/ru/news/investment/item-43085'
Q_WN = 'Embracer Group продаст Beacon Interactive все студии, работающие под брендом Saber Interactive'
TITLE_OLD = 'Российские сотрудники Saber Interactive перешли в компании местного руководства при уходе Embracer'
TITLE_NEW = 'Embracer Group продал российские студии Saber Interactive'
# Заголовок не записан (решение рутины 23.12.2026): «продал» спорит с вопросом владельцу g1f402dc5-is-deal-2026-12-03
# («сделка ли это»); правка ждет его ответа, отметка не ставится.
FIELD_EDITS = []
PLAIN = []
RETRACT = []
SRC_ADD = []
TEXT_EDITS = []
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
# ca26e72c6: выкуп собственных акций на бирже (docs/card_parties.md, «Выкуп собственной доли»: заполняется ОДНА
#   роль — сама компания, профиль-заглушку не заводить). Находки приемки seller_search и party_unlinked:target
#   закрываются причиной в no_profile, party_is_target — в checked.
_REG_OLD = _C['g93df6a58']['accepted_notes']['checked']['registry_owners']
_REG_ADD = (' Сверка 23 декабря 2026 года (API-ФНС): ООО «Западная РДК» вошло в ООО «Группа Комфорт» с 50% 24.08.2018 '
            '(в том же году, с которого, по @dealsma, ФСК владела своими 50%); ООО «Эгида» (ИНН 7708250804), владевшее '
            'ООО «Терра Винчи» с 10.11.2020 по 18.11.2026, в 2015 году учредили в том числе ООО «Мелфед» (20%) и '
            'Николай Яценко (35%). Прямой связи этих обществ с ФСК и «К+» реестр по-прежнему не показывает.')
NOTES = {
 'ca26e72c6': {
  'no_profile': {
   'seller': ('Выкуп собственных акций на Московской бирже: дочерняя компания группы покупала бумаги у участников '
              'биржевых торгов, продавцов ни компания, ни издания не называют и назвать не могут (Интерфакс '
              '29.05.2023: «выкуп собственных акций на рынке», «Выкуп будет осуществляться дочерней компанией '
              'группы»; Т—Ж, Smart-Lab, Investfunds 29.12.2023 — то же). История участников ЕГРЮЛ (API-ФНС, '
              'pipeline/party_legal_names.py) у ПАО «ГК «Самолет»» (ИНН 9731004688) акционеров не показывает. '
              'Сверено 23.12.2026.'),
   'target': ('Предмет — собственные акции ПАО «ГК «Самолет»», а не отдельное общество: профиль самой компании стоит '
              'в роли покупателя, второй профиль-заглушку не заводим (docs/card_parties.md, «Выкуп собственной '
              'доли»).')},
  'checked': {
   'party_is_target': ('Обратный выкуп: покупатель и эмитент выкупаемых акций — одна группа, это и есть сделка '
                       '(Интерфакс 29.05.2023: «осуществить выкуп собственных акций на рынке в размере до 10 млрд '
                       'рублей»); по docs/card_parties.md, «Выкуп собственной доли», заполняется одна роль — '
                       'ГК «Самолет» покупателем, предмет текстом.')}},
 'g93df6a58': {'checked': {'registry_owners': _REG_OLD if _REG_ADD in _REG_OLD else _REG_OLD + _REG_ADD}},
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
    out = ['# Вычитка j1223a — 2026-12-23 (pipeline/archive/2026-12/reread_j1223a.py).', 'REGISTRY += [']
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
