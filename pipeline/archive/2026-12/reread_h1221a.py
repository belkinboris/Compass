# -*- coding: utf-8 -*-
"""Вычитка 21 декабря 2026, партия h1221a: правки, которые таблица FIXES не принимает (поле с записью в архиве
партий, замена части прозы, элемент списка law.adv, новые источники). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_21_h1221a.py; тексты статей — data/inbox/triage/sources_2026-12-21_h1221a.json;
реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py (21 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_h1221a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_h1221a.py --write
"""

DAY = '2026-12-21'
BY = 'вычитка h1221a'

IFX_CLOSE = 'https://www.interfax.ru/business/1137899'
Q_CLOSE_DAY = ('Москва. 21 декабря. INTERFAX.RU - МКПАО "Т-Технологии" завершило консолидацию 100% АО "Точка", '
               'говорится в сообщении группы.')
BC_URL = 'https://t.me/betterchance_ru/1173'
Q_BC = ('Better Chance обеспечила полное юридическое сопровождение сделки ГК «Просвещение» по приобретению группы '
        'IThub, объединенной с EdTech‑холдингом Ultimate Education, в экосистему «Просвет».')

ADV_OLD = [['Юридический консультант покупателя (ГК «Просвещение»)', 'Better Chance',
            'Полное юридическое сопровождение покупки группы IThub, объединенной с Ultimate Education. '
            'Команда: партнер практики корпоративного права и M&A Артем Тамаев, советник Андрей Шевчук, '
            'старший юрист Ани Тангян, юрист Олеся Шлапак, помощник юриста Георгий Усольцев. '
            'Источник: https://t.me/LawFirms/11818']]
ADV_NEW = [[ADV_OLD[0][0], ADV_OLD[0][1], ADV_OLD[0][2].replace('https://t.me/LawFirms/11818', BC_URL)]]

# ---------------------------------------------------------------- факты (поле целиком)
# ga7020b5e, date: сделка закрыта — дата карточки — день события, о котором статус (docs/card_status_dates.md,
#   «Дата — день события»): 21 декабря 2026 года группа сообщила о завершении консолидации. 3 февраля 2026 года —
#   день объявления о намерении, он остается в «Контексте». date_basis «announcement» не меняется: день закрытия —
#   это день сообщения группы, отдельной даты закрытия источники не называют.
# g61390795, law.adv: в описании роли ссылка на репост агрегатора @LawFirms заменена ссылкой на пост самой
#   Better Chance (тот же текст; репост — в discovery_src). Роль и клиент не меняются.
FIELD_EDITS = [
 ('ga7020b5e', 'date', '2026-02-03', '2026-12-21', Q_CLOSE_DAY, IFX_CLOSE),
 ('g61390795', 'law.adv', ADV_OLD, ADV_NEW, Q_BC, BC_URL),
]

# ga7020b5e, law.struct: при «Закрыта» поле описывало владельцев «Точки» в настоящем времени и план, который не
#   сбылся (пакет «Интерроса» — «по закрытой подписке»): по сообщению о закрытии допэмиссия размещена только в пользу
#   «Каталитик Пипл», пакеты остальных акционеров группа выкупила деньгами. Интерфакс 21.12.2026: «"Т-Технологии"
#   разместили допэмиссию … в пользу МКООО "Каталитик Пипл" за 64% "Точки" … Группа также выкупила оставшийся пакет
#   акций у других акционеров "Точки" за счет заемных средств»; «"Интеррос" в середине апреля объявил о приобретении
#   25% "Точки" у VK. Этот пакет предполагалось передать "Т-Технологиям"». Доли 64/25/11 и 32% — ComNews 02.10.2026
#   («64% бумаг принадлежат "Каталитик Пипл", 25% - холдингу "Интеррос" и 11% - "1С"», «экономическая доля
#   "Т-Технологий" в "Точке" составляет 32%», «Официального подтверждения продажи доли "1С" нет»).
STRUCT_OLD = ('Акциями АО «Точка» владеют «Каталитик Пипл» (64%), «Интеррос» (25%) и «1С» (11%). В «Каталитик Пипл» '
              '«Т-Технологиям» принадлежит 50,01%, поэтому экономическая доля группы в «Точке» до сделки — 32%. '
              'Продажу пакета «1С» официально не подтверждали; «Интеррос», купивший 25% у VK, собирался передать их '
              '«Т-Технологиям» по закрытой подписке. Сделку закрыли 21 декабря 2026 года: «Т-Технологии» сообщили, '
              'что им принадлежит 100% «Точки».')
