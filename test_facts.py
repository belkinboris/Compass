# -*- coding: utf-8 -*-
"""Слой фактов (facts.py) и подтверждение чтением (pipeline/facts_confirm.py).

Что здесь проверяется — не «код делает заложенное», а границы механизма:
правило только предлагает (basis rule), в расчет идет только verified,
изменение карточки делает прочитанный факт stale, два несогласных чтения
дают disputed, а не «победил первый»; арифметика — отдельный уровень.
"""
import re
import facts
from pipeline import facts_confirm as fc

REG = {'t1': {'company_id': 't1', 'decision': 'confirmed', 'inn': '7700000001'},
       'bank1': {'company_id': 'bank1', 'decision': 'bank', 'inn': '7700000002'}}
CTX = {'registry': REG, 'lot_ids': {'lot1'}}


def _deal(**kw):
    d = {'id': 'd1', 'title': 'X купил 100% ООО «Ромашка»', 'type': 'M&A', 'status': 'Закрыта', 'date': '2024-03-01',
         'sum': '1 000 млн ₽', 'target': 't1', 'buyer': 'b1', 'seller': 'Продавец', 'ind': 'ИТ и интернет',
         'eco': {'share': 'Куплено 100% долей'}}
    d.update(kw)
    return d


def _verified(d):
    f = facts.derive(d, CTX)
    for key in ('stake', 'price'):
        f[key]['basis'] = 'verified'
    f['price']['scope'] = 'equity'
    f['price']['attribution'] = 'parties'
    f['target']['perimeter'] = 'verified'
    f['target']['perimeter_report'] = {'inn': '7700000001', 'year': 2023, 'revenue_rub': 5e8}
    f['nature']['control_change_basis'] = 'verified'
    return facts.derive(dict(d, facts=f), CTX)


def test_rules_only_propose_and_multiple_needs_verified():
    f = facts.derive(_deal(), CTX)
    assert f['stake'] == dict(f['stake'], value=100.0, basis='rule')
    assert f['price']['meaning'] == 'disclosed' and f['price']['basis'] == 'rule' and f['price']['value_rub'] == 1e9
    assert f['admitted']['count'] is True
    # деньги только из прочитанных цен — и для графиков, и для списка крупнейших
    assert f['admitted']['purchase_sums'] is False and f['reasons']['purchase_sums'] == 'price_not_read'
    assert f['admitted']['top_purchases'] is False and f['reasons']['top_purchases'] == 'price_not_read'
    assert f['admitted']['multiple_text'] is False and f['reasons']['multiple_text'] == 'price_not_verified'
    v = _verified(_deal())
    assert v['admitted']['multiple_text'] is True and v['admitted']['top_purchases'] is True


def test_metrics_admit_independently():
    # цена не названа — число сделок и отрасль считаются, суммы нет
    f = facts.derive(_deal(sum='Не раскрыта'), CTX)
    assert f['admitted']['count'] and f['admitted']['industry'] and not f['admitted']['purchase_sums']
    assert f['reasons']['purchase_sums'] == 'price_not_disclosed'
    # доля не названа, цена прочитана — суммы считаются, мультипликатор нет
    d = _deal(eco={'share': '—'}, title='X купил ООО «Ромашка»')
    f = facts.derive(d, CTX); f['price']['basis'] = 'read'; f['price']['attribution'] = 'parties'
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['admitted']['purchase_sums'] and f['reasons']['multiple_text'] in ('control_change_not_verified', 'price_not_verified', 'stake_not_verified')
    # допэмиссия — не покупка ни для сумм, ни для мультипликатора
    f = facts.derive(_deal(type='Инвестиция', title='Допэмиссия в пользу X'), CTX)
    assert f['nature']['cash_in'] and not f['admitted']['purchase_sums'] and f['reasons']['purchase_sums'] == 'not_purchase'
    # незакрытые торги — стартовая цена, не покупка
    f = facts.derive(_deal(type='Продажа с торгов', status='Обсуждается'), CTX)
    assert f['reasons']['purchase_sums'] == 'auction_open'
    # банк и лот — не мультипликатор, но суммы считаются
    assert facts.derive(_deal(target='bank1'), CTX)['reasons']['multiple_text'] == 'target_bank'
    assert facts.derive(_deal(target='lot1'), CTX)['reasons']['multiple_text'] == 'target_lot'
    assert facts.derive(_deal(target='unknown-co'), CTX)['reasons']['multiple_text'] == 'target_unconfirmed'


def test_verified_fact_survives_derive_but_goes_stale_when_card_changes():
    d = _deal()
    d['facts'] = _verified(d)
    again = facts.derive(d, CTX)
    assert again['price']['basis'] == 'verified' and again['admitted']['multiple_text']
    # сумма карточки изменилась (энрич принес другую цену) — факт цены stale, допуск снят
    changed = dict(d, sum='2 000 млн ₽')
    f = facts.derive(changed, CTX)
    assert f['price']['basis'] == 'stale' and f['price']['stale_from'] == 'verified'
    assert not f['admitted']['multiple_text'] and f['reasons']['multiple_text'] == 'stale'
    assert not f['admitted']['top_purchases']
    # доля не менялась — ее факт остался verified
    assert f['stake']['basis'] == 'verified'


