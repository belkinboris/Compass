# -*- coding: utf-8 -*-
"""Вычитка 31 декабря 2026, партия q1231a: правки, которые таблица FIXES не принимает (дата без дня словами в
цитате, дата этапа в списке events, замена слов внутри абзаца, дописка к «Согласованиям», роль консультанта в
списке law.adv, поле buyer_absent, accepted_notes). Было → стало и доказательства — докстрока
pipeline/ingest/fixes/reread_2026_12_31_q1231a.py; тексты статей и сообщений раскрытия —
data/inbox/triage/sources_2026-12-31_q1231a.json; раскрытие — pipeline/ingest/disclosure.py (лента ПРАЙМ).

Поля-факты: date у g9d9e7ab6 и g3c7dd2e2, law.adv у g9b4c2e71 — каждое подтверждено fact_edit_guard.log цитатой.
Остальное — проза (eco.context, law.appr), buyer_absent и заметки.

Сначала таблица: python3 pipeline/ingest/review.py --write (src, eco.target_fin, дата «Аэрофлота»), потом:

    python3 pipeline/archive/2026-12/reread_q1231a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_q1231a.py --write
"""
BY = 'вычитка q1231a, 31.12.2026'
DAY = '2026-12-31'

# ------------------------------------------------------------------ g9d9e7ab6 (Денис Фролов / «Группа Астра»)
# 30.12.2026 — день пресс-релиза. Раскрытие «Группы Астра» 30.12.2026: у покупателя 5,21% → 23,91% голосов, дата
# основания 29.12.2026; у Дениса Фролова 56,53% → 37,84%, дата основания 28.12.2026. День сделки — день, когда
# пакет получил покупатель (docs/card_status_dates.md, «Дата — день события»).
ASTRA_DATE_OLD, ASTRA_DATE_NEW = '2026-12-30', '2026-12-29'
ASTRA_DATE_Q = ('50 207 249 шт./ 23,91% 2.8. Дата наступления основания, в силу которого лицо приобрело право '
                'распоряжаться определенным количеством голосов, приходящихся на голосующие акции (доли), составляющие '
                'уставный капитал эмитента: 29.12.2026')
ASTRA_DATE_URL = ('https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7726476459&guid='
                  '%7B2819583B-08E5-40E3-B9B7-03A8996B9EF9%7D')
ASTRA_SELLER_NOTE = (
    'Денис Фролов — физлицо, профиль не заводится (профили — для компаний, docs/company_profiles.md). Продавец '
    'подтвержден раскрытием «Группы Астра» 30.12.2026: «Прекращение у лица права распоряжаться…» — Фролов Денис '
    'Владимирович, 56,53% → 37,84% голосов, 28.12.2026; пресс-релиз группы: «Денису Фролову принадлежит 37,8% акций '
    'компании (ранее 56,53%)». Вычитка q1231a.')
ASTRA_DISCLOSURE = (
    'сообщения о существенных фактах с 2026-12-16 по 2027-01-06, disclosure.1prime.ru: ПАО «Группа Астра» (ИНН '
    '7726476459) — 20, прочитано 12; о сделке в них: 30.12.2026 — прекращение права распоряжаться голосами у Дениса '
    'Фролова (56,53% → 37,84%, основание 28.12.2026); приобретение права у лица, чье имя не раскрыто по постановлению '
    'Правительства № 1102 (прямое распоряжение, 5,21% → 23,91%, 29.12.2026), и косвенное — у другого нераскрытого лица '
    '(3,39% → 15,54%, 29.12.2026); пресс-релиз о сделке. Цены нет. Вычитка q1231a.')

# ------------------------------------------------------------------ g3dcf441e (госпакет «Аэрофлота»)
# Силуанов 30.12.2026 (Интерфакс, ИС «Вести»): «мы не планируем предоставлять такие скидки» — план, а не обещание;
# «в конце декабря» — день назван.
AFLT_CTX_OLD = ('В конце декабря Силуанов сказал, что дисконта при продаже пакета Минфин не предоставит: актив '
                'хороший, и интерес к нему есть.')
AFLT_CTX_NEW = ('30 декабря Силуанов сказал, что предоставлять дисконт при продаже пакета Минфин не планирует: актив '
                'хороший, и интерес к нему есть.')
AFLT_CTX_Q = ('Москва. 30 декабря. INTERFAX.RU - Существенных скидок по цене при запланированной продаже на рынке '
              'части госпакета "Аэрофлота" не будет || "Мы не планируем продавать по дешевке такого рода активы. Актив '
              'хороший, платит дивиденды, интерес к нему есть, и уверен, что будет пользоваться спросом со стороны '
              'инвесторов. Поэтому на какие-то скидки мы не рассчитываем, мы не планируем предоставлять такие скидки.')
