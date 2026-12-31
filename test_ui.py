"""Дымовые тесты интерфейса: экраны открываются, ничего не падает, не переполняет.

Ловят ровно тот класс дефектов, который дважды проходил мимо ручных проверок:
страница фирмы не отрисовывалась из-за исключения в рендере (прошлый прогон), а
панель фильтров переполняла экран на 100px, но только в открытом виде.

ВАЖНО: слушаем `pageerror`, а не только `console`. Необработанное исключение в
консоль не попадает — «ошибок в консоли 0» без этого ничего не доказывает.

Запуск: python3 -m pytest test_ui.py -q
Пропускается, если не установлен Playwright (тогда гоняются только остальные).
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote

import pytest

pytest.importorskip("playwright.sync_api", reason="playwright не установлен")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parent
# Локально браузер предустановлен по этому пути (PLAYWRIGHT_BROWSERS_PATH), и
# `playwright install` запускать не нужно. В CI его нет — там Chromium ставится
# отдельным шагом, и Playwright сам знает, где он лежит.
_PRESET = Path("/opt/pw-browsers/chromium")
LAUNCH = {"executable_path": str(_PRESET)} if _PRESET.exists() else {}
WIDTHS = (360, 390, 1280)


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _start_server(extra_env):
    """uvicorn в отдельном процессе. Переменные окружения — явно: вход по
    заявке (ACCESS_GATE, main.py) по умолчанию ВКЛЮЧЕН, и без ACCESS_GATE=0
    каждый экран этого файла оказался бы за дверью."""
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
        cwd=ROOT, env={**os.environ, **extra_env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            time.sleep(0.1)
    else:
        proc.terminate()
        pytest.skip("не удалось поднять uvicorn")
    return proc, url


@pytest.fixture(scope="session")
def base_url():
    proc, url = _start_server({"ACCESS_GATE": "0"})
    yield url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="session")
def gated_url():
    """Второй сервер с включенным гейтом — для единственного теста двери.
    Без TELEGRAM_BOT_TOKEN уведомление владельцам молча не уходит (сети нет),
    а вебхук с секретом и списком решающих — живой."""
    env = {"ACCESS_GATE": "1", "TELEGRAM_WEBHOOK_SECRET": "ui-secret",
           "TELEGRAM_REVIEW_CHAT_IDS": "111", "TELEGRAM_BOT_TOKEN": "",
           "TELEGRAM_BOT_USERNAME": "kompas_ui_bot"}   # ссылка «Узнать о решении» (F4)
    proc, url = _start_server(env)
    yield url
    proc.terminate()
    proc.wait(timeout=10)


# Плашка о cookie (16 октября 2026) висит внизу экрана, пока ее не закрыли, —
# и перехватывала бы клики по кнопкам внизу в чужих тестах. Поэтому каждый
# контекст браузера в этом наборе начинает с «плашку уже закрыли»; тесты самой
# плашки берут чистый контекст через browser.fresh_context.
COOKIE_NOTE_SEEN = "try{localStorage.setItem('kx_cookie_ok','1')}catch(e){}"


@pytest.fixture(scope="session")
def browser():
    """Один браузер на сессию: запуск Chromium дороже всех тестов вместе."""
    with sync_playwright() as p:
        try:
            br = p.chromium.launch(**LAUNCH)
        except Exception as exc:
            pytest.skip(f"Chromium для Playwright недоступен: {exc}")
        raw_context, raw_page = br.new_context, br.new_page

        def new_context(**kw):
            ctx = raw_context(**kw)
            ctx.add_init_script(COOKIE_NOTE_SEEN)
            return ctx

        def new_page(**kw):
            pg = raw_page(**kw)
            pg.context.add_init_script(COOKIE_NOTE_SEEN)
            return pg

        br.new_context, br.new_page, br.fresh_context = new_context, new_page, raw_context
        yield br
        br.close()


@pytest.fixture(scope="session")
def page(base_url, browser):
    pg = browser.new_page(viewport={"width": 1280, "height": 1000})
    pg.crashes = []
    pg.on("pageerror", lambda e: pg.crashes.append(f"pageerror: {e}"))
    pg.on("console", lambda m: pg.crashes.append(f"console: {m.text}")
          if m.type == "error" else None)
    pg.goto(base_url + "/#/", wait_until="networkidle")
    pg.wait_for_timeout(2500)          # ждем вторую загрузку базы
    assert pg.evaluate("() => bulkLoaded"), "база так и не догрузилась"
    yield pg
    pg.close()



def serve_pending(target, cards):
    """Браузер видит `cards` как содержимое static/data/pending.json, а файл
    на диске не трогается (6 ноября 2026). Раньше тесты предпросмотра на
    время переписывали настоящую очередь своей карточкой: параллельный
    прогон, рутина или приемка в это время читали очередь из одной тестовой
    карточки и падали или теряли «Циан». `target` — страница или контекст
    браузера; снять подмену — `target.unroute(PENDING_URL)`."""
    import json as _json
    body = _json.dumps({"cards": cards}, ensure_ascii=False)
    target.route(PENDING_URL, lambda r: r.fulfill(
        status=200, content_type="application/json; charset=utf-8", body=body))


PENDING_URL = "**/static/data/pending.json*"


def visit(page, base_url, hash_):
    page.crashes.clear()
    page.goto(base_url + "/" + hash_, wait_until="networkidle")
    page.wait_for_timeout(900)
    assert not page.crashes, f"{hash_}: {page.crashes[:3]}"


SCREENS = [
    ("главная", "#/"),
    ("карточка сделки", "#/deal/citibank"),
    ("компании", "#/companies"),
    ("профиль компании", "#/companies/yandex"),
    ("консультанты", "#/advisors"),
    ("страница фирмы", "#/advisors/orion"),
    ("аналитика", "#/analytics"),
    ("отрасль", "#/industry/Банки"),
    ("подборка по ссылке", "#/deals?ind=Банки&year=2024&full=1"),
    ("ассистент", "#/assistant"),
    ("вход", "#/account"),
]


@pytest.mark.parametrize("name,hash_", SCREENS, ids=[s[0] for s in SCREENS])
def test_screen_renders_without_errors(page, base_url, name, hash_):
    visit(page, base_url, hash_)
    body = page.inner_text("#app").strip()
    assert len(body) > 120, f"{name}: экран почти пуст ({len(body)} знаков)"


def test_analytics_headline_counts_deals_like_the_home_page(page, base_url):
    """Владелец 25 октября 2026 (скриншот партнера): «Тут нужно чтобы была
    цифра актуальная. Она не соответствует тому что у нас на главной» —
    главная считала 1515 вместе с лотами на торгах, «Аналитика» — 1463 без
    них. Первое число шапки — то же, что на главной; лоты названы отдельно."""
    # С 27 октября 2026 оба числа — без торгов («везде, где количество сделок
    # пишем, — без торгов»): COUNTED_DEALS на обоих экранах.
    visit(page, base_url, "#/analytics")
    total = page.evaluate("() => COUNTED_DEALS()")
    assert total <= page.evaluate("() => TOTAL_DEALS()")  # с 21 ноября 2026 лотов без результата в базе нет
    head = page.inner_text("#app .ph-in p")
    assert head.startswith("%d " % total), head


def test_every_firm_page_opens(page, base_url):
    """Три фирмы из 64 не открывались: FIRM_MATCH заполнен не для всех, и
    рендер падал на rx.test. Проверяем не «нет ошибок», а что страница есть."""
    visit(page, base_url, "#/advisors")
    ids = page.evaluate("() => FIRMS.concat(INV_FIRMS).map(f => f.id)")
    broken = []
    for fid in ids:
        page.crashes.clear()
        page.goto(f"{base_url}/#/advisors/{fid}", wait_until="networkidle")
        page.wait_for_timeout(230)
        # у Orion и Stonebridge Legal — своя страница по макету (.fp), без общего заголовка
        ok = page.evaluate("() => !!document.querySelector('#app .d-head h1, #app .fp .q-hero')")
        if not ok or page.crashes:
            broken.append((fid, page.crashes[:1]))
    assert not broken, f"страница фирмы не открылась: {broken[:5]}"


def test_every_industry_page_opens(page, base_url):
    visit(page, base_url, "#/analytics")
    inds = page.evaluate("""() => [...new Set([...DEALS, ...MINI_DEALS, ...CHANNEL_DEALS,
        ...BULK_DEALS].map(x => x.ind).filter(Boolean))]""")
    broken = []
    for ind in inds:
        page.crashes.clear()
        page.goto(f"{base_url}/#/industry/{ind}", wait_until="networkidle")
        page.wait_for_timeout(230)
        ok = page.evaluate("() => !!document.querySelector('#app .an-card')")
        if not ok or page.crashes:
            broken.append((ind, page.crashes[:1]))
    assert not broken, f"страница отрасли не открылась: {broken[:5]}"


@pytest.mark.parametrize("width", WIDTHS)
def test_no_horizontal_overflow(page, base_url, width):
    """Переполнение ищем и в открытом состоянии панели фильтров: закрытая
    ничего не показывает, а открывают ее ссылки #/theme/ и #/ind/."""
    # gcf05509a: статус «Согласование получено» — самая длинная из новых
    # цветных плашек (раздел B, 22 августа); citibank один короче не ловит
    # переполнение на самом длинном значении, как уже требует урок CLAUDE.md.
    checks = ["#/", "#/deal/citibank", "#/deal/g8ce554c5", "#/analytics",
              "#/assistant", "#/industry/Банки", "#/ind/Банки", "#/advisors/orion"]
    bad = []
    for h in checks:
        page.goto(base_url + "/" + h, wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(450)
        over = page.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth")
        if over:
            bad.append((h, over))
        page.set_viewport_size({"width": 1280, "height": 1000})
    assert not bad, f"горизонтальное переполнение на {width}px: {bad}"


def test_no_external_requests(page, base_url):
    """Все должно работать из России: ни одного запроса за пределы своего домена."""
    external = []
    handler = lambda r: external.append(r.url) if (
        "127.0.0.1" not in r.url and not r.url.startswith("data:")) else None
    page.on("request", handler)
    for h in ("#/", "#/analytics", "#/deal/citibank"):
        page.goto(base_url + "/" + h, wait_until="networkidle")
        page.wait_for_timeout(1200)
    page.remove_listener("request", handler)
    assert not external, f"внешние запросы: {external[:5]}"


def test_deal_has_timeline_and_inline_correction_dialog(page, base_url):
    visit(page, base_url, "#/deal/agrostroy-zemlya")
    # У сделки одна новость (продажа сразу закрыта) — «Ход сделки» не показываем:
    # единственный этап не добавил бы ничего к тому, что уже написано на карточке.
    assert page.locator(".deal-progress").count() == 0
    page.locator("#fixdeal").click()
    assert page.locator(".dialog-backdrop").is_visible()
    page.locator("#correctionBody").fill("Проверка редакционной формы")
    page.locator("#correctionSend").click()
    page.wait_for_selector(".dialog-msg.ok")
    assert "передали редакции" in page.locator(".dialog-msg.ok").inner_text().lower()


def test_citibank_is_one_deal_with_clickable_stage_history(page, base_url):
    visit(page, base_url, "#/deal/citibank")
    assert page.evaluate("() => DEALS.filter(d => d.id === 'citibank' || d.id === 'gf57ea8cb').length") == 1
    assert page.locator(".progress-current .progress-title").inner_text() == "Сделка завершена"
    assert page.locator(".progress-history").is_hidden()
    assert page.locator(".progress-history .progress-row").count() == 2

    page.locator("#historyToggle").click()
    assert page.locator(".progress-history").is_visible()
    page.locator(".progress-history .progress-row").last.click()
    page.wait_for_timeout(250)
    assert "/stage/negotiations-2024-01-01" in page.url
    assert page.locator(".stage-card").is_visible()
    assert "M&A Новости" in page.locator(".src").inner_text()


def test_sparse_notice_has_no_unrelated_deal_link(page, base_url):
    # На «Агрострой» блок «раскрыто немного деталей» раньше предлагал
    # «Посмотреть более подробную карточку» — рекомендация подбиралась по
    # отрасли и обычно оказывалась совсем другой сделкой. Ссылку убрали
    # целиком: пустое состояние честнее случайного перехода.
    visit(page, base_url, "#/deal/agrostroy-zemlya")
    note = page.locator(".coverage-note")
    assert note.is_visible()
    assert note.locator("a").count() == 0


def test_deal_source_block_shows_last_verified_date_when_known(page, base_url):
    # У карточки есть отметки, когда ее сверяли с источником (кампания
    # дочитывания) — читатель раньше не видел ни одной из них. Показываем
    # самую позднюю, человеческими словами, без жаргона полей.
    visit(page, base_url, "#/deal/g1d36d186")
    note = page.locator(".src .acct-note")
    assert note.is_visible()
    # «Сверено с источником» переименовано 19 сентября 2026: рядом на карточке
    # стоит второй ярлык про проверку («Подтверждено цитатой из источника»),
    # и два почти одинаковых названия значили разное — про всю карточку и про
    # отдельные числа. Теперь их видно, что это не одно и то же.
    assert "Проверено по источникам" in note.inner_text()
    # Дата — самая поздняя сверка, включая ноябрьскую сверку со статьями (`reread`).
    assert "2 нояб" in note.inner_text()

    # У карточки без единой отметки о сверке строка честно не рисуется —
    # не выдумываем дату, которой нет. Раньше здесь стояла конкретная
    # карточка без reviewed/deep_researched — но кампания дочитывания
    # (22 августа 2026) закрыла всю такую очередь до нуля: держать в тесте
    # id живой карточки, у которой ЭТОГО поля нет, значит держать тест,
    # который сломается при следующей же партии обогащения. Проверяем
    # функцию `lastVerifiedDate` напрямую на синтетическом объекте — тот
    # же код, что рендерит блок, но без зависимости от состояния базы.
    visit(page, base_url, "#/deal/g1d36d186")
    assert page.evaluate("lastVerifiedDate({})") is None


@pytest.mark.parametrize("width", WIDTHS)
def test_advanced_filter_panel_with_new_select_has_no_overflow(browser, base_url, width):
    """Этап 16, П2 добавил пятый `<select>` в панель расширенного поиска —
    родня уже известного класса дефекта: скрытые состояния (открытая панель)
    проверяются отдельно от свернутых, и именно в открытом виде панель уже
    переполняла экран однажды (CLAUDE.md). Проверяем на всех трех ширинах."""
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    try:
        pg = ctx.new_page()
        pg.crashes = []
        pg.on("pageerror", lambda e: pg.crashes.append(f"pageerror: {e}"))
        pg.goto(base_url + "/#/deals?ind=Банки", wait_until="networkidle")
        _open_filters(pg, "#selrev")
        pg.wait_for_timeout(500)
        assert pg.locator("#selrev").count() == 1, "нет фильтра «Финансы цели» в открытой панели"
        assert not pg.crashes
        assert pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        pg.close()
    finally:
        ctx.close()


def test_feed_finance_filter_narrows_by_target_revenue(browser, base_url):
    """Этап 16, П2: фильтр «Финансы цели» в ленте. Вставляем синтетическую
    сделку прямо в `DEALS` (та же техника, что и у теста мультипликатора на
    карточке) и подменяем `financeScreening` напрямую, не дожидаясь сети, —
    живая база не дает управлять тем, у какой ИМЕННО компании есть выручка.
    Свежий контекст, а не общий `page`: тест мутирует глобальное состояние
    ленты (DEALS, financeScreening, filterMinRevenue), и even с откатом в
    конце безопаснее не делить его с остальными тестами сессии вовсе — тот
    же прием, что и у route-подмены сети в других тестах этого файла."""
    ctx = browser.new_context()
    try:
        pg = ctx.new_page()
        pg.crashes = []
        pg.on("pageerror", lambda e: pg.crashes.append(f"pageerror: {e}"))
        pg.goto(base_url + "/#/", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        assert pg.evaluate("() => bulkLoaded")
        pg.evaluate("""() => {
            DEALS.push({id: 'zzz-screen-deal', date: '2024-06-01', added: '2024-06-01',
                        title: 'Синтетическая сделка для теста фильтра', type: 'M&A',
                        status: 'Закрыта', ind: 'ИТ и интернет', sum: 'Не раскрыта',
                        target: 'zzz-screen-target', buyer: 'yandex'});
            financeScreening = {'zzz-screen-target': {year: 2023, revenue_rub: 2e9}};
        }""")
        pg.evaluate("() => { feedPage = 1; feedQuery = 'Синтетическая сделка для теста'; renderFeedList(); }")
        pg.wait_for_timeout(300)
        link = 'a[href="#/deal/zzz-screen-deal"]'
        assert pg.locator(link).count() == 1

        # Порог выше настоящей выручки (2 млрд < 10 млрд) — карточка исчезает.
        pg.evaluate("() => { filterMinRevenue = '1e10'; feedPage = 1; renderFeedList(); }")
        pg.wait_for_timeout(300)
        assert pg.locator(link).count() == 0

        # Порог ниже настоящей выручки — карточка снова видна.
        pg.evaluate("() => { filterMinRevenue = '1e9'; feedPage = 1; renderFeedList(); }")
        pg.wait_for_timeout(300)
        assert pg.locator(link).count() == 1

        # Пока financeScreening еще не пришел (null) — фильтр не должен молча
        # прятать всю ленту, а показывать все до момента, когда данные придут.
        pg.evaluate("() => { financeScreening = null; filterMinRevenue = '1e10'; feedPage = 1; renderFeedList(); }")
        pg.wait_for_timeout(300)
        assert pg.locator(link).count() == 1, \
            "фильтр спрятал карточку до того, как данные вообще загрузились"

        assert not pg.crashes, pg.crashes[:3]
        assert pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        pg.close()
    finally:
        ctx.close()


def test_deal_multiple_line_reads_only_verified_facts(page, base_url):
    """С 6 сентября 2026 клиент ничего не выводит из прозы: `dealMultipleLine`
    берет числитель из d.facts и показывает мультипликатор только для
    сделки, у которой доля, цена и периметр ПОДТВЕРЖДЕНЫ двумя чтениями
    (facts.admitted.multiple_text). facts для синтетических сделок считает
    Python (facts.derive) — единственный исполнитель правил; здесь
    проверяется, что клиент честно читает результат, а не свои копии."""
    import facts
    visit(page, base_url, "#/deal/g1d36d186")
    registry = {"t1": {"company_id": "t1", "decision": "confirmed", "inn": "7700000001"}}
    ctx = {"registry": registry, "lot_ids": set()}
    base = {"type": "M&A", "status": "Закрыта", "date": "2024-06-01", "sum": "1 000 млн ₽",
            "target": "t1", "buyer": "b1", "seller": "Иван Иванов", "eco": {"share": "Куплено 100% долей"}}

    def with_facts(d, verified=False):
        f = facts.derive(d, ctx)
        if verified:
            for key in ("stake", "price"):
                f[key]["basis"] = "verified"
            f["price"]["scope"] = "equity"
            f["price"]["attribution"] = "parties"
            f["target"]["perimeter"] = "verified"
            f["target"]["perimeter_report"] = {"inn": "7700000001", "year": 2023, "revenue_rub": 5e8}
            f["nature"]["control_change_basis"] = "verified"
            f = facts.derive(dict(d, facts=f), ctx)
        return dict(d, facts=f)

    # по тексту все сходится (100%, цена в рублях, ИНН подтвержден) — но не прочитано: нет
    rule_only = with_facts(base)
    assert page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2023)" % json.dumps(rule_only)) is None
    assert page.evaluate("factReason(%s, 'multiple_text')" % json.dumps(rule_only)) == "price_not_verified"
    # подтверждено двумя чтениями — есть, и формула та же: 1000 / 500
    ok = with_facts(base, verified=True)
    line = page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2023)" % json.dumps(ok))
    assert line and line["multiple"] == 2.0
    # без facts (карточка предпросмотра) — ни в один показатель
    assert page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2023)" % json.dumps(base)) is None
    assert page.evaluate("countsAsPrice(%s)" % json.dumps(base)) is False
    # не на вкладке цели — нет
    assert page.evaluate("dealMultipleLine(%s, 'b1', 500000000, 2023)" % json.dumps(ok)) is None
    # знаменатель — только тот отчет, по которому читатели подтвердили периметр
    # (год и выручка): другой год или другая выручка — мультипликатора нет
    assert page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2024)" % json.dumps(ok)) is None
    assert page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2022)" % json.dumps(ok)) is None
    assert page.evaluate("dealMultipleLine(%s, 't1', 600000000, 2023)" % json.dumps(ok)) is None
    # год сделки — из подтвержденной даты закрытия, а не из даты карточки
    closed_later = dict(ok, facts=dict(ok["facts"], date=dict(ok["facts"]["date"], basis="verified", meaning="closing", value="2025-02-01")))
    assert page.evaluate("multipleYear(%s)" % json.dumps(closed_later))["year"] == 2025
    assert page.evaluate("dealMultipleLine(%s, 't1', 500000000, 2023)" % json.dumps(closed_later)) is not None  # разрыв 2 — допустим
    assert page.evaluate("multipleYear(%s)" % json.dumps(ok)) == {"year": 2024, "basis": "дата карточки"}
    # абсурдный мультипликатор — почти всегда выручка не того юрлица
    absurd = dict(ok, facts=dict(ok["facts"], price=dict(ok["facts"]["price"], value_rub=75_500_000_000)))
    assert page.evaluate("dealMultipleLine(%s, 't1', 17400000, 2023)" % json.dumps(absurd)) is None
    # допуски по показателям — из facts: деньги только из прочитанных цен
    assert page.evaluate("countsAsPrice(%s)" % json.dumps(rule_only)) is False
    assert page.evaluate("factReason(%s, 'purchase_sums')" % json.dumps(rule_only)) == "price_not_read"
    assert page.evaluate("countsAsPrice(%s)" % json.dumps(ok)) is True
    assert page.evaluate("countsAsTopPurchase(%s)" % json.dumps(ok)) is True
    est = with_facts(dict(base, sum="~1 000 млн ₽"))
    assert page.evaluate("sumBasis(%s)" % json.dumps(est)) == "estimate"
    assert page.evaluate("countsAsPrice(%s)" % json.dumps(est)) is False


def test_assistant_retrieval_finds_deal_regardless_of_word_case(page, base_url):
    """Этап 16, П4: ассистент ищет по своей базе (`relevantDeals`) до похода в
    Яндекс — но вопрос падежом отличается от заголовка карточки, и это не
    должно ломать поиск.

    Замер 30 августа 2026: «Ситибанком» (вопрос, творительный падеж) не
    находил карточку с «Ситибанк» (заголовок, именительный) — усечение слова
    до пропорциональной длины давало разный остаток для разных окончаний.
    Починено переходом на уже проверенный компаратор `sameWordFuzzy` (тот же,
    что работает в поиске по ленте), с ограничением разницы длины слов — иначе
    короткое «сити» (Москва-Сити) фаззи-совпадало с «ситибанк» и перетягивало
    ранжирование на сделки про недвижимость."""
    visit(page, base_url, "#/")
    for q in ("Кто купил Ситибанк?", "Что известно про сделку с Ситибанком?"):
        ids = page.evaluate("(q) => relevantDeals(q, 40).map(d => d.id)", q)
        assert "citibank" in ids, f"{q!r} не нашел карточку citibank среди {len(ids)} кандидатов"
    # Тот же класс задачи в обратную сторону: короткое слово-предлог («про»)
    # не должно фаззи-совпадать с чужим более длинным словом («проект») и
    # вытеснять настоящий ответ из топа.
    top5_titles = page.evaluate(
        "relevantDeals('Что известно про Магнит', 5).map(d => d.title.toLowerCase())")
    assert sum(1 for t in top5_titles if "магнит" in t) >= 3, \
        f"«Магнит» вытеснен из топ-5 нерелевантными совпадениями: {top5_titles}"


def test_multiples_table_shows_all_rows_on_request_and_names_the_fx_rate(browser, base_url):
    """Таблица мультипликаторов молча обрезалась до 15 строк (владелец
    25 сентября 2026: «видим только 12»); теперь — кнопка «Показать все».
    Цена в валюте, пересчитанная по курсу ЦБ, подписана исходной суммой и
    курсом (26 сентября 2026)."""
    rows = [{"id": "citibank", "title": "Сделка %d" % i, "year": 2024, "target_id": "citibank",
             "target_name": "ООО Тест", "sum_rub": 1e9, "revenue_rub": 5e8, "revenue_year": 2023,
             "multiple": 2.0, "confidence": "computed"} for i in range(20)]
    rows[0].update(title="Валютная сделка", price_fx={"currency": "USD", "amount": 484e6, "fx_rate": 96.6,
                                                       "fx_date": "2023-09-16", "fx_method": "day"})
    for width in (360, 390, 1280):
        ctx = browser.new_context(viewport={"width": width, "height": 900})
        try:
            ctx.route("**/api/analytics/multiples", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps({
                    "candidates_total": 20, "clean_total": 0, "computed_total": 20, "median": None,
                    "industries": [], "deals": rows, "methodology": "Тестовая методика."})))
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base_url + "/#/analytics", wait_until="networkidle")
            pg.wait_for_timeout(800)
            assert pg.locator("#multiplesCard .mult-table tbody tr").count() == 15
            body = pg.inner_text("#multiplesCard")
            assert "Показать все 20 сделок" in body
            assert "цена $484 млн пересчитана в рубли: курс ЦБ на 16.09.2023 — 96,6 ₽" in body
            pg.click("[data-multall]")
            assert pg.locator("#multiplesCard .mult-table tbody tr").count() == 20
            assert not errors
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0, width
            pg.close()
        finally:
            ctx.close()


def test_multiples_price_flags_stay_inside_the_card_on_a_phone(browser, base_url):
    """Владелец 5 октября 2026, скриншот с телефона: метки «пересчет» и «по
    тексту карточки» у цены уезжали за край карточки — ячейка цены не
    разрешала перенос строки. Страница при этом не прокручивалась вбок,
    поэтому проверка горизонтального переполнения этого не ловила."""
    row = {"id": "citibank", "title": "Aggreko продала евразийский бизнес по аренде энергооборудования",
           "year": 2025, "target_id": "citibank", "target_name": "Aggreko Eurasia", "sum_rub": 2.3e9,
           "price_full_rub": 2.4e9, "price_basis": "scaled", "stake": 99, "revenue_rub": 3.1e9,
           "revenue_year": 2024, "multiple": 0.76, "confidence": "computed", "scope_assumed": True}
    for width in (360, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 900})
        try:
            ctx.route("**/api/analytics/multiples", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps({
                    "candidates_total": 3, "clean_total": 0, "computed_total": 3, "median": None,
                    "industries": [], "deals": [row, dict(row, id="yandex"), dict(row, id="ozon")],
                    "methodology": "Тестовая методика."})))
            pg = ctx.new_page()
            pg.goto(base_url + "/#/analytics", wait_until="networkidle")
            pg.wait_for_selector("#multiplesCard .mult-flag-computed", state="attached", timeout=15000)
            beyond = pg.evaluate("""(() => {
                const card = document.getElementById('multiplesCard').getBoundingClientRect();
                return [...document.querySelectorAll('#multiplesCard .mult-flag')]
                  .map(e => Math.round(e.getBoundingClientRect().right - card.right)).filter(x => x > 0);
            })()""")
            assert not beyond, (width, beyond)
        finally:
            ctx.close()


def test_analytics_page_shows_market_multiples_block(browser, base_url):
    """Этап 16, П1: блок «Мультипликаторы рынка» на Аналитике — проверяем оба
    честных состояния (пусто и заполнено) подменой сетевого ответа, а не
    ожиданием, что в базе БФО когда-нибудь наберется нужный набор сделок.
    Свежий контекст (не общий `page`), чтобы route-подмена не осталась
    висеть на остальных тестах сессии — тот же прием, что и у чипов группы."""
    ctx = browser.new_context()
    try:
        def populated(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 3, "median": 1.5,
                "industries": [{"industry": "ИТ и интернет", "count": 3, "median": 1.5, "min": 1.0, "max": 2.0}],
                "deals": [{"id": "citibank", "title": "Тестовая сделка", "year": 2024,
                           "target_id": "citibank", "target_name": "ООО Тест",
                           "sum_rub": 1000000000, "revenue_rub": 500000000,
                           "revenue_year": 2023, "multiple": 2.0}],
                "methodology": "Тестовая методика.",
            }))
        ctx.route("**/api/analytics/multiples", populated)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg.wait_for_timeout(800)
        body = pg.inner_text("#multiplesCard")
        assert "×1.5" in body or "×1,5" in body
        assert "ИТ и интернет" in body
        assert "Тестовая сделка" in body
        assert not errors
        assert pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        pg.close()

        # Сервер сказал «медианы не показывать» (SHOW_MULTIPLE_MEDIANS, по
        # умолчанию выключено до утверждения методики — вторая критика,
        # 6 сентября 2026): ни общей ×1.5, ни отраслевой строки, но список
        # сделок с ценой и показателем и текст методики остаются.
        def hidden(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 3, "median": 1.5, "show_medians": False,
                # Групп с отраслевым ориентиром сервер здесь не отдает: порог —
                # восемь сопоставимых сделок в одной отрасли (7 сентября 2026),
                # и на трех строках ни одна группа его не набирает.
                "industries": [],
                "deals": [{"id": "citibank", "title": "Тестовая сделка", "year": 2024,
                           "target_id": "citibank", "target_name": "ООО Тест",
                           "sum_rub": 1000000000, "revenue_rub": 500000000,
                           "revenue_year": 2023, "multiple": 2.0}],
                "methodology": "Тестовая методика.",
            }))
        ctx.unroute("**/api/analytics/multiples")
        ctx.route("**/api/analytics/multiples", hidden)
        pg1 = ctx.new_page()
        pg1.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg1.wait_for_timeout(800)
        body1 = pg1.inner_text("#multiplesCard")
        assert "×1.5" not in body1 and "×1,5" not in body1, body1
        assert "ИТ и интернет" not in body1
        assert "Тестовая сделка" in body1 and "×2" in body1
        # Медианы скрыты (SHOW_MULTIPLE_MEDIANS), и страница говорит об этом
        # своими словами. Проверяем СМЫСЛ, а не буквальную фразу: 7 сентября
        # 2026 по разбору рецензента формулировка стала «это сделки, которые
        # можно взять как ориентиры, а не медиана рынка», и привязка к одной
        # фразе роняла тест на верной правке текста.
        assert "не медиана рынка" in body1 or "Медиану пока не выводим" in body1, body1

        # А когда группа порог НАБРАЛА, ориентир показывается — и подписан тем,
        # чем получен числитель, чтобы пересчитанные сделки не читались как
        # заплаченная цена за всю компанию.
        def with_group(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 8, "median": 4.0, "show_medians": False,
                "industries": [{"industry": "ИТ и интернет", "price_basis": "scaled",
                                "count": 8, "median": 4.0, "min": 1.0, "max": 9.0}],
                "deals": [{"id": "citibank", "title": "Тестовая сделка", "year": 2024,
                           "target_id": "citibank", "target_name": "ООО Тест",
                           "sum_rub": 1000000000, "revenue_rub": 500000000,
                           "revenue_year": 2023, "multiple": 2.0}],
                "methodology": "Тестовая методика.",
            }))
        ctx.unroute("**/api/analytics/multiples")
        ctx.route("**/api/analytics/multiples", with_group)
        pg2 = ctx.new_page()
        pg2.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg2.wait_for_timeout(800)
        body2 = pg2.inner_text("#multiplesCard")
        assert "ИТ и интернет" in body2 and "8 сделок" in body2, body2
        assert "пересчет" in body2.lower(), body2
        pg2.close()
        # Методика с 6 сентября 2026 — под раскрывашкой «Как считаем и почему
        # так»: три абзаца пояснений над пятью строками данных читались как
        # объяснительная записка (вопрос владельца «а что сейчас в таблице»).
        assert "Как считаем и почему так" in body1 and "Тестовая методика" not in body1
        pg1.click("#multiplesCard summary")
        pg1.wait_for_timeout(200)
        assert "Тестовая методика" in pg1.inner_text("#multiplesCard")
        pg1.close()

        def empty(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 10, "clean_total": 0, "median": None,
                "industries": [], "deals": [], "methodology": "Тестовая методика.",
            }))
        ctx.unroute("**/api/analytics/multiples")
        ctx.route("**/api/analytics/multiples", empty)
        pg2 = ctx.new_page()
        pg2.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg2.wait_for_timeout(800)
        body2 = pg2.inner_text("#multiplesCard")
        assert "нет полного набора для расчета" in body2.lower()
        pg2.close()
    finally:
        ctx.close()


def test_multiples_table_flags_outliers_only_when_medians_are_shown(browser, base_url):
    """G5 (18 сентября 2026): подсветка строки, заметно отклонившейся от
    медианы группы, — прием из comps-таблиц профессиональных M&A баз
    (Capital IQ и общая практика). Число не новое (медиана уже считалась и
    уже печаталась текстом) — только заметнее в самой строке. Ровно поэтому
    метка рисуется ТОЛЬКО когда сервер разрешил показывать саму медиану
    (`show_medians`): до утверждения методики оценщиком отдельная подсветка
    в обход этого флага была бы тем же рыночным ориентиром через черный ход."""
    ctx = browser.new_context()
    try:
        deals = [
            {"id": "citibank", "title": "Медианная сделка", "year": 2024,
             "target_id": "citibank", "target_name": "ООО Медиана",
             "sum_rub": 1000000000, "revenue_rub": 500000000,
             "revenue_year": 2023, "multiple": 2.0},
            {"id": "sberbank", "title": "Дорогая сделка", "year": 2024,
             "target_id": "sberbank", "target_name": "ООО Дорого",
             "sum_rub": 4000000000, "revenue_rub": 500000000,
             "revenue_year": 2023, "multiple": 8.0},
            {"id": "vtb", "title": "Дешевая сделка", "year": 2024,
             "target_id": "vtb", "target_name": "ООО Дешево",
             "sum_rub": 500000000, "revenue_rub": 500000000,
             "revenue_year": 2023, "multiple": 1.0},
        ]

        def populated(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 3, "median": 2.0, "show_medians": True,
                "industries": [], "deals": deals, "methodology": "Тестовая методика.",
            }))
        ctx.route("**/api/analytics/multiples", populated)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg.wait_for_timeout(800)
        body = pg.inner_text("#multiplesCard")
        assert "выше медианы группы в 4 раза" in body, body
        assert "ниже медианы группы в 2 раза" in body, body
        assert "Медианная сделка" in body
        assert not errors
        pg.close()

        # Медианы скрыты (show_medians=False) — метка не рисуется вовсе, хотя
        # сами мультипликаторы и медиана в ответе по-прежнему присутствуют.
        def hidden(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 3, "median": 2.0, "show_medians": False,
                "industries": [], "deals": deals, "methodology": "Тестовая методика.",
            }))
        ctx.unroute("**/api/analytics/multiples")
        ctx.route("**/api/analytics/multiples", hidden)
        pg1 = ctx.new_page()
        pg1.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg1.wait_for_timeout(800)
        body1 = pg1.inner_text("#multiplesCard")
        assert "выше медианы группы" not in body1, body1
        assert "ниже медианы группы" not in body1, body1
        assert "Дорогая сделка" in body1 and "×8" in body1
        pg1.close()
    finally:
        ctx.close()


def test_analytics_page_shows_nationalized_assets_section(browser, base_url):
    """Просьба владельца 5 сентября 2026: раздел «Аналитики» об изъятых и
    национализированных активах. Строится по теме «Национализация / иск
    Генпрокуратуры» (структурный признак, не поиск слов на лету): годы,
    отрасли, список последних сделок и ссылка на все сделки темы. Проверяем
    на трех ширинах: карточка на всю ширину сетки, строки графиков не
    вылезают за экран (min-width:0 у колонок), ошибок нет."""
    for width in (1280, 390, 360):
        # Карточка проявляется через `.reveal`/`.in` со сдвигом `i*55мс` по
        # индексу на странице (static/index.html, route()), и у этой карточки
        # сдвиг сам по себе больше 600мс; ожидание конкретной прозрачности
        # тоже оказалось хрупким под нагрузкой (анимация иногда зависала) —
        # просим браузер о пониженной анимации, сайт это умеет выключать
        # (`@media(prefers-reduced-motion:reduce)`, KNOWN_ISSUES.md).
        ctx = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce")
        try:
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base_url + "/#/analytics", wait_until="networkidle")
            pg.wait_for_function(
                "typeof DEALS !== 'undefined' && DEALS.length > 100 && !!document.getElementById('nationalizedCard')",
                timeout=20000)
            # .label рисуется капителью (text-transform) — inner_text отдает ВЕРХНИЙ регистр.
            body = pg.inner_text("#nationalizedCard").lower()
            assert "изъятые и национализированные активы" in body
            assert "изъятие в доход государства" in body and "все сделки темы" in body
            stats = pg.evaluate("""() => {
              const c = document.getElementById('nationalizedCard');
              const rows = [...c.querySelectorAll('.nat-grid .an-row')];
              return {items: c.querySelectorAll('.nat-list .an-deal').length,
                      years: c.querySelectorAll('.nat-grid > div:first-child .an-row').length,
                      clipped: rows.filter(r => r.getBoundingClientRect().right > document.documentElement.clientWidth + 1).length,
                      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                      opacity: getComputedStyle(c).opacity};
            }""")
            assert stats["items"] >= 5, stats
            assert stats["years"] >= 2, stats
            assert stats["clipped"] == 0 and stats["overflow"] == 0, (width, stats)
            assert stats["opacity"] == "1", "карточка осталась прозрачной после анимации проявления"
            assert not errors, errors
            # Ссылка на все сделки темы ведет на список с карточками.
            pg.click("#nationalizedCard a[href^='#/theme/']")
            pg.wait_for_timeout(600)
            assert pg.evaluate("document.querySelectorAll('#app a[href^=\"#/deal/\"]').length") >= 5
            assert not errors, errors
        finally:
            ctx.close()


def test_leaving_analytics_before_multiples_reply_does_not_crash_advisors(browser, base_url):
    """2 сентября 2026: health-check поймал `pageerror` на «Консультантах»
    («Cannot set properties of null (setting 'innerHTML')»), хотя ломалась
    не эта страница — виновата `mountMarketMultiples()` со страницы
    «Аналитика»: она захватывает DOM-узел ДО await, а если пользователь
    уходит на другой экран, пока ответ еще в пути, `route()` уже заменил
    `#app`, и запись в отсоединенный узел роняет исключение с ЧУЖОЙ, новой
    страницы. Подмена ответа через `page.route`/`route.fulfill` с задержкой
    ЗДЕСЬ НЕ ГОДИТСЯ (проверено — такой тест проходит одинаково что с
    починкой, что без нее, ничего не ловит) — гонку дает только подмена
    `window.fetch` ДО загрузки страницы (`add_init_script`), чтобы
    задержался ЕДИНСТВЕННЫЙ, естественно запущенный самим рендером вызов,
    без второго, наведенного вручную (второй вызов сам путает картину —
    его собственный поздний ответ обгоняет первый, и узел оказывается
    отсоединен еще до перехода на другой экран)."""
    ctx = browser.new_context()
    try:
        ctx.add_init_script("""
            const orig = window.fetch;
            window.fetch = function(url, ...args) {
                if (String(url).includes('/api/analytics/multiples')) {
                    return new Promise(resolve => setTimeout(() => resolve(orig(url, ...args)), 1500));
                }
                return orig(url, ...args);
            };
        """)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/analytics", wait_until="domcontentloaded")
        pg.wait_for_timeout(900)
        pg.evaluate("location.hash = '#/advisors'")
        pg.wait_for_timeout(2000)
        assert not errors
        pg.close()
    finally:
        ctx.close()


def test_analytics_multiples_toggle_switches_to_revenue_view(browser, base_url):
    """Два вида одного блока (не две карточки). С 31 августа 2026 первым и
    по умолчанию открыт «По прибыли» (просьба владельца), «По выручке» —
    второй; клик по нему должен подменить содержимое на другую методику и
    другую цифру, не оставляя оба набора цифр на экране разом. Если данных
    по прибыли нет (первый тест этого блока), открывается «По выручке»."""
    ctx = browser.new_context()
    try:
        def populated(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates_total": 42, "clean_total": 3, "median": 1.5,
                "industries": [{"industry": "ИТ и интернет", "count": 3, "median": 1.5, "min": 1.0, "max": 2.0}],
                "deals": [{"id": "citibank", "title": "Тестовая сделка (выручка)", "year": 2024,
                           "target_id": "citibank", "target_name": "ООО Тест",
                           "sum_rub": 1000000000, "revenue_rub": 500000000,
                           "revenue_year": 2023, "multiple": 2.0}],
                "methodology": "Тестовая методика по выручке.",
                "operating_profit": {
                    "clean_total": 2, "median": 4.0,
                    "industries": [{"industry": "ИТ и интернет", "count": 2, "median": 4.0, "min": 3.0, "max": 5.0}],
                    "deals": [{"id": "citibank", "title": "Тестовая сделка (опер. прибыль)", "year": 2024,
                               "target_id": "citibank", "target_name": "ООО Тест",
                               "sum_rub": 1000000000, "operating_profit_rub": 250000000,
                               "operating_profit_year": 2023, "multiple": 4.0}],
                    "methodology": "Тестовая методика по операционной прибыли.",
                },
            }))
        ctx.route("**/api/analytics/multiples", populated)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/analytics", wait_until="networkidle")
        pg.wait_for_timeout(800)
        before = pg.inner_text("#multiplesCard")
        assert "×4" in before
        pg.click("#multiplesCard summary")
        pg.wait_for_timeout(200)
        before = pg.inner_text("#multiplesCard")
        assert "тестовая методика по операционной прибыли" in before.lower()
        assert "тестовая методика по выручке" not in before.lower()
        # кнопки одинаковой ширины — сетка из двух равных колонок
        widths = pg.evaluate("[...document.querySelectorAll('#multiplesCard [data-multview]')].map(b=>b.getBoundingClientRect().width)")
        assert len(widths) == 2 and abs(widths[0] - widths[1]) < 2, widths

        pg.click("#multiplesCard [data-multview='revenue']")
        pg.wait_for_timeout(300)
        pg.click("#multiplesCard summary")
        pg.wait_for_timeout(200)
        after = pg.inner_text("#multiplesCard")
        assert "×1.5" in after or "×1,5" in after
        assert "тестовая методика по выручке" in after.lower()
        assert "тестовая методика по операционной прибыли" not in after.lower()  # старый вид не остался на экране рядом
        assert not errors
        assert pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        pg.close()
    finally:
        ctx.close()


def test_follow_buttons_exist_on_company_and_industry_pages(browser, base_url):
    """Кнопки «следить» там, где их ищут (просьба Дани, 19 сентября 2026).

    До этого дня подписка на компанию была сердечком в каталоге, которое
    писало только в localStorage и обещало «список — в кабинете», хотя
    кабинет о нем не знал; на самом профиле компании кнопки не было вовсе, а
    подписка на отрасль пряталась в ленте сделок под названием «Сохранить
    подборку». Проверяем гостя (без входа): кнопки есть, нажимаются, честно
    зовут войти и ничего не ломают."""
    for width, height in ((360, 740), (1280, 900)):
        ctx = browser.new_context(viewport={"width": width, "height": height})
        try:
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base_url + "/#/companies/gcdf5803f", wait_until="networkidle")
            pg.wait_for_selector("#followCompany")
            pg.click("#followCompany")
            pg.wait_for_timeout(400)
            assert "Не следить" in pg.inner_text("#followCompany")
            # Гостю не обещаем писем — предлагаем войти.
            assert "ойдите" in pg.inner_text("#compareCompanyNote")
            pg.goto(base_url + "/#/industry/" + quote("ИТ и интернет"), wait_until="networkidle")
            pg.wait_for_selector("#followInd")
            pg.click("#followInd")
            pg.wait_for_timeout(300)
            assert "ойдите" in pg.inner_text("#followIndNote")
            assert not errors, errors
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            pg.close()
        finally:
            ctx.close()


def test_firm_and_company_deal_lists_filter_by_year_and_industry(browser, base_url):
    """Фильтр года и отрасли над списком сделок консультанта и компании
    (предложено в «Десяти маршрутах», сделано 24 сентября 2026). Берем самые
    длинные списки из живой базы, выбираем первый год, затем первую отрасль:
    видимых строк становится меньше, подпись называет, сколько из скольких, и
    экран не уезжает вбок на телефоне."""
    for width, height in ((360, 740), (1280, 900)):
        ctx = browser.new_context(viewport={"width": width, "height": height})
        try:
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base_url + "/#/advisors", wait_until="networkidle")
            fid = pg.evaluate("[...FIRMS].map(f=>f.id).sort((a,b)=>firmCount(b)-firmCount(a))[0]")
            pg.evaluate("id=>{location.hash='#/advisors/'+id}", fid)
            pg.wait_for_selector("#firmDealsFilter")
            visible = "k=>[...document.querySelectorAll(`[data-lf=\"${k}\"]`)].filter(r=>r.style.display!=='none').length"
            total = pg.evaluate(visible, "firmDealsFilter")
            pg.click("#firmDealsFilter-y .ms-btn")
            pg.click("#firmDealsFilter-y .ms-opt >> nth=0")
            after_year = pg.evaluate(visible, "firmDealsFilter")
            assert 0 < after_year < total, (fid, after_year, total)
            assert "из %d" % total in pg.inner_text("#firmDealsFilter .lf-note")
            pg.click("#firmDealsFilter-y .ms-clear")
            assert pg.evaluate(visible, "firmDealsFilter") == total, "сброс не вернул все строки"
            pg.click("#firmDealsFilter-y .ms-done")

            cid = pg.evaluate("Object.keys(COMPANIES).sort((a,b)=>companyDeals(b).structured.length"
                              "-companyDeals(a).structured.length)[0]")
            pg.evaluate("id=>{location.hash='#/companies/'+id}", cid)
            pg.wait_for_selector("#openCompanyDeals")
            pg.click("#openCompanyDeals")
            pg.wait_for_selector("#companyDealsFilter")
            total = pg.evaluate(visible, "companyDealsFilter")
            pg.click("#companyDealsFilter-i .ms-btn")
            pg.click("#companyDealsFilter-i .ms-opt >> nth=0")
            shown = pg.evaluate(visible, "companyDealsFilter")
            assert 0 < shown < total, (cid, shown, total)
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            assert not errors, errors
            pg.close()
        finally:
            ctx.close()


def test_company_finance_shows_derived_metrics_at_every_width(browser, base_url):
    """Вкладка «Финансы» профиля компании: наверху — главное, остальное под кнопкой.

    Первая версия показывала все пятнадцать показателей сразу, и владелец
    сказал прямо: «слишком много показателей и выглядит как мусор»
    (19 сентября 2026). Поэтому тест проверяет ОБА состояния: свернутое
    (видно только то, чем компанию описывают в одной фразе) и раскрытое
    (ничего не потеряно). Ответ ФНС подменяется route-перехватом: локальная
    база пуста, отчетность живет на проде."""
    import company_finance
    report = {
        "year": 2024, "revenue_rub": 10_000_000_000, "gross_profit_rub": 3_000_000_000,
        "operating_profit_rub": 2_000_000_000, "profit_before_tax_rub": 1_500_000_000,
        "net_profit_rub": 1_200_000_000, "assets_rub": 20_000_000_000,
        "current_assets_rub": 8_000_000_000, "short_term_liabilities_rub": 5_000_000_000,
        "long_term_liabilities_rub": 4_000_000_000, "equity_rub": 11_000_000_000,
        "borrowings_rub": 6_000_000_000, "cash_rub": 1_000_000_000,
        "inventory_rub": 2_000_000_000, "receivables_rub": 3_000_000_000,
        "payables_rub": 1_500_000_000,
        "full_lines": [{"title": "Отчет о финансовых результатах", "rows": [
            {"code": "2330", "name": "Проценты к уплате", "value_rub": 500_000_000},
            {"code": "2120", "name": "Себестоимость продаж", "value_rub": 7_000_000_000},
            {"code": "4100", "name": "Сальдо от текущих операций", "value_rub": 900_000_000}]}],
    }
    report["derived"] = company_finance.derive(report)
    primary = [m["label"] for m in report["derived"]["metrics"] if m["primary"]]
    assert 3 <= len(primary) <= 6, "наверху должно остаться немного: %s" % primary
    payload = {
        "available": True, "company_id": "gcdf5803f", "company_name": "Тест",
        "entities": [{
            "entity": {"id": 1, "legal_name": "ООО Тест", "inn": "7700000321", "fetched_at": None},
            "reports": [report], "report_years": [2024], "has_more_reports": False,
            "has_more_events": False, "events": [], "ownership": {"available": False},
        }],
        "access": {"paid": True, "full_history": True, "downloads": True},
        "disclaimer": "Показатели юридического лица, а не группы.",
    }
    for width, height in ((360, 740), (390, 844), (1280, 900)):
        ctx = browser.new_context(viewport={"width": width, "height": height})
        try:
            ctx.route("**/api/companies/*/fns*", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps(payload)))
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base_url + "/#/companies/gcdf5803f", wait_until="networkidle")
            pg.wait_for_timeout(900)
            pg.click('[data-fnstab="finance"]')
            pg.wait_for_timeout(300)
            # `.k` и заголовки групп рисуются капсом через text-transform, а
            # innerText отдает текст ПОСЛЕ преобразований CSS — сравниваем без
            # учета регистра (тот же прием, что в тесте про .tag выше).
            shown = lambda: pg.eval_on_selector_all(
                ".fns-derived:not([hidden]) .d .k, .fns-derived-rest:not([hidden]) .d .k",
                "els => els.filter(e => e.offsetParent !== null).map(e => e.textContent.toLowerCase())")
            # Свернуто: наверху главное, второй ряд не показан.
            visible = shown()
            assert "чистый долг" in visible, visible
            assert "оборотный капитал" in visible, visible
            assert "рентабельность по чистой прибыли" not in visible, "второй ряд виден сразу"
            assert len(visible) == len(primary), (visible, primary)
            # Раскрыто: ничего не потеряно.
            pg.click("[data-fns-more]")
            pg.wait_for_timeout(250)
            opened = shown()
            assert "рентабельность по чистой прибыли" in opened, opened
            assert len(opened) == len(report["derived"]["metrics"]), opened
            assert "Свернуть" in pg.inner_text("[data-fns-more]")
            low = pg.inner_text("#fns-company").lower()
            # Обещания EBITDA на экране нет — есть честное объяснение почему.
            # Слово встречается только в пояснениях, но НИКОГДА как название
            # показателя над числом: амортизации в источнике нет.
            assert "амортизацию раскрывают" in low
            labels = pg.eval_on_selector_all(
                ".fns-derived .d .k", "els => els.map(e => e.textContent.toLowerCase())")
            assert labels and not [x for x in labels if "ebitda" in x], labels
            assert not errors, errors
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            pg.close()
        finally:
            ctx.close()


def test_deal_card_shows_ev_revenue_line_for_qualifying_target(browser, base_url):
    """Этап 16, П1в: строка «EV/Выручка» на вкладке «Экономист» — вызываем
    `mountDealFns` напрямую с синтетической сделкой (та же техника, что и в
    тесте на чистую функцию выше), а сетевой ответ о выручке цели подменяем
    route-перехватом. Так тест не зависит ни от содержимого живой базы, ни
    от того, синхронизировалась ли уже конкретная компания с ФНС на проде.

    Отчет заодно несет operating_profit_rub — проверяем, что рядом со
    строкой по выручке появляется и вторая, по операционной прибыли
    (ближе к привычному EV/EBITDA, deal_multiples.py), а не только одна
    из двух — это два независимых расчета на одной и той же карточке."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": True, "company_id": "zzz-mult-target", "company_name": "ООО Тестцель",
                "entities": [{
                    "entity": {"id": 1, "legal_name": "ООО Тестцель", "inn": "7700000321"},
                    "reports": [{"year": 2023, "revenue_rub": 500_000_000, "operating_profit_rub": 100_000_000,
                                 "net_profit_rub": 1, "assets_rub": 1, "equity_rub": 1}],
                    "report_years": [2023], "has_more_reports": False, "has_more_events": False,
                    "events": [], "ownership": {"available": False},
                }],
                "access": {"paid": True, "full_history": True, "downloads": True},
            }))
        ctx.route("**/api/companies/zzz-mult-target/fns*", fake_fns)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/deal/citibank", wait_until="networkidle")
        pg.wait_for_timeout(600)
        pg.click('[data-l="fin"]')  # рендерит #deal-fns — до этого его нет в DOM (вкладка "Обзор" по умолчанию)
        pg.wait_for_timeout(400)
        import facts
        deal = {"type": "M&A", "status": "Закрыта", "date": "2024-06-01", "sum": "1 000 млн ₽",
                "target": "zzz-mult-target", "buyer": "b1", "seller": "Иван Иванов",
                "eco": {"share": "Куплено 100% долей"}}
        # Мультипликатор на карточке — только по фактам, подтвержденным двумя
        # чтениями (facts.admitted.multiple_text); синтетической сделке они
        # выставляются так, как их записал бы facts_confirm.py.
        ctx_f = {"registry": {"zzz-mult-target": {"company_id": "zzz-mult-target", "decision": "confirmed", "inn": "7700000321"}}, "lot_ids": set()}
        f = facts.derive(deal, ctx_f)
        for key in ("stake", "price"):
            f[key]["basis"] = "verified"
        f["price"]["scope"] = "equity"
        f["price"]["attribution"] = "parties"
        f["target"]["perimeter"] = "verified"
        f["target"]["perimeter_report"] = {"inn": "7700000321", "year": 2023, "revenue_rub": 5e8}
        f["nature"]["control_change_basis"] = "verified"
        deal["facts"] = facts.derive(dict(deal, facts=f), ctx_f)
        pg.evaluate("mountDealFns(%s)" % json.dumps(deal))
        pg.wait_for_timeout(600)
        body = pg.inner_text("#deal-fns")
        # .tag рендерится заглавными (text-transform:uppercase), а innerText
        # отдает текст ПОСЛЕ CSS-преобразований — сравниваем без учета регистра.
        # «EV» на карточке больше не обещается: считается цена пакета к выручке,
        # без долга — и подпись говорит это прямо (третий разбор рецензента)
        # С 19 октября 2026 мультипликаторы сделки живут в отдельном блоке
        # «Мультипликаторы сделки — оценка» (#deal-mult, тот же расчет, что в
        # таблице «Аналитики», — test_sector_multiples_table_on_analytics_and_deal_card);
        # финансовый контекст показывает отчетность и не повторяет их.
        assert "2023" in body and "выручка" in body.lower()
        assert "цена ÷ выручка" not in body.lower() and "цена ÷ операционная прибыль" not in body.lower()
        # клиентская копия расчета по-прежнему жива и считает то же самое
        line = pg.evaluate("dealMultipleLine(%s, 'zzz-mult-target', 500000000, 2023)" % json.dumps(deal))
        assert line and line["multiple"] == 2
        assert not errors
        assert pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        pg.close()
    finally:
        ctx.close()


def test_pdf_button_note_does_not_get_stuck_on_login_prompt(page, base_url):
    # Кнопка ставила "Готовим PDF…" ДО запроса, а на 401 (гость не вошел)
    # уводила во всплывающий тост и никогда не убирала эту строку — рядом с
    # кнопками навсегда оставалось "Готовим PDF…", хотя ничего не готовилось.
    # С 5 сентября 2026 гость получает PDF без входа (DEAL_EXPORT_GUESTS), и
    # 401 в живом сервере не встречается — ветку проверяем подменой ответа:
    # флаг когда-нибудь выключат, и строка не должна зависнуть и тогда.
    visit(page, base_url, "#/deal/g1d36d186")
    page.locator("#downloaddeal").click()
    page.wait_for_function(
        "document.getElementById('dealtoolnote').innerText === 'PDF скачан.'", timeout=15000)
    page.route("**/api/deals/*/export", lambda route: route.fulfill(
        status=401, content_type="application/json", body='{"error":"войдите"}'))
    try:
        page.locator("#downloaddeal").click()
        page.wait_for_selector(".toast")
        assert page.locator("#dealtoolnote").inner_text() == ""
    finally:
        page.unroute("**/api/deals/*/export")


def test_pre_2022_deals_hidden_from_site(page, base_url):
    # Сделки до 2022 года остаются в deals_promoted.json, но не показываются на
    # сайте: прямой переход по адресу карточки должен молча показать ленту
    # сделок (как для любого другого несуществующего id), а не пустую карточку.
    visit(page, base_url, "#/")
    assert page.evaluate("() => DEALS.some(d => d.id === 'g19d36a35')") is False
    visit(page, base_url, "#/deal/g19d36a35")
    assert page.locator(".heroslider").is_visible()
    assert page.locator(".deal-plate").count() == 0


def test_feed_card_without_sum_keeps_industry_tag_aligned(page, base_url):
    # На телефоне «.deal-meta» — flex с gap:14px (сумма и отраслевая метка в
    # ряд). Пустой блок суммы у сделки без суммы все равно создавал зазор, и
    # метка отрасли съезжала на 14px правее заголовка и статуса — владелец
    # заметил это на карточке «ЗПИФ Прайм Первый» (химия и удобрения, суммы
    # нет). Блок суммы теперь не рисуется вовсе, если суммы нет. Ищем сделку
    # без суммы в живых данных, а не жестко зашитый id — обогащение может
    # когда-нибудь заполнить сумму именно у примера из бага.
    # Смена хеша — переход внутри уже загруженной страницы (SPA), а не
    # перезагрузка: `visit()` не сбрасывает JS-переменные фильтров ленты
    # (feedYear/filterInd/filterTheme/…), а `page` общий на весь файл теста.
    # Прогон после теста, оставившего фильтр открытым, видел бы урезанную
    # ленту без искомой сделки (прогон одного теста — не проверка изоляции,
    # см. CLAUDE.md) — сбрасываем фильтры явно, а не полагаемся на переход.
    visit(page, base_url, "#/")
    did = page.evaluate("""() => {
        const d = DEALS.find(x => !x.sum);
        return d ? d.id : null;
    }""")
    assert did, "в базе не нашлось сделки без суммы — пример для теста нужно обновить"
    page.set_viewport_size({"width": 390, "height": 900})
    # Карточка без суммы может оказаться за первой страницей ленты — вместо
    # догадок о сортировке и кликов «показать еще» просто просим ленту
    # отрисовать все сразу, сбросив попутно все фильтры.
    page.evaluate("""() => {
        feedQuery = ""; filterInd = "Все"; feedYear = "Все"; filterTheme = "Все";
        filterFirm = "Все"; filterAdvisorGroup = "Все"; onlyFull = false; feedPage = 999;
        renderFeedList();
    }""")
    page.wait_for_timeout(300)
    row = page.locator(f'a.deal-row[href="#/deal/{did}"]')
    assert row.count() == 1
    # 19 сентября 2026 блок суммы стал рисоваться всегда — со словами «Нет
    # данных», чтобы подпись не исчезала у части строк (Ксюша: «где-то
    # подпись есть, где-то нет»). 3 октября 2026 владелец решил иначе: «„Нет
    # данных“ писать не надо, пусть просто не будет цены» — слово читалось как
    # упрек. Блока нет; на телефоне метка отрасли встает в начало строки, без
    # переполнения; на компьютере колонка меток у всех строк одна.
    assert row.locator(".deal-sum").count() == 0
    assert "Нет данных" not in row.inner_text()
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
    page.set_viewport_size({"width": 1280, "height": 1000})
    page.wait_for_timeout(300)
    col_x = round(row.locator(".deal-meta").bounding_box()["x"])
    with_sum = page.evaluate("""() => [...document.querySelectorAll('a.deal-row')]
        .filter(r => r.querySelector('.deal-sum')).slice(0, 5)
        .map(r => Math.round(r.querySelector('.deal-meta').getBoundingClientRect().x))""")
    assert with_sum, "в ленте не нашлось карточек с суммой для сравнения"
    assert all(abs(x - col_x) <= 1 for x in with_sum), (col_x, with_sum)


def test_citibank_seller_is_rendered(page, base_url):
    visit(page, base_url, "#/deal/citibank")
    plate = page.locator(".deal-plate").inner_text()
    assert "Citigroup" in plate
    assert "Продавец\nНе раскрыт" not in plate


def test_deal_plate_hides_asset_text_that_admits_there_is_no_name(page, base_url):
    """Ячейка «Предмет сделки» пуста, только когда имени нет НИ У КОГО.

    Замена инварианта, а не отмена (9 сентября 2026). До этого дня ячейку
    гасило правило новизны (Этап 9, П6-9): предмет, повторяющий заголовок, не
    показывался. Владелец нашел дважды подряд, что это неверно — «это уже не
    первый раз, когда предмет не показан в структуре, это почему вообще?»: в
    схеме из трех клеток повтор заголовка не шум, а подпись к стрелке, и
    пустая середина читается как «мы не знаем, что купили». Замер по 1362
    покупкам и торгам: правило новизны называло предмет у 1123, правило
    «предмет назван» — у 1200.

    Эта карточка — единственная из 1362, где ячейка остается пустой ЧЕСТНО:
    в `asset` дословно стоит «неназванная брокерская компания», то есть сам
    источник говорит, что имени нет. Проверка сохранена именно ради этого
    случая: сплошное «показывать все, что есть» напечатало бы признание в
    ячейку как имя.
    """
    visit(page, base_url, "#/deal/g6bf41023")
    plate = page.locator(".deal-plate")
    assert plate.is_visible(), "плашка должна остаться — покупатель известен"
    assert plate.locator(".dp-asset").count() == 0, \
        "текст сам признается, что имени нет, — в ячейку он не идет"
    # Кампания #122 (13 сентября) связала покупателя с профилем компании —
    # раньше текст ««Алор брокер»» стоял НЕ кликабельным (родня уже
    # записанного урока про PT/CyberOK, «почему не кликабелен покупатель»),
    # теперь плашка показывает канонический вид профиля ссылкой.
    assert "Алор Брокер" in plate.inner_text()


def test_deal_plate_shows_asset_text_with_real_novelty(page, base_url):
    # Тот же механизм на карточке, где предмет называет то, чего в заголовке
    # нет (адрес, а не пересказ заголовка), — строка обязана остаться.
    visit(page, base_url, "#/deal/g304f9065")
    plate = page.locator(".deal-plate")
    assert plate.locator(".dp-asset").count() == 1
    assert "элеватор" in plate.locator(".dp-asset").inner_text().lower()


def test_deal_plate_names_the_asset_even_when_it_repeats_the_headline(page, base_url):
    """Вторая половина той же замены: предмет, повторяющий заголовок, ВИДЕН.

    «Аэрофлот» купил «Директ Стар», и предмет в карточке назван теми же
    словами, что в заголовке, — раньше правило новизны считало это шумом и
    оставляло среднюю клетку схемы пустой. Ровно на такую карточку и
    жаловался владелец.
    """
    visit(page, base_url, "#/deal/gc9ea6b08")
    plate = page.locator(".deal-plate")
    assert plate.locator(".dp-asset").count() == 1, \
        "предмет назван в карточке — схема обязана его показать"
    assert "Директ Стар" in plate.locator(".dp-asset").inner_text()


def test_deal_plate_shows_the_stake_next_to_the_target(page, base_url):
    """13 октября 2026, «Медси» (g4d7b2e19): схема показывала «Медси» без
    4,85%, хотя доля названа в предмете — короткой записи доли не было, а
    факт доли схема не читала. Партнер владельца просил процент в предмете."""
    visit(page, base_url, "#/deal/g4d7b2e19")
    asset = page.locator(".deal-plate .dp-asset").inner_text()
    assert "Медси" in asset and "4,85%" in asset, asset


def test_execburo_in_executive_search_tab_and_its_profile(page, base_url):
    """13 октября 2026: Execburo подписали соглашение — фирменная карточка во
    вкладке Executive Search ведет на профиль с услугами, этапами и свежими
    сделками в отраслях фирмы."""
    visit(page, base_url, "#/advisors")
    page.click('[data-t="exec"]')
    card = page.locator(".advisor-card.brand")
    assert card.count() == 1 and "Execburo" in card.inner_text()
    visit(page, base_url, "#/advisors/execburo")
    body = page.locator("#app").inner_text()
    for part in ("Мы помогаем найти тех", "Услуги", "Как устроен поиск", "Софья Беляндинова", "Сайт фирмы", "Нужен руководитель"):
        assert part.lower() in body.lower(), part
    # Страница — по макету «Execburo в Компасе»: своя палитра внутри .xb.
    assert page.locator(".xb .xb-hero h1").count() == 1
    assert page.locator(".xb-mark").count() >= 1
    # Вкладка запоминается на странице — вернуть юридическую для соседних тестов.
    visit(page, base_url, "#/advisors")
    page.click('[data-t="legal"]')


def test_orion_and_stonebridge_cards_fill_with_firm_colour_on_hover(page, base_url):
    """11 ноября 2026, владелец («4 огонь»): Orion и Stonebridge Legal стоят
    наверху списка юридических консультантов; в покое карточка белая с
    логотипом в цветах фирмы, при наведении заливается цветом фирмы, логотип
    становится белым."""
    visit(page, base_url, "#/advisors")
    page.click('[data-t="legal"]')
    cards = page.locator(".advisor-list .advisor-card")
    # порядок партнеров по надписи на логотипе: KKMP, Nikolskaya, Orion, Stonebridge (владелец, 12 ноября 2026, окончательно)
    assert "ККМП" in cards.nth(0).inner_text() and "Никольская" in cards.nth(1).inner_text()
    assert "Orion" in cards.nth(2).inner_text() and "Stonebridge" in cards.nth(3).inner_text()
    for i, colour in ((0, "rgb(49, 69, 96)"), (1, "rgb(58, 82, 105)"), (2, "rgb(65, 135, 230)"), (3, "rgb(132, 102, 94)")):
        card = cards.nth(i)
        assert "fill" in card.get_attribute("class")
        assert card.evaluate("e=>getComputedStyle(e).backgroundColor") == "rgb(255, 255, 255)"
        card.hover(position={"x": 300, "y": 20})
        page.wait_for_timeout(450)
        assert card.evaluate("e=>getComputedStyle(e).backgroundColor") == colour
        assert card.locator(".brand-logo.on").evaluate("e=>getComputedStyle(e).opacity") == "1"
    page.mouse.move(5, 5)
    # обе фирменные плашки — одной высоты (владелец: «надо делать единообразно»)
    hs = [cards.nth(i).evaluate("e=>Math.round(e.getBoundingClientRect().height)") for i in (0, 1, 2, 3)]
    assert len(set(hs)) == 1, hs
    # Партнеры не перемешиваются с остальными ни при каком порядке (владелец,
    # 11 ноября 2026: «привилегия тем, кто с нами партнерится»): по алфавиту,
    # по числу сделок и при выбранной отрасли сначала идут все фирменные плашки.
    def brand_flags():
        return page.locator(".advisor-list .advisor-card").evaluate_all("c=>c.map(e=>e.classList.contains('brand')?1:0)")
    def counts():
        return page.locator(".advisor-list .advisor-card").evaluate_all(
            "c=>c.map(e=>parseInt((e.innerText.match(/(\\d+)\\s+сдел/)||[0,0])[1]))")
    for setup in ("firmSort='active';advInd='Все'", "firmSort='alpha';advInd='Финансовые услуги'", "firmSort='active';advInd='Финансовые услуги'"):
        page.evaluate(setup + ";renderAdvisorsBody()")
        page.wait_for_timeout(300)
        flags = brand_flags()
        k = sum(flags)
        assert k >= 1 and flags == [1] * k + [0] * (len(flags) - k), (setup, flags[:8])
        if "deals" in setup or "Финанс" in setup:
            ns = counts()
            assert ns[:k] == sorted(ns[:k], reverse=True) and ns[k:] == sorted(ns[k:], reverse=True), (setup, ns[:10])
    page.evaluate("firmSort='alpha';advInd='Все';renderAdvisorsBody()")


def test_orion_and_stonebridge_open_their_own_pages(page, base_url):
    """11 ноября 2026, владелец: «где сами страницы-то? вставляй их, чтобы они
    по нажатию открывались». Плашка ведет на страницу по согласованному макету:
    свои цвета внутри .fp, сделки — живые из базы, со ссылками на карточки."""
    for fid, cls, parts in (("orion", "fp-or", ("Сделки с участием фирмы", "Григорий Гаджиев", "Связаться с Orion")),
                            ("stonebridge", "fp-sb", ("Вне времени", "Роман Прудентов", "Практики и отрасли")),
                            ("kkmp", "fp-kk", ("Сделки с участием фирмы", "Алена Кучер", "Практики и индустрии")),
                            ("nikolskaya", "fp-nk", ("Сделки в Компасе", "Алексей Рудяк", "Проекты, которые называет фирма")),
                            # АЛРУД: макет согласован фирмой 16 ноября 2026 (заголовок — «Юридическая фирма», без года)
                            ("alrud", "fp-al", ("Сделки с участием фирмы", "Максим Алексеев", "Отраслевые группы", "Юридическая фирма")),
                            # White Square: макет v3, владелец разрешил запускать 16 ноября 2026
                            ("whitesquare", "fp-ws", ("Сделки с участием фирмы", "Михаил Суворов", "Материалы", "Рейтинги и премии", "Связаться"))):
        visit(page, base_url, "#/advisors")
        page.click('[data-t="legal"]')
        page.locator(f'.advisor-card.brand.fill a[href="#/advisors/{fid}"]').first.click(position={"x": 20, "y": 10})
        page.wait_for_selector(f".fp.{cls}")
        body = page.locator("#app").inner_text()
        for part in parts + ("Подготовка к встрече",):
            assert part.lower() in body.lower(), (fid, part)
        assert "ё" not in body
        n = page.evaluate(f"firmDeals('{fid}').full.length")
        assert n >= 2 and page.locator('.fp a[href^="#/deal/"]').count() == n
        # 12 ноября 2026: видно четыре сделки, остальные — по кнопке «Все сделки»; под партнерами — «Вся команда»
        shown = page.locator('.fp a[href^="#/deal/"]').evaluate_all("e=>e.filter(x=>x.offsetParent).length")
        assert shown == min(n, 4), (fid, shown, n)
        assert page.locator(".fp a.fp-team").count() == 1, fid
        # нажимается вся плашка сделки, а не только слова «Карточка сделки»
        if fid != "orion":
            first_id = page.locator('.fp a[href^="#/deal/"]').first.get_attribute("href")
            page.locator(".fp .fp-click").first.click(position={"x": 12, "y": 12})
            page.wait_for_function("h=>location.hash===h", arg=first_id)
            page.go_back()
            page.wait_for_selector(f".fp.{cls}")
        if n > 4:
            page.click("#fpAllDeals")
            assert page.locator('.fp a[href^="#/deal/"]').evaluate_all("e=>e.filter(x=>x.offsetParent).length") == n
    # «Никольская» попросила не показывать в профиле сделку по «Петроваксу»: в счете и на странице ее нет
    assert page.evaluate("firmDeals('nikolskaya').full.every(d=>d.id!=='g82725e96')")
    assert "Петровакс" not in page.locator("#app").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0


def test_account_form_is_visible_after_async_auth_check(page, base_url):
    visit(page, base_url, "#/account")
    assert page.locator("#loginForm").is_visible()
    assert page.locator("#loginEmail").is_visible()
    assert "Войти" in page.locator("#app").inner_text()


def test_account_form_survives_late_base_load(browser, base_url):
    """`loadBulkDeals()` безусловно звала `route()` вторым проходом, когда
    deals_promoted.json наконец догружался, — и на «Подписках» аккаунта это
    стирало то, что человек уже успел ввести. Внутри SPA переход на «Подписки»
    — смена хеша, а не перезагрузка страницы: `loadBulkDeals()`, запущенный
    ПЕРВЫМ заходом на сайт, продолжает висеть в фоне, и его отложенный
    `route()` перерисовывал форму, пока человек ее заполнял. Страница подписок
    не читает DEALS/COMPANIES вообще — перерисовывать ее после прихода базы
    не было смысла, только риск. Держим domain-файл искусственно долго и
    переходим на «Подписки» сменой хеша (`location.hash=`, как в реальном
    интерфейсе), а не повторным `goto` — иначе тест перезапускает
    `loadBulkDeals()` заново и не попадает в то же окно, что и живой баг."""
    ctx = browser.new_context()
    try:
        def delay(route):
            time.sleep(2)
            route.continue_()
        ctx.route("**/deals_promoted.json*", delay)
        pg = ctx.new_page()
        pg.goto(base_url + "/#/", wait_until="domcontentloaded")
        email = f"race{int(time.time()*1000)}@example.com"
        reg = pg.evaluate("""async (email) => {
            const r = await fetch("/api/auth/register", {method:"POST", headers:{"Content-Type":"application/json"},
                body: JSON.stringify({email, password:"testpass123", full_name:"Тест Гонщиков",
                    company:null, position:null, role:"individual"})});
            return r.status;
        }""", email)
        assert reg == 200, "регистрация не удалась"

        pg.evaluate("location.hash = '#/account?tab=subscriptions'")
        pg.wait_for_selector("#subInd", timeout=10000)
        pg.select_option("#subInd", label="ИТ и интернет")
        pg.fill("#subKw", "гонка")
        pg.click("#subAdd")
        pg.wait_for_timeout(3000)               # дать отложенной базе догрузиться и route() сработать

        rows = pg.evaluate("""async () => {
            const r = await fetch("/api/subscriptions");
            return r.ok ? await r.json() : null;
        }""")
        assert rows and any(x.get("keyword") == "гонка" for x in rows), \
            f"подписка не сохранилась — форму стерло перерисовкой после прихода базы: {rows}"
    finally:
        ctx.close()


def test_search_ignores_dots_and_hyphens_inside_names(base_url, browser):
    """«авто ру» и «ттехнологии» обязаны находить «Авто.ру» и «Т-Технологии».
    Замер до правки: у 367 карточек название в заголовке содержит точку или
    дефис внутри, а индекс сравнивался дословно — «авто ру», «авто-ру» и
    «ттехнологии» давали ПУСТО, а «т технологии» находило чужую сделку.
    Проверяем и обратное: поиск не должен начать находить все подряд.
    Чистый контекст: фильтры ленты живут в глобальных переменных и переживают
    смену хеша, поэтому в общем прогоне состояние пришло бы от прошлого теста."""
    ctx = browser.new_context()
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/deals", wait_until="networkidle")
        pg.wait_for_function("typeof bulkLoaded !== 'undefined' && bulkLoaded", timeout=30000)

        def search(q):
            pg.fill("#feedq", q)
            pg.press("#feedq", "Enter")
            pg.wait_for_timeout(400)
            return pg.evaluate("document.getElementById('feedlist').innerText")

        for q in ("авто.ру", "авто ру", "авто-ру", "т-технологии", "ттехнологии", "т технологии"):
            text = search(q)
            assert "Авто.ру" in text and "Т-Технологии" in text, \
                f"запрос «{q}» не нашел сделку Т-Технологии/Авто.ру"

        # Продавец и предмет записаны текстом, а не ссылкой на профиль: без них
        # в индексе по продавцу не находились 254 карточки из 653.
        # Продавец записан именами (вычитка 2 ноября 2026): ищем по фамилии из поля.
        assert "Flowwow" in search("Гамбицкий"), "по продавцу текстом сделка не находится"
        # Короткое слово карточки не ловит длинный запрос: «FLO Retailing» не Flowwow.
        assert "FLO Retailing" not in search("flowwow"), "короткое слово текста поймало длинный запрос"

        # Обратная проверка: нормализация не должна стирать различия между
        # разными компаниями — иначе «находит все» неотличимо от «ищет хорошо».
        other = search("сбербанк")
        assert "Авто.ру" not in other, "поиск стал находить нерелевантные сделки"
        assert len(other.strip()) > 0, "запрос «сбербанк» не нашел вообще ничего — сломан сам поиск"
    finally:
        ctx.close()


def test_shared_link_restores_the_selection(base_url, browser):
    """Подборка должна открываться у коллеги так же, как у отправителя:
    раньше три фильтра оставляли адрес #/ и ссылка не несла ничего.
    Обязательно в ЧИСТОМ контексте: в своей вкладке фильтры уже в памяти, и
    ссылка выглядит рабочей, даже когда она пустая."""
    ctx = browser.new_context()
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/deals?ind=Банки&year=2024&full=1", wait_until="networkidle")
        pg.wait_for_timeout(2500)
        state = pg.evaluate("""() => ({ind: filterInd, year: feedYear, full: onlyFull,
            rows: document.querySelectorAll('#feedlist .deal-row').length})""")
    finally:
        ctx.close()
    assert state["ind"] == "Банки" and state["year"] == "2024" and state["full"] is True, state
    assert state["rows"] > 0, "подборка по ссылке пуста"


def test_failed_base_load_shows_retry_instead_of_fake_small_numbers(browser, base_url):
    """Баг с телефона владельца: на нестабильной мобильной сети запрос
    deals_promoted.json иногда срывается, а `bulkLoaded=true` выставлялся
    безусловно после обеих попыток fetch — сайт тихо объявлял себя
    загруженным с 36 захардкоженными компаниями и ~161 сделкой вместо
    настоящих ~1300, без единого признака, что это не полная база. Теперь
    неудача повторяется несколько раз, а если так и не удалось — честно
    показывает «Не удалось загрузить» вместо вымышленных маленьких чисел.
    Отдельный чистый контекст: тест рвет сеть и не должен задеть общий `page`,
    которым пользуются остальные тесты файла."""
    ctx = browser.new_context()
    try:
        ctx.route("**/*", lambda route: route.abort()
                  if "deals_promoted.json" in route.request.url else route.continue_())
        pg = ctx.new_page()
        pg.goto(base_url + "/#/", wait_until="networkidle")
        # 4 попытки с паузами 1.5/3/4.5/6с — с запасом до отказа
        pg.wait_for_timeout(17000)
        assert pg.evaluate("() => bulkLoaded") is False
        assert pg.evaluate("() => bulkLoadFailed") is True
        hero = pg.locator(".hero-note").inner_text()
        assert "Не удалось загрузить" in hero
        assert "161" not in hero and "36" not in hero, "вымышленные числа не должны показываться как настоящие"
        retry = pg.locator("#reloadBase")
        assert retry.count() >= 1

        ctx.unroute("**/*")
        retry.first.click()
        pg.wait_for_timeout(2500)
        assert pg.evaluate("() => bulkLoaded") is True
        assert pg.evaluate("() => TOTAL_DEALS()") > 1000
    finally:
        ctx.close()


def test_cards_without_eco_or_law_render_without_pageerror(page, base_url):
    """У 136 карточек нет объекта `eco`, у 112 — `law`, и интерфейс их читал
    без проверки.

    `d.eco.share` на «Обзоре» вычислялся ВСЕГДА, когда предмет не разобран
    структурно: карточка «Возврат отеля «Имеретинский»» роняла `renderDeal`
    с `Cannot read properties of undefined (reading 'share')`. Страница при
    этом что-то показывала, поэтому проверка «экран не пуст» дефекта не
    видела — его поймал только слушатель `pageerror`. Тот же класс, что
    урок E9 в CLAUDE.md: тормоз `NEW_CARDS_NEED_REVIEW` год не пускал в базу
    новых карточек, и десятки мест, читающих `d.law.adv` без проверки, не
    проявлялись.

    Два других таких же места: фильтр ленты по фирме (`it.rec.law.adv`) и
    страница фирмы (`d.law.adv.find`, `d.eco.finadv`).
    """
    visit(page, base_url, "#/")
    thin = page.evaluate(
        "() => DEALS.filter(d => !d.eco || !d.law).slice(0, 12).map(d => d.id)")
    assert thin, "в базе не осталось карточек без eco/law — проверка потеряла смысл"
    for deal_id in thin:
        page.evaluate("id => location.hash = '#/deal/' + id", deal_id)
        page.wait_for_timeout(220)
        assert page.inner_text("#app").strip(), f"{deal_id}: экран пуст"
    assert not page.crashes, f"падения на карточках без eco/law: {page.crashes[:3]}"


def test_no_undefined_on_screen_for_cards_without_status(page, base_url):
    """У 136 карточек нет поля `status`, а лента и шапка печатали его напрямую.

    На экране это выглядело так: «28 июл. 2022 · UNDEFINED · ГМК и добыча» —
    и в строке ленты, и в шапке карточки, и в тексте кнопки «поделиться», и
    отдельным столбцом «undefined» в аналитике. Дефект видно только глазами
    или такой проверкой: экран не пуст, ошибок в консоли нет, разметка
    валидна — все молчит.
    """
    visit(page, base_url, "#/")
    ids = page.evaluate("() => DEALS.filter(d => !d.status).slice(0, 6).map(d => d.id)")
    assert ids, "в базе не осталось карточек без статуса — проверка потеряла смысл"
    for hash_ in ["#/", "#/analytics"] + ["#/deal/" + i for i in ids]:
        visit(page, base_url, hash_)
        text = page.inner_text("#app")
        assert "undefined" not in text.lower(), f"{hash_}: на экране слово undefined"


def test_regulatory_analyzer_is_hidden(page, base_url):
    """Анализатор регуляторики спрятан с сайта (просьба владельца 10 августа:

    «он пока бесполезный») — ни кнопки на «Обзоре», ни панели в «Юристе» быть
    не должно. Код панели (`regPanelHtml`) не удален, только отключены оба
    места вызова — так что тест проверяет именно ОТСУТСТВИЕ на экране, а не
    отсутствие функции в файле.
    """
    visit(page, base_url, "#/")
    any_id = page.evaluate("() => DEALS[0] && DEALS[0].id")
    assert any_id, "в базе нет карточек для проверки"
    visit(page, base_url, "#/deal/" + any_id)
    assert page.locator("[data-reg-open]").count() == 0, "кнопка анализатора все еще на экране"
    # С 28 октября 2026 юридические поля живут на «Обзоре» (вкладки «Юрист» нет);
    # вкладка «Финансы» — там панели тоже быть не должно.
    page.evaluate("(() => { const b = document.querySelector('[data-l=\"fin\"]'); if (b) b.click(); })()")
    page.wait_for_timeout(400)
    assert page.locator("#reg-panel").count() == 0, "панель анализатора все еще на экране"
    assert not page.crashes, f"падения на карточке: {page.crashes[:3]}"


def test_analytics_period_filter_narrows_every_card(page, base_url):
    """Аналитика — рабочая страница, а не простыня цифр.

    Фильтры стоят первыми и сужают ВСЕ карточки разом; выбранный год
    разворачивается в месяцы, потому что одна колонка на весь график («2025 —
    100%») — это не график, а строка.
    """
    visit(page, base_url, "#/analytics")
    assert page.locator("#anYearSel").count() == 1, "нет фильтра периода"
    assert page.locator("#anIndSel").count() == 1, "нет фильтра отрасли"
    whole = page.inner_text(".an-filters-note")

    page.select_option("#anYearSel", "2025")
    page.wait_for_timeout(600)
    assert not page.crashes, page.crashes[:3]
    head = page.locator(".an-card .label").first.inner_text()
    assert "2025" in head, f"график не развернулся в месяцы: {head!r}"
    narrowed = page.inner_text(".an-filters-note")
    assert narrowed != whole, "подпись выборки не изменилась"
    # Сужение обязано затронуть не только первый график: если карточка «Статус
    # сделок» считает по всей базе, соседние числа на одном экране начинают
    # противоречить друг другу.
    # С 21 ноября 2026 остальные карточки считают только закрытые сделки, а
    # «Статус сделок» — все статусы той же выборки (год, отрасль, тип).
    status_card = page.evaluate(
        "() => [...document.querySelectorAll('.an-card')]"
        ".find(c => /статус сделок/i.test(c.innerText)).innerText")
    expect = page.evaluate("() => DEALS.filter(d => !isListing(d) && String(d.date||'').startsWith('2025')).length")
    assert re.search(r"из %d\b" % expect, status_card) or ("у %d " % expect) in status_card, \
        f"карточка статусов считает не по выборке: {status_card[:160]!r}"

    page.click("#anReset")
    page.wait_for_timeout(600)
    assert page.inner_text(".an-filters-note") == whole, "сброс не вернул полную выборку"


def test_analytics_shows_sum_dynamics_and_advisor_league(page, base_url):
    """Этап 16, П3: «сколько сделок» и «на сколько» — разные графики.

    Карточка сумм по периодам разворачивается в кварталы при выборе года
    (та же логика, что у графика счетчика сделок), а «Консультанты»
    называют знаменатель «где консультант известен», а не общее число сделок.
    """
    visit(page, base_url, "#/analytics")
    cards = page.locator(".an-card")
    labels = [cards.nth(i).locator(".label").inner_text().lower() for i in range(cards.count())]
    sum_card_idx = next((i for i, l in enumerate(labels) if "сумма сделок по годам" in l), None)
    assert sum_card_idx is not None, f"нет карточки суммы сделок по годам: {labels}"
    # «Лига консультантов» → «Консультанты» (просьба владельца 31 августа 2026:
    # слово «лига» по-русски здесь не говорят); знаменатель по-прежнему «где
    # консультант известен», а не общее число сделок.
    league_idx = next((i for i, l in enumerate(labels) if l == "консультанты"), None)
    assert league_idx is not None, f"нет карточки «Консультанты»: {labels}"
    league_note = cards.nth(league_idx).locator("p").inner_text().lower()
    assert "консультант известен" in league_note, f"нет знаменателя раскрытия: {league_note!r}"
    assert "лига" not in " ".join(labels)

    page.select_option("#anYearSel", "2025")
    page.wait_for_timeout(600)
    assert not page.crashes, page.crashes[:3]
    cards2 = page.locator(".an-card")
    labels2 = [cards2.nth(i).locator(".label").inner_text().lower() for i in range(cards2.count())]
    sum_card2 = next((l for l in labels2 if "сумма сделок по кварталам" in l), None)
    assert sum_card2 and "2025" in sum_card2, f"карточка суммы не развернулась в кварталы: {labels2}"

    page.click("#anReset")
    page.wait_for_timeout(600)


def test_analytics_names_the_set_it_counts(page, base_url):
    """У числа на экране два свойства: величина и множество.

    В файле 1538 карточек, а на сайте показаны только сделки с 2022 года —
    191 запись скрыта. Подпись «вся база» над отфильтрованным числом была бы
    арифметически верной и все равно врала.
    """
    visit(page, base_url, "#/analytics")
    # Лоты на торгах без покупателя в показатели не входят (3 октября 2026).
    # С 25 октября шапка называет общее число, как главная, — без пояснения
    # про лоты (владелец: «это никому не интересно»); посчитанное множество
    # называет строка «Всего: N» у фильтров.
    # С 21 ноября 2026 аналитика считает только закрытые сделки.
    shown = page.evaluate("() => DEALS.filter(d => !isListing(d) && isClosedDeal(d)).length")
    # Шапка «Аналитики» с 6 августа — темная hero-полоса (.page-hero),
    # а не .sec-head: чередование темных и светлых страниц.
    head = page.inner_text(".page-hero")
    body = page.inner_text("#app")
    assert "Всего: %d " % shown in body, "у фильтров не названо посчитанное число"
    assert "с 2022" in head, "не сказано, какое множество посчитано"
    assert "вся база" not in head.lower(), "показанное названо всей базой"


def test_company_sector_opens_the_industry_page(page, base_url):
    """Отрасль на карточке компании — вход в отрасль, а не украшение.

    Ссылку внутрь карточки поставить нельзя (вся карточка уже <a> на профиль),
    поэтому переход делает делегированный обработчик — и проверять его надо
    именно кликом, а не наличием href.
    """
    visit(page, base_url, "#/companies")
    page.locator("[data-co-ind]").first.click()
    page.wait_for_timeout(900)
    assert "#/industry/" in page.url, f"клик по отрасли никуда не увел: {page.url}"
    assert not page.crashes, page.crashes[:3]
    assert len(page.inner_text("#app").strip()) > 120, "страница отрасли пуста"

    visit(page, base_url, "#/companies/yandex")
    tag = page.locator(".d-head a.tag").first
    assert tag.count() == 1, "на странице компании отрасль не ссылка"
    assert (tag.get_attribute("href") or "").startswith("#/industry/")


def _company_links_shown(pg):
    """`SHOW_COMPANY_LINKS` в static/index.html: связи между компаниями
    («Контроль у», «Под контролем», «Входит в группу», «В группу входит»,
    «Портфель») выключены 3 сентября 2026 по просьбе владельца до тех пор,
    пока данные неполные. Тесты, проверяющие текст этих строк, при
    выключенном флаге пропускаются, а их отсутствие держит
    `test_company_links_are_hidden_while_the_data_is_incomplete`."""
    return bool(pg.evaluate("typeof SHOW_COMPANY_LINKS !== 'undefined' && SHOW_COMPANY_LINKS"))


LINKS_OFF = "связи между компаниями выключены (SHOW_COMPANY_LINKS=false, 3 сентября 2026)"


def test_company_group_membership_is_shown_both_ways(page, base_url):
    """`holding.id` резолвится через `co()`, а не через отдельный справочник.

    До 18 августа 2026 группа резолвилась через захардкоженный `HOLDINGS{}`:
    у «УГМК-Инвест» `holding.id` верно указывал на настоящий профиль «УГМК»
    (`g3a8fb04f`), но резолвер знал только про `HOLDINGS`, и бейдж молча не
    рендерился ни на одной из двух карточек — связь была в данных и не была
    видна на экране (тот же класс дефекта, что «текстовое поле стороны может
    быть невидимым» — BM-банк/RWB). Проверяем оба направления текстом на
    экране, а не структурой DOM: именно так дефект и находился раньше.
    """
    visit(page, base_url, "#/companies/ugmkinvest")
    if not _company_links_shown(page):
        pytest.skip(LINKS_OFF)
    body = page.inner_text("#app").lower()
    assert "входит в группу" in body, "бейдж группы не показан у дочерней карточки"
    assert "угмк" in body

    visit(page, base_url, "#/companies/g3a8fb04f")
    body = page.inner_text("#app").lower()
    assert "в группу входит" in body, "обратная ссылка на дочерние компании не показана"
    assert "угмк-инвест" in body


def test_group_members_show_finance_chip_and_honest_disclaimer(browser, base_url):
    """23 августа 2026, этап 2 брифа: карточка-хаб группы («Роснефть»,
    `g300b9ead`) должна не просто перечислять компании группы («Башнефть»,
    `gf9a640d2` — уже настоящая связь `holding.id` в базе), а показывать
    рядом чип с последней выручкой, если данные ФНС подтверждены и не
    устарели, и честную строку про то, что это НЕ консолидированная
    отчетность. Живые данные Башнефти сейчас устарели (штамп 2020 года,
    /api/companies/.../fns их сам не отдает — см. `stale_latest_year`),
    поэтому сеть подменяется на свежий ответ: тест должен проверять код
    рендера чипа, а не то, успела ли ФНС обновить конкретное юрлицо."""
    ctx = browser.new_context()
    try:
        def fresh_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": True, "company_id": "gf9a640d2", "company_name": "Башнефть",
                "entities": [{
                    "entity": {"id": 1, "legal_name": 'ПАО АНК "БАШНЕФТЬ"', "inn": "0274051582"},
                    "reports": [{"year": 2025, "revenue_rub": 700_000_000_000,
                                "net_profit_rub": 1, "assets_rub": 1, "equity_rub": 1}],
                    "report_years": [2025], "has_more_reports": False, "has_more_events": False,
                    "events": [], "ownership": {"available": False},
                }],
                "access": {"paid": True, "full_history": True, "downloads": True},
            }))
        ctx.route("**/api/companies/gf9a640d2/fns*", fresh_fns)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/companies/g300b9ead", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        if not _company_links_shown(pg):
            pytest.skip(LINKS_OFF)
        body = pg.inner_text("#app")
        assert "консолидированная отчетность группы обычно не раскрывается" in body.lower()
        assert "700" in body and ("млрд" in body.lower())
        assert not errors, "pageerror при рендере чипов группы: %s" % errors
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
    finally:
        ctx.close()


def test_group_badge_appears_in_catalog_for_operating_groups(page, base_url):
    """23 августа 2026, этап 3 брифа: `group:true` — первая партия из 21
    профиля (16 целей `holding.id` + 5 общеизвестных групп вроде Яндекса).
    Бейдж «Группа компаний» обязан быть виден уже в каталоге, до перехода на
    карточку, — иначе владельцу пришлось бы открывать каждый профиль, чтобы
    понять, кто группа, а кто нет."""
    visit(page, base_url, "#/companies")
    try:
        page.fill("#coq", "МТС")
        page.wait_for_timeout(600)
        cards = page.locator(".co-card")
        assert cards.count() >= 1, "поиск «МТС» не нашел карточку в каталоге"
        # В КАТАЛОГЕ бейдж короче — «Группа». Полное «Группа компаний» занимало
        # 145px из ~200px полосы и не оставляло места тегу отрасли: «ИТ и
        # интернет» обрезалось на последней букве (замер 19 сентября 2026).
        # На самом профиле компании текст остается полным — см. тесты ниже.
        assert "группа" in cards.first.inner_text().lower(), \
            "бейдж группы не показан в каталоге у профиля с group:true"
    finally:
        # `coQuery` — глобальная JS-переменная, не сбрасывается переходом по
        # хешу (см. CLAUDE.md, «переход по хешу — не перезагрузка страницы
        # для теста»): не очистив ее, следующий тест каталога в том же `page`
        # унаследует фильтр «МТС» и увидит не всю базу компаний.
        page.fill("#coq", "")
        page.wait_for_timeout(600)


def test_investor_portfolio_never_says_group_membership(page, base_url):
    """АФК «Система» держит долю в МТС, но МТС НЕ «входит в группу АФК
    Система» — владелец прямо просил не путать эти два факта (запись в
    CLAUDE.md, 23 августа 2026). Карточка инвестора показывает «Портфель», а
    не бейдж «Группа компаний» и не блок «В группу входит»."""
    visit(page, base_url, "#/companies/gc2792a44")
    if not _company_links_shown(page):
        pytest.skip(LINKS_OFF)
    body = page.inner_text("#app").lower()
    assert "портфель" in body, "блок «Портфель» не показан на карточке инвестора"
    assert "мтс" in body, "МТС не видна в портфеле АФК «Система»"
    assert "группа компаний" not in body, "инвестор не должен нести бейдж «Группа компаний»"
    assert "в группу входит" not in body, "инвестор не должен показывать блок «В группу входит»"


def test_owned_company_shows_investor_in_ownership_block(page, base_url):
    """Обратное направление того же факта: на карточке МТС в «Собственники»
    видна АФК «Система» с долей и источником (страница МТС для инвесторов),
    а не выдуманная цифра."""
    visit(page, base_url, "#/companies/g69c88bc7")
    body = page.inner_text("#app").lower()
    # 31 октября 2026: блок «Собственники» снят с экрана решением владельца
    # (данные остались в базе — проверяет test_data), поэтому доли АФК
    # «Система» на странице нет, а страница по-прежнему открывается.
    assert "мтс" in body
    assert "42,085%" not in page.inner_text("#app")


def test_group_badge_shown_even_without_current_dependent_profiles(page, base_url):
    """Яндекс — общеизвестная операционная группа, но сегодня в базе нет ни
    одного профиля, чей `holding.id` указывал бы на нее, — обратное правило
    целостности не требуется (см. docstring pipeline/mark_operating_groups.py
    и test_data.py::test_holding_target_is_always_flagged_as_group). Бейдж
    обязан быть виден, а пустой блок «В группу входит: 0» — нет: родня уже
    записанного урока «блок, который всегда полон, ничего не подбирает»,
    только здесь про блок, обязанный уметь не существовать при нуле."""
    visit(page, base_url, "#/companies/yandex")
    body = page.inner_text("#app").lower()
    assert "группа компаний" in body, "бейдж группы не показан у Яндекса"
    assert "в группу входит" not in body, "пустой блок состава не должен рисоваться"


def test_group_schema_button_is_gone_everywhere(page, base_url):
    """Этап 8: оба партнера вживую увидели схему («Схема бесполезная
    конечно… собирать группу по нашей базе сделок здесь точно не
    работает — либо брать со всего интернета, включая ЕГРЮЛ, либо не
    добавлять вообще на этом этапе») и попросили ее убрать. Кнопка снята
    с экрана на всех профилях, включая те, что раньше ее показывали
    (Ростелеком — ≥2 holding-детей, Альфа-Банк — портфель из трех). Текст
    блока «Структура и связи» (в т. ч. строки «В группу входит»/
    «Портфель») остается — просьба была именно про схему, не про сам
    блок. `groupSchemaSvg()` в коде не удалена — вернуть кнопку, когда
    состав групп будет собираться из настоящих источников (ЕГРЮЛ и т. п.),
    не из id-ссылок внутри своей базы."""
    for company_id in ("g00f14033", "ga2cfae5b", "gc2792a44"):
        visit(page, base_url, f"#/companies/{company_id}")
        assert page.locator("#toggleGroupSchema").count() == 0, \
            f"кнопка схемы не должна показываться на {company_id}"
        assert page.locator("#group-schema").count() == 0, \
            f"контейнер схемы не должен рендериться на {company_id}"
    if _company_links_shown(page):
        body = page.inner_text("#app").lower()
        assert "портфель" in body and "мтс" in body, "строка «Портфель» обязана остаться и без кнопки схемы"


def test_company_ownership_block_shown_only_when_known(page, base_url):
    """G8 (PRODUCT_ROADMAP.md): «Собственники» — новый блок на странице
    компании, пилот на двух профилях (владелец сравнивал нас с TAdviser,
    у которого видны собственники, а у нас поле `ownership` было пустым
    у всех профилей). Проверяем оба состояния: у карточки с фактом блок
    показывает имя, долю и дату источника; у карточки без факта блок не
    рисуется вовсе — честная пустота, а не всегда пустой блок (родня уже
    записанного урока «Блок, который всегда полон, ничего не подбирает» —
    здесь зеркально: блок обязан уметь не существовать).
    """
    visit(page, base_url, "#/companies/gfd143c7d")
    body = page.inner_text("#app").lower()
    # 31 октября 2026, владелец: «уберем пока раздел собственники, он не
    # нужен, если люди могут заглянуть в ЕГРЮЛ». Данные в базе остались,
    # блок на странице не рисуется (SHOW_COMPANY_LINKS), вкладка «Участники»
    # в отчетности — отдельный блок, его тест не трогает.
    assert "деметра" in body, "страница компании открылась"
    assert page.locator("#app .tag.steel:has-text('Собственники')").count() == 0

    visit(page, base_url, "#/companies/yandex")
    assert "собственники" not in page.inner_text("#app").lower()


def test_ao_participants_show_founders_heading_without_overlap(browser, base_url):
    """Этап 5, П1'''''/П2''''': для АО вкладка «Участники» обязана сказать
    прямо, что это учредители при регистрации, а не текущий состав (ЕГРЮЛ
    не отслеживает акционеров АО) — и длинное ФИО не должно перекрываться
    чипом доли. Сеть подменена, потому что живые данные АФК в базе сейчас
    без известных долей — нужен и «доля есть» (для проверки наложения), и
    «доли нет ни у кого» (для проверки единой строки-пояснения) кейс сразу."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": True, "company_id": "gc2792a44", "company_name": "АФК «Система»",
                "entities": [{
                    "entity": {"id": 1, "legal_name": 'ПАО АФК "Система"', "inn": "7708004767",
                              "legal_form": "Публичное акционерное общество"},
                    "reports": [], "report_years": [], "has_more_reports": False,
                    "has_more_events": False, "events": [],
                    "ownership": {
                        "available": True, "is_ao": True, "heading": "Учредители при регистрации",
                        "as_of": "2002-11-11",
                        "current": [
                            {"name": "Гончарук Александр Юрьевич", "type": "Физическое лицо",
                             "inn": "770500000002", "nominal_value_rub": 23625, "share_percent": 8.3333},
                            {"name": "Евтушенков Владимир Петрович", "type": "Физическое лицо",
                             "inn": "770500000001", "nominal_value_rub": 615312, "share_percent": 12.5},
                        ],
                        "history": [], "has_more_history": False,
                        "notice": ("ЕГРЮЛ не отслеживает акционеров акционерного общества — здесь список "
                                  "учредителей на момент регистрации, а не текущие владельцы. Актуальные "
                                  "собственники, если раскрыты, — в блоке «Собственники» на странице компании."),
                    },
                }],
                "access": {"paid": True, "full_history": True, "downloads": True},
            }))
        ctx.route("**/api/companies/gc2792a44/fns*", fake_fns)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_viewport_size({"width": 360, "height": 900})
        pg.goto(base_url + "/#/companies/gc2792a44", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        pg.click("[data-fnstab='ownership']")
        pg.wait_for_timeout(300)
        body = pg.inner_text("#app").lower()
        assert "учредители при регистрации" in body
        assert "не отслеживает акционеров" in body
        assert not errors, "pageerror при рендере вкладки участников: %s" % errors

        goncharuk_card = pg.locator(".owner-card", has_text="Гончарук")
        name_box = goncharuk_card.locator(".owner-name").bounding_box()
        share_box = goncharuk_card.locator(".owner-share").bounding_box()
        assert name_box and share_box, "у карточки с известной долей должны быть и имя, и чип"
        # Пересечение по X: правая граница имени должна быть левее (или на
        # чипе только там, где сам чип начинается) — конкретно проверяем,
        # что бокс имени не заходит за левый край чипа доли того же ряда
        # (оба — в первой owner-card, где известна доля).
        overlap = not (name_box["x"] + name_box["width"] <= share_box["x"]
                      or share_box["x"] + share_box["width"] <= name_box["x"]
                      or name_box["y"] + name_box["height"] <= share_box["y"]
                      or share_box["y"] + share_box["height"] <= name_box["y"])
        assert not overlap, "чип доли перекрывает имя участника"
    finally:
        ctx.close()


def test_participants_without_any_known_share_get_one_note_not_n_chips(browser, base_url):
    """Этап 5, П2''''': «Доля не указана» на КАЖДОЙ строке — не пометка, а
    шум. Когда доля не известна ни у одного участника, страница показывает
    ОДНУ строку-пояснение над списком, а не чип на каждой карточке."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": True, "company_id": "gc2792a44", "company_name": "АФК «Система»",
                "entities": [{
                    "entity": {"id": 1, "legal_name": 'ПАО АФК "Система"', "inn": "7708004767"},
                    "reports": [], "report_years": [], "has_more_reports": False,
                    "has_more_events": False, "events": [],
                    "ownership": {
                        "available": True, "is_ao": True, "heading": "Учредители при регистрации",
                        "as_of": "2002-11-11",
                        "current": [
                            {"name": "Гончарук Александр Юрьевич", "type": "Физическое лицо",
                             "inn": None, "nominal_value_rub": 23625, "share_percent": None},
                            {"name": "Евтушенков Владимир Петрович", "type": "Физическое лицо",
                             "inn": None, "nominal_value_rub": 615312, "share_percent": None},
                        ],
                        "history": [], "has_more_history": False, "notice": "тест",
                    },
                }],
                "access": {"paid": True, "full_history": True, "downloads": True},
            }))
        ctx.route("**/api/companies/gc2792a44/fns*", fake_fns)
        pg = ctx.new_page()
        pg.goto(base_url + "/#/companies/gc2792a44", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        pg.click("[data-fnstab='ownership']")
        pg.wait_for_timeout(300)
        assert pg.locator(".owner-share").count() == 0, "без известных долей чипов быть не должно"
        assert "доли в этой выписке не раскрыты" in pg.inner_text("#app").lower()
    finally:
        ctx.close()


def test_bank_profile_shows_cbr_block_instead_of_fns_grid(browser, base_url):
    """Этап 6, П4-6: банк не сдает коммерческую БФО в общем порядке — вместо
    пустой сетки ФНС на его странице показывается то, что банк САМ публикует
    перед ЦБ (форма 806/102). Живой Сбербанк (g28ff15bb) уже проверен вручную
    (скриншот 390px) — здесь сеть подменена, чтобы тест не зависел от того,
    опубликовал ли ЦБ новый квартал именно сегодня, и проверял оба ответа
    /fns сразу (сопоставлено юрлицо и нет — оба несут category:"bank")."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": False, "hidden": False, "company_id": "g28ff15bb",
                "company_name": "Сбербанк", "configured": True, "category": "bank",
                "reason": "Кредитная организация — бухгалтерскую отчетность в общем порядке "
                          "банки не сдают, только по отдельной форме перед Банком России.",
            }))

        def fake_finance(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "g28ff15bb": {
                    "regnum": 1481, "legal_name": "Публичное акционерное общество «Сбербанк России»",
                    "as_of_balance": "2026-04-01", "assets_rub": 65137327668000,
                    "assets_rub_prior_year": 65210686723000, "equity_rub": 8627750211000,
                    "equity_rub_prior_year": 8115080880000,
                    "as_of_profit": "2026-07-01", "net_profit_rub": 995264348000,
                },
            }))
        ctx.route("**/api/companies/g28ff15bb/fns*", fake_fns)
        ctx.route("**/static/data/bank_finance.json*", fake_finance)
        # Этап 8, П2-8: mountCompanyFns грузит оба файла параллельно —
        # без явного мока полная таблица тянула бы реальный
        # bank_full_balance.json с диска и делала бы этот тест зависимым
        # от того, что в нем лежит сегодня; здесь проверяется только сводка.
        ctx.route("**/static/data/bank_full_balance.json*",
                   lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_viewport_size({"width": 360, "height": 900})
        pg.goto(base_url + "/#/companies/g28ff15bb", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        body = pg.inner_text("#fns-company").lower()
        assert "банк россии" in body
        assert "65,1 трлн" in body or "65.1 трлн" in body
        assert "8,6 трлн" in body or "8.6 трлн" in body
        assert "995,3 млрд" in body or "995.3 млрд" in body
        assert "источник: фнс" not in body, "у банка не должно остаться сетки ФНС"
        assert "не отслеживает акционеров" not in body
        assert not errors, "pageerror при рендере блока ЦБ: %s" % errors
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "блок ЦБ переполняет экран на 360px: %d" % over
    finally:
        ctx.close()


def test_bank_profile_without_cbr_data_shows_honest_reason(browser, base_url):
    """Этап 6, П4-6: банк известен (`category:"bank"`), но данных ЦБ пока
    нет (`bank_finance.json` не несет этого company_id — например, свежая
    запись в реестре, синхронизация еще не прогонялась) — честная короткая
    строка вместо пустой сетки метрик с прочерками."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": False, "hidden": False, "company_id": "g28ff15bb",
                "company_name": "Сбербанк", "configured": True, "category": "bank",
                "reason": "Кредитная организация — бухгалтерскую отчетность в общем порядке "
                          "банки не сдают, только по отдельной форме перед Банком России.",
            }))

        def fake_finance(route):
            route.fulfill(status=200, content_type="application/json", body="{}")
        ctx.route("**/api/companies/g28ff15bb/fns*", fake_fns)
        ctx.route("**/static/data/bank_finance.json*", fake_finance)
        ctx.route("**/static/data/bank_full_balance.json*",
                   lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/companies/g28ff15bb", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        assert pg.locator("#fns-company .fns-shell").count() == 0, "без данных ЦБ сетка метрик не должна рисоваться"
        body = pg.inner_text("#fns-company").lower()
        assert "кредитная организация" in body
        assert not errors, "pageerror при рендере честного состояния банка без данных ЦБ: %s" % errors
    finally:
        ctx.close()


def test_bank_profile_shows_full_balance_sheet_below_summary_tiles(browser, base_url):
    """Этап 8, П2-8: партнер вживую попросил не только сводные плитки, а
    полный баланс («Активы и пассивы, 1-2 странички… ОСВ, отчет о финансовых
    результатах не надо»). Проверяем все три раздела на экране, отрицательное
    значение со знаком минус (учит регэксп с `-`), пустую строку без данных
    (не показана вовсе — «Инвестиции в дочерние…» у Сбербанка) и отсутствие
    переполнения на 360px с самым длинным названием статьи (193 знака)."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": False, "hidden": False, "company_id": "g28ff15bb",
                "company_name": "Сбербанк", "configured": True, "category": "bank",
                "reason": "Кредитная организация — бухгалтерскую отчетность в общем порядке "
                          "банки не сдают, только по отдельной форме перед Банком России.",
            }))

        def fake_finance(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "g28ff15bb": {"regnum": 1481, "legal_name": "ПАО Сбербанк", "as_of_balance": "2026-04-01",
                              "assets_rub": 65137327668000, "assets_rub_prior_year": 65210686723000,
                              "equity_rub": 8627750211000, "equity_rub_prior_year": 8115080880000},
            }))

        def fake_full_balance(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "g28ff15bb": {
                    "regnum": 1481, "legal_name": "ПАО Сбербанк", "as_of": "2026-04-01",
                    "sections": [
                        {"title": "I. Активы", "rows": [
                            {"num": "1", "name": "Денежные средства", "note": "",
                             "period_rub": 702499267000, "prior_year_rub": 701792637000},
                            {"num": "8", "name": "Инвестиции в дочерние и зависимые организации",
                             "note": "", "period_rub": None, "prior_year_rub": None},
                            {"num": "14", "name": "Всего активов", "note": "",
                             "period_rub": 65137327668000, "prior_year_rub": 65210686723000},
                        ]},
                        {"title": "II. Пассивы", "rows": [
                            {"num": "24", "name": "Всего обязательств", "note": "",
                             "period_rub": 56509577457000, "prior_year_rub": 57095605843000},
                        ]},
                        {"title": "III. Источники собственных средств", "rows": [
                            {"num": "29", "name": "Переоценка финансовых активов, оцениваемых по справедливой "
                                                   "стоимости через прочий совокупный доход, уменьшенная на "
                                                   "отложенное налоговое обязательство (увеличенная на "
                                                   "отложенный налоговый актив)",
                             "note": "", "period_rub": -311872957000, "prior_year_rub": -333059648000},
                            {"num": "38", "name": "Всего источников собственных средств", "note": "",
                             "period_rub": 8627750211000, "prior_year_rub": 8115080880000},
                        ]},
                    ],
                },
            }))
        ctx.route("**/api/companies/g28ff15bb/fns*", fake_fns)
        ctx.route("**/static/data/bank_finance.json*", fake_finance)
        ctx.route("**/static/data/bank_full_balance.json*", fake_full_balance)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_viewport_size({"width": 360, "height": 900})
        pg.goto(base_url + "/#/companies/g28ff15bb", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        body = pg.inner_text("#fns-company")
        body_l = body.lower()
        assert "бухгалтерский баланс" in body_l
        assert "i. активы" in body_l and "ii. пассивы" in body_l
        assert "iii. источники собственных средств" in body_l
        assert "денежные средства" in body_l
        assert "инвестиции в дочерние" not in body_l, "строка без данных не должна рисоваться"
        assert "−311,9 млрд" in body or "-311,9 млрд" in body, "отрицательное значение должно нести знак минус"
        assert not errors, "pageerror при рендере полного баланса: %s" % errors
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "полный баланс переполняет экран на 360px: %d" % over
    finally:
        ctx.close()


def test_company_profile_full_bfo_toggle_shows_and_hides_full_statement(browser, base_url):
    """Этап 8, П3-8: та же просьба, что у банков, только для обычных
    компаний — «не только эти показатели, а все из БФО». Кнопка «Показать
    полную БФО» скрыта по умолчанию (родня уже примененному правилу
    «скрытые состояния проверяются отдельно»), по клику рисует секции;
    длинное название статьи и отрицательное значение (реальные из формы
    ОДДС/финрезультатов) не должны переполнять экран на 360px."""
    ctx = browser.new_context()
    try:
        def fake_fns(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "available": True, "company_id": "yandex", "company_name": "Яндекс",
                "entities": [{
                    "entity": {"id": 1, "legal_name": 'ООО "ЯНДЕКС"', "inn": "7736207543"},
                    "reports": [{
                        "year": 2024, "revenue_rub": 544_580_000_000, "net_profit_rub": -11_680_000_000,
                        "assets_rub": 565_500_000_000, "equity_rub": 129_300_000_000,
                        "full_lines": [
                            {"title": "I. Внеоборотные активы", "rows": [
                                {"code": "1110", "name": "Нематериальные активы", "value_rub": 7_666_406_000},
                                {"code": "1100", "name": "Итого по разделу I", "value_rub": 197_597_977_000},
                            ]},
                            {"title": "Отчет о финансовых результатах", "rows": [
                                {"code": "2110", "name": "Выручка", "value_rub": 544_580_000_000},
                                {"code": "2400", "name": "Чистая прибыль (убыток)", "value_rub": -11_680_000_000},
                            ]},
                            {"title": "Денежные потоки от инвестиционных операций", "rows": [
                                {"code": "4213", "name": "от возврата предоставленных займов, от продажи "
                                                          "долговых ценных бумаг (прав требования денежных "
                                                          "средств к другим лицам)", "value_rub": 1_200_000_000},
                            ]},
                        ],
                    }],
                    "report_years": [2024], "has_more_reports": False, "has_more_events": False,
                    "events": [], "ownership": {"available": False},
                }],
                "access": {"paid": True, "full_history": True, "downloads": True},
                "disclaimer": "Показатели относятся к указанному юридическому лицу по РСБУ.",
            }))
        ctx.route("**/api/companies/yandex/fns*", fake_fns)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_viewport_size({"width": 360, "height": 900})
        pg.goto(base_url + "/#/companies/yandex", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        pg.click('[data-fnstab="finance"]')
        pg.wait_for_timeout(300)
        assert pg.locator("#toggleFullLines").count() == 1
        assert pg.locator("#full-lines table").count() == 0, "полная БФО не должна рисоваться до клика"
        pg.click("#toggleFullLines")
        pg.wait_for_timeout(300)
        body = pg.inner_text("#full-lines")
        body_l = body.lower()
        assert "нематериальные активы" in body_l
        assert "выручка" in body_l
        assert "от возврата предоставленных займов" in body_l, "длинная строка ОДДС должна попасть на экран"
        assert "−11,7 млрд" in body or "-11,7 млрд" in body, "отрицательная чистая прибыль должна нести знак минус"
        assert not errors, "pageerror при рендере полной БФО: %s" % errors
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "полная БФО переполняет экран на 360px: %d" % over
        # Повторный клик скрывает блок обратно, не убирая его из DOM (та же
        # ленивая перерисовка, что и у банковской схемы/группы).
        pg.click("#toggleFullLines")
        pg.wait_for_timeout(200)
        assert not pg.locator("#full-lines").is_visible()
    finally:
        ctx.close()


def test_advisor_catalogue_shows_no_practice_categories(page, base_url):
    """«С-hi», «К-hi», «mid» — наша внутренняя разметка, а не факт о фирме.

    Она нигде не подтверждена источником и делит каталог по признаку, которого
    читатель не выбирал. Раз ее сняли с экрана, ее не должно остаться ни в
    карточках, ни в фильтрах, ни на странице фирмы.
    """
    visit(page, base_url, "#/advisors")
    body = page.inner_text("#app").lower()
    for slug in ("категории практики", "все категории", "сопровождение сделок — крупный"):
        assert slug not in body, f"категории остались на экране: {slug}"
    # у АЛРУД с 16 ноября 2026 своя фирменная страница — смотрим обычную страницу фирмы
    visit(page, base_url, "#/advisors/althaus")
    assert "групп" not in page.inner_text(".d-head").lower(), "категории остались на странице фирмы"
    visit(page, base_url, "#/")
    assert page.locator("#selagroup").count() == 0, "фильтр категорий остался в ленте"


def test_advisors_page_has_a_search(page, base_url):
    """Владелец 6 октября 2026: «строки поиска в консультантах почему-то нет,
    есть только в компаниях и в сделках». Поиск по названию фирмы в обоих
    списках: кириллица находит латинское и наоборот, подсказка ведет на
    профиль, а если фирма в другой вкладке — кнопка переводит туда."""
    visit(page, base_url, "#/advisors")
    assert page.locator("#advq").count() == 1, "на странице консультантов нет поиска"
    page.click("#advq")
    page.keyboard.type("алруд", delay=30)
    page.wait_for_timeout(600)
    assert page.evaluate("document.activeElement && document.activeElement.id") == "advq", \
        "при наборе поле теряет фокус"
    names = page.locator(".advisor-card-name").all_inner_texts()
    assert names == ["АЛРУД"], names
    assert "АЛРУД" in page.inner_text("#advac")
    page.fill("#advq", "")
    page.keyboard.type("aspring", delay=30)
    page.wait_for_timeout(600)
    assert page.locator(".advisor-card").count() == 0
    page.click(".advisor-nomatch .chip")
    page.wait_for_timeout(500)
    assert page.locator(".advisor-card-name").all_inner_texts() == ["Aspring Capital"]


def test_strategy_partners_is_found_as_a_classic_card(page, base_url):
    """Владелец 6 октября 2026: Strategy Partners не было в списке, хотя
    фирма сопровождала сделку по нашей базе («Форштадт»). Карточка — обычная,
    как у всех: фирменная (логотип, цвета, шрифт, место наверху) выключена тем
    же днем — «мы еще с ними не договорились». Готовое оформление лежит в
    brandDraft и проверяется правилом BRAND_TOKENS, чтобы его можно было
    включить одной правкой."""
    # страница одна на сессию, и переход по хешу ее не перезагружает:
    # вкладку и запрос прошлого теста сбрасываем сами
    visit(page, base_url, "#/advisors")
    page.evaluate("advType='legal';advQuery='';advInd='Все';firmSort='alpha';renderAdvisors()")
    page.fill("#advq", "")
    page.click("#advq")
    page.keyboard.type("strategy", delay=30)
    page.wait_for_timeout(600)
    page.click(".advisor-nomatch .chip")
    page.wait_for_timeout(500)
    card = page.locator(".advisor-card")
    assert card.count() == 1
    assert card.get_attribute("class") == "advisor-card", "фирменная карточка снова включилась"
    assert page.locator(".brand-logo").count() == 0
    text = card.inner_text().replace("\xa0", " ")
    assert "Strategy Partners" in text and "Форштадт" not in text
    assert "1 сделка" in text, "сделка по «Форштадту» не засчитана"
    # ни одна фирма сейчас не фирменная, и порядок — чистый алфавит
    # фирменные среди юридических и инвестиционных — Orion, Stonebridge Legal, ККМП, «Никольская Консалтинг» (11 ноября 2026)
    # АЛРУД и White Square (16 ноября 2026)
    assert page.evaluate("FIRMS.concat(INV_FIRMS).filter(f=>firmBrand(f)).map(f=>f.id).sort().join()") == "alrud,kkmp,nikolskaya,orion,stonebridge,whitesquare"
    page.fill("#advq", "")
    page.evaluate("advQuery='';renderAdvisorsBody()")
    page.wait_for_timeout(400)
    names = page.locator(".advisor-card-name a").all_inner_texts()
    assert names == sorted(names, key=__import__("functools").cmp_to_key(
        lambda a, b: page.evaluate("([a,b])=>firmAlpha(a,b)", [a, b]))), "порядок не по алфавиту"
    # отложенное оформление проходит правило, а негодное — нет
    assert page.evaluate("!!firmBrand({brand:INV_FIRMS.find(f=>f.id==='strategy').brandDraft})")
    for wrong in ("{logo:'https://example.com/x.svg',ratio:2,ink:'#111111',accent:['#000000']}",
                  "{logo:'/static/brands/x.svg',ratio:2,ink:'#FFFFFF',accent:['#000000']}",
                  "{logo:'/static/brands/x.svg',ratio:2,ink:'#111111',accent:['#000000'],font:'Arial Black'}"):
        assert page.evaluate(f"firmBrand({{brand:{wrong}}})") is None, wrong
    page.evaluate("advType='legal';renderAdvisors()")


def test_wordmark_returns_to_the_top(page, base_url):
    """На главной адрес от клика по логотипу не меняется — `hashchange` не
    срабатывает, `route()` не вызывается, и без отдельного обработчика кнопка
    выглядела мертвой: человек уехал вниз по ленте и остался на месте."""
    visit(page, base_url, "#/")
    page.evaluate("window.scrollTo(0, 3000)")
    page.wait_for_timeout(300)
    assert page.evaluate("window.scrollY") > 500, "не удалось прокрутить главную"
    page.click(".top .wordmark")
    page.wait_for_timeout(1200)
    assert page.evaluate("window.scrollY") < 60, "логотип не вернул наверх"


def test_analytics_deal_type_filter(page, base_url):
    """База шире M&A: 128 инвестиций, 44 IPO, 43 продажи с торгов.

    Смотреть их отдельно осмысленно, поэтому тип — такой же фильтр, как период
    и отрасль, и он складывается с ними по И.
    """
    visit(page, base_url, "#/analytics")
    assert page.locator("#anTypeSel").count() == 1, "нет фильтра по типу сделки"
    whole = page.inner_text(".an-filters-note")

    page.select_option("#anTypeSel", "IPO")
    page.wait_for_timeout(600)
    assert not page.crashes, page.crashes[:3]
    only_ipo = page.inner_text(".an-filters-note")
    assert only_ipo != whole, "фильтр типа ничего не сузил"

    page.select_option("#anYearSel", "2025")
    page.wait_for_timeout(600)
    both = int(re.search(r"Показано (\d+)", page.inner_text(".an-filters-note")).group(1))
    ipo_all = int(re.search(r"Показано (\d+)", only_ipo).group(1))
    assert both < ipo_all, "тип и период не складываются по И"
    assert "тип «IPO»" in page.inner_text(".an-card p"), "подпись не называет тип выборки"

    page.click("#anReset")
    page.wait_for_timeout(600)
    assert page.inner_text(".an-filters-note") == whole, "сброс не снял фильтр типа"


def test_year_only_date_is_never_shown_as_the_first_of_january(page, base_url):
    """У 238 карточек день неизвестен, и врать о нем нельзя.

    Раньше там стояла заглушка «1 января»: сайт показывал день, которого не
    знал, лента ставила сделку первым числом, а помесячный график рисовал
    январский всплеск. Теперь в базе лежит «2023», и это надо ПОКАЗАТЬ как
    «2023 год» — `new Date("2023")` молча дает первое января, поэтому дефект
    вернется беззвучно, если формат перестанут ловить до разбора.
    """
    visit(page, base_url, "#/")
    ids = page.evaluate("() => DEALS.filter(d => /^\\d{4}$/.test(d.date)).map(d => d.id)")
    assert ids, "в базе не осталось карточек с годом без дня — проверять нечего"
    assert page.evaluate('() => fmtDate("2023")') == "2023 год"

    for deal_id in ids[:4]:
        visit(page, base_url, f"#/deal/{deal_id}")
        head = page.inner_text(".d-head").lower()
        assert "янв" not in head, f"{deal_id}: показан выдуманный день"
        assert "год" in head, f"{deal_id}: год не назван"

    # Помесячный график обязан их исключить и сказать об этом, а не молча
    # приписать январю: в этом и была вся беда.
    visit(page, base_url, "#/analytics")
    page.select_option("#anYearSel", "2025")
    page.wait_for_timeout(600)
    caption = page.inner_text(".an-card p")
    assert "известен только год" in caption, f"график молчит про них: {caption[:160]!r}"


def test_unknown_industry_is_labelled_as_an_industry(page, base_url):
    """«Не определена» в плашке рядом со статусом читается как второй статус.

    Значение легально с самого начала (оно есть в `INDUSTRIES`), но до 5 августа
    им не была помечена ни одна карточка из 1541 — поэтому дефект и не был
    виден. В шапке сделки плашки идут подряд: «ЗАКРЫТА · НЕ ОПРЕДЕЛЕНА», и без
    слова «отрасль» непонятно, что именно не определено.
    """
    visit(page, base_url, "#/")
    # Подпись проверяется всегда, даже когда карточек без отрасли в базе нет:
    # значение легально и появится снова, а тест, зависящий от наличия данных,
    # молча перестал бы что-либо проверять.
    assert page.evaluate("() => indLabel('Не определена')") == "Отрасль не определена"
    assert page.evaluate("() => indLabel('Банки')") == "Банки"
    ids = page.evaluate("() => DEALS.filter(d => d.ind === 'Не определена').map(d => d.id)")
    for deal_id in ids[:3]:
        visit(page, base_url, f"#/deal/{deal_id}")
        head = page.inner_text(".d-head").lower()
        assert "отрасль не определена" in head, f"{deal_id}: плашка не называет отрасль"
        # …и ссылки «Все сделки отрасли «Не определена»» быть не должно.
        body = page.inner_text("#app")
        assert "отрасли «Не определена»" not in body, f"{deal_id}: ссылка в никуда"


def test_status_plaque_is_colour_coded_by_stage(page, base_url):
    """Раздел B, 22 августа: «Обсуждается»/«Подписана»/«Согласование
    получено» раньше были тем же нейтральным серым, что и «Закрыта» —
    нельзя было на глаз отличить идущую сделку от закрытой. Новый статус в
    данные не заводили (решение владельца), только цвет плашки по уже
    существующему значению `status`. Проверяем чистую функцию (все
    словоформы статуса) и реальный DOM хотя бы по одной карточке каждого
    класса — цвет плашки в шапке сделки должен совпасть с классом,
    который знает сама функция, а не просто «что-то отрисовалось».
    """
    visit(page, base_url, "#/")
    classes = page.evaluate("""() => ({
        negotiations: statusClass('Обсуждается'),
        signed: statusClass('Подписана'),
        approval: statusClass('Согласование получено'),
        closed: statusClass('Закрыта'),
        cancelled: statusClass('Не состоялась'),
    })""")
    assert classes["negotiations"] == "negotiations"
    assert classes["signed"] == "pending"
    assert classes["approval"] == "pending"
    assert classes["closed"] == "closed"
    assert classes["cancelled"] == "cancelled"

    # Ожидаемый цвет обвода — те же переменные палитры, что и в CSS
    # (--steel/--accent и захардкоженный #B3402A у «cancelled», он был и до
    # этой правки). Три разных цвета обязаны быть РАЗНЫМИ друг от друга —
    # иначе на глаз статусы снова неотличимы, даже если классы расставлены
    # верно.
    expect_colour = {"negotiations": "rgb(51, 85, 107)",   # --steel
                     "closed": "rgb(29, 90, 68)",          # --accent
                     "cancelled": "rgb(179, 64, 42)"}       # #B3402A
    for want_class, colour_hex in expect_colour.items():
        deal_id = page.evaluate(
            "(c) => (DEALS.find(d => statusClass(d.status) === c) || {}).id", want_class)
        assert deal_id, f"нет карточки со статусом класса {want_class!r} — проверять не на чем"
        visit(page, base_url, f"#/deal/{deal_id}")
        cls = page.evaluate("() => document.querySelector('.d-head .status')?.className")
        assert cls and want_class in cls.split(), f"{deal_id}: плашка не несет класс {want_class!r} ({cls!r})"
        colour = page.evaluate(
            "() => getComputedStyle(document.querySelector('.d-head .status')).borderColor")
        assert colour == colour_hex, f"{deal_id}: плашка {want_class!r} цвета {colour}, а не {colour_hex}"


def test_milestone_enriches_the_card_and_does_not_add_a_feed_row(page, base_url):
    """Этап сделки дополняет карточку и НЕ становится отдельной строкой ленты.

    До 19 сентября 2026 этап давал вторую строку рядом с самой сделкой:
    «НМГ купила контрольный пакет „Комсомольской правды"» и «НМГ закрыла
    сделку по покупке контрольной доли „Комсомольской правды"» стояли в
    ленте как две новости об одном. Ксюша прочитала это как повтор, и
    владелец решил коротко: «веха должна дополнять одну карточку этапом, не
    более». Этап остался в блоке «Ход сделки» на карточке и отдельным
    сообщением в канале — потерять способ узнать о закрытии мы не хотели,
    хотели убрать удвоение в ленте.

    Счетчик сделок этап не трогал и раньше, и это по-прежнему важно: иначе
    одна сделка с двумя этапами задвоила бы себя на главной.
    """
    visit(page, base_url, "#/")
    before = page.evaluate("() => TOTAL_DEALS()")
    marker = "УНИКАЛЬНЫЙ-ТЕКСТ-ВЕХИ-ДЛЯ-ТЕСТА"
    injected = page.evaluate("""(marker) => {
        const d = DEALS[0];
        d.events = Array.isArray(d.events) ? d.events : [];
        d.events.push({kind: "approval", date: "2026-01-15", id: d.id + "-approval-test",
                       newsworthy: true, headline: marker,
                       snapshot: {title: d.title, sum: d.sum || null}});
        return d.id;
    }""", marker)
    after = page.evaluate("() => TOTAL_DEALS()")
    assert after == before, f"этап изменил счетчик сделок: {before} -> {after}"

    page.crashes.clear()
    page.evaluate("(marker) => { feedQuery = marker; feedPage = 1; renderFeedList(); }", marker)
    page.wait_for_timeout(300)
    body = page.inner_text("#feedlist")
    rows = page.locator("#feedlist a.deal-row").count()
    crashes = list(page.crashes)

    # Откат ДО assert, чтобы он сработал и при падении проверок: `page`
    # общий на всю сессию, а хеш-переход не перезагружает состояние.
    page.evaluate("""() => {
        const d = DEALS.find(x => Array.isArray(x.events) && x.events.some(e => e.id && e.id.endsWith("-approval-test")));
        if(d) d.events = d.events.filter(e => !(e.id && e.id.endsWith("-approval-test")));
        feedQuery = ""; feedPage = 1; renderFeedList();
    }""")

    # Проверяем отсутствие СТРОКИ, а не текста: пустое состояние ленты само
    # повторяет запрос («по запросу „…" ничего не нашлось»), и поиск маркера
    # в тексте нашел бы это эхо, а не строку.
    assert rows == 0, f"этап все еще рисуется строкой ленты: {rows} шт."
    assert "ничего" in body.lower() or "снимите часть условий" in body.lower(), body[:200]
    assert "ВЕХА" not in body.upper(), "слово нашей кухни вернулось на экран"
    assert not crashes, crashes[:3]

    # А на самой карточке этап виден — иначе мы бы его просто потеряли.
    page.goto(f"{base_url}/#/deal/{injected}")
    page.wait_for_timeout(400)
    page.evaluate("""() => {
        const d = DEALS.find(x => x.id === location.hash.split("/").pop());
        if(!d) return;
        d.events = Array.isArray(d.events) ? d.events : [];
        if(!d.events.some(e => e.id && e.id.endsWith("-card-test")))
            // На карточке этап берется по `title` (см. dealEvents), в ленте
            // брался по `headline` — разные поля, и в этом была часть путаницы.
            d.events.push({kind: "approval", date: "2026-01-15", id: d.id + "-card-test",
                           newsworthy: true, title: "УНИКАЛЬНЫЙ-ТЕКСТ-ЭТАПА-НА-КАРТОЧКЕ",
                           headline: "УНИКАЛЬНЫЙ-ТЕКСТ-ЭТАПА-НА-КАРТОЧКЕ",
                           note: "Согласование получено."});
        route();
    }""")
    page.wait_for_timeout(500)
    # Прошедшие этапы на карточке свернуты под кнопкой «Показать предыдущие
    # этапы» — раскрываем, как это делает читатель, иначе inner_text их не
    # вернет и тест соврет про потерю данных.
    toggle = page.locator("#historyToggle")
    assert toggle.count() == 1, "блок «Ход сделки» не появился на карточке"
    toggle.click()
    page.wait_for_timeout(300)
    card_body = page.inner_text("#app")
    page.evaluate("""() => {
        DEALS.forEach(d => { if(Array.isArray(d.events))
            d.events = d.events.filter(e => !(e.id && e.id.endsWith("-card-test"))); });
    }""")
    assert "УНИКАЛЬНЫЙ-ТЕКСТ-ЭТАПА-НА-КАРТОЧКЕ" in card_body, \
        "этап пропал и с карточки — его должно быть видно в «Ходе сделки»"


def test_preview_route_renders_a_pending_card(page, base_url, browser):
    """Черновик виден по прямой ссылке и НЕ виден в ленте.

    Модерация держится на том, что карточка из pending.json не существует для
    сайта нигде, кроме #/preview/<id>: попади она в ленту или поиск до решения
    владельца, предпросмотр перестал бы быть предпросмотром.
    """
    card = {"id": "gtest-preview", "date": "2026-08-05",
            "title": "Тестовая компания «Альфа-Превью» купила завод «Бета-Превью»",
            "ind": "ИТ и интернет", "type": "M&A", "status": "Закрыта",
            "src": [["источник", "https://example.invalid/preview"]],
            "eco": {"sum": "—", "share": "—", "val": "—", "target_fin": "—",
                     "fin": "—", "rationale": "—", "context": "—", "finadv": "—"},
            "law": {"struct": "—", "appr": "—", "adv": [], "terms": "—"},
            "pending_since": "2026-08-05T00:00:00+00:00"}
    serve_pending(page, [card])
    try:
        visit(page, base_url, "#/preview/gtest-preview")
        page.wait_for_timeout(900)
        text = page.inner_text("#app")
        assert "Альфа-Превью" in text, "черновик не отрисовался"
        assert "Черновик" in text, "нет плашки о том, что это черновик"
        # НАЛИЧИЕ В DOM — НЕ ВИДИМОСТЬ, И ЭТО ВИДНО ТОЛЬКО НА ХОЛОДНОЙ
        # ЗАГРУЗКЕ. `renderPreview` — единственный асинхронный рендер: он ждет
        # fetch(pending.json), а проявление (`.reveal` -> `.reveal.in`)
        # запускается в конце `route()`, то есть по разметке состояния
        # загрузки. На теплой странице (общий `page` уже открыт) pending.json
        # успевает вернуться раньше кадра, и дефекта не видно; при переходе по
        # ссылке из телеграма страница грузится с нуля, параллельно тянется
        # база на 774 КБ — pending.json приходит позже, и карточка остается с
        # `opacity:0` НАВСЕГДА: `inner_text` ее видит, человек нет.
        # Проверено на себе: без `rerun()` в конце `renderPreview` здесь 12.
        cold = browser.new_context()
        serve_pending(cold, [card])
        try:
            cpg = cold.new_page()
            cpg.goto(base_url + "/#/preview/gtest-preview", wait_until="networkidle")
            cpg.wait_for_timeout(1500)
            hidden = cpg.evaluate(
                "() => [...document.querySelectorAll('#app .reveal')]"
                ".filter(el => getComputedStyle(el).opacity === '0').length")
            assert "Альфа-Превью" in cpg.inner_text("#app")
            assert hidden == 0, f"черновик отрисован, но невидим: {hidden} блоков с opacity:0"
        finally:
            cold.close()
        # В ленте и поиске черновика нет.
        assert page.evaluate("() => DEALS.some(d => d.id === 'gtest-preview')") is False
        # Несуществующий черновик — честное сообщение, а не пустой экран.
        visit(page, base_url, "#/preview/gtest-net-takogo")
        page.wait_for_timeout(700)
        assert "не найден" in page.inner_text("#app").lower()
    finally:
        page.unroute(PENDING_URL)


def test_temporary_management_type_card_shows_no_party_placeholders(page, base_url):
    """Тип «Временное управление» (решение владельца 16 октября 2026): сторон
    у карточки нет — управляющий и собственник названы в тексте. Плашка
    показывает только актив под управлением, без «Покупатель/Продавец» и без
    «Не раскрыт»; тип подписан на карточке."""
    card = {"id": "gtest-tempmgmt", "date": "2026-10-16",
            "title": "Активы «Тест-Тара» переданы во временное управление",
            "ind": "Производство тары", "type": "Временное управление", "status": "Закрыта",
            "kind": "custody", "asset": "российские активы «Тест-Тара»",
            "no_parties": "Временное управление по указу, собственность не переходила — покупателя и продавца нет.",
            "src": [["источник", "https://example.invalid/tempmgmt"]],
            "eco": {"sum": "—", "share": "—", "val": "—", "target_fin": "—", "fin": "—",
                    "rationale": "—", "context": "—", "finadv": "—"},
            "law": {"struct": "Временным управляющим назначено ООО «Тест-Управление».",
                    "appr": "—", "adv": [], "terms": "—"},
            "pending_since": "2026-10-16T00:00:00+00:00"}
    serve_pending(page, [card])
    errors = []
    try:
        page.on("pageerror", lambda e: errors.append(str(e)))
        visit(page, base_url, "#/preview/gtest-tempmgmt")
        page.wait_for_timeout(900)
        roles = page.eval_on_selector_all(
            ".deal-plate .dp-party", "els => els.map(el => el.innerText.toUpperCase())")
        assert any("АКТИВ ПОД УПРАВЛЕНИЕМ" in r for r in roles), roles
        assert not any(w in r for r in roles for w in ("ПРОДАВЕЦ", "ПОКУПАТЕЛЬ", "НЕ РАСКРЫТ")), roles
        head = page.inner_text(".d-head")
        assert "Временное управление" in head, head
        assert "не раскрыт" not in head.lower(), head
        assert not errors, errors
    finally:
        page.unroute(PENDING_URL)


def test_management_handover_card_shows_the_managing_company(page, base_url):
    """Тип «Передача в управление» (решение владельца 6 ноября 2026, птицефабрика
    «Островная»): управляющая компания — сторона карточки с ролью «Управляющая
    компания» на плашке и в шапке; продавца и «Не раскрыт» нет. Цена за акцию
    (`eco.price_per_share`) — строкой «Цена» на «Финансах» (другая карточка)."""
    card = {"id": "gtest-mgmt", "date": "2026-11-06",
            "title": "Птицефабрика «Тест» передана в управление «Тест-Управлению»",
            "ind": "Агро", "type": "Передача в управление", "status": "Закрыта",
            "kind": "management", "buyer_name": "ООО «Тест-Управление»",
            "asset": "управление птицефабрикой «Тест»",
            "src": [["источник", "https://example.invalid/mgmt"]],
            "eco": {"sum": "—", "share": "—", "val": "—", "target_fin": "—", "fin": "—",
                    "rationale": "—", "context": "—", "finadv": "—"},
            "law": {"struct": "Все акции остаются у собственника, передано только управление.",
                    "appr": "—", "adv": [], "terms": "—"},
            "pending_since": "2026-11-06T00:00:00+00:00"}
    offer = {"id": "gtest-offer", "date": "2026-11-06",
             "title": "«Тест-Покупатель» собирается купить до 100% «Тест-Сервиса»",
             "ind": "ИТ и интернет", "type": "M&A", "status": "Обсуждается",
             "buyer_name": "«Тест-Покупатель»", "seller": "Акционеры «Тест-Сервиса»",
             "asset": "акции «Тест-Сервиса»",
             "src": [["источник", "https://example.invalid/offer"]],
             "eco": {"sum": "Не раскрыта", "share": "—", "val": "—", "target_fin": "—",
                     "fin": "Оплата деньгами.", "price_per_share": "993,05 ₽ за акцию",
                     "rationale": "—", "context": "—", "finadv": "—"},
             "law": {"struct": "Добровольное предложение всем акционерам.", "appr": "—", "adv": [], "terms": "—"},
             "pending_since": "2026-11-06T00:00:00+00:00"}
    serve_pending(page, [card, offer])
    errors = []
    try:
        page.on("pageerror", lambda e: errors.append(str(e)))
        visit(page, base_url, "#/preview/gtest-mgmt")
        page.wait_for_timeout(900)
        roles = page.eval_on_selector_all(
            ".deal-plate .dp-party", "els => els.map(el => el.innerText.toUpperCase())")
        assert any("УПРАВЛЯЮЩАЯ КОМПАНИЯ" in r and "ТЕСТ-УПРАВЛЕНИЕ" in r for r in roles), roles
        assert any("АКТИВ ПОД УПРАВЛЕНИЕМ" in r for r in roles), roles
        assert not any(w in r for r in roles for w in ("ПРОДАВЕЦ", "ПОКУПАТЕЛЬ", "НЕ РАСКРЫТ")), roles
        head = page.inner_text(".d-head")
        assert "Тест-Управление" in head and "Передача в управление" in head, head
        assert "не раскрыт" not in head.lower(), head

        visit(page, base_url, "#/preview/gtest-offer")
        page.wait_for_timeout(900)
        plate = page.inner_text(".deal-plate")
        assert "Акционеры «Тест-Сервиса»" in plate, plate
        page.click('.lens button[data-l="fin"]')
        page.wait_for_timeout(500)
        fin = page.inner_text("#app")
        assert "993,05 ₽ за акцию" in fin, fin[:1500]
        assert not errors, errors
    finally:
        page.unroute(PENDING_URL)


def test_custody_deal_plate_has_no_seller_or_buyer_placeholder(page, base_url):
    """18 сентября 2026: владелец увидел черновик карточки «Ашана»
    (национализация/временное управление по указу президента) и написал
    прямо — «когда национализируют активы там нет покупателя и продавца, там
    только может быть предмет и бывший владелец и новый владелец... что за
    позор вообще находится в блоке «Команда сделки»?». Причина: `d.target`
    был проставлен, а `d.buyer`/`d.seller` — нет, и ветка `kindKey===
    "acquisition"` в `dealPlate()` честно, но неверно рисовала «Продавец: Не
    раскрыт» и «Покупатель: Не раскрыт» — таких ролей у указа о временном
    управлении нет вовсе. Починено новым `kindKey==="custody"`
    (`static/index.html`): роли «Временный управляющий»/«Актив под
    управлением», без «Продавца» вовсе. `g9ba426b0` (АО «Л.Е.В. Менеджмент»)
    и `gd835e8a5` («Ашан») — настоящие профили из базы, не выдуманные для
    теста."""
    card = {"id": "gtest-custody", "date": "2026-09-17",
            "title": "«Тест-Превью» в России передан во временное управление по указу Президента РФ",
            "ind": "Ритейл", "type": "M&A", "status": "Закрыта", "kind": "custody",
            "src": [["источник", "https://example.invalid/custody"]],
            "buyer": "g9ba426b0", "target": "gd835e8a5",
            "eco": {"sum": "—", "share": "Указ передает 100% ООО «Тест-Превью» во временное управление.",
                     "val": "—", "target_fin": "—", "fin": "—", "rationale": "—", "context": "—", "finadv": "—"},
            "law": {"struct": "Указ вступает в силу со дня опубликования.", "appr": "—", "adv": [], "terms": "—"},
            "pending_since": "2026-09-17T00:00:00+00:00"}
    serve_pending(page, [card])
    errors = []
    try:
        page.on("pageerror", lambda e: errors.append(str(e)))
        visit(page, base_url, "#/preview/gtest-custody")
        page.wait_for_timeout(900)
        # Смотрим именно на плашку «Структура сделки» (.dp-party), а не на
        # весь текст страницы: честная общая оговорка «цена и условия не
        # раскрыты» (sparseNoticeHtml) законно живет рядом и содержит
        # «раскрыты» — это не тот дефект, который здесь проверяется.
        # .dp-role — с CSS text-transform:uppercase, поэтому сверяем в
        # верхнем регистре.
        roles = page.eval_on_selector_all(
            ".deal-plate .dp-party", "els => els.map(el => el.innerText.toUpperCase())")
        assert any("ВРЕМЕННЫЙ УПРАВЛЯЮЩИЙ" in r for r in roles), \
            "плашка не называет управляющего своей ролью: %r" % roles
        assert not any("ПРОДАВЕЦ" in r for r in roles), \
            "нет продавца у национализации — а его все равно нарисовали: %r" % roles
        assert not any("НЕ РАСКРЫТ" in r for r in roles), \
            "выдуманная пустая роль вместо честного отсутствия покупателя/продавца: %r" % roles
        assert not errors, "pageerror при рендере плашки custody: %s" % errors
    finally:
        page.unroute(PENDING_URL)


def test_buyback_deal_plate_names_the_buyer_instead_of_not_disclosed(page, base_url):
    """Казначейский выкуп собственной доли (`gc816c617`, «Красная звезда»/
    Евгений Сибирцев, docs/card_parties.md «Казначейский выкуп общество
    собственной доли», 22 ноября 2026): покупатель и предмет — один и тот же
    профиль, но схема не разрешает один профиль сразу в `buyer` и `target`
    (`test_one_company_holds_one_role_in_a_deal`) — покупатель пуст не
    потому, что он не известен. Второе чтение нашло, что пост в канал уже
    чинили (`format_post.party_names`, флаг `buyer_is_target`), а плашка
    сайта («Структура сделки») молчавшая об этом ещё печатала «Покупатель:
    Не раскрыт» — прямое противоречие тому, что говорит пост. `g67fc5479` —
    настоящий профиль «Красная звезда» из базы, не выдуманный для теста."""
    card = {"id": "gtest-buyback", "date": "2026-11-13",
            "title": "«Тест-Превью» выкупила долю бывшего совладельца",
            "ind": "Финансовые услуги", "type": "M&A", "status": "Закрыта",
            "src": [["источник", "https://example.invalid/buyback"]],
            "target": "g67fc5479", "seller": "Иван Тестов", "buyer_is_target": True,
            "eco": {"sum": "3,5 млн ₽ (по оценке)", "share": "30% доли",
                     "val": "—", "target_fin": "—", "fin": "—", "rationale": "—", "context": "—", "finadv": "—"},
            "law": {"struct": "—", "appr": "—", "adv": [], "terms": "—"},
            "pending_since": "2026-11-13T00:00:00+00:00"}
    serve_pending(page, [card])
    errors = []
    try:
        page.on("pageerror", lambda e: errors.append(str(e)))
        visit(page, base_url, "#/preview/gtest-buyback")
        page.wait_for_timeout(900)
        roles = page.eval_on_selector_all(
            ".deal-plate .dp-party", "els => els.map(el => el.innerText.toUpperCase())")
        assert any("ВЫКУП СОБСТВЕННОЙ ДОЛИ" in r for r in roles), \
            "плашка не называет покупателя выкупом собственной доли: %r" % roles
        assert not any("НЕ РАСКРЫТ" in r for r in roles), \
            "известный покупатель (сама компания) напечатан как неизвестный: %r" % roles
        assert not errors, "pageerror при рендере плашки казначейского выкупа: %s" % errors
    finally:
        page.unroute(PENDING_URL)


def test_slow_load_hint_mentions_vpn(page, base_url):
    """Экран загрузки сразу объясняет возможную причину, а не просто крутится.

    Определить VPN из браузера нельзя, и плашка этого не утверждает: она
    напоминает, что сервер в России, и РЕКОМЕНДУЕТ выключить VPN. Просьба
    владельца 19 сентября 2026: показывать сразу, а не после нескольких
    секунд ожидания — на медленной сети именно первые секунды и решают,
    останется ли человек или уйдет, не поняв, почему сайт не открывается.
    """
    visit(page, base_url, "#/")
    html = page.evaluate("() => loadingHtml('карточка')")
    assert "VPN" in html
    assert "Росси" in html


def test_feed_is_ordered_by_deal_date_and_shows_no_added_label(page, base_url):
    """В ленте — дата первой новости о сделке, по ней же и порядок (владелец,
    3 октября 2026: «не дату добавления карты, а дату первой новости; не надо
    писать „добавлено“»). Это отменило решение 7 августа (дата публикации):
    с ним карточки архива, приехавшие одним днем, читались как новости этого
    дня. Что появилось недавно, видно по бейджу «Новое».
    """
    visit(page, base_url, "#/")
    page.wait_for_timeout(2500)
    got = page.evaluate("""() => {
      const items = unifiedFeedItems();
      const html = unifiedFeed()[0] || '';
      const m = html.match(/class="label num">([^<]+)</);
      return {dates: items.slice(0, 60).map(it => it.date), first: m ? m[1] : '',
              expected: fmtDate(items[0].date)};
    }""")
    assert got["first"], "в ленте нет даты"
    assert got["first"] == got["expected"], (got["first"], got["expected"])
    known = [d for d in got["dates"] if d != "unknown"]
    assert known == sorted(known, reverse=True), known[:12]
    feed = page.inner_text("#feedlist")
    assert "добавлено" not in feed.lower() and "дата сделки —" not in feed


def test_company_cards_align_their_divider(page, base_url):
    """Линия над цифрами — на одной высоте у всех карточек каталога.

    Раньше ее место определяли длина имени и длина описания, и ряд выглядел
    рваным: у «Сбербанка» описание в пять строк, у «Яндекса» — в три.
    """
    visit(page, base_url, "#/companies")
    page.wait_for_timeout(2500)
    tops = page.evaluate("""() => [...document.querySelectorAll('.co-card')].slice(0,24).map(c => {
      const n = c.querySelector('.co-nums');
      return Math.round(n.getBoundingClientRect().top - c.getBoundingClientRect().top);
    })""")
    assert len(tops) >= 12, "карточек компаний слишком мало для проверки"
    assert len(set(tops)) == 1, "линия стоит на разной высоте: %r" % sorted(set(tops))


def test_company_activity_names_what_it_counts(page, base_url):
    """«1 за год» не называло, чего именно один. Единица измерения склоняется."""
    visit(page, base_url, "#/companies")
    page.wait_for_timeout(2500)
    vals = page.evaluate("""() => [...document.querySelectorAll('.co-nums')].slice(0,40)
      .map(n => n.querySelector('.val').textContent.trim())""")
    assert vals, "не нашлось ни одной карточки компании"
    for v in vals:
        assert "за год" in v, "подпись активности потеряла период: %r" % v
        assert re.match(r"^\d+ (сделка|сделки|сделок) за год$", v), "неверное склонение: %r" % v
    # Правило склонения проверено на числах, которых может не быть на экране.
    for n, word in ((0, "сделок"), (1, "сделка"), (2, "сделки"), (5, "сделок"),
                    (11, "сделок"), (21, "сделка"), (22, "сделки"), (25, "сделок")):
        got = page.evaluate("n => plural(n,'сделка','сделки','сделок')", n)
        assert got == word, "plural(%d) = %r, ожидалось %r" % (n, got, word)


# ---------- замечания владельца с телефона (9 августа) ----------

def test_header_does_not_jump_while_scrolling(page, base_url):
    """Строка разделов зафиксирована, а не прячется при прокрутке.

    Раньше на главной шапка уезжала вверх, пока не проскроллено 55% экрана.
    С телефона это читается как дерганье: разделы то есть, то нет, и попасть
    по ним пальцем во время прокрутки нельзя. Владелец: «блоки сверху не
    должны дергаться вниз и вверх, они должны быть зафиксированы».
    """
    visit(page, base_url, "#/")
    tops = []
    for y in (0, 700, 1400, 300, 0):
        page.evaluate(f"window.scrollTo(0,{y})")
        page.wait_for_timeout(320)
        tops.append(page.evaluate(
            "() => Math.round(document.querySelector('.top').getBoundingClientRect().top)"))
    assert set(tops) == {0}, f"шапка ездит по вертикали при прокрутке: {tops}"


def test_scroll_to_feed_lands_below_fixed_header(page, base_url):
    """Этап 16, П5: прокрутка к ленте не прячет строку поиска под шапкой.

    Шапка `position:fixed` не занимает места в потоке, поэтому
    `feedAnchor.scrollIntoView()` (стрелка ↓ на герое, кнопка «Смотреть
    сделки») выравнивала верх #feed ровно по верху вьюпорта — то есть ПОД
    шапку. `scroll-margin-top` на #feed чинит это для того же
    programmatic-скролла, что и для якорных ссылок браузера.
    """
    visit(page, base_url, "#/")
    try:
        page.click(".hs-cue", force=True)
        page.wait_for_timeout(900)
        feed_top = page.evaluate("document.getElementById('feed').getBoundingClientRect().top")
        header_bottom = page.evaluate("document.querySelector('.top').getBoundingClientRect().bottom")
        assert feed_top >= header_bottom, (
            f"лента прячется под шапкой: верх ленты {feed_top}, низ шапки {header_bottom}")
    finally:
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(300)


def test_hero_dots_do_not_sit_on_the_text_on_short_screens(browser, base_url):
    """Точки слайдера не ложатся на текст на невысоком экране.

    В браузере телеграма высота окна около 640px — текст доходил до точек,
    и подпись читалась сквозь кружки (скриншот владельца 9 августа). С 12
    октября 2026 на телефоне точки стоят в потоке между абзацем и кнопкой —
    проверяем, что они не наезжают ни на абзац, ни на кнопку.
    """
    ctx = browser.new_context(viewport={"width": 393, "height": 640})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/", wait_until="networkidle")
        pg.wait_for_timeout(2200)
        gaps = pg.evaluate("""() => {
          const p = document.querySelector('.hs-slide.on .hs-in p').getBoundingClientRect();
          const d = document.querySelector('.hs-dots').getBoundingClientRect();
          const b = document.querySelector('.hs-bar').getBoundingClientRect();
          return [Math.round(d.top - p.bottom), Math.round(b.top - d.bottom)];
        }""")
        assert min(gaps) >= 0, f"точки слайдера наезжают на абзац или кнопку ({gaps})"
        # И ничего не обрезано на полуслове: приписка на низком экране скрыта целиком.
        clipped = pg.evaluate("""() => {
          const s = document.querySelector('.hs-slide.on');
          const inr = s.querySelector('.hs-in').getBoundingClientRect();
          return [...s.querySelectorAll('h1,p,.hs-cta')]
            .filter(n => { const r = n.getBoundingClientRect();
                           return r.width > 0 && r.bottom > inr.bottom + 1; })
            .map(n => n.className || n.tagName);
        }""")
        assert not clipped, f"обрезано по нижней границе: {clipped}"
    finally:
        ctx.close()


def test_hero_assistant_hint_is_one_question_that_fits_the_phone(browser, base_url):
    """Подсказка в поле ассистента на первом экране — один вопрос, и он
    виден целиком; пустое поле с кнопкой «Спросить ИИ» задает именно его.

    Скриншот владельца 7 октября 2026: на телефоне в поле стояло «Спросите:
    кто сопровождал сделки? ка» — вторая половина подсказки обрезалась на
    полуслове. «Концовку „ка“ не должно быть видно». В тот же день вопрос
    сменился на «Чем полезен Компас?» (около 172 px при 226 px места на
    320 px): человек, который ничего не пишет и нажимает «Спросить ИИ»,
    получает рассказ о сервисе. «Чем может быть полезен Компас?» (272 px) не
    влез, а шрифт подсказки владелец уменьшать не велел. Ширину меряем
    шрифтом самого поля.
    """
    for width in (320, 360, 390, 1280):
        ctx = browser.new_context(viewport={"width": width, "height": 800})
        try:
            pg = ctx.new_page()
            pg.goto(base_url + "/#/", wait_until="networkidle")
            pg.wait_for_selector("#heroq", state="attached")
            fit = pg.evaluate("""() => {
              const i = document.getElementById('heroq'), cs = getComputedStyle(i);
              const c = document.createElement('canvas').getContext('2d');
              c.font = cs.font;
              return {text: i.placeholder,
                      need: c.measureText(i.placeholder).width,
                      room: i.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)};
            }""")
            assert fit["text"] == "Чем полезен Компас?", fit
            assert fit["need"] <= fit["room"], (width, fit)
            if width == 390:
                pg.evaluate("document.getElementById('herogo').click()")
                pg.wait_for_function("location.hash === '#/assistant' && "
                                     "document.body.innerText.includes('инвестконсультанты')", timeout=15000)
        finally:
            ctx.close()


def test_agreement_privacy_and_consent_are_published(page, base_url):
    """Владелец 16 октября 2026: «обнови наши соглашения и политики, сделай
    их не черновым вариантом, а нормальным, и опубликуй» (сняты были
    7 октября до вычитки). Ссылки снова в подвале, три страницы открываются,
    в них реквизиты оператора из выписки ЕГРЮЛ и нет следов черновика."""
    visit(page, base_url, "#/")
    links = page.evaluate("""() => [...document.querySelectorAll('footer a')]
      .filter(a => a.offsetParent !== null).map(a => a.textContent.trim())""")
    assert "Пользовательское соглашение" in links, links
    assert "Политика обработки персональных данных" in links, links
    for kind, title in (("terms", "Пользовательское соглашение"),
                        ("privacy", "Политика обработки персональных данных"),
                        ("consent", "Согласие на обработку персональных данных")):
        visit(page, base_url, f"#/legal/{kind}")
        page.wait_for_selector(".legal-page", timeout=10000)
        assert page.inner_text("#app h1").strip() == title
        text = page.inner_text(".legal-page")
        assert "1267700327520" in text and "9707061685" in text, kind
        assert "projectzarya@yandex.ru" in text, kind
        assert not re.search(r"черновик|заполнит владелец|\[", text, re.I), kind
    visit(page, base_url, "#/legal/terms")
    terms = page.inner_text(".legal-page")
    assert "1334" in terms and "автоматически собирать" in terms


def test_registration_asks_for_a_separate_consent(page, base_url):
    """Согласие на обработку данных — отдельной галочкой (152-ФЗ с 1 сентября
    2025: согласие не смешивается с другими документами); без нее форма не
    отправляется. Соглашение — строкой со ссылкой под кнопкой."""
    visit(page, base_url, "#/account")
    page.click("#toRegister")
    box = page.locator("#regConsent")
    assert box.count() == 1 and not box.is_checked()
    assert box.get_attribute("required") is not None
    form = page.inner_text("#registerForm")
    assert "согласие на обработку персональных данных" in form
    assert "Пользовательское соглашение" in form
    assert page.locator('#registerForm a[href="#/legal/consent"]').count() == 1
    assert page.locator('#registerForm a[href="#/legal/terms"]').count() == 1


def test_cookie_note_shows_once_and_does_not_break_a_phone(browser, base_url):
    """Плашка о cookie (16 октября 2026): при первом визите — внизу экрана, со
    ссылкой на политику и кнопкой «Понятно»; после нажатия не появляется
    снова (localStorage). На 360/390 не шире экрана, не наезжает на шапку и
    занимает не больше четверти высоты; в печать не идет; на экране
    ассистента (внизу поле ввода) скрыта."""
    for width in (360, 390, 1280):
        ctx = browser.fresh_context(viewport={"width": width, "height": 740 if width < 700 else 900},
                                    is_mobile=width < 700, has_touch=width < 700)
        try:
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            pg.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
            pg.goto(base_url + "/#/", wait_until="networkidle")
            note = pg.locator("#cookieNote")
            note.wait_for(state="visible", timeout=10000)
            text = note.inner_text()
            assert "cookie" in text and "Яндекс Метрику" in text, text
            assert note.locator('a[href="#/legal/privacy"]').count() == 1
            box = note.bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, box)
            assert box["y"] > 70, (width, box)                     # ниже шапки
            assert box["height"] <= 0.25 * pg.viewport_size["height"], (width, box)
            assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            pg.emulate_media(media="print")
            assert not note.is_visible(), "плашка попала бы в печать"
            pg.emulate_media(media="screen")
            if width == 390:
                pg.goto(base_url + "/#/assistant", wait_until="networkidle")
                pg.wait_for_timeout(500)
                assert not note.is_visible(), "на экране ассистента плашка закрыла бы поле ввода"
                pg.goto(base_url + "/#/", wait_until="networkidle")
            pg.click("#cookieOk")
            assert pg.locator("#cookieNote").count() == 0
            pg.reload(wait_until="networkidle")
            pg.wait_for_timeout(500)
            assert pg.locator("#cookieNote").count() == 0, "плашка вернулась после «Понятно»"
            assert not errors, errors[:3]
        finally:
            ctx.close()


def test_cookie_note_survives_blocked_storage(browser, base_url):
    """Хранилище недоступно (приватный режим, запрет сайта) — сайт не падает,
    плашка видна и закрывается до конца визита."""
    ctx = browser.fresh_context()
    try:
        ctx.add_init_script("""Object.defineProperty(window, 'localStorage',
            {get(){ throw new Error('blocked'); }});""")
        pg = ctx.new_page()
        crashes = []
        pg.on("pageerror", lambda e: crashes.append(str(e)))
        pg.goto(base_url + "/#/", wait_until="networkidle")
        pg.locator("#cookieNote").wait_for(state="visible", timeout=10000)
        assert not [c for c in crashes if "cookie" in c.lower() or "kx_cookie" in c], crashes
        pg.click("#cookieOk")
        assert pg.locator("#cookieNote").count() == 0
    finally:
        ctx.close()


def test_first_comment_asks_a_separate_consent_to_show_the_name(browser, base_url):
    """Имя автора комментария видно всем — согласие на это отдельное (ст. 10.1
    152-ФЗ, 16 октября 2026). Под первым комментарием галочка со ссылкой на
    текст согласия; без нее комментарий не уходит; после первого согласия
    галочки больше нет. Обсуждение под сделкой сейчас выключено
    (COMMENTS_ENABLED), поэтому блок монтируется вручную."""
    ctx = browser.new_context(viewport={"width": 390, "height": 900}, is_mobile=True, has_touch=True)
    try:
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        email = f"comment-{uuid.uuid4().hex[:10]}@ui.test"
        r = pg.request.post(base_url + "/api/auth/register",
                            data={"email": email, "password": "secret123", "full_name": "Анна Тестова"})
        assert r.status == 200, r.text()
        pg.goto(base_url + "/#/legal/comments", wait_until="networkidle")
        pg.wait_for_selector(".legal-page")
        assert pg.inner_text("#app h1").strip() == "Согласие на показ имени в комментариях"
        assert "10.1" in pg.inner_text(".legal-page")
        deal = f"gtest-ui-{uuid.uuid4().hex[:6]}"
        mount = """async (deal) => { document.getElementById('app').insertAdjacentHTML('beforeend',
                   '<div class="comments" id="comments-mount"></div>'); await mountComments(deal); }"""
        pg.evaluate(mount, deal)
        box = pg.locator("#commentNameConsent")
        assert box.count() == 1 and not box.is_checked()
        label = pg.inner_text(".comment-consent")
        assert "Согласен, чтобы рядом с моим комментарием показывались мои имя и фамилия" in label
        assert pg.locator('.comment-consent a[href="#/legal/comments"]').count() == 1
        pg.fill("#commentBody", "Кто консультировал покупателя?")
        pg.click("#commentSend")
        pg.wait_for_timeout(400)
        assert pg.locator("#commentErr").is_visible()
        assert pg.evaluate(f"fetch('/api/deals/{deal}/comments').then(r=>r.json())") == []
        box.check()
        pg.click("#commentSend")
        pg.wait_for_function(f"document.querySelectorAll('.comment-item').length === 1", timeout=10000)
        assert "Анна Тестова" in pg.inner_text(".comment-item")
        assert pg.locator("#commentNameConsent").count() == 0, "галочку спросили второй раз"
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        assert not errors, errors[:3]
    finally:
        ctx.close()


def test_deal_tab_sections_sit_in_their_own_boxes(page, base_url):
    """Владелец 16 октября 2026: «верни прямоугольники во вкладках Обзор,
    Экономист, Юрист как раньше были» — каждый раздел вкладки в своей рамке
    (как .fact в первой версии карточки), абзацы — во всю ширину."""
    import json as _json
    base = _json.loads(Path("static/data/deals_promoted.json").read_text(encoding="utf-8"))
    ids = {d["id"] for d in base["deals"]}
    # Petropavlovsk/УГМК: все три вкладки заполнены (сумма, оценка, контекст,
    # согласования, юристы).
    deal_id = "g3cc2009d" if "g3cc2009d" in ids else base["deals"][0]["id"]
    visit(page, base_url, "#/deal/" + deal_id)
    page.wait_for_selector("#facts", timeout=15000)
    for lens in ("fin",):
        if not page.locator(f'[data-l="{lens}"]').count():
            continue
        page.click(f'[data-l="{lens}"]')
        page.wait_for_timeout(500)
        rows = page.evaluate("""() => [...document.querySelectorAll('#facts .spec-row')].map(r => {
            const s = getComputedStyle(r);
            return {border: s.borderTopWidth, bg: s.backgroundColor, label: r.querySelector('.label').textContent};
        })""")
        assert rows, lens
        for r in rows:
            assert r["border"] == "1px" and r["bg"] == "rgb(255, 255, 255)", (lens, r)


def test_company_all_deals_expands_in_place_without_a_modal(page, base_url):
    """«Все сделки» на странице компании раскрываются списком, а не окном.

    Модальное окно на компьютере превращалось в узкую коробку посреди
    широкого экрана («на компьютере выглядит ужасно» — владелец). Заодно
    уходит риск из CLAUDE.md: диалог живет вне `#app`, переживает смену
    экрана и молча перехватывает клики.
    """
    visit(page, base_url, "#/companies/yandex")
    page.wait_for_timeout(600)
    assert page.evaluate("() => document.getElementById('companyDealsAll').innerHTML.length") == 0
    page.click("#openCompanyDeals")
    page.wait_for_timeout(500)
    state = page.evaluate("""() => ({
      rows: document.querySelectorAll('#companyDealsAll .deal-list-item').length,
      modal: !!document.querySelector('.dialog-backdrop'),
      label: document.getElementById('openCompanyDeals').textContent.trim(),
    })""")
    assert not state["modal"], "список все еще открывается модальным окном"
    assert state["rows"] >= 3, f"в раскрытом списке всего {state['rows']} строк"
    assert "Свернуть" in state["label"]
    page.click("#openCompanyDeals")
    page.wait_for_timeout(350)
    assert page.evaluate("() => document.getElementById('companyDealsAll').innerHTML.length") == 0


def test_section_row_starts_from_the_first_item(page, base_url):
    """Строка разделов не уезжает вбок, пряча начало списка.

    `mark()` центрировал активный пункт — шесть разделов занимают 561px при
    238px видимых, и на «Консультантах» центрирование прокручивало строку на
    216px: «Сделки» и «Компании» уходили под логотип. Владелец прислал ровно
    эти экраны. Теперь прокрутка минимальная — только если пункт не виден.
    """
    page.set_viewport_size({"width": 393, "height": 852})
    try:
        for hash_ in ("#/", "#/companies"):
            visit(page, base_url, hash_)
            page.wait_for_timeout(500)
            left = page.evaluate("() => Math.round(document.querySelector('.top nav').scrollLeft)")
            assert left == 0, f"{hash_}: строка разделов прокручена на {left}px"
        # На дальнем разделе прокрутка допустима, но минимальная — не в конец.
        visit(page, base_url, "#/advisors")
        page.wait_for_timeout(500)
        left = page.evaluate("() => Math.round(document.querySelector('.top nav').scrollLeft)")
        assert left < 120, f"строка уехала на {left}px ради активного пункта"
    finally:
        page.set_viewport_size({"width": 1280, "height": 1000})


def test_web_search_failure_does_not_blame_missing_variables(page, base_url):
    """Сообщение о сбое не называет причину, которой не проверяло.

    Стояло «поиск включится, когда будут заданы YANDEX_API_KEY и
    YANDEX_FOLDER_ID» — и владелец увидел это при ЗАДАННЫХ переменных
    (живой /api/ask в тот же день отвечал за 26,7 с). Человек пошел чинить
    то, что не сломано. Теперь фронтенд спрашивает /health и говорит правду.
    """
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert "включится, когда в переменных приложения" not in html
    assert "не ответил вовремя" in html and '"/health"' in html


def test_deal_team_is_grouped_by_side_without_duplicate_firms(page, base_url):
    """Замечания владельца 31 августа 2026 на карточке MBO «ВымпелКома»
    (g64a94e27): «два раза АЛРУД» и «юридический и финансовый сливаются —
    надо поделить на стороны». Команда сделки группируется по сторонам,
    одна фирма на одной стороне показывается один раз, финансовый
    консультант стоит рядом с юридическим той же стороны."""
    visit(page, base_url, "#/deal/g64a94e27")
    page.wait_for_selector(".team")
    # text_content, а не inner_text: заголовки колонок набраны капителью через CSS
    team = page.locator(".team").text_content()
    assert "Со стороны покупателя" in team and "Со стороны продавца" in team
    assert len(re.findall(r"АЛРУД|ALRUD", team)) == 1, team
    seller_col = next(c for c in page.locator(".team-col").all() if "продавца" in c.text_content())
    seller_text = seller_col.text_content()
    assert "АЛРУД" in seller_text and "Aspring Capital" in seller_text, seller_text
    assert "юридический" in seller_text.lower() and "финансовый" in seller_text.lower()
    # плашка темы объясняет, что это за кнопка
    chips = page.locator(".theme-chips").text_content()
    assert "Еще сделки этого же типа" in chips and "→" not in chips
    # условия сделки — на «Обзоре» (с 28 октября 2026): наш текст без «как предполагал „Ъ“»
    law = page.inner_text("#app")
    assert "как и предполагал" not in law.lower()
    # Фраза об обратном выкупе — наша, в любой редакции (вычитка 3 ноября 2026
    # переписала «Сделка не предусматривает соглашений об обратном выкупе»).
    assert re.search(r"обратн\w+\s+выкуп", law.lower()), law[:400]
    assert "замещающие" not in law


def test_firm_page_reads_the_advised_side_from_context(page, base_url):
    """Владелец 5 сентября 2026 на странице Nextons: «Продавец 4, Покупатель 4,
    еще у 10 сделок сторона не названа — это странно, неужели из контекста
    не понятно, с какой стороны они были?» Понятно: в пояснении стояло «за
    продавца», «консультировала Ingka», «консультант эмитента» — но страница
    фирмы читала только текст роли, своим узким правилом. Теперь сторона
    считается тем же advSide, что и «Команда сделки» на карточке: роль,
    имена сторон сделки (с псевдонимами профиля) и пояснение — а у IPO,
    выкупа и привлечения средств есть третий ответ, «сама компания».
    Замер по всем 229 парам фирма-сделка: известная сторона 134 → 205,
    у Nextons неизвестных 10 → 3 (у тех трех источник действительно молчит)."""
    visit(page, base_url, "#/advisors/nextons")
    page.wait_for_selector(".an-card")
    card = next(c for c in page.locator(".an-card").all() if "Чей консультант" in c.text_content())
    text = card.text_content()
    rows = {r.locator(".an-key").text_content(): int(r.locator(".an-val").text_content())
            for r in card.locator(".an-row").all()}
    # С 3 октября 2026 консультант акционера покупателя (Ситибанк) — «Иные
    # стороны сделки», а не «Покупатель»: у Nextons покупателей четыре.
    assert rows.get("Покупатель", 0) >= 4 and rows.get("Продавец", 0) >= 5, rows
    assert rows.get("Иные стороны сделки", 0) >= 1, rows
    assert any(k.startswith("Таргет") for k in rows), rows
    m = re.search(r"Еще у (\d+) сдел", text)
    assert m and int(m.group(1)) <= 3, text
    assert "сторона не названа" not in text and "известно только" not in text, text
    # Та же сторона на карточке: «консультировала Ingka» — продавца, Иванян — покупателя
    visit(page, base_url, "#/deal/g4f1b5909")
    page.wait_for_selector(".team")
    cols = {c.locator(".team-kind").text_content(): c.text_content() for c in page.locator(".team-col").all()}
    assert "Nextons" in cols.get("Со стороны продавца", ""), cols
    assert "Иванян" in cols.get("Со стороны покупателя", ""), cols
    # IPO: эмитент — «сама компания», банки-организаторы — своя колонка, не «не уточнена»
    visit(page, base_url, "#/deal/g6206d0f7")
    page.wait_for_selector(".team")
    cols = {c.locator(".team-kind").text_content(): c.text_content() for c in page.locator(".team-col").all()}
    # Nextons снят с карточки вычиткой 3 ноября 2026 (источник не подтвердил);
    # колонка организаторов остается, «не уточнена» не появляется.
    assert "VERBA" in cols.get("Со стороны организаторов и кредиторов", ""), cols
    assert "Сторона не уточнена" not in cols, cols
    # Финансирование: подпись колонки — по типу сделки, «(не кредитор)» — не кредитор
    visit(page, base_url, "#/deal/ga46c5b15")
    page.wait_for_selector(".team")
    cols = {c.locator(".team-kind").text_content(): c.text_content() for c in page.locator(".team-col").all()}
    # Orion консультировал ВТБ, а ВТБ здесь ОРГАНИЗАТОР размещения, не
    # инвестор («ВТБ выступил организатором размещения, а не кредитором» —
    # слова самой карточки). До 21 сентября 2026 строка ждала «Со стороны
    # инвестора» и была зеленой по ошибке в данных: ВТБ стоял в `buyer`.
    # Ссылку сняло чтение аудита, и проверка сразу перестала сходиться —
    # так и задумано. Заодно нашлось, что имена организаторов и кредиторов
    # advSide не знал вовсе (поля стороны у них нет, они названы только в
    # `eco.finadv`), поэтому пояснение «на стороне ВТБ» не с чем было
    # сверить. Замер после починки: из 362 пар консультант-сделка сторона
    # уточнилась у 6, все шесть — настоящие организаторы размещения.
    assert "Orion" in cols.get("Со стороны организаторов и кредиторов", ""), cols
    assert "ККМП" in cols.get("Со стороны получателя финансирования", ""), cols
    assert "Со стороны покупателя" not in cols, cols


def test_feed_search_suggests_by_first_letters_and_hides_filters_behind_a_button(page, base_url):
    """Просьба владельца 31 августа 2026: «предлагать должно по первым
    буквам», а категории — за кнопкой «Фильтры», а не на виду.
    3 сентября 2026: «в разделе сделок пусть поиск ищет именно по сделкам,
    а в разделе компаний именно по компаниям» — над лентой подсказки только
    из карточек сделок (и уводят на карточку), в каталоге — только профили."""
    visit(page, base_url, "#/deals")
    page.wait_for_selector("#feedq")
    assert page.inner_text("#advtoggle").strip() == "Фильтры"
    page.fill("#feedq", "Магн")
    page.wait_for_selector("#feedac .ac-item", timeout=5000)
    items = [x.inner_text() for x in page.locator("#feedac .ac-item").all()]
    # Подпись справа («сделка · дата»), а не весь текст: в заголовке сделки
    # слово «компания» встречается само по себе.
    notes = [x.inner_text() for x in page.locator("#feedac .ac-note").all()]
    assert notes and all(n.startswith("сделка") for n in notes), notes
    assert any("Магнит" in x for x in items), items
    assert len(items) <= 6
    # подсказки рисуются поверх ленты, а не под ней
    z = page.evaluate("getComputedStyle(document.querySelector('.feed-search')).zIndex")
    assert z not in ("auto", "0"), z
    page.locator("#feedac .ac-item").first.dispatch_event("mousedown")
    page.wait_for_timeout(500)
    h = page.evaluate("location.hash")
    assert h.startswith("#/deal/") and "undefined" not in h, h
    assert not page.crashes

    visit(page, base_url, "#/companies")
    page.wait_for_selector("#coq")
    try:
        page.fill("#coq", "Магн")
        page.wait_for_selector("#coac .ac-item", timeout=5000)
        items = [x.inner_text() for x in page.locator("#coac .ac-item").all()]
        assert items and any("Магнит" in x for x in items), items
        assert not any("сделка ·" in x for x in items), items  # это компании, не карточки сделок
        assert not any(re.search(r"(?<!\d)0 сделок", x) for x in items), items  # без сделок — «компания», а не «0 сделок» («10 сделок» — не оно)
        assert any("Магнит" in x and "сделок" in x for x in items), items  # id компании — ключ словаря, не поле профиля
        page.locator("#coac .ac-item").first.dispatch_event("mousedown")
        page.wait_for_timeout(500)
        h = page.evaluate("location.hash")
        assert h.startswith("#/companies/") and "undefined" not in h, h
    finally:
        # `coQuery` — глобальная переменная, хешем не сбрасывается (см. урок
        # «переход по хешу — не перезагрузка страницы для теста»).
        page.evaluate("coQuery = ''")
    assert not page.crashes


def test_company_cards_on_a_phone_keep_the_group_badge_inside_the_card(browser, base_url):
    """«Кривой формат» (владелец, 31 августа 2026, список компаний с телефона):
    бейдж «Группа компаний» стоял вне потока и срезался верхом карточки, а
    фиксированные высоты имени и описания оставляли пустые дыры в одной
    колонке. Проверяем на узком экране: бейдж внутри карточки целиком, имя
    из одной строки не тянет 60px, переполнения нет.

    Карточка берется по признаку «есть бейдж «Группа»», а не по имени
    компании: сортировка «по активности» зависит от числа сделок, а оно
    меняется по мере правок базы (21 сентября 2026 — очередная точная
    привязка стороны сдвинула первое место с «Сбербанка» на «Росимущество»,
    у которого бейджа нет). Порядок компаний — не то, что этот тест обязан
    держать неизменным; неизменным должен остаться макет карточки с бейджем,
    кто бы ею ни оказался."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base_url + "/#/companies", wait_until="networkidle")
        pg.wait_for_selector(".co-card")
        pg.wait_for_timeout(700)
        card = pg.locator(".co-card:has(.co-group-badge)").first
        badge = card.locator(".co-group-badge")
        assert badge.count() == 1, "ни одна из показанных карточек не оказалась группой"
        cb, bb = card.bounding_box(), badge.bounding_box()
        assert bb["y"] >= cb["y"] and bb["y"] + bb["height"] <= cb["y"] + cb["height"], (cb, bb)
        assert bb["x"] + bb["width"] <= cb["x"] + cb["width"]
        h3 = card.locator("h3").bounding_box()
        assert h3["height"] < 45, f"имя в одну строку занимает {h3['height']}px — фиксированная высота осталась"
        actions = card.locator(".co-actions").bounding_box()
        assert actions["height"] < 45, "кнопки должны стоять в ряд, а не столбиком"
        labels = [x.text_content() for x in card.locator(".co-nums .label").all()]
        for x in card.locator(".co-nums .label").all():
            assert x.bounding_box()["height"] < 22, f"подпись {x.text_content()!r} переносится на две строки"
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        assert not errors
    finally:
        ctx.close()


def test_deal_lenses_split_advisors_by_kind(page, base_url):
    """«В экономисте надо делать финансовых консультантов, в юристе
    юридических; если нажать юриста, то Алор брокера нет — надо чтобы
    соответствовало» (владелец, 31 августа 2026). Один список на карточку,
    по вкладкам — по виду консультанта, а не по полю, где он лежал."""
    visit(page, base_url, "#/deal/g64a94e27")
    # «Обзор» (с 28 октября 2026 вкладки «Юрист» нет): команда сделки по сторонам — и юристы, и финансисты
    law = page.locator("#app").text_content()
    assert "LEVEL Legal Services" in law and "АЛРУД" in law
    assert "Aspring Capital" in law and "Алор брокер" in law
    page.click(".lens [data-l='fin']")
    page.wait_for_timeout(400)
    eco = page.locator("#facts").text_content()
    # «Финансы» — только деньги (владелец, 28 октября 2026): консультанты любого вида — в «Команде сделки» на «Обзоре»
    assert "Aspring Capital" not in eco and "LEVEL Legal" not in eco, "консультанты попали в «Финансы»"
    # юридическая фирма у экономиста может встретиться только в списке источников, не в показателях
    assert "Юридический консультант" not in eco


# Даты — от РЕАЛЬНОГО "сейчас", а не зашитая дата: раньше здесь стояла
# буквальная строка "2026-09-03T08:00:00", и тест ломался сам собой, как
# только настенное время переваливало за полночь этой даты (группа
# "сегодня" превращалась в "вчера" без единой правки продукта или данных).
_STUB_TODAY = datetime.utcnow().strftime("%Y-%m-%dT08:00:00")
_STUB_TODAY_PLUS5S = datetime.utcnow().strftime("%Y-%m-%dT08:00:05")
_STUB_EARLIER = (datetime.utcnow() - timedelta(days=14)).strftime("%Y-%m-%dT08:00:00")

THREADS_STUB = json.dumps([
    {"id": 1, "title": "Сделки Сбербанка за 2025 год", "context_type": "general",
     "context_id": None, "updated_at": _STUB_TODAY},
    {"id": 2, "title": "Кто консультировал Ленту", "context_type": "general",
     "context_id": None, "updated_at": _STUB_EARLIER},
])


THREAD_STUB = json.dumps({
    "id": 1, "title": "Сделки Сбербанка за 2025 год", "context_type": "general", "context_id": None,
    "messages": [
        {"role": "user", "body": "Что покупал Сбербанк в 2025 году?", "mode": "base",
         "created_at": _STUB_TODAY},
        {"role": "assistant", "body": "В базе «Компаса» за 2025 год — три сделки Сбербанка.",
         "mode": "base", "created_at": _STUB_TODAY_PLUS5S},
    ],
})


def _assistant_page(browser, base_url, width, height=844, signed_in=False, threads=None):
    """Отдельный контекст под экран ассистента: у страницы два состояния шапки
    (гость и вошедший) и своя раскладка на каждой ширине. Историю диалогов
    подменяем ответом сервера: без ключей к модели /api/ask диалоги не пишет,
    и живого списка в тестах взяться неоткуда."""
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              is_mobile=width < 700, has_touch=width < 700)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    pg.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
    if signed_in:
        email = f"chat-{uuid.uuid4().hex[:10]}@ui.test"
        r = pg.request.post(base_url + "/api/auth/register",
                            data={"email": email, "password": "secret123", "full_name": "Артем Тест"})
        assert r.status == 200, r.text()
    if threads is not None:
        pg.route("**/api/assistant/threads", lambda route: route.fulfill(
            status=200, content_type="application/json", body=threads))
        pg.route("**/api/assistant/threads/*", lambda route: route.fulfill(
            status=200, content_type="application/json", body=THREAD_STUB))
    pg.goto(base_url + "/#/assistant", wait_until="networkidle")
    pg.wait_for_selector("#chatShell")
    pg.wait_for_timeout(700)
    return ctx, pg, errors


def test_assistant_is_a_two_column_workspace_on_the_desktop(browser, base_url):
    """Партнер 3 сентября 2026: «сейчас это довольно поганое окошко на одной
    странице… сделать как в клоде/чат гпт, с диалогами слева». На компьютере
    раздел занимает весь экран: слева панель диалогов, справа лента и поле
    ввода; футера на этой странице нет (он мешал бы ленте), но на соседних
    экранах он обязан остаться."""
    ctx, pg, errors = _assistant_page(browser, base_url, 1280, 1000)
    try:
        side = pg.locator(".chat-side").bounding_box()
        main = pg.locator(".chat-main").bounding_box()
        assert side and main, "панель диалогов или лента не отрисовались"
        assert side["x"] + side["width"] <= main["x"] + 1, "колонки наложились друг на друга"
        assert side["height"] > 400 and main["height"] > 400, "рабочее место не во всю высоту"
        assert pg.locator("#newThread").is_visible(), "кнопки «Новый диалог» не видно в панели"
        assert not pg.locator("footer").is_visible(), "футер занимает место у полноэкранной ленты"
        # Прокручивается лента, а не вся страница.
        assert pg.evaluate("getComputedStyle(document.getElementById('chatbox')).overflowY") == "auto"
        assert pg.evaluate(
            "document.documentElement.scrollHeight - window.innerHeight") <= 2, "страница выше окна"
        # Плашка сравнения компаний висит внизу экрана (position:fixed) и на
        # обычной странице просто лежит поверх ее конца — здесь конец страницы
        # это поле ввода, и она накрыла бы его целиком.
        pg.evaluate("localStorage.setItem('kompas_compare_companies_v1',"
                    " JSON.stringify(Object.keys(COMPANIES).slice(0,2)))")
        pg.reload(wait_until="networkidle")
        pg.wait_for_timeout(1200)
        tray = pg.locator(".compare-tray")
        assert tray.count() == 0 or not tray.is_visible(), "плашка сравнения накрыла поле ввода"
        pg.fill("#q", "проверка")
        assert pg.input_value("#q") == "проверка", "в поле ввода не напечатать"
        # Уходим с раздела — футер и плашка возвращаются, класс страницы снят.
        pg.goto(base_url + "/#/companies", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        assert pg.locator("footer").is_visible(), "футер не вернулся на соседнем экране"
        assert pg.locator(".compare-tray").is_visible(), "плашка сравнения не вернулась"
        assert not pg.evaluate("document.body.classList.contains('chat-page')")
        assert not errors, errors
    finally:
        ctx.close()


@pytest.mark.parametrize("width", (360, 390))
def test_assistant_on_the_phone_is_one_column_with_a_drawer(browser, base_url, width):
    """На телефоне колонка одна, список диалогов — выдвижной ящик по кнопке
    «Диалоги». Закрытое и открытое состояния меряем ОБА (скрытые состояния
    проверяются отдельно): ящик не должен уметь толкать страницу вбок."""
    ctx, pg, errors = _assistant_page(browser, base_url, width, 780)
    try:
        over = lambda: pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth")
        side = pg.locator(".chat-side").bounding_box()
        assert side and side["x"] < -10, f"панель не спрятана за краем (x={side['x'] if side else None})"
        assert over() == 0, f"{width}px: горизонтальное переполнение при закрытом ящике"
        pg.click("#chatBurger")
        pg.wait_for_timeout(500)
        side = pg.locator(".chat-side").bounding_box()
        assert side and side["x"] >= -1, "ящик не выехал"
        assert pg.locator("#newThread").is_visible(), "в ящике не видно «Новый диалог»"
        assert over() == 0, f"{width}px: горизонтальное переполнение при открытом ящике"
        pg.click("#chatSideClose")
        pg.wait_for_timeout(500)
        side = pg.locator(".chat-side").bounding_box()
        assert side and side["x"] < -10, "ящик не закрылся"
        assert not errors, errors
    finally:
        ctx.close()


def test_assistant_guest_is_invited_to_sign_in_instead_of_the_thread_list(browser, base_url):
    """Гостю сохранять нечего — на месте списка диалогов приглашение войти."""
    ctx, pg, errors = _assistant_page(browser, base_url, 1280, 1000)
    try:
        assert pg.locator("#chatSignin").count() == 1
        assert "Войдите" in pg.inner_text("#chatSignin")
        assert pg.locator(".chat-thread").count() == 0
        assert not errors, errors
    finally:
        ctx.close()


def test_saved_dialogs_are_listed_in_the_side_panel_for_a_signed_in_user(browser, base_url):
    """У вошедшего в панели — его диалоги, сгруппированные по времени. Время
    сервер отдает по UTC без буквы Z; без ее подстановки вечерний диалог
    оказался бы в «завтрашней» группе."""
    ctx, pg, errors = _assistant_page(browser, base_url, 1280, 1000,
                                      signed_in=True, threads=THREADS_STUB)
    try:
        assert pg.locator("#chatSignin").count() == 0, "вошедшему не нужно приглашение войти"
        titles = pg.locator(".chat-thread").all_inner_texts()
        assert len(titles) == 2, titles
        assert "Сделки Сбербанка за 2025 год" in titles[0]
        groups = [g.strip().lower() for g in pg.locator(".chat-group").all_inner_texts()]
        assert groups and groups[0] == "сегодня", groups
        # Диалог из списка открывается в ленте: реплики на месте, счетчик тоже.
        pg.locator(".chat-thread").first.click()
        pg.wait_for_timeout(600)
        stream = pg.inner_text("#chatbox")
        assert "Что покупал Сбербанк" in stream and "три сделки Сбербанка" in stream, stream[:200]
        # Открытый диалог отмечен в списке — это и есть «где я сейчас».
        # Строки состояния под лентой больше нет (владелец, 3 сентября 2026:
        # «снизу тоже убрать»), поэтому проверяем список, а не подпись.
        assert pg.locator(".chat-thread.on").count() == 1
        assert not errors, errors
    finally:
        ctx.close()


def test_new_dialog_button_lives_above_the_thread_list_and_resets_the_conversation(browser, base_url):
    """Пятый заход на «Новый диалог» (30, 31 августа, дважды 3 сентября).
    Кнопка стоит НАД СПИСКОМ ДИАЛОГОВ — там, где виден ее эффект, и там, где
    ее ждут в любом привычном чате; на телефоне список открывает кнопка
    «Диалоги» в шапке раздела. Под лентой не осталось ничего, кроме поля
    вопроса: ни строки состояния, ни второй кнопки «Начать заново» (просьба
    владельца 3 сентября 2026). Нажатие не прокручивает страницу и не ставит
    курсор в поле — иначе на телефоне откроется клавиатура (уроки 30-31
    августа). Модели в тестах нет, /api/ask сам отдает точный ответ по базе."""
    for width, height in ((390, 844), (1280, 1000)):
        ctx, pg, errors = _assistant_page(browser, base_url, width, height)
        try:
            assert pg.locator("#chatState").count() == 0, "строка состояния вернулась под ленту"
            assert pg.locator("#chatReset").count() == 0, "вторая кнопка сброса вернулась под ленту"
            pg.fill("#q", "Самые крупные сделки 2025 года")
            pg.click("#send")
            pg.wait_for_selector(".chat-stream .msg.ai:not(.wait)", timeout=20000)
            assert pg.locator("#chatState").count() == 0

            if width < 700:
                # На телефоне список уехал за левый край экрана (ящик закрыт) —
                # Playwright считает такой узел «видимым», поэтому меряем бокс,
                # а не is_visible(). Открывает ящик кнопка «Диалоги».
                assert pg.locator("#threadPanel").bounding_box()["x"] < 0
                pg.click("#chatBurger")
                pg.wait_for_timeout(500)
            assert pg.locator("#threadPanel").bounding_box()["x"] >= -1
            assert pg.locator("#newThread").is_visible()

            y0 = pg.evaluate("window.scrollY")
            pg.click("#newThread")
            pg.wait_for_timeout(600)
            assert abs(pg.evaluate("window.scrollY") - y0) < 10, "нажатие прокрутило страницу"
            if width < 700:
                assert pg.evaluate("document.activeElement && document.activeElement.id") != "q"
            assert "Начат новый диалог" in pg.inner_text("#chatbox")
            assert not errors, errors
        finally:
            ctx.close()


@pytest.mark.parametrize("width", WIDTHS)
def test_nav_items_are_centred_on_the_logo_for_a_signed_in_user(browser, base_url, width):
    """«Сверху криво» (партнер, 3 сентября 2026, профиль Сбербанка с
    телефона); владелец: «разделы по центру логотипу, а не выше, на всех
    устройствах». Проявлялось ТОЛЬКО у вошедшего: кружок-аватар 26px в
    последнем пункте тянул все ссылки до своей высоты (align-items:stretch),
    а текст в них оставался у верхнего края — на 3–4px выше центра
    «КОМПАС». Меряем центр самих букв (Range), а не боксов ссылок: боксы
    были центрированы и до починки."""
    ctx = browser.new_context(viewport={"width": width, "height": 844},
                              is_mobile=width < 700, has_touch=width < 700)
    try:
        pg = ctx.new_page()
        email = f"nav-centre-{width}@ui.test"
        r = pg.request.post(base_url + "/api/auth/register",
                            data={"email": email, "password": "secret123", "full_name": "Тест Навигации"})
        if r.status != 200:
            r = pg.request.post(base_url + "/api/auth/login", data={"email": email, "password": "secret123"})
        assert r.status == 200, r.text()
        pg.goto(base_url + "/#/companies/g300b9ead", wait_until="networkidle")
        pg.wait_for_selector("#navAccount .avatar-dot", timeout=10000)
        pg.wait_for_timeout(300)
        m = pg.evaluate("""() => {
          const mid = b => (b.top + b.bottom) / 2;
          const glyph = e => { const r = document.createRange(); r.selectNodeContents(e); return mid(r.getBoundingClientRect()); };
          const logo = mid(document.querySelector('.top .wordmark').getBoundingClientRect());
          // На телефоне разделы живут в нижней панели, в шапке остается только вход — меряем видимое.
          return {links: [...document.querySelectorAll('#nav a:not(#navAccount)')].filter(a => a.getClientRects().length).map(a => glyph(a) - logo),
                  dot: mid(document.querySelector('#navAccount .avatar-dot').getBoundingClientRect()) - logo};
        }""")
        assert all(abs(d) <= 1.5 for d in m["links"]), m
        assert abs(m["dot"]) <= 1.5, m
    finally:
        ctx.close()


def test_company_links_are_hidden_while_the_data_is_incomplete(page, base_url):
    """Владелец, 3 сентября 2026: «все связи сейчас лучше убрать (под
    контролем, в группу входит и портфель) — информация неполная и
    misleading, добавим, когда будет полная». Строки связей не рендерятся у
    профилей, где раньше стояли все их виды; данные и код остались за
    константой SHOW_COMPANY_LINKS. «Собственники» (доля с датой и
    источником) остаются — на этот блок ссылается вкладка «Участники»."""
    if _company_links_shown(page):
        pytest.skip("SHOW_COMPANY_LINKS=true — связи снова показываются, этот тест не о том состоянии")
    labels = ("контроль у", "под контролем", "входит в группу", "в группу входит", "портфель")
    for company_id in ("ugmkinvest", "g3a8fb04f", "gc2792a44", "g00f14033", "g300b9ead"):
        visit(page, base_url, f"#/companies/{company_id}")
        assert page.locator("#app h1").count() == 1
        heads = [t.lower() for t in page.evaluate("[...document.querySelectorAll('#app .d-head b, #app .d-head .tag')].map(e => e.textContent)")]
        for label in labels:
            assert not any(h.startswith(label) for h in heads), (company_id, label, heads)
        assert "структура и связи" not in page.inner_text("#app .d-head").lower(), company_id
        assert page.locator("#group-members, #portfolio-members").count() == 0, company_id
    visit(page, base_url, "#/companies/g69c88bc7")  # МТС: с 31 октября 2026 и «Собственники» сняты
    assert "собственники" not in page.inner_text("#app .d-head").lower()


def test_access_gate_shows_login_screen_until_the_owner_approves(gated_url, browser):
    """Вход по заявке (ACCESS_GATE, 2 сентября 2026). Гость видит экран
    «Войти / Запросить доступ» вместо любого раздела; заявка создает
    неодобренный аккаунт; вход до одобрения — отказ; одобрение приходит
    вебхуком (кнопка acc:<id>:ok от разрешенного from.id); после входа
    открывается ТОТ адрес, на который человек шел. Проверяется на трех
    ширинах: нет pageerror, нет горизонтального переполнения, экран
    действительно отрисован (свой элемент #gateScreen, а не «нет ошибок»)."""
    from db.models import User
    from db.session import get_session

    ctx = browser.new_context()
    try:
        pg = ctx.new_page()
        crashes = []
        pg.on("pageerror", lambda e: crashes.append(f"pageerror: {e}"))
        pg.on("console", lambda m: crashes.append(f"console: {m.text}") if m.type == "error" else None)
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 900})
            # goto на ТОТ ЖЕ адрес с тем же хешем — переход по фрагменту, а не
            # перезагрузка: скрипт не переисполняется, и на экране осталась бы
            # форма заявки с прошлой итерации. Перезагружаем явно.
            pg.goto(gated_url + "/#/companies", wait_until="networkidle")
            pg.reload(wait_until="networkidle")
            pg.wait_for_selector("#gateScreen", timeout=10000)
            assert pg.locator("#gateLoginForm").is_visible()
            assert "Компании" not in pg.inner_text("#app") or "приглашенных" in pg.inner_text("#app")
            over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert over <= 0, f"гейт (вход) переполняет экран на {w}px: {over}px"
            pg.click("#gateToRegister")
            pg.wait_for_selector("#gateRegisterForm")
            over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert over <= 0, f"гейт (заявка) переполняет экран на {w}px: {over}px"
        assert not crashes, crashes[:3]
        # Шапка над гейтом — светлая: темный режим героя главной здесь не к месту.
        pg.goto(gated_url + "/#/", wait_until="networkidle")
        pg.reload(wait_until="networkidle")
        pg.wait_for_selector("#gateScreen")
        assert not pg.evaluate("document.querySelector('.top').classList.contains('on-hero')")

        email = f"gate{int(time.time()*1000)}@example.com"
        # Смена хеша за закрытой дверью форму не трогает (нельзя стирать
        # введенное, когда приезжает база) — только запоминает адрес.
        pg.goto(gated_url + "/#/companies", wait_until="networkidle")
        pg.wait_for_selector("#gateLoginForm")
        pg.click("#gateToRegister")
        pg.fill("#gateFullName", "Тест Гейтов")
        pg.fill("#gateCompany", "ООО Ромашка")
        pg.fill("#gatePosition", "Партнер")
        pg.fill("#gateRegEmail", email)
        pg.fill("#gateRegPassword", "password-123")
        pg.fill("#gateRegPasswordConfirm", "password-123")
        pg.check("#gateRegConsent")  # согласие на обработку данных — отдельной галочкой
        pg.click("#gateRegisterForm button[type=submit]")
        pg.wait_for_selector("#gateDone", timeout=10000)
        assert "Заявка отправлена" in pg.inner_text("#gateCard")
        # Под заявкой — ссылка на бота: «Старт» в нем, и ответ о решении придет туда (F4).
        tg = pg.locator("#gateTelegram")
        assert tg.is_visible() and "Узнать о решении в Telegram" in tg.inner_text()
        assert tg.get_attribute("href").startswith("https://t.me/kompas_ui_bot?start=acc_")
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 900})
            over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert over <= 0, f"гейт (заявка отправлена) переполняет экран на {w}px: {over}px"
        assert not crashes, crashes[:3]

        db = get_session()
        try:
            user = db.query(User).filter_by(email=email).one()
            uid, approved = user.id, user.approved
        finally:
            db.close()
        assert approved is False, "заявка должна создавать неодобренный аккаунт"

        pg.click("#gateToLogin")
        pg.fill("#gateEmail", email)
        pg.fill("#gatePassword", "password-123")
        pg.click("#gateLoginForm button[type=submit]")
        pg.wait_for_timeout(800)
        assert "доступ откроем после проверки" in pg.inner_text("#gateMsg")
        assert pg.locator("#gateScreen").count() == 1

        # Чужой from.id одобрить не может, разрешенный — может.
        for from_id in (999, 111):
            r = pg.request.post(gated_url + "/api/telegram/webhook/ui-secret",
                                data={"callback_query": {"id": "1", "data": f"acc:{uid}:ok", "from": {"id": from_id}}})
            assert r.status == 200
            pg.click("#gateLoginForm button[type=submit]")
            pg.wait_for_timeout(1200)
            if from_id == 999:
                assert pg.locator("#gateScreen").count() == 1, "посторонний открыл доступ"
        assert pg.locator("#gateScreen").count() == 0, "после одобрения дверь не открылась"
        assert pg.evaluate("location.hash") == "#/companies", "после входа потерян адрес, на который шел человек"
        assert "Компании" in pg.inner_text("#app")
        assert pg.locator("#navAccount .avatar-dot").count() == 1
        # Два входа до одобрения намеренно получили 403 — браузер пишет об этом
        # в консоль («Failed to load resource: 403»), и это ожидаемый ответ, а
        # не поломка. Падений страницы (pageerror) быть не должно вовсе.
        assert not [c for c in crashes if c.startswith("pageerror")], crashes[:3]
        console_errors = [c for c in crashes if c.startswith("console:")]
        assert len(console_errors) == 2 and all("403" in c for c in console_errors), console_errors
    finally:
        ctx.close()


def test_search_finds_latin_named_company_typed_in_cyrillic(page, base_url):
    """«VK» находится буквами «вк» — и в подсказках, и в каталоге компаний.

    Просьба владельца 3 сентября 2026 («Vk пусть находится буквами вк, и другие
    компании тоже»): имя компании в базе записано так, как ее пишут источники,
    а ищут ее с русской раскладки. Держит побуквенную транслитерацию
    (translitKey в static/index.html) — не «похожее написание», а таблицу
    буква-в-букву, поэтому у теста три примера, а не один.
    """
    visit(page, base_url, "#/companies")
    # `page` — общий на весь файл, а смена хеша не перезапускает скрипт: фильтр
    # отрасли мог остаться от соседнего теста, и тогда поиск ищет внутри него
    # (урок «переход по хешу — не перезагрузка страницы для теста»).
    page.evaluate("() => { coInd = 'Все'; coQuery = ''; coShown = 60; renderCompanies(); }")
    page.wait_for_timeout(400)
    for query, expected in (("вк", "VK"), ("озон", "Ozon"), ("лента", "Лента")):
        page.fill("#coq", query)
        page.wait_for_timeout(800)
        names = page.eval_on_selector_all(
            ".co-grid > *", "els => els.slice(0, 8).map(e => e.innerText)")
        assert any(expected.lower() in (n or "").lower() for n in names), \
            f"запрос «{query}» не нашел {expected}: {[n.split(chr(10))[1] if n else n for n in names[:5]]}"
    # И подсказки под строкой поиска знают ту же таблицу.
    page.fill("#coq", "вк")
    page.wait_for_timeout(800)
    hints = page.eval_on_selector_all("#coac .ac-item .ac-text", "els => els.map(e => e.textContent)")
    assert "VK" in hints, hints


def test_bank_profile_names_the_legal_entity_it_shows(page, base_url):
    """У банка на экране названо ЮРЛИЦО, о котором идут цифры.

    Владелец 3 сентября 2026: «в втб даже нигде не видно полное наименование».
    Полное наименование приезжает со страницы формы 806 ЦБ вместе с балансом
    (pipeline/cbr_sync_bank_finance.py) — раньше лежало в данных и не
    показывалось. ЕГРЮЛ-блок банка проверить этим тестом нельзя: он приходит
    из боевой базы, которой у дымового прогона нет.
    """
    visit(page, base_url, "#/companies/gcafc31dc")   # ВТБ
    page.wait_for_timeout(1500)
    text = page.inner_text("#app")
    assert "ВТБ" in text and "акционерное общество" in text, text[:400]
    assert "регистрационный номер в Банке России 1000" in text, \
        "не назван регистрационный номер банка, по которому взяты цифры"


def _open_economist_lens(pg, base_url):
    """Открыть карточку с длинными абзацами: с 28 октября 2026 «Цель сделки» — на «Обзоре».
    Карточка выбирается по данным, а не по вбитому id: сделки сливаются и
    исчезают, а тест должен пережить это."""
    pg.goto(base_url + "/#/deals", wait_until="networkidle")
    pg.wait_for_function("() => DEALS.length > 100", timeout=15000)
    deal_id = pg.evaluate(
        "() => (DEALS.find(d => d.eco && (d.eco.rationale || '').length > 200) || {}).id || null")
    assert deal_id, "в базе не нашлось сделки с длинным абзацем «Цель сделки»"
    pg.goto(base_url + "/#/deal/" + deal_id, wait_until="networkidle")
    pg.wait_for_timeout(900)
    pg.wait_for_timeout(500)
    return deal_id


def test_deal_paragraphs_are_not_justified_on_a_phone(browser, base_url):
    """Скриншот владельца 4 сентября 2026: на айфоне у абзацев «Цель сделки» и
    «Контекст» в каждой строке срезано по букве-две справа, а между словами
    дыры. Выключка по ширине придумана для меры в 72 знака (компьютер); на
    телефоне в строку влезает вдвое меньше, и она же выталкивает последнее
    слово за край карточки.

    Меряем не бокс, а САМИ СТРОКИ ТЕКСТА (Range) — тот же прием, что уже
    понадобился для центровки шапки: бокс может стоять в границах, пока текст
    из него вылезает, и проверка по `getBoundingClientRect` элемента этого не
    видит."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        _open_economist_lens(pg, base_url)
        para = pg.locator(".spec-v-text").first
        assert para.count() > 0, "на «Экономисте» не нашлось ни одного абзаца"
        align = pg.evaluate("() => getComputedStyle(document.querySelector('.spec-v-text')).textAlign")
        assert align != "justify", "на телефоне абзацы не выключаются по ширине"
        far = pg.evaluate("""() => {
            let far = 0;
            document.querySelectorAll('.spec-v').forEach(v => v.childNodes.forEach(n => {
                if (n.nodeType !== 3) return;
                const rg = document.createRange();
                rg.selectNodeContents(n);
                for (const b of rg.getClientRects()) far = Math.max(far, b.right);
            }));
            return Math.round(far);
        }""")
        assert far <= 390, f"строка текста уходит за край экрана: правый край {far} при ширине 390"
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
        assert not errors
    finally:
        ctx.close()


def test_deal_paragraphs_stay_justified_on_the_desktop(browser, base_url):
    """Обратная половина того же правила: выключка по ширине — сознательное
    решение владельца от 18 августа, и на компьютере, где мера в 72 знака
    реальна, она обязана остаться. Иначе «починка телефона» тихо отменит ее
    везде."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    try:
        pg = ctx.new_page()
        _open_economist_lens(pg, base_url)
        align = pg.evaluate("() => getComputedStyle(document.querySelector('.spec-v-text')).textAlign")
        assert align == "justify", f"на компьютере абзац должен быть выключен по ширине, а стоит {align}"
    finally:
        ctx.close()


def test_long_stalled_negotiations_get_a_hover_hint(page, base_url):
    """Заметка владельца 4 сентября 2026 («Медскан»/«Сова»): статус
    «Обсуждается», который держится больше двух лет без подтверждения, —
    не то же самое, что свежие переговоры, и читателю стоит намекнуть на
    это без изменения самого статуса. Карточка выбирается по данным
    (recent негативный случай — тоже), не по вбитому id: и старая, и
    свежая сделка в статусе переговоров могут исчезнуть при слиянии."""
    stale_id = page.evaluate("""() => {
        const d = DEALS.find(d => stageKind(d.status) === 'negotiations'
            && d.date && d.date !== 'unknown'
            && (new Date() - new Date(/^\\d{4}$/.test(d.date) ? d.date + '-01-01' : d.date)) / 86400000 > 730);
        return d ? d.id : null;
    }""")
    assert stale_id, "в базе не нашлось карточки в переговорах старше двух лет"
    visit(page, base_url, "#/deal/" + stale_id)
    hint = page.query_selector(".stalled-hint")
    assert hint, f"{stale_id}: подсказка не показана у старых переговоров"
    title = hint.get_attribute("title")
    assert title and "обсужд" in title.lower() and "не состоялась" in title.lower(), title

    fresh_id = page.evaluate("""() => {
        const d = DEALS.find(d => stageKind(d.status) === 'negotiations'
            && d.date && d.date !== 'unknown'
            && (new Date() - new Date(/^\\d{4}$/.test(d.date) ? d.date + '-01-01' : d.date)) / 86400000 < 700);
        return d ? d.id : null;
    }""")
    if fresh_id:
        visit(page, base_url, "#/deal/" + fresh_id)
        assert not page.query_selector(".stalled-hint"), \
            f"{fresh_id}: подсказка не должна показываться у свежих переговоров"


def test_analytics_top_sums_exclude_soft_prices_currency_and_ipo(page, base_url):
    """Аудит перед бетой (5 сентября 2026): в «Крупнейших сделках по
    раскрытой сумме» стояли «300 млрд ₽ (неофициально)» и «около 500 млрд ₽
    (допэмиссия ВТБ)», «$3,2 млрд» считалось как 3,2 млрд ₽, а IPO
    Совкомбанка с оценкой компании 200–219 млрд ₽ соседствовало с покупками.
    Правила суммы — одни на «Аналитику» и страницу отрасли."""
    visit(page, base_url, "#/analytics")
    page.wait_for_selector(".an-c-topsum")
    page.wait_for_function('typeof DEALS!=="undefined" && DEALS.length>1000', timeout=60000)
    rows = [x.inner_text() for x in page.locator(".an-c-topsum .an-deal").all()]
    # список крупнейших — только сделки с прочитанной в источнике ценой; пока
    # таких нет, блок честно говорит об этом, а не показывает непрочитанные
    if not page.evaluate("DEALS.some(countsAsTopPurchase)"):
        assert not rows and "ждет проверки" in page.inner_text(".an-c-topsum")
    else:
        assert rows
    sums = [x.inner_text() for x in page.locator(".an-c-topsum .an-deal .an-deal-s").all()]
    assert len(sums) == len(rows)
    for row, total in zip(rows, sums):
        low = row.lower()
        # «около» ищется по границе слова: в «у Артема Соколова» оно тоже есть
        for bad in (r"неофициально", r"допэмисси", r"(?:^|[^а-яё])около", r"по оценке", r"(?:^|[^a-zа-яё])ipo(?![a-zа-яё])",
                    r"под залог", r"структурн[а-яё]* сделк"):
            assert not re.search(bad, low), row
        # диапазон «30–40 млрд ₽» — оценка, а не цена, названная сторонами
        assert not re.search(r"\d\s*[–—-]\s*\d", total), row
        assert "₽" in total, row  # валютная сумма считается только через рублевый эквивалент в скобках
    # допуск к суммам и к списку крупнейших — из facts, а не из текста
    checks = page.evaluate("""() => {
      const inTop = DEALS.filter(countsAsTopPurchase);
      return {top_read: inTop.every(d => ["read","verified"].includes(priceFact(d).basis)),
              top_subset: inTop.every(countsAsPrice),
              ipo: DEALS.filter(d => d.type === "IPO").some(countsAsPrice)};
    }""")
    assert checks["top_read"] and checks["top_subset"], checks
    assert checks["ipo"] is False


def test_gold_rows_agree_with_client_rules(page, base_url):
    """Контрольная выборка pipeline/gold/analytics_gold.json против КЛИЕНТСКИХ
    копий правил (sumBasis, countsAsPrice/isSoftSum, _dealMultipleSumRub):
    серверные копии проверяет test_gold_analytics.py, здесь — что клиент
    говорит то же самое на тех же живых карточках. Ожидания зафиксированы
    чтением, а не кодом."""
    gold = json.loads((Path(__file__).parent / "pipeline" / "gold" / "analytics_gold.json").read_text(encoding="utf-8"))
    visit(page, base_url, "#/analytics")
    page.wait_for_function('typeof DEALS!=="undefined" && DEALS.length>1000', timeout=60000)
    got = page.evaluate("""(rows) => rows.map(r => {
      const d = DEALS.find(x => x.id === r.id);
      if(!d) return {id: r.id, missing: true};
      const target = d.target || d.asset_id;
      return {id: r.id, basis: sumBasis(d), top: countsAsPrice(d),
              admitted: !!(d.facts && d.facts.admitted && d.facts.admitted.purchase_sums),
              reason: d.facts && d.facts.reasons ? d.facts.reasons.purchase_sums : null,
              multiple: target ? _dealMultipleSumRub(d, target) !== null : false,
              priceBasis: target ? ((_dealMultiplePrice(d, target)||{}).basis || null) : null,
              type: d.type};
    })""", gold["deals"])
    problems = []
    for row, g in zip(gold["deals"], got):
        if g.get("missing"):
            continue  # карточки раньше 2022 года на клиент не грузятся
        # Строка, помеченная `pending`, говорит правду, которой карточка пока
        # не соответствует (или два чтения разошлись и вопрос ждет человека).
        # Требовать ее здесь нечего: за нее отвечает строгий xfail в
        # test_gold_analytics.py — он покраснеет, когда вопрос решат.
        if row.get("pending"):
            continue
        if g["basis"] != row["sum_basis"]:
            problems.append((row["id"], "sumBasis", g["basis"], row["sum_basis"]))
        # Клиент обязан читать допуск ровно так, как его посчитал сервер, —
        # а сам допуск (in_top_purchases в выборке — про ПРАВИЛА, при
        # прочитанной цене) сверяет test_gold_analytics.py: непрочитанная
        # цена на клиенте честно не считается, и это не расхождение правил.
        if g["top"] != g["admitted"]:
            problems.append((row["id"], "top≠admitted", g["top"], g["admitted"]))
        if row["in_top_purchases"] and g["reason"] not in ("ok", "price_not_read", "stale"):
            problems.append((row["id"], "top", g["reason"], row["in_top_purchases"]))
        if not row["in_top_purchases"] and g["top"]:
            problems.append((row["id"], "top", g["top"], row["in_top_purchases"]))
        # клиент показывает мультипликатор только для сделки с подтвержденными
        # чтением фактами — это ПОДМНОЖЕСТВО текстового допуска выборки
        if g["multiple"] and not row["in_multiples"]:
            problems.append((row["id"], "multiple", g["multiple"], row["in_multiples"]))
        # Числитель: клиент обязан пересчитывать цену пакета на 100% ровно там
        # же, где это делает сервер (deal_multiples.implied_full_price), —
        # иначе на карточке и в блоке «Аналитики» будут разные ×.
        if g["priceBasis"] and (g["priceBasis"] == "scaled") != bool(row.get("price_scaled")):
            problems.append((row["id"], "price_basis", g["priceBasis"], row.get("price_scaled")))
    assert not problems, problems


def test_compare_shows_bank_of_russia_data_for_a_bank(page, base_url):
    """Аудит перед бетой: сравнение писало Сбербанку «Подтвержденная БФО пока
    не загружена», хотя на его профиле стоит блок «По данным Банка России»
    (bank_finance.json). Сравнение обязано читать тот же источник, а у АО
    называть учредителей при регистрации, не «текущих участников»."""
    visit(page, base_url, "#/advisors")
    page.wait_for_function("typeof DEALS !== 'undefined' && DEALS.length > 100")
    page.evaluate("() => localStorage.setItem(COMPARE_KEY, JSON.stringify(['g28ff15bb','yandex']))")
    visit(page, base_url, "#/compare")
    page.wait_for_selector(".compare-card", timeout=10000)
    page.wait_for_timeout(1500)
    cards = [c.inner_text() for c in page.locator(".compare-card").all()]
    sber = next(c for c in cards if "Сбербанк" in c)
    assert "По данным Банка России" in sber and "Активы" in sber, sber
    assert "БФО пока не загружена" not in sber
    assert "Текущие участники" not in sber, sber
    page.evaluate("() => localStorage.removeItem(COMPARE_KEY)")


def test_account_lets_you_change_password_and_email(browser, base_url):
    """Артем: «Нужна возможность менять пароль». Ксюша: «И в идеале почту».
    До 19 сентября 2026 на вкладке «Аккаунт» не было ни того, ни другого —
    сменить пароль было нельзя никак."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 1000})
    errors = []
    try:
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
        pg.goto(base_url + "/#/", wait_until="domcontentloaded")
        email = "smena%d@example.com" % int(time.time() * 1000)
        reg = pg.evaluate("""async (email) => {
            const r = await fetch("/api/auth/register", {method:"POST", headers:{"Content-Type":"application/json"},
                body: JSON.stringify({email, password:"testpass123", full_name:"Ксения Збышевская",
                    company:null, position:null, role:"individual"})});
            return r.status;
        }""", email)
        assert reg == 200, "регистрация не удалась"

        pg.evaluate("location.hash = '#/account?tab=profile'")
        pg.wait_for_selector("#changePwBtn", timeout=10000)

        pg.click("#changePwBtn")
        pg.fill("#pwCurrent", "testpass123")
        pg.fill("#pwNew", "sovsem-drugoy-parol")
        pg.click("#changePwForm button[type=submit]")
        pg.wait_for_function("document.getElementById('pwMsg').textContent.includes('изменен')",
                             timeout=10000)
        # Все входы гасятся, включая этот, — сервер обязан выдать новый,
        # иначе человек вылетает из браузера ровно в момент смены пароля.
        assert pg.evaluate("""async () => (await (await fetch('/api/me')).json()).logged_in""") is True

        pg.click("#changeEmailBtn")
        new_email = "novaya%d@example.com" % int(time.time() * 1000)
        pg.fill("#emNew", new_email)
        pg.fill("#emPassword", "sovsem-drugoy-parol")
        pg.click("#changeEmailForm button[type=submit]")
        pg.wait_for_function("(e) => document.body.innerText.includes(e)", arg=new_email, timeout=10000)

        assert not errors, "ошибки в консоли: %s" % errors[:3]
    finally:
        ctx.close()


@pytest.mark.parametrize("width", [360, 390, 1280])
def test_account_login_forms_do_not_overflow(browser, base_url, width):
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/", wait_until="domcontentloaded")
        email = "shirina%d_%d@example.com" % (width, int(time.time() * 1000))
        pg.evaluate("""async (email) => {
            await fetch("/api/auth/register", {method:"POST", headers:{"Content-Type":"application/json"},
                body: JSON.stringify({email, password:"testpass123", full_name:"Тест Тестов",
                    company:null, position:null, role:"individual"})});
        }""", email)
        pg.evaluate("location.hash = '#/account?tab=profile'")
        pg.wait_for_selector("#changePwBtn", timeout=10000)
        pg.click("#changePwBtn")
        pg.wait_for_timeout(300)
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "горизонтальное переполнение %spx на %spx" % (over, width)
    finally:
        ctx.close()


def _open_filters(pg, sel="#selind"):
    """С 2 ноября 2026 панель фильтров не раскрывается сама даже при фильтре в
    адресе (владелец: «пусть фильтры показывает, только если человек нажал на
    кнопку Фильтры»): тест открывает ее тем же нажатием, что и человек."""
    pg.wait_for_selector("#advtoggle", timeout=15000)
    pg.wait_for_selector(sel, state="attached", timeout=15000)
    if not pg.is_visible("#advpanel"):
        pg.click("#advtoggle")
    pg.wait_for_selector(sel, timeout=15000)


def _feed_total(pg):
    """Сколько карточек в выдаче: видимые строки плюс «осталось N»."""
    rows = pg.eval_on_selector_all("#feedlist a[href^='#/deal/']", "e=>e.length")
    text = pg.inner_text("#feedlist")
    m = re.search(r"осталось\s+(\d+)", text)
    return rows + (int(m.group(1)) if m else 0)


def test_filters_accept_several_industries_at_once(page, base_url):
    """Артем: «в фильтрах надо сделать возможность выбора нескольких опций
    (несколько годов, отраслей etc)». Между выбранными значениями — ИЛИ."""
    page.goto(base_url + "/#/deals?ind=Агро", wait_until="domcontentloaded")
    _open_filters(page)
    agro = _feed_total(page)

    page.goto(base_url + "/#/deals?ind=Пищепром и напитки", wait_until="domcontentloaded")
    _open_filters(page)
    food = _feed_total(page)

    page.goto(base_url + "/#/deals?ind=Агро,Пищепром и напитки", wait_until="domcontentloaded")
    _open_filters(page)
    both = _feed_total(page)

    assert agro > 0 and food > 0, "одна из отраслей пуста — проверка ничего не докажет"
    assert both >= agro and both >= food, \
        f"объединение ({both}) меньше одной из частей ({agro}, {food})"
    assert both <= agro + food, "в объединении больше карточек, чем в двух отраслях вместе"


def test_single_value_links_saved_earlier_keep_working(page, base_url):
    """Значения лежат в адресе через запятую, и старая ссылка с одним
    значением обязана открываться ровно как раньше."""
    page.goto(base_url + "/#/deals?ind=Агро&year=2024", wait_until="domcontentloaded")
    _open_filters(page)
    assert page.inner_text("#selind .ms-txt").strip() == "Агро"
    assert page.inner_text("#selyear .ms-txt").strip() == "2024"


def test_choosing_a_second_year_widens_the_feed_and_the_link(page, base_url):
    page.goto(base_url + "/#/deals?year=2024", wait_until="domcontentloaded")
    _open_filters(page, "#selyear")
    one = _feed_total(page)

    page.click("#selyear .ms-btn")
    page.check("#selyear .ms-opt input[value='2025']")
    page.wait_for_timeout(600)
    two = _feed_total(page)

    assert two > one, f"второй год не расширил выдачу: было {one}, стало {two}"
    assert page.inner_text("#selyear .ms-txt").strip() == "2025 и еще 1"
    # Адрес обязан нести оба значения — иначе «Скопировать ссылку» отдаст не то,
    # что человек видит на экране.
    h = unquote(page.evaluate("location.hash"))
    assert "year=2025,2024" in h or "year=2024,2025" in h, h


def test_filter_reset_clears_every_chosen_value(page, base_url):
    page.goto(base_url + "/#/deals?ind=Агро,Пищепром и напитки&year=2024", wait_until="domcontentloaded")
    _open_filters(page)
    page.click("#selind .ms-btn")
    page.click("#selind .ms-clear")
    page.wait_for_timeout(500)
    assert page.inner_text("#selind .ms-txt").strip() == "Все"
    assert page.eval_on_selector_all("#selind .ms-opt input:checked", "e=>e.length") == 0


@pytest.mark.parametrize("width", [360, 390, 1280])
def test_open_filter_list_does_not_overflow(browser, base_url, width):
    ctx = browser.new_context(viewport={"width": width, "height": 880})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/deals?ind=Агро", wait_until="domcontentloaded")
        _open_filters(pg)
        pg.click("#selind .ms-btn")
        pg.wait_for_timeout(400)
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, f"переполнение {over}px на {width}px с открытым списком"
        box = pg.eval_on_selector("#selind .ms-pop", "e=>e.getBoundingClientRect().right")
        assert box <= width + 1, f"список вылезает за экран: правый край {box} при ширине {width}"
    finally:
        ctx.close()


# ================= ГОРИЗОНТАЛЬНАЯ ПРОКРУТКА =================
# Артем, 19 сентября 2026: «он все еще не поправил форматтинг страниц и
# приходится листать вправо влево. Иногда норм. Иногда слетает.»
#
# Почему прежние замеры этого не видели. В стилях стоят страховки
# `html{overflow-x:hidden}` и `body{overflow-x:clip}` — они ПРЯЧУТ
# переполнение, и заодно делают `scrollWidth` равным `clientWidth`. То есть
# величина, которой мы мерили, обнулялась самой страховкой: мы мерили
# страховку, а не содержимое. В Chromium она держит, в Safari на iPhone —
# нет, поэтому у владельца страница ездила, а у нас показывала ноль.
#
# Здесь страховки снимаются на время замера, и видно настоящую ширину.
UNCLAMP = "html{overflow-x:visible!important}body{overflow-x:visible!important}"

WIDE_ROUTES = ["#/", "#/deals", "#/companies", "#/advisors", "#/materials",
               "#/analytics", "#/assistant", "#/account", "#/app",
               "#/companies/g28ff15bb", "#/deal/gf12c6323"]

_OFFENDERS_JS = """() => {
  const W = document.documentElement.clientWidth, out = [];
  const clipped = el => {
    let p = el.parentElement;
    while(p && p !== document.documentElement){
      if(/hidden|clip|auto|scroll/.test(getComputedStyle(p).overflowX)) return true;
      p = p.parentElement;
    }
    return false;
  };
  document.querySelectorAll('body *').forEach(el=>{
    const r = el.getBoundingClientRect();
    if(r.width === 0 || r.height === 0) return;
    if(r.right <= W + 1) return;
    if(clipped(el)) return;
    out.push(el.tagName + '.' + String(el.className || '').slice(0, 40) +
             ' w=' + Math.round(r.width) + ' «' + (el.textContent||'').trim().slice(0,40) + '»');
  });
  return out.slice(0, 5);
}"""


@pytest.mark.parametrize("route", WIDE_ROUTES)
@pytest.mark.parametrize("width", [360, 390])
def test_no_horizontal_overflow_with_safety_nets_off(browser, base_url, route, width):
    ctx = browser.new_context(viewport={"width": width, "height": 800})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/" + route, wait_until="domcontentloaded")
        pg.wait_for_timeout(2600)
        pg.add_style_tag(content=UNCLAMP)
        pg.wait_for_timeout(250)
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        if over > 0:
            who = pg.evaluate(_OFFENDERS_JS)
            raise AssertionError(
                "%s на %spx: страница шире экрана на %spx.\n  %s"
                % (route, width, over, "\n  ".join(who) or "виновник не опознан"))
    finally:
        ctx.close()


def test_advisor_card_fits_the_phone(browser, base_url):
    """Карточка консультанта была 374px внутри контейнера в 320px: у элемента
    сетки по умолчанию `min-width:auto`, и он отказывается сжиматься под
    содержимое. Плюс пустое состояние — целая фраза с запретом переноса."""
    ctx = browser.new_context(viewport={"width": 360, "height": 800})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/advisors", wait_until="domcontentloaded")
        pg.wait_for_selector(".advisor-card", timeout=15000)
        pg.add_style_tag(content=UNCLAMP)
        pg.wait_for_timeout(300)
        sizes = pg.eval_on_selector_all(
            ".advisor-card", "els => els.map(e => Math.round(e.getBoundingClientRect().width))")
        assert sizes, "карточек консультантов нет — проверять нечего"
        assert max(sizes) <= 360, "карточка шире экрана: %s" % sorted(sizes)[-3:]
    finally:
        ctx.close()


def test_sanctions_badge_names_the_list_and_links_to_the_document(page, base_url):
    """Просьба владельца 20 сентября 2026: у человека видно, что он под
    санкциями. Значок обязан вести на сам официальный список: утверждение о
    живом человеке без ссылки на документ показывать нельзя."""
    page.goto(base_url + "/#/companies/gf79d11d3", wait_until="domcontentloaded")
    page.wait_for_selector(".sanc-badge", timeout=15000)
    labels = page.eval_on_selector_all(".sanc-badge", "els => els.map(e => e.textContent.trim())")
    assert "Санкции США" in labels and "Санкции Великобритании" in labels, labels
    hrefs = page.eval_on_selector_all(".sanc-badge", "els => els.map(e => e.href)")
    assert all(h.startswith("https://") for h in hrefs), hrefs
    assert all(h.startswith(("https://sanctionssearch.ofac.treas.gov",
                             "https://www.gov.uk", "https://eur-lex.europa.eu",
                             "https://www.sanctionsmap.eu")) for h in hrefs), hrefs
    note = page.inner_text(".sanc-note")
    assert "ссылки ведут на сами списки" in note and "проверено вручную" in note, note
    # Слов нашего внутреннего диалекта в тексте для читателя быть не должно.
    for word in ("перечень", "штамп", "инвариант", "знаменатель"):
        assert word not in note.lower(), note


def test_a_company_without_sanctions_shows_no_badge(page, base_url):
    """Обратная сторона: отметка появляется только у сверенных профилей."""
    page.goto(base_url + "/#/companies/g2f93d858", wait_until="domcontentloaded")
    page.wait_for_selector("#prepMeeting", timeout=15000)
    assert page.locator(".sanc-badge").count() == 0


def test_company_page_has_preparation_buttons_that_ask_the_assistant(page, base_url):
    """Просьба владельца 19 сентября 2026: кнопки «Подготовка к встрече» и
    «Подготовка к собеседованию» на карточке компании. Обе ведут к ассистенту
    с уже составленным вопросом, разным по существу."""
    page.goto(base_url + "/#/companies/g2f93d858", wait_until="domcontentloaded")
    page.wait_for_selector("#prepMeeting", timeout=15000)
    assert page.locator("#prepInterview").count() == 1

    # С 5 октября 2026 ассистент сначала спрашивает, кто вы, что за встреча и
    # чего вы хотите (партнер: «надо, чтобы он задал вопрос, кто ты, и от
    # этого отталкивался»), и только ответ уходит модели.
    asks = []
    page.on("request", lambda r: asks.append(r) if "/api/ask" in r.url and r.method == "POST" else None)
    page.click("#prepMeeting")
    page.wait_for_selector("[data-prep-skip]", timeout=10000)
    page.wait_for_timeout(400)
    intro = page.inner_text("#chatbox")
    assert "Кто вы" in intro and "Что это за встреча" in intro and "Чего вы хотите" in intro, intro
    assert not asks, "до ответа человека модель не спрашиваем"
    about = "Я юрист, первая встреча с юристами компании, хочу получить заказ на сделку"
    page.fill("#q", about)
    with page.expect_request(lambda r: "/api/ask" in r.url and r.method == "POST") as req:
        page.click("#send")
    sent = json.loads(req.value.post_data or "{}")
    meeting = sent["question"]
    assert "Готовлюсь к встрече" in meeting
    # Вопрос назвал компанию — иначе ассистент не поймет, о ком речь.
    assert "Норильский никель" in meeting and about in meeting
    # Поиск держится за компанию страницы, а не за слова рассказа («юрист»).
    assert (sent["context_type"], sent["context_id"]) == ("company", "g2f93d858")
    # Вопросов «для клиента» больше не составляем.
    assert "три вопроса" not in meeting.lower() and "вопросов к компании не составляй" in meeting
    assert page.locator(".msg.user").last.inner_text().strip() == about

    page.goto(base_url + "/#/companies/g2f93d858", wait_until="domcontentloaded")
    page.wait_for_selector("#prepInterview", timeout=15000)
    # С 3 октября 2026 кнопка раскрывает панель с полем для резюме (по
    # желанию) — к ассистенту ведет «Подготовить».
    assert page.locator("#interviewPrep").is_hidden()
    page.click("#prepInterview")
    assert page.locator("#interviewPrep").is_visible()
    with page.expect_request(lambda r: "/api/ask" in r.url and r.method == "POST") as req:
        page.click("#interviewGo")
    interview = req.value.post_data or ""
    assert (json.loads(interview)["context_type"], json.loads(interview)["context_id"]) == ("company", "g2f93d858")
    page.wait_for_function("() => location.hash === '#/assistant'", timeout=10000)
    page.wait_for_timeout(600)
    assert "Готовлюсь к собеседованию" in interview
    # Два разных вопроса, а не один и тот же с другой подписью на кнопке.
    assert "работодателю" in interview and "работодателю" not in meeting
    assert "Мое резюме" not in interview, "пустое резюме не должно попадать в вопрос"
    assert "Подготовка к собеседованию: «Норильский никель»" in page.inner_text("body")


def test_firm_page_prepares_for_an_interview_with_a_resume(page, base_url):
    """Владелец 3 октября 2026: «туда тоже будут собеседоваться (может быть,
    даже в основном туда)». Кнопка на карточке консультанта, резюме уходит
    ассистенту вместе с вопросом, и вопрос называет фирму."""
    visit(page, base_url, "#/advisors/nextons")
    page.wait_for_selector("#prepInterviewFirm")
    page.click("#prepInterviewFirm")
    assert page.locator("#interviewPrep").is_visible()
    page.fill("#resumeText", "Юрист, 3 года в корпоративной практике, сопровождал покупку доли в ИТ-компании.")
    with page.expect_request(lambda r: "/api/ask" in r.url and r.method == "POST") as req:
        page.click("#interviewGo")
    sent = req.value.post_data or ""
    page.wait_for_function("() => location.hash === '#/assistant'", timeout=10000)
    page.wait_for_timeout(600)
    assert "Готовлюсь к собеседованию" in sent and "Nextons" in sent, sent[:600]
    assert "Мое резюме" in sent and "корпоративной практике" in sent
    # В чате — подпись, а не стена служебного текста и не само резюме.
    body = page.inner_text("body")
    assert "Подготовка к собеседованию: «Nextons» (с резюме)" in body
    assert "корпоративной практике" not in body


def test_firm_deals_list_shows_three_and_unfolds_the_rest(page, base_url):
    """Владелец 3 октября 2026: в списке сделок консультанта — три последние,
    остальные по кнопке «Все сделки»; в строке только название, цена и
    отрасль; месяц в дате — словом целиком; цена, которой нет, подписана
    «Цена не раскрыта», а не просто «Не раскрыта»."""
    visit(page, base_url, "#/advisors/nextons")
    page.wait_for_selector("#firmDealsList")
    rows = page.locator("#firmDealsList .deal-row")
    total = rows.count()
    assert total > 3
    assert sum(1 for i in range(total) if rows.nth(i).is_visible()) == 3
    dates = [rows.nth(i).locator(".label").first.inner_text() for i in range(3)]
    assert dates and all(not re.search(r"\b(янв|фев|мар|апр|июн|июл|авг|сен|окт|ноя|дек)\.", d) for d in dates), dates
    # первые три — самые свежие
    page.click("#firmDealsToggle")
    assert sum(1 for i in range(total) if rows.nth(i).is_visible()) == total
    assert page.locator("#firmDealsToggle").inner_text() == "Свернуть"
    text = page.inner_text("#firmDealsList")
    assert "Нет данных" not in text and not re.search(r"(?<!Цена )\bНе раскрыта\b", text), text[:400]
    # пересказа роли в строке нет — только название, цена, отрасль
    assert page.locator("#firmDealsList .deal-row:not(.mini) .deal-sub").count() == 0
    # дисклеймер переехал под список, подсказка «По каждой есть разбор» снята
    app = page.inner_text("#app")
    assert "По каждой есть разбор" not in app
    assert app.index("Только сделки, где фирма публично названа консультантом") > app.index("Свернуть")
    assert "чей консультант" in app.lower() and "в каких отраслях" not in app.lower()


def test_form_fields_are_16px_on_touch_devices(browser, base_url):
    """Safari на iPhone увеличивает страницу, когда палец попадает в поле со
    шрифтом меньше 16px, и обратно НЕ уменьшает: после одного касания поиска
    сайт остается приближенным, правый край текста уходит за экран (владелец,
    19 сентября 2026). Запретом масштабирования это не лечится — iOS его
    игнорирует, — поэтому держим саму причину."""
    routes = ["#/", "#/deals", "#/companies", "#/analytics", "#/assistant",
              "#/account?tab=subscriptions", "#/companies/g2f93d858"]
    ctx = browser.new_context(viewport={"width": 390, "height": 844},
                              has_touch=True, is_mobile=True)
    try:
        pg = ctx.new_page()
        small = {}
        for route in routes:
            pg.goto(base_url + "/" + route, wait_until="domcontentloaded")
            pg.wait_for_timeout(2200)
            toggle = pg.query_selector("#advtoggle")
            if toggle:
                toggle.click()
                pg.wait_for_timeout(400)
            found = pg.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                .filter(e => {
                    const b = e.getBoundingClientRect();
                    return (b.width || b.height) && parseFloat(getComputedStyle(e).fontSize) < 16;
                })
                .map(e => (e.id || e.className || e.tagName) + ' ' +
                          parseFloat(getComputedStyle(e).fontSize) + 'px')""")
            if found:
                small[route] = found
        assert not small, "поля мельче 16px — iPhone будет увеличивать страницу: %s" % small
    finally:
        ctx.close()


def test_the_deal_feed_can_be_narrowed_to_calendar_days(page, base_url):
    """Период выбирается числами календаря, а не только годом.

    Просьба владельца 22 сентября 2026: галочки «2025 / 2024» отвечают на
    «что было за год», но не на «что было с 1 марта по 30 апреля» — а именно
    так спрашивают, когда готовятся к встрече или пишут обзор за квартал.
    У конкурента (Aspring) такой выбор есть, и он читается как норма жанра.

    Два поля `input[type=date]` дают родной календарь браузера, без единой
    внешней библиотеки. Тест держит три вещи: отбор идет по ДАТЕ СДЕЛКИ,
    ссылка period переживает перезагрузку, и карточки, у которых известен
    только год, честно посчитаны отдельно, а не подмешаны в выборку по дням.
    """
    page.goto(f"{base_url}/#/deals?from=2025-03-01&to=2025-04-30&norealty=0")
    page.wait_for_timeout(2500)

    expected = page.evaluate(
        "DEALS.filter(d=>String(d.date||'').length===10"
        " && d.date>='2025-03-01' && d.date<='2025-04-30').length")
    assert expected > 0, "в базе нет сделок за этот период — выберите другой"

    shown = page.evaluate(
        "unifiedFeedItems().filter(it=>it.kind==='full'||it.kind).length")
    assert shown == expected, (shown, expected)

    # Карточки, датированные одним годом, в выборку по дням не попадают — и
    # об этом сказано вслух, иначе читатель решит, что сделок не было.
    note = page.evaluate("(document.querySelector('.feed-period-note')||{}).textContent||''")
    year_only = page.evaluate("DEALS.filter(d=>String(d.date||'').length===4 && d.date==='2025').length")
    if year_only:
        assert "только год" in note, note
        assert str(year_only) in note, (note, year_only)

    # Быстрая кнопка ставит обе даты и снимает галочки по годам.
    _open_filters(page, ".dr-q[data-q='90']")
    page.click(".dr-q[data-q='90']")
    page.wait_for_timeout(800)
    assert page.input_value("#dfrom") and page.input_value("#dto")
    assert page.evaluate("feedYear") == "Все"
    assert "from=" in page.evaluate("location.hash")


def test_an_object_of_a_deal_is_not_listed_among_companies(page, base_url):
    """Каталог «Компании» — про компании; здание открывается, но не числится.

    Владелец 22 сентября 2026 о профиле «проект добычи золота
    Быстринско-Ширинское»: «Это не компания. Это убрать надо.» Удалить
    нельзя — профиль стоит предметом реальной сделки, и плашка сторон ведет
    сюда. Поэтому он уходит из каталога, а страница остается и честно
    называет себя объектом.
    """
    page.goto(f"{base_url}/#/companies")
    page.wait_for_timeout(2500)
    catalog = page.evaluate("CATALOG_COMPANY_IDS().length")
    total = page.evaluate("Object.keys(COMPANIES).length")
    assert 0 < catalog < total, (catalog, total)
    assert page.evaluate("Object.values(COMPANIES).some(c=>c.asset)")

    # Подпись под каталогом считает то же, что показывает.
    head = page.evaluate("(document.querySelector('#coGrid p')||{}).textContent||''")
    assert str(catalog) in head, head

    # Ни один скрытый профиль не попал в сетку каталога.
    hidden_shown = page.evaluate(
        "companyRows().filter(r=>r.c.asset).length")
    assert hidden_shown == 0

    asset_id = page.evaluate("Object.keys(COMPANIES).find(id=>COMPANIES[id].asset)")
    page.goto(f"{base_url}/#/companies/{asset_id}")
    page.wait_for_timeout(1200)
    tags = page.evaluate("[...document.querySelectorAll('.tag')].map(e=>e.textContent.trim())")
    assert "Объект сделки" in tags, tags


def test_every_investment_adviser_in_the_catalog_has_at_least_one_deal(page, base_url):
    """У каждого инвестиционного консультанта каталога есть сделка в базе.

    Инвестиционных консультантов мы заводим ПО ИХ СДЕЛКАМ: фирма попадает в
    каталог потому, что названа организатором или финансовым консультантом в
    карточке. Значит, ноль сделок у такой фирмы — не «данных пока нет», а
    сломанный счетчик.

    Так и вышло 22 сентября 2026: у БКС стоял ноль при двух сделках.
    Регулярка была написана как `/\bБКС\b/`, а в JavaScript граница слова
    считается по латинице — кириллические буквы для `\w` не буквы, и
    выражение не совпадает никогда. На Python та же строка работает, поэтому
    проверка счетом вне браузера бага не видела. Отсюда и тест: считает в
    БРАУЗЕРЕ, тем же кодом, что и экран.

    Юридические фирмы (FIRMS) сюда НЕ входят намеренно: это справочник
    рынка, в нем есть фирмы, которых в наших сделках пока нет, и ноль у них
    — честное состояние, а не поломка.
    """
    page.goto(f"{base_url}/#/advisors")
    page.wait_for_timeout(2500)
    # С 3 октября 2026 лот на торгах без покупателя в счет не входит
    # (isListing) — но фирма, названная организатором такого лота, в каталоге
    # законно: считаем вместе с лотами.
    empty = page.evaluate("INV_FIRMS.map(f=>{const x=firmDeals(f.id,true);return [f.n, x.full.length+x.mini.length+x.bulk.length];}).filter(x=>x[1]===0)")
    assert not empty, f"инвестиционный консультант без единой сделки: {empty}"


# ---------- 3 октября 2026: вторая партия правок по фото владельца ----------

def test_deal_team_has_other_column_without_data_source_notes(page, base_url):
    """Команда сделки на карточке Ситибанка (владелец, 3 октября 2026): без
    «(по данным сайта фирмы)», без плашки «Полный список сторон мог не
    раскрываться», вид консультанта — строкой под именем, а консультант
    акционера покупателя — в колонке «Иные стороны сделки», не у покупателя."""
    visit(page, base_url, "#/deal/citibank")
    page.wait_for_selector(".team")
    team = page.locator(".team").inner_text()
    assert "по данным" not in team.lower() and "Полный список сторон" not in team
    assert page.locator(".team-note").count() == 0 and page.locator(".t-kind").count() == 0
    cols = {c.locator(".team-kind").text_content(): c.text_content() for c in page.locator(".team-col").all()}
    assert "Nextons" in cols.get("Иные стороны сделки", ""), cols
    # Nextons вела не «Ренессанс Капитал», а его акционера — так и написано
    nextons = page.locator(".team-item", has_text="Nextons").first.locator(".t-side").inner_text()
    assert "акционер покупателя" in nextons, nextons
    assert "Orion" in cols.get("Со стороны покупателя", "") and "Nextons" not in cols.get("Со стороны покупателя", "")
    # подпись под именем — вид консультанта и клиент, а не пересказ работы
    orion = page.locator(".team-item", has_text="Orion").first.locator(".t-side").inner_text()
    assert orion.startswith("юридический") and "Правовая проверка" not in orion, orion


def test_overview_shows_extra_context_without_a_blank_gap(page, base_url):
    """Блок «Дополнительный контекст» вставляется после отрисовки страницы с
    классом reveal и оставался с opacity:0 — на карточке «Ленты»/«Марии-Ра»
    это читалось как огромный пустой провал (владелец, 3 октября 2026)."""
    visit(page, base_url, "#/deal/gb7ea4703")
    page.wait_for_selector("#facts")
    page.wait_for_timeout(700)  # с 28 октября 2026 «Дополнительный контекст» и «Цель сделки» — на «Обзоре»
    assert page.locator(".extra-info").count() == 1
    assert page.evaluate("() => getComputedStyle(document.querySelector('.extra-info')).opacity") == "1"
    gaps = page.evaluate("""() => { const k=[...document.getElementById('facts').children]; const out=[];
        for(let i=0;i<k.length-1;i++){ out.push(Math.round(k[i+1].getBoundingClientRect().top - k[i].getBoundingClientRect().bottom)); }
        return out; }""")
    assert all(g <= 40 for g in gaps), gaps
    # «Цель сделки» стоит в том же списке, что и показатели: зазоры ровные
    assert page.locator("#facts .spec-list .spec-row", has_text="Цель сделки").count() == 1


def test_related_deals_fall_back_to_the_same_industry(page, base_url):
    """«Альфа Строй» (g4d017d5c): ни общей стороны, ни общей темы — блока
    «Похожие сделки» не было. Владелец 3 октября 2026: добирать по отрасли."""
    visit(page, base_url, "#/deal/g4d017d5c")
    page.wait_for_selector(".related")
    rel = page.locator(".related")
    assert rel.locator(".an-deal").count() == 3
    assert "та же отрасль" in rel.inner_text() and "Отрасль:" in rel.inner_text()


def test_deal_tools_are_two_groups_without_copy_link(page, base_url):
    """Кнопки карточки — двумя группами: карточка (подписка, уточнение) и
    «унести с собой» (PDF, текст, поделиться); «Скопировать ссылку» ушла в
    «Поделиться». На телефоне главная кнопка — во всю ширину, без переполнения."""
    visit(page, base_url, "#/deal/citibank")
    page.wait_for_selector(".deal-tools")
    assert page.locator(".deal-tools .tool-group").count() == 2
    assert page.locator("#copylink").count() == 0
    assert page.locator(".tool-group-share #sharedeal").count() == 1
    assert page.locator(".tool-group #watchdeal").count() == 1 and page.locator(".tool-group #fixdeal").count() == 1
    page.set_viewport_size({"width": 390, "height": 900})
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0
    primary = page.locator("#watchdeal").bounding_box()
    fix = page.locator("#fixdeal").bounding_box()
    # 27 октября 2026: все четыре действия на телефоне — одно под другим во всю ширину
    # («непонятно, почему не единообразно»), поэтому ширины равны.
    assert abs(primary["width"] - fix["width"]) <= 1 and primary["y"] < fix["y"], (primary, fix)
    page.set_viewport_size({"width": 1280, "height": 1000})


def test_correction_dialog_text_is_trimmed(page, base_url):
    visit(page, base_url, "#/deal/citibank")
    page.wait_for_selector("#fixdeal")
    page.click("#fixdeal")
    page.wait_for_selector(".dialog")
    assert "прочитает редакция" not in page.locator(".dialog").inner_text()
    assert "не холдинговая компания, а дочернее общество" in page.get_attribute("#correctionBody", "placeholder")
    page.click(".dialog-close")


def test_company_card_lists_the_advisors_it_worked_with(page, base_url):
    """Просьба владельца 3 октября 2026: на карточке компании — с какими
    консультантами она работает и сколько сделок у каждого."""
    visit(page, base_url, "#/companies/rencap")
    page.wait_for_selector(".co-advisors")
    block = page.locator(".co-advisors").inner_text()
    assert "консультанты в сделках компании" in block.lower() and "Orion" in block and "1 сделка" in block
    # консультант другой стороны (Skadden — у продавца) покупателю не приписан
    assert "Skadden" not in block
    visit(page, base_url, "#/companies/yandex")
    page.wait_for_selector(".co-advisors")
    assert page.locator(".co-advisors .co-adv").count() >= 3


def test_prep_buttons_show_a_short_label_in_the_chat(page, base_url):
    """Вопрос ассистенту от кнопок «Подготовка к встрече / собеседованию» в
    чате показывается короткой подписью, а не стеной служебного текста
    (владелец, 3 октября 2026)."""
    visit(page, base_url, "#/companies/yandex")
    page.wait_for_selector("#prepMeeting")
    page.click("#prepMeeting")
    # С 5 октября 2026 встреча начинается с вопросов к человеку; кто не хочет
    # рассказывать, жмет «Без подробностей» — и видит в чате эту же подпись.
    page.wait_for_selector("[data-prep-skip]")
    page.click("[data-prep-skip]")
    page.wait_for_selector(".msg.user")
    assert page.locator(".msg.user").first.inner_text().strip() == "Без подробностей — общая подготовка"


def test_feed_marks_a_card_with_a_fresh_stage_as_updated(page, base_url):
    """Владелец 26 сентября 2026 не нашел в ленте карточку штаб-квартиры
    «Швабе»: сделка августа закрылась 25 сентября, а в ленте стояла на своем
    месте без отметки. Этап моложе недели дает строке отметку «Обновлено»;
    второй строки у этапа по-прежнему нет.

    Карточка «Швабе» — недвижимость, а лента по умолчанию недвижимость прячет
    (`noRealty`): строку считаем с выключенным фильтром, иначе тест красный не
    из-за этапа (бэклог G32, 18–27 ноября 2026)."""
    visit(page, base_url, "#/")
    page.wait_for_selector(".deal-row")
    page.wait_for_function("typeof bulkLoaded !== 'undefined' && bulkLoaded", timeout=30000)
    got = page.evaluate("""() => {
      const today = new Date().toISOString().slice(0, 10);
      // страница одна на все тесты: соседний тест оставляет период «3 месяца», и
      // 25 декабря 2026 карточка от 25 сентября из него выпала
      const was = [noRealty, feedFrom, feedTo]; noRealty = false; feedFrom = feedTo = "";
      try { return probe(); } finally { [noRealty, feedFrom, feedTo] = was; }
      function probe(){
      const fresh = {id:'x1', title:'Т', date:'2026-01-10', added:'2026-01-12', type:'M&A', events:[{date:today, kind:'closed'}]};
      const stale = {id:'x2', title:'Т', date:'2026-01-10', added:'2026-01-12', type:'M&A', events:[{date:'2026-02-01', kind:'closed'}]};
      return {fresh: isUpdated(fresh), stale: isUpdated(stale),
              row: rowHtml.full(fresh), rows: unifiedFeedItems().filter(it => it.rec.id === 'ge957fc7b').length};
      }
    }""")
    assert got["fresh"] is True and got["stale"] is False
    assert "Обновлено" in got["row"] and "Новое" not in got["row"]
    assert got["rows"] == 1


def test_hero_tells_to_switch_off_vpn_while_the_base_loads(page, base_url):
    """Владелец 28 сентября 2026: «такая штука висит минуту и ничего не
    происходит» — нули с подписью «догружаем базу…». Пока база не пришла,
    первый экран сам советует отключить VPN."""
    visit(page, base_url, "#/")
    page.wait_for_selector(".hero-note")
    page.wait_for_function("typeof bulkLoaded !== 'undefined' && bulkLoaded", timeout=30000)
    got = page.evaluate("""() => {
      const was = bulkLoaded; bulkLoaded = false; renderDeals();
      const loading = document.querySelector('.hero-note').innerText;
      bulkLoaded = was; renderDeals();
      return {loading, loaded: document.querySelector('.hero-note').innerText};
    }""")
    assert "VPN" in got["loading"] and "догружаем" not in got["loading"], got["loading"]
    # "сделка/сделки" делят основу "сделк", а "сделОк" вставляет беглую
    # гласную перед "к" — общая часть всех трех форм короче: "дел".
    assert "VPN" not in got["loaded"] and "дел" in got["loaded"], got["loaded"]


# ---------- 3 октября 2026: партия после запуска ----------

def test_pdf_button_sits_in_the_card_header(page, base_url):
    """«Скачать PDF» — ненавязчиво сверху карточки (владелец, 3 октября 2026)."""
    visit(page, base_url, "#/deal/citibank")
    page.wait_for_selector("#downloaddeal")
    assert page.locator(".d-head #downloaddeal").count() == 1
    assert page.locator(".deal-tools #downloaddeal").count() == 0
    head = page.locator(".d-head").bounding_box(); btn = page.locator("#downloaddeal").bounding_box()
    assert btn["y"] < head["y"] + head["height"] / 2, (head, btn)


def test_advisors_rank_by_industry_when_an_industry_is_chosen(page, base_url):
    """Владелец 3 октября 2026: выбрал отрасль — консультанты ранжируются по
    числу сделок в ней, и у каждого видно, сколько таких сделок."""
    visit(page, base_url, "#/advisors")
    page.wait_for_selector("#advind")
    page.select_option("#advind", "ИТ и интернет")
    page.wait_for_timeout(600)
    # с 11 ноября 2026 партнеры стоят первыми; счет убывает отдельно у них и у остальных
    rows = page.evaluate("""() => [...document.querySelectorAll('.advisor-card')]
        .map(e => [e.classList.contains('brand') ? 1 : 0, parseInt(e.querySelector('.count-btn').innerText) || 0])""")
    k = sum(r[0] for r in rows)
    assert rows and [r[0] for r in rows] == [1] * k + [0] * (len(rows) - k), rows[:10]
    for part in (rows[:k], rows[k:]):
        counts = [r[1] for r in part]
        assert counts == sorted(counts, reverse=True), counts[:10]
    first = page.locator(".advisor-card .count-btn").first.inner_text()
    assert "в отрасли «ИТ и интернет»" in first, first
    page.select_option("#advind", "Все")
    page.wait_for_timeout(400)
    assert "в отрасли" not in page.locator(".advisor-card .count-btn").first.inner_text()


def test_listings_stay_in_the_feed_but_leave_the_ratings(page, base_url):
    """Лот на торгах без результата — не сделка. С 21 ноября 2026 таких
    карточек в базе нет вовсе (владелец: «удали», `drop_open_auction_lots.py`),
    и ворота притока их не пускают; проданный на торгах лот — обычная сделка
    и считается в аналитике."""
    visit(page, base_url, "#/")
    page.wait_for_selector(".deal-row")
    got = page.evaluate("""() => ({open: DEALS.filter(isListing).length,
      sold: DEALS.filter(d => d.type === "Продажа с торгов" && d.status === "Закрыта").length})""")
    assert got["open"] == 0, got
    assert got["sold"] > 0, got


def test_account_notifications_tab_has_no_dead_rows_and_fits_a_phone(browser, base_url):
    """Владелец 4 октября 2026 («надо налаживать личный кабинет»): на вкладке
    «Уведомления» висели две строки «Скоро» с запертыми переключателями,
    «Отметить все прочитанным» стояло над настройками, а не над списком, и
    вкладка «Профиль» обрезалась справа на телефоне."""
    for width in (360, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 900})
        errors = []
        try:
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
            pg.goto(base_url + "/#/", wait_until="domcontentloaded")
            email = "uved%d@example.com" % int(time.time() * 1000)
            reg = pg.evaluate("""async (email) => {
                const r = await fetch("/api/auth/register", {method:"POST", headers:{"Content-Type":"application/json"},
                    body: JSON.stringify({email, password:"testpass123", full_name:"Тест Тестов",
                        company:null, position:null, role:"individual"})});
                return r.status;
            }""", email)
            assert reg == 200
            pg.evaluate("location.hash = '#/account?tab=notifications'")
            pg.wait_for_selector("#prefGrid [data-pref=weekly_digest]", state="attached", timeout=10000)
            grid = pg.inner_text("#prefGrid")
            assert "Скоро" not in grid and "Сводка за неделю" in grid
            assert not pg.is_disabled("#prefGrid [data-pref=weekly_digest]"), "сводка заперта"
            assert "Каналы доставки" not in pg.inner_text("#app")
            # Кнопка «прочитано» — у списка, и только когда есть непрочитанное.
            assert pg.evaluate("document.getElementById('readAll').closest('.notif-head') !== null")
            pg.wait_for_function("document.getElementById('notifList').innerText.indexOf('Загружаем') < 0")
            assert pg.evaluate("document.getElementById('readAll').hidden") is True
            gap = pg.evaluate("""(() => {const t = document.querySelector('.account-tabs');
                const a = [...t.querySelectorAll('a')];
                return t.getBoundingClientRect().right - a[a.length-1].getBoundingClientRect().right;})()""")
            assert gap >= -1, "последняя вкладка обрезана на %d px при ширине %d" % (-gap, width)
            assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            assert not errors, errors[:3]
        finally:
            ctx.close()


def test_notifications_collapse_into_short_rows(page, base_url):
    """Владелец и партнер, 2 ноября 2026: «вот такой мэсс в личном кабинете».
    Новые сделки одной подписки за день — одна строка со списком названий,
    недельная сводка свернута, видны первые 12 строк."""
    page.goto(base_url + "/#/", wait_until="domcontentloaded")
    page.wait_for_function("typeof notifListHtml === 'function'")
    out = page.evaluate("""(() => {
      const now = new Date().toISOString();
      const sub = i => ({title: NOTIF_SUB_PREFIX + "Сделка " + i, body: "Совпало: отрасль «Недвижимость», сумма от 10 млн ₽.",
                         link: "#/deal/g" + i, is_read: false, created_at: now});
      const rows = [...Array(7)].map((_, i) => sub(i));
      rows.push({title: "Сводка «Компаса» за неделю", body: "За неделю в «Компасе» 14 новых сделок:\\n• А — закрыта",
                 is_read: true, created_at: now});
      for(let i = 0; i < 15; i++) rows.push({title: "Сделка обновлена " + i, body: "", is_read: true, created_at: now});
      const box = document.createElement("div"); box.innerHTML = notifListHtml(rows);
      return {items: box.querySelectorAll(".notif-item").length,
              hidden: box.querySelectorAll(".notif-item.notif-hidden").length,
              group: box.querySelector(".notif-item .notif-top b").textContent,
              groupLinks: box.querySelectorAll(".notif-deals li").length,
              groupHidden: box.querySelectorAll(".notif-deals li.notif-hidden").length,
              digestOpen: box.querySelector("details.notif-digest").open,
              digestHead: box.querySelector("details.notif-digest summary b").textContent,
              more: (box.querySelector("#notifMore") || {}).textContent};
    })()""")
    assert out["items"] == 17, out           # 7 по подписке — одна строка, сводка, 15 прочих
    assert out["group"] == "Недвижимость, от 10 млн ₽: 7 новых сделок", out
    assert out["groupLinks"] == 7 and out["groupHidden"] == 2, out
    assert out["digestOpen"] is False and out["digestHead"] == "Сводка за неделю · 14 новых сделок", out
    assert out["hidden"] == 5 and out["more"] == "Показать еще 5", out


def test_filter_in_the_link_shows_a_line_not_the_open_panel(page, base_url):
    """Партнер, 2 ноября 2026: по ссылке из канала («Сделки в Компасе» ведет
    на подборку года) открывалась вся панель фильтров, «никто не долистает до
    сделок». Панель закрыта, условие видно строкой над лентой со сбросом."""
    page.goto(base_url + "/#/deals?year=2025", wait_until="domcontentloaded")
    page.wait_for_selector(".feed-active", timeout=15000)
    assert not page.is_visible("#advpanel")
    line = page.inner_text(".feed-active")
    assert "год 2025" in line and "Сбросить" in line, line
    one = _feed_total(page)
    page.click(".feed-active #feedreset")
    page.wait_for_timeout(500)
    assert page.locator(".feed-active").count() == 0
    assert _feed_total(page) > one
    assert "year=" not in page.evaluate("location.hash")


def test_subscription_form_answers_in_every_outcome(browser, base_url):
    """4 октября 2026: человек выбрал «Уголь», вписал 1000, нажал — «вообще
    ничего не произошло». Форма молчала: ни подтверждения, ни ошибки, поле
    суммы на телефоне обрезалось до «От суммы, м». Теперь у нее есть ответ
    на каждый исход: пустая форма, успех, повтор, истекший вход."""
    ctx = browser.new_context(viewport={"width": 390, "height": 900})
    errors = []
    try:
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
        pg.goto(base_url + "/#/", wait_until="domcontentloaded")
        email = "ugol%d@example.com" % int(time.time() * 1000)
        assert pg.evaluate("""async (email) => (await fetch("/api/auth/register", {method:"POST",
            headers:{"Content-Type":"application/json"}, body: JSON.stringify({email,
            password:"testpass123", full_name:"Тест Тестов", role:"individual"})})).status""", email) == 200
        pg.evaluate("location.hash = '#/account?tab=subscriptions'")
        pg.wait_for_selector("#subForm", timeout=10000)
        pg.click("#subAdd")
        assert "Выберите отрасль" in pg.inner_text("#subMsg")
        pg.select_option("#subInd", "Уголь")
        pg.fill("#subMin", "1 000")
        pg.click("#subAdd")
        pg.wait_for_function("document.getElementById('subMsg').innerText.startsWith('Готово')", timeout=10000)
        assert "отрасль «Уголь» · сумма от 1 млрд ₽" in pg.inner_text("#subMsg")
        assert "отрасль «Уголь» · сумма от 1 млрд ₽" in pg.inner_text("#subList")
        assert pg.input_value("#subInd") == "", "форма не сбросилась — непонятно, ушла ли подписка"
        pg.select_option("#subInd", "Уголь")
        pg.fill("#subMin", "1000")
        pg.click("#subAdd")
        pg.wait_for_function("document.getElementById('subMsg').innerText.includes('уже есть')", timeout=10000)
        assert pg.locator("#subList .acct-row").count() == 1, "повторное нажатие завело вторую подписку"
        ctx.clear_cookies()
        pg.select_option("#subInd", "Агро")
        pg.click("#subAdd")
        pg.wait_for_function("document.getElementById('subMsg').innerText.includes('Вход истек')", timeout=10000)
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        assert not errors, errors[:3]
    finally:
        ctx.close()



def test_feed_period_filter_fits_a_phone_without_dead_icons(browser, base_url):
    """Владелец 5 октября 2026: кнопка «с начала года» переносилась на вторую
    строку и ломала ряд; поля дат и «Сбросить» вылезали за карточку
    фильтров; значки ⓘ у «Цены» и «Выручки» на телефоне не нажимались."""
    for width in (360, 390):
        # `#advpanel` несет класс `.reveal.in`, но стоит `display:none`, пока
        # фильтры закрыты, — открытие фильтров заново запускает CSS-анимацию
        # `fadeUp` (браузер не «помнит» прогресс через display:none), и клик
        # по кнопке внутри попадал в момент, когда панель еще непрозрачна.
        # Сайт сам умеет это выключать (`@media(prefers-reduced-motion:reduce)`,
        # static/index.html) — просим браузер о пониженной анимации, а не
        # гадаем с таймаутом, сколько ждать (KNOWN_ISSUES.md).
        ctx = browser.new_context(viewport={"width": width, "height": 900}, is_mobile=True, has_touch=True,
                                   reduced_motion="reduce")
        try:
            pg = ctx.new_page()
            pg.goto(base_url + "/#/deals", wait_until="domcontentloaded")
            pg.wait_for_selector("#advtoggle", timeout=15000)
            pg.click("#advtoggle")
            pg.wait_for_selector("#dfrom", state="attached", timeout=10000)
            quick = [t.strip() for t in pg.locator(".dr-q").all_inner_texts()]
            assert "с начала года" not in quick and quick == ["30 дней", "3 месяца", "полгода", "год"], quick
            tops = pg.evaluate("[...document.querySelectorAll('.dr-q')].map(b => Math.round(b.getBoundingClientRect().top))")
            assert len(set(tops)) == 1, "кнопки периода разъехались на две строки: %s" % tops
            pg.locator(".dr-q").first.click()
            over = pg.evaluate("""(() => {
                const card = document.querySelector('.dr').closest('label').parentElement.getBoundingClientRect();
                return [...document.querySelectorAll('#dfrom, #dto, .dr-clear')]
                  .filter(e => e.offsetParent !== null)
                  .map(e => Math.round(e.getBoundingClientRect().right - card.right));
            })()""")
            assert all(x <= 0 for x in over), "поле периода вылезает за карточку: %s" % over
            panel = pg.evaluate("document.getElementById('dfrom').closest('label').parentElement.innerText")
            assert "ⓘ" not in panel
            assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        finally:
            ctx.close()


def test_feed_filters_deals_that_needed_a_presidential_permit(page, base_url):
    """Идея партнера 5 октября 2026: отобрать сделки, которым понадобилось
    разрешение президента по указу № 520. Признак читается из «Согласований»
    карточки и ее событий-согласований; оговорки («может потребоваться») и
    указы о временном управлении разрешением не считаются."""
    from urllib.parse import quote
    page.goto(base_url + "/#/deals?appr=" + quote("Разрешение президента"), wait_until="domcontentloaded")
    page.wait_for_selector("#selappr", state="attached", timeout=15000)
    label = page.inner_text("#selappr .ms-txt")
    assert label.startswith("Разрешение президента ("), label
    got = page.evaluate("""(() => {
        const pres = DEALS.filter(d => dealApprovals(d).includes("Разрешение президента")).map(d => d.id);
        const kom = DEALS.filter(d => dealApprovals(d).includes("Правкомиссия по иностранным инвестициям")).map(d => d.id);
        const rows = [...document.querySelectorAll('#feedlist a[href^="#/deal/"]')].map(a => a.getAttribute("href").slice(7));
        return {pres, kom, rows};
    })()""")
    pres = set(got["pres"])
    assert len(pres) >= 30, len(pres)
    assert len(got["kom"]) >= 40, len(got["kom"])
    # Распоряжение президента — в «Согласованиях»; у «Софтэкса» — только в событии.
    for did in ("g2ab512d7", "g0f9ca0a0", "g96b1cdaf", "ge816c5b4"):
        assert did in pres, did
    # «Может потребоваться» и временное управление — не разрешение.
    for did in ("gef939ff4", "g7fc9f764", "g8a67edea"):
        assert did not in pres, did
    assert got["rows"] and set(got["rows"]) <= pres, set(got["rows"]) - pres
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0


def test_assistant_follow_up_skips_the_quick_answer_and_shows_it_is_thinking(browser, base_url):
    """Владелец 5 октября 2026: в продолжении диалога не нужно снова
    показывать быстрый ответ по базе (на «Какие из этих сделок самые
    крупные?» он выдавал крупнейшие сделки всей базы), а пока ассистент
    думает, это должно быть заметно."""
    ctx, pg, errors = _assistant_page(browser, base_url, 390)
    lookups, held = [], []
    answer = '{"answer": "Полный ответ модели", "intent": "general", "deals": [], "model": true}'
    try:
        pg.route("**/api/assistant/lookup", lambda route: (lookups.append(1), route.fulfill(
            status=200, content_type="application/json",
            body='{"answer": "Быстрый ответ по базе", "intent": "top", "deals": []}'))[1])
        # Ответ модели держим, пока тест сам его не отпустит: так видно, что
        # показывает экран, пока ассистент думает.
        pg.route("**/api/ask", lambda route: held.append(route))

        def release():
            pg.wait_for_function("1", timeout=1000)
            while not held:
                pg.wait_for_timeout(100)
            held.pop(0).fulfill(status=200, content_type="application/json", body=answer)

        pg.fill("#q", "Какие сделки вела фирма Nextons?")
        pg.click("#send")
        pg.wait_for_selector(".msg.ai .ai-thinking .ai-dots i", timeout=5000)
        release()
        pg.wait_for_function("document.body.innerText.includes('Полный ответ модели')", timeout=10000)
        assert len(lookups) == 1, "первый вопрос диалога — с быстрым ответом"

        pg.fill("#q", "Какие из этих сделок самые крупные?")
        pg.click("#send")
        pg.wait_for_selector(".msg.ai.wait .ai-dots i", timeout=5000)
        assert pg.locator(".msg.ai.wait .ai-dots i").first.evaluate(
            "e => getComputedStyle(e).animationName") == "aiDot"
        pg.wait_for_timeout(600)
        assert "Быстрый ответ по базе" not in pg.locator(".msg.ai.wait").inner_text()
        release()
        pg.wait_for_function("[...document.querySelectorAll('.msg.ai')].pop().innerText.includes('Полный ответ модели')",
                             timeout=10000)
        assert len(lookups) == 1, "в продолжении диалога быстрый ответ по базе показываться не должен"
        assert not [e for e in errors if "pageerror" in e], errors
    finally:
        for route in held:
            route.abort()
        ctx.close()


def test_economist_does_not_repeat_the_overview_sum(page, base_url):
    """Владелец 27 октября 2026: «в обзоре „сумма“, а в экономисте „сумма
    сделки“ с той же цифрой — это же бред». Та же цена в «Экономисте» не
    повторяется; у лота на торгах «Начальная цена лота» остается — это
    другое число по смыслу."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    norm = lambda v: "".join(str(v or "").split()).lower()  # noqa: E731
    deal = next(d for d in base["deals"] if d.get("status") == "Закрыта" and norm(d.get("sum")) and isinstance(d.get("eco"), dict)
                and norm(d["eco"].get("sum")) == norm(d.get("sum")) and norm(d["eco"].get("context")))
    page.goto(base_url + "/#/deal/" + deal["id"], wait_until="domcontentloaded")
    page.wait_for_selector("#facts", timeout=15000)
    page.get_by_text("Финансы", exact=True).first.click()
    page.wait_for_timeout(500)
    text = page.inner_text("#facts")
    assert "Сумма сделки" not in text and deal["sum"] not in text


def test_deal_card_never_shows_raw_fact_quotes(page, base_url):
    """Владелец 27 октября 2026 (карточка «Т-Технологий»): «мы никогда не
    оставляем дословные цитаты в карточке — пересказ своими словами, цитаты
    остаются на фоне». Слой фактов с сентября выводил под источниками блок
    «Подтверждено цитатой из источника» с сырыми выдержками читателя (вместе
    с шапкой страницы: время, «Поделиться», счетчики). Блок снят; цитаты из
    `facts` на экран не попадают."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    deal = next(d for d in base["deals"] if any(isinstance(v, dict) and v.get("basis") == "verified" and v.get("quote")
                                                for v in (d.get("facts") or {}).values()))
    quotes = [str(v["quote"]) for v in deal["facts"].values() if isinstance(v, dict) and v.get("basis") == "verified" and v.get("quote")]
    page.goto(base_url + "/#/deal/" + deal["id"], wait_until="domcontentloaded")
    page.wait_for_selector(".deal-head, h1", timeout=15000)
    page.wait_for_timeout(800)
    assert page.locator(".fact-verified").count() == 0
    text = page.inner_text("#app")
    assert "Подтверждено цитатой" not in text
    for q in quotes:
        assert q.strip()[:60] not in text, "цитата читателя попала на экран: %r" % q[:80]


def test_deal_without_a_sum_says_not_disclosed_not_no_data(page, base_url):
    """Владелец 1 октября 2026: «„Нет данных“ надо меньше делать». На «Обзоре»
    карточки без поля суммы крупно стояло «Нет данных» (200 карточек) — из
    ленты подпись убрали раньше, с карточки нет. Теперь «Не раскрыта», как в
    постах канала, а пояснение говорит, что в источниках цены нет."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    deal = next(d for d in base["deals"] if not str(d.get("sum") or "").strip()
                and d.get("type") != "Продажа с торгов")
    page.goto(base_url + "/#/deal/" + deal["id"], wait_until="domcontentloaded")
    page.wait_for_selector(".fact-note", timeout=15000)
    text = page.inner_text("#app")
    assert "Нет данных" not in text
    assert "Не раскрыта" in text and "отсутствует информация о цене сделки" in text
    # 6 октября 2026: «когда не видно ценника — сделать меньше». Подпись без
    # цены мельче настоящей суммы и приглушена.
    size = page.evaluate("parseFloat(getComputedStyle(document.querySelector('.stat-hero .stat-num')).fontSize)")
    assert page.locator(".stat-hero .stat-num.na").count() == 1 and size <= 24, size


def test_materials_page_has_no_empty_webinar_card(page, base_url):
    """Владелец 6 октября 2026: карточку «Первый вебинар готовится. Анонсы и
    записи появятся здесь» убрать — пока вебинаров нет, под карточками заявки
    ничего не стоит, и строка над ними не обещает «ниже анонсы»."""
    visit(page, base_url, "#/materials/webinars")
    page.wait_for_selector(".materials-pitch")
    page.wait_for_timeout(800)
    text = page.inner_text("#app")
    assert "Первый вебинар" not in text and "появятся здесь" not in text, text[-300:]
    assert "ниже анонсы" not in text
    # 9 ноября 2026 строка «Раздел открылся недавно: анонсы … появятся позже»
    # снята: над карточками заявки встал блок «Мероприятия» (одобренный макет
    # 29 октября), и строка противоречила бы готовому анонсу.
    assert "Раздел открылся недавно" not in text


def _events_page(browser, base_url, day, hash_, width=1280):
    """Страница с подмененным «сегодня» (полдень по Москве): мероприятия делятся
    на предстоящие и прошедшие по дате, и тест не должен зависеть от календаря."""
    import datetime as _dt
    pg = browser.new_page(viewport={"width": width, "height": 900})
    pg.crashes = []
    pg.on("pageerror", lambda e: pg.crashes.append(f"pageerror: {e}"))
    pg.clock.set_fixed_time(_dt.datetime.fromisoformat(day + "T12:00:00+03:00"))
    pg.goto(base_url + "/" + hash_, wait_until="networkidle")
    pg.wait_for_timeout(900)
    return pg


def test_materials_lists_events_and_event_page_opens(browser, base_url):
    """Владелец, 9 ноября 2026: «Макет мероприятия можешь выкладывать». Блок
    «Мероприятия» стоит над карточками заявки, строка ведет на страницу форума,
    где есть регистрация через нашу ссылку, материалы, программа и организаторы.
    «Сегодня» подменено на 10 ноября 2026: до форума, пока регистрация открыта."""
    page = _events_page(browser, base_url, "2026-11-10", "#/materials")
    page.wait_for_selector(".evl")
    # 9 ноября 2026 (владелец и партнер): «Материалы» — вкладками, как виды консультантов;
    # по умолчанию «Мероприятия», заявки «Вести колонку…» — в своих вкладках.
    tabs = [t.strip() for t in page.locator(".mat-tabs button").all_inner_texts()]
    assert [t.lower() for t in tabs] == ["мероприятия", "колонки", "вебинары", "авторам"], tabs
    assert page.locator(".mat-tabs button.on").inner_text().strip().lower() == "мероприятия"
    assert page.locator(".materials-pitch").count() == 0
    page.click("[data-mt=columns]")
    page.wait_for_selector(".materials-pitch [data-pitch=column]")
    assert page.url.endswith("#/materials/columns")
    page.click("[data-mt=events]")
    page.wait_for_selector(".evl-item")
    for w in (320, 390):   # четыре вкладки — в одну строку на любом айфоне (9 ноября 2026)
        page.set_viewport_size({"width": w, "height": 800})
        page.wait_for_timeout(200)
        tops = page.evaluate("[...document.querySelectorAll('.mat-tabs button')].map(b=>Math.round(b.getBoundingClientRect().top))")
        assert len(set(tops)) == 1, (w, tops)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.click(".evl-item[href='#/event/ma-forum-2026']")
    page.wait_for_selector(".ev-hero")
    text = page.inner_text("#app")
    for part in ("Регистрация", "Материалы форума", "Программа", "Организаторы", "Информационный партнер"):
        assert part in text or part.upper() in text, part
    assert page.get_attribute(".ev-cta", "href").startswith("/go/ma-forum-2026")
    names = page.locator(".ev-org a").all_inner_texts()
    assert [n.strip() for n in names] == ["Orion", "Stonebridge Legal", "АЛРУД", "ККМП", "Никольская Консалтинг"], names
    assert "Страницы фирм" not in text
    widths = page.evaluate("[...document.querySelectorAll('.ev-org a')].map(a=>Math.round(a.getBoundingClientRect().width))")
    assert len(set(widths)) == 1, widths   # ровная сетка: все прямоугольники одной ширины
    page.close()


def test_page_source_does_not_name_the_team():
    """Владелец 5 октября 2026: «чтобы нигде не было индикаторов, кто создал
    „Компас“». Исходник страницы видит любой посетитель, а в комментариях
    стояли имена партнеров и ссылки на внутренний файл правил."""
    import re as _re
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    found = sorted(set(m.group(0) for m in _re.finditer(
        r"Ксюш\w*|Арт[ее]м\w*|Асоян|Белкин|belkin|CLAUDE\.md|Claude|Anthropic|gmail", html, _re.I)))
    assert not found, found


def test_footer_sources_do_not_name_rbc_or_forbes(page, base_url):
    """Владелец 5 октября 2026: «РБК и Forbes нужно из источников данных
    удалить, внизу страницы». В подвале остаются Интерфакс, Коммерсантъ и
    Ведомости; у каждой сделки источник по-прежнему в ее карточке."""
    page.goto(base_url + "/#/", wait_until="domcontentloaded")
    page.wait_for_selector("footer .foot-h", state="attached", timeout=15000)
    col = page.evaluate("""[...document.querySelectorAll('footer .foot-col')]
        .find(c => c.querySelector('.foot-h').textContent.includes('Источники данных')).innerText""")
    assert "РБК" not in col and "Forbes" not in col, col
    assert "Интерфакс" in col and "Коммерсантъ" in col and "Ведомости" in col
    assert page.locator('footer a[href*="rbc.ru"], footer a[href*="forbes.ru"]').count() == 0


def test_reader_pages_have_no_internal_jargon(page, base_url):
    """Владелец 5 октября 2026: «куча иишного вординга вроде „цена не
    подтверждена двумя чтениями“ — чтобы такого нигде не было». Обход
    экранов, где такие слова жили: аналитика, карточки сделок с цитатами,
    профиль под санкциями, консультанты, отрасль."""
    import json as _json
    base = _json.loads(Path("static/data/deals_promoted.json").read_text(encoding="utf-8"))
    verified = [d["id"] for d in base["deals"]
                if any(((d.get("facts") or {}).get(k) or {}).get("basis") == "verified" for k in ("price", "stake", "date"))][:4]
    jargon = re.compile(r"(?<![а-яё])(?:чтени[а-яё]*|прочитан[а-яё]*|знаменател[а-яё]*|числител[а-яё]*|честн[а-яё]* пуст[а-яё]*)"
                        r"|в деньги не идет|по тексту карточки|двумя чтениями|линз[аыу]|в карточке не сказано", re.I)
    pages = ["#/", "#/analytics", "#/advisors", "#/advisors/nextons", "#/companies/gf79d11d3",
             "#/industry/" + "Ритейл"] + ["#/deal/" + i for i in verified]
    found = {}
    for h in pages:
        page.goto(base_url + "/" + h, wait_until="domcontentloaded")
        page.wait_for_timeout(900)
        text = page.inner_text("#app")
        hits = sorted({m.group(0) for m in jargon.finditer(text)})
        if hits:
            found[h] = hits
    assert not found, found


def test_assistant_answer_never_shows_raw_link_brackets(page, base_url):
    """Тот же случай на странице: и уже сохраненные ответы с «] (#/deal/…)»
    показываются ссылкой, а адрес в скобках без названия не виден."""
    page.goto(base_url + "/#/", wait_until="domcontentloaded")
    page.wait_for_function("typeof mdToHtml === 'function'", timeout=15000)
    html = page.evaluate("""mdToHtml('• [покупка ТРЦ «Триумф Молл»] (#/deal/g5ddac2b5)\\n'
        + '• продажа сети «Апрель» (#/deal/g34b9af03)')""")
    assert '<a href="#/deal/g5ddac2b5">покупка ТРЦ «Триумф Молл»</a>' in html
    assert "(#/deal/" not in html and "[" not in html and "]" not in html
    # «- - пункт» — один пункт без лишней черточки (5 октября 2026).
    li = page.evaluate("mdToHtml('- - **Сделка** — покупатель\\n- **Важно**: одна черта')")
    assert li == "<ul><li><b>Сделка</b> — покупатель</li><li><b>Важно</b>: одна черта</li></ul>", li



def test_hero_button_stays_in_one_place_across_slides(browser, base_url):
    """Кнопка героя одна на все пять слайдов и стоит в одной точке.

    Владелец 12 октября 2026: «чтобы кнопки были в одном месте, чтобы плавно
    при переходе одна кнопка и текст перетекали в другую». Коробка кнопки —
    общий слой `.hs-bar` поверх слайдов, абзац у всех слайдов одной высоты;
    на каждом слайде место под кнопку (`.hs-gap`) должно совпадать с ней,
    иначе кнопка ляжет на текст или повиснет в пустоте.
    """
    for w, h in ((390, 844), (375, 667), (1440, 900)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        try:
            pg = ctx.new_page()
            pg.goto(base_url + "/#/", wait_until="networkidle")
            pg.wait_for_timeout(1500)
            seen = []
            for i in range(5):
                pg.evaluate(f"document.querySelectorAll('.hs-dots button')[{i}].click()")
                pg.wait_for_timeout(900)
                seen.append(pg.evaluate("""() => {
                  const bar = document.querySelector('.hs-bar').getBoundingClientRect();
                  const s = document.querySelector('.hs-slide.on');
                  const gap = s.querySelector('.hs-gap').getBoundingClientRect();
                  const p = s.querySelector('.hs-in p');
                  return {top: Math.round(bar.top), gapBottom: Math.round(gap.bottom), barBottom: Math.round(bar.bottom),
                          label: document.querySelector('.hs-bar a.on').textContent,
                          clipped: p.scrollHeight > p.clientHeight + 1};
                }"""))
            assert len({x["top"] for x in seen}) == 1, (w, seen)
            assert all(x["gapBottom"] == x["barBottom"] for x in seen), (w, seen)
            assert not any(x["clipped"] for x in seen), (w, seen)
            assert [x["label"] for x in seen] == ["Смотреть сделки", "Открыть компании", "Открыть консультантов",
                                                  "Открыть аналитику", "Открыть ассистента"], seen
        finally:
            ctx.close()


def test_hero_dots_visible_in_short_in_app_browser(browser, base_url):
    """Точки слайдера видны в невысоком окне встроенного браузера телеграма.

    12 октября 2026: у партнера владельца в телеграме не было видно кружков
    перелистывания — герой на телефоне был выше видимой части окна (снизу у
    телеграма своя панель), и точки уходили под нее. Теперь высота героя не
    больше высоты окна. В тот же день — у друга владельца в Safari на айфоне:
    панель адреса там плавает поверх нижних ~90px страницы. Поэтому на
    телефоне точки стоят под абзацем, далеко от нижнего края окна.
    """
    for w, h in ((390, 620), (375, 560), (430, 700), (390, 844), (430, 932)):
        ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True)
        try:
            pg = ctx.new_page()
            pg.goto(base_url + "/#/", wait_until="networkidle")
            pg.wait_for_timeout(1200)
            bottom = pg.evaluate("document.querySelector('.hs-dots').getBoundingClientRect().bottom")
            assert bottom <= h - 150, f"{w}×{h}: точки у нижнего края окна ({bottom}px) — их закроет панель браузера"
        finally:
            ctx.close()


def test_feed_hides_real_estate_with_one_button(browser, base_url):
    """Недвижимость в ленте скрыта по умолчанию (владелец, 4 ноября 2026; до
    этого — кнопкой «Убрать недвижимость», 12 октября: новичок принимает
    «Компас» за портал недвижимости). Кнопка «Вернуть недвижимость» возвращает
    сделки, в адресе — norealty=0; повторное нажатие прячет снова."""
    pg = browser.new_page(viewport={"width": 1280, "height": 900})
    try:
        pg.goto(base_url + "/#/", wait_until="networkidle")
        pg.wait_for_selector("#norealty")
        rows = lambda: pg.evaluate("[...document.querySelectorAll('#feedlist .deal-row')].filter(r=>/Недвижимость/i.test(r.innerText)).length")
        assert rows() == 0
        assert pg.inner_text("#norealty") == "Вернуть недвижимость"
        pg.click("#norealty"); pg.wait_for_timeout(300)
        assert rows() > 0, "после «Вернуть недвижимость» в первой странице ленты нет недвижимости"
        assert "norealty=0" in pg.evaluate("location.hash")
        assert pg.inner_text("#norealty") == "Убрать недвижимость"
        pg.click("#norealty"); pg.wait_for_timeout(300)
        assert rows() == 0
        assert "norealty" not in pg.evaluate("location.hash")
    finally:
        pg.close()


def test_advisors_industry_lists_only_firms_with_deals(browser, base_url):
    """Выбрана отрасль — в каталоге консультантов только фирмы со сделками в
    ней, без хвоста «в отрасли сделок нет» (владелец, 12 октября 2026). Есть
    вкладка Executive Search."""
    pg = browser.new_page(viewport={"width": 1280, "height": 900})
    try:
        pg.goto(base_url + "/#/advisors", wait_until="networkidle")
        pg.wait_for_selector("#advind")
        total = pg.evaluate("document.querySelectorAll('.advisor-card').length")
        pg.select_option("#advind", "Банки"); pg.wait_for_timeout(300)
        n = pg.evaluate("document.querySelectorAll('.advisor-card').length")
        empty = pg.evaluate("document.querySelectorAll('.advisor-card .count-btn.empty').length")
        assert 0 < n < total and empty == 0, (total, n, empty)
        assert pg.locator("[data-t=exec]").inner_text() == "Executive Search"
    finally:
        pg.close()


@pytest.mark.parametrize("width", [360, 1280])
def test_my_company_tab_sends_a_claim_without_errors_or_overflow(browser, base_url, width):
    """Кабинет компании (14 октября 2026): вкладка «Моя компания» открывается,
    поиск находит фирму, заявка уходит и видна «На проверке»; на странице
    фирмы — строка о заявке. Без ошибок и без прокрутки вбок."""
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    errors = []
    try:
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
        pg.goto(base_url + "/#/advisors/alumni", wait_until="domcontentloaded")
        pg.wait_for_selector("#claimOpen", timeout=15000)
        pg.click("#claimOpen")
        assert "Войдите" in pg.inner_text("#claimLine")
        email = "kabinet%d_%d@example.com" % (width, int(time.time() * 1000))
        assert pg.evaluate("""async (email) => (await fetch("/api/auth/register", {method:"POST",
            headers:{"Content-Type":"application/json"}, body: JSON.stringify({email, password:"testpass123",
            full_name:"Тест Тестов", company:null, position:null, role:"individual"})})).status""", email) == 200
        pg.evaluate("location.hash = '#/account?tab=company'")
        pg.wait_for_selector("#claimQ", timeout=10000)
        assert "как это работает" in pg.inner_text("#claimBody").lower()
        assert pg.inner_text(".account-tabs a.on").strip().lower() == "моя компания"
        pg.fill("#claimQ", "alumni")
        pg.wait_for_selector("#claimHits [data-pick]", timeout=5000)
        pg.click("#claimHits [data-pick]")
        pg.fill(".claim-hit-form [name=position]", "Основатель")
        pg.click(".claim-hit-form button[type=submit]")
        pg.wait_for_function("document.getElementById('claimBody').innerText.includes('На проверке')", timeout=10000)
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "горизонтальное переполнение %spx на %spx" % (over, width)
        pg.evaluate("location.hash = '#/advisors/alumni'")
        pg.wait_for_function("(document.getElementById('claimLine')||{}).innerText?.includes('проверяем')",
                             timeout=10000)
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over == 0, "переполнение на странице фирмы %spx на %spx" % (over, width)
        assert not errors, "ошибки в консоли: %s" % errors[:3]
    finally:
        ctx.close()


def _sector_table_payload(deal_id):
    """Ответ /api/analytics/sector-multiples в форме deal_multiples.sector_table."""
    import deal_multiples as dm
    rows = []
    for i, (ind, year, ps) in enumerate([("Ритейл", 2024, 1.0), ("Ритейл", 2024, 2.0), ("Ритейл", 2024, 3.0),
                                         ("Порты и инфраструктура", 2023, 40.0),
                                         ("Химия и удобрения и производство очень длинного названия", 2025, 1.5)]):
        m = {k: {"status": "no_data", "value": None, "note": ""} for k in dm.SECTOR_METRICS}
        for k in dm.SECTOR_METRICS:
            m[k] = {"status": "outlier" if ps > 30 else "ok", "value": ps, "note": "",
                    "denominator_year": year - 1, "source": "ФНС"}
        m["pe"] = {"status": "not_applicable", "value": None, "note": "чистый убыток",
                   "denominator_year": year - 1, "source": "ФНС"}
        rows.append({"id": deal_id if i == 0 else "x%d" % i, "title": "Сделка номер %d с очень длинным названием" % i,
                     "year": year, "industry": ind, "target_id": "", "target_name": "ООО Тест", "confidence": "verified",
                     "sum_rub": 1e9, "price_full_rub": 2e9, "price_basis": "scaled", "stake": 50.0,
                     "price_scope": "package", "price_fx": None, "metrics": m})
    return dm.sector_table(rows, 1000)


def test_sector_multiples_table_on_analytics_and_deal_card(browser, base_url):
    """Таблица «Мультипликаторы по отраслям» (19 октября 2026): выбор
    мультипликатора, медиана при трех сделках, прочерк с подсказкой, список
    сделок по клику, выгрузка CSV; на телефоне таблица прокручивается внутри
    блока, страница не едет. На карточке сделки — блок «оценка» со ссылкой
    на методику."""
    base = json.load(open("static/data/deals_promoted.json", encoding="utf-8"))
    deals = base["deals"] if isinstance(base, dict) and "deals" in base else base
    deals = list(deals.values()) if isinstance(deals, dict) else deals
    deal_id = next(d["id"] for d in deals if (d.get("eco") or {}).get("sum") and d.get("target")
                   and str(d.get("date") or "") >= "2024")
    for width in (360, 390, 1280):
        ctx = browser.new_context(viewport={"width": width, "height": 900})
        try:
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            payload = json.dumps(_sector_table_payload(deal_id))
            ctx.route("**/api/analytics/sector-multiples", lambda route: route.fulfill(
                status=200, content_type="application/json", body=payload))
            pg.goto(base_url + "/#/analytics", wait_until="networkidle")
            pg.wait_for_selector("#sectorMultCard .smult-table", timeout=15000)
            body = pg.inner_text("#sectorMultCard")
            assert "EV / операционная прибыль" in body and "P/BV" in body
            assert "×2" in body and "3 сделки" in body          # медиана «Ритейла» за 2024
            assert pg.locator("#sectorMultCard .smult-dash").count() >= 1   # одна сделка — прочерк
            assert "для медианы нужно не меньше 3" in pg.locator("#sectorMultCard .smult-dash").first.get_attribute("title") \
                or "границами" in pg.locator("#sectorMultCard .smult-dash").first.get_attribute("title")
            pg.click("#sectorMultCard [data-sind='%s'][data-syear='2024']" % "%D0%A0%D0%B8%D1%82%D0%B5%D0%B9%D0%BB")
            assert pg.locator("#smultList li").count() == 3
            pg.click("#sectorMultCard [data-smetric='pe']")
            assert "Под этот выбор сделок пока нет" in pg.inner_text("#sectorMultCard")   # P/E убыточных — «не применим»
            assert pg.locator("[data-smultcsv]").count() == 1
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0, width
            pg.goto(base_url + "/#/deal/" + deal_id, wait_until="networkidle")
            pg.click("[data-l='fin']")
            pg.wait_for_selector(".deal-mult", timeout=15000)
            card = pg.inner_text(".deal-mult")
            assert "оценка" in card.lower() and "не применим" in card and "не EV/EBITDA" in card
            assert pg.locator(".deal-mult a[href='#/analytics']").count() == 1
            assert pg.evaluate(
                "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0, width
            assert not errors, errors
            pg.close()
        finally:
            ctx.close()


def test_company_page_shows_signs_of_possible_deals_only_when_there_are_any(browser, base_url):
    """Блок «Признаки возможных сделок» (партнер владельца, 19 октября 2026):
    2–4 строки «дата — что заявлено — источник» и кнопка «Разобрать с
    ассистентом», которая уходит с контекстом страницы. Нет признаков —
    блока нет. Файл признаков подменяется: тест не зависит от того, что
    сегодня собрал приток. Ширины — 360/390/1280, без переполнения."""
    rows = [
        {"id": "s1", "company_id": "gcafc31dc", "date": "2026-09-11", "kind": "sell",
         "summary": "ВТБ — возможная продажа: Росгосстрах", "source": ["Известия", "https://iz.ru/x"],
         "origin": "news"},
        {"id": "s2", "company_id": "gcafc31dc", "date": "2026-06", "kind": "investor",
         "summary": "ВТБ — ищет инвестора или партнера для очень длинного названия направления бизнеса "
                    "Оченьдлинноеназваниеактиваизсорокабуквбезпробеловвообще",
         "source": ["Коммерсантъ", "https://www.kommersant.ru/doc/1"], "origin": "card_text", "deal_id": "nope"},
        {"id": "s3", "company_id": "gcafc31dc", "date": "2025-02-01", "kind": "sell", "summary": "ВТБ — x",
         "source": ["РБК", "https://www.rbc.ru/1"], "origin": "card"},
        {"id": "s4", "company_id": "gcafc31dc", "date": "2024-02-01", "kind": "sell", "summary": "ВТБ — y",
         "source": ["РБК", "https://www.rbc.ru/2"], "origin": "card"},
        {"id": "s5", "company_id": "gcafc31dc", "date": "2023-02-01", "kind": "sell", "summary": "ВТБ — пятый",
         "source": ["РБК", "https://www.rbc.ru/3"], "origin": "card"},
    ]
    body = json.dumps({"updated": "2026-10-19", "signals": rows}, ensure_ascii=False)
    for width in WIDTHS:
        ctx = browser.new_context(viewport={"width": width, "height": 900})
        ctx.route("**/static/data/signals.json",
                  lambda r: r.fulfill(status=200, content_type="application/json", body=body))
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        try:
            pg.goto(base_url + "/#/companies/gcafc31dc", wait_until="domcontentloaded")
            pg.wait_for_selector(".co-signals li", timeout=20000)
            items = pg.locator(".co-signals li")
            assert items.count() == 4, "показываем не больше четырех строк"
            first = items.first.inner_text()
            assert first.startswith("11 сентября 2026") and "Возможная продажа: Росгосстрах" in first, first
            assert "ВТБ —" not in first, "имя компании на ее же странице не повторяется"
            assert pg.locator(".co-signals li a[href='https://iz.ru/x']").count() == 1
            assert "пятый" not in pg.inner_text(".co-signals")
            assert "признаки возможных сделок" in pg.inner_text(".co-signals").lower()
            over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert over == 0, "горизонтальное переполнение %spx на %spx" % (over, width)
            if width == 390:
                with pg.expect_request(lambda r: "/api/assistant/lookup" in r.url and r.method == "POST") as req:
                    pg.click("#askSignals")
                sent = json.loads(req.value.post_data or "{}")
                assert (sent.get("context_type"), sent.get("context_id")) == ("company", "gcafc31dc")
                assert "сделки" in sent.get("question", "")
            pg.goto(base_url + "/#/companies/gda7d982b", wait_until="domcontentloaded")
            pg.wait_for_selector("h1", timeout=20000)
            pg.wait_for_timeout(800)
            assert pg.locator(".co-signals").count() == 0, "без признаков блока нет"
            assert not errors, "ошибки в консоли: %s" % errors[:3]
        finally:
            ctx.close()


def test_deal_without_a_price_offers_the_compass_estimate(page, base_url):
    """Владелец 26 октября 2026: у сделки с нераскрытой ценой — зеленая кнопка
    «Анализ Компаса», по нажатию — расчет с объяснением. У сделки с ценой
    кнопки нет."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    candidates = [d for d in base["deals"] if str(d.get("sum") or "").startswith("Не раскрыт")
                  and ((d.get("facts") or {}).get("price") or {}).get("meaning") not in ("disclosed", "foreign_currency", "auction_start")
                  and d.get("type") == "M&A" and d.get("ind") != "Недвижимость"]
    # Кнопка есть только там, где есть чем считать (29 октября 2026): берем
    # первую сделку, по которой сайт отвечает «есть чем».
    no_price = next(d for d in candidates[:40]
                    if page.request.get(base_url + "/api/deals/" + d["id"] + "/price-estimate?probe=1").json().get("available"))
    page.goto(base_url + "/#/deal/" + no_price["id"], wait_until="domcontentloaded")
    page.wait_for_selector("#pe-btn", timeout=15000)
    bg = page.evaluate("getComputedStyle(document.getElementById('pe-btn')).backgroundColor")
    assert bg == "rgb(15, 43, 33)", bg  # темно-зеленая, как «Разобрать» и «Спросить» (владелец, 27 октября 2026)
    # кнопка «Посчитать» — в самом блоке «Сумма», панель выдвигается там же
    assert page.locator(".stat-hero.pe-host #pe-btn").inner_text().strip() == "Посчитать"
    page.click("#pe-btn")
    # 12 ноября 2026: пока считает, кнопка сжата в круглый компас; потом раскрывается в «Свернуть»
    page.wait_for_timeout(700)
    box = page.locator("#pe-btn.busy").bounding_box()
    assert box and abs(box["width"] - box["height"]) <= 1, box
    assert page.locator("#pe-btn .pe-ico svg").evaluate("e=>getComputedStyle(e.parentNode).opacity") == "1"
    page.wait_for_selector(".pe-panel.open .pe-tailwrap.in", timeout=60000)
    page.wait_for_timeout(700)
    assert page.locator("#pe-btn").inner_text().strip() == "Свернуть"
    assert page.locator("#pe-btn").bounding_box()["width"] > box["width"] * 2
    txt = page.inner_text(".pe-panel").lower()
    assert "анализ компаса" in txt and "как считали" in txt and "спросить ассистента" in txt
    # Хотя бы один раскрывающийся раздел с данными (с 19 ноября 2026 строки
    # «что есть» живут в разделах .pe-fold: «По базе Компаса», «Оценки источников»…)
    assert page.locator(".pe-panel .pe-fold").count() >= 2
    page.click("#pe-btn")
    page.wait_for_timeout(700)
    assert page.locator(".pe-panel.open").count() == 0
    priced = next(d for d in base["deals"] if ((d.get("facts") or {}).get("price") or {}).get("meaning") == "disclosed"
                  and d.get("type") == "M&A")
    page.goto(base_url + "/#/deal/" + priced["id"], wait_until="domcontentloaded")
    page.wait_for_selector(".stat-hero", timeout=15000)
    assert page.locator("#pe-btn").count() == 0


def test_realty_deals_have_no_price_estimate(page, base_url):
    """Партнер 31 декабря 2026 о 710 объектах «Магнита»: у сделок с недвижимостью
    «считалки» нет — мультипликаторы компаний к зданиям не подходят."""
    page.goto(base_url + "/#/deal/g6fe67201", wait_until="domcontentloaded")
    page.wait_for_selector(".stat-hero", timeout=15000)
    page.wait_for_timeout(1500)
    assert page.locator("#pe-btn").count() == 0


def test_price_estimate_panel_shows_the_source_estimate_under_the_range(page, base_url):
    """«Медскан» (владелец, 6 ноября 2026): оценка источников — сразу под итогом,
    метод по отчетности не той компании — серым и с причиной; подписи-плашки
    «расчет, а не цена сделки» в шапке нет («это и так понятно»). Ответ сервера
    подменяется: отчетности ФНС в тестовой базе нет."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    deal = next(d for d in base["deals"] if str(d.get("sum") or "").startswith("Не раскрыт")
                and ((d.get("facts") or {}).get("price") or {}).get("meaning") not in ("disclosed", "foreign_currency", "auction_start")
                and d.get("type") == "M&A" and d.get("ind") != "Недвижимость")
    answer = {"available": True, "range_text": "≈ 16–88 млрд ₽ за 100%", "range_kind": "estimate", "by": "template",
              "paragraphs": ["По расчету Компаса сделка могла стоить около 16–88 млрд ₽ за 100%."],
              "methods": [{"label": "P/S", "base": "выручка за 2024 год — 341 млн ₽", "multiple": "1,75×",
                           "where": "база Компаса, все отрасли, 28 сделок", "url": None, "result": "597 млн ₽",
                           "unreliable": "в итог не входит: отчетность ФНС — только одной компании, а не всего бизнеса"},
                          {"label": "P/S", "base": "выручка по данным источника — 28 млрд ₽", "multiple": "1,75×",
                           "where": "база Компаса, все отрасли, 28 сделок", "url": None, "result": "49 млрд ₽",
                           "unreliable": None}],
              "global_methods": [], "floor": None, "comparables": [], "experts": "31–36 млрд ₽ (по оценке)",
              "source": {"line": "31–36 млрд ₽, в пределах расчета Компаса", "divergent": False, "reason": None},
              "stake": None}
    route = "**/api/deals/" + deal["id"] + "/price-estimate*"
    page.route(route, lambda r: r.fulfill(status=200, content_type="application/json",
                                           body=_json.dumps(answer, ensure_ascii=False)))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    try:
        for width in (360, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(base_url + "/#/deals", wait_until="domcontentloaded")  # карточка рисуется заново, панель закрыта
            page.goto(base_url + "/#/deal/" + deal["id"], wait_until="domcontentloaded")
            page.wait_for_selector("#pe-btn", timeout=15000)
            page.click("#pe-btn")
            page.wait_for_selector(".pe-panel.open .pe-tailwrap.in", timeout=30000)
            assert page.locator(".pe-panel .pe-tag").count() == 0
            assert page.inner_text(".pe-panel .pe-h").strip().lower() == "анализ компаса"
            order = page.evaluate("[...document.querySelector('.pe-panel').children].map(e=>e.className)")
            assert order.index("pe-range num") + 1 == order.index("pe-src"), order
            assert "Оценка источников: 31–36 млрд ₽" in page.inner_text(".pe-panel .pe-src")
            assert page.locator(".pe-panel .pe-r .pe-off").count() == 1
            # С 20 ноября 2026 причина — отдельной строкой .pe-why с заглавной
            # (Кирилл, Orion: «через „;“ очень сложно читать»).
            assert "в итог не входит" in page.inner_text(".pe-panel .pe-rows").lower()
            assert page.locator(".pe-panel .pe-why").evaluate("e=>getComputedStyle(e).display") == "block"
            over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert over == 0, "горизонтальное переполнение %spx на %spx" % (over, width)
        assert not errors, errors[:3]
    finally:
        page.unroute(route)


def test_assistant_button_opens_a_sheet_from_any_page(page, base_url):
    """Владелец 26 октября 2026: справа внизу всегда кнопка-компас; снизу
    выезжает ассистент, потянуть вверх — чат на весь экран. На экране
    ассистента кнопки нет."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/#/companies", wait_until="domcontentloaded")
    page.wait_for_selector("#aiFab", timeout=15000)
    page.evaluate("document.getElementById('cookieNote') && document.getElementById('cookieOk').click()")
    # На телефоне кнопка — то же прозрачное стекло, что и нижняя панель
    # (27 октября 2026, вечер: «такого же цвета и с такой же тенью, как и
    # соседний блок»); на компьютере — плотный #0F2B21.
    # Страница в тестах одна на сессию, предыдущий тест оставляет ее на ширине
    # компьютера, а переход по хеш-адресу ее не перезагружает: кнопка
    # перекрашивается с плавным переходом (.2s), и на медленном сервере CI
    # мгновенное чтение цвета заставало старый #0F2B21 (29 октября 2026, восемь
    # красных прогонов подряд). Ждем конца перехода, а не читаем сразу.
    fab_bg = "getComputedStyle(document.getElementById('aiFab')).backgroundColor"
    if page.evaluate("innerWidth <= 720"):
        page.wait_for_function("() => (%s).startsWith('rgba(')" % fab_bg, timeout=5000)
        bg = page.evaluate(fab_bg)
        assert bg.startswith("rgba(") and float(bg.split(",")[-1].strip(" )")) < 1, bg
    else:
        page.wait_for_function("() => (%s) === 'rgb(15, 43, 33)'" % fab_bg, timeout=5000)
    page.click("#aiFab")
    page.wait_for_selector(".ai-sheet.half #chatbox", timeout=15000)
    # как в WHOOP: «Задайте вопрос» и подсказки одной строкой, не больше четырех
    assert page.get_attribute(".ai-sheet #q", "placeholder") == "Задайте вопрос"
    assert page.evaluate("[...document.querySelectorAll('.ai-sheet #suggests .chip')].filter(c=>getComputedStyle(c).display!=='none').length") <= 4
    # подписи короткие — каждая видна целиком (владелец: «Сделки в сфере IT»)
    assert page.evaluate("[...document.querySelectorAll('.ai-sheet #suggests .chip')].every(c=>c.textContent.length<=20)")
    page.click("#aiGrip")  # нажатие на ручку — как потянуть вверх: чат на весь экран
    page.wait_for_selector(".ai-sheet.full", timeout=5000)
    page.click("#aiSheetClose")
    page.wait_for_timeout(500)
    assert page.locator(".ai-sheet.half, .ai-sheet.full").count() == 0
    page.goto(base_url + "/#/assistant", wait_until="domcontentloaded")
    page.wait_for_selector("#chatbox", timeout=15000)
    assert page.evaluate("document.getElementById('aiFab').hidden")
    assert page.locator("#q").count() == 1


def test_section_descriptions_hide_on_a_phone(page, base_url):
    """Владелец 26 октября 2026: на телефоне в Компаниях, Консультантах,
    Материалах и Аналитике описания под названием раздела нет; на компьютере есть."""
    for size, shown in (({"width": 390, "height": 844}, False), ({"width": 1280, "height": 900}, True)):
        page.set_viewport_size(size)
        page.goto(base_url + "/#/companies", wait_until="domcontentloaded")
        page.wait_for_selector(".page-hero h1", timeout=15000)
        assert page.locator(".page-hero p.ph-desc").is_visible() == shown, size


def test_section_hero_is_a_thin_strip_on_a_phone(page, base_url):
    """Владелец 9 ноября 2026: на телефоне полоса с названием раздела «слишком
    много места занимает» — остается узкая лента с подписью («Каталог»,
    «Авторам») сразу под шапкой; на компьютере полоса прежняя."""
    for route in ("#/companies", "#/advisors", "#/materials", "#/analytics"):
        page.set_viewport_size({"width": 320, "height": 700})
        page.goto(base_url + "/" + route, wait_until="domcontentloaded")
        page.wait_for_selector(".page-hero .label", timeout=15000)
        page.wait_for_timeout(400)
        box = page.evaluate("(()=>{const r=document.querySelector('.page-hero').getBoundingClientRect();return r.bottom})()")
        assert box <= 120, (route, box)
        assert not page.locator(".page-hero h1").is_visible() or page.evaluate(
            "document.querySelector('.page-hero h1').getBoundingClientRect().height<=1"), route
        if route == "#/advisors":
            lb = page.evaluate("document.querySelector('.page-hero .label').getBoundingClientRect().right")
            cta = page.evaluate("document.getElementById('firmCtaTop').getBoundingClientRect().left")
            assert lb < cta, (lb, cta)   # кнопка «Вы консультант?» не налезает на подпись
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(base_url + "/#/companies", wait_until="domcontentloaded")
    page.wait_for_selector(".page-hero h1", timeout=15000)
    assert page.locator(".page-hero h1").is_visible()


def test_deal_card_has_a_full_analysis_button_under_the_scheme(page, base_url):
    """Владелец 26 октября 2026: «Разбор сделки» — кнопка под схемой сделки,
    разбор по всей карточке; без модели — честное «недоступен»."""
    page.goto(base_url + "/#/deal/g0b187624", wait_until="domcontentloaded")
    page.wait_for_selector("#facts .deal-plate + .fa #faGo", timeout=15000)
    page.click("#faGo")
    page.wait_for_selector("#faBody .pe-wait", timeout=30000)
    page.wait_for_function("!document.getElementById('faGo').disabled", timeout=30000)
    assert "недоступен" in page.inner_text("#faBody")
    assert page.locator("#aiAsk").count() == 0  # кнопка у «Контекста» уступила место разбору


def test_deals_tab_opens_the_feed_not_the_hero(page, base_url):
    """Владелец 27 октября 2026: из другого раздела вкладка «Сделки» ведет сразу
    к ленте (поиск и список), а не на первый экран со слайдами."""
    page.goto(base_url + "/#/advisors", wait_until="domcontentloaded")
    page.wait_for_selector("#aiFab", timeout=15000)
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('#nav a[data-r=\"deals\"]').click()")
    page.wait_for_timeout(1500)
    top = page.evaluate("document.getElementById('feed').getBoundingClientRect().top")
    header = page.evaluate("document.querySelector('.top').offsetHeight")
    assert abs(top - header) <= 4, (top, header)


def test_phone_app_page_and_channel_link(page, base_url):
    """Владелец, 31 октября 2026: нужна инструкция, как добавить Компас на экран
    «Домой» айфона, и ссылка на Telegram-канал на сайте. Страница #/app
    описывает шаги для Safari и Chrome; подвал ведет в канал и на страницу."""
    visit(page, base_url, "#/app")
    text = page.inner_text("#app")
    assert "Поделиться" in text and "На экран" in text and "Chrome" in text
    assert page.locator('#app a[href="https://t.me/projectcompassru"]').count() == 1
    assert page.locator('footer a[href="https://t.me/projectcompassru"]').count() == 1
    assert page.locator('footer a[href="#/app"]').count() == 1
    # на обычном браузере подсказки про «Домой» нет — она только для Safari на айфоне
    assert page.locator("#phoneHint").count() == 0


def test_analytics_shows_industry_dynamics_by_year(page, base_url):
    """Владелец, 31 октября 2026: в аналитику нужна динамика сделок по отраслям.
    Таблица «отрасль × год» стоит под десяткой отраслей, строки ведут на
    страницу отрасли, годы — все, что есть в базе, без фильтра по году."""
    visit(page, base_url, "#/analytics")
    page.wait_for_selector(".an-c-inddyn", timeout=20000)
    years = page.locator(".an-c-inddyn thead th.num").all_inner_texts()
    assert "2022" in years and "2026" in years and years == sorted(years)
    rows = page.locator(".an-c-inddyn tbody tr")
    assert 5 <= rows.count() <= 8
    assert page.locator(".an-c-inddyn tbody th a[href^='#/industry/']").count() == rows.count()
    first = page.locator(".an-c-inddyn tbody tr").first.inner_text()
    assert "Недвижимость" in first or "ИТ" in first
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0


def test_company_page_puts_reports_above_the_deal_list(page, base_url):
    """Владелец, 31 октября 2026: блок сделок компании — под ЕГРЮЛ и финансами
    (до этого, с 19 сентября, сделки стояли выше отчетности)."""
    visit(page, base_url, "#/companies/g28ff15bb")
    page.wait_for_selector("#fns-company", state="attached", timeout=15000)
    order = page.evaluate("""() => {
      const f = document.getElementById('fns-company');
      const d = document.querySelector('.company-deals-compact');
      return f && d ? (f.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_FOLLOWING ? 'fns-first' : 'deals-first') : 'missing:' + (!!f) + (!!d);
    }""")
    assert order == "fns-first", order


def test_busy_assistant_answer_is_a_soft_note_not_a_model_answer(browser, base_url):
    """Лимит одновременных вопросов (H7, 1 ноября 2026): когда все места
    заняты, сервер отвечает коротким текстом с intent "busy". Владелец:
    «нужно какое-то комфортное сообщение пользователю». На экране это
    плашка, а не ответ модели: без «Спросите конкретнее», без кнопок
    продолжения и «Ответ помог?»; вопрос возвращается в поле, чтобы
    «спросите еще раз» было одним нажатием."""
    busy = json.dumps({"answer": "Сейчас ассистенту задают много вопросов. Подождите минуту и "
                                 "спросите еще раз, вопрос можно оставить в поле как есть.",
                       "deals": [], "intent": "busy", "model": False}, ensure_ascii=False)
    ctx, pg, errors = _assistant_page(browser, base_url, 1280, 1000)
    try:
        pg.route("**/api/ask", lambda route: route.fulfill(
            status=200, content_type="application/json", body=busy))
        pg.route("**/api/assistant/lookup", lambda route: route.fulfill(
            status=200, content_type="application/json", body='{"answer": null}'))
        question = "Какие сделки были в ритейле в 2025 году?"
        pg.fill("#q", question)
        pg.click("#send")
        pg.wait_for_selector(".ai-busy", timeout=15000)
        note = pg.locator(".ai-busy")
        assert "много вопросов" in note.inner_text()
        last = pg.locator("#chatbox .msg.ai").last
        text = last.inner_text()
        assert "Ответ помог" not in text, "под плашкой спрашивают оценку ответа, которого не было"
        assert "Спросите конкретнее" not in text, "плашка занятости выглядит как общий ответ модели"
        assert last.locator(".ai-next").count() == 0, "кнопки продолжения под плашкой занятости"
        assert pg.input_value("#q") == question, "вопрос не вернулся в поле ввода"
        assert not errors, errors
    finally:
        ctx.close()


def test_decree520_badge_links_the_presidential_act(page, base_url):
    """Владелец, 7 ноября 2026: компании из перечней указа № 520 отмечены так
    же, как санкции, — значок ведет на распоряжение на сайте Президента."""
    page.goto(base_url + "/#/companies/g1d523151", wait_until="domcontentloaded")
    page.wait_for_selector(".sanc-badge.decree", timeout=15000)
    label = page.inner_text(".sanc-badge.decree").strip()
    assert label == "Указ № 520: сделки с долями — с разрешения президента", label
    href = page.get_attribute(".sanc-badge.decree", "href")
    assert href == "http://kremlin.ru/acts/bank/48500", href
    note = page.locator(".sanc-note").last.inner_text()
    assert "распоряжение № 372-рп от 9 ноября 2022 года" in note, note
    assert "ё" not in note and "ё" not in label


def test_deal_card_names_the_legal_advisor_once_without_the_team(page, base_url):
    """Владелец 9 ноября 2026 (карточка «Полюса», ККМП): «юридический
    консультант два раза назван. Второй блок можно убрать. И из первого убери
    команду. Но конечно нужно оставить какой консультант и кого
    консультировал». Блок «Юридический консультант» под «Командой сделки»
    снят; из заметки консультанта на экран не попадает перечень юристов."""
    import json as _json
    base = _json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    import re as _re
    deal = next(d for d in base["deals"] if any(_re.search(r"[Пп]артн[её]р [А-ЯЁ]", str(a[2]))
                                                for a in ((d.get("law") or {}).get("adv") or []) if len(a) > 2))
    page.goto(base_url + "/#/deal/" + deal["id"], wait_until="domcontentloaded")
    page.wait_for_selector(".team", timeout=15000)
    page.wait_for_timeout(800)
    text = page.inner_text("#app")
    team = page.inner_text(".team").lower()
    assert "команд" not in team.replace("команда сделки", "")
    assert "партнер " not in team and "партнёр " not in team
    assert text.lower().count("юридический консультант") == 0
    assert "юридический" in team or "финансовый" in team


def test_home_has_a_red_forum_button_next_to_view_deals(browser, base_url):
    """Владелец 9 ноября 2026: рядом с белой «Смотреть сделки» — такая же по
    размеру красная «Ежегодный M&A Форум»; на компьютере справа, на телефоне под ней.
    «Сегодня» подменено на 10 ноября: кнопка живет, пока мероприятие впереди."""
    import datetime
    for w, side in ((1280, True), (390, False)):
        pg = browser.new_page(viewport={"width": w, "height": 844})
        pg.clock.set_fixed_time(datetime.datetime.fromisoformat("2026-11-10T12:00:00+03:00"))
        pg.goto(base_url + "/#/", wait_until="domcontentloaded")
        pg.wait_for_selector(".hs-forum", timeout=15000)
        a = pg.locator(".hs-bar").bounding_box()
        b = pg.locator(".hs-forum").bounding_box()
        assert pg.locator(".hs-forum").get_attribute("href") == "#/event/ma-forum-2026"
        assert abs(a["height"] - b["height"]) < 1 and abs(a["width"] - b["width"]) < 1
        if side:
            assert b["x"] > a["x"] + a["width"] and abs(a["y"] - b["y"]) < 1
        else:
            assert b["y"] > a["y"] + a["height"]
        assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        pg.close()


def test_forum_day_block_shows_the_nearest_session(browser, base_url):
    """12 ноября 2026, владелец: в полночь дня форума стояло «Сегодня9:45 / форум
    идет». В день форума блок показывает ближайшую сессию и не врет до начала."""
    page = _events_page(browser, base_url, "2026-11-12", "#/event/ma-forum-2026")
    page.wait_for_selector(".ev-hero")
    assert page.locator("#evCd").count() == 1
    get = lambda m: page.evaluate("m=>{const d=document.createElement('div');d.innerHTML=evTodayHtml(EVENTS[0],m);return d.innerText||d.textContent}", m)
    early = get(30)
    assert "9:45" in early and "начало первой сессии" in early and "идет" not in early
    mid = get(13 * 60)
    assert "15:00" in mid and "ближайшая сессия" in mid and "Сейчас идет сессия 3" in mid
    assert "последняя сессия" in get(17 * 60)
    assert "завершена" in get(20 * 60)
    # статья стоит отдельной карточкой и в списке материалов не повторяется
    assert page.locator(".mts .mt").count() == page.evaluate("EVENTS[0].materials.length") - 1
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    page.close()


def test_events_split_into_upcoming_and_past_by_moscow_date(browser, base_url):
    """Владелец, 12 ноября 2026: «Форум уже можно оставить как прошедшее
    мероприятие, а это как грядущее». Партнер, 13 ноября 2026: «Раньше лучше
    было, когда сверху были кнопки»; «он убрал красный цвет у прошедшего форума
    зачем-то — пусть будет». «Предстоящие» и «Прошедшие» — кнопками сверху
    (по Москве, на следующий день после даты); прошедшее в своем цвете с мелкой
    пометкой «прошло»; пустые «Предстоящие» — одна строка без рамки."""
    pg = _events_page(browser, base_url, "2026-11-13", "#/materials")
    try:
        pg.wait_for_selector(".evl")
        tabs = [t.strip() for t in pg.locator(".evl-tabs button").all_inner_texts()]
        assert tabs == ["Предстоящие", "Прошедшие"], tabs
        assert pg.locator(".evl-tabs button.on").inner_text().strip() == "Предстоящие"
        hrefs = lambda: pg.locator("#evlList .evl-item").evaluate_all("a=>a.map(x=>x.getAttribute('href'))")
        assert hrefs() == ["#/event/pearl-meeting-2026"], hrefs()
        pg.click("[data-evtab=past]"); pg.wait_for_timeout(200)
        assert hrefs() == ["#/event/ma-forum-2026"], hrefs()
        assert "регистрация открыта" not in pg.inner_text("#evlList")
        assert pg.locator("#evlList .evl-chips span.was").inner_text().strip() == "прошло"
        bg = pg.evaluate("getComputedStyle(document.querySelector('#evlList .evl-date')).backgroundColor")
        assert bg == "rgb(200, 50, 30)", bg   # красный форума, не серый
        # после встречи предстоящих нет: по умолчанию «Прошедшие», в «Предстоящих» — строка без рамки
        pg.evaluate("EVENTS.forEach(e=>{if(e.id==='pearl-meeting-2026')e.date='2026-11-12'}); renderMaterials('events')")
        pg.wait_for_timeout(300)
        assert pg.locator(".evl-tabs button.on").inner_text().strip() == "Прошедшие"
        assert pg.locator("#evlList .evl-item").count() == 2
        pg.click("[data-evtab=soon]"); pg.wait_for_timeout(200)
        q = pg.locator("p.evl-quiet")
        assert q.count() == 1 and q.inner_text().strip() == "Ближайшее мероприятие объявим здесь"
        assert pg.evaluate("getComputedStyle(document.querySelector('p.evl-quiet')).borderTopStyle") == "none"
        assert not pg.crashes, pg.crashes
    finally:
        pg.close()


def test_past_forum_page_keeps_the_program_without_registration(browser, base_url):
    """С 13 ноября 2026 форум прошел: вместо отсчета — «Мероприятие прошло
    12 ноября 2026 года», кнопки регистрации нет, программа и материалы остаются."""
    for w in (1280, 390):
        pg = _events_page(browser, base_url, "2026-11-13", "#/event/ma-forum-2026", width=w)
        try:
            pg.wait_for_selector(".ev-hero")
            text = pg.inner_text("#app")
            assert "Мероприятие прошло 12 ноября 2026 года" in text
            assert pg.locator("#evCd").count() == 0 and "до форума" not in text and "ближайшая сессия" not in text
            assert pg.locator("a[href^='/go/']").count() == 0, "по прошедшему мероприятию не зовем регистрироваться"
            assert "Регистрация" not in text and "Зарегистрироваться" not in text
            assert pg.locator(".ev-prog .ev-p").count() == 5 and pg.locator(".mts .mt").count() == 4
            assert "Программа" in text and "Материалы форума" in text
            assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, w
            assert not pg.crashes, pg.crashes
        finally:
            pg.close()


def test_meeting_page_is_one_record_and_shows_only_known_fields(browser, base_url):
    """Встреча клуба «Сикомора» (12 ноября 2026) — одна запись в EVENTS без правки
    рендера: шапка с отсчетом, «О чем встреча», участие, кто проводит, организатор,
    регистрация через /go/pearl-meeting-site. Время не объявлено — его нет на
    странице вовсе; промокода на сайте нет."""
    for w in (1280, 390, 360):
        pg = _events_page(browser, base_url, "2026-11-13", "#/event/pearl-meeting-2026", width=w)
        try:
            pg.wait_for_selector(".ev-hero")
            text = pg.evaluate("document.getElementById('app').textContent")
            assert "4" in pg.inner_text("#evCd") and "дня до встречи" in text
            for part in ("О чем встреча", "Что обсудят", "Кто участвует", "Сергей Шершень", "Илья Кармишин",
                         "Инвестиционный клуб «Сикомора»", "7 990 ₽", "проспект Андропова, 18к6"):
                assert part in text, part
            assert "Время" not in pg.inner_text(".ev-join") and "промокод" not in text.lower()
            assert pg.locator("a.ev-btn, a.ev-cta").evaluate_all("a=>a.map(x=>x.getAttribute('href'))") == ["/go/pearl-meeting-site"] * 2
            # одна плоская шапка в одном цвете: без жемчужины, градиентов и полосы-плашки внизу
            assert pg.locator(".ev-pearl, .ev-final").count() == 0
            assert pg.evaluate("getComputedStyle(document.querySelector('.ev-hero')).backgroundImage") == "none"
            assert pg.evaluate("getComputedStyle(document.querySelector('.ev-hero')).backgroundColor") == "rgb(14, 103, 56)"
            assert pg.evaluate("getComputedStyle(document.querySelector('.ev-join .ev-btn')).backgroundColor") == "rgb(14, 103, 56)"
            assert "ё" not in text.lower()
            assert pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, w
            assert not pg.crashes, pg.crashes
        finally:
            pg.close()


def test_draft_event_is_hidden_everywhere(browser, base_url):
    """draft:true — черновик: его нет в списке, прямая ссылка ведет в «Материалы»,
    кнопки на главной нет, в карте сайта мероприятий нет."""
    pg = _events_page(browser, base_url, "2026-11-13", "#/")
    try:
        pg.evaluate("EVENTS.push({id:'draft-x',draft:true,kind:'Встреча',title:'Черновик X',date:'2026-11-20',homeCta:'Черновик X',orgs:[]})")
        pg.evaluate("location.hash='#/materials'"); pg.wait_for_timeout(500)
        assert "Черновик X" not in pg.inner_text("#app")
        pg.evaluate("location.hash='#/event/draft-x'"); pg.wait_for_timeout(500)
        assert pg.url.endswith("#/materials") and "Черновик X" not in pg.inner_text("#app")
        assert "Черновик X" not in pg.evaluate("evHomeCtaHtml()")
    finally:
        pg.close()
    import urllib.request
    assert "/event/" not in urllib.request.urlopen(base_url + "/sitemap.xml").read().decode()


def test_home_event_button_disappears_after_the_date(browser, base_url):
    """Кнопка мероприятия на главной (место красной кнопки форума) ведет на
    ближайшее предстоящее мероприятие с homeCta и исчезает сама на следующий
    день после даты — без правки руками. У встречи «Сикоморы» homeCta нет
    (партнер и владелец, 13 ноября 2026: «Пора убирать красную кнопочку»)."""
    for day, want in (("2026-11-12", "#/event/ma-forum-2026"), ("2026-11-13", None),
                      ("2026-11-18", None)):
        pg = _events_page(browser, base_url, day, "#/")
        try:
            pg.wait_for_selector(".hs-ctas", timeout=15000)
            got = pg.locator(".hs-forum").evaluate_all("a=>a.map(x=>x.getAttribute('href'))")
            assert got == ([want] if want else []), (day, got)
        finally:
            pg.close()


def test_compare_tray_only_on_company_pages_and_above_the_tabbar(browser, base_url):
    """12 ноября 2026, партнер: плашка сравнения компаний на телефоне торчала из-под
    нижней панели на всех экранах. Теперь она только на экранах компаний и
    сравнения и стоит над панелью."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        pg = ctx.new_page()
        pg.goto(base_url + "/#/companies", wait_until="networkidle")
        pg.wait_for_timeout(1500)
        pg.evaluate("localStorage.setItem('kompas_compare_companies_v1', JSON.stringify(Object.keys(COMPANIES).slice(0,2)))")
        for h, want in (("#/deals", False), ("#/advisors", False), ("#/companies", True), ("#/compare", True)):
            pg.goto(base_url + "/" + h, wait_until="networkidle")
            pg.reload(wait_until="networkidle")
            pg.wait_for_timeout(1500)
            assert (pg.locator("#compareTray").count() == 1) == want, h
            if want:
                gap = pg.evaluate("document.getElementById('tabbar').getBoundingClientRect().top - document.getElementById('compareTray').getBoundingClientRect().bottom")
                assert gap >= 4, (h, gap)
    finally:
        ctx.close()


def test_deal_header_is_compact_on_the_phone(page, base_url):
    """Партнер и владелец, 14 ноября 2026: на телефоне в шапке карточки меньше
    пустоты, «Скачать PDF» стоит справа в строке вкладок, строки сторон над
    заголовком и подписи вкладки нет. На компьютере все как было."""
    page.set_viewport_size({"width": 390, "height": 800})
    visit(page, base_url, "#/deal/citibank")
    page.wait_for_selector("#downloaddeal2")
    vis = lambda sel: page.locator(sel).first.is_visible()
    assert vis("#downloaddeal2") and not vis("#downloaddeal")
    assert not vis(".d-head .deal-parties-strong") and not vis("#lenshint")
    lens = page.locator(".lens").bounding_box(); btn = page.locator("#downloaddeal2").bounding_box()
    assert abs((lens["y"] + lens["height"] / 2) - (btn["y"] + btn["height"] / 2)) < 12 and btn["x"] > lens["x"] + lens["width"]
    assert page.locator(".d-head h1").bounding_box()["y"] < 230
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    page.set_viewport_size({"width": 1280, "height": 900})
    page.wait_for_timeout(200)
    assert vis("#downloaddeal") and not vis("#downloaddeal2") and vis(".d-head .deal-parties-strong")


def test_assistant_sheet_on_a_deal_page_asks_about_that_deal(page, base_url):
    """Владелец, 21 ноября 2026: «если открыть ассистента в карте сделки и
    спросить что-то, связанное со сделкой, ассистент этого не понимает».
    Шторка ассистента со страницы сделки шлет вопрос с этой сделкой; готовые
    подсказки и вопрос с ленты остаются общими."""
    import json as _json
    sent = []

    def fake(route):
        sent.append(_json.loads(route.request.post_data or "{}"))
        route.fulfill(status=200, content_type="application/json",
                      body=_json.dumps({"answer": "ok", "sources": []}))
    page.route("**/api/ask**", fake)
    visit(page, base_url, "#/")
    deal_id = page.evaluate("() => DEALS.find(d => d.status === 'Закрыта').id")
    visit(page, base_url, "#/deal/" + deal_id)
    page.evaluate("() => aiDockOpen('half')")
    page.wait_for_selector("#aiSheetBody #q")
    assert "сделк" in page.get_attribute("#aiSheetBody #q", "placeholder")
    page.fill("#aiSheetBody #q", "Кто продавец?")
    page.press("#aiSheetBody #q", "Enter")
    page.wait_for_timeout(800)
    page.evaluate("() => { const c = document.querySelector('#aiSheetBody #suggests [data-q]'); if (c) c.click(); }")
    page.wait_for_timeout(800)
    page.evaluate("() => { location.hash = '#/'; }")
    page.wait_for_timeout(800)
    page.evaluate("() => aiDockOpen('half')")
    page.fill("#aiSheetBody #q", "Кто купил Аэромар?")
    page.press("#aiSheetBody #q", "Enter")
    page.wait_for_timeout(800)
    got = [(x.get("question"), x.get("context_type"), x.get("context_id")) for x in sent]
    assert got[0] == ("Кто продавец?", "deal", deal_id), got
    assert all(ct == "general" for q, ct, _ in got[1:]), got
    assert not page.crashes, page.crashes[:3]