def test_stale_fact_survives_a_second_derive_without_losing_its_data():
    """Баг, пойманный 21 сентября 2026 (KNOWN_ISSUES.md, «Проверенный факт
    слоя фактов может тихо превратиться обратно в rule»): первый derive()
    после правки поля помечает факт stale (данные целы), но ВТОРОЙ derive()
    без промежуточного повторного чтения раньше терял disputed/readings/
    quote безвозвратно — карточка выглядела так, будто ее никогда не читали.
    stale обязан остаться stale (и сохранить содержимое) сколько угодно
    подряд вызовов derive(), пока facts_confirm.py не перечитает явно."""
    d = _deal()
    d['facts'] = _verified(d)
    d['facts']['price']['disputed'] = [{'value_rub': 1}, {'value_rub': 2}]
    d['facts']['target']['perimeter_report'] = {'inn': '7700000001', 'year': 2023}

    changed = dict(d, sum='2 000 млн ₽', target='bank1')
    once = facts.derive(changed, CTX)
    assert once['price']['basis'] == 'stale' and once['price']['disputed'] == [{'value_rub': 1}, {'value_rub': 2}]
    assert once['target']['perimeter'] == 'stale' and once['target']['perimeter_report'] == {'inn': '7700000001', 'year': 2023}

    twice = facts.derive(dict(changed, facts=once), CTX)
    assert twice['price']['basis'] == 'stale' and twice['price']['disputed'] == [{'value_rub': 1}, {'value_rub': 2}]
    assert twice['target']['perimeter'] == 'stale' and twice['target']['perimeter_report'] == {'inn': '7700000001', 'year': 2023}
    assert twice == once

    # поле вернули как было — hash снова совпадает, но stale не «оживает» сам:
    # это осознанный выбор (см. докстроку facts.py), нужен явный повторный
    # читатель, а не совпадение хэша задним числом
    reverted = facts.derive(dict(d, facts=twice), CTX)
    assert reverted['price']['basis'] == 'stale'
    assert reverted['target']['perimeter'] == 'stale'


def test_derive_is_idempotent_on_the_live_base():
    import json
    from pipeline import fns_registry
    base = json.load(open('static/data/deals_promoted.json', encoding='utf-8'))
    ctx = facts.build_ctx(base, fns_registry.REGISTRY)
    for d in base['deals'][:300]:
        once = facts.derive(d, ctx)
        assert facts.derive(dict(d, facts=once), ctx) == once, d['id']


def test_number_checks_catch_units_currency_and_package_price():
    d = _deal()
    d['facts'] = facts.derive(d, CTX)
    assert facts.number_checks(d) == []
    d['facts']['price']['value_rub'] = 1e15
    assert 'price_out_of_range' in facts.number_checks(d)
    d['facts']['price']['value_rub'] = 1e12  # «1 000 млн» не может быть триллионом
    assert 'unit_mismatch' in facts.number_checks(d)
    d = _deal(sum='$150 млн')
    d['facts'] = facts.derive(d, CTX)
    assert facts.number_checks(d) == [], "пересчет по курсу ЦБ — не ошибка"
    for k in ('currency', 'amount', 'fx_rate', 'fx_date', 'fx_method'):
        d['facts']['price'].pop(k, None)
    d['facts']['price']['value_rub'] = 1.5e10
    assert 'foreign_currency' in facts.number_checks(d), "рубли вписаны без пересчета"


# ---------- цена в валюте (26 сентября 2026) ----------

def test_foreign_price_is_converted_at_the_cbr_rate_of_the_deal_date(monkeypatch):
    """Твердая цена одной суммой в долларах или евро пересчитывается в рубли
    по курсу ЦБ на дату сделки; исходная сумма и курс остаются в факте."""
    import fx
    monkeypatch.setattr(fx, '_table', {'USD': {'2024-02-29': 90.0, '2024-03-01': 91.0},
                                       'EUR': {'2024-03-01': 99.0}})
    p = facts.derive(_deal(sum='$484 млн'), CTX)['price']
    assert p['meaning'] == 'foreign_currency' and facts.firm_price(p) and p['value_rub'] == round(484e6 * 91.0)
    assert (p['currency'], p['amount'], p['fx_rate'], p['fx_date'], p['fx_method']) == \
        ('USD', 484e6, 91.0, '2024-03-01', 'day')
    assert facts.derive(_deal(sum='531 млн €'), CTX)['price']['value_rub'] == round(531e6 * 99.0)
    # выходной — последний курс до даты; только месяц — средний за месяц
    assert facts.derive(_deal(sum='$1 млн', date='2024-03-03'), CTX)['price']['fx_date'] == '2024-03-01'
    assert facts.derive(_deal(sum='$1 млн', date='2024-02'), CTX)['price']['fx_method'] == 'month_avg'
    # «до вычета долга» — цена вместе с долгом, на долю не делится
    assert facts.derive(_deal(sum='$3,2 млрд (до вычета долга)'), CTX)['price']['scope'] == 'ev'


