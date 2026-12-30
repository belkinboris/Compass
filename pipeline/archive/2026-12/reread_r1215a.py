# -*- coding: utf-8 -*-
"""Вычитка 15 декабря 2026, партия r1215a: правки, которые таблица FIXES не принимает (замена куска прозы,
дата по реестру, этап в списке events, заметки о реестре). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_15_r1215a.py; тексты статей — data/inbox/triage/sources_2026-12-15_r1215a.json;
реестр — API-ФНС через pipeline/fns_owners.py (15 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_r1215a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_r1215a.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))

BY, DAY = 'вычитка r1215a, 15.12.2026', '2026-12-15'

VED_ASPACE = 'https://www.vedomosti.ru/realty/articles/2026/12/15/1420780-aspace-vikupil-set-multispace'
FNS_DINAMO = 'https://api-fns.ru/api/egr?req=7727467104'

# Запись ЕГРЮЛ (API-ФНС, fns_owners.py 7727467104, 15.12.2026); у «Мультиспейс Тверская» (9727081873) и
# «Мультиспейс Правда» (7842217504) — та же запись в тот же день.
Q_REG = ('2026-12-14 | было: ООО "ФЛЕКС КАПИТАЛ" (ИНН 9727134853) 100% | стало: АО "А СПЭЙС" (ИНН 9702082272) 100%')
# Заголовок статьи «Ведомостей»: бренд латиницей — мужской род глагола (docs/card_title.md, род глагола).
Q_TITLE = 'Оператор Aspace выкупил сеть гибких офисов Multispace'

# (карточка, поле, было, стало, цитата, адрес) — поле-факт целиком, с цитатой в fact_log
FACTS = (
    ('gcd8fe39c', 'date', '2026', '2026-12-14', Q_REG, FNS_DINAMO),
    ('gcd8fe39c', 'title', 'Aspace купила сеть коворкингов Multispace',
     'Aspace купил сеть коворкингов Multispace', Q_TITLE, VED_ASPACE),
)

# (карточка, поле, было, стало) — без цитаты (основание даты; дата этапа «закрыта» — та же, что у карточки)
PLAIN = (
    ('gcd8fe39c', 'date_basis', None, 'registry'),
    ('gcd8fe39c', 'events.1.date', '2026', '2026-12-14'),
)

# (карточка, поле, старый кусок, новый) — замена куска прозы
REPLACE = (
    # Ъ 9184954 (15.12.2026): «компании «Арт-Финанс» (ныне «АГР Холдинг»), которой на тот момент владел бывший
    # президент дилерского холдинга «Авилон» Андрей Павлович. Сейчас данные о владельцах «АГР-Холдинга» в ЕГРЮЛ
    # скрыты». Настоящее время «владеет» устарело.
    ('gd1130c05', 'extra',
     'им целиком владеет президент группы «Авилон» Андрей Павлович.',
     'им тогда целиком владел президент группы «Авилон» Андрей Павлович.'),
    # API-ФНС 15.12.2026: 14.12.2026 «Флекс Капитал» → «А Спэйс» 100% у трех обществ из четырех; «Скайлайн» —
    # по-прежнему у «Флекс Капитала». Фраза «даты перехода трех московских юрлиц не назывались» устарела.
    ('gcd8fe39c', 'law.struct',
     'Петербургскую площадку получило АО «А Спэйс», управляющая компания Aspace: переход 100% ООО «Мультиспейс '
     'Правда» от ООО «Флекс Капитал» зарегистрирован в ЕГРЮЛ 14 декабря 2026 года. Даты перехода трех московских '
     'юрлиц сети не назывались.',
     'Покупатель по реестру — АО «А Спэйс», управляющая компания Aspace. По ЕГРЮЛ, 14 декабря 2026 года 100% долей '
     'ООО «Мультиспейс Правда», ООО «Мультиспейс Динамо» и ООО «Мультиспейс Тверская» перешли от ООО «Флекс '
     'Капитал» к АО «А Спэйс». Четвертое общество сети, ООО «Мультиспейс Скайлайн», на 15 декабря 2026 года '
     'по реестру еще принадлежит «Флекс Капиталу».'),
)

ADD_SRC = ()

_REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py), 15 декабря 2026 года: '
NOTES = {
    'gd1130c05': {'not_parties': (
        'Юрлица из текста источника, не стороны этой сделки (приток, 15 декабря 2026): «Порше Руссланд» и «Порше '
        'Файнэншл Сервисиз Руссланд» — их доли суд включил в конкурсную массу Volkswagen AG, в продажу 2023 года '
        'они не входили. «Арт-Финанс» («Арт Финанс», вычитка r1215a) — прежнее имя покупателя, ООО «АГР Холдинг» (ИНН '
        '9722040390), он уже стоит в карточке профилем.')},
    'gcd8fe39c': {'checked': {'registry_owners': _REG + (
        'ООО «Мультиспейс Динамо» (ИНН 7727467104), ООО «Мультиспейс Тверская» (ИНН 9727081873) и ООО '
        '«Мультиспейс Правда» (ИНН 7842217504): до 17.07.2026 — ООО «Прайдекс Констракшн» и Александр Алейников, '
        '17.07.2026 — «Прайдекс Констракшн» 100%, 08.09.2026 → ООО «Флекс Капитал» (ИНН 9727134853) 100%, '
        '14.12.2026 → АО «А Спэйс» (ИНН 9702082272) 100%. ООО «Мультиспейс Скайлайн» (ИНН 9727100660): с 08.09.2026 '
        '«Флекс Капитал» 100%, перехода к «А Спэйс» на 15.12.2026 нет (23.11.2026 — запись о недостоверности '
        'сведений). У «Флекс Капитала» с 13.08.2026 Ксения Болотова 90,1% и Владислав Бондаренко 9,9%. Продавец — '
        '«Флекс Капитал», покупатель — АО «А Спэйс», дата — день записи ЕГРЮЛ 14.12.2026 (date_basis: registry).')},
                  'not_parties': ('Юрлица из текста источников, не стороны сделки (вычитка r1215a): ООО «ДП Бизнес '
                                  'Пресс» — издатель «Делового Петербурга», «Артек Европа» — из служебного перечня '
                                  'организаций в подвале страницы, к сделке отношения не имеет.')},
    'g3c7dd2e2': {'checked': {'registry_owners': _REG + (
        'ПАО «ТГК-1» (ИНН 7841312071) — акционерное общество: акционеров ЕГРЮЛ не показывает (учредители 2005 '
        'года — ОАО «Карелэнергогенерация», ОАО «Колэнерго», ПАО «Россети Ленэнерго»). Сделка — допэмиссия по '
        'закрытой подписке, продавца нет; круг приобретателей — по решению собрания (ПРАЙМ, Ведомости).')},
                  'not_parties': ('Юрлица из текста источников, не стороны сделки (вычитка r1215a): ПАО «Территориальная '
                                  'генерирующая компания №1» — сама ТГК-1, эмитент допэмиссии; ПАО «Московская '
                                  'объединенная энергетическая компания» (МОЭК) — один из приобретателей, ее акции — '
                                  'средство оплаты; «Агентство Бизнес Новостей» — издание.')},
}


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _get(c, field):
    cur = c
    for part in field.split('.'):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = (cur or {}).get(part)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    if value is None:
        cur.pop(parts[-1], None)
    else:
        cur[parts[-1]] = value


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _absorb(c, field):
    """Запись таблицы правок на это поле остается «примененной»: ее отпечаток — в proofread_absorbed."""
    import review
    for f in review.FIXES:
        if f.get('id') == c['id'] and f.get('field') == field and f.get('new') is not None:
            fp = review.fix_fingerprint(f['new'])
            lst = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
            if fp not in lst:
                lst.append(fp)


def apply(data):
    import fact_edit_guard
    n = 0
    for cid, field, old, new in REPLACE:
        c = _card(data, cid)
        text = _get(c, field) or ''
        if (new and new in text and (old not in text or old in new)) or (not new and old not in text):
            continue
        assert text.count(old) == 1, (cid, field, old[:60])
        _absorb(c, field)
        _set(c, field, text.replace(old, new))
        n += 1
    for cid, field, old, new, quote, url in FACTS:
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _absorb(c, field)
            _set(c, field, new)
            fact_edit_guard.log(c, field, new, quote, url, BY, DAY)
            n += 1
    for cid, field, old, new in PLAIN:
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _set(c, field, new)
            n += 1
    for cid, src in ADD_SRC:
        c = _card(data, cid)
        if src[1] not in [s[1] for s in c.get('src') or [] if len(s) > 1]:
            c.setdefault('src', []).append(list(src))
            n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    return n


def main(write):
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок.' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