STRUCT_NEW = ('До сделки акциями АО «Точка» владели «Каталитик Пипл» (64%), «Интеррос» (25%) и «1С» (11%). '
              'В «Каталитик Пипл» «Т-Технологиям» принадлежит 50,01%, поэтому экономическая доля группы в «Точке» '
              'до сделки составляла 32%.\n\n'
              'Пакет «Каталитик Пипл» группа получила в обмен на свои акции из допэмиссии, пакеты остальных '
              'акционеров «Точки» выкупила за деньги. «Интеррос» купил свои 25% у VK в апреле 2026 года, и этот пакет '
              'предполагалось передать «Т-Технологиям»; продажу доли «1С» отдельно не подтверждали. 21 декабря '
              '2026 года «Т-Технологии» сообщили, что завершили консолидацию 100% «Точки».')
# ga7020b5e, eco.fin: вторая фраза почти повторяла Интерфакс («Группа также выкупила оставшийся пакет акций у других
#   акционеров "Точки" за счет заемных средств (исходя из суммы сделки, эта часть финансирования составила 30,5 млрд
#   рублей)») — приемка: near_copy:eco.fin. Смысл и числа те же, фраза своя.
_FIN_S_OLD = ('Пакеты остальных акционеров «Точки» группа выкупила на заемные деньги; исходя из суммы сделки, это '
              '30,5 млрд ₽.')
_FIN_S_NEW = ('Другим акционерам «Точки» группа заплатила заемными деньгами: по ее расчету от суммы сделки, это '
              '30,5 млрд ₽.')
# Приток 21.12.2026 (1b219f0) дописал к полю четыре фразы по «Коммерсанту» и Frank Media — они не трогаются,
# меняется только фраза, почти повторявшая Интерфакс.
import json as _json, os as _os
_D = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'static', 'data',
                                   'deals_promoted.json'), encoding='utf-8'))
FIN_OLD = [d for d in _D['deals'] if d['id'] == 'ga7020b5e'][0]['eco']['fin']
assert FIN_OLD.count(_FIN_S_OLD) == 1
FIN_NEW = FIN_OLD.replace(_FIN_S_OLD, _FIN_S_NEW)
del _D
PLAIN = [
 ('ga7020b5e', 'law.struct', STRUCT_OLD, STRUCT_NEW),
 ('ga7020b5e', 'eco.fin', FIN_OLD, FIN_NEW),
]
RETRACT = []
# g61390795: пост самой Better Chance (первоисточник репоста @LawFirms) и «Эксперт» — сообщение пресс-службы
#   ГК «Просвещение» от 18.12.2026 (условия закрытия и состав совета директоров).
SRC_ADD = [
 ('g61390795', 'Эксперт', 'https://expert.ru/news/v-sostav-obrazovatelnoy-ekosistemy-prosvet-voydet-ithub'),
 ('g61390795', 'Телеграм-канал @betterchance_ru', BC_URL),
]

# Проза — замена части поля (assert: старый кусок встречается ровно один раз):
# g61390795, law.appr: «Эксперт» 18.12.2026 по сообщению пресс-службы «Просвещения» — «В результате сделки, которая
#   будет закрыта после согласования у регуляторов и регистрации дополнительного выпуска акций…»; «Ведомости» —
#   «Закрытие сделки зависит от совершения сторонами ряда действий и получения согласований регуляторных органов».
# g61390795, law.terms: «Эксперт» — «В состав совета директоров, помимо Михаила Сумбатяна, войдут еще три человека —
#   все они представители «Просвещения»»; «Ведомости» — «в совет директоров объединенной компании, который будет
#   состоять из четырех человек, войдут он и представители ГК «Просвещение»».
TEXT_EDITS = [
 ('g61390795', 'law.appr',
  'Сделка подписана, но не закрыта: сторонам нужны согласования регуляторных органов.',
  'Сделка подписана, но еще не закрыта. Для закрытия нужны одобрение регуляторных органов и регистрация '
  'допвыпуска акций АО «АЭ холдинг».'),
 ('g61390795', 'law.terms',
  'а в совет директоров войдут четыре человека: Сумбатян и представители ГК «Просвещение».',
  'а в совет директоров из четырех человек войдут Сумбатян и трое представителей ГК «Просвещение».'),
]
PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
# ga7020b5e: прежняя заметка называла продавцами три юрлица — получателей бумаг допэмиссии; по сообщению о закрытии
#   бумаги получил только «Каталитик Пипл», остальных акционеров группа выкупила деньгами и не назвала.
NOTES = {
 'ga7020b5e': {'no_profile': {'seller': (
    'Продавцов несколько, одним профилем они не записываются: за 64% «Точки» «Каталитик Пипл» получил акции '
    'допэмиссии «Т-Технологий», пакеты остальных акционеров группа выкупила за заемные деньги и их не назвала '
    '(Интерфакс и «Ведомости», 21.12.2026). До сделки, по ComNews 02.10.2026, у «Интерроса» было 25%, у «1С» — 11%; '
    'продажу доли «1С» отдельно не подтверждали. АО «Точка» — акционеров ЕГРЮЛ не показывает (party_legal_names.py, '
    '21.12.2026).')}},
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
    out = ['# Вычитка h1221a — 2026-12-21 (pipeline/archive/2026-12/reread_h1221a.py).', 'REGISTRY += [']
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
