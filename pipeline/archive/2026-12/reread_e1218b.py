# -*- coding: utf-8 -*-
"""Вычитка 18 декабря 2026, партия e1218b: правки, которые таблица FIXES не принимает (заголовок, сумма «До …»,
снятие «Цели сделки», порядок источников). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_18_e1218b.py; тексты статей — data/inbox/triage/sources_2026-12-18_e1218b.json;
реестр — pipeline/party_legal_names.py (18 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_e1218b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_e1218b.py --write
"""

DAY = '2026-12-18'
BY = 'вычитка e1218b'

# ---------------------------------------------------------------- адреса и цитаты
RIA_LSR = 'https://realty.ria.ru/20261209/zdanie-2137149473.html'
Q_LSR = 'По оценке консультантов, девелопер мог заплатить за актив до 10 миллиардов рублей'
RIA_YAR = 'https://realty.ria.ru/20261211/jaropolets-2137803612.html'
Q_YAR = ('"Дом.РФ" продал на торгах усадьбу Гончаровых в селе Ярополец в Волоколамском округе Подмосковья, '
         'победителем признан индивидуальный предприниматель Борис Павлов')

# ---------------------------------------------------------------- факты (поле целиком)
# g35a99cfa: консультанты называют верхнюю границу («до 10 миллиардов»), а не цену — сумма «До …», как в eco.val
# (тот же класс, что g27b7743b в d1217b). g348802f3: заголовок — по стандарту «X купил на торгах Y»
# (pipeline/title_standard.py, RULES «Торги»): было «Усадьбу … купил на торгах ДОМ.РФ предприниматель Борис Павлов…».
FIELD_EDITS = [
 ('g35a99cfa', 'sum', '10 млрд ₽ (по оценке)', 'До 10 млрд ₽ (по оценке)', Q_LSR, RIA_LSR),
 ('g35a99cfa', 'eco.sum', '10 млрд ₽ (по оценке)', 'До 10 млрд ₽ (по оценке)', Q_LSR, RIA_LSR),
 ('g348802f3', 'title',
  'Усадьбу Гончаровых в Яропольце купил на торгах ДОМ.РФ предприниматель Борис Павлов за 168,1 млн ₽',
  'Борис Павлов купил на торгах усадьбу Гончаровых в Яропольце за 168,1 млн ₽', Q_YAR, RIA_YAR),
]
# g58971980: «Цель сделки» — догадка без автора («Это оценка со стороны: Sinopec причину не называла»); стороны мотив
# не называли; что пакет остается в группе — уже в «Как устроена сделка», прежнее такое же разрешение по «СИБУРу» —
# в «Контексте». Поле — «—» (WRITING_BRIEF: «если мотива в фактах нет — «—»»).
# gde506a90: Business-gazeta пересказывает телеграм-канал «Ручная экономика»; Forbes Kazakhstan сам получил ответ
# пресс-службы Freedom («Сделка между Freedom и Teez находится на этапе закрытия…») — он первым в src.
PLAIN = [
 ('g58971980', 'eco.rationale', 'Sinopec переводит владение российскими активами с кипрской структуры на гонконгскую. Это оценка со стороны: Sinopec причину не называла.', '—'),
 ('gde506a90', 'src', [['Business-gazeta.ru', 'https://www.business-gazeta.ru/news/717689'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/sdelka-mezhdu-freedom-i-teez-nahoditsya-na-etape-zakrytiya-0e3304'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/marketpleys-teez-predvaritelno-dogovorilsya-o-prodazhe-krupnomu-fintehu-ca527c'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/odin-iz-marketpleysov-kazahstana-prodayut-krupnomu-fintehu-ac77ae'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/pered-sdelkoy-spisok-vladeltsev-marketpleysa-teez-izmenilsya-e1dd61'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/marketpleys-teez-pokinuli-dva-soosnovatelya-3e6c82'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/prodavtsov-kaspi-zovut-na-freedom-market-ranee-teez-cba910'], ['Airpress.kz', 'https://airpress.kz/technology/turlov-freedom-pokupka-marketplejs-teez/'], ['Bes.media', 'https://bes.media/news/prodazha-teez-marketpleys-podpisal-predvaritelnoe-soglashenie-s-krupnim-finteh-igrokom/'], ['Oborot.ru', 'https://oborot.ru/news/bank-pokupaet-teez-osnovatel-kazanexpress-prodaet-uzhe-vtoroj-svoj-marketplejs-krupnomu-investoru-i264113.html'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/kak-timur-turlov-nameren-razvivat-marketpleys-c3953e'], ['Finratings', 'https://finratings.kz/news/11361-freedom-mozhet-kupit-marketpleis-rynok-gadaet-kto-stanet-tseliu-sdelki/']],
  [['Forbes Kazakhstan', 'https://forbes.kz/articles/sdelka-mezhdu-freedom-i-teez-nahoditsya-na-etape-zakrytiya-0e3304'], ['Business-gazeta.ru', 'https://www.business-gazeta.ru/news/717689'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/marketpleys-teez-predvaritelno-dogovorilsya-o-prodazhe-krupnomu-fintehu-ca527c'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/odin-iz-marketpleysov-kazahstana-prodayut-krupnomu-fintehu-ac77ae'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/pered-sdelkoy-spisok-vladeltsev-marketpleysa-teez-izmenilsya-e1dd61'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/marketpleys-teez-pokinuli-dva-soosnovatelya-3e6c82'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/prodavtsov-kaspi-zovut-na-freedom-market-ranee-teez-cba910'], ['Airpress.kz', 'https://airpress.kz/technology/turlov-freedom-pokupka-marketplejs-teez/'], ['Bes.media', 'https://bes.media/news/prodazha-teez-marketpleys-podpisal-predvaritelnoe-soglashenie-s-krupnim-finteh-igrokom/'], ['Oborot.ru', 'https://oborot.ru/news/bank-pokupaet-teez-osnovatel-kazanexpress-prodaet-uzhe-vtoroj-svoj-marketplejs-krupnomu-investoru-i264113.html'], ['Forbes Kazakhstan', 'https://forbes.kz/articles/kak-timur-turlov-nameren-razvivat-marketpleys-c3953e'], ['Finratings', 'https://finratings.kz/news/11361-freedom-mozhet-kupit-marketpleis-rynok-gadaet-kto-stanet-tseliu-sdelki/']]),
]
RETRACT = []
SRC_ADD = []
TEXT_EDITS = []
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
    out = ['# Вычитка e1218b — 2026-12-18 (pipeline/archive/2026-12/reread_e1218b.py).', 'REGISTRY += [']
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
