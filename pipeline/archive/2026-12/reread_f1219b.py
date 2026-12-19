# -*- coding: utf-8 -*-
"""Вычитка 19 декабря 2026, партия f1219b: правки, которые таблица FIXES не принимает (заголовок поверх записи
другой партии, порядок источников). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_19_f1219b.py; тексты статей — data/inbox/triage/sources_2026-12-19_f1219b.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (19 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_f1219b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_f1219b.py --write
"""

DAY = '2026-12-19'
BY = 'вычитка f1219b'

# ---------------------------------------------------------------- адреса и цитаты
SK_URL = 'https://t.me/skolkovolive/10892'
Q_SK = ('получила 210 млн рублей от пяти бизнес-ангелов. Средства привлекли для развития CRM-системы '
        'Blackswan. finance')

# ---------------------------------------------------------------- факты (поле целиком)
# gb2be981d: заголовок — одна мысль, без второй части через тире (pipeline/title_standard.py, RULES: «одна мысль,
# без второй части через тире»); глагол «проинвестировали в проект» прежний: доля инвесторов не названа, новых
# участников в ЕГРЮЛ нет (fns_owners.py 7604323536: с 20.03.2024 Дорогов А. Б. 100%).
FIELD_EDITS = [
 ('gb2be981d', 'title',
  'Пять бизнес-ангелов проинвестировали в проект Blackswan.finance — CRM для финансовых консультантов',
  'Пять бизнес-ангелов проинвестировали в проект Blackswan.finance', Q_SK, SK_URL),
]
# Первоисточник первым в src (routines/reread.md, «первоисточник»; состав src не меняется):
# g5a625326: «Деловой Петербург» пересказывает «Ъ» («…пишет "Ъ-СПб"»), 47news — тоже («сообщила 11 декабря газета
#   "Коммерсантъ"»); первым — «Коммерсантъ» (doc/9168442).
# ga60008a8: Abnews.ru пересказывает «Ленту.ру» («По данным налоговой службы, приведенным в публикации "Ленты.ру"»);
#   «Ленте.ру» о решении сообщила сама объединенная пресс-служба судов («Об этом "Ленте.ру" сообщили в объединенной
#   пресс-службе судов региона») — первой «Лента.ру».
# g4cda1bff: «Деловой Петербург» передает сообщение РАД об итогах торгов (итоги подвел РАД, цитата Дарьи Гончаровой,
#   фото «Автор: РАД»); первым — само сообщение Российского аукционного дома.
DP_SET = ['Деловой Петербург', 'https://www.dp.ru/a/2026/12/11/bivshaja-dochka-finsko-shvedskoj']
KM_SET = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9168442']
N47 = ['47news', 'https://47news.ru/articles/296963/']
AB = ['Abnews.ru', 'https://abnews.ru/ug/news/krasnodar/2026/12/12/sud-obratil-v-dohod-gosudarstva-gostiniczu-byvshego-sudi-v-stanicze-kushhevskoj']
KM_KUSH = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9182956']
LENTA = ['Лента.ру', 'https://lenta.ru/news/2026/12/11/rossiyskiy-sudya-zarabatyval-v-gostinitse/']
KUSH_REST = [['ТАСС (в перепечатке Новости Mail)', 'https://news.mail.ru/society/73445747/'], ['Утренний Юг', 'https://utyug.info/new/genprokuratura-podala-isk-ob-izyatii-imushchestva-eks-sudi-kubani-77920/'], ['93.ру', 'https://93.ru/text/incidents/2026/12/12/76828629/'], ['Вести.ru', 'https://www.vesti.ru/ns/u-byvshego-sudi-kushchevskogo-rajsuda-izyali-gostinichnyj-biznes-i-nedvizhimost'], ['Российская газета (в перепечатке Рамблера)', 'https://finance.rambler.ru/realty/57583335-u-byvshego-sudi-kuschevskogo-raysuda-obratili-v-dohod-gosudarstva-imuschestvo/'], ['Коммерсантъ (01.12.2026, в перепечатке prospect.com.ru)', 'https://prospect.com.ru/news/7211893/kuschevskij-sudya-okazalsya-otelerom-genprokuratura-trebuet-izyat-imuschestvo-sudi-v-otstavke-stoimo.html']]
DP_FOR = ['Деловой Петербург', 'https://www.dp.ru/a/2026/12/15/skladi-v-promzone-gorelovo']
RAD = ['Российский аукционный дом', 'https://auction-house.ru/media-portal/news/gruppa-for-priobretaet-nizkotemperaturnyy-skladskoy-kompleks-v-leningradskoy-oblasti-za-950-mln-rubl/']
FOR_REST = [['Деловой Петербург (21.04.2025)', 'https://www.dp.ru/a/2025/04/21/sklad-holodilnik-v-gorelovo'], ['Fishnews', 'https://fishnews.ru/news/46695'], ['Фонтанка, новости компаний (25.04.2025)', 'https://www.fontanka.ru/2025/04/25/75385517/'], ['Группа ФОР', 'http://www.for-group.ru/']]
PLAIN = [
 ('g5a625326', 'src', [DP_SET, KM_SET, N47], [KM_SET, DP_SET, N47]),
 ('ga60008a8', 'src', [AB, KM_KUSH, LENTA] + KUSH_REST, [LENTA, AB, KM_KUSH] + KUSH_REST),
 ('g4cda1bff', 'src', [DP_FOR] + FOR_REST + [RAD], [RAD, DP_FOR] + FOR_REST),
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
    out = ['# Вычитка f1219b — 2026-12-19 (pipeline/archive/2026-12/reread_f1219b.py).', 'REGISTRY += [']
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