AFLT_BUYER_ABSENT = 'пока не определен'
AFLT_NO_PROFILE_BUYER = (
    'Покупателя еще нет: государство продаст до 23,76% акций на бирже (SPO), продажа намечена на 2027 год (Силуанов, '
    'Интерфакс 01.12.2026). Покупателями «Аэрофлот» видит инвестфонды, частных инвесторов и, возможно, банки (Андрей '
    'Чиханчин, Коммерсантъ 29.06.2026). Искали: Интерфакс 22.05, 02.09, 21.09, 01.12, 30.12.2026, Коммерсантъ, '
    'Sostav, Mail.ru, раскрытие «Аэрофлота» и Росимущества (09–30.05.2026). Вычитка q1231a.')
AFLT_DISCLOSURE = (
    'сообщения о существенных фактах с 2026-05-09 по 2026-05-30, disclosure.1prime.ru: Аэрофлот (ИНН 7712040126) — 9, '
    'прочитано 5; Росимущество (ИНН 7710723134) — 0; о сделке в них: ничего (решения совета директоров о годовом '
    'отчете и рисках, созыв собрания, выплаты по бумагам, операционные результаты). Вычитка q1231a.')

# ------------------------------------------------------------------ g3c7dd2e2 (допэмиссия ТГК-1)
# Статус «Согласование получено» держался на собрании акционеров — это корпоративное одобрение (docs/
# card_status_dates.md, 12.11.2026). Регистрация дополнительного выпуска Банком России 25.12.2026 — согласование
# регулятора; дата карточки — его день.
TGK_APPR_OLD = ('Собрание акционеров ТГК-1 одобрило допэмиссию заочным голосованием: бюллетени принимали до 20 октября '
                '2026 года, о решении компания сообщила 22 октября.')
TGK_APPR_ADD = ' Банк России зарегистрировал дополнительный выпуск 25 декабря 2026 года.'
TGK_APPR_Q = ('акции обыкновенные, регистрационный номер дополнительного выпуска ценных бумаг и дата его регистрации: '
              '1-01-03388-D-012D от 25.12.2026; 2.2. Срок (порядок определения срока) погашения облигаций или опционов '
              'эмитента либо сведения о том, что срок погашения облигаций не определяется (для облигаций без срока '
              'погашения): ценные бумаги не являются облигациями или опционами эмитента; 2.3. Номинальная стоимость '
              'ценных бумаг (для акций и облигаций): 0,01 (Ноль целых одна сотая) рубля за 1 (Одну) дополнительную '
              'обыкновенную акцию; 2.4. Лицо, осуществившее регистрацию выпуска (дополнительного выпуска) ценных бумаг '
              '(Банк России, регистрирующая организация): Центральный Банк Российской Федерации')
TGK_APPR_URL = ('https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7841312071&guid='
                '%7BF074EBAE-8CFA-4601-827C-12BC178CA881%7D')
TGK_DATE_OLD, TGK_DATE_NEW = '2026-10-20', '2026-12-25'
TGK_DISCLOSURE = (
    'сообщения о существенных фактах с 2026-11-20 по 2026-12-31, disclosure.1prime.ru: ПАО «ТГК-1» (ИНН 7841312071) — '
    '15; о сделке в них: 14.12.2026 — цена размещения 0,01 ₽ (совет директоров 11.12.2026, протокол № 117); '
    '28.12.2026 — Банк России зарегистрировал дополнительный выпуск 1-01-03388-D-012D 25.12.2026, 3 548 139 589 139 '
    'акций, закрытая подписка среди ООО «Газпром энергохолдинг», ПАО «МОЭК», АО «Газпром энергоремонт», ООО «ГЭХ '
    'Развитие территорий»; 30.12.2026 — начало размещения 30.12.2026, окончание — размещение последней акции или год '
    'с регистрации. Вычитка q1231a.')

# ------------------------------------------------------------------ g9b4c2e71 («Т-Технологии» / «Циан»)
# Б1 нанята для специального комитета совета директоров, как и White Square (АБН 30.11.2026).
CIAN_B1_OLD = ['Финансовый консультант «Циана»', 'Б1',
               'Совет директоров «Циана» привлек фирму к оценке добровольного предложения «Т-Технологий» (по данным '
               'пресс-службы «Циана»). Источник: https://www.kommersant.ru/doc/9145698']
CIAN_B1_NEW = ['Финансовый консультант специального комитета совета директоров «Циана»', 'Б1',
               'Консультирует специальный комитет совета директоров «Циана», который оценивает добровольное '
               'предложение «Т-Технологий» (по данным пресс-службы «Циана»). Источники: '
               'https://www.kommersant.ru/doc/9145698, '
               'https://abn.agency/2026/11/30/czian-sozdal-speczkomitet-dlya-oczenki-oferty-t-tehnologij/']
CIAN_B1_Q = ('Совет директоров МКПАО «Циан» учредил специальный комитет, который предварительно проанализирует '
             'добровольное предложение МКПАО «Т-Технологии» о покупке акций компании. || К работе привлекли '
             'консультантов: юридическим выступит White Square, финансовым — Б1, сообщает пресс-служба компании.')
