# -*- coding: utf-8 -*-
"""Участники общества и история их смены — из нашего платного API-ФНС, по ИНН или ОГРН.

ЗАЧЕМ. Владелец, 2 декабря 2026: «хватит на каких-то левых ресурсах смотреть,
у нас есть БФО купленный, где можно по ИНН найти выписку». До этого продавца,
покупателя и день перехода доли искали по истории участников на datanewton.ru:
сторонний сайт, который из контейнера отвечает через раз (2 декабря не ответил
ни разу), а читатель карточки уходил по ссылке «ЕГРЮЛ» на чужой ресурс вместо
выписки. Тот же реестр есть у нас: методы `egr` (выписка: действующий состав
участников) и `changes` (все записи об изменениях с датами) API-ФНС.

ЧТО ДЕЛАЕТ.
    python3 pipeline/fns_owners.py <ИНН|ОГРН>            # показать
    python3 pipeline/fns_owners.py <ИНН|ОГРН> --write    # и положить текст на диск для цитаты
    python3 pipeline/fns_owners.py --find "<имя без ООО>" # ИНН и ОГРН по названию (метод ac)

`--find` ищет по названию через подсказки API-ФНС (`ac`: платный `search`
выбран до августа 2027, у `ac` лимит 3000 запросов). Совпадение имени — еще не
доказательство: сверить регион (первые цифры ИНН), дату регистрации, руководителя
или выручку со статьей (`docs/company_data.md`).

Печатает реквизиты, действующий состав участников и каждую запись о смене
участников строкой «дата | было: … | стало: …» — в этом виде ее и цитируют в
правке (`review.py` сверяет цитату с текстом на диске). С `--write` тот же текст
ложится в `data/inbox/raw/<день>-articles.jsonl` под адресом источника.

АДРЕС ИСТОЧНИКА. Если у общества есть профиль с подтвержденным ИНН
(`pipeline/fns_registry.py`, decision confirmed/bank), адрес — страница реестра
на нашем сайте `https://projectcompass.ru/api/companies/<id>/fns`: читатель
открывает ее без ключа, и данные там из того же API. Профиля нет — адрес
`https://api-fns.ru/api/egr?req=<ИНН>` годится только для проверки цитаты:
в `src` карточки его не ставить (без ключа не открывается), а сначала завести
запись реестра для общества (`docs/company_data.md`).

КВОТА. По 3000 обществ в год на `egr` и на `changes`; повторный запрос того же
общества в течение года бесплатен. Ответ кладется в `data/inbox/fns_cache/<ИНН>.json`
и в тот же день берется оттуда (вчерашний снимок запрашивается заново). Остаток квоты печатается в конце (метод
`stat` бесплатный).
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

CACHE = os.path.join(ROOT, 'data', 'inbox', 'fns_cache')
RAW = os.path.join(ROOT, 'data', 'inbox', 'raw')
SITE = 'https://projectcompass.ru/api/companies/%s/fns'
API = 'https://api-fns.ru/api/egr?req=%s'

OWNER_BLOCKS = (('УчрЮЛ', 'ЮЛ'), ('УчрФЛ', 'ФЛ'), ('УчрИН', 'ИН'), ('УчрПИФ', 'ПИФ'),
                ('УчрРФ', 'РФ'), ('УчрСубРФ', 'СубРФ'), ('УчрМО', 'МО'), ('ИнвТов', 'ИнвТов'))


def _entity(data):
    items = (data or {}).get('items') or []
    return (items[0] or {}).get('ЮЛ') if items else None


def _wrappers(value):
    if isinstance(value, list):
        return [w for w in value if isinstance(w, dict)]
    if isinstance(value, dict):
        if any(k in value for k, _ in OWNER_BLOCKS):
            return [value]
        return [w for w in value.values() if isinstance(w, dict)]
    return []


def owner_line(w):
    """Один участник строкой: имя (ИНН) доля."""
    if isinstance(w.get('УчрРФСубМО'), str):
        # РФ, субъект или МО строкой, а ведомство — в СвОргОсущПр (28.12.2026: печаталось «?»)
        org = (w.get('СвОргОсущПр') or {}).get('УчрЮЛ') or {}
        who = org.get('НаимСокрЮЛ') or org.get('НаимПолнЮЛ')
        b = {'НаимПолн': w['УчрРФСубМО'] + (' в лице %s' % who if who else ''), 'ИНН': org.get('ИНН')}
        w = dict(w, УчрРФ=b)
    for key, kind in OWNER_BLOCKS:
        b = w.get(key)
        if isinstance(b, dict):
            break
    else:
        b, kind = w, ''
    name = (b.get('ФИОПолн') or b.get('НаимСокрЮЛ') or b.get('НаимПолнЮЛ') or b.get('НаимПолн')
            or b.get('НаимПИФ') or ('Российская Федерация' if kind == 'РФ' else '') or '?')
    if kind == 'ПИФ':
        name = 'ПИФ под управлением %s' % name
    elif kind == 'ИнвТов':
        name = 'инвестиционное товарищество (управляющий товарищ %s)' % name
    inn = b.get('ИНН') or b.get('ИННФЛ') or b.get('ИННЮЛ')
    share = w.get('Процент')
    if share in (None, '') and isinstance(w.get('Доля'), dict):
        share = w['Доля'].get('Процент')
    parts = [str(name)]
    if inn:
        parts.append('(ИНН %s)' % inn)
    if share not in (None, ''):
        s = str(share)
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
        parts.append('%s%%' % s.replace('.', ','))
    return ' '.join(parts)


def fetch(req, refresh=False):
    """egr + changes: из кэша сессии или из API (повтор того же общества за год бесплатен)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, '%s.json' % req)
    # кэш годен только за сегодняшний день: сессия рутины живет месяц, и
    # снимок 3 декабря 26-го выдавался за свежий (повтор запроса за год бесплатен)
    if (os.path.exists(path) and not refresh
            and date.fromtimestamp(os.path.getmtime(path)) == date.today()):
        return json.load(open(path, encoding='utf-8'))
    from fns_client import ApiFnsClient
    with ApiFnsClient() as c:
        data = {'egr': c.egr(req), 'changes': c.changes(req)}
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return data