def test_foreign_price_is_not_converted_when_it_is_not_one_firm_price(monkeypatch):
    """Оценка, диапазон, «до», две суммы в строке, другая валюта, год без
    месяца, курс старше недели — рублей не появляется, смысл остается «сумма
    в валюте»."""
    import fx
    monkeypatch.setattr(fx, '_table', {'USD': {'2024-03-01': 91.0}, 'EUR': {'2024-03-01': 99.0}})
    for text in ('до $150 млн', '$25–50 млн (по оценке)', '≈€500 млн', 'более $1 млрд',
                 '€1 + €100 млн (погашение долга)', '$12 млн (в т.ч. $10 млн от фонда)',
                 '851 млн датских крон (более $113,5 млн)'):
        p = facts.derive(_deal(sum=text), CTX)['price']
        assert p['value_rub'] is None and p['meaning'] == 'foreign_currency', text
    assert facts.derive(_deal(sum='$1 млн', date='2024'), CTX)['price']['value_rub'] is None
    assert facts.derive(_deal(sum='$1 млн', date='2024-03-20'), CTX)['price']['value_rub'] is None


# ---------- подтверждение чтением ----------

def test_reading_checks_value_against_quote():
    assert fc.stake_supported(100.0, 'Arenadata приобрела 100% долей ООО «Убик»')
    assert not fc.stake_supported(100.0, 'консолидировала 100% долей')
    assert fc.stake_supported(100.0, 'покупатель стал единственным владельцем компании')
    assert fc.price_supported(1.8e9, 'Сумма сделки составила 1,8 млрд руб.')
    assert not fc.price_supported(1.8e9, 'Сумма сделки составила 2 млрд руб.')
    assert fc.date_supported('2026-04-21', 'Сделка закрыта 21 апреля.')
    assert not fc.date_supported('2026-04-21', 'Сделка закрыта в мае.')
    assert fc.date_supported('2026-11-03', '03 ноября 2026 в 18:08 В Перми выставили на продажу здание.')
    assert not fc.date_supported('2026-11-13', '03 ноября 2026 в 18:08 В Перми выставили на продажу здание.')
    assert fc.entity_supported('ООО «Убик»', 'разработчик ООО «Убик» продан')
    assert not fc.entity_supported('ООО «Убик»', 'разработчик продан')


def test_check_reading_flags_quote_not_in_source_and_bad_values():
    card = _deal(src=[['Интерфакс', 'https://x/1']])
    texts = {'https://x/1': 'X купил 100% долей ООО «Ромашка» за 1 млрд руб. Сделка закрыта 1 марта.'}
    good = {'id': 'd1', 'reader': 'A',
            'price': {'value_rub': 1e9, 'meaning': 'disclosed', 'scope': 'equity',
                      'quote': 'X купил 100% долей ООО «Ромашка» за 1 млрд руб.', 'source': 'https://x/1'},
            'date': {'value': '2024-03-01', 'meaning': 'closing', 'quote': 'Сделка закрыта 1 марта.', 'source': 'https://x/1'},
            'nature': {'control_change': True, 'quote': 'X купил 100% долей'},
            'stake': {'value': 100, 'object': 'ООО «Ромашка»', 'event': 'closing',
                      'quote': 'X купил 100% долей ООО «Ромашка»', 'source': 'https://x/1'},
            'perimeter': {'ok': True, 'entity': 'ООО «Ромашка»', 'quote': 'X купил 100% долей ООО «Ромашка»', 'source': 'https://x/1'}}
    norm, problems = fc.check_reading(good, card, texts)
    assert problems == [], problems
    assert norm['price']['quote_checked'] is True
    bad = dict(good, price=dict(good['price'], quote='X купил компанию за 1 млрд руб.'))
    _, problems = fc.check_reading(bad, card, texts)
    assert any('цитата не найдена' in p for p in problems)
    bad = dict(good, stake=dict(good['stake'], value=51))
    _, problems = fc.check_reading(bad, card, texts)
    assert any('не выводится из цитаты' in p for p in problems)
    # цена читателя расходится с суммой карточки — сначала правка карточки
    bad = dict(good, price=dict(good['price'], value_rub=2e9, quote='X купил 100% долей ООО «Ромашка» за 1 млрд руб.'))
    _, problems = fc.check_reading(bad, card, texts)
    assert problems


