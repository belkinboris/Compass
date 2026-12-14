# -*- coding: utf-8 -*-
"""Вычитка 14 декабря 2026, партия r1214a: правки, которые таблица FIXES не принимает (замена куска прозы,
основание даты, новый источник, заметки о реестре). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_14_r1214a.py; тексты статей — data/inbox/triage/sources_2026-12-14_r1214a.json;
реестр — API-ФНС через pipeline/fns_owners.py (14 декабря 2026, без --write).

    python3 pipeline/archive/2026-12/reread_r1214a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_r1214a.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))

BY, DAY = 'вычитка r1214a, 14.12.2026', '2026-12-14'

IF_995716 = 'https://www.interfax.ru/business/995716'
IF_991408 = 'https://www.interfax.ru/business/991408'
RETAIL_FAS = ('https://www.retail.ru/news/gk-rusagro-vyvedet-na-birzhu-svoyu-produktsiyu-po-predpisaniyu-fas-'
              '30-iyunya-2025-266337/')
RETAIL_TRUST = 'https://www.retail.ru/news/rusagro-peredala-v-upravlenie-dolyu-v-agro-belogore-30-maya-2025-265261/'
PLOSCHAD = 'https://ploschadnews.ru/agro-belogore-pereshlo-pod-rukovodstvo-partnera-ee-osnovatelya-vladimira-zotova/'
IF_1132293 = 'https://www.interfax.ru/business/1132293'
IF_1130010 = 'https://www.interfax.ru/business/1130010'
FNS_AGRO = 'https://projectcompass.ru/api/companies/g1581ce50/fns'

Q_AEROMAR_SHARE = ('Выкуп у структуры германской Lufthansa 49% в АО "Аэромар" - крупнейшей в России компании по '
                   'производству бортового питания - обошелся "Аэрофлоту" в 895 млн рублей')

# (карточка, поле, было, стало, цитата, адрес) — поле-факт целиком, с цитатой в fact_log
Q_AGRO_SHARE = ('ГК "Русагро" , один из ведущих агрохолдингов РФ, закрыла сделку по консолидации 100% долей ООО "ГК '
                'Агро-Белогорье", сообщает компания.')
SHARE_OLD = ('77,5% доли в ООО «ГК «Агро-Белогорье»»; вместе с купленными в 2019 году 22,5% у «Русагро» теперь 100%')
SHARE_NEW = ('77,5% доли в ООО «ГК Агро-Белогорье»; вместе с купленными в 2019 году 22,5% у «Русагро» теперь 100%')

FACTS = (
    ('g97d9fa60', 'eco.share', SHARE_OLD, SHARE_NEW, Q_AGRO_SHARE, IF_991408),
    ('g2c27516d', 'eco.share', '49% акций АО «Аэромар».', '49% акций АО «Аэромар»', Q_AEROMAR_SHARE, IF_1132293),
)

# (карточка, поле, было, стало) — без цитаты (основание даты)
PLAIN = (
    ('g97d9fa60', 'date_basis', 'publication', 'registry'),
)

EXTRA_OLD = ('В собственности «Русагро» осталось 100% ООО «Группа компаний «Агро-Белогорье»». В мае текущего года '
             'новый владелец передал 22,5% долей в доверительное управление АО «Корпорация развития», принадлежащему '
             'Белгородской области. Гендиректор покупаемой компании сменился повторно: с 26 января ООО «ГК '
             'Агро-Белогорье» возглавил Николай Разуваев, сменив Дмитрия Лабурцева, который руководил компанией с '
             'ноября 2024 года.')
EXTRA_NEW = ('По ЕГРЮЛ, 100% ООО «ГК Агро-Белогорье» принадлежат «Русагро». В мае 2025 года губернатор Вячеслав '
             'Гладков сообщил, что «Русагро» отдала часть компании под управление АО «Корпорация «Развитие»» — '
             'структуры белгородских властей; ЕГРЮЛ размер этой доли не называет, а в материалах Арбитражного суда '
             'Белгородской области речь шла о 22,5%. С 26 января 2026 года ООО «ГК Агро-Белогорье» руководит Николай '
             'Разуваев: он сменил Дмитрия Лабурцева, который возглавлял компанию с ноября 2024 года.')

# (карточка, поле, старый кусок, новый) — замена куска прозы
REPLACE = (
    ('g97d9fa60', 'law.struct',
     'в котором «Русагро» оспаривала решения собрания участников 25 апреля 2024 года: ее представителя, '
     'владевшего тогда 22,5%, на собрание не допустили.',
     'в котором «Русагро», владевшая тогда 22,5%, оспаривала решения собрания участников 25 апреля 2024 года: '
     'ее представителя на собрание не допустили.'),
    ('g97d9fa60', 'law.appr',
     'С 1 июля 2025 на Национальной товарной бирже раз в неделю торгуются свиные полутуши 2 категории — не '
     'меньше 340 тонн.',
     'Торги свиными полутушами 2 категории на Национальной товарной бирже должны были начаться 1 июля 2025 года; '
     'их планировали проводить раз в неделю, не меньше 340 тонн за сессию.'),
    ('g97d9fa60', 'eco.rationale',
     'После консолидации «Русагро» станет вторым производителем свинины в РФ. Ожидается синергия в сельхоз- и '
     'мясном направлениях группы.',
     'В сообщении о закрытии сделки «Русагро» написала, что с «Агро-Белогорьем» выйдет на второе место в '
     'России по выпуску свинины и получит синергию между сельскохозяйственным и мясным бизнесом группы.'),
    ('g97d9fa60', 'eco.fin',
     ' В той же отчетности указано гарантийное обеспечение на случай доначисления налогов за 2021–2024 — около '
     '6 млрд ₽.',
     ''),
    ('g97d9fa60', 'extra', EXTRA_OLD, EXTRA_NEW),
    ('g2c27516d', 'eco.val',
     'Цену в 895 млн ₽ «Аэрофлот» раскрыл в отчетности по МСФО. Балансовая стоимость',
     'По отчетности «Аэрофлота» по МСФО, балансовая стоимость'),
    ('g67cacd7e', 'eco.target_fin',
     ' Основной объем перевозок обеспечивает авиакомпания «Россия» из группы «Аэрофлот».',
     ''),
    ('g67cacd7e', 'eco.context',
     'а бюджет Санкт-Петербурга получил от концессии более 15 млрд ₽.',
     'а бюджет Санкт-Петербурга получил от концессии более 15 млрд ₽. Базовый перевозчик «Пулково» — '
     'авиакомпания «Россия» из группы «Аэрофлот».'),
)

# (карточка, [название, адрес]) — источник дописывается в конец src
ADD_SRC = (
    ('g97d9fa60', ['Retail.ru', RETAIL_TRUST]),
)

_REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py), 14 декабря 2026 года: '
NOTES = {
    'g97d9fa60': {'checked': {'registry_owners': _REG + (
        'ООО «ГК Агро-Белогорье» (ИНН 3123160948): с 2014 года Владимир Зотов 72,5%, Александр Соловьев 22,5%, '
        'Лариса Ковалева 5% (с 2010 года); 20.08.2019 доля Соловьева (22,5%) перешла к ООО «Группа компаний '
        '«Русагро»» (ИНН 7728278043; 2019–2022 — Ros Agro PLC); 27.09.2024 — «Русагро» 47,5%, Зотов 47,5%; '
        '13.11.2024 — «Русагро» 100%, Зотов вышел. Запись о выходе Ковалевой в выдаче API неполна (в истории — '
        'смена 2014 года); что ее 5% были у нее до сделки, пишут Интерфакс и Право.ru. Продавцы — Зотов и '
        'Ковалева, дата — день записи ЕГРЮЛ 13.11.2024 (date_basis: registry). Покупатель в реестре — '
        'ООО «Группа компаний «Русагро»», дочернее общество группы: в схеме группа, это верно.')}},
    'g2c27516d': {'checked': {'registry_owners': _REG + (
        'АО «Аэромар» (ИНН 7712045131) — акционерное общество: акционеров реестр не показывает. В учредителях с '
        '09.09.2002 ПАО «Аэрофлот» и LSG Sky Chefs UK Limited; 17.11.2026 LSG Sky Chefs UK из учредителей выбыла, '
        'остался «Аэрофлот». Продавец Truffle 2 GmbH назван в распоряжении президента № 74-рп от 16.03.2026; '
        'акции зачислены «Аэрофлоту» 01.09.2026 (сущфакт, Интерфакс, RB.ru).')}},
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