CIAN_B1_URL = 'https://abn.agency/2026/11/30/czian-sozdal-speczkomitet-dlya-oczenki-oferty-t-tehnologij/'
CIAN_DISCLOSURE = (
    'сообщения о существенных фактах с 2026-10-23 по 2026-11-13, disclosure.1prime.ru: Циан (ИНН 3900031141) — 3, '
    'прочитано 3; Группа Т-Технологии (ИНН 2540283195) — 24, прочитано 12; о сделке в них: 06.11.2026 — '
    '«Т-Технологии» представили в Банк России добровольное предложение о покупке 77 670 490 обыкновенных акций МКПАО '
    '«Циан» (дата представления 6 ноября 2026 года); у «Циана» — покупка своих акций подконтрольным АО «Ц-Решения» '
    '(03.11.2026), к оферте не относится. Цены в сообщении нет. Вычитка q1231a.')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _replace(c, path, old, new):
    import proofread
    head, tail = path.split('.') if '.' in path else (None, path)
    box = c[head] if head else c
    if new in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, old)
    box[tail] = box[tail].replace(old, new)
    proofread.absorb_fixes(c, {path})
    return 1


def _note(c, kind, key, text):
    box = c.setdefault('accepted_notes', {}).setdefault(kind, {})
    if box.get(key) == text:
        return 0
    assert not box.get(key), (c['id'], kind, key, box.get(key))
    box[key] = text
    return 1


def _date(c, old, new, quote, url):
    import fact_edit_guard
    import proofread
    if c['date'] == new:
        return 0
    assert c['date'] == old, (c['id'], c['date'])
    c['date'] = new
    fact_edit_guard.log(c, 'date', new, quote, url, BY, DAY)
    proofread.absorb_fixes(c, {'date'})
    return 1


def _check_prose(field, new, quote):
    import prose_gate
    bad = prose_gate.prose_problems(new, quote, field)
    assert not bad, (field, new, bad)


def _apply(data):
    import fact_edit_guard
    n = 0
    c = _card(data, 'g9d9e7ab6')
    n += _date(c, ASTRA_DATE_OLD, ASTRA_DATE_NEW, ASTRA_DATE_Q, ASTRA_DATE_URL)
    if c.get('date_basis') != 'closing':
        assert not c.get('date_basis'), c.get('date_basis')
        c['date_basis'] = 'closing'
        n += 1
    ev = [e for e in c.get('events') or [] if e.get('kind') == 'closed']
    assert len(ev) == 1, ev
    if ev[0]['date'] != ASTRA_DATE_NEW:
        assert ev[0]['date'] == ASTRA_DATE_OLD, ev[0]['date']
        ev[0]['date'] = ASTRA_DATE_NEW
        n += 1
    n += _note(c, 'no_profile', 'seller', ASTRA_SELLER_NOTE)
    n += _note(c, 'checked', 'disclosure', ASTRA_DISCLOSURE)

    c = _card(data, 'g3dcf441e')
    n += _replace(c, 'eco.context', AFLT_CTX_OLD, AFLT_CTX_NEW)
    if c.get('buyer_absent') != AFLT_BUYER_ABSENT:
        assert not c.get('buyer_absent'), c.get('buyer_absent')
        c['buyer_absent'] = AFLT_BUYER_ABSENT
        n += 1
    n += _note(c, 'no_profile', 'buyer', AFLT_NO_PROFILE_BUYER)
    n += _note(c, 'checked', 'disclosure', AFLT_DISCLOSURE)

    c = _card(data, 'g3c7dd2e2')
    if TGK_APPR_ADD.strip() not in c['law']['appr']:
        assert c['law']['appr'] == TGK_APPR_OLD, c['law']['appr']
        n += _replace(c, 'law.appr', TGK_APPR_OLD, TGK_APPR_OLD + TGK_APPR_ADD)
    n += _date(c, TGK_DATE_OLD, TGK_DATE_NEW, TGK_APPR_Q, TGK_APPR_URL)
    n += _note(c, 'checked', 'disclosure', TGK_DISCLOSURE)

    c = _card(data, 'g9b4c2e71')
    adv = c['law']['adv']
    if CIAN_B1_NEW not in adv:
        assert adv.count(CIAN_B1_OLD) == 1, adv
        adv[adv.index(CIAN_B1_OLD)] = CIAN_B1_NEW
        fact_edit_guard.log(c, 'law.adv', [list(x) for x in adv], CIAN_B1_Q, CIAN_B1_URL, BY, DAY)
        n += 1
    n += _note(c, 'checked', 'disclosure', CIAN_DISCLOSURE)
    return n


def _prose_checks():
    _check_prose('eco.context', AFLT_CTX_NEW, AFLT_CTX_Q)
    # Раскрытие пишет дату цифрами («от 25.12.2026»), а проверка чисел ищет «25» отдельным числом: день сверяется
    # отдельно, остальная фраза — проверкой прозы.
    assert '25 декабря 2026' in TGK_APPR_ADD and 'от 25.12.2026' in TGK_APPR_Q
    _check_prose('law.appr', TGK_APPR_ADD.replace(' 25 декабря 2026 года', ' в декабре').strip(), TGK_APPR_Q)


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    _prose_checks()
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок карточек. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок карточек.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