def test_two_readers_agree_verified_disagree_disputed():
    a = {'_key': 'stake', 'value': 100.0, 'event': 'closing', 'quote': 'X купил 100% долей ООО «Ромашка» у продавца за деньги',
         'quote_checked': True, 'source': 'https://example.com/a'}
    b = dict(a, reader='B')
    assert fc._basis_for([a, b])[0] == 'verified'
    assert fc._basis_for([a, dict(b, value=51.0)])[0] == 'disputed'
    assert fc._basis_for([a])[0] == 'read'
    # цитаты не сверены с текстом, но совпадают на восемь слов — verified; разные — read
    a2, b2 = dict(a, quote_checked=None), dict(b, quote_checked=None)
    # источника в кэше нет, цитата не сверена — одинаковые цитаты двух чтений
    # больше НЕ дают verified: статус не может быть сильнее основания
    assert fc._basis_for([a2, b2])[0] == 'read'
    assert fc._basis_for([a2, dict(b2, quote='совсем другая фраза о том же')])[0] == 'read'


def test_perimeter_both_refuted_is_not_disputed():
    """21 октября 2026: оба читателя честно сказали «периметр не подтвержден»
    (ok=false) про g18413e61 и четыре похожих карточки, но basis вышел
    `disputed` («два чтения разошлись»), хотя разногласия не было — просто
    один читатель не указал `report` (денежный знаменатель не нужен, когда
    ok=false). `_agree()` сравнивал (inn, year) даже при ok=false с обеих
    сторон. Теперь при ok=false с обеих сторон знаменатель не сравнивается —
    согласие при разном (или отсутствующем) report не считается спором."""
    a = {'_key': 'perimeter', 'ok': False, 'entity': 'ООО «Учи.ру»', 'covers_business': False,
         'quote': 'группа компаний Учи.ру развивает Учи.Дома, Учи.Ответы, ЯКласс',
         'quote_checked': True, 'source': 'https://example.com/a'}
    b = dict(a, reader='B', report={'inn': '7704821246', 'year': 2022})
    assert fc._basis_for([a, b])[0] == 'verified'
    # ok=true с обеих сторон — знаменатель (отчет) по-прежнему обязан совпасть
    a2 = dict(a, ok=True, report={'inn': '111', 'year': 2024})
    b2 = dict(b, ok=True, report={'inn': '222', 'year': 2024})
    assert fc._basis_for([a2, b2])[0] == 'disputed'
    # ok не совпадает — настоящий спор
    assert fc._basis_for([a, dict(b, ok=True)])[0] == 'disputed'


def test_flat_normalizes_decomposed_unicode():
    """22 октября 2026, mid-ilyinskaya: кэш vedomosti.ru хранил «й» в тексте
    «многопрофильный» разложенным по НФД — «и» (U+0438) + отдельная breve
    (U+0306), а не одной буквой «й» (U+0439). Дословно совпадающая цитата
    читателя (обычная, НФЦ-буква) не находилась в тексте ни единым символом —
    `flat()` сравнивал посимвольно, не канонизируя форму. 5 источников из 312
    в кэше несут этот же дефект (чаще «й», иногда «е»)."""
    decomposed = 'многопрофильный'.replace('й', 'й')
    assert decomposed != 'многопрофильный'  # разные байты, видимо одна буква
    assert fc.flat('многопрофильный госпиталь') == fc.flat(decomposed + ' госпиталь')
    assert fc.flat('многопрофильный') in fc.flat('это ' + decomposed + ' корпус')