def history_lines(data):
    """Записи о смене участников по датам: «дата | было: … | стало: …»."""
    ch = _entity(data.get('changes')) or {}
    snaps = []
    for day, item in sorted((ch.get('Изменения') or {}).items()):
        if isinstance(item, dict) and item.get('Учредители') is not None:
            snaps.append((day, '; '.join(sorted(owner_line(w) for w in _wrappers(item['Учредители'])))))
    out, prev = [], '—'
    for day, now in snaps:
        if now != prev:
            out.append('%s | было: %s | стало: %s' % (day, prev, now))
        prev = now
    return out


def other_events(data):
    """Прочие записи реестра словами (недостоверность, реорганизация, ликвидация)."""
    ch = _entity(data.get('changes')) or {}
    out = []
    for day, item in sorted((ch.get('Изменения') or {}).items()):
        text = item.get('СПВЗ') if isinstance(item, dict) else None
        if text and any(w in text.lower() for w in ('недостовер', 'реорганиз', 'ликвид', 'прекращ', 'банкрот')):
            out.append('%s | %s' % (day, text))
    return out


def registry_profile(inn):
    """Профиль базы с этим подтвержденным ИНН — он дает ссылку, которую откроет читатель."""
    try:
        import fns_registry
    except Exception:                                   # noqa: BLE001
        return None
    for row in fns_registry.REGISTRY:
        if str(row.get('inn') or '') == inn and row.get('decision') in ('confirmed', 'bank'):
            return row.get('company_id')
    return None


def render(data):
    e = _entity(data.get('egr')) or {}
    inn, ogrn = e.get('ИНН') or '', e.get('ОГРН') or ''
    name = e.get('НаимСокрЮЛ') or e.get('НаимПолнЮЛ') or '?'
    status = (e.get('Статус') or '')
    head = '%s, ИНН %s, ОГРН %s%s' % (name, inn, ogrn, (', ' + status) if status else '')
    current = '; '.join(sorted(owner_line(w) for w in _wrappers(e.get('Учредители'))))
    lines = [head, 'Участники сейчас: %s' % (current or 'нет сведений (АО: акционеров ЕГРЮЛ не показывает)')]
    hist = history_lines(data)
    lines += ['История участников по ЕГРЮЛ:'] + (hist or ['записей о смене участников нет'])
    ev = other_events(data)
    if ev:
        lines += ['Другие записи реестра:'] + ev
    return inn, name, '\n'.join(lines)


def save_text(url, title, text):
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, '%s-articles.jsonl' % date.today().isoformat())
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'url': url, 'title': title, 'summary': text}, ensure_ascii=False) + '\n')
    return path


def find(name):
    """Подсказки API-ФНС по названию: ИНН, ОГРН, дата регистрации, прекращено ли."""
    from fns_client import ApiFnsClient
    with ApiFnsClient() as c:
        data = c._request('ac', {'q': name})
    rows = []
    for it in (data or {}).get('items') or []:
        e = it.get('ЮЛ') or it.get('ИП') or {}
        rows.append('%s | ИНН %s | ОГРН %s | регистрация %s%s' % (
            e.get('НаимСокрЮЛ') or e.get('ФИОПолн') or e.get('НаимПолнЮЛ') or '?', e.get('ИНН') or e.get('ИННФЛ') or '',
            e.get('ОГРН') or e.get('ОГРНИП') or '', e.get('ДатаОГРН') or e.get('ДатаРег') or '?',
            (' | прекращено ' + e['ДатаПрекр']) if e.get('ДатаПрекр') else ''))
    return rows


def main(argv):
    if '--find' in argv:
        i = argv.index('--find')
        name = ' '.join(argv[i + 1:i + 2]).strip()
        rows = find(name) if name else []
        print('\n'.join(rows) if rows else 'ФНС ничего не нашла по «%s»' % name)
        return 0 if rows else 1
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        print(__doc__)
        return 2
    req = args[0].strip()
    data = fetch(req, refresh='--refresh' in argv)
    if not _entity(data.get('egr')):
        print('ФНС не нашла общество по %s' % req)
        return 1
    inn, name, text = render(data)
    print(text)
    cid = registry_profile(inn)
    url = SITE % cid if cid else API % inn
    print('\nАдрес источника: %s' % url)
    if not cid:
        print('Профиля с подтвержденным ИНН нет: этот адрес — только для проверки цитаты, в src не ставить '
              '(сначала запись реестра, docs/company_data.md).')
    if '--write' in argv:
        print('Текст для цитаты: %s' % os.path.relpath(save_text(url, 'ЕГРЮЛ: участники %s' % name, text), ROOT))
    try:
        from fns_client import ApiFnsClient, format_stat_summary
        with ApiFnsClient() as c:
            print(format_stat_summary(c.stat()))
    except Exception:                                   # noqa: BLE001
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