def test_third_review_rules():
    """Третий разбор рецензента (6 сентября 2026): спорная дата блокирует
    денежные показатели; подозрение на дубль — тоже; смена контроля должна быть
    подтверждена сама по себе; периметр — привязан к конкретному отчету; год
    мультипликатора берется из подтвержденной даты закрытия."""
    import deal_multiples as dm
    d = _deal()
    v = _verified(d)
    assert v['admitted']['multiple_text'] and v['admitted']['purchase_sums']
    # спорная дата
    f = dict(v); f['date'] = dict(v['date'], basis='disputed')
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['purchase_sums'] == 'date_disputed' and f['reasons']['multiple_text'] == 'date_disputed'
    # смена контроля не подтверждена
    f = dict(v); f['nature'] = dict(v['nature'], control_change_basis='rule')
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['multiple_text'] == 'control_change_not_verified'
    assert f['nature']['basis'] == 'rule'  # флаги природы остаются правилом
    # периметр без отчета
    f = dict(v); f['target'] = dict(v['target']); f['target'].pop('perimeter_report')
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['multiple_text'] == 'perimeter_report_missing'
    # год из подтвержденной даты закрытия
    f = dict(v); f['date'] = dict(v['date'], basis='verified', meaning='closing', value='2025-10-09')
    assert dm.multiple_year(dict(d, facts=f)) == (2025, 'подтвержденная дата закрытия')
    year, basis = dm.multiple_year(d)
    assert year == 2024 and basis.startswith('дата карточки') and 'предварительн' in basis
    # подписано в декабре, закрытие не прочитано — год предварительный по подписанию;
    # прочитали закрытие в январе — год сменился и больше не предварительный
    f = dict(v); f['date'] = dict(v['date'], basis='verified', meaning='signing', value='2024-12-20')
    year, basis = dm.multiple_year(dict(d, facts=f))
    assert year == 2024 and 'подписания' in basis and 'предварительн' in basis
    f = dict(v); f['date'] = dict(v['date'], basis='verified', meaning='closing', value='2025-01-15')
    assert dm.multiple_year(dict(d, facts=f)) == (2025, 'подтвержденная дата закрытия')
    # неполное основание чтения: без адреса «подтвержденным» не становится
    import pipeline.facts_confirm as fc
    r1 = {'_key': 'nature', 'control_change': True, 'quote': 'купил', 'quote_checked': True, 'source': 'https://x/1'}
    assert fc._basis_for([r1, dict(r1, reader='B')])[0] == 'verified'
    assert fc._basis_for([r1, dict(r1, reader='B', source=None)])[0] == 'read'
    assert fc._basis_for([r1, dict(r1, reader='B', quote_checked=None)])[0] == 'read'
    # ярлык стадии одной сделки — не спор: берется сильнейший, разночтения видны
    m = fc.merged_fields('price', [{'value_rub': 1e9, 'meaning': 'disclosed', 'event': 'announcement', 'scope': 'equity', 'terms': 'fixed'},
                                   {'value_rub': 1e9, 'meaning': 'disclosed', 'event': 'closing', 'scope': 'equity', 'terms': 'fixed'}])
    assert m['event'] == 'closing' and m['event_variants'] == ['announcement', 'closing'] and m['terms'] == 'fixed'
    # но неразрешенный спор о событии — не допуск к деньгам
    f = dict(v); f['price'] = dict(v['price'], event='disputed')
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['purchase_sums'] == 'price_event_disputed'
    # передача внутри группы — не покупка на рынке
    f = dict(v); f['nature'] = dict(v['nature'], intragroup=True, control_change=False)
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['purchase_sums'] == 'intragroup'
    # автор числа неизвестен или слаб — цена не идет в деньги, даже подтвержденная
    for who in (None, 'unknown', 'adviser', 'media_sources', 'analyst'):
        f = dict(v); f['price'] = dict(v['price'], attribution=who)
        f = facts.derive(dict(d, facts=f), CTX)
        assert f['reasons']['purchase_sums'] == 'price_author_unknown' and f['reasons']['multiple_text'] == 'price_author_unknown', who
    # точность: значение не точнее цитаты
    assert fc.price_precise_enough(50_800_000_000, 'сумма сделки — 50,8 млрд руб.')
    assert not fc.price_precise_enough(50_785_000_000, 'сумма сделки — 50,8 млрд руб.')
    assert fc.price_precise_enough(50_785_000_000, 'сумма сделки — 50,785 млрд руб.')
    assert not fc.price_precise_enough(66_132_908_002.5, 'за 66,1 млрд руб.')
    assert fc.price_precise_enough(66_132_908_002.5, 'цена продажи составила 66 132 908 002,5 руб.')
    # число, названное анонимными источниками, — не цена, названная сторонами
    assert dm.sum_basis({'sum': '38,2 млрд ₽', 'sum_basis': 'reported'}) == 'reported'
    f = dict(v); f['price'] = dict(v['price'], meaning='reported')
    f = facts.derive(dict(d, facts=f), CTX)
    assert f['reasons']['purchase_sums'] == 'price_not_disclosed'


def test_own_shares_are_not_a_purchase():
    """Buyback и выкуп у нерезидентов — сделка компании с собственными
    акциями: цена названа и прочитана («Магнит», 48,5 млрд ₽), а в покупки
    и мультипликаторы не идет. «С правом обратного выкупа» — условие залога,
    а не выкуп."""
    for title in ('«Магнит» выкупил свои акции у иностранных инвесторов с дисконтом',
                  'Buyback ПАО «Полюс»: приобретение до 29,99% собственных обыкновенных акций',
                  'ЛУКОЙЛ выкупает до 25% акций у нерезидентов',
                  'X5 рассматривает продажу казначейского пакета акций (9,7%) инвесторам'):
        f = _verified(_deal(title=title))
        f = facts.derive(dict(_deal(title=title), facts=f), CTX)
        assert f['nature']['own_shares'] and not f['nature']['control_change'], title
        assert f['reasons']['purchase_sums'] == 'not_purchase' and f['reasons']['multiple_text'] == 'not_control_change', title
    f = facts.derive(_deal(title='Государство может получить пакет акций «Самолета» с правом обратного выкупа'), CTX)
    assert not f['nature']['own_shares']
    f = facts.derive(_deal(title='«Медскан» выкупил долю «Сбербанк Инвестиций» в KDL'), CTX)
    assert not f['nature']['own_shares'] and f['nature']['control_change']


def test_possible_duplicates_block_money_metrics():
    a = _verified(_deal(id='a1', title='«Магнит» покупает контрольный пакет «Азбуки вкуса»', sum='29,65 млрд ₽'))
    b = _verified(_deal(id='b1', title='«Тандер» покупает сеть «Азбука вкуса»', sum='29,6 млрд ₽', target='t2'))
    base = {'deals': [dict(_deal(id='a1', title='«Магнит» покупает контрольный пакет «Азбуки вкуса»', sum='29,65 млрд ₽'), facts=a),
                      dict(_deal(id='b1', title='«Тандер» покупает сеть «Азбука вкуса»', sum='29,6 млрд ₽', target='t2'), facts=b)],
            'companies': {}}
    facts.mark_possible_duplicates(base, CTX)
    for d in base['deals']:
        assert d['facts']['identity']['possible_duplicate'], d['id']
        assert d['facts']['reasons']['purchase_sums'] == 'possible_duplicate'
    # прочитанная пара не-дублей снимает подозрение
    facts.mark_possible_duplicates(base, dict(CTX, not_duplicates={frozenset(('a1', 'b1'))}))
    assert all('identity' not in d['facts'] for d in base['deals'])
    # общий покупатель и близкая сумма при разных предметах — не подозрение
    c = _verified(_deal(id='c1', title='Softline купила «МД Аудит»', sum='163 млн ₽', target='t1'))
    e = _verified(_deal(id='e1', title='Softline купила Visitech', sum='162 млн ₽', target='t2'))
    base2 = {'deals': [dict(_deal(id='c1', title='Softline купила «МД Аудит»', sum='163 млн ₽', target='t1'), facts=c),
                       dict(_deal(id='e1', title='Softline купила Visitech', sum='162 млн ₽', target='t2'), facts=e)], 'companies': {}}
    facts.mark_possible_duplicates(base2, CTX)
    assert all('identity' not in d['facts'] for d in base2['deals'])


def test_two_readers_on_different_stages_keep_the_strongest_and_show_the_disagreement():
    """EVENT_STRENGTH: два чтения о цене назвали РАЗНЫЕ события одной сделки.

    Ярлык стадии не «побеждает первый» и не становится disputed — берется
    сильнейшее событие (закрытие сильнее объявления), а само разночтение
    остается видимым в event_variants. Правило жило только в коде
    (проверка 22 сентября 2026: код есть, теста нет).
    """
    out = fc.merged_fields('price', [
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'announcement'},
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'closing'},
    ])
    assert out['event'] == 'closing'
    assert out['event_variants'] == ['announcement', 'closing']
    # порядок чтений ничего не решает
    back = fc.merged_fields('price', [
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'closing'},
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'signing'},
    ])
    assert back['event'] == 'closing'
    # незнакомое слово не перебивает известную стадию
    odd = fc.merged_fields('price', [
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'signing'},
        {'meaning': 'disclosed', 'value_rub': 1e9, 'event': 'слухи'},
    ])
    assert odd['event'] == 'signing'


def test_who_named_the_price_has_to_be_visible_in_a_quote_not_in_the_readers_confidence():
    """attribution_quote: «цену назвали стороны» — утверждение, а не впечатление.

    Если в цитате с цифрой нет слов о том, кто ее назвал, читатель обязан
    приложить вторую цитату из того же текста. Правило жило только в коде
    (проверка 22 сентября 2026: код есть, теста нет).
    """
    url = 'https://example.org/a'
    quote = 'Сумма сделки составила 1 млрд рублей.'
    said = 'Об этом сообщила пресс-служба компании.'
    texts = {url: quote + ' ' + said}
    card = {'id': 'd1', 'src': [{'url': url}]}

    def reading(**kw):
        price = {'meaning': 'disclosed', 'value_rub': 1_000_000_000, 'attribution': 'parties',
                 'scope': 'equity', 'quote': quote, 'source': url, 'event': 'closing'}
        price.update(kw)
        return {'id': 'd1', 'reader': 'r1', 'price': price}

    _, bare = fc.check_reading(reading(), card, texts)
    assert any('attribution' in p for p in bare), bare

    _, withq = fc.check_reading(reading(attribution_quote=said), card, texts)
    assert not [p for p in withq if 'attribution' in p], withq

    # вторая цитата проверяется на дословность тем же правилом, что и первая
    _, made_up = fc.check_reading(
        reading(attribution_quote='Об этом заявил генеральный директор.'), card, texts)
    assert any('дословно' in p for p in made_up), made_up


def test_reason_labels_speak_plain_russian():
    """Подписи причин видит читатель витрины аналитики. 5 октября 2026 там
    стояли «цена не подтверждена двумя чтениями» и «в деньги не идет» —
    слова нашей кухни (правило «язык для людей» в CLAUDE.md)."""
    import facts
    jargon = re.compile(r"чтени|чтением|знаменател|числител|в деньги|сканер|честн", re.I)
    bad = {k: v for k, v in facts.REASON_LABELS.items() if jargon.search(v)}
    assert not bad, bad


def test_price_supported_handles_compound_billion_million():
    """23 октября 2026, НМЖК (g91606f1b): «20 млрд 964,5 млн рублей» — одна
    сумма, записанная через две величины, не две разные суммы. Одиночный
    проход `_rub_amounts_in()` дает 20 000 000 000 и 964 500 000 — ни одна
    не совпадает с 20 964 500 000, и `price_supported()` честно читателя
    отказывает, хотя цитата дословно верна."""
    q = ('Стоимость сделки по покупке группой "Русагро" в 2023 году 50% НМЖК составила 20 млрд '
         '964,5 млн рублей, сообщается в консолидированной отчетности группы.')
    assert fc.price_supported(20964500000, q)
    # одиночные величины не ломаются составной веткой
    assert fc.price_supported(8700000000, 'Сделку оценили в 8,7 млрд руб.')
    assert not fc.price_supported(1000000000, 'Сделку оценили в 8,7 млрд руб.')


def test_attribution_cue_matches_message_noun_form():
    """24 октября 2026, «Евроонко» (g3b9c077a): attribution_quote «Это следует
    из сообщения головной компании ... которое обнаружили "Ведомости"» —
    «сообщения» (существительное) не совпадало ни с одной формой в
    ATTRIBUTION_CUE (там были только глагольные «сообщил»/«сообщает»/
    «сообщи[лт]»), и подтвержденная двумя чтениями цена с attribution=filing
    отказывала в --check без видимой причины."""
    assert fc.ATTRIBUTION_CUE.search(
        'Это следует из сообщения головной компании «Тетры» Don Agro International Limited '
        '(торгуется на Сингапурской бирже), которое обнаружили «Ведомости».')
    # глагольные формы не ломаются добавленной веткой
    assert fc.ATTRIBUTION_CUE.search('Компания сообщила о закрытии сделки.')
    assert not fc.ATTRIBUTION_CUE.search('Акции компании выросли на 5% за день.')


def test_price_supported_reads_spelled_out_units():
    """25 октября 2026, очередь «top»: агентские сообщения (РИА, ПРАЙМ)
    часто пишут единицу полным словом, а не сокращением — «16 миллиардов
    рублей», «213,5 миллиона рублей» — ни ₽, ни тыс|млн|млрд|трлн не
    совпадали, и четыре честные, дословно верные цитаты одного дня
    отказывали в --check без единой числовой ошибки."""
    assert fc.price_supported(16000000000, 'Стоимость сделки составила 16 миллиардов рублей.')
    assert fc.price_supported(610740000, 'победитель торгов предложил 610,74 миллиона рублей')
    assert fc.price_supported(213500000, 'итоговый платеж составил 213,5 миллиона рублей')
    assert fc.price_supported(4400000, 'при стартовом 4,4 миллиона')
    # сокращения и значок рубля продолжают работать как раньше
    assert fc.price_supported(8700000000, 'Сделку оценили в 8,7 млрд руб.')
    assert not fc.price_supported(1000000000, 'Сделку оценили в 213,5 миллиона рублей')


def test_attribution_cue_matches_gis_torgi():
    """25 октября 2026, «Челябинскоблгаз» (g5e7d168d): «указано в системе
    "ГИС Торги"» — государственная система учета торгов по смыслу
    равнозначна ЕГРЮЛ/реестру, но буквально не содержала слова «реестр»."""
    assert fc.ATTRIBUTION_CUE.search('продали за 167,5 миллиона рублей, указано в системе «ГИС Торги».')


def test_attribution_cue_matches_interview_speech():
    """20 ноября 2026, «Инсайт»/«Сименс Финанс» (g62698716) и «ВИМ
    Недвижимость»/«Дельта Плаза» (g5db4bcc2): «рассказывал бизнесмен в
    интервью Frank Media» и «прокомментировала Марина Харитонова» — сторона
    говорит прессе напрямую, но ни «рассказ», ни «интервью», ни
    «прокомментировала» не входили в ATTRIBUTION_CUE, и оба честных
    attribution_quote отказывали в --check."""
    assert fc.ATTRIBUTION_CUE.search('рассказывал бизнесмен в интервью Frank Media.')
    assert fc.ATTRIBUTION_CUE.search('прокомментировала Марина Харитонова, генеральный директор Accent Capital.')
    assert not fc.ATTRIBUTION_CUE.search('Акции компании выросли на 5% за день.')


def test_all_sums_counts_every_price_but_not_talks_or_failed():
    """«Все цены» для суммы сделок по годам (владелец, 20 ноября 2026): цены
    сторон, оценки (середина диапазона), инвестиции, IPO; не обсуждения, не
    сорвавшиеся, не стартовые цены торгов."""
    import facts
    def v(**kw):
        d = dict({'id': 'x', 'date': '2025-03-01', 'type': 'M&A', 'status': 'Закрыта', 'title': 't'}, **kw)
        return facts.derive(d)['price']['any_rub']
    assert v(sum='6–8 млрд ₽ (по оценке)') == 7e9
    assert v(sum='5 млрд ₽', type='Инвестиция') == 5e9
    assert v(sum='5 млрд ₽', type='IPO') == 5e9
    assert v(sum='5 млрд ₽', status='Обсуждается') is None
    assert v(sum='5 млрд ₽', status='Не состоялась') is None
    assert v(sum='Не раскрыта') is None


def test_multiple_queue_skips_deals_already_settled_by_two_readings():
    """Очередь multiple не возвращает сделку, которую уже прочитали по ее вопросам:
    опровергнутый периметр — ответ чтения, а не пробел (12–13 декабря 2026 очередь
    каждый день начиналась с одних и тех же восьми сделок). Правка карточки возвращает ее."""
    d = _deal()
    v = _verified(d)
    assert fc.settled_by_multiple_reading(v)
    refuted = dict(v, target=dict(v['target'], perimeter='refuted'))
    assert facts.derive(dict(d, facts=refuted), CTX)['reasons']['multiple_text'] != 'ok'
    assert fc.settled_by_multiple_reading(refuted)
    # не читали — в очереди
    assert not fc.settled_by_multiple_reading(facts.derive(d, CTX))
    # карточку поправили (другая сумма) — прочитанная цена устарела, сделка снова в очереди
    changed = dict(d, sum='2 000 млн ₽')
    assert not fc.settled_by_multiple_reading(facts.derive(dict(changed, facts=refuted), CTX))


def test_confirmed_reading_does_not_overwrite_an_explicit_date_basis(monkeypatch, capsys):
    """16, 18 и 19 декабря 2026: запись фактов меняла date_basis «closing»,
    поставленный правкой с цитатой, на «announcement»/«publication» по смыслу
    читателей. Заполненное явное поле не трогается, расхождение печатается в
    очередь; пустое — заполняется, как прежде."""
    def run(card):
        base = {'deals': [card], 'companies': {'t1': {'name': 'Ромашка'}}}
        rec = {'value': card['date'], 'meaning': 'announcement', 'quote': 'объявили 1 марта 2024 года',
               'quote_checked': True, 'source': 'https://example.ru/1'}
        result = {'d1': [{'reader': 'A', 'date': dict(rec)}, {'reader': 'B', 'date': dict(rec)}]}
        monkeypatch.setattr(fc, 'load_base', lambda: base)
        monkeypatch.setattr(fc, 'source_texts', lambda: {})
        monkeypatch.setattr(fc, 'check_files', lambda paths, b, t: (True, result))
        monkeypatch.setattr(fc.facts, 'build_ctx', lambda b, r: CTX)
        assert fc.write_readings([], write=False, asked=('date',)) == 0
        return card
    assert run(_deal(date_basis='closing'))['date_basis'] == 'closing'
    assert 'date_basis | closing | announcement' in capsys.readouterr().out
    assert run(_deal())['date_basis'] == 'announcement'


def test_forward_looking_disclaimer_does_not_name_who_set_the_price():
    """20 декабря 2026, g91b02f65: оба читателя подтвердили автора цены
    оговоркой из конца пресс-релиза — в ней есть слово «пресс-релиз», но нет
    того, кто назвал сумму. Такая attribution_quote не засчитывается."""
    url = 'https://example.org/release.pdf'
    quote = 'Общая сумма сделки составила 2 240 млн рублей.'
    disclaimer = 'Настоящий пресс-релиз содержит заявления прогнозного характера.'
    texts = {url: quote + ' ' + disclaimer}
    card = {'id': 'd1', 'src': [{'url': url}]}
    price = {'meaning': 'disclosed', 'value_rub': 2_240_000_000, 'attribution': 'parties', 'scope': 'equity',
             'quote': quote, 'source': url, 'event': 'closing', 'attribution_quote': disclaimer}
    _, problems = fc.check_reading({'id': 'd1', 'reader': 'r1', 'price': price}, card, texts)
    assert any('attribution' in p for p in problems), problems
    # 29 декабря 2026, g44155306: «…в настоящем пресс-релизе, не являются… публичной офертой»
    offer = 'Сведения, содержащиеся в настоящем пресс-релизе, не являются публичной офертой.'
    texts = {url: quote + ' ' + offer}
    _, problems = fc.check_reading({'id': 'd1', 'reader': 'r1', 'price': dict(price, attribution_quote=offer)},
                                   card, texts)
    assert any('attribution' in p for p in problems), problems
