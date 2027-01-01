"""Инварианты притока: фильтр, сопоставление и формат телеграм-поста.

Приток — единственная часть системы, которая работает без человека, поэтому ее
правила должны быть измеримы и закреплены. Сети тестам не нужно: фильтр и
сопоставление меряются на 1333 заголовках собственной базы, формат поста —
чистая функция, а забор проверяется на фикстуре.

Запуск: python3 -m pytest test_ingest.py -q
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "pipeline" / "ingest"))
sys.path.insert(0, str(ROOT / "pipeline" / "publish"))

import casing                 # noqa: E402
import classify              # noqa: E402
import discover_feeds         # noqa: E402
import fetch                  # noqa: E402
import format_post
import monthly_digest           # noqa: E402
import match as matcher      # noqa: E402


def _fresh_date() -> str:
    # 15-е число без date_basis — находка accept_card.findings() (заглушка
    # «середина месяца», docs/card_status_dates.md#Дата); чтобы FRESH_DATE
    # не превращал фикстуры без date_basis в карточки с готовой находкой раз
    # в месяц, день сдвигается на один назад, если «сегодня» — 15-е.
    today = date.today()
    return (today - timedelta(days=1)).isoformat() if today.day == 15 else today.isoformat()


FRESH_DATE = _fresh_date()
"""Дата для тестовых карточек, которым нужно пройти гейт `is_fresh()` в
send_telegram.main() (5 сентября 2026: сделки не первой свежести больше не
публикуются вовсе, см. CLAUDE.md), но которые проверяют что-то другое —
темп отправки, --skip, финстроку, дочитывание. Не хардкодить дату: тест не
должен протухать сам по себе с течением времени."""


@pytest.fixture(scope="module")
def base():
    return json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))


# ---------- фильтр «сделка или нет» ----------

def test_filter_recognises_own_deals(base):
    """Полнота: заголовки настоящих сделок фильтр обязан узнавать.

    Замер прогона 46 — 95,3%. Порог 90% оставлен с запасом: правило будут
    менять, и падение ниже означает, что приток начал терять сделки.
    """
    titles = [str(d.get("title") or "") for d in base["deals"]]
    found = sum(1 for t in titles if classify.looks_like_deal(t))
    share = found / len(titles)
    assert share >= 0.90, f"фильтр узнает только {share:.1%} заголовков базы"


def test_filter_rejects_neighbouring_topics():
    """Точность: котировки, отчетность, назначения и суды — не сделки.

    Список живет в самом фильтре: он написан руками именно из тех тем, на
    которых правило легко ошибается («акции подорожали после новости о
    покупке» содержит слово «покупка», но сделкой не является).
    """
    passed = [t for t in classify.NOT_DEALS if classify.looks_like_deal(t)]
    assert not passed, f"не-сделки прошли фильтр: {passed[:3]}"


def test_filter_is_not_a_keyword_match():
    """Проверка на себе: одно наличие слова «покупка» ничего не решает."""
    assert classify.looks_like_deal("«Лента» купила сеть магазинов «Монетка»")
    assert not classify.looks_like_deal(
        "Акции «Ленты» подорожали на 5% после покупки сети «Монетка»")


def test_filter_rejects_a_company_buying_back_its_own_bonds():
    """Выкуп компанией СОБСТВЕННЫХ облигаций по оферте — казначейская
    операция с долгом, не сделка со сменой контроля: эмитент не может
    купить сам себя. Найдено 21 августа — карточка «Норникель выкупил по
    оферте... облигаций» дошла до pending.json с buyer=эмитент,
    asset=сами облигации (бессмыслица). Выкуп ДОЛИ/АКЦИЙ (buyback) —
    профильная сделка и должен по-прежнему проходить фильтр."""
    assert not classify.looks_like_deal(
        '«Норникель» выкупил по оферте 95,5% выпуска облигаций '
        'с погашением в мае 2030 г. на $477,65 млн')
    assert classify.looks_like_deal('«Норникель» выкупил 10% собственных акций')


def test_filter_rejects_political_rhetoric_using_business_words_metaphorically():
    """Найдено 22 августа: владелец увидел в консоли «сомнительных»
    «"Единая Россия" консолидирует общество, заявил Путин» и «Лавров:
    Россия избавилась от тех, кто считает СВО "чужой войной"» — оба слова
    («консолидир», «избавилась от») законные признаки сделки для настоящих
    заголовков («консолидировала пакет акций», «избавилась от непрофильных
    активов»), но здесь объект метафоры — общество/люди, а не бизнес.
    Проверяем, что слова остаются рабочими для реальных сделок."""
    assert not classify.looks_like_deal('«Единая Россия» консолидирует общество, заявил Путин')
    assert not classify.looks_like_deal(
        'Лавров: Россия избавилась от тех, кто считает СВО «чужой войной»')
    assert classify.looks_like_deal('«Северсталь» консолидировала 100% ЧТПЗ')
    assert classify.looks_like_deal('Компания избавилась от непрофильных активов, продав завод')


def test_filter_rejects_military_arms_sales_and_drug_crime_statistics():
    """Найдено 16 сентября 2026: владелец увидел в консоли «сомнительных»
    «WP узнала о продаже США десятков тысяч «противоречивых» авиабомб
    Израилю» и «В России доля приговоров за приобретение мефедрона и
    альфа-PVP выросла до 50%» — оба прошли POSITIVE («продаже»,
    «приобретен»), а предмет-компанию `draft.py` честно не смог разобрать
    (это не M&A-сделка), и черновик лег в hold видимым «сомнительным», а не
    молча отсеялся. Проверяем, что оба слова остаются рабочими для
    настоящих сделок (продажа бизнеса, приобретение доли)."""
    assert not classify.looks_like_deal(
        'WP узнала о продаже США десятков тысяч «противоречивых» авиабомб Израилю')
    assert not classify.looks_like_deal(
        'В России доля приговоров за приобретение мефедрона и альфа-PVP выросла до 50%')
    assert classify.looks_like_deal('«Лента» ведет переговоры о продаже сети магазинов')
    assert classify.looks_like_deal('Фонд приобрел долю в разработчике софта')
    # Танкер — профильный актив (морской транспорт), не военная техника;
    # граница у MILITARY исключает его явно (?!ер) после «танк».
    assert classify.looks_like_deal('Совкомфлот продал танкер за $40 млн')


def test_filter_rejects_official_summary_of_seized_assets():
    """Найдено 18 сентября 2026, дважды за один день на живом потоке: ворота
    пропустили в предпросмотр сводную реплику чиновника о проданном за
    период имуществе — «Украина продает имущество в Харькове по заниженной
    цене, заявил Ганчев» (общая жалоба на практику, ни один объект/сумма/
    покупатель не назван) и «Крым продал десять активов украинских
    олигархов, сообщил Константинов» (сводная цифра за период, покупатель
    не назван ни для одного из десяти активов). Разбор оба раза принял
    регион/страну за продавца, а хвост заголовка — за предмет сделки.
    Настоящая сделка с этими регионами как источником новости (не как
    продавцом общим словом) должна по-прежнему проходить фильтр."""
    assert not classify.looks_like_deal(
        'Украина продает имущество в Харькове по заниженной цене, заявил Ганчев')
    assert not classify.looks_like_deal(
        'Крым продал десять активов украинских олигархов, сообщил Константинов')
    assert classify.looks_like_deal(
        'Крымский завод продал 25% акций компании «Волна», сообщил представитель холдинга')


# ---------- сопоставление «новое или уже есть» ----------

def test_match_finds_the_same_deal(base):
    """Заголовок карточки обязан находить сам себя, иначе правило слепое."""
    idx = matcher.index_base(base["deals"])
    deal = next(d for d in base["deals"] if len(matcher.stems(d.get("title"))) >= 4)
    found, why = matcher.match(
        {"title": deal["title"], "date": deal["date"], "url": None}, idx)
    assert found == deal["id"], f"{deal['id']} не нашел сам себя ({why})"


def test_amount_does_not_cross_a_sentence_boundary():
    """Год в конце предложения не должен склеиваться со следующим числом.

    16 августа `triage.py` упал с ValueError на заголовке телеграм-канала
    «...на 15 августа 2026. 2,968 млн рублей...»: старый шаблон
    `[\\d\\s.,]*` не знал, что «. » — конец предложения, и склеил «2026» с
    «2,968» в одно число «2026.2,968», у которого при разборе оказывалось
    две точки подряд — `float()` падал. Замер по всей базе и всему кэшу
    притока (11164 заголовка): пострадал только этот один.
    """
    assert matcher.amount(
        '💼 Мой портфель акций на 15 августа 2026. 2,968 млн рублей. '
        'Покупка акций под пассивный доход') == 2.968
    assert matcher.amount('сделка оценивается в 12,5 млн долларов') == 12.5
    assert matcher.amount('выкупили за 18 500 млн рублей') == 18500
    assert matcher.amount('сумма составила 1.5 млрд рублей') == 1500


def test_match_does_not_glue_unrelated_news(base):
    """Чужая новость не должна прилипать к карточке базы."""
    idx = matcher.index_base(base["deals"])
    found, _ = matcher.match(
        {"title": "Правительство утвердило новую стратегию развития электротранспорта",
         "date": "2026-07-28", "url": None}, idx)
    assert found is None, f"постороннюю новость приняли за сделку {found}"


def test_match_keeps_a_long_deal_in_one_card():
    """Переговоры и закрытие через девять месяцев — этапы одной карточки."""
    idx = matcher.index_base([{
        "id": "long-stage", "date": "2026-01-10",
        "title": "«Альфа» ведет переговоры о покупке «Беты»",
        "status": "Обсуждается", "src": [],
    }])
    found, why = matcher.match({
        "title": "«Альфа» получила согласие на приобретение «Беты»",
        "date": "2026-10-12", "url": None,
    }, idx)
    assert found == "long-stage" and "этап" in why


def test_match_does_not_merge_a_changed_bidder():
    """Тот же продавец и актив, но другой покупатель — другая сделка."""
    idx = matcher.index_base([{
        "id": "first-bidder", "date": "2026-01-10",
        "title": "Банк «Траст» продает «Точку» банку «Тинькофф»",
        "status": "Обсуждается", "src": [],
    }])
    found, _ = matcher.match({
        "title": "Банк «Траст» продал «Точку» компании «Интеррос»",
        "date": "2026-09-12", "url": None,
    }, idx)
    assert found is None


def test_match_does_not_extend_one_name_forever():
    idx = matcher.index_base([{
        "id": "old-alpha", "date": "2024-01-10",
        "title": "«Альфа» купила логистический актив",
        "status": "Закрыта", "src": [],
    }])
    found, _ = matcher.match({
        "title": "«Альфа» купила другой банк", "date": "2026-01-20", "url": None,
    }, idx)
    assert found is None


def test_match_uses_the_source_url(base):
    """Тот же адрес источника — самый сильный признак повтора."""
    deal = next(d for d in base["deals"]
                if d.get("src") and len(d["src"][0]) > 1 and str(d["src"][0][1]).startswith("http"))
    idx = matcher.index_base(base["deals"])
    found, why = matcher.match(
        {"title": "совершенно другой заголовок", "date": "2020-01-01",
         "url": deal["src"][0][1]}, idx)
    assert found == deal["id"] and "адрес" in why


def test_match_sees_short_names():
    """Порог «слово длиннее четырех знаков» делал короткие имена невидимыми.

    «Hugo Boss», «VK», «МТС», «X5» — это названия, а не служебные слова, и
    объявление о такой сделке не находило свою карточку ни разу. Исключение
    сделано ровно для имен: латиница и аббревиатуры заглавными. Правовые формы
    и слова из имен фирм («ГК», «АО», «Group», «Capital») по-прежнему
    выбрасываются — иначе по ним слипнется пол-базы.
    """
    assert {"hugo", "boss"} <= matcher.stems("«Стокманн» купил российский бизнес Hugo Boss")
    for name in ("VK", "МТС", "X5"):
        assert matcher.stems("%s выкупила долю" % name), "%s не виден сопоставлению" % name
    assert matcher.stems("ООО ГК АО ЗАО Group Holding Capital Partners Ltd LLC") == set()


def test_quoted_common_counts_every_shared_name():
    """Ранжирование кандидатов и развилка «сильное совпадение» считают одинаково.

    `quoted_overlap` отвечает да/нет, но человеку в списке кандидатов важно,
    СКОЛЬКО названий общих: одно случайное («Лента» есть у десятка карточек)
    и три подряд («Лента» + «О'Кей» + «РБФ ритейл») — разной силы признак.
    Обе функции обязаны опираться на одно правило вхождения, иначе показанный
    список разойдется с тем, что пускается в базу.
    """
    post = {"лент", "о кей", "рбф ритейл"}
    card = {"лент", "земун", "рбф ритейл", "о кей"}
    assert matcher.quoted_common(post, card) == {"лент", "о кей", "рбф ритейл"}
    assert matcher.quoted_common(post, {"северсталь"}) == set()
    # Вхождение, а не только равенство: «Заряд» и «Бери заряд» — одна компания.
    assert matcher.quoted_common({"заряд"}, {"бери заряд"}) == {"заряд"}
    for a, b in (({"лент"}, {"лент"}), ({"заряд"}, {"бери заряд"}), ({"лент"}, {"мегафон"})):
        assert matcher.quoted_overlap(a, b) is bool(matcher.quoted_common(a, b))


# ---------- забор (fetch.py) ----------

def _tg_message_block(post_id, dt, text_html=None):
    """Собирает один блок `tgme_widget_message_wrap` в том же порядке
    элементов, что и настоящее веб-зеркало t.me/s/<канал> (дата — ПОСЛЕ
    текста, внутри `tgme_widget_message_meta`)."""
    text_div = ('<div class="tgme_widget_message_text js-message_text">%s</div>' % text_html
                if text_html is not None else '')
    return (
        '<div class="tgme_widget_message_wrap js-widget_message_wrap">'
        '<div class="tgme_widget_message text_not_supported_wrap js-widget_message" '
        'data-post="chan/%s">'
        '<div class="tgme_widget_message_bubble">%s'
        '<div class="tgme_widget_message_info"><span class="tgme_widget_message_meta">'
        '<a class="tgme_widget_message_date" href="https://t.me/chan/%s">'
        '<time datetime="2026-08-25T%s:00:00+00:00" class="time">%s</time></a>'
        '</span></div></div></div></div>'
        % (post_id, text_div, post_id, dt, dt)
    )


def test_parse_telegram_does_not_shift_url_past_a_textless_post():
    """28 августа 2026: карточка «Робатур» (gc7e35605) несла ссылку на
    ЧУЖОЙ пост канала «Русский Венчур» (rusven/7684 вместо rusven/7686) —
    живой замер на t.me/s/rusven нашел причину: пост БЕЗ текста (только
    фото/форвард) есть в списке дат, но не в списке текстов, и старый
    `parse_telegram` собирал url и текст ДВУМЯ независимыми `findall`,
    склеивая их по ПОЗИЦИИ в списке — после текстового поста без пары
    все следующие тексты получали url постов, стоящих в ленте раньше.
    Этот тест воспроизводит ровно такую ленту (пост №2 — без текста) и
    проверяет, что url и текст остаются в паре независимо от него."""
    html_page = (
        '<html><body>'
        + _tg_message_block('1', '10:00', 'Первая новость — про сделку A')
        + _tg_message_block('2', '10:05', None)  # пост без текста (фото/форвард)
        + _tg_message_block('3', '10:10', 'Третья новость — про сделку B')
        + '</body></html>'
    )
    items = fetch.parse_telegram(html_page.encode('utf-8'), 'tg:chan')
    by_url = {it['url']: it['title'] for it in items}
    assert by_url['https://t.me/chan/1'] == 'Первая новость — про сделку A'
    assert by_url['https://t.me/chan/3'] == 'Третья новость — про сделку B'
    assert 'https://t.me/chan/2' not in by_url, 'у поста без текста не должно быть записи вовсе'
    assert len(items) == 2, 'сдвига после пропущенного поста быть не должно'


USERLAND_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns="http://backend.userland.com/rss2" xmlns:yandex="http://news.yandex.ru"
     xmlns:media="http://search.yahoo.com/mrss/">
 <channel>
  <title>Новости</title>
  <link>http://www.retail.ru</link>
  <item>
   <title>«Лента» купила сеть «Улыбка радуги»</title>
   <link>https://www.retail.ru/news/lenta-kupila-set/</link>
   <media:title>подпись к картинке</media:title>
   <description><![CDATA[<p>Сумма сделки не раскрывается.</p>]]></description>
   <pubDate>Thu, 26 Nov 2026 20:46:09 +0300</pubDate>
   <yandex:full-text>Полный текст</yandex:full-text>
  </item>
  <item>
   <title>ТЦ «Тройка» снова сменил собственника | New Retail</title>
   <link>https://new-retail.ru/novosti/retail/troyka/</link>
   <pubDate>Thu, 26 Nov 2026 11:00:00 +0300</pubDate>
  </item>
 </channel>
</rss>"""


def test_parse_rss_reads_feed_with_default_namespace():
    """27 ноября 2026: Retail.ru и New Retail (114 и 64 карточки базы) 13 дней
    не давали ни одной записи при живых лентах. Обе объявляют у корня
    `xmlns="http://backend.userland.com/rss2"`: запись `<item>` находилась, а
    ее `<title>` и `<link>` искались без пространства имен (или в Atom) — и
    запись молча отбрасывалась. Образец повторяет шапку ленты Retail.ru."""
    items = fetch.parse_rss(USERLAND_FEED.encode("utf-8"), "web:retail.ru")
    assert [i["url"] for i in items] == [
        "https://www.retail.ru/news/lenta-kupila-set/",
        "https://new-retail.ru/novosti/retail/troyka/"]
    first = items[0]
    assert first["title"] == "«Лента» купила сеть «Улыбка радуги»", \
        "заголовок записи, а не <media:title> чужого расширения"
    assert first["summary"] == "Сумма сделки не раскрывается."
    assert first["published"].startswith("Thu, 26 Nov 2026")
    assert first["source_id"] == "web:retail.ru"


def test_parse_rss_still_reads_plain_rss_and_atom():
    """Починка пространства имен не должна сломать два прежних вида лент."""
    plain = ("<rss><channel><item><title>А купил Б</title><link>https://x.test/1</link>"
             "<pubDate>Thu, 26 Nov 2026 10:00:00 GMT</pubDate></item></channel></rss>")
    atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>В купил Г</title>'
            '<link rel="self" href="https://x.test/self"/>'
            '<link rel="alternate" href="https://x.test/2"/>'
            '<updated>2026-11-26T10:00:00Z</updated><summary>кратко</summary></entry></feed>')
    assert fetch.parse_rss(plain.encode(), "s")[0]["url"] == "https://x.test/1"
    got = fetch.parse_rss(atom.encode(), "s")[0]
    assert (got["url"], got["title"], got["summary"], got["published"]) == (
        "https://x.test/2", "В купил Г", "кратко", "2026-11-26T10:00:00Z")


def test_fetch_source_calls_empty_answer_an_error(monkeypatch):
    """Ответ 200 без записей — отказ, а не «ок, записей 0»: так Forbes.ru
    месяцами отдавал страницу «вы не робот» и числился проверенной лентой."""
    src = {"id": "web:forbes.ru", "kind": "rss", "feed": "https://forbes.test/rss"}
    monkeypatch.setattr(fetch, "http_get", lambda url: b"<!doctypehtml><html lang=en><head></head></html>")
    items, err = fetch.fetch_source(src)
    assert items == [] and err and "страница сайта" in err
    monkeypatch.setattr(fetch, "http_get", lambda url: b"")
    assert fetch.fetch_source(src)[1] == "пустой ответ"
    monkeypatch.setattr(fetch, "http_get", lambda url: USERLAND_FEED.encode("utf-8"))
    items, err = fetch.fetch_source(src)
    assert len(items) == 2 and err is None


def test_feeds_health_rechecks_a_403_before_calling_the_feed_closed():
    """27–28 ноября 2026 проверка два дня подряд называла закрытыми живые
    ленты городских сайтов: они отказывают полосами. Лента, ответившая 403,
    перепроверяется в конце прохода; ожила — находки нет."""
    import feeds_health
    from datetime import date
    today = date(2026, 11, 28)
    sources = [{"id": "web:city.ru", "name": "Городской сайт", "kind": "rss", "enabled": True, "feed": "https://c.test/rss"},
               {"id": "web:shut.ru", "name": "Закрытый", "kind": "rss", "enabled": True, "feed": "https://s.test/rss"}]
    asked = []

    def fetcher(src):
        asked.append(src["id"])
        if src["id"] == "web:city.ru" and asked.count("web:city.ru") > 2:
            return [{"published": "2026-11-28"}], None
        return [], "HTTP 403"

    res = feeds_health.check(sources, today=today, fetcher=fetcher)
    assert asked == ["web:city.ru", "web:shut.ru", "web:city.ru", "web:shut.ru", "web:city.ru", "web:shut.ru"], \
        "два круга перепроверки: лента, ожившая на втором, — не находка"
    assert [s["id"] for s, _ in res["new"]] == ["web:shut.ru"]
    assert feeds_health.report_lines(res["new"]) == [
        "лента Закрытый не работает: сайт отвечает отказом и на повторные запросы"]


def test_http_get_retries_a_refusal_that_comes_every_other_time(monkeypatch):
    """Городские сайты (74.ru, НГС, E1, 63.ru) отвечают 403 через раз:
    27 ноября 2026 проверка по одной попытке назвала закрытыми четыре живые
    ленты. Повтор спасает такую ленту; отказ на всех попытках остается отказом."""
    import urllib.error

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"ok"

    calls = []

    def flaky(req, timeout=None):
        calls.append(1)
        if len(calls) < 2:
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
        return Resp()

    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch.urllib.request, "urlopen", flaky)
    assert fetch.http_get("https://74.test/rss") == b"ok" and len(calls) == 2

    def closed(req, timeout=None):
        calls.append(1)
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

    calls.clear()
    monkeypatch.setattr(fetch.urllib.request, "urlopen", closed)
    with pytest.raises(urllib.error.HTTPError):
        fetch.http_get("https://iz.test/rss")
    assert len(calls) == 3

    def gone(req, timeout=None):
        calls.append(1)
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)

    calls.clear()
    monkeypatch.setattr(fetch.urllib.request, "urlopen", gone)
    with pytest.raises(urllib.error.HTTPError):
        fetch.http_get("https://x.test/rss")
    assert len(calls) == 1


def test_fetch_skips_entries_older_than_two_weeks():
    """Заведенная или починенная лента отдает весь хвост разом («Агроинвестор» —
    записи с 2014 года), а у фильтра возраста нет: старое в сырье не берется.
    Запись без распознанной даты старой не считается."""
    import datetime as dt
    today = dt.date(2026, 11, 27)
    assert fetch.published_day("Thu, 26 Nov 2026 20:46:09 +0300") == dt.date(2026, 11, 26)
    assert fetch.published_day("Thu, 26 Nov 2026 10:00:00 GMT") == dt.date(2026, 11, 26)
    assert fetch.published_day("2026-11-26T10:00:00+00:00") == dt.date(2026, 11, 26)
    assert fetch.published_day("2026-11-26") == dt.date(2026, 11, 26)
    assert fetch.published_day("вчера") is None and fetch.published_day("") is None
    assert fetch.too_old({"published": "Thu, 13 Feb 2014 10:00:00 +0400"}, today)
    assert fetch.too_old({"published": "2026-11-12"}, today)
    assert not fetch.too_old({"published": "2026-11-13"}, today)
    assert not fetch.too_old({"published": "вчера"}, today)
    assert not fetch.too_old({}, today)


# ---------- молчащие ленты (feeds_health.py) ----------

def _health_sources():
    return [
        {"id": "web:live.ru", "name": "Живая", "feed": "f", "enabled": True},
        {"id": "web:stale.ru", "name": "Застывшая", "feed": "f", "enabled": True},
        {"id": "web:dead.ru", "name": "Сломанная", "feed": "f", "enabled": True},
        {"id": "web:paper.ru/daily", "name": "Газета", "feed": "f", "enabled": True},
        {"id": "firm:rare", "name": "Юрфирма", "feed": "f", "enabled": True, "quiet_days": 30},
        {"id": "web:captcha.ru", "name": "Закрытая", "feed": "f", "enabled": True,
         "broken_note": "капча"},
        {"id": "web:back.ru", "name": "Ожившая", "feed": "f", "enabled": True,
         "broken_note": "была капча"},
        {"id": "web:off.ru", "name": "Выключенная", "feed": "f", "enabled": False},
        {"id": "web:nofeed.ru", "name": "Без ленты", "feed": None, "enabled": False},
    ]


def test_feeds_health_live_finds_silent_and_broken_feeds():
    """27 ноября 2026: 12 включенных лент 13 дней не давали записей, и никто
    этого не видел. Проверка называет ленту, которая отвечает ошибкой, и ленту,
    которая отвечает, но застыла (новейшая запись старше порога); известную
    поломку (`broken_note`) показывает отдельно и код возврата не поднимает."""
    import datetime as dt
    import feeds_health
    today = dt.date(2026, 11, 27)
    answers = {
        "web:live.ru": ([{"published": "Thu, 26 Nov 2026 20:46:09 +0300"},
                         {"published": "Mon, 02 Nov 2026 10:00:00 +0300"}], None),
        "web:stale.ru": ([{"published": "Fri, 23 Oct 2026 10:00:00 +0300"}], None),
        "web:dead.ru": ([], "HTTP 404"),
        "web:paper.ru/daily": ([], "HTTP 401"),
        "firm:rare": ([{"published": "2026-11-05T10:00:00+00:00"}], None),   # 22 дня при пороге 30
        "web:captcha.ru": ([], "вместо ленты пришла страница сайта"),
        "web:back.ru": ([{"published": "2026-11-27"}], None),
    }
    asked = []

    def fetcher(src):
        asked.append(src["id"])
        return answers[src["id"]]

    res = feeds_health.check(_health_sources(), today=today, fetcher=fetcher)
    assert "web:off.ru" not in asked and "web:nofeed.ru" not in asked, "выключенные не проверяются"
    assert res["checked"] == 7
    assert [s["id"] for s, _ in res["new"]] == ["web:stale.ru", "web:dead.ru", "web:paper.ru/daily"]
    assert [s["id"] for s, _ in res["known"]] == ["web:captcha.ru"]
    assert [s["id"] for s, _ in res["revived"]] == ["web:back.ru"]
    assert feeds_health.exit_code(res) == 1
    lines = feeds_health.report_lines(res["new"])
    assert lines == ["лента Застывшая молчит 35 дней",
                     "лента Сломанная не работает: адрес ленты больше не существует",
                     "лента Газета (daily) не работает: сайт закрыл доступ к ленте"]
    assert not any("ё" in line or "HTTP" in line for line in lines), "строки отчета читает человек"

    # Все живы, кроме известной поломки, — код 0.
    answers["web:stale.ru"] = answers["web:dead.ru"] = answers["web:paper.ru/daily"] = answers["web:live.ru"]
    assert feeds_health.exit_code(feeds_health.check(_health_sources(), today=today, fetcher=fetcher)) == 0


def test_feeds_health_retries_a_dropped_connection_and_knows_closed_network():
    """Разовый обрыв связи у живой ленты — не находка (вторая попытка), а когда
    не ответило больше половины лент — закрыта сеть из этой среды: код 2,
    о лентах это ничего не говорит."""
    import datetime as dt
    import feeds_health
    today = dt.date(2026, 11, 27)
    ok = ([{"published": "2026-11-27"}], None)
    calls = {}

    def flaky(src):
        calls[src["id"]] = calls.get(src["id"], 0) + 1
        if src["id"] == "web:live.ru" and calls[src["id"]] == 1:
            return [], "URLError: <urlopen error [Errno 104] Connection reset by peer>"
        return ok

    res = feeds_health.check(_health_sources(), today=today, fetcher=flaky)
    assert calls["web:live.ru"] == 2 and not res["new"]

    res = feeds_health.check(_health_sources(), today=today,
                             fetcher=lambda src: ([], "URLError: Tunnel connection failed: 403 Forbidden"))
    assert feeds_health.exit_code(res) == 2


def test_feeds_health_disk_reads_raw_and_does_not_judge_too_early(tmp_path):
    """Без сети — по сырью: лента без записей за порог дней молчит; если сырье
    покрывает меньше порога, о ленте без записей сказано «судить рано»."""
    import datetime as dt
    import feeds_health
    today = dt.date(2026, 11, 27)

    def write(day, rows):
        (tmp_path / (day + ".jsonl")).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    write("2026-11-15", [{"source_id": "web:stale.ru", "url": "u1", "fetched": "2026-11-15"},
                         {"source_id": "web:live.ru", "url": "u2", "fetched": "2026-11-15"}])
    write("2026-11-26", [{"source_id": "web:live.ru", "url": "u3", "fetched": "2026-11-26"}])
    # Кэш полных текстов статей — не лента, в счет не идет.
    (tmp_path / "2026-11-26-articles.jsonl").write_text(
        json.dumps({"source_id": "web:dead.ru", "url": "u4"}) + "\n", encoding="utf-8")

    res = feeds_health.check(_health_sources(), mode="disk", today=today, raw_dir=str(tmp_path))
    new = {s["id"]: v for s, v in res["new"]}
    assert set(new) == {"web:stale.ru", "web:dead.ru", "web:paper.ru/daily"}
    assert new["web:stale.ru"]["days"] == 12 and new["web:dead.ru"]["days"] == 12
    assert [s["id"] for s, _ in res["unknown"]] == ["firm:rare"], \
        "сырья 12 дней при пороге 30 — судить рано, а не «молчит»"
    assert {s["id"] for s, _ in res["known"]} == {"web:captcha.ru", "web:back.ru"}
    assert feeds_health.exit_code(res, "disk") == 1

    # Сырья нет вовсе (новая сессия рутины): находок нет, все «судить рано».
    empty = tmp_path / "empty"
    empty.mkdir()
    res = feeds_health.check(_health_sources(), mode="disk", today=today, raw_dir=str(empty))
    assert not res["new"] and len(res["unknown"]) == 7
    assert feeds_health.exit_code(res, "disk") == 0


def test_registry_has_no_enabled_feed_marked_unchecked_without_reason():
    """Включенная лента, у которой последняя проверка кончилась ошибкой, должна
    нести `broken_note` — причину словами. Иначе это та самая тихая поломка:
    Sostav.ru и «Эксперт» с 31 июля 2026 стояли включенными с `HTTP 404`."""
    reg = json.loads((ROOT / "pipeline" / "ingest" / "sources.json").read_text(encoding="utf-8"))
    bad = [s["id"] for s in reg["sources"]
           if s.get("enabled") and s.get("last_error") and not s.get("broken_note")]
    assert not bad, f"включены, отвечают ошибкой и без пометки broken_note: {bad}"
    for s in reg["sources"]:
        if s.get("quiet_days") is not None:
            assert isinstance(s["quiet_days"], int) and s["quiet_days"] > 0


# ---------- формат телеграм-поста ----------

def test_post_has_no_placeholder_lines(base):
    """Ни одно поле не показывает заглушку («Не раскрыта», «Не привлекался»)
    так, будто это факт, — с Этапа 9 единственное намеренное исключение
    «Сумма: не раскрывается», которое печатается, когда карточка САМА это
    утверждает (партнеры хвалили именно такую строку у поста-образца, а
    `sum=None` — то есть «мы не нашли» — по-прежнему молчит).

    Проверка анкерит значение поля целиком (`^…$`, как и сам
    `format_post.PLACEHOLDER`), а не ищет подстроку где угодно в строке:
    «Предмет» с Этапа 9 может нести целое предложение, честно упоминающее
    частичную нераскрытость («…точный размер пакета публично не
    раскрывался») внутри более широкого факта, — это данные, а не пустое
    поле (CLAUDE.md: «заглушка — это когда ВСЯ строка заглушка»).
    """
    comps = base["companies"]
    for deal in base["deals"][:200]:
        text = format_post.render(deal, comps)
        for line in text.split("\n"):
            m = re.match(r"^(Продавец|Покупатель|Статус|Отрасль): (.+)$", line)
            if m and format_post.PLACEHOLDER.match(m.group(2)):
                pytest.fail(f"{deal['id']}: заглушка как факт — {line!r}")
            if line.startswith("Сумма: "):
                value = line[len("Сумма: "):]
                assert value == "не раскрывается" or not format_post.PLACEHOLDER.match(value), \
                    f"{deal['id']}: сумма-заглушка не в честной форме — {line!r}"


def format_post_check(text):
    sys.path.insert(0, str(Path(__file__).parent / "pipeline" / "publish"))
    import check_post
    return check_post.check(text)


def test_post_always_has_buyer_seller_and_subject_in_that_order():
    """Владелец, 24 сентября 2026: «чтобы по содержанию разделов посты были
    одинаковые; всегда должен быть покупатель, продавец и предмет». До этого
    строка стороны пропадала, если имя уже стояло в заголовке (правило
    Этапа 9 после поста «Алор брокер»), и из 300 последних карточек выходило
    пятнадцать разных наборов строк. Теперь блок постоянен: имя печатается
    всегда, неизвестная сторона — «не раскрыт», как на плашке сайта."""
    deal = {"id": "g6bf41023",
            "title": "«Алор брокер» купил неназванную брокерскую компанию",
            "asset": "неназванная брокерская компания", "buyer_name": "«Алор брокер»",
            "status": "Закрыта", "date": "2026-08-01", "ind": "Рынок ценных бумаг"}
    text = format_post.render(deal, {})
    labels = re.findall(r"<b>([^<:]+):</b>", text)
    assert labels[:3] == ["Покупатель", "Продавец", "Предмет"], text
    assert "<b>Покупатель:</b> «Алор брокер»" in text
    assert "<b>Продавец:</b> не раскрыт" in text
    assert "<b>Предмет:</b> неназванная брокерская компания" in text
    assert "<b>Статус:</b> Закрыта · август 2026" in text
    assert not format_post_check(text), format_post_check(text)


def test_acceptance_catches_verbatim_source_text_and_dangling_motive():
    """Приемка: цепочка от 12 слов подряд с текстом источника — находка
    (правило 1 docs/sources_legal.md); «Цель сделки», начинающаяся с «такой…»,
    — обрывок (Яндекс/VK, 8 октября 2026)."""
    import accept_card
    source = ('Условия сделки не раскрываются. Известно лишь, что все они могут быть '
              'выполнены в первом квартале 2027 года, то есть в период с 1 января по 31 марта.')
    from pipeline import verbatim_check
    card = {"id": "gv1", "title": "Т", "type": "M&A", "buyer": "y", "target": "v",
            "law": {"struct": source}, "eco": {"rationale": "Такой симбиоз даст лидера рынка."}}
    runs = accept_card.verbatim_runs(card, texts=[verbatim_check.words(source)])
    assert runs and runs[0][0] == "law.struct" and runs[0][1] >= 12, runs
    quoted = dict(card, law={"struct": "«%s» — сообщает CNews." % source})
    assert not accept_card.verbatim_runs(quoted, texts=[verbatim_check.words(source)])
    codes = [c for c, _ in accept_card.findings(card, {"companies": {"y": {"name": "Я"}, "v": {"name": "В"}}})]
    assert "why_fragment" in codes, codes


def test_acceptance_catches_a_source_sentence_with_swapped_words():
    """14 октября 2026, отель «Азимут» в Ярославле (g39e9e9c2): фраза Abnews
    «пересказана» заменой трех слов — общая цепочка 6 слов, проверка «12 подряд»
    молчала. Скелет чужого предложения ловится отдельно; честный пересказ
    тех же фактов — нет. Казенное «на момент записи» — тоже находка."""
    import accept_card
    from pipeline import verbatim_check
    source = ("В состав лота включено само здание. Покупателю придется учесть обременение: с 2021 года "
              "объект арендует управляющая компания «Azimut Hotels», договор рассчитан на 25 лет. "
              "Четырехзвездочный отель возвели к 1000-летию города.")
    copied = {"id": "gn1", "title": "Т", "law": {"terms": "Покупателю придется считаться с обременением: с 2021 года "
              "гостиницу арендует управляющая компания «Azimut Hotels», договор заключен на 25 лет."}}
    own = {"id": "gn2", "title": "Т", "law": {"terms": "Гостиница продана вместе с арендой: с 2021 года ею управляет "
           "Azimut Hotels по договору на 25 лет, а покупатель — компания той же группы."}}
    texts = [verbatim_check.words(source)]
    assert accept_card.verbatim_runs(copied, texts=texts) == []          # старая проверка молчит
    near = accept_card.near_copy_sentences(copied, texts=texts)
    assert near and near[0][0] == "law.terms" and near[0][1] >= 0.7, near
    assert accept_card.near_copy_sentences(own, texts=texts) == []
    assert accept_card.STIFF_RE.search("чем он закончился, на момент записи неизвестно")


def test_second_reading_gates_cards_accepted_since_october_9():
    """Второе чтение (8 октября 2026, Яндекс/VK): карточка, принятая с 9 октября,
    без штампа `second_read` в консоль не идет; ответ читателя обязан покрыть
    каждое заполненное поле, `ok` ставит штамп, замечание — возвращает на правку."""
    import second_reading
    card = {"id": "gsr1", "title": "Т", "type": "M&A", "accepted": "2026-10-09",
            "eco": {"rationale": "Мотив.", "fin": "—"}, "law": {"appr": "ФАС."}}
    assert second_reading.needs_second_reading(card)
    assert not second_reading.needs_second_reading(dict(card, accepted="2026-10-08"))
    assert not second_reading.needs_second_reading(dict(card, accepted=True))
    assert second_reading.filled_fields(card) == ["title", "eco.rationale", "law.appr"]
    ok = {"id": "gsr1", "fields": {"title": "ok", "eco.rationale": "ok", "law.appr": "ok"},
          "general": {k: "ok" for k in second_reading.GENERAL_QUESTIONS}, "verdict": "ok"}
    short = dict(ok, fields={"title": "ok"})
    assert second_reading.apply(short, dict(card))[0] == "refused"
    fix = dict(ok, fields=dict(ok["fields"], **{"eco.rationale": "обрывок: начинается с «такой»"}), verdict="fix")
    state, notes = second_reading.apply(fix, dict(card))
    assert state == "fix" and notes == ["eco.rationale: обрывок: начинается с «такой»"]
    stamped = dict(card)
    assert second_reading.apply(ok, stamped, day="2026-10-09")[0] == "stamped"
    assert stamped["second_read"] == "2026-10-09" and not second_reading.needs_second_reading(stamped)
    text = second_reading.questionnaire(card, {"companies": {}})
    assert "[eco.rationale]" in text and "[verbatim]" in text and "Пост" in text


def test_card_text_labels_an_open_auction_sum_as_starting_price():
    """2 ноября 2026, второе чтение gc6fa5d80: `card_text.render_screens` (экран
    «Обзор» в досье второго чтения) всегда писал «Сумма», хотя сайт
    (`static/index.html`, `isListing`) и пост (`format_post.py`) для открытых
    торгов ("Продажа с торгов", статус не «Закрыта») пишут «Начальная цена
    лота» — второй читатель видел не то, что увидит подписчик."""
    import card_text
    listing = {"id": "gl1", "title": "Т", "type": "Продажа с торгов", "status": "Обсуждается",
               "sum": "7,7 млрд ₽", "eco": {}, "law": {}}
    text = card_text.render_screens(listing, {})
    assert "Начальная цена лота: 7,7 млрд ₽" in text and "Сумма: 7,7 млрд ₽" not in text, text
    closed = dict(listing, status="Закрыта")
    text2 = card_text.render_screens(closed, {})
    assert "Сумма: 7,7 млрд ₽" in text2 and "Начальная цена лота" not in text2, text2
    ma = dict(listing, type="M&A", status="Закрыта")
    text3 = card_text.render_screens(ma, {})
    assert "Сумма: 7,7 млрд ₽" in text3, text3


def test_acceptance_flags_a_bare_surname_in_the_title():
    """Владелец, 9 октября 2026: «агробизнес Боброва и Бикова» без имен читается
    газетно — человек в заголовке называется по имени и фамилии."""
    import accept_card
    codes = lambda t: [c for c, _ in accept_card.findings(
        {"id": "gs1", "title": t, "src": [["x", "http://x"]]}, {"companies": {}})]
    assert "bare_surname" in codes("«Бизнес-Эксперт» выиграла торги по агробизнесу Боброва и Бикова")
    assert "bare_surname" not in codes("«Бизнес-Эксперт» выиграла торги по агробизнесу Алексея Боброва и Артема Бикова")
    assert "bare_surname" not in codes("«ВИМ сбережения» выкупили бизнес-центр у Белорусского вокзала")
    assert "bare_surname" not in codes("«Деметра-Холдинг» купил элеваторы в Ульяновской и Волгоградской областях")


def test_publish_report_counts_the_queue_from_pending_not_from_the_routine(tmp_path, monkeypatch):
    """9 октября 2026: отчет публикации написал «5 карточек вы придержали», а
    кнопка «Что придержано» — «Вы придержали: 0». Числа теперь считаются из
    pending.json теми же условиями, что у кнопок, а не берутся с ключей."""
    # придержанные посты живой базы к этому тесту не относятся (17 ноября 2026: один
    # придержанный пост в базе ронял тест и красил main)
    import ops_status as _ops
    monkeypatch.setattr(_ops, 'held_posts_count', lambda *a, **k: 0)
    import ops_status
    # held_posts_count() без пути читает настоящий deals_promoted.json — тест
    # карточек pending.json не связан с живыми придержанными постами базы.
    monkeypatch.setattr(ops_status, "held_posts_count", lambda path=None: 0)
    pend = tmp_path / "pending.json"
    pend.write_text(json.dumps({"cards": [
        {"id": "a", "held": True},
        {"id": "b", "reviewed": "d", "accepted": "d", "draft_sent": True},
        {"id": "c"},
        {"id": "d", "hold_reason": "не сделка"},
    ]}), encoding="utf-8")
    assert ops_status.queue_counts(str(pend)) == (1, 1, 1)
    args = argparse.Namespace(routine="публикация", broken="", posted=0, edited=0, applied=0,
                              soon=0, held=5, unread=0, nothing=True, pending=str(pend))
    args.inbox = str(tmp_path / "no-inbox")
    text, kb = ops_status.build(args)
    assert "1 карточку вы придержали" in text and "5 карточек" not in text, text
    # Сомнительные карточки (приемка не пропустила) решает рутина притока — владельцу
    # в отчет только присланные ему и неотвеченные новости (10 ноября 2026).
    assert "Сомнительных" not in text and "Новостей без вашего ответа" not in text, text


def test_joint_venture_post_names_participants_not_a_buyer():
    """У СП нет покупателя и предмета-компании: обе стороны — участники,
    предмет — само партнерство (Яндекс/VK, 8 октября 2026: пост назвал
    «Яндекс» покупателем, а VK Tech — предметом). Так же и в консоли."""
    comps = {"y": {"name": "Яндекс"}, "v": {"name": "VK"}}
    deal = {"id": "gjv1", "title": "«Яндекс» и VK объединяют ИТ-направления",
            "type": "Создание СП", "buyer": "y", "target": "v", "status": "Обсуждается",
            "asset": "объединение Yandex B2B Tech и VK Tech",
            "eco": {"share": "Один из вариантов – равные доли (по 50%)."}}
    text = format_post.render(deal, comps)
    assert "<b>Участники СП:</b> Яндекс и VK" in text, text
    assert "<b>Предмет:</b> объединение Yandex B2B Tech и VK Tech\n" in text, text
    assert "<b>Доли:</b> Один из вариантов" in text, text
    assert "Покупатель" not in text and "Продавец" not in text
    # Тип «M&A» с пометкой kind=jv — тоже СП, как на сайте (`kindKey`).
    assert "Участники СП" in format_post.render(dict(deal, type="M&A", kind="jv"), comps)
    import send_drafts
    msg = send_drafts.card_message(deal, comps)
    assert "Участники СП: Яндекс и VK" in msg and "Покупатель" not in msg, msg


def test_post_names_several_investors_in_plural():
    """Второе чтение, 18 ноября 2026: двое инвесторов текстом — «Инвесторы»."""
    deal = {"id": "t", "type": "Инвестиция", "kind": "financing", "title": "x",
            "buyer_name": "Валентин Петухов (Wylsacom) и Дмитрий Агневский", "asset": "«Иммортал»"}
    assert format_post.post_roles(deal)[0] == "Инвесторы"
    assert format_post.post_roles(dict(deal, buyer_name="ООО «Консоль»"))[0] == "Инвестор"


def test_minority_stake_with_a_seller_has_a_buyer_not_an_investor():
    """Владелец, 30 декабря 2026 («Группа Астра», Денис Фролов продал 18,7%): «почему не
    продавец, покупатель». Продавец назван — деньги идут ему; «Инвестор» — только у раунда."""
    deal = {"id": "t", "type": "Инвестиция", "title": "x", "seller": "Денис Фролов",
            "asset": "18,7% акций ПАО «Группа Астра»"}
    assert format_post.post_roles(deal)[:2] == ("Покупатель", "Продавец")
    assert format_post.post_roles(dict(deal, seller=None))[0] == "Инвестор"
    html = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    assert 'const buyerRole = d => isRound(d) && !d.seller && !d.seller_id ? "Инвестор"' in html


def test_post_party_block_is_the_same_across_the_base(base):
    """Тот же вопрос на живой базе: у покупок три строки сторон стоят всегда
    и в одном порядке; у раунда нет продавца, если его не назвали, — деньги
    идут в компанию, и выдуманная роль была бы хуже пустоты."""
    comps = base["companies"]
    for deal in base["deals"][-300:]:
        labels = re.findall(r"<b>([^<:]+):</b>", format_post.render(deal, comps))
        roles = [l for l in labels if l in ("Покупатель", "Инвестор", "Инвесторы", "Временный управляющий", "Управляющий",
                                            "Управляющая компания",
                                            "Продавец", "Продавцы", "Собственник", "Предмет")]
        buyer_label, seller_label, subject_label, required = format_post.post_roles(deal)
        want = [l for key, l in (("buyer", buyer_label), ("seller", seller_label),
                                 ("subject", subject_label)) if key in required]
        assert [r for r in roles if r in want] == want, (deal["id"], labels)


def test_post_kind_matches_the_site_classifier():
    """Пост и карточка называют роли одинаково: `_kind_from_type` — копия
    `dealKindOf()` из static/index.html. Сверяем на всех типах из базы по
    тем же правилам, что записаны в JS (ключевые слова не разошлись)."""
    html = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    js = html[html.index("function dealKindOf(typeStr){"):]
    js = js[:js.index("\n}\n") + 3]
    for word in ("ipo", "совместн", "синдицированн", "под залог", "реорганизац", "допэмисси", "временн",
                 "передач"):
        assert word in js, "в dealKindOf нет «%s» — сверьте копию в format_post" % word
    cases = {"IPO": "ipo", "Создание СП": "jv", "Реорганизация": "reorg",
             "Финансирование · структурная сделка": "structured", "M&A": "acquisition",
             "Инвестиция": "acquisition", "Продажа с торгов": "acquisition",
             "Временное управление": "custody", "Передача в управление": "management"}
    for type_str, kind in cases.items():
        assert format_post._kind_from_type(type_str) == kind, type_str


def test_post_never_shows_a_why_line():
    """Владелец, 11 сентября 2026: строка «Зачем» то есть, то нет (зависит от
    того, влез ли мотив в лимит и остался ли он новым к этому моменту поста)
    — «получается дебильно», решение снять ее из постов целиком, а не чинить
    очередным частным случаем (родня уже снятого 11 сентября бага, где
    «Зачем» показывал оценку объема рынка вместо мотива, — тот дефект был бы
    неисчерпаем, пока строка вообще существует). Проверено с честным
    мотивом, который раньше давал строку, — теперь не дает ее никогда."""
    motive = ('Инвестиция позволит ускорить развитие продуктового направления защиты '
              'внешнего периметра — прежде всего технологий управления внешней '
              'поверхностью атаки (EASM) и непрерывного тестирования на проникновение '
              '(PentOps).')
    deal = {"id": "x2", "title": "Positive Technologies купила долю в CyberOK",
            "status": "Закрыта", "date": "2026-09-10", "ind": "ИТ и интернет",
            "eco": {"rationale": motive}}
    text = format_post.render(deal, {})
    assert "Зачем" not in text, text
    assert not hasattr(format_post, '_why_sentence'), \
        "функция строки «Зачем» должна быть удалена вместе со строкой, а не просто не вызываться"


def test_post_subject_line_drops_employee_headcount():
    """Владелец, 11 сентября 2026, карточка «Трамплин Холдинг»/«Мальт
    Систем»: «сколько сотрудников в компании — это не должно быть в
    предмете». Предложение о численности персонала (`eco.target_fin`) не
    описывает ПРЕДМЕТ сделки — оно описывает компанию, как и выручка/
    прибыль, которые уже не попадают в «Предмет» по той же причине
    (`_is_financial_report`)."""
    deal = {"id": "x3", "title": "«Трамплин Холдинг» купил 51% «Мальт Систем»",
            "status": "Закрыта", "date": "2026-09-03", "ind": "ИТ и интернет",
            "asset": "51% ООО «Мальт Систем»",
            "eco": {"share": "51% ООО «Мальт Систем» — дизайн-центр микроэлектроники.",
                    "target_fin": "Выручка ООО «Мальт Систем» за 2025 год — 295,9 млн ₽. "
                                   "Средняя численность работников за 2025 год, по данным "
                                   "ЕГРЮЛ, — 53 человека."}}
    text = format_post.render(deal, {})
    assert "численность" not in text.lower(), text
    assert "53 человека" not in text, text


def test_post_keeps_a_party_name_not_covered_by_the_headline():
    """Продавец, которого в заголовке нет вовсе, — остается."""
    deal = {"id": "x1", "title": "«Алор брокер» купил неназванную брокерскую компанию",
            "seller": "Иван Петров"}
    text = format_post.render(deal, {})
    assert "<b>Продавец:</b> Иван Петров" in text


def test_post_headline_echo_survives_case_and_declension():
    """Пословный компаратор ловит падеж — строгая substring-проверка нет:
    «неназванную» (заголовок) и «неназванная» (предмет) — одно слово."""
    assert not format_post.has_novelty("неназванная брокерская компания",
                                        "купил неназванную брокерскую компанию")
    assert format_post.has_novelty("Иван Петров",
                                    "«Алор брокер» купил неназванную брокерскую компанию")


def test_post_subject_gets_substance_not_a_bare_repeated_name():
    """Образец владельца — конкурентский пост про HeadHunter/Happy Job
    (Этап 9, дополнение брифа): «Предмет» несет точное юрлицо и род занятий
    из карточки (`eco.target_fin`/`eco.share`), а не голое «Happy Job»,
    которое и так уже названо в заголовке."""
    deal = {"id": "gebead2e8", "title": "HeadHunter приобрел 51% компании Happy Job",
            "asset": "Happy Job", "status": "Закрыта", "date": "2026-08-18",
            "eco": {"target_fin": 'Учредители компании — Клочков Алексей Константинович. '
                                   'В соответствии с данными ЕГРЮЛ, основной вид деятельности '
                                   'компании ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ '
                                   '«СЧАСТЛИВАЯ РАБОТА» по ОКВЭД: 62.01 Разработка '
                                   'компьютерного программного обеспечения.'}}
    text = format_post.render(deal, {})
    # С 28 октября 2026 (чтение 20 карточек владельцем) «Финансы предмета»
    # к имени не клеятся: отсев «не показатель» пропускал «В штате компании
    # 153 человека; из имущества…» (ga8c26ffd). Нет профиля предмета — имя
    # стоит одно; суть — в карточке, не обрывком в посте.
    assert "<b>Предмет:</b> Happy Job\n" in text, text
    assert "«СЧАСТЛИВАЯ РАБОТА»" not in text, "обрывок «Финансов предмета» приклеился к имени"


def test_send_plan_trusts_the_site_memory_of_what_was_shown(monkeypatch):
    """Сервер показал карточку сам (28 октября 2026) — рутина не шлет ее второй
    раз, догоняет отметки и снимок поста; сырье с ключом из памяти сайта тоже
    не показывается повторно."""
    import send_drafts
    import promote
    card = {"id": "gS", "title": "Сделка S", "status": "Закрыта", "date": "2026-10-27", "type": "M&A", "ind": "Банки",
            "buyer_name": "ООО «С»", "asset": "сеть «Т»", "src": [["Ъ", "https://www.kommersant.ru/doc/3"]],
            "reviewed": "2026-10-27", "accepted": "2026-10-27", "second_read": "2026-10-27", "eco": {}, "law": {}}
    pending = {"cards": [card]}
    monkeypatch.setattr(promote, "load_pending", lambda: pending)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: {"gS"})
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {})
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [
        {"draft_id": "r9", "title": "Завод продан", "url": "https://example.com/z", "date": "2026-10-27"}])
    monkeypatch.setattr(promote, "load_state", lambda: {}, raising=False)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: {"cards": {"gS": {"shown_at": "x", "post_preview": "<b>Пост</b>"}},
                                                           "raw": [promote.raw_key("Завод продан")]})
    plan, *_rest = send_drafts.build_plan()
    assert plan == [], plan
    assert card["draft_sent"] and card["post_draft_sent"] and card["post_preview"] == "<b>Пост</b>"


def test_send_plan_does_not_catch_up_a_card_without_reading_and_acceptance(monkeypatch, capsys):
    """Бэклог D11 (18 ноября 2026, g74dbc4b1): сайт помнит показ по id, а в очереди
    лежит заново собранная карточка без отметок чтения и приемки — «догонялка»
    не ставит ей `draft_sent`, и в консоль она не уходит, пока не прочитана."""
    import send_drafts
    import promote
    bare = {"id": "gN", "title": "Сделка N", "status": "Закрыта", "date": "2026-11-18", "type": "M&A",
            "ind": "ИТ", "src": [["Ъ", "https://www.kommersant.ru/doc/4"]], "eco": {}, "law": {}}
    pending = {"cards": [bare]}
    monkeypatch.setattr(promote, "load_pending", lambda: pending)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: {"gN"})
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {})
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(promote, "load_state", lambda: {}, raising=False)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: {"cards": {"gN": {"shown_at": "x", "post_preview": "<b>Пост</b>"}},
                                                           "raw": []})
    plan, *_rest = send_drafts.build_plan()
    assert plan == [], plan
    assert "draft_sent" not in bare and "post_draft_sent" not in bare and "post_preview" not in bare
    assert "НЕ ДОГОНЯЮ gN" in capsys.readouterr().out


def test_send_plan_only_one_card_skips_raw_and_other_cards(monkeypatch, tmp_path):
    """`ship_card.py` показывает одну готовую карточку сразу (28 октября 2026):
    план с `only=<id>` — только ее 🗂/📣, без сырья и чужих карточек."""
    import send_drafts
    import promote
    pending = {"cards": [
        {"id": "gA", "title": "Сделка А", "status": "Закрыта", "date": "2026-10-27", "type": "M&A", "ind": "Банки",
         "buyer_name": "ООО «А»", "asset": "сеть «Б»", "src": [["Ъ", "https://www.kommersant.ru/doc/1"]],
         "reviewed": "2026-10-27", "accepted": "2026-10-27", "second_read": "2026-10-27", "eco": {}, "law": {}},
        {"id": "gB", "title": "Сделка Б", "status": "Закрыта", "date": "2026-10-27", "type": "M&A", "ind": "Банки",
         "buyer_name": "ООО «В»", "asset": "сеть «Г»", "src": [["Ъ", "https://www.kommersant.ru/doc/2"]],
         "reviewed": "2026-10-27", "accepted": "2026-10-27", "second_read": "2026-10-27", "eco": {}, "law": {}},
    ]}
    monkeypatch.setattr(promote, "load_pending", lambda: pending)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: {"gA", "gB"})
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {})
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [
        {"draft_id": "r1", "title": "Сырье", "url": "https://example.com/x", "date": "2026-10-27"}])
    monkeypatch.setattr(promote, "load_state", lambda: {}, raising=False)
    plan, *_rest = send_drafts.build_plan(only="gA")
    ids = {item["id"] for _t, _k, (kind, item, _m) in plan if kind == "card"}
    assert ids == {"gA"}, ids
    assert not [1 for _t, _k, (kind, _i, _m) in plan if kind == "raw"], "сырье попало в план одной карточки"
    plan_all, *_rest = send_drafts.build_plan()
    assert {item["id"] for _t, _k, (kind, item, _m) in plan_all if kind == "card"} == {"gA", "gB"}


def test_post_never_prints_a_buyer_line_without_a_buyer_name():
    """Найдено владельцем 25 августа (Pridex/Multispace, ge283bafc): без
    имени покупателя `_party_detail()` все равно подтягивал `eco.context`
    целиком, и пост выходил со строкой «Покупатель: В периметр сделки
    вошли четыре объекта…» — предложение вообще не о покупателе. Деталь
    без имени не идентифицирует сторону: строка «Покупатель» обязана
    нести хотя бы имя, деталь — только довесок к нему, никогда замена."""
    deal = {
        "id": "ge283bafc", "title": "Pridex продал сеть сервисных офисов Multispace",
        "status": "Закрыта", "date": "2026-08-24", "seller": "Pridex",
        "eco": {"context": "В периметр сделки вошли четыре объекта общей площадью "
                            "18,2 тысячи квадратных метров в Москве и Санкт-Петербурге."},
    }
    text = format_post.render(deal, {})
    # Строка покупателя есть всегда (решение владельца 24 сентября 2026), но
    # без имени она говорит «не раскрыт», а не подставляет чужое предложение.
    assert "<b>Покупатель:</b> не раскрыт\n" in text, text
    assert "периметр сделки" not in text, "деталь без стороны, к которой она относится, не публикуется"


def test_post_names_a_treasury_buyback_buyer_instead_of_not_disclosed():
    """Казначейский выкуп собственной доли (gc816c617, «Красная звезда»/
    Евгений Сибирцев, второе чтение 14/15/22 ноября 2026, docs/
    card_parties.md): покупатель и предмет — одно и то же юрлицо, но схема
    не разрешает один профиль сразу в buyer и target
    (test_one_company_holds_one_role_in_a_deal), поэтому `buyer` пуст не
    потому, что покупатель не известен. Флаг buyer_is_target говорит посту
    печатать «сама «Х» (выкуп собственной доли)», а не «не раскрыт»."""
    deal = {
        "id": "gc816c617", "title": "«Красная звезда» купила долю бывшего совладельца Евгения Сибирцева",
        "status": "Закрыта", "date": "2026", "seller": "Евгений Сибирцев",
        "target": "t1", "buyer_is_target": True,
        "eco": {"context": "—"},
    }
    companies = {"t1": {"name": "Красная звезда"}}
    text = format_post.render(deal, companies)
    assert "<b>Покупатель:</b> сама «Красная звезда» (выкуп собственной доли)\n" in text, text
    assert "не раскрыт" not in text, text
    # У акционерного общества выкупают акции, не долю, и слово «сама» с названием
    # мужского рода не согласуется («Глоракс», ga900e320, 24 декабря 2026).
    jsc = format_post.render(dict(deal, title="«Глоракс» купил 2,36% своих акций"),
                             {"t1": {"name": "Глоракс", "legal_short": "ПАО «Глоракс»"}})
    assert "<b>Покупатель:</b> «Глоракс» (выкуп собственных акций)\n" in jsc, jsc


def test_post_marks_a_sum_reported_by_unnamed_sources():
    """A37: сумма со слов источников издания (`sum_basis: "reported"`) на
    сайте подписана «по данным источников», а пост печатал голое число, как
    цену, названную сторонами (g9b852635, 24 ноября 2026)."""
    deal = {"id": "grep1", "title": "«Тест-Покупатель» покупает «Тест-Сервис»",
            "type": "M&A", "status": "Обсуждается", "date": FRESH_DATE, "ind": "ИТ и интернет",
            "buyer_name": "«Тест-Покупатель»", "seller": "Иван Тестов", "asset": "«Тест-Сервис»",
            "sum": "8,1 млрд ₽", "sum_basis": "reported"}
    assert "<b>Сумма:</b> 8,1 млрд ₽ (по данным источников)\n" in format_post.render(deal, {})
    # Основания в поле нет — берется из слоя фактов, как на сайте.
    by_facts = dict({k: v for k, v in deal.items() if k != "sum_basis"},
                    facts={"price": {"meaning": "reported"}})
    assert "8,1 млрд ₽ (по данным источников)" in format_post.render(by_facts, {})
    # Цена, названная сторонами, и сумма без основания — без оговорки.
    for basis in ("disclosed", None, "estimate"):
        assert "по данным" not in format_post.render(dict(deal, sum_basis=basis), {}), basis
    # Оговорка уже в тексте суммы — вторая скобка не ставится.
    own = format_post.render(dict(deal, sum="≈50 млрд ₽ (по оценке)"), {})
    assert "<b>Сумма:</b> ≈50 млрд ₽ (по оценке)\n" in own, own
    # «Не раскрыта» и лот на торгах оговорку не получают.
    assert "по данным" not in format_post.render(dict(deal, sum="Не раскрыта"), {})
    lot = dict(deal, type="Продажа с торгов", status="Объявлена")
    if format_post.is_listing(lot):
        assert "по данным" not in format_post.render(lot, {})
    # Проверка поста перед отправкой такую строку пропускает.
    import check_post
    assert not [p for p in check_post.check(format_post.render(deal, {})) if "Сумма" in p or "данным" in p]


def test_post_attaches_buyer_detail_only_alongside_the_buyer_name():
    """Тот же механизм, положительный случай: имя покупателя есть — деталь
    из `eco.context` законно идет довеском. Само имя перед тире с 4 сентября
    2026 не дублируется, когда деталь называет покупателя первой же (см.
    `names_party_upfront`): строка несет имя ровно один раз."""
    deal = {
        "id": "gx1", "title": "«Ромашка» купила «Одуванчик»",
        "buyer": "b1", "status": "Закрыта", "date": "2026-08-24",
        "eco": {"context": "«Ромашка» — крупный региональный девелопер жилой недвижимости."},
    }
    companies = {"b1": {"name": "«Ромашка»"}}
    text = format_post.render(deal, companies)
    assert "<b>Покупатель:</b> «Ромашка» — крупный региональный девелопер" in text
    assert "«Ромашка» — «Ромашка»" not in text, "имя покупателя напечатано дважды подряд"


def test_post_buyer_name_is_not_printed_twice_when_the_detail_already_says_it():
    """Найдено владельцем 4 сентября 2026 на живом посте о ТЦ «Город Косино»
    (gddb34475): «Покупатель: ООО «Афкап» — Новым владельцем компании стало
    ООО «Афкап» Агиля Мохнатова…» — «повторение странное». Тот же дефект, что
    2 сентября чинили в строке «Предмет» (госпакет Шереметьево), только там
    хватило мягкой сверки по основам слов, а здесь она ОПАСНА, и тест держит
    обе стороны границы (замер по всем 1589 карточкам: мягкое правило меняло
    65 строк и ломало 48 из них).
    """
    # 1. Деталь называет покупателя первой же фразой — имя перед тире лишнее.
    deal = {
        "id": "gddb34475", "title": "«Газпромбанк-инвест» продал ТЦ «Город Косино»",
        "buyer_name": "ООО «Афкап»", "status": "Закрыта", "date": "2026-09-02",
        "eco": {"context": "Новым владельцем компании стало ООО «Афкап» Агиля "
                            "Мохнатова, сына основателя азербайджанской AF Holding."},
    }
    text = format_post.render(deal, {})
    # С 28 октября 2026 из контекста берется только предложение, которое
    # НАЧИНАЕТСЯ с имени стороны; «Новым владельцем… стало ООО «Афкап»» —
    # про сделку, не про покупателя, и к имени не клеится (ср. «Покупатель:
    # ПАО «ЭсЭфАй» — на повторных торгах лот — 50% банка…», g1f8414a3).
    assert "<b>Покупатель:</b> ООО «Афкап»\n" in text, text
    assert "«Афкап» — Новым владельцем" not in text, "имя покупателя напечатано дважды"

    # 2. ИМЯ В ДЕТАЛИ ОТСУТСТВУЕТ, а по основам слов похоже («Займер» ложится
    #    на «займы»): имя обязано остаться, иначе читатель не узнает покупателя
    #    вовсе — ровно дефект Pridex/Multispace, 25 августа.
    deal_stem = {
        "id": "gx-stem", "title": "Продан сервис онлайн-кредитования",
        "buyer_name": "Займер", "status": "Закрыта", "date": "2026-09-02",
        "eco": {"context": "Микрофинансовая компания: онлайн-займы физическим лицам."},
    }
    text_stem = format_post.render(deal_stem, {})
    # С 28 октября 2026: предложение без имени стороны к имени не клеится
    # (даже похожее по основам слов) — имя стоит одно.
    assert "<b>Покупатель:</b> Займер\n" in text_stem, text_stem

    # 3. Имя есть, но в ХВОСТЕ чужой фразы — подлежащее там не покупатель, и
    #    без имени впереди строка читалась бы как «покупатель — DocMed».
    deal_tail = {
        "id": "gx-tail", "title": "Клиника DocMed привлекла инвестиции",
        "buyer_name": "«ТилТех Капитал»", "status": "Закрыта", "date": "2026-09-02",
        "eco": {"context": "Московская сеть клиник доказательной медицины DocMed "
                            "привлекла 200 млн ₽ от инвестиционного фонда «ТилТех Капитал»."},
    }
    text_tail = format_post.render(deal_tail, {})
    # С 28 октября 2026 такая фраза — про DocMed, не про покупателя — к имени
    # не клеится вовсе: имя одно (ср. «Покупатель: ПАО «ЭсЭфАй» — на повторных
    # торгах лот — 50% банка…», g1f8414a3).
    assert "<b>Покупатель:</b> «ТилТех Капитал»\n" in text_tail, text_tail
    assert "сеть клиник" not in text_tail.split("Предмет")[0], "чужая фраза приклеилась к покупателю"

    # И сама граница проверяется напрямую, без рендера целого поста.
    assert format_post.names_party_upfront("ООО «Афкап»", "Новым владельцем стало ООО «Афкап» Агиля")
    assert not format_post.names_party_upfront("Займер", "Микрофинансовая компания: онлайн-займы.")
    assert not format_post.names_party_upfront(
        "«ТилТех Капитал»",
        "Московская сеть клиник доказательной медицины DocMed привлекла 200 млн ₽ "
        "от инвестиционного фонда «ТилТех Капитал».")
    # Разнобой кавычек в базе не должен мешать дословной сверке.
    assert format_post.names_party_upfront('ООО "Афкап"', 'Новым владельцем стало ООО «Афкап».')
    # Подстрока внутри ЧУЖОГО, более длинного имени — не совпадение
    # («Румелко» внутри «Румелко-Агро», g60130b7f, 14 ноября 2026): без
    # границы слова строка «Покупатель: Владеет 21,51% ООО «Румелко-Агро».»
    # выходила без имени покупателя вовсе.
    assert not format_post.names_party_upfront("Румелко", "Владеет 21,51% ООО «Румелко-Агро».")


def test_post_buyer_detail_skips_the_sentence_about_who_reported_the_deal():
    """Найдено владельцем 30 августа на живом посте «Транснефть»/Газпромбанк
    (g60f99ba6): «Покупатель: «Транснефть» — О покупке ... сообщила в
    финансовой отчетности по МСФО...» — предложение о том, КТО И ГДЕ СООБЩИЛ,
    а не о покупателе. Оно еще и выигрывало приоритет «имя в кавычках»,
    потому что имя стороны стояло в кавычках именно в нем. Мета-предложение
    о раскрытии не годится в пояснение стороны никогда."""
    deal = {
        "id": "gx-meta", "title": "«Транснефть» приобрела 7,52% акций Газпромбанка",
        "buyer_name": "«Транснефть»", "status": "Закрыта", "date": "2026-08-28",
        "eco": {"context": "О покупке 7,52% голосующих ценных бумаг одной из компаний "
                            "«Транснефть» сообщила в финансовой отчетности по МСФО за "
                            "первое полугодие 2026 года. Стоимость сделки составила "
                            "40 млрд руб."},
    }
    text = format_post.render(deal, {})
    assert "сообщила в финансовой отчетности" not in text, \
        "мета-предложение о раскрытии ушло в пост как пояснение покупателя"
    # Второе предложение контекста — о цене, не о покупателе: тоже не годится,
    # и от строки остается одно имя.
    assert "<b>Покупатель:</b> «Транснефть»\n" in text, text


def test_post_buyer_detail_requires_a_sentence_about_the_buyer_itself():
    """Замер 30 августа по всем 1575 карточкам: у 93 постов к имени покупателя
    клеилось предложение о ЦЕЛИ или ПРОДАВЦЕ («Покупатель: Иван Тырышкин —
    PPF Group получила 318 млн евро убытка»). Предложение из `eco.context`
    может пояснять сторону, только если называет ЕЕ; описание профиля (`desc`)
    проверки не требует — оно по построению о компании."""
    deal = {
        "id": "gx-alien", "title": "Завод «Прогресс» продан частному инвестору",
        "buyer_name": "Иван Тырышкин", "status": "Закрыта", "date": "2026-08-24",
        "eco": {"context": "PPF Group в первом полугодии 2022 года получила 318 млн "
                            "евро убытка по МСФО против прибыли годом ранее."},
    }
    text = format_post.render(deal, {})
    assert "<b>Покупатель:</b> Иван Тырышкин" in text, "имя с новизной к заголовку остается"
    assert "PPF Group" not in text, "чужое предложение приклеилось к имени покупателя"
    # А предложение, называющее покупателя, — законный довесок.
    deal_ok = dict(deal, eco={"context": "Иван Тырышкин ранее возглавлял биржу РТС "
                                          "и брокерскую компанию «Атон»."})
    text_ok = format_post.render(deal_ok, {})
    # Деталь начинается с имени — печатаем ее одну, без имени перед тире
    # (4 сентября 2026, см. `names_party_upfront`).
    assert "<b>Покупатель:</b> Иван Тырышкин ранее возглавлял" in text_ok
    assert "Тырышкин — Иван Тырышкин" not in text_ok, "имя напечатано дважды"


def test_post_buyer_detail_ignores_a_short_random_prefix_match():
    """Найдено 13 октября 2026 на живом посте о «Доме Капеллы» (`g2bd95d6e`):
    `_same_word` принимает общее начало от 3 знаков, и короткое слово
    «конца» (из «...конца XIX века») наугад совпало с «Конюшенная» и
    «Коннэкт» — общее начало «кон» у слов с разным корнем. Пост выходил
    со строкой «Покупатель: ООО «Гранд Конюшенная»... — Здание — памятник
    федерального значения...» — предложение вообще не о покупателе.
    `_mentions_party` держит более строгий порог (4 знака), не трогая
    общий `review._same_word`."""
    deal = {
        "id": "g2bd95d6e", "title": "Бизнесмен Мусса Экзеков купил историческое здание",
        "buyer_name": "ООО «Гранд Конюшенная» и ООО «Коннэкт» (структуры Муссы Экзекова)",
        "status": "Закрыта", "date": "2026-09-30",
        "eco": {"context": "Здание — памятник федерального значения «Дом Капеллы» "
                            "конца XIX века, часть квартала «Дворы Капеллы» рядом с "
                            "Певческой капеллой на набережной Мойки."},
    }
    text = format_post.render(deal, {})
    assert "<b>Покупатель:</b> ООО «Гранд Конюшенная» и ООО «Коннэкт» (структуры Муссы Экзекова)\n" in text, text
    assert "памятник федерального значения" not in text, \
        "чужое предложение о здании приклеилось к имени покупателя по случайному совпадению начал слов"


def test_reporting_meta_needs_both_a_verb_and_a_channel():
    """Защита от перефильтровки: «сообщила, что покупка усилит позиции» —
    содержание, а не мета (глагол есть, канала раскрытия нет). Фильтр требует
    обоих признаков сразу."""
    assert format_post._is_reporting_meta(
        "О покупке доли компания сообщила в финансовой отчетности по МСФО.")
    assert format_post._is_reporting_meta(
        "Сделка закрыта в марте, говорится в пресс-релизе покупателя.")
    assert not format_post._is_reporting_meta(
        "Компания сообщила, что покупка усилит ее позиции на рынке.")
    assert not format_post._is_reporting_meta(
        "Выручка завода в 2025 году составила 4 млрд рублей.")


def test_post_buyer_detail_skips_the_sentence_about_the_data_source():
    """Найдено 14 октября 2026 на посте о Максиме Плаксине/«800 Degrees»
    (`g33051f70`): первое предложение `eco.context` — «Сделка зафиксирована
    в базе СПАРК: Максим Плаксин приобрел...» — называет покупателя, но
    начинается с мета-фразы про источник записи, а не про него самого.
    Имя Плаксина попадало в первые 60 знаков детали, и `names_party_upfront`
    (окно, а не дословное начало) решал, что имя «впереди», печатая деталь
    целиком без отдельной строки с именем. `_is_reporting_meta` этот класс
    не ловил — глагол «зафиксирована» и канал «база СПАРК»/«реестр» в
    фильтре не было. Тот же дефект — у «Это зафиксировано в реестре
    сведений о банкротстве» (`gbfe2ee65`, нашел замер по всей базе)."""
    deal = {
        "id": "g33051f70", "title": "Максим Плаксин купил 25% доли в компании «800 Degrees»",
        "buyer_name": "Максим Плаксин", "status": "Закрыта", "date": "2026-10-14",
        "eco": {"context": "Сделка зафиксирована в базе СПАРК: Максим Плаксин приобрел "
                            "четверть компании «800 Degrees». Сам Плаксин — основатель "
                            "платформы giper.fm."},
    }
    text = format_post.render(deal, {})
    # С 28 октября 2026 к имени клеится только предложение, начинающееся с
    # него самого; «Сам Плаксин — основатель…» начинается не с имени — имя
    # стоит одно.
    assert "<b>Покупатель:</b> Максим Плаксин\n" in text, text
    assert "Покупатель:</b> Сделка зафиксирована" not in text, \
        "мета-фраза про источник записи заняла место имени покупателя"


def test_post_subject_line_names_the_subject_not_its_revenue():
    """Найдено владельцем 7 сентября 2026 на черновике поста «Базис»/Proto:
    «Предмет: По данным Saby Profile, доходы ООО «ПротоСервисез» … составили
    9,5 млн руб.» — вместо предмета в строке стояли его финансовые
    показатели. Причина — приоритет источников: при пустом «Предмет / доля»
    деталь берется из «Финансов предмета», а там первое предложение почти
    всегда числовое. Из «Финансов предмета» в «Предмет» идет только то
    предложение, которое НАЗЫВАЕТ предмет."""
    deal = {
        "id": "g95370469", "title": "«Базис» купил 70% компании Proto",
        "status": "Закрыта", "date": "2026-09-07", "target": "t1",
        "eco": {"target_fin": "По данным Saby Profile, доходы ООО «ПротоСервисез» "
                              "по итогам 2025 г. составили 9,5 млн руб., чистая "
                              "прибыль – 4,5 млн руб."},
    }
    companies = {"t1": {"name": "ООО «Протосервисез»",
                        "desc": "Московская компания, работает с 2014 года."}}
    text = format_post.render(deal, companies)
    # с 12 ноября 2026 описание профиля в «Предмет» не идет (владелец, ВТС)
    assert "<b>Предмет:</b> ООО «Протосервисез»\n" in text, text
    assert "9,5 млн руб." not in text, "показатели предмета выданы за предмет"

    # Предложение «Финансов предмета», которое называет юрлицо, а не показатель,
    # по-прежнему годится: ради него источник в приоритеты и попал (карточка-
    # образец HeadHunter/Happy Job).
    # С 28 октября 2026 «Финансы предмета» в пост не идут вовсе (обрывки
    # «В штате компании 153 человека…» проходили отсев); короткая запись
    # доли из `eco.share`, начинающаяся с числа, — идет.
    named = dict(deal, target=None, eco={
        "target_fin": "Выручка выросла до 4 млрд ₽. Покупается 51% ООО «Счастливая работа»."})
    assert "51% ООО «Счастливая работа»" not in format_post.render(named, {})
    shared = dict(deal, target=None, eco={"share": "51% ООО «Счастливая работа»"})
    assert "51% ООО «Счастливая работа»" in format_post.render(shared, {})


def test_post_subject_sentences_from_different_sources_get_a_period_between_them():
    """Найдено 30 августа на «Транснефть»/Газпромбанк (g60f99ba6): `eco.share`
    — короткая фраза без точки на конце, а не предложение. Когда предмет
    (`asset`) уже назван в заголовке и не новый, `_subject_detail()` берет
    ВТОРОЙ источник — профиль цели (`desc`) — и раньше `' '.join(...)` клеил
    его к `eco.share` встык: «...ценных бумаг Опорный банк газовой отрасли»
    читалось как один сломанный кусок текста. Между двумя источниками
    обязана стоять точка, а не пробел."""
    deal = {
        "id": "g60f99ba6", "title": "«Транснефть» приобрела 7,52% акций Газпромбанка",
        "status": "Закрыта", "date": "2026-08-28", "target": "t1",
        "eco": {"share": "7,52% голосующих ценных бумаг"},
    }
    companies = {"t1": {"name": "Газпромбанк",
                        "desc": "Опорный банк газовой отрасли: корпоративное кредитование."}}
    text = format_post.render(deal, companies)
    # С 19 октября 2026 первым идет описание предмета, потом доля.
    assert "кредитование 7,52%" not in text, "два источника склеены без знака препинания"
    # с 12 ноября 2026 описание профиля в «Предмет» не идет — остается доля
    assert "<b>Предмет:</b> Газпромбанк — 7,52% голосующих ценных бумаг." in text, text


def test_sentence_split_does_not_break_multi_dot_abbreviations():
    """18 сентября 2026, карточка «Ашан»/временное управление (`g2daf32fe`):
    `_sentences()` резала «точка + пробел + заглавная», и «АО «Л.Е.В.
    Менеджмент» также будет управлять...» разваливалось на «Л.Е.В.» и
    «Менеджмент» также будет...» — в посте от имени управляющего осталась
    только половина («Предмет: Auchan Russia — Менеджмент» также будет
    управлять...»). Причина глубже одной карточки: `_significant_words()`
    режет текст на буквы по одной (периоды — не часть слова), и однобуквенные
    «Л», «Е», «В» короче двух знаков и не считаются значимыми — фрагмент
    «Л.Е.В.» терял всякую «новизну» и вымывался целиком. Починка — не
    склеивать «X.Y.» с СЕДУЮЩИМ предложением, если букве перед точкой
    предшествует ЕЩЕ ОДНА точка (иначе обычный акроним вроде «ВТБ.»/«IPO.»
    тоже перестал бы завершать предложение — а он должен). Замер по всей
    базе (55 случаев: инициалы человека, «B.V.», «J.P. Morgan», «A.D.») —
    ни одного ложного срабатывания."""
    text = ('«Л.Е.В. Менеджмент» также будет управлять 100% ООО «Ашан». '
            'Сумма сделки не раскрывается.')
    sentences = format_post._sentences(text)
    assert sentences[0].startswith('«Л.Е.В. Менеджмент»'), \
        "сокращение «Л.Е.В.» оторвано от своего предложения: %r" % sentences
    # Обычный акроним из одной точки по-прежнему завершает предложение —
    # иначе правило просто перестало бы резать вообще что-либо.
    ordinary = format_post._sentences('Финансирование обеспечил ВТБ. Стратегическая цель — консолидация рынка.')
    assert ordinary == ['Финансирование обеспечил ВТБ.', 'Стратегическая цель — консолидация рынка.']


def test_sentence_split_keeps_address_abbreviations_and_dots_inside_quotes():
    """28 октября 2026, карточки `g5e7d168d` (Росимущество/«Челябинскоблгаз»)
    и `g61b33118` («Черкизово»/«Руском»): «Предмет» поста обрывался на
    «…ОАО «Челябинскоблгаз», г.» и на «…бренд «Богатство Сибири.» — признак
    «точка + пробел + заглавная» рвал адресное сокращение «г. Челябинск» и
    точку внутри незакрытых «елочек», а приоритет кавычек в
    `_pick_novel_sentences()` выбирал именно обрывок (в нем есть «»), а
    связную вторую половину выбрасывал. Теперь оба случая — одно
    предложение; год «в 2024 г.» и одноточечный акроним «ВТБ.» по-прежнему
    кончают предложение, незакрытая кавычка без закрытия в следующем куске
    ничего не склеивает (иначе одна потерянная кавычка склеила бы весь
    текст)."""
    city = format_post._sentences(
        'Юрлицо — ОАО «Челябинскоблгаз», г. Челябинск, основной вид деятельности — аренда. '
        'Вторая фраза.')
    assert city == ['Юрлицо — ОАО «Челябинскоблгаз», г. Челябинск, основной вид деятельности — аренда.',
                    'Вторая фраза.'], city
    brand = format_post._sentences(
        'Птицефабрика в Голышманово, бренд «Богатство Сибири. Бройлер»: семь площадок. '
        'Продана «Черкизово».')
    assert brand == ['Птицефабрика в Голышманово, бренд «Богатство Сибири. Бройлер»: семь площадок.',
                     'Продана «Черкизово».'], brand
    year = format_post._sentences('Выручка выросла в 2024 г. Прибыль упала.')
    assert year == ['Выручка выросла в 2024 г.', 'Прибыль упала.'], year
    stray = format_post._sentences('Компания называет это «прорывом. Рынок согласен.')
    assert stray == ['Компания называет это «прорывом.', 'Рынок согласен.'], stray
    # Сквозной случай: деталь предмета в посте — целое предложение профиля.
    deal = {"id": "g5e7d168d", "title": "Актив Юревича продали вдвое дешевле",
            "status": "Закрыта", "date": "2026-09-28", "target": "t1",
            "seller": "Росимущество", "buyer": "b1"}
    companies = {"t1": {"name": "Челябинскоблгаз",
                        "desc": "Юрлицо — ОАО «Челябинскоблгаз», г. Челябинск, основной вид "
                                "деятельности по ЕГРЮЛ — аренда и управление собственной недвижимостью."},
                 "b1": {"name": "Уральская нефтяная компания", "desc": "Торговля топливом."}}
    text = format_post.render(deal, companies)
    # с 12 ноября 2026 описание профиля предмета в пост не идет
    assert 'основной вид деятельности' not in text, text
    assert '», г.\n' not in text, text


def test_shorten_detail_does_not_leave_a_label_without_its_value():
    """«…, основной вид деятельности по ЕГРЮЛ — консультирование бизнеса; …»
    резалось перед тире, и строка покупателя кончалась на «по ЕГРЮЛ.» без
    самого вида деятельности (2 ноября 2026, «Бизнес-Эксперт», g5b4e85aa).
    Подпись без значения не режется — берется предыдущая запятая; законченная
    мысль и описание без подписи («один из крупнейших производителей…»)
    режутся перед тире как раньше."""
    import format_post
    cap = format_post.DETAIL_PARTY_MAX
    desc = ("Компания из Верхней Пышмы (Свердловская область), основной вид деятельности "
            "по ЕГРЮЛ — консультирование бизнеса; владеет санаторно-курортной компанией "
            "«Триумф» («Нижние Серги Курорт»). Юрлицо — ООО «Бизнес-Эксперт».")
    assert format_post.shorten_detail(desc, cap) == "Компания из Верхней Пышмы (Свердловская область)"
    assert format_post.shorten_detail(
        "Компания основана в 2010 году в Екатеринбурге и управляет сетью клиник — крупнейшей "
        "на Урале по числу филиалов, по данным отраслевого рейтинга за 2025 год", cap
    ) == "Компания основана в 2010 году в Екатеринбурге и управляет сетью клиник"
    assert format_post.shorten_detail(
        "Один из крупнейших в мире производителей березовой фанеры — лидер отрасли по объему "
        "выпуска на двух континентах и в трех странах", cap
    ) == "Один из крупнейших в мире производителей березовой фанеры"
    assert format_post.shorten_detail(
        "Девелопер из Казани, выручка за 2025 год по данным ГИР БО — 12,4 млрд ₽, чистая прибыль — "
        "1,1 млрд ₽; строит жилые кварталы в Казани и Набережных Челнах", cap
    ) == "Девелопер из Казани, выручка за 2025 год по данным ГИР БО — 12,4 млрд ₽, чистая прибыль — 1,1 млрд ₽"


def test_party_detail_skips_bare_legal_entity_note():
    """28 октября 2026, карточки `g0f479af0` (ЛСР) и `ge881187c` («Норебо»):
    профиль покупателя кончается реестровой пометкой «Юрлицо — ПАО «Группа
    ЛСР».» / «Юрлицо головной компании — АО «Норебо Холдинг».», приоритет
    кавычек в `_pick_novel_sentences` ставил ее первой, и пост выходил
    «Покупатель: Юрлицо — ПАО «Группа ЛСР».» — без имени и без рассказа о
    стороне (188 профилей несут такую фразу; замер — 37 постов). Пометка
    остается в карточке, в строку стороны идет описание. Для «Предмета»
    отсеивается только ГОЛАЯ пометка («Юрлицо — ООО «Красная руда».»);
    пометка с городом и родом занятий («…, г. Челябинск, основной вид
    деятельности…») остается — там есть что сказать."""
    deal = {"id": "g0f479af0", "title": "ЛСР выкупит у акционеров собственные акции",
            "status": "Подписана", "date": "2026-10-28", "buyer": "b1",
            "asset": "акции ЛСР"}
    companies = {"b1": {"name": "Группа ЛСР",
                        "desc": "Петербургский девелопер жилья, один из крупнейших в России. "
                                "Юрлицо — ПАО «Группа ЛСР»."}}
    text = format_post.render(deal, companies)
    assert 'Покупатель:</b> Группа ЛСР — петербургский девелопер жилья' in text, text
    assert 'Юрлицо — ПАО' not in text, text
    # Предмет: голая пометка отсеивается, описание идет в строку.
    deal2 = {"id": "gee625a0f", "title": "РМК купила геологоразведочную компанию",
             "status": "Закрыта", "date": "2026-09-01", "target": "t1", "buyer": "b2"}
    companies2 = {"t1": {"name": "Красная руда",
                         "desc": "Юрлицо — ООО «Красная руда». Геологоразведочная компания "
                                 "с лицензиями на поиск золота на Алтае."},
                  "b2": {"name": "РМК", "desc": "Медный холдинг."}}
    text2 = format_post.render(deal2, companies2)
    assert '<b>Предмет:</b> Красная руда\n' in text2, text2
    # Пометка с продолжением для предмета остается.
    assert format_post._BARE_LEGAL_ENTITY_NOTE.match('Юрлицо — ООО «Красная руда».')
    assert not format_post._BARE_LEGAL_ENTITY_NOTE.match(
        'Юрлицо — ОАО «Челябинскоблгаз», г. Челябинск, основной вид деятельности — аренда.')


def test_buyer_label_is_not_pokupatel_for_custody_deals():
    """Тот же случай, что и выше, но про подпись строки, а не про обрыв
    текста: «Покупатель» неверно для временного управления по указу
    президента — покупателя там нет, есть назначенный управляющий (owner,
    18 сентября 2026: «когда национализируют активы там нет покупателя и
    продавца»). `d.kind` — то же поле, что читает и `static/index.html`."""
    assert format_post._buyer_label({'kind': 'custody'}) == 'Временный управляющий'
    assert format_post._buyer_label({'kind': 'acquisition'}) == 'Покупатель'
    assert format_post._buyer_label({}) == 'Покупатель'


def test_post_sum_placeholder_is_shown_honestly_only_when_the_card_states_it():
    """«Сумма: не раскрывается» — когда карточка САМА это утверждает
    (текст-заглушка «Не раскрыта»), а не когда `sum=None` (мы просто не
    нашли — молчание честнее)."""
    stated = {"id": "x1", "title": "Т", "sum": "Не раскрыта"}
    assert "<b>Сумма:</b> не раскрывается" in format_post.render(stated, {})

    unknown = {"id": "x2", "title": "Т"}
    assert "<b>Сумма:</b>" not in format_post.render(unknown, {})


def test_post_status_gets_the_closing_month_only_when_closed():
    from datetime import date as _date
    today = _date(2026, 7, 20)
    closed = {"id": "x1", "title": "Т", "status": "Закрыта", "date": "2026-07-15"}
    assert "<b>Статус:</b> Закрыта · июль 2026" in format_post.render(closed, {}, today=today)

    discussed = {"id": "x2", "title": "Т", "status": "Обсуждается", "date": "2026-07-15"}
    text = format_post.render(discussed, {}, today=today)
    assert "<b>Статус:</b> Обсуждается" in text and "июль 2026" not in text


def test_fin_summary_matches_the_owner_sample_post():
    """Числа сверены с реальным постом конкурента про Happy Job/HeadHunter —
    та же выручка/прибыль/динамика г/г, которые владелец прислал как образец."""
    happy_job = [
        {"year": 2024, "revenue_rub": 371_441_000, "net_profit_rub": 2_104_000},
        {"year": 2025, "revenue_rub": 440_564_000, "net_profit_rub": 2_127_000},
    ]
    year, text = format_post.fin_summary(happy_job)
    assert year == 2025
    assert "440,6 млн ₽ (+18,6% г/г)" in text
    assert "2,1 млн ₽ (+1,1% г/г)" in text
    assert format_post.fin_summary([]) is None
    assert format_post.fin_summary([{"year": 2025, "revenue_rub": None, "net_profit_rub": None}]) is None


def test_fin_summary_keeps_yoy_after_new_year():
    """1 января 2027: год сравнения (2024) выпал за порог возраста отчета,
    и динамика г/г пропала бы из всех постов. Порог — только для года показа."""
    import datetime
    rows = [
        {"year": 2024, "revenue_rub": 371_441_000, "net_profit_rub": 2_104_000},
        {"year": 2025, "revenue_rub": 440_564_000, "net_profit_rub": 2_127_000},
    ]
    year, text = format_post.fin_summary(rows, today=datetime.date(2027, 1, 1))
    assert year == 2025 and "(+18,6% г/г)" in text
    assert format_post.fin_summary(rows[:1], today=datetime.date(2027, 1, 1)) is None


def test_fin_summary_omits_yoy_without_a_prior_year():
    only_year = [{"year": 2025, "revenue_rub": 1_000_000, "net_profit_rub": None}]
    year, text = format_post.fin_summary(only_year)
    assert year == 2025 and "г/г" not in text


def test_needs_review_before_post_catches_the_alor_case():
    """Этап 9, П2-9: карточка «Алор брокер» (24 августа) — все поля eco/law
    заглушки «—», extra пуст, reviewed не стоит. Ровно такую карточку гейт
    обязан отложить, а не пропустить постом со всеми пустыми линзами."""
    alor = {
        "id": "g6bf41023", "title": "«Алор брокер» купил неназванную брокерскую компанию",
        "buyer_name": "«Алор брокер»", "asset": "неназванная брокерская компания",
        "eco": {"sum": "—", "share": "—", "val": "—", "target_fin": "—", "fin": "—",
                "rationale": "—", "context": "—", "finadv": "—"},
        "law": {"struct": "—", "appr": "—", "terms": "—"},
        "extra": "",
    }
    assert format_post.needs_review_before_post(alor)


def test_needs_review_before_post_lets_a_reviewed_empty_card_through():
    """Пустая карточка, которую уже читали (reviewed стоит), — не тормоз:
    «читали, добавить нечего» публикуется как есть, а не ждет вечно."""
    reviewed_empty = {
        "id": "x1", "title": "Т", "sum": "Не раскрыта",
        "eco": {"sum": "—"}, "law": {}, "extra": "",
        "reviewed": "2026-08-24",
    }
    assert not format_post.needs_review_before_post(reviewed_empty)


def test_needs_review_before_post_lets_a_substantive_card_through():
    """Хоть одно настоящее поле сверх заголовка (extra, любое eco/law,
    консультант) — гейт не держит карточку, читать уже нечего."""
    with_extra = {"id": "x2", "title": "Т", "extra": "Компания основана в 2010 году."}
    assert not format_post.needs_review_before_post(with_extra)

    with_eco = {"id": "x3", "title": "Т", "eco": {"rationale": "Цель — консолидация рынка."}}
    assert not format_post.needs_review_before_post(with_eco)

    with_adv = {"id": "x4", "title": "Т",
                "law": {"adv": [["Продавец", "Ivanov & Partners", ""]]}}
    assert not format_post.needs_review_before_post(with_adv)

    # Отсутствие eco/law целиком (не заглушка, а просто нет ключа) — тоже
    # «нечего показать сверх заголовка», гейт срабатывает.
    bare = {"id": "x5", "title": "Т"}
    assert format_post.needs_review_before_post(bare)


def test_main_holds_back_an_empty_unreviewed_card_instead_of_posting_it(monkeypatch, tmp_path, capsys):
    """Интеграционно: main() не отправляет пустую непрочитанную карточку —
    она остается в отчете прогона как «ждет дочитывания», а не улетает в
    канал с одним заголовком и без единого факта."""
    deal = {
        "id": "gX2", "title": "«Алор брокер» купил неназванную брокерскую компанию",
        "buyer_name": "«Алор брокер»", "asset": "неназванная брокерская компания",
        "date": FRESH_DATE,
        "eco": {"sum": "—", "share": "—", "val": "—", "target_fin": "—", "fin": "—",
                "rationale": "—", "context": "—", "finadv": "—"},
        "law": {"struct": "—", "appr": "—", "terms": "—"},
    }
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {}
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    boom = _FakeClient([])  # ни один вызов не ожидается
    monkeypatch.setattr(send_telegram, "_client", lambda: boom)

    send_telegram.main(write=True, ignore_pace=True)

    assert boom.calls == [], "пустая непрочитанная карточка не должна уходить постом"
    out = capsys.readouterr().out
    assert "gX2" in out and "дочитывания" in out

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert deal["id"] not in written["telegram_posts"], "карточка не помечена отправленной — она не отправлена"


BANK_ENTRY = {"as_of_balance": "2026-04-01", "as_of_profit": "2026-07-01", "regnum": 2726,
              "assets_rub": 1474898000, "assets_rub_prior_year": 1561395000,
              "equity_rub": 1340212000, "equity_rub_prior_year": 1407307000, "net_profit_rub": 0}


def test_bank_fin_summary_gives_central_bank_figures_with_a_dated_label():
    """Пост о сделке с банком или НКО выходил без финансов (ФНС их не дает):
    29 сентября 2026 — «дочка» Western Union, а конкурент 3 октября дал баланс
    НКО. Теперь строка собирается из bank_finance.json (форма 806), подпись —
    дата формы, а не «год»; старый баланс не показывается."""
    from datetime import date
    period, text = format_post.bank_fin_summary(BANK_ENTRY, today=date(2026, 10, 4))
    assert period == "на 1 апреля 2026 года"
    assert text.startswith("Активы 1,5 млрд ₽ (−5,5% г/г) · Собственные средства 1,3 млрд ₽")
    assert text.endswith("по данным Банка России") and "Прибыль" not in text
    assert format_post.bank_fin_summary(dict(BANK_ENTRY, as_of_balance="2023-10-01"), today=date(2026, 10, 4)) is None
    assert format_post.bank_fin_summary(dict(BANK_ENTRY, net_profit_rub=12000000), today=date(2026, 10, 4))[1] \
        .count("Прибыль за 6 месяцев 2026 года 12,0 млн ₽") == 1
    deal = {"id": "x1", "title": "А купил Б", "asset": "Б", "target": "b"}
    html = format_post.render(deal, {"b": {"name": "Б", "desc": ""}}, fin={"target": (period, text)})
    assert "Финансы" not in html, "финансов в посте нет (владелец, 29 октября 2026)"


def test_build_fin_takes_bank_figures_without_fns_client():
    """Банк среди сторон — финстрока без сети и без ключа ФНС, из
    bank_finance.json; небанковская сторона без ключа — по-прежнему пусто."""
    deal = {"id": "x1", "target": "gbank", "buyer": "gother"}
    fin = send_telegram.build_fin(deal, {"gother": "7736207543"}, None, bank_finance={"gbank": BANK_ENTRY})
    assert set(fin) == {"target"} and fin["target"][0] == "на 1 апреля 2026 года"
    assert send_telegram.build_fin(deal, {}, None, bank_finance={}) == {}


def test_post_never_prints_the_financial_line():
    """Владелец, 29 октября 2026 (Velle): «надо перестать финансы в посты
    добавлять, из-за них посты некрасивые». Строка «Финансы покупаемой
    компании» не печатается, даже если финансы переданы; финансы остаются
    на сайте."""
    deal = {"id": "x1", "title": "А купил Б", "asset": "Б", "target": "b"}
    companies = {"b": {"name": "Б", "desc": ""}}
    fin = {"target": (2025, "Выручка 1,0 млрд ₽")}
    assert "Финансы" not in format_post.render(deal, companies, fin=fin)
    assert "Финансы" not in format_post.render(deal, companies)


def test_post_links_to_the_card_by_a_button_and_to_the_source_in_the_text(base):
    """Ссылки на платформу — кнопками под постом, источник — в тексте.

    Владелец 2 сентября 2026: «кнопки экономист/юрист красивые со стрелочками,
    но нивелируют ценность перехода на карточку сделки». Три текстовые ссылки
    подряд конкурировали друг с другом; в настоящей клавиатуре Telegram
    иерархия видна: карточка — широкая кнопка первым рядом, линзы — узкие
    вторым. Источник остается в тексте: это факт о сделке, а не навигация.
    """
    comps = base["companies"]
    deal = next(d for d in base["deals"]
                if d.get("src") and len(d["src"][0]) > 1 and str(d["src"][0][1]).startswith("http"))
    text = format_post.render(deal, comps)
    assert deal["src"][0][1] in text
    # С 13 октября 2026 ссылка на карточку — еще и последней строкой текста,
    # той же подписью, что кнопка (владелец), ровно одна.
    assert text.count(f"/#/deal/{deal['id']}") == 1
    # С 14 октября 2026 ссылкой — только «карточке сделки» (владелец: иначе
    # «контраста нет и вообще не видно»).
    assert text.rstrip().endswith('Подробнее в <a href="%s/#/deal/%s">карточке сделки</a>'
                                  % (format_post.SITE, deal["id"])), text[-200:]
    assert "→ Экономист" not in text and "→ Юрист" not in text

    buttons = format_post.render_buttons(deal)
    rows = buttons["inline_keyboard"]
    # С 3 октября 2026 клавиатура — одна кнопка: владелец, «просто кнопки
    # „Открыть карточку сделки“ достаточно»; кнопки линз сняты.
    assert len(rows) == 1 and len(rows[0]) == 1 and rows[0][0]["url"].endswith("/#/deal/%s" % deal["id"]), rows
    assert rows[0][0]["text"] == "Открыть карточку сделки"
    # Черновик в консоли обязан показывать и кнопки: их не видно в тексте.
    preview = format_post.buttons_preview(deal)
    for row in rows:
        for b in row:
            assert b["url"] in preview and b["text"] in preview


def test_post_keyboard_has_only_the_card_button():
    """Кнопки «Экономист» и «Юрист» под постом сняты (владелец, 3 октября
    2026); у любой карточки под постом ровно одна кнопка — открыть карточку."""
    lawful = {"id": "x1", "title": "Т", "sum": "1 млрд ₽", "law": {"appr": "ФАС одобрила сделку в июне."},
              "eco": {"share": "100% акций"}}
    labels = [b["text"] for row in format_post.render_buttons(lawful)["inline_keyboard"] for b in row]
    assert labels == ["Открыть карточку сделки"], labels


def test_post_labels_a_listing_price_as_a_starting_price():
    """Лот на торгах без покупателя — не сделка: его цена в посте — «Начальная
    цена лота», а не «Сумма» (владелец, 3 октября 2026, посты о недвижимости
    «Дом.РФ» с ценами 3–7 млн ₽ за особняки)."""
    deal = {"id": "x2", "title": "«Дом.РФ» продает особняк", "date": "2026-10-02", "status": "Обсуждается",
            "ind": "Недвижимость", "type": "Продажа с торгов", "seller": "«Дом.РФ»",
            "asset": "купеческий особняк в Сыктывкаре", "sum": "7,15 млн ₽",
            "src": [["РИА Недвижимость", "https://realty.ria.ru/1"]]}
    text = re.sub(r"<[^>]+>", "", format_post.render(deal, {}))
    assert "Начальная цена лота: 7,15 млн ₽" in text, text
    assert "Сумма:" not in text
    assert format_post.is_listing(deal) and not format_post.is_listing(dict(deal, status="Закрыта"))
    import check_post
    assert check_post.check(format_post.render(deal, {})) == []


def test_post_does_not_repeat_the_same_advisory_firm(base):
    """«Aspring Capital» и «Aspring Capital (инвестиционный банк)» — одна
    фирма: скобочное уточнение и правовая форма к имени не относятся
    (жалоба владельца «два раза АЛРУД» — тот же класс)."""
    deal = {"law": {"adv": [["Юридический консультант", "АЛРУД", ""]]},
            "eco": {"finadv": "Aspring Capital (инвестиционный банк) — консультант продавца; "
                              "ООО «АЛРУД» — уже назван"}}
    assert format_post.advisers(deal) == ["АЛРУД", "Aspring Capital (инвестиционный банк)"]


def test_update_notifies_only_when_a_fact_is_added(base):
    """Добавился факт — уведомляем; переформулировали — правим молча."""
    deal = next(d for d in base["deals"] if format_post.has(d.get("sum")))
    without = json.loads(json.dumps(deal))
    without["sum"] = "—"
    added = format_post.changes(without, deal)
    assert added and format_post.should_notify(added)

    reworded = json.loads(json.dumps(deal))
    reworded["sum"] = str(deal["sum"]) + " (по оценке)"
    tweak = format_post.changes(deal, reworded)
    assert tweak and not format_post.should_notify(tweak)


# ---------- реестр источников ----------

def test_sources_registry_is_honest():
    """Непроверенная лента не может быть помечена проверенной.

    В среде разработки исходящий доступ к новостным сайтам закрыт политикой
    прокси, поэтому адреса лент в реестре — предположения. Пометку `feed_checked`
    ставит только `fetch.py --verify` там, где сеть есть.
    """
    reg = json.loads((ROOT / "pipeline" / "ingest" / "sources.json").read_text(encoding="utf-8"))
    sources = reg["sources"]
    assert len(sources) >= 100, "реестр подозрительно мал"
    for s in sources:
        assert s["id"] and s["name"] and s["kind"] in ("rss", "html", "html_mergers", "telegram")
        if s.get("feed_checked"):
            assert s.get("last_check"), f"{s['id']}: помечен проверенным без даты проверки"
    assert any(s["kind"] == "telegram" for s in sources)
    assert all(not s["enabled"] or s.get("feed") for s in sources), \
        "включен источник без адреса ленты — забор молча ничего не даст"


# ---------- черновик карточки ----------

def test_draft_sum_is_written_our_way():
    """Валюта — значком: «12 млрд рублей» -> «12 млрд ₽» (соглашение базы)."""
    import draft
    assert draft.guess_sum("Куплено за 12 млрд рублей") == "12 млрд ₽"
    assert draft.guess_sum("Сделка на $230 млн") == "$230 млн"
    assert draft.guess_sum("Компания подвела итоги года") is None


def test_draft_never_invents_a_party():
    """Имя стороны обязано стоять в заголовке дословно."""
    import draft
    title = "«Лента» купила сеть магазинов «Монетка» у структуры Сбербанка"
    buyer, asset, seller, _ = draft.guess_parties(title)
    for value in (buyer, asset, seller):
        if value:
            core = value.strip('«»" ').split()[0]
            assert core in title, f"{core!r} нет в заголовке"


def test_draft_keeps_silent_when_there_is_no_seller():
    """Нет продавца в заголовке — поле остается пустым, а не додумывается."""
    import draft
    _, _, seller, _ = draft.guess_parties("«Лента» купила сеть магазинов «Монетка»")
    assert seller is None


def test_draft_records_the_first_deal_stage():
    """Первая новость создает не только статус, но и начало маршрута сделки."""
    import draft
    item = {"title": "Компания ведет переговоры о покупке актива",
            "summary": "Стороны обсуждают условия.", "date": "2026-07-29",
            "url": "https://example.invalid/talks", "source_name": "Источник"}
    card = draft.build(item, {})
    assert card["status"] == "Обсуждается"
    assert card["events"] and card["events"][0]["kind"] == "negotiations"


def test_draft_build_surfaces_buyer_hint_without_writing_buyer_name():
    """П1-10 (25 августа): датив-хвост стороны («структурам Алексея Репика»)
    режется от предмета, но НЕ пишется в buyer_name — падеж дательный, писать
    его фактом нельзя. Черновик несет его отдельным полем `buyer_hint`,
    только когда buyer_name не заполнен: подсказка для чтения, не значение."""
    import draft
    item = {"title": "Сбер продал 45% доли в Еаптеке структурам Алексея Репика",
            "date": "2026-08-25", "url": "https://example.invalid/eapteka",
            "source_name": "Источник"}
    card = draft.build(item, {})
    assert card["buyer_name"] is None
    assert card["asset"] == "45% доли в Еаптеке"
    assert card["buyer_hint"] == "Алексея Репика"

    # Квотированное имя (не склоняется на письме) идет прямо в buyer_name —
    # никакой подсказки не остается, писать нечего.
    item2 = {"title": "Highland Gold продала 24,9% доли в месторождении «Клен» "
                      "фондам «Восхождения»",
             "date": "2026-08-25", "url": "https://example.invalid/klen",
             "source_name": "Источник"}
    card2 = draft.build(item2, {})
    assert card2["buyer_name"] == "«Восхождения»"
    assert "buyer_hint" not in card2


def test_draft_event_note_does_not_cut_a_word_in_half():
    """`events[].note` резался ровно на 260-м знаке — 31 из 79 note по базе

    обрывались в этом диапазоне буквально на полуслове (пример: карточка
    ALMI Partner, «…«Башк»), и обрыв ничем не был помечен. `truncate_note()`
    режет по границе слова и ставит «…», чтобы читатель видел обрыв, а не
    принимал его за короткий, но полный текст.
    """
    import draft
    prefix = "A" * 255
    text = prefix + " Башкортостана далее еще текст сверх лимита длиной"
    assert text[:260].rstrip(" ,;:-—").endswith("Башк"), "тест сам не бьет по границе слова"
    result = draft.truncate_note(text)
    assert result.endswith("…")
    assert not result.rstrip("…").endswith("Башк"), "слово все еще режется пополам"
    short = "Короткий текст без обрыва."
    assert draft.truncate_note(short) == short


def test_draft_error_rate_stays_low(base):
    """Разбор ошибается реже, чем молчит: замер на 1333 выверенных карточках.

    Пороги — сторож от ухудшения: на прогоне 47 ошибка составила 3% у продавца
    и 10% у покупателя. Если правило станет смелее и начнет врать, тест упадет.

    ЗАМЕР СРАВНИВАЕТ ТО, ЧТО СРАВНИМО (урок CLAUDE.md). Строгий substring-
    компаратор не различал «Романа Абрамовича» и «Роман Абрамов, Александр
    Абрамов и партнеры» как совпадение — оба верно называют продавца, просто
    один в косвенном падеже, а другой в перечислении. По мере роста базы
    дочитанных карточек (кампания G9) такие пары стали попадаться чаще, и
    ошибка перевалила за порог не потому, что `guess_parties()` стал хуже
    угадывать, а потому что линейка перестала их различать. Используем ту же
    словную проверку на падеж, что уже проверена в review.py
    (`_same_word` — общее начало ≥3 знаков и ≥60% длины короткого слова):
    каждое слово короткой фразы обязано найтись похожим словом в длинной.
    Замер после правки — 10 расхождений на 326 (3,1%), совпадает с
    исторической цифрой прогона 47; из них видно, что осталось —
    транслитерация (ИСТ/ICT Holding, Softline/«Софтлайн»), аббревиатуры без
    расшифровки (СГК, JSS) и по-настоящему кривые извлечения («ВТБ под
    Домодедовым» вместо «Группа ВТБ») — то есть остаток объясним, а не
    натянут заменой линейки под удобный результат.
    """
    import draft
    import review
    comps = base["companies"]
    wrong = {"buyer": 0, "seller": 0}
    said = {"buyer": 0, "seller": 0}

    def words(s):
        return [w for w in re.split(r"[^\wЀ-ӿ]+", str(s or ""), flags=re.I) if len(w) > 1]

    def same(a, b):
        wa, wb = words(a), words(b)
        if not wa or not wb:
            return False
        short, long_ = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
        return all(any(review._same_word(sw, lw) for lw in long_) for sw in short)

    for deal in base["deals"]:
        buyer, _, seller, _ = draft.guess_parties(str(deal.get("title") or ""))
        truth_b = (comps.get(deal.get("buyer")) or {}).get("name") or deal.get("buyer_name")
        truth_s = (comps.get(deal.get("seller_id")) or {}).get("name") or deal.get("seller")
        if buyer and truth_b:
            said["buyer"] += 1
            wrong["buyer"] += not same(buyer, truth_b)
        if seller and truth_s:
            said["seller"] += 1
            wrong["seller"] += not same(seller, truth_s)
    assert wrong["seller"] / max(said["seller"], 1) < 0.10, "продавец стал врать чаще"
    assert wrong["buyer"] / max(said["buyer"], 1) < 0.25, "покупатель стал врать чаще"


# ---------- ворота в базу ----------

def test_promote_refuses_a_duplicate(base):
    """Сделка, которая уже есть в базе, второй карточкой не становится."""
    import promote
    deal = next(d for d in base["deals"]
                if d.get("src") and len(d["src"][0]) > 1 and str(d["src"][0][1]).startswith("http")
                and d.get("ind"))
    draft = {"title": deal["title"], "date": deal["date"], "ind": deal["ind"],
             "src": [["источник", deal["src"][0][1]]]}
    bad, hold = promote.check(draft, base, matcher.index_base(base["deals"]), promote.industries())
    assert any("уже есть в базе" in r for r in bad), bad


def test_promote_refuses_word_currency_and_placeholder_seller(base):
    """Сумма словом и «продавец не раскрыт» — нарушения соглашений базы."""
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": "Компания «Тест-Альфа» купила завод «Тест-Бета»",
             "date": "2026-07-28", "ind": sorted(inds)[0],
             "src": [["источник", "https://example.invalid/x"]],
             "sum": "12 млрд рублей", "seller": "не раскрыт"}
    bad, _ = promote.check(draft, base, idx, inds)
    assert any("валюта словом" in r for r in bad)
    assert any("заглушка" in r for r in bad)


def test_promote_refuses_open_auction_lot(base):
    """Лот на торгах без результата в базу и в консоль не идет (владелец,
    21 ноября 2026); проданный на торгах — обычная сделка."""
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": "Росимущество выставило на торги завод «Тест-Бета»",
             "date": "2026-07-28", "ind": sorted(inds)[0], "type": "Продажа с торгов",
             "status": "Обсуждается", "asset": "завод «Тест-Бета»", "seller": "Росимущество",
             "src": [["источник", "https://example.invalid/x"]]}
    bad, _ = promote.check(draft, base, idx, inds)
    assert any("лот на торгах" in r for r in bad)
    draft["status"] = "Не состоялась"
    assert any("лот на торгах" in r for r in promote.check(draft, base, idx, inds)[0])
    draft["status"] = "Закрыта"
    assert not any("лот на торгах" in r for r in promote.check(draft, base, idx, inds)[0])


def test_enrich_never_overwrites_a_filled_field(base):
    """Новость называет другую сумму — это расхождение, а не правка.

    Замер на 1333 карточках: 933 подтверждения против 114 расхождений. Если бы
    правило переписывало, каждое девятое выверенное значение заменилось бы
    догадкой — ровно то, что двадцать прогонов исправляли.
    """
    import enrich
    deal = next(d for d in base["deals"] if format_post.has(d.get("sum")))
    item = {"title": "Стороны раскрыли сумму сделки — 999 млрд рублей",
            "url": "https://example.invalid/enrich-1", "source_id": "web:kommersant.ru"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    kinds = {field: kind for field, _v, kind, _w in props}
    assert kinds.get("sum") == "расхождение", props
    assert deal["sum"] != "999 млрд ₽"


def test_enrich_fills_the_sum_in_both_lenses(base):
    """Сумма — одно и то же число в «Обзоре» (`sum`) и «Экономисте»
    (`eco.sum`), но это два разных ключа словаря. 28 сентября 2026
    `apply_props` дописал сумму карточке «Лента»/«Мария-Ра» только в
    `sum`, оставив `eco.sum` пустым («—») — «Обзор» показывал 60 млрд ₽,
    «Экономист» молчал (test_audit_queue.py:
    test_the_sum_on_the_overview_is_the_sum_in_the_economist)."""
    import enrich
    deal = {"id": "sum-test", "title": "Тестовая сделка", "date": "2026-07-01",
            "status": "Обсуждается", "src": [], "eco": {"sum": "—"}}
    props = [("sum", "60 млрд ₽", "добавить", "в карточке поле пусто")]
    enrich.apply_props(deal, props)
    assert deal["sum"] == "60 млрд ₽"
    assert deal["eco"]["sum"] == "60 млрд ₽"


def test_enrich_writes_only_a_sum_its_own_sentence_supports(base):
    """«Туту»/«Ракета», 18 ноября 2026: из «может вложить 500–600 млн руб.» в карточку ушло
    «600 млн ₽» фактом, с цитатой без числа. Владелец: «когда ты что-то пишешь в карту, ты
    должен сам перепроверить». Сумма берется только вместе с предложением, которое ее
    подтверждает: вилка остается вилкой, оценка получает «(по оценке)»."""
    import enrich
    import fact_edit_guard
    assert enrich.checked_sum("«Туту» может вложить 500–600 млн руб. в покупку «Ракеты».")[0] == "500–600 млн ₽ (по оценке)"
    assert enrich.checked_sum("Компания купила завод за 2,5 млрд руб.")[0] == "2,5 млрд ₽"
    assert enrich.checked_sum("Выручка завода — 3 млрд руб.") is None
    deal = {"id": "t-und", "title": "«Туту» покупает «Ракету»", "date": "2026-11-18", "status": "Согласование получено",
            "src": [], "sum": "Не раскрыта", "eco": {"sum": "Не раскрыта"}, "reviewed": "2026-11-18"}
    item = {"title": "«Туту» может вложить 500–600 млн руб. в покупку «Ракеты»", "summary": "", "url": "https://example.invalid/t1"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    assert ("sum", "500–600 млн ₽ (по оценке)", "добавить") in [(f, v, k) for f, v, k, _ in props]
    # защита: цитата без числа сумму не подтверждает, цитата с числом — подтверждает
    assert fact_edit_guard.quote_problem("sum", "600 млн ₽", "ФАС согласовала сделку по присоединению к «Туту».")
    assert fact_edit_guard.quote_problem("sum", "600 млн ₽", "может вложить 500–600 млн руб.")   # оценка без пометки
    assert not fact_edit_guard.quote_problem("sum", "500–600 млн ₽ (по оценке)", "может вложить 500–600 млн руб.")


def test_enrich_only_moves_status_forward(base):
    """«Обсуждается» -> «Закрыта» можно, обратно — нет.

    Замер: правило ни разу не назвало закрытой сделку, которая в базе не
    закрыта (0 раз из 256), а все расхождения статуса — обратного вида.
    """
    import enrich
    news_closed = {"title": "Стороны завершили сделку", "url": "https://example.invalid/e2"}
    news_intent = {"title": "Компания планирует продать актив", "url": "https://example.invalid/e3"}

    talking = next(d for d in base["deals"] if d.get("status") == "Обсуждается")
    props = enrich.proposals(talking, news_closed, {}, base["companies"])
    assert ("status", "Закрыта", "обновить") in [(f, v, k) for f, v, k, _ in props]

    closed = next(d for d in base["deals"] if d.get("status") == "Закрыта")
    props = enrich.proposals(closed, news_intent, {}, base["companies"])
    assert not [p for p in props if p[0] == "status"], "статус поехал назад"


def test_enrich_does_not_bring_back_a_status_that_was_rolled_back(base):
    """24 сентября 2026 «Лента»/«Мария-Ра» трижды за утро получила
    «Закрыта» по заголовку «„Лента“ купила…»: статья каждый час
    возвращалась в ленту, откат не оставлял памяти, и enrich снова двигал
    статус вперед. Снятый статус записывается в `retracted` — тогда та же
    догадка идет на решение чтением («расхождение»), а заголовок и этап
    «закрыта» вместе с ней не переписываются."""
    import enrich
    deal = {"id": "retract-test", "title": "«Альфа» покупает «Бету»", "date": "2026-09-23",
            "status": "Обсуждается", "src": [], "events": [],
            "retracted": {"status": ["Закрыта"]}}
    item = {"title": "«Альфа» купила «Бету»", "summary": "Сделка закрыта.",
            "date": "2026-09-24", "url": "https://example.invalid/closed"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    kinds = {(p[0], p[2]) for p in props}
    assert ("status", "расхождение") in kinds, props
    assert ("status", "обновить") not in kinds
    assert not [p for p in props if p[0] == "title"], "заголовок переписан вслед за снятым статусом"
    assert not [p for p in props if p[0] == "event" and p[2] == "добавить"], "этап «закрыта» вернулся"
    # без памяти о снятии поведение прежнее
    fresh = dict(deal, retracted={})
    assert ("status", "Закрыта", "обновить") in [(f, v, k) for f, v, k, _ in
                                                 enrich.proposals(fresh, item, {}, base["companies"])]


def test_enrich_adds_a_new_stage_to_the_same_card(base):
    """Новость о закрытии дополняет маршрут, а повтор не создает второй этап."""
    import enrich
    deal = {"id": "stage-test", "title": "Тестовая сделка", "date": "2026-07-01",
            "status": "Обсуждается", "src": [], "events": [
                {"kind": "negotiations", "date": "2026-07-01", "title": "Переговоры"}
            ]}
    item = {"title": "Стороны завершили сделку", "summary": "Сделка закрыта.",
            "date": "2026-07-29", "url": "https://example.invalid/closed"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    assert any(p[0] == "event" and p[1]["kind"] == "closed" for p in props)
    enrich.apply_props(deal, props)
    assert deal["status"] == "Закрыта" and len(deal["events"]) == 2
    again = enrich.proposals(deal, item, {}, base["companies"])
    assert not [p for p in again if p[0] == "event"], "этап закрытия задублировался"


def test_enrich_stage_source_is_an_edition_name_not_a_feed_id(base):
    """`events[].source` подписывается именем издания, а не internal-id
    ленты. 2 сентября 2026 `enrich.py` дважды подряд дописал в живые
    карточки (Шереметьево, ФГК/«Трансфин-М») этап с подписью
    `web:kommersant.ru`/`web:rbc.ru» вместо «Коммерсантъ»/«РБК» —
    `promote.py`'s `to_card()` резолвит это для НОВЫХ карточек через
    `source_names.edition_label()`, но обогащение уже существующих
    карточек шло в обход этого шага. Та же болезнь, что уже чинилась для
    `events[].source` раньше (см. CLAUDE.md), только для другого пути
    записи — обогащения, а не создания карточки."""
    import enrich
    deal = {"id": "stage-label-test", "title": "Тестовая сделка",
            "date": "2026-07-01", "status": "Обсуждается", "src": [], "events": []}
    item = {"title": "Стороны подписали документы", "summary": "Сделка закрыта.",
            "date": "2026-09-02", "url": "https://www.kommersant.ru/doc/1",
            "source_id": "web:kommersant.ru"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    event = next(p[1] for p in props if p[0] == "event")
    assert event["source"][0] == "Коммерсантъ", (
        "источник этапа должен называть издание, а не internal-id ленты: %r" % event["source"])


def test_enrich_updates_title_from_the_new_stage_source(base):
    import enrich
    deal = {"id": "title-stage", "title": "«Альфа» покупает «Бету»",
            "date": "2026-01-01", "status": "Обсуждается", "src": [], "events": []}
    item = {"title": "«Альфа» получила согласие на покупку «Беты»",
            "summary": "Регулятор одобрил сделку.", "date": "2026-07-29",
            "url": "https://example.invalid/approval"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    assert any(p[0] == "title" and p[1] == item["title"] for p in props)


def test_enrich_title_update_normalizes_straight_quotes(base):
    """Тот же баг четвертый раз, только на другом пути записи. `draft.build()`
    красит прямые кавычки в « » для НОВЫХ карточек еще с 16 августа, но
    обновление заголовка при смене стадии на СУЩЕСТВУЮЩЕЙ карточке брало
    `item['title']` дословно, без нормализации — найдено на g70c0a9ff
    (3 сентября 2026): «НМГ купила контрольный пакет ИД "Комсомольская
    правда"» ушло в базу с прямыми кавычками из RSS-ленты Интерфакса."""
    import enrich
    deal = {"id": "title-stage-quotes",
            "title": "НМГ приобретает контрольную долю издательского дома «Комсомольская правда»",
            "date": "2026-09-03", "status": "Обсуждается", "src": [], "events": []}
    item = {"title": 'НМГ купила контрольный пакет ИД "Комсомольская правда"',
            "summary": "Сделка закрыта.", "date": "2026-09-03",
            "url": "https://example.invalid/closed"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    title_prop = next(p for p in props if p[0] == "title")
    assert '"' not in title_prop[1]
    assert title_prop[1] == 'НМГ купила контрольный пакет ИД «Комсомольская правда»'


def test_enrich_accepts_extended_stage_headline():
    """Префикс регулятора не должен мешать обновить старый заголовок."""
    import enrich
    old = "«Альфа» покупает «Бету»"
    new = "ФАС одобрила сделку: «Альфа» покупает «Бету»"
    assert enrich.informative_title_update(old, new)


def test_promote_holds_closed_title_in_present_tense(base):
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": "«Тест-Альфа» покупает «Тест-Бету»",
             "date": "2026-07-28", "ind": sorted(inds)[0], "status": "Закрыта",
             "src": [["источник", "https://example.invalid/closed-present"]]}
    bad, hold = promote.check(draft, base, idx, inds)
    assert not any("заголовок" in reason for reason in bad)
    assert any("настоящим временем" in reason for reason in hold)


def test_promote_holds_a_headline_that_was_cut_out_of_a_news_lead(base):
    """Обрубок новости — сырье, а не карточка.

    21 сентября 2026 владелец увидел в консоли 🗂 «карточку», у которой
    заголовок был отрезан от телеграм-поста на полуслове («…В периметр сделки
    вошли»), предмет обрублен посреди слова («…и систем автом»), — и рядом
    кнопка «Опубликовать». Его слова: «это не должно было как карточка
    показаться, а должно было показаться как сомнительное».

    Правило намеренно отделяет ОБРУБОК от длинного заголовка, а не длинное от
    короткого: в базе есть настоящий заголовок на 196 знаков, и он проходит,
    потому что кончается закрывающей кавычкой. Замер — в docstring promote.
    """
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    common = {"date": "2026-09-21", "ind": sorted(inds)[0],
              "src": [["Телеграм-канал", "https://example.invalid/cut-lead"]],
              "buyer_name": "«Тест-Альфа»"}

    cut = dict(common, title=("«Тест-Альфа» приобрела 51% доли в ГК «Тест-Бета», которая "
                              "специализируется на производстве складских роботов и систем "
                              "автоматизации. В периметр сделки вошли несколько компаний "
                              "группы, формирующих единый"), asset="«Тест-Бета»")
    _bad, hold = promote.check(cut, base, idx, inds)
    assert any("обрезан" in r for r in hold), hold

    # Длинный, но ДОПИСАННЫЙ заголовок — проходит: признак не длина.
    whole = dict(common, title=("«Тест-Альфа» купила цементные заводы и горные предприятия "
                                "(«Тест-цемент», «Тест-Бета-цемент», «Тест-Гамма-цемент») "
                                "вместе с сопутствующей инфраструктурой у банка «Тест-Траст»"),
                 asset="«Тест-Бета»")
    _bad2, hold2 = promote.check(whole, base, idx, inds)
    assert not any("обрезан" in r for r in hold2), hold2

    # Предмет ровно на границе нашей же резки и с разрезанным словом.
    asset_cut = dict(common, title="«Тест-Альфа» купила «Тест-Бету»",
                     asset=("доли в ГК «Тест-Бета», которая специализируется на производстве "
                            "складских роботов и систем автоматиз"))
    assert len(asset_cut["asset"]) == promote.ASSET_CUT_LEN
    _bad3, hold3 = promote.check(asset_cut, base, idx, inds)
    assert any("предмет" in r and "обрезан" in r for r in hold3), hold3


def test_directional_quotes_from_a_telegram_post_become_guillemets():
    """“Фотомеханика” — тот же дефект, что чинили трижды, в другом начертании."""
    import draft as drafter
    out = drafter.normalize_quotes('“Корпорация робототехники” купила “Фотомеханику”')
    assert out == '«Корпорация робототехники» купила «Фотомеханику»', out
    assert '“' not in out and '”' not in out


def test_enrich_adds_a_new_source_but_not_a_known_one(base):
    """Ссылка на источник — главный вклад обогащения, но дублей быть не должно."""
    import enrich
    deal = next(d for d in base["deals"]
                if d.get("src") and len(d["src"][0]) > 1 and str(d["src"][0][1]).startswith("http"))
    known = {"title": "Та же новость", "url": deal["src"][0][1]}
    assert not [p for p in enrich.proposals(deal, known, {}, base["companies"]) if p[0] == "src"]

    fresh = {"title": "Другое издание о той же сделке",
             "url": "https://example.invalid/another", "source_id": "web:rbc.ru"}
    assert [p for p in enrich.proposals(deal, fresh, {}, base["companies"]) if p[0] == "src"]

    # 9 ноября 2026: агрегатор, перенесенный в discovery_src после settle_sources(),
    # предлагался заново каждый час — proposals() сверял известные ссылки только с src
    import copy
    with_discovery = copy.deepcopy(deal)
    with_discovery.setdefault("discovery_src", []).append(
        ["Агрегатор", "https://example.invalid/aggregator"])
    discovered = {"title": "Та же новость с агрегатора",
                  "url": "https://example.invalid/aggregator"}
    assert not [p for p in enrich.proposals(with_discovery, discovered, {}, base["companies"])
                if p[0] == "src"]


def test_enrich_writes_only_on_a_strong_match():
    """Слабое совпадение в базу не пишет: в корзине «общие слова заголовка»
    33 совпадения из 541 ведут на ЧУЖУЮ карточку (6,1%), а в корзине с
    названием в кавычках — 4 из 568 (0,7%)."""
    import enrich
    assert enrich.is_strong("тот же адрес источника")
    assert enrich.is_strong("совпали название в кавычках и сумма")
    # 31 октября 2026: имя в кавычках сильно, только если оно редкое в базе;
    # частое («Газпром», ГАП «Ресурс») склеивало разные сделки одного игрока
    assert enrich.is_strong("общее редкое название в кавычках и общие слова: 2")
    assert not enrich.is_strong("общее название в кавычках и общие слова: 2")
    assert enrich.is_strong("совпал набор названий в кавычках на разных этапах")
    assert not enrich.is_strong("общие слова заголовка: 4")


def test_enrich_does_not_restore_a_retracted_value(base):
    """Поле пусто НЕ потому, что его никогда не проверяли, а потому, что
    значение сознательно СНЯЛИ (18 сентября 2026, g5599430f: «2,05 млрд ₽» —
    уставный капитал SPV, совпавший по величине с ценой в заголовке источника,
    а не цена сделки; та же статья вернулась в ленте назавтра и тихо вернула
    ту же ошибку дважды подряд, пока `retracted` не появился). Повторная
    догадка того же значения обязана уйти человеку («расхождение»), а не
    тихо записаться в базу заново."""
    import enrich
    deal = next(d for d in base["deals"] if not format_post.has(d.get("sum")))
    # Карточка без отметок чтения: у прочитанной «Не раскрыта» — решение читателя, и
    # любое число уходит в «расхождение» (test_enrich_does_not_fill_a_sum_the_reader_left_undisclosed).
    deal = dict(deal, retracted={"sum": ["2,05 млрд ₽"]}, reviewed=None, accepted=None)
    item = {"title": "Стороны подтвердили сумму сделки — 2,05 млрд рублей",
            "url": "https://example.invalid/enrich-retracted", "source_id": "web:kommersant.ru"}
    props = enrich.proposals(deal, item, {}, base["companies"])
    kinds = {field: kind for field, _v, kind, _w in props}
    assert kinds.get("sum") == "расхождение", props

    # Другое, не снятое значение того же поля пустой карточки все еще
    # дописывается как обычно — retracted не глушит поле целиком.
    item2 = {"title": "Стороны подтвердили сумму сделки — 900 млн рублей",
             "url": "https://example.invalid/enrich-retracted-2", "source_id": "web:kommersant.ru"}
    props2 = enrich.proposals(deal, item2, {}, base["companies"])
    kinds2 = {field: kind for field, _v, kind, _w in props2}
    assert kinds2.get("sum") == "добавить", props2


def test_post_notifies_when_the_deal_closes(base):
    """Закрытие сделки — событие, а не переформулировка: о нем уведомляем."""
    deal = next(d for d in base["deals"] if d.get("status") == "Закрыта")
    before = json.loads(json.dumps(deal))
    before["status"] = "Обсуждается"
    ch = format_post.changes(before, deal)
    assert "сделка закрыта" in ch and format_post.should_notify(ch)


def test_post_notifies_when_a_stage_is_added():
    before = {"events": [{"kind": "negotiations"}]}
    after = {"events": [{"kind": "negotiations"}, {"kind": "approval"}]}
    ch = format_post.changes(before, after)
    assert "добавлен этап сделки" in ch and format_post.should_notify(ch)


def test_unknown_industry_does_not_hold_the_card(base):
    """Неизвестная отрасль — не повод не пускать сделку на сайт.

    Проверка перевернута сознательно, и вот почему. Неделю «отрасль не
    определилась» было причиной задержки номер один (21 черновик из 41), и
    держалась она на ложной посылке: будто карточка без отрасли базе не
    годится. В `INDUSTRIES` есть значение «Не определена», интерфейс его
    показывает — просто до 5 августа им не была помечена ни одна карточка из
    1541. Отрасль дописывается позже (профилем компании, обогащением,
    человеком), а сделка, которой на сайте нет вовсе, не дописывается ничем.
    """
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": "Компания «Тест-Гамма» купила завод «Тест-Дельта»",
             "date": "2026-07-28", "ind": None,
             "buyer_name": "«Тест-Гамма»", "asset": "завод «Тест-Дельта»",
             "src": [["источник", "https://example.invalid/y"]]}
    bad, hold = promote.check(draft, base, idx, inds)
    assert not bad and not hold, (bad, hold)
    # …и в карточке отрасль подписана честно, а не выдумана.
    assert promote.to_card(draft, "gtest0001")["ind"] == "Не определена"
    assert "Не определена" in inds


def test_to_card_resolves_telegram_source_label_not_the_feed_id():
    """`tg:rusven` не должен доехать до экрана — как раньше не доезжал `web:`.

    Замечание владельца 6 августа починило `web:kommersant.ru` в `src`, но
    условие в `to_card()` было завязано на префикс `web:` — сырье «на решение»
    (кнопка «это сделка — в работу») приходит с префиксом `tg:` (внутренний
    тег ленты Telegram-канала), и то же условие его пропускало: карточка
    Wegosty/rusven 21 августа несла бы «tg:rusven» вместо «Телеграм-канал:
    Русский Венчур». Резолвить обязан сам факт, что ссылка http(s), а не то,
    каким тегом ее пометила лента.
    """
    import promote
    draft = {"title": "Компания «Тест-Ню» привлекла инвестиции",
             "date": "2026-08-13", "ind": "Искусственный интеллект",
             "asset": "«Тест-Ню»",
             "src": [["tg:rusven", "https://t.me/rusven/7666"]],
             "events": [{"kind": "closed", "date": "2026-08-13", "title": "…",
                         "note": "…", "source": ["tg:rusven", "https://t.me/rusven/7666"]}]}
    card = promote.to_card(draft, "gtest0002")
    assert card["src"][0][0] == "Телеграм-канал: Русский Венчур", card["src"]
    assert card["events"][0]["source"][0] == "Телеграм-канал: Русский Венчур"


def test_promote_holds_a_card_without_a_subject_or_a_party(base):
    """Предмет и хотя бы одна сторона обязательны — для ЛЮБОГО типа сделки.

    Требовать именно ПОКУПАТЕЛЯ нельзя: 431 карточка базы из 1541 (28%) его не
    называет вовсе, потому что его не назвал источник. А вот заголовок, из
    которого не видно ни что продают, ни кто участвует, — это не сделка.
    Проверка распространена на все типы: раньше ее обходило все, что разбор
    счел размещением, и «Shein выплатит инвесторам не менее $1,1 млрд перед
    IPO» проходило ворота насквозь.
    """
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    common = {"date": "2026-07-28", "ind": "ИТ и интернет",
              "src": [["источник", "https://example.invalid/z"]]}
    no_subject = dict(common, title="Тест-Эпсилон выплатит инвесторам перед IPO",
                      type="IPO", buyer_name="Тест-Эпсилон")
    bad, hold = promote.check(no_subject, base, idx, inds)
    assert not bad and any("предмет" in r for r in hold), (bad, hold)

    no_party = dict(common, title="Продается завод «Тест-Дзета»", type="M&A",
                    asset="завод «Тест-Дзета»")
    bad, hold = promote.check(no_party, base, idx, inds)
    assert not bad and any("сторона" in r for r in hold), (bad, hold)


def test_promote_holds_a_paraphrase_of_a_fresh_card(base):
    """Одна новость в двух изданиях не должна стать двумя карточками.

    `match.py` объявляет дубль по трем общим словам заголовка — порог выбран
    замером (два слова уводили на чужую карточку в 6,1% случаев) и снижать его
    там нельзя. Но «отказать» и «показать человеку» стоят разного: ««Тантор
    Лабс» купил права на СУБД «Персей»» и «Создатель российского Linux купил
    полсотни разработчиков суверенной СУБД «Персей»» — это одна сделка, и
    общего названия в кавычках за одну неделю тут достаточно.
    """
    import promote
    existing = {"id": "gtest-persei", "date": "2026-08-04",
                "title": "«Тантор Лабс» купил права на СУБД «Персей»",
                "ind": "ИТ и интернет", "type": "M&A", "status": "Закрыта",
                "src": [["источник", "https://example.invalid/persei"]]}
    idx = matcher.index_base(base["deals"] + [existing])
    df = promote.stem_frequency(idx)
    twin = {"title": "Создатель российского Linux купил полсотни разработчиков "
                     "суверенной СУБД «Персей»", "date": "2026-08-04"}
    found = promote.near_duplicate(twin, idx, df)
    assert found, "перефразировка свежей карточки прошла как новая сделка"
    # В базе уже есть настоящая карточка про «Персей» — правило находит ту или
    # другую, обе верны; важно, что найденная говорит о том же предмете.
    titles = {d["id"]: str(d.get("title") or "")
              for d in base["deals"] + [existing]}
    assert "Персей" in titles[found[0]]
    # Общие слова без единого РЕДКОГО дублем не считаются. Без этого условия
    # «Совладелец „Депо Три Вокзала" продал долю в разработчике» слипался с
    # «Владельцы ATI.SU купили разработчика» по словам «владел» и «разраб»,
    # которые стоят в 25 и 34 заголовках базы и не значат ничего. Проверяем сам
    # механизм: если ни одно слово не редкое, правило обязано промолчать.
    other = {"title": "Владельцы платформы купили разработчика системы",
             "date": "2026-08-04"}
    all_frequent = {stem: 99 for row in idx for stem in row["stems"]}
    all_frequent.update({s: 99 for s in matcher.stems(other["title"])})
    assert promote.near_duplicate(other, idx, all_frequent) is None


def test_promote_lets_a_confident_card_through_and_holds_a_thin_one(base):
    """Тормоз E9 снят — но дверь не распахнута, а стала развилкой.

    Он был поставлен 28 июля верно: на первом реальном потоке из 11 карточек,
    которые классификатор пускал автоматически, сделкой была одна. Но за неделю
    он не пропустил НИ ОДНОЙ карточки, а очередь «на решение» падала в
    одноразовый контейнер рутины и исчезала вместе с ним.

    Теперь решает уверенность: карточка с покупателем, предметом и отраслью
    идет в базу, а карточка без сторон — человеку. Замер на потоке 4 августа:
    из 44 черновиков автоматически прошли 5, и все пять — настоящие сделки.
    """
    import promote
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    confident = {"title": "Компания «Тест-Эпсилон» купила завод «Тест-Дзета»",
                 "date": "2026-07-28", "ind": sorted(inds)[0], "type": "M&A",
                 "buyer_name": "Тест-Эпсилон", "asset": "завод «Тест-Дзета»",
                 "src": [["источник", "https://example.invalid/z"]]}
    bad, hold = promote.check(confident, base, idx, inds)
    assert not bad and not hold, f"уверенная карточка не прошла: {bad or hold}"
    assert set(promote.confidence(confident)) >= {"покупатель", "предмет", "отрасль"}

    thin = dict(confident); thin.pop("buyer_name"); thin.pop("asset")
    bad, hold = promote.check(thin, base, idx, inds)
    assert not bad, "карточка без сторон — не отказ, а вопрос человеку"
    assert hold, "карточка без покупателя и предмета обязана уйти на решение"


def test_match_links_stage_by_explicit_buyer_and_asset():
    """Разные формулировки новости не разрывают один жизненный цикл сделки."""
    companies = {
        "buyer-1": {"name": "Альфа Холдинг"},
        "target-1": {"name": "Бета Сервис"},
    }
    idx = matcher.index_base([{
        "id": "explicit-stage", "date": "2024-01-10",
        "title": "Владелец рассматривает продажу сервиса",
        "status": "Обсуждается", "src": [],
        "buyer": "buyer-1", "target": "target-1",
    }], companies)
    found, why = matcher.match({
        "title": "Регулятор согласовал приобретение актива",
        "date": "2026-02-20", "url": None,
        "buyer": "Альфа Холдинг", "asset": "Бета Сервис",
    }, idx)
    assert found == "explicit-stage"
    assert "покупатель и предмет" in why


def test_match_respects_reviewed_separate_transaction():
    """Редакторская отметка запрещает склейку отдельного транша с этапом."""
    companies = {
        "buyer-1": {"name": "Альфа Холдинг"},
        "target-1": {"name": "Бета Сервис"},
    }
    idx = matcher.index_base([{
        "id": "separate-tranche", "date": "2025-01-10",
        "title": "Первый отдельный транш",
        "status": "Обсуждается", "src": [],
        "buyer": "buyer-1", "target": "target-1",
        "separate_transaction_reviewed": True,
    }], companies)
    found, _ = matcher.match({
        "title": "Регулятор согласовал отдельную транзакцию",
        "date": "2025-02-20", "url": None,
        "buyer": "Альфа Холдинг", "asset": "Бета Сервис",
    }, idx)
    assert found is None


# ---------- кто сопровождал сделку ----------

import advisors  # noqa: E402


def test_advisor_is_taken_from_the_start_of_the_announcement():
    """Объявление о сопровождении — пресс-релиз: имя фирмы стоит первым, за ним
    глагол действия по сделке. Замер на 2544 постах @LawFirms: 65 срабатываний,
    ложных среди проверенных нет."""
    firms, role, _ = advisors.lead_advisor(
        'White Square консультировала Nordgold в связи с приобретением актива на Чукотке.')
    assert firms == ['White Square'] and role.startswith('Юридический консультант')


def test_advisor_rule_ignores_job_titles_and_rankings():
    """Первая версия правила искала «консультант»/«советник» где угодно в тексте
    и дала 11 срабатываний на 133 живых постах, из которых верных НОЛЬ: в
    юридических каналах «советник» — должность сотрудника, а «консультант» —
    слово из рейтинга. Эти три строки — те самые ложные срабатывания."""
    assert advisors.lead_advisor('советник LEVEL Legal Services провела мастер-класс по арбитражу') is None
    assert advisors.lead_advisor('ALUMNI Partners вошла в топ-5 юридических консультантов рейтинга') is None
    assert advisors.lead_advisor('Присутствовать на этом событии удалось советнику ККМП Алексею Чернышеву') is None


def test_advisor_rule_needs_a_role_next_to_vystupil():
    """«Прокуратура выступила ПРОТИВ выселения певицы» — не объявление о
    сопровождении. Глагол «выступил» засчитывается только с ролью рядом."""
    assert advisors.lead_advisor('Прокуратура выступила против принудительного выселения певицы.') is None
    assert advisors.lead_advisor('NSP выступила юридическим консультантом покупателя.') is not None


def test_advisor_name_keeps_commas_inside_a_quoted_firm():
    """«Меллинг, Войтишкин и Партнеры» — одна фирма, а Freshfields, Latham &
    Watkins и Hengeler Mueller — три. Различает их кавычка, а не запятая."""
    one, _, _ = advisors.lead_advisor(
        '«Меллинг, Войтишкин и Партнеры» сообщает: ее команда представляла интересы группы.')
    assert one == ['Меллинг, Войтишкин и Партнеры']
    many, _, _ = advisors.lead_advisor(
        'Freshfields, Latham & Watkins и Hengeler Mueller сопровождали IPO.')
    assert many == ['Freshfields', 'Latham & Watkins', 'Hengeler Mueller']
    # Родовое слово снаружи собственных кавычек имени — тоже одна фирма.
    nested, _, _ = advisors.lead_advisor(
        'АБ «Андрей Городисский и Партнеры» выступили юридическим консультантом сделки.')
    assert nested == ['Андрей Городисский и Партнеры']


def test_advisor_rule_survives_the_latin_homoglyph():
    """В самом канале встречается ЛАТИНСКАЯ «c» вместо кириллической
    («Nextons cообщает…»): шаблон с одной кириллицей молча не сработал бы."""
    firms, _, _ = advisors.lead_advisor('Nextons cообщает о сопровождении сделки.')
    assert firms == ['Nextons']


def test_advisor_rule_knows_more_than_one_way_to_say_the_same_thing():
    """Список формулировок был собран по одной партии постов — и оказался
    списком ТЕХ формулировок, а не всех.

    «Обеспечила сопровождение», «осуществила сопровождение» и «сообщает о
    консультировании» значат ровно то же, что «сопровождала», но правило их не
    знало и молча пропускало объявления. Замер по архиву канала: срабатываний
    было 115, стало 128, и все 13 добавившихся — настоящие объявления фирм
    (Orion/ВТБ, Better Chance/«Инкаб Холдинг», VERBA LEGAL/RWB, АЛРУД/«Пункт Е»,
    Nextons/SPO «Эталон», BIRCH/«ВИМ Инвестиции», White Square/Softline и др.),
    ни одного ложного и ни одного потерянного.
    """
    for text in (
        'Команда Orion сообщает о консультировании банка ВТБ в связи со сделкой.',
        'Better Chance обеспечила полное юридическое сопровождение размещения акций.',
        'Nextons осуществила комплексное юридическое сопровождение SPO «Эталон Груп».',
    ):
        assert advisors.lead_advisor(text), 'правило не увидело объявление: %s' % text[:48]
    # Границу не размываем: те же глаголы без сделки и без роли не проходят.
    assert advisors.lead_advisor('White Square приглашает вас на вебинар про IPO.') is None
    assert advisors.lead_advisor('BIRCH сообщает о присоединении Ивана Фрышкина партнером.') is None


def test_advisor_name_drops_every_generic_prefix_not_just_one():
    """Родовых слов бывает два подряд, а `sub` с якорем `^` снимает одно.

    «Команда практики рынков капитала White Square» превращалась в «практики
    рынков капитала White Square» — и такой «консультант» попадал бы на экран.
    Заодно проверяется ленивый квантификатор: жадный съедал «рынков капитала
    Better» целиком (за ним тоже заглавная) и оставлял имя «Chance».
    """
    assert advisors.lead_advisor(
        'Команда практики рынков капитала White Square выступила юридическим консультантом SPO.'
    )[0] == ['White Square']
    assert advisors.lead_advisor(
        'Практика рынков капитала Better Chance обеспечила сопровождение размещения акций.'
    )[0] == ['Better Chance']
    # Имя фирмы, начинающееся с родового слова в кавычках, резать нельзя.
    assert advisors.lead_advisor(
        'АБ «Андрей Городисский и Партнеры» выступили юридическим консультантом сделки.'
    )[0] == ['Андрей Городисский и Партнеры']


def test_advisor_side_is_set_only_when_one_party_is_named():
    """Сторона — факт из текста, а не догадка: названы обе — роль остается общей."""
    assert advisors.lead_advisor('NSP сопровождало продавца в сделке.')[1] == 'Юридический консультант продавца'
    assert advisors.lead_advisor('NSP сопровождало покупателя и продавца в сделке.')[1] == 'Юридический консультант'


# ---------- отправка в Telegram ----------

import send_telegram  # noqa: E402
import seed_telegram_posts_backlog  # noqa: E402
import telegram_endpoint  # noqa: E402


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


class _FakeClient:
    """Подставной httpx-клиент: запоминает вызовы, ничего не шлет по сети."""
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def post(self, url, json):
        self.calls.append((url, json))
        return _FakeResponse(self.replies.pop(0))


def test_api_root_is_telegram_directly_when_relay_is_not_configured(monkeypatch):
    monkeypatch.delenv("TELEGRAM_API_BASE", raising=False)
    assert telegram_endpoint.api_root() == "https://api.telegram.org"
    assert telegram_endpoint.method_url("TOKEN", "sendMessage") == \
        "https://api.telegram.org/botTOKEN/sendMessage"


def test_api_root_uses_relay_when_configured(monkeypatch):
    """Прямая связь Timeweb (РФ) -> api.telegram.org дает ~32% отказов
    (замер соседнего проекта «Автопост», 19 июля 2026) — релей на Cloudflare
    Workers убирает причину на уровне сети. Путь /bot<токен>/<метод> воркер
    пробрасывает как есть, поэтому один воркер обслуживает любого бота."""
    monkeypatch.setenv("TELEGRAM_API_BASE", "https://relay.workers.dev")
    assert telegram_endpoint.method_url("TOKEN", "sendMessage") == \
        "https://relay.workers.dev/botTOKEN/sendMessage"


def test_api_root_survives_relay_address_without_scheme(monkeypatch):
    """Значение без «https://» дает UnsupportedProtocol мгновенно, без единой
    попытки сети, — такую ошибку легко принять за сетевую и искать причину не
    там (ровно это и произошло в «Автопосте» 19 июля 2026). Схему дописываем
    сами, а не надеемся, что ее не забудут в панели хостинга."""
    monkeypatch.setenv("TELEGRAM_API_BASE", "relay.workers.dev")
    assert telegram_endpoint.method_url("TOKEN", "sendMessage") == \
        "https://relay.workers.dev/botTOKEN/sendMessage"


def test_api_root_ignores_trailing_slash(monkeypatch):
    monkeypatch.setenv("TELEGRAM_API_BASE", "https://relay.workers.dev/")
    assert telegram_endpoint.method_url("TOKEN", "sendMessage") == \
        "https://relay.workers.dev/botTOKEN/sendMessage"


def test_send_telegram_actually_calls_the_relay(monkeypatch):
    """Мало иметь верный адрес — отправка обязана им пользоваться. Раньше
    адрес был захардкожен в константе модуля, и подмена переменной окружения
    на него бы не повлияла."""
    monkeypatch.setenv("TELEGRAM_API_BASE", "https://relay.workers.dev")
    client = _FakeClient([{"ok": True, "result": {"message_id": 1}}])
    send_telegram.post_message(client, "TOKEN", "@channel", "текст")
    url, _payload = client.calls[0]
    assert url.startswith("https://relay.workers.dev/"), url


def test_sendable_requires_at_least_one_real_fact():
    assert send_telegram.sendable({"sum": "12 млрд ₽"})
    assert send_telegram.sendable({"seller": "«Продавец»"})
    assert send_telegram.sendable({"target": "«Актив»"})
    assert not send_telegram.sendable({"sum": "Не раскрыта", "title": "Пустая карточка"})


def test_post_message_returns_new_message_id():
    client = _FakeClient([{"ok": True, "result": {"message_id": 555}}])
    mid = send_telegram.post_message(client, "TOKEN", "@channel", "текст поста")
    assert mid == 555
    url, payload = client.calls[0]
    assert url.endswith("/bottoken/sendMessage".replace("token", "TOKEN")) or "sendMessage" in url
    assert payload["chat_id"] == "@channel" and payload["text"] == "текст поста"
    assert payload["parse_mode"] == "HTML"


def test_post_message_raises_on_api_error():
    client = _FakeClient([{"ok": False, "description": "chat not found"}])
    with pytest.raises(send_telegram.TelegramError):
        send_telegram.post_message(client, "TOKEN", "@channel", "текст")


def test_edit_message_tolerates_not_modified():
    """Telegram считает правкой даже пробел — повторная отправка того же текста
    не должна валить весь прогон рутины притока."""
    client = _FakeClient([{"ok": False, "description": "Bad Request: message is not modified"}])
    send_telegram.edit_message(client, "TOKEN", "@channel", 555, "тот же текст")  # не бросает


def test_edit_message_raises_on_real_error():
    client = _FakeClient([{"ok": False, "description": "message to edit not found"}])
    with pytest.raises(send_telegram.TelegramError):
        send_telegram.edit_message(client, "TOKEN", "@channel", 555, "текст")


def test_is_message_gone_distinguishes_deleted_posts_from_other_errors():
    """П4-10: «пост удален из канала человеком» — не то же самое, что сбой
    сети/токена. Проверено на реальном тексте ошибки (g01e3fd26, 25 августа)."""
    assert send_telegram.is_message_gone("editMessageText: Bad Request: message to edit not found")
    assert send_telegram.is_message_gone("sendMessage: Bad Request: chat not found")
    assert not send_telegram.is_message_gone("editMessageText: Bad Request: message is not modified")
    assert not send_telegram.is_message_gone("sendMessage: Forbidden: bot was blocked by the user")
    assert not send_telegram.is_message_gone(None)


def test_parse_skip_ids_reads_until_next_flag():
    """П3-10: id'ы после --skip до следующего --флага или конца строки —
    тот же легкий разбор, что уже используется для --now."""
    assert send_telegram.parse_skip_ids(["send_telegram.py", "--write"]) == frozenset()
    assert send_telegram.parse_skip_ids(["--write", "--skip", "gX1", "gX2"]) == {"gX1", "gX2"}
    assert send_telegram.parse_skip_ids(["--skip", "gX1", "--now"]) == {"gX1"}
    assert send_telegram.parse_skip_ids(["--skip"]) == frozenset()


def test_main_dry_run_with_a_real_token_prints_full_post_text(monkeypatch, tmp_path, capsys):
    """25 августа: владелец спросил, читаются ли посты перед публикацией.
    Оказалось, что рутина публикации (которая и есть модель-читатель) в
    сухом прогоне с настоящим токеном видела только счетчики — текст,
    который она собирается отправить, был physически не показан. Теперь
    полный текст печатается целиком, не обрезан до 400 знаков."""
    deal = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»",
            "buyer": "b1", "seller": "Иван Петрович Сидоров",
            "sum": "1 млрд ₽", "status": "Закрыта", "ind": "ИТ и интернет",
            "date": FRESH_DATE,
            "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01",
            # Предложение контекста обязано НАЗЫВАТЬ покупателя — иначе с 30
            # августа оно законно отсеется из строки «Покупатель» (правило
            # _mentions_party) и пост станет короче своей контрольной метки.
            # И быть короче DETAIL_PARTY_MAX (31 октября 2026): длинное
            # пояснение к стороне режется до первой части предложения.
            "eco": {"context": "«Ромашка» управляет офисными центрами, включая метку "
                                "КОНЕЦ-ТЕКСТА-ЗДЕСЬ.",
                    "rationale": "Сделка укрепляет позиции покупателя на рынке услуг для бизнеса."},
            "law": {"adv": [["ф1", "Иванов и партнеры"]]},
            "src": [["РБК", "https://example.com/article"]]}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {"b1": {"name": "«Ромашка»"}}
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    def boom():
        raise AssertionError("сухой прогон не должен вызывать _client()")
    monkeypatch.setattr(send_telegram, "_client", boom)

    send_telegram.main(write=False, ignore_pace=True)

    out = capsys.readouterr().out
    assert len(out) > 400, "вывод подозрительно короткий для проверки на обрезание"
    assert "КОНЕЦ-ТЕКСТА-ЗДЕСЬ" in out, "текст обрезан — то же самое, что раньше (было text[:400])"
    assert "<b>Источник:</b> " in out, "хвост поста (после 400-го знака) не попал в вывод"
    assert "--skip" in out, "нет инструкции, как задержать пост после чтения"


def test_main_write_skips_specified_ids_without_marking_them_sent(monkeypatch, tmp_path, capsys):
    """--skip задерживает конкретную карточку в ЭТОМ прогоне, но не
    помечает ее отправленной: следующий прогон должен увидеть ее снова."""
    deal_skip = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»",
                "sum": "1 млрд ₽", "date": FRESH_DATE, "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01"}
    deal_send = {"id": "gX2", "title": "«Лютик» купил «Ландыш»",
                "sum": "500 млн ₽", "date": FRESH_DATE, "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal_skip, deal_send]
    real_data["companies"] = {}
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    fake = _FakeClient([{"ok": True, "result": {"message_id": 2002}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)

    send_telegram.main(write=True, ignore_pace=True, skip_ids={"gX1"})

    out = capsys.readouterr().out
    assert "Пропущено по --skip (1): gX1" in out
    assert len(fake.calls) == 1, "только gX2 должен реально уйти в Telegram"

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert "gX1" not in written["telegram_posts"], "пропущенная карточка не помечается отправленной"
    assert written["telegram_posts"]["gX2"] == 2002


def test_main_without_token_never_touches_network_or_writes(monkeypatch, tmp_path, base):
    """Без токена/канала — план на экран, ни одного сетевого вызова, файл базы не тронут."""
    def boom():
        raise AssertionError("_client() не должен вызываться без токена")
    monkeypatch.setattr(send_telegram, "_client", boom)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHANNEL_ID", raising=False)
    before = send_telegram.DATA
    mtime_before = Path(before).stat().st_mtime
    send_telegram.main(write=True)  # write=True тоже не должен ничего слать без токена
    assert Path(before).stat().st_mtime == mtime_before


def test_main_caps_sends_per_run_and_paces_them(monkeypatch, tmp_path):
    """Без ограничения первый прогон с настоящим токеном разослал бы весь бэклог
    (у нас — больше тысячи карточек) одним залпом без пауз и уперся бы в лимит
    Telegram (~1 сообщение/сек на канал) — см. docstring send_telegram.py,
    «защита от первого запуска». За один прогон должно уходить не больше
    MAX_SENDS_PER_RUN сообщений, и между ними — пауза."""
    # Свой telegram_posts = {}, а не унаследованный от боевого файла: после
    # seed_telegram_posts_backlog.py в реальной базе почти все уже засеяно
    # как бэклог (см. ниже), и тест не должен зависеть от того, сколько
    # карточек сейчас реально «новые» — это отдельная, самостоятельная проверка.
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "MAX_SENDS_PER_RUN", 3)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    # Посты о недвижимости без адреса своего канала теперь ждут (13 ноября
    # 2026) — тест про лимит, поэтому у канала недвижимости есть адрес.
    monkeypatch.setenv("TELEGRAM_REALTY_CHANNEL_ID", "@realty")

    sleeps = []
    monkeypatch.setattr(send_telegram.time, "sleep", lambda s: sleeps.append(s))
    fake = _FakeClient([{"ok": True, "result": {"message_id": 1000 + i}} for i in range(3)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    # Финстрока (П7-9) — отдельная сеть (ФНС, не Telegram); тест про темп
    # отправки, а не про нее, поэтому отключаем явно, а не полагаемся на
    # отсутствие API_FNS_KEY в окружении, где запущен тест.
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    # Месячная сводка — отдельное сообщение того же прогона (2 сентября 2026),
    # и в начале месяца она добавила бы к трем постам четвертый вызов. Тест
    # про ЛИМИТ ПОСТОВ СДЕЛОК за прогон, поэтому сводку глушим явно, а не
    # надеемся, что тест запускают не первого числа.
    monkeypatch.setattr(send_telegram, "plan_digest",
                        lambda *a, **k: (None, None, "выключена в тесте", []))
    # ignore_pace: тест про ЛИМИТ за прогон, а не про дневное окно. Без него
    # он проходил бы только с 10 до 19 по Москве и падал бы по вечерам.
    send_telegram.main(write=True, ignore_pace=True)

    assert len(fake.calls) == 3, "за один прогон ушло больше сообщений, чем разрешает лимит"
    assert len(sleeps) == 2, "между тремя отправками должно быть ровно две паузы"

    # У остальных кандидатов (не первой свежести — вся боевая база, кроме
    # нескольких последних недель) прогон тем же заходом проставляет null —
    # это не отправка, а честное «не публикуем», и она не считается в лимит.
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    real_sends = [v for v in written["telegram_posts"].values() if v]
    sent_ids = {1000 + i for i in range(3)}
    realty_new = [v for v in (written.get("telegram_posts_realty") or {}).values() if v in sent_ids]
    assert len(real_sends) + len(realty_new) == 3


def test_main_skips_seeded_backlog_entries_without_new_facts(monkeypatch, tmp_path):
    """`telegram_posts[id] = null` — метка «эта карточка — бэклог, не
    публиковать при включении канала», а не забытая запись. Пока у нее нет
    настоящего нового факта в data/inbox/updates/, она молчит: ни новый пост,
    ни (тем более) правка несуществующего сообщения."""
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    seeded_deal = real_data["deals"][0]
    real_data["deals"] = [seeded_deal]  # только эта карточка — никаких других кандидатов на отправку
    real_data["telegram_posts"] = {seeded_deal["id"]: None}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    boom = _FakeClient([])  # ни один вызов не ожидается вообще

    def no_client():
        return boom
    monkeypatch.setattr(send_telegram, "_client", no_client)

    # ignore_pace обязателен и здесь, хотя тест ждет ПУСТОТЫ: вне дневного
    # окна не уходит ничего в принципе, и тест проходил бы по ложной причине —
    # не потому, что правило бэклога работает, а потому, что сейчас вечер.
    send_telegram.main(write=True, ignore_pace=True)

    assert boom.calls == [], "бэклог-карточку без нового факта нельзя ни публиковать, ни редактировать"


def test_main_never_posts_a_stale_deal_on_first_encounter(monkeypatch, tmp_path, capsys):
    """5 сентября 2026, правило владельца: «не нужно публиковать в тг не новые
    сделки, даже если карточка появляется новая про старую сделку» —
    подписчики, которые следят за настоящими новостями, отписываются, увидев
    архив, даже честно подписанный «Сделка из базы · Публикуем впервые».
    Повод — пост про «МорТехПром» с такой шапкой (сама та сделка оказалась
    свежей, дата стояла годом без месяца — это починено отдельно в
    format_post.is_fresh). Не первой свежести сделка, впервые встреченная
    прогоном, теперь молча засевается (как решение модерации «без поста»), а
    не отправляется вовсе. Тестовая карточка — архивная: год без месяца и без
    признака притока."""
    deal = {"id": "gX3", "title": "Роман Шаров довел долю в «МорТехПроме» до 100%",
            "buyer_name": "Роман Шаров", "asset": "100% ООО «МорТехПром»", "sum": "—",
            "date": "2026", "reviewed": "2026-08-01", "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {}
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    boom = _FakeClient([])  # ни один вызов не ожидается
    monkeypatch.setattr(send_telegram, "_client", lambda: boom)

    send_telegram.main(write=True, ignore_pace=True)

    assert boom.calls == [], "сделка не первой свежести не должна уходить постом даже впервые встреченная"
    out = capsys.readouterr().out
    assert "засеяно без поста: 1" in out

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"]["gX3"] is None, "молча засеяна, а не отправлена"


def test_main_never_revives_a_stale_seeded_deal_even_with_a_new_fact(monkeypatch, tmp_path):
    """Продолжение предыдущего теста: тот же гейт держит и вторую ветку —
    бэклог-сделку, которая УЖЕ засеяна как «без поста» (например, тем же
    прогоном, что и выше, или решением модерации), а не первой свежести.
    Настоящий новый факт из data/inbox/updates/ раньше оживил бы ее первым
    постом («без Обновлено — сравнивать не с чем») — теперь и это молчит:
    владелец прямо запретил публиковать НЕ НОВУЮ сделку, даже если карточка
    про нее меняется."""
    deal = {"id": "gX4", "title": "Роман Шаров довел долю в «МорТехПроме» до 100%",
            "buyer_name": "Роман Шаров", "asset": "100% ООО «МорТехПром»", "sum": "—",
            "date": "2026", "reviewed": "2026-08-01", "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {}
    real_data["telegram_posts"] = {"gX4": None}  # уже засеяна бэклогом
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates",
                         lambda: {"gX4": ["появился источник"]})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    boom = _FakeClient([])
    monkeypatch.setattr(send_telegram, "_client", lambda: boom)

    send_telegram.main(write=True, ignore_pace=True)

    assert boom.calls == [], "новый факт о старой сделке не должен оживлять ее постом"
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"]["gX4"] is None, "остается засеянной, а не помеченной отправленной"


def test_main_sends_backlog_entry_as_fresh_post_when_new_fact_appears(monkeypatch, tmp_path):
    """Уточнение владельца (2 августа): бэклог — это «не публиковать историю
    разом при включении канала», а не «эта карточка никогда не появится в
    канале». Если у бэклог-сделки позже появляется настоящий новый факт из
    data/inbox/updates/, для читателя это первый пост про нее — уходит как
    НОВЫЙ (sendMessage, без «⟳ Обновлено» — сравнивать не с чем), а не
    молчит и не пытается редактировать несуществующее сообщение.

    Дата сделки — свежая (5 сентября 2026): владелец запретил публиковать
    даже настоящий новый факт, если сама сделка не первой свежести (см.
    CLAUDE.md, «МорТехПром») — этот тест проверяет ДРУГОЕ правило (бэклог с
    фактом уходит как первый пост, а не правка несуществующего сообщения),
    и не должен зависеть от гейта свежести."""
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    # accepted: первый пост о сделке уходит только после приемки (11 сентября 2026).
    seeded_deal = dict(real_data["deals"][0], date=FRESH_DATE, accepted="2026-08-01")
    real_data["deals"] = [seeded_deal]
    real_data["telegram_posts"] = {seeded_deal["id"]: None}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates",
                         lambda: {seeded_deal["id"]: ["появилась сумма сделки"]})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    fake = _FakeClient([{"ok": True, "result": {"message_id": 777}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    # ignore_pace: тест про правило бэклога, а не про дневное окно (см. выше).
    send_telegram.main(write=True, ignore_pace=True)

    assert len(fake.calls) == 1, "у бэклог-карточки с новым фактом должна уйти ровно одна отправка"
    url, payload = fake.calls[0]
    assert "sendMessage" in url, "это первый пост, а не editMessageText — сравнивать не с чем"
    assert "Обновлено" not in payload["text"]

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"][seeded_deal["id"]] == 777, "null должен смениться на настоящий message_id"


def test_main_reports_a_deleted_post_without_crashing_the_run(monkeypatch, tmp_path, capsys):
    """П4-10: 25 августа правка g01e3fd26 (message_id 32) упала с «message
    to edit not found» — пост был удален из канала человеком. Такая ошибка
    не должна ронять весь прогон (другие отправки/правки того же батча
    обязаны дойти) и не должна затеряться в общем списке ошибок — нужна
    отдельная строка отчета (до 2 ноября 2026; теперь удаленный пост молча
    пропускается — решение владельца)."""
    deal_edit = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»",
                 "buyer": "b1", "sum": "1 млрд ₽", "status": "Закрыта",
                 "date": FRESH_DATE, "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01"}
    deal_send = {"id": "gX2", "title": "«Лютик» купил «Ландыш»",
                 "sum": "500 млн ₽", "date": FRESH_DATE, "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal_edit, deal_send]
    real_data["companies"] = {"b1": {"name": "«Ромашка»"}}
    real_data["telegram_posts"] = {"gX1": 32}  # уже отправлен, будет правиться
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {"gX1": ["появилась сумма"]})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    # Очередь строится как send + edit: gX2 (новый пост) идет первым, потом
    # правка gX1 — тот же порядок, что в queue = [...send...] + [...edit...].
    fake = _FakeClient([
        {"ok": True, "result": {"message_id": 1001}},               # sendMessage gX2
        {"ok": False, "description": "Bad Request: message to edit not found"},  # editMessageText gX1
    ])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)

    send_telegram.main(write=True, ignore_pace=True)  # не должно бросить исключение

    out = capsys.readouterr().out
    # Владелец, 2 ноября 2026: удаленные посты в отчет не выводятся — их
    # удаляют сами владельцы, на карточки это не влияет. И сбоем это не считается.
    assert "УДАЛЕННЫЕ ПОСТЫ" not in out and "ошибок: 0" in out

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"]["gX2"] == 1001, "второй элемент батча обязан дойти, несмотря на ошибку первого"
    assert written["telegram_posts"]["gX1"] == 32, "message_id удаленного поста не трогаем молча"



def test_review_accepts_a_self_written_title_whose_names_are_backed_but_not_an_invented_name():
    """Заголовок — своя конструкция, не цитата (владелец, 28–29 октября 2026,
    Baggins Coffee: «так не говорят» о заголовке Фонтанки, взятом целиком).
    Требование «заголовок дословно в цитате» заставляло брать заголовок
    издания — ровно то, что запрещено. Проверяются имена: каждое название
    в кавычках, латинское слово и слово с заглавной обязано лечь на цитату
    или на уже записанные стороны и предмет карточки."""
    import review
    card = {"id": "g25a6766d", "title": "Сеть петербургских кофеен Baggins Coffee продали",
            "seller": "Андрей Павлов", "asset": "Baggins Coffee"}
    quote = ("50% в компании выкупил фонд «Бумеранг Капитал», став управляющим партнером. "
             "Оставшиеся 50% перешли предпринимателю Антону Петрову.")
    good = "Сооснователь Baggins Coffee Андрей Павлов продал кофейную сеть фонду «Бумеранг Капитал» и Антону Петрову"
    assert review.title_problems(good, quote, card) == []
    bad = review.title_problems("Сооснователь Baggins Coffee Андрей Павлов продал сеть фонду «Бумеранг Капитал» и Сергею Иванову", quote, card)
    assert bad and any("Иванову" in b for b in bad) and not any("Павлов" in b for b in bad)
    fix = {"id": "g25a6766d", "field": "title", "old": card["title"], "new": good, "quote": quote}
    assert review.check(fix, card, [quote], {}, {"Пищепром и напитки"}) == []


def test_a_rewritten_title_edits_the_post_silently():
    """29 октября 2026, Baggins Coffee: заголовок переписан по слову владельца,
    а пост в канале остался со старым — снимок поста заголовка не помнил.
    Переписанный заголовок правит пост молча (без «Что стало известно»), пост с
    текстом владельца не трогается."""
    deals = [{"id": "gT1", "title": "Новый заголовок", "status": "Закрыта", "sum": "1 млрд ₽"},
             {"id": "gT2", "title": "Новый заголовок", "status": "Закрыта", "post_override": "<b>свой</b>"}]
    state = {"gT1": dict(send_telegram.post_snapshot(deals[0]), title="Старый заголовок"),
             "gT2": dict(send_telegram.post_snapshot(deals[1]), title="Старый заголовок")}
    out = send_telegram.card_changes_since_post(deals, {"gT1": 1, "gT2": 2}, {}, state)
    assert out == {"gT1": []}, out
    assert state["gT2"]["title"] == "Новый заголовок", "состояние поста с текстом владельца обновляется молча"


def test_card_changes_since_post_seeds_first_and_then_names_what_was_added():
    """Пост о «дочке» Western Union вышел 29 сентября 2026 без финансов; 3
    октября карточка получила баланс НКО таблицей правок (не enrich.py) — и
    пост не обновился: задание на правку жило только в data/inbox/updates/.
    Теперь состояние поста запоминается, а расхождение называется словами."""
    deal = {"id": "gX1", "title": "А купил Б", "sum": "—", "status": "Обсуждается",
            "eco": {"target_fin": "—"}, "law": {"adv": []}}
    posts, state = {"gX1": 150}, {}
    assert send_telegram.card_changes_since_post([deal], posts, {}, state) == {}
    assert state["gX1"]["status"] == "Обсуждается" and state["gX1"]["eco"]["target_fin"] == "—"
    deal["sum"], deal["eco"]["target_fin"] = "1 млрд ₽", "Активы 1,5 млрд ₽ на 1 апреля 2026 года."
    found = send_telegram.card_changes_since_post([deal], posts, {}, state)
    assert found == {"gX1": ["добавлен(а) сумма"]}, "финансы в пост не идут (29 октября 2026)"
    # без поста (null — бэклог, или вовсе нет записи) карточка не трогается
    assert send_telegram.card_changes_since_post([deal], {"gX1": None}, {}, {}) == {}


def test_main_edits_a_posted_card_enriched_outside_intake(monkeypatch, tmp_path):
    """Карточка дополнена не притоком (таблица правок, приемка, руками) —
    правка поста уходит без файла data/inbox/updates/, с пометкой, что нового,
    и состояние поста обновляется только после удачной правки."""
    monkeypatch.setattr(send_telegram, "post_is_old", lambda *a, **k: False)  # пост свежий
    deal = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»", "buyer": "b1",
            "sum": "1 млрд ₽", "status": "Закрыта", "date": FRESH_DATE,
            "reviewed": "2026-08-01", "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {"b1": {"name": "«Ромашка»"}}
    real_data["telegram_posts"] = {"gX1": 32}
    real_data["telegram_post_state"] = {"gX1": {"sum": "—", "status": "Закрыта", "buyer": "b1",
                                                "law": {"adv": []}, "eco": {"target_fin": None}, "events": []}}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    fake = _FakeClient([{"ok": True, "result": {"message_id": 32}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)

    send_telegram.main(write=True, ignore_pace=True)

    assert len(fake.calls) == 1 and fake.calls[0][0].endswith("/editMessageText")
    text = fake.calls[0][1]["text"]
    # Владелец, 8 октября 2026: правленый пост не сообщает, что его правили.
    assert "Обновлено" not in text and "1 млрд ₽" in text
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_post_state"]["gX1"]["sum"] == "1 млрд ₽"
    assert written["telegram_posts"]["gX1"] == 32

class _FakeFnsClient:
    """Подставной ФНС-клиент (Этап 9, П7-9): проверяет, что `main()`
    реально дорисовывает финстроку в УЖЕ ОТОБРАННЫЙ батч, а не тянет
    финансы для всего непубликованного бэклога — без реальной сети."""
    def __init__(self, bo_by_inn):
        self.bo_by_inn = bo_by_inn
        self.calls = []

    def bo(self, inn):
        self.calls.append(inn)
        return self.bo_by_inn.get(inn, {})

    def close(self):
        pass


def test_main_sends_the_post_without_a_financial_line_and_without_asking_fns(monkeypatch, tmp_path):
    """До 29 октября 2026 живой запрос к ФНС дорисовывал финстроку покупателя в
    уходящий пост (этап 9, П7-9). Владелец (Velle): «надо перестать финансы в
    посты добавлять, из-за них посты некрасивые» — пост уходит без финстроки,
    и ФНС перед отправкой не спрашивают вовсе."""
    deal = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»", "buyer": "b1",
            "sum": "1 млрд ₽", "status": "Закрыта", "ind": "ИТ",
            "date": FRESH_DATE,
            # reviewed: карточку УЖЕ читали — иначе П2-9 отложит ее до
            # дочитывания, и этот тест (он про финстроку, не про П2-9) не
            # увидит ни одной реальной отправки.
            "reviewed": "2026-08-01", "post_approved": True, "accepted": "2026-08-01"}
    companies = {"b1": {"name": "«Ромашка»"}}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = companies
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    fake_tg = _FakeClient([{"ok": True, "result": {"message_id": 1}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake_tg)

    # Два года — не один: `normalize_bo()` иначе может принять единственный
    # год за обертку-ИНН вокруг кодов строк (ее эвристика различает обертку
    # по `len(data) == 1`, и с одним годом в ответе они неотличимы).
    fake_fns = _FakeFnsClient({"1234567890": {
        "2024": {"2110": "900000", "2400": "40000"},
        "2025": {"2110": "1000000", "2400": "50000"},
    }})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: fake_fns)
    from pipeline import fns_registry
    monkeypatch.setattr(fns_registry, "confirmed_inns", lambda: {"b1": "1234567890"})

    send_telegram.main(write=True, ignore_pace=True)

    assert fake_fns.calls == [], "перед отправкой поста ФНС больше не спрашивают"
    assert len(fake_tg.calls) == 1
    text = fake_tg.calls[0][1]["text"]
    assert "Финансы" not in text and "<b>Сумма:</b> 1 млрд ₽" in text


def test_main_never_queries_fns_for_the_backlog_that_will_not_be_sent(monkeypatch, tmp_path):
    """Тот же сценарий, но лимит за прогон — 0: батч пуст, и живой ФНС-клиент
    не должен получить ни одного вызова `bo()`, даже если кандидатов на
    отправку много."""
    deal = {"id": "gX1", "title": "«Ромашка» купила «Одуванчик»", "buyer": "b1",
            "reviewed": "2026-08-01", "accepted": "2026-08-01"}
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = [deal]
    real_data["companies"] = {"b1": {"name": "«Ромашка»"}}
    real_data["telegram_posts"] = {}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setattr(send_telegram, "MAX_SENDS_PER_RUN", 0)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")

    # `_client()` вызывается независимо от того, пуст ли батч (это уже
    # так было до Этапа 9) — подставляем клиент с пустым списком ответов,
    # чтобы попытка реально отправить сообщение сама себя выдала IndexError.
    monkeypatch.setattr(send_telegram, "_client", lambda: _FakeClient([]))

    fake_fns = _FakeFnsClient({"1234567890": {"2025": {"2110": "1000000"}}})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: fake_fns)
    from pipeline import fns_registry
    monkeypatch.setattr(fns_registry, "confirmed_inns", lambda: {"b1": "1234567890"})

    send_telegram.main(write=True, ignore_pace=True)

    assert fake_fns.calls == []


# ---------- вехи в канале (раздел A, 22 августа) ----------

def test_render_milestone_uses_the_snapshot_not_live_fields():
    """Пост-веха обязан показывать то, что было известно НА МОМЕНТ ЭТОГО
    ЭТАПА (снимок события), а не текущие поля сделки — иначе, если карточку
    обогатили позже более точной суммой, старая веха молча «переписалась бы
    задним числом» при каждом повторном рендере."""
    deal = {"id": "d1", "title": "СЕГОДНЯШНИЙ заголовок сделки", "sum": "999 млрд ₽ (сегодня)"}
    event = {"kind": "closed", "headline": "Сделка закрыта",
             "snapshot": {"title": "Заголовок на момент этапа", "sum": "100 млн ₽ (на момент)",
                         "status": "Закрыта", "buyer": "ООО «Покупатель»"}}
    text = format_post.render_milestone(deal, event)
    assert "100 млн ₽ (на момент)" in text
    assert "СЕГОДНЯШНИЙ" not in text and "999 млрд" not in text
    assert "ООО «Покупатель»" in text
    # Ссылка на карточку у вехи — кнопкой под постом и, с 13 октября 2026,
    # одной последней строкой текста «Подробнее в карточке сделки».
    assert text.count("/#/deal/d1") == 1 and text.endswith(">карточке сделки</a>") \
        and "Подробнее в <a href" in text
    assert format_post.render_buttons(deal)["inline_keyboard"][0][0]["url"].endswith("/#/deal/d1")


def test_render_milestone_has_the_same_party_block_as_a_post():
    """Владелец 25 сентября 2026: «веха неправильно отформатирована». У вехи
    был свой порядок (продавец, предмет, покупатель последним), подписи без
    выделения и строка «Сделка:», повторявшая заголовок. Теперь блок тот же,
    что у поста: покупатель, продавец, предмет — жирными подписями, с «не
    раскрыт» на месте неизвестной стороны; дальше сумма, статус, отрасль,
    источник этапа."""
    deal = {"id": "ge957fc7b", "type": "Продажа с торгов"}
    event = {"kind": "closed", "date": "2026-09-25",
             "headline": "«Ростех» продал штаб-квартиру «Швабе» компании Ильи Клебанова",
             "source": ["Коммерсант", "https://www.kommersant.ru/doc/1"],
             "snapshot": {"title": "«Ростех» продал штаб-квартиру «Швабе»", "type": "Продажа с торгов",
                          "seller": "Ростех", "asset": "штаб-квартира «Швабе» в Москве",
                          "buyer": "ООО «Оптика Мира»", "sum": "1,8 млрд ₽", "status": "Закрыта",
                          "ind": "Недвижимость"}}
    import check_post
    text = format_post.render_milestone(deal, event)
    lines = text.split("\n")
    # без булавки «📌» в начале — владелец снял ее 29 октября 2026
    assert lines[0] == "<b>«Ростех» продал штаб-квартиру «Швабе» компании Ильи Клебанова</b>"
    assert "Сделка:" not in text
    parties = [l for l in lines if l.startswith(("<b>Покупатель:", "<b>Продавец:", "<b>Предмет:"))]
    assert parties == ["<b>Покупатель:</b> ООО «Оптика Мира»", "<b>Продавец:</b> Ростех",
                       "<b>Предмет:</b> штаб-квартира «Швабе» в Москве"]
    assert "<b>Сумма:</b> 1,8 млрд ₽" in lines
    assert "<b>Статус:</b> Закрыта · сентябрь 2026" in lines
    assert '<b>Источник:</b> <a href="https://www.kommersant.ru/doc/1">Коммерсант</a>' in lines
    assert check_post.check(text) == []

    event["snapshot"]["seller"] = None
    assert "<b>Продавец:</b> не раскрыт" in format_post.render_milestone(deal, event)


def test_console_drafts_of_posts_are_sent_with_markup(monkeypatch):
    """Черновики поста, вехи и сводки уходят в консоль с `parse_mode=HTML`
    — владелец видит пост таким, каким его увидят подписчики, а не
    «<b>Покупатель:</b>» с тегами (25 сентября 2026). Шапка и строка
    кнопок экранированы, текст самого поста — уже HTML. Если Telegram
    разметку не принял, черновик уходит тем же текстом без нее."""
    import send_drafts
    import send_milestone_drafts
    deal = {"id": "g1", "type": "M&A", "ind": "ИТ и интернет"}
    event = {"kind": "closed", "headline": "A & B закрыли сделку",
             "snapshot": {"buyer": "A", "seller": "B", "asset": "C", "status": "Закрыта"}}
    msg = send_milestone_drafts.milestone_message(deal, event)
    assert msg.startswith("📌 [веха g1~closed] — В ОСНОВНОЙ КАНАЛ")
    assert "A &amp; B" in msg and "<b>Покупатель:</b> A" in msg
    assert re.search(r"\[веха ([\w~-]+)\]", send_drafts.plain_text(msg)).group(1) == "g1~closed"

    sent = []

    class Ответ:
        def __init__(self, data):
            self._data, self.status_code = data, 200 if data.get("ok") else 400
            self.text = str(data)

        def json(self):
            return self._data

    class Клиент:
        def __init__(self, reject_markup):
            self.reject_markup = reject_markup

        def post(self, url, json=None):
            sent.append(dict(json))
            if self.reject_markup and json.get("parse_mode"):
                return Ответ({"ok": False, "description": "Bad Request: can't parse entities"})
            return Ответ({"ok": True, "result": {"message_id": 1}})

    assert send_drafts.send_one(Клиент(False), "tok", "chat", msg, None, html=True) is True
    assert sent[-1]["parse_mode"] == "HTML"
    sent.clear()
    assert send_drafts.send_one(Клиент(True), "tok", "chat", msg, None, html=True) is True
    assert len(sent) == 2 and "parse_mode" not in sent[1]
    assert "<b>" not in sent[1]["text"] and "A & B закрыли сделку" in sent[1]["text"]
    sent.clear()
    send_drafts.send_one(Клиент(False), "tok", "chat", "текст", None)
    assert "parse_mode" not in sent[-1]


def test_owner_replacement_text_is_escaped_unless_it_carries_tags():
    """Текст, скопированный из черновика с разметкой, приходит без тегов —
    «M&A» в нем Telegram принял бы за начало разметки и не отправил пост."""
    assert format_post.owner_text_as_html("Сделка M&A <тест>") == "Сделка M&amp;A &lt;тест&gt;"
    assert format_post.owner_text_as_html("<b>Покупатель:</b> X") == "<b>Покупатель:</b> X"


def test_milestone_candidates_requires_headline_and_postworthy_kind():
    """Веха без заголовка (переходное состояние — снимок части 1 без headline,
    см. review.py) или неизвестного/не-постворси вида (negotiations/signed) —
    не кандидат: без заголовка нечего писать в посте, а «Переговоры» вообще
    не входят в список видов, достойных отдельного поста."""
    deals = [{"id": "d2", "events": [
        {"kind": "approval", "newsworthy": True, "headline": None, "id": "d2-approval"},
        {"kind": "negotiations", "newsworthy": True, "headline": "Заголовок", "id": "d2-negotiations"},
        {"kind": "closed", "newsworthy": True, "headline": "Сделка закрыта", "id": "d2-closed"},
    ]}]
    out = send_telegram.milestone_candidates(deals, {})
    assert [e["id"] for _d, e in out] == ["d2-closed"]


def test_milestone_candidates_skips_a_stage_the_first_post_already_told():
    """29 октября 2026, «Агропромкредит»: первый пост вышел 27 октября уже со
    статусом «Закрыта» и этапом закрытия в «Ходе сделки»; через два дня консоль
    предложила веху «закрытие», партнер нажал — в канале два одинаковых поста
    («Мы это уже постили»). Этап, который снимок первого поста уже нес, —
    не кандидат; сделка, вышедшая «Обсуждается» и закрывшаяся потом, — кандидат."""
    deals = [{"id": "g1", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыта", "id": "g1-closed"}]},
        {"id": "g2", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыта", "id": "g2-closed"}]}]
    post_state = {"g1": {"status": "Закрыта", "events": [{"kind": "closed"}]},
                  "g2": {"status": "Обсуждается", "events": []}}
    out = send_telegram.milestone_candidates(deals, {}, post_state)
    assert [e["id"] for _d, e in out] == ["g2-closed"]
    assert send_telegram.first_post_already_told({"kind": "closed"}, {"status": "Закрыта"})
    assert not send_telegram.first_post_already_told({"kind": "closed"}, None)
    assert [e["id"] for _d, e in send_telegram.milestone_candidates(deals, {})] == ["g1-closed", "g2-closed"]


def test_plan_milestones_in_main_sees_the_first_post_snapshot(monkeypatch, tmp_path):
    """30 октября 2026: «Агропромкредит» вышел третьим постом — веха «закрыта»
    по суткам молчания, хотя первый пост уже рассказал о закрытии. В main()
    plan_milestones вызывался без telegram_post_state. Сухой прогон без
    токена: веха из снимка не планируется к отправке."""
    import datetime as _dt
    data = {"deals": [{"id": "g1", "title": "Сделка", "status": "Закрыта", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыта", "id": "g1-closed",
         "milestone_drafted_at": (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=2)).isoformat()}]}],
        "telegram_posts": {"g1": 5},
        "telegram_post_state": {"g1": {"status": "Закрыта", "events": [{"kind": "closed"}]}}}
    now = _dt.datetime.now(_dt.timezone.utc)
    decisions = [{"id": 1, "deal_id": "g1~closed", "verdict": "post_yes",
                  "created_at": now.isoformat()}]
    send, hold, _d, _s = send_telegram.plan_milestones(data["deals"], {}, decisions, now,
                                                       data["telegram_post_state"])
    assert send == [] and hold == []
    # без снимка та же веха ушла бы по кнопке — ровно это и случилось (тогда — по молчанию)
    send, _h, _d, _s = send_telegram.plan_milestones(data["deals"], {}, decisions, now)
    assert [e["id"] for _deal, e in send] == ["g1-closed"]
    src = (ROOT / "pipeline" / "publish" / "send_telegram.py").read_text(encoding="utf-8")
    assert "plan_milestones(\n        data['deals'], milestones, m_decisions, now_utc, post_state)" in src


def test_milestone_candidates_dedups_by_stage_posts():
    """Веха, у которой `event['id']` уже есть в `stage_posts`, — больше не
    кандидат никогда, независимо от решений в консоли: тот же прием, что
    `posts[did]` для обычных постов, только на уровне одного события."""
    deals = [{"id": "d3", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Х", "id": "d3-closed"},
    ]}]
    assert send_telegram.milestone_candidates(deals, {}) != []
    assert send_telegram.milestone_candidates(deals, {"d3-closed": {"message_id": 1}}) == []


def test_milestone_decisions_parses_the_tilde_separated_id():
    """Разделитель `~` в `deal_id` решения — не двоеточие (занято разбором
    `mod:<id>:<вердикт>`) и не дефис (сами id сделок бывают с дефисами:
    `gmru-nspk-privatization` резался бы неоднозначно). `event_id`
    восстанавливается конкатенацией через дефис — тот же формат, что уже
    присваивает `mark_milestone()` в review.py."""
    decisions = [
        {"id": 1, "deal_id": "gmru-nspk-privatization~approval", "verdict": "post_yes"},
        {"id": 2, "deal_id": "plain-card-id", "verdict": "post_yes"},   # обычный пост — не веха
        {"id": 3, "deal_id": "d4~closed", "verdict": "post_no"},
    ]
    by_event = send_telegram.milestone_decisions(decisions)
    assert by_event == {
        "gmru-nspk-privatization-approval": ("post_yes", 1),
        "d4-closed": ("post_no", 3),
    }


def test_plan_milestones_never_sends_on_silence_and_respects_post_no():
    """С 12 ноября 2026 молчание веху не публикует (владелец: «Отмени правило
    молчания 1 день что выпускается пост»): без решения — ждать хоть сутки,
    хоть больше; явное «без поста» — не отправлять никогда, но decision id
    все равно идет на consume (иначе кнопка будет спрашивать о себе на
    каждом прогоне); явное «пост в канал» — отправить сразу."""
    from datetime import datetime, timedelta, timezone
    now = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
    old = (now - timedelta(hours=30)).isoformat()
    fresh = (now - timedelta(hours=2)).isoformat()
    deals = [{"id": "d5", "events": [
        {"kind": "approval", "newsworthy": True, "headline": "Одобрено", "id": "d5-approval",
         "milestone_drafted_at": old},
        {"kind": "closed", "newsworthy": True, "headline": "Закрыто", "id": "d5-closed",
         "milestone_drafted_at": fresh},
    ]}, {"id": "d6", "events": [
        {"kind": "cancelled", "newsworthy": True, "headline": "Сорвалось", "id": "d6-cancelled",
         "milestone_drafted_at": old},
    ]}]
    decisions = [{"id": 9, "deal_id": "d6~cancelled", "verdict": "post_no"}]
    send, hold, discard_ids, sent_ids = send_telegram.plan_milestones(deals, {}, decisions, now)
    assert send == [], "молчание (даже 30 ч) не публикует"
    reasons = {e["id"]: why for _d, e, why in hold}
    assert set(reasons) == {"d5-approval", "d5-closed"}
    assert reasons["d5-approval"] == "ждет решения 30 ч"
    assert discard_ids == [9]
    assert sent_ids == []
    decisions.append({"id": 10, "deal_id": "d5~approval", "verdict": "post_yes"})
    send, _h, _dis, sent_ids = send_telegram.plan_milestones(deals, {}, decisions, now)
    assert [e["id"] for _d, e in send] == ["d5-approval"] and sent_ids == [10]


def test_plan_milestones_does_not_let_silence_publish_a_stale_milestone():
    """24 сентября 2026: веха «НМГ закрыла сделку по „Комсомольской правде"»
    от 3 сентября три недели держалась ложной находкой вычитки; без этого
    правила починка вычитки выпустила бы ее в канал с опозданием на 21 день —
    повтором поста о самой сделке. Молчание старше недели веху не публикует,
    явная кнопка «пост в канал» — публикует."""
    from datetime import datetime, timedelta, timezone
    now = datetime(2026, 9, 24, 12, 0, tzinfo=timezone.utc)
    stale = (now - timedelta(days=21)).isoformat()
    deals = [{"id": "d7", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыто", "id": "d7-closed",
         "milestone_drafted_at": stale}]},
             {"id": "d8", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыто", "id": "d8-closed",
         "milestone_drafted_at": stale}]}]
    decisions = [{"id": 5, "deal_id": "d8~closed", "verdict": "post_yes"}]
    send, hold, _discard, _sent = send_telegram.plan_milestones(deals, {}, decisions, now)
    assert [e["id"] for _d, e in send] == ["d8-closed"], "решение человека сильнее срока"
    assert [e["id"] for _d, e, *_ in hold] == ["d7-closed"]
    assert hold[0][2].startswith("ждет решения")


def test_main_sends_an_approved_milestone_and_records_dedup(monkeypatch, tmp_path):
    """Сквозной прогон: явное решение «пост в канал» из консоли шлет веху
    ОТДЕЛЬНЫМ сообщением (не правкой живого поста), записывает id в
    `telegram_milestones` и консуммирует решение — повторный прогон с теми
    же данными больше не считает эту веху кандидатом. Сама сделка НАРОЧНО
    без суммы/сторон (`sendable()` вернет False) — иначе в этом же прогоне
    ушел бы еще и ее обычный первый пост, и тест проверял бы два сообщения
    сразу вместо одной вехи."""
    deal = {"id": "dmilestone1", "title": "Сделка Х", "type": "M&A", "ind": "Не определена",
            "events": [{"kind": "closed", "newsworthy": True, "headline": "Сделка Х закрыта",
                       "id": "dmilestone1-closed",
                       "snapshot": {"title": "Сделка Х", "status": "Закрыта",
                                    "sum": "500 млн ₽", "buyer": "ООО «Покупатель Х»"},
                       "milestone_drafted_at": "2020-01-01T00:00:00+00:00"}]}
    real_data = {"deals": [deal], "companies": {}, "telegram_posts": {}, "telegram_milestones": {}}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")

    consumed = []
    monkeypatch.setattr(send_telegram.approve, "fetch_decisions",
                        lambda: ([{"id": 5, "deal_id": "%s~closed" % deal["id"], "verdict": "post_yes"}],
                                 ("https://site", "тайна")))
    monkeypatch.setattr(send_telegram.approve, "consume",
                        lambda handle, ids: consumed.extend(ids))

    fake = _FakeClient([{"ok": True, "result": {"message_id": 4242}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    send_telegram.main(write=True, ignore_pace=True)

    assert len(fake.calls) == 1
    url, payload = fake.calls[0]
    assert "sendMessage" in url
    assert "Сделка Х закрыта" in payload["text"]
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_milestones"]["%s-closed" % deal["id"]]["message_id"] == 4242
    assert consumed == [5]
    # ...и в живом посте сделки НИЧЕГО не менялось — это отдельное сообщение.
    assert not written["telegram_posts"]


def test_main_remembers_a_rejected_milestone_so_silence_never_sends_it(monkeypatch, tmp_path):
    """«Без поста» у вехи раньше только гасилось на сайте: в следующем
    прогоне решения уже не было, и веха выходила по суткам молчания
    (25 сентября 2026, «Ростех»/«Швабе»). Теперь отказ ложится в
    `telegram_milestones`, и веха больше не кандидат."""
    from datetime import datetime, timedelta, timezone
    drafted = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat(timespec="seconds")
    deal = {"id": "dmilestone2", "title": "Сделка Y", "type": "M&A", "ind": "Не определена",
            "events": [{"kind": "closed", "newsworthy": True, "headline": "Сделка Y закрыта",
                       "id": "dmilestone2-closed",
                       "snapshot": {"title": "Сделка Y", "status": "Закрыта", "buyer": "ООО «Y»"},
                       "milestone_drafted_at": drafted}]}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps({"deals": [deal], "companies": {}, "telegram_posts": {},
                                    "telegram_milestones": {}}), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    decisions = [[{"id": 7, "deal_id": "dmilestone2~closed", "verdict": "post_no"}]]
    consumed = []
    monkeypatch.setattr(send_telegram.approve, "fetch_decisions",
                        lambda: (decisions[0], ("https://site", "тайна")))
    monkeypatch.setattr(send_telegram.approve, "consume",
                        lambda handle, ids: consumed.extend(ids))
    fake = _FakeClient([{"ok": True, "result": {"message_id": 1}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)

    send_telegram.main(write=True, ignore_pace=True)
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_milestones"]["dmilestone2-closed"]["no_post"] is True
    assert consumed == [7] and fake.calls == []

    decisions[0] = []                      # решение погашено — на сайте его больше нет
    send_telegram.main(write=True, ignore_pace=True)
    assert fake.calls == [], "отклоненная веха не должна выйти по молчанию"


def test_a_decision_on_an_earlier_milestone_draft_does_not_decide_the_new_one():
    """Черновик вехи отправлен заново (формат починили) — «без поста»,
    нажатое на прежний текст, гасится, но веху не отклоняет: решает новый
    черновик, по кнопке или по суткам молчания."""
    from datetime import datetime, timedelta, timezone
    now = datetime(2026, 9, 26, 12, 0, tzinfo=timezone.utc)
    redrafted = (now - timedelta(hours=2)).isoformat()
    deals = [{"id": "d9", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыто", "id": "d9-closed",
         "milestone_drafted_at": redrafted}]}]
    old_no = [{"id": 11, "deal_id": "d9~closed", "verdict": "post_no",
               "created_at": (now - timedelta(hours=20)).replace(tzinfo=None).isoformat()}]
    send, hold, discard_ids, _ = send_telegram.plan_milestones(deals, {}, old_no, now)
    assert discard_ids == [11] and send == []
    assert [e["id"] for _d, e, *_ in hold] == ["d9-closed"], "ждет решения по новому черновику"
    assert send_telegram.rejected_milestones(deals, old_no, discard_ids) == []

    new_no = [dict(old_no[0], created_at=(now - timedelta(hours=1)).replace(tzinfo=None).isoformat())]
    _s, _h, discard_ids, _ = send_telegram.plan_milestones(deals, {}, new_no, now)
    assert send_telegram.rejected_milestones(deals, new_no, discard_ids) == ["d9-closed"]

    undrafted = [{"id": "d9", "events": [dict(deals[0]["events"][0], milestone_drafted_at=None)]}]
    _s, _h, discard_ids, _ = send_telegram.plan_milestones(undrafted, {}, new_no, now)
    assert discard_ids == [11]
    assert send_telegram.rejected_milestones(undrafted, new_no, discard_ids) == [], \
        "черновик отозван для повторной отправки — прежнее решение его не хоронит"


def test_main_waits_for_the_site_instead_of_deferring_the_post_an_hour(monkeypatch, tmp_path):
    """`--wait-for-site N`: карточка только что легла в `main`, сайт ее еще
    не отдает — прогон спрашивает сайт раз в минуту и шлет пост, как только
    она появилась, а не откладывает его до следующего часа (25 сентября
    2026: «Т-Технологии»/«Точка» — применена в 10:18, пост в 11:18). Без
    ключа поведение прежнее: отложить."""
    deal = {"id": "dwait1", "title": "Сделка Z", "type": "M&A", "ind": "Не определена",
            "events": [{"kind": "closed", "newsworthy": True, "headline": "Сделка Z закрыта",
                       "id": "dwait1-closed",
                       "snapshot": {"title": "Сделка Z", "status": "Закрыта", "buyer": "ООО «Z»"},
                       "milestone_drafted_at": "2020-01-01T00:00:00+00:00"}]}

    def run(wait, answers):
        tmp_data = tmp_path / ("d%d.json" % wait)
        tmp_data.write_text(json.dumps({"deals": [deal], "companies": {}, "telegram_posts": {},
                                        "telegram_milestones": {}}), encoding="utf-8")
        monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
        monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
        monkeypatch.setenv("MODERATION_TOKEN", "тайна")
        monkeypatch.setattr(send_telegram.approve, "fetch_decisions",
                            lambda: ([{"id": 5, "deal_id": "dwait1~closed", "verdict": "post_yes"}],
                                     ("https://site", "тайна")))
        monkeypatch.setattr(send_telegram.approve, "consume", lambda handle, ids: None)
        monkeypatch.setattr(send_telegram, "deals_missing_on_site", lambda ids: answers.pop(0))
        monkeypatch.setattr(send_telegram.time, "sleep", lambda s: None)
        fake = _FakeClient([{"ok": True, "result": {"message_id": 77}}])
        monkeypatch.setattr(send_telegram, "_client", lambda: fake)
        monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
        send_telegram.main(write=True, ignore_pace=True, wait_for_site=wait)
        return fake.calls

    assert run(0, [{"dwait1"}]) == [], "без ожидания — отложить, как раньше"
    answers = [{"dwait1"}, {"dwait1"}, set()]
    assert len(run(15, answers)) == 1 and answers == [], "дождались сайта — пост ушел в этом прогоне"
    # Сайт ответил ошибкой (502) — это «еще нет», а не «шлем» (20 ноября 2026,
    # ЗПИФ «Томь»/Wildberries: пост ушел через 20 секунд, ссылка вела в никуда).
    unk = send_telegram.SITE_UNKNOWN
    answers = [{"dwait1", unk}, {"dwait1", unk}, set()]
    assert len(run(15, answers)) == 1 and answers == [], "сайт ответил после сбоя — пост ушел, когда карточка появилась"
    assert len(run(0, [{"dwait1", unk}])) == 1, "без ожидания и без ответа сайта — шлем, как решено в сентябре"
    assert send_telegram.parse_wait_minutes(["x", "--write", "--wait-for-site", "10"]) == 10
    assert send_telegram.parse_wait_minutes(["x", "--write"]) == 0


def test_decisions_that_decide_nothing_are_consumed_but_never_overwrite_a_posted_milestone():
    """«Без поста» на прежний черновик, перекрытое «пост в канал» на новый, и
    любое решение по вехе, которая уже вышла, гасятся — иначе висят на сайте
    вечно. Но отказом они не становятся: запись о вышедшем посте цела."""
    from datetime import datetime, timezone
    now = datetime(2026, 9, 25, 13, 5, tzinfo=timezone.utc)
    deals = [{"id": "d10", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "Закрыто", "id": "d10-closed",
         "milestone_drafted_at": "2026-09-25T12:15:00+00:00"}]}]
    posted = {"d10-closed": {"message_id": 141}}
    decisions = [{"id": 776, "deal_id": "d10~closed", "verdict": "post_no",
                  "created_at": "2026-09-25T11:35:26"}]
    send, hold, discard_ids, sent = send_telegram.plan_milestones(deals, posted, decisions, now)
    assert send == [] and discard_ids == [776]
    assert send_telegram.rejected_milestones(deals, decisions, discard_ids, posted) == []

    both = decisions + [{"id": 800, "deal_id": "d10~closed", "verdict": "post_yes",
                         "created_at": "2026-09-25T12:20:00"}]
    send, _h, discard_ids, sent = send_telegram.plan_milestones(deals, {}, both, now)
    assert [e["id"] for _d, e in send] == ["d10-closed"] and sent == [800]
    assert discard_ids == [776], "перекрытое решение гасится вместе с отправкой"


def test_send_milestone_drafts_uses_a_tilde_separated_callback():
    """Кнопки черновика вехи несут `deal_id~kind` — тот же вид id, который
    main.py режет по `~`, а не по `:` (занят) и не по `-` (id сделок сами
    бывают с дефисами)."""
    import send_milestone_drafts
    kb = send_milestone_drafts.milestone_keyboard("gmru-nspk-privatization", "approval")
    buttons = kb["inline_keyboard"][0]
    assert buttons[0]["callback_data"] == "mod:gmru-nspk-privatization~approval:post_ok"
    assert buttons[1]["callback_data"] == "mod:gmru-nspk-privatization~approval:post_no"


def _site_milestone_deal(deal_id):
    return {"id": deal_id, "title": "Сделка Ю", "type": "M&A", "ind": "Не определена",
            "events": [{"kind": "approval", "newsworthy": True, "headline": "Президент разрешил сделку Ю",
                        "id": "%s-approval" % deal_id,
                        "snapshot": {"title": "Сделка Ю", "status": "Согласование получено",
                                     "buyer": "ООО «Покупатель Ю»"},
                        "milestone_drafted_at": "2020-01-01T00:00:00+00:00"}]}


def _run_publication_with(monkeypatch, tmp_path, deal, decisions, replies=()):
    data = {"deals": [deal], "companies": {}, "telegram_posts": {}, "telegram_milestones": {}}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    consumed = []
    monkeypatch.setattr(send_telegram.approve, "fetch_decisions",
                        lambda: (decisions, ("https://site", "тайна")))
    monkeypatch.setattr(send_telegram.approve, "consume", lambda handle, ids: consumed.extend(ids))
    fake = _FakeClient(list(replies))
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    send_telegram.main(write=True, ignore_pace=True)
    return fake.calls, json.loads(tmp_data.read_text(encoding="utf-8")), consumed


def test_publication_records_a_milestone_the_site_already_posted_and_never_repeats_it(monkeypatch, tmp_path):
    """UniCredit, 5 октября 2026: этап по кнопке «пост в канал» публикует
    сам сайт, сразу. Рутина публикации, придя в :05, второй раз его не шлет:
    записывает вышедшим с номером поста от сайта и гасит решение."""
    deal = _site_milestone_deal("dsite1")
    calls, written, consumed = _run_publication_with(monkeypatch, tmp_path, deal, [
        {"id": 7, "deal_id": "dsite1~approval", "verdict": "post_yes",
         "edited_text": json.dumps({"posted_message_id": 555, "posted_at": "2026-10-05T16:31:00+00:00"}),
         "created_at": "2026-10-05T16:30:58"}])
    assert calls == []
    assert written["telegram_milestones"]["dsite1-approval"] == {
        "at": "2026-10-05T16:31:00+00:00", "message_id": 555, "by": "site"}
    assert consumed == [7]


def test_publication_leaves_alone_a_milestone_the_site_is_posting_right_now(monkeypatch, tmp_path):
    """Сайт отметил «публикую» и еще не получил номер поста — рутина в эти
    секунды не шлет и не гасит. Отметка старше десяти минут значит, что сайт
    упал посреди отправки, — тогда этап выпускает рутина, как раньше."""
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    deal = _site_milestone_deal("dsite2")
    fresh = {"id": 8, "deal_id": "dsite2~approval", "verdict": "post_yes",
             "edited_text": json.dumps({"posting_since": now.isoformat(timespec="seconds")}),
             "created_at": now.isoformat()}
    calls, written, consumed = _run_publication_with(monkeypatch, tmp_path, deal, [fresh])
    assert calls == [] and consumed == []
    assert "dsite2-approval" not in written["telegram_milestones"]

    stuck = dict(fresh, edited_text=json.dumps(
        {"posting_since": (now - timedelta(minutes=30)).isoformat(timespec="seconds")}))
    calls, written, consumed = _run_publication_with(
        monkeypatch, tmp_path, deal, [stuck], replies=[{"ok": True, "result": {"message_id": 4343}}])
    assert len(calls) == 1 and "Президент разрешил сделку Ю" in calls[0][1]["text"]
    assert written["telegram_milestones"]["dsite2-approval"]["message_id"] == 4343
    assert consumed == [8]


def test_reshown_milestone_draft_takes_the_buttons_off_the_previous_message(monkeypatch, tmp_path):
    """Бэклог D9 («Арнест», 12 ноября 2026): заголовок этапа поправили, проект
    поста показали заново — и в консоли осталось два живых сообщения с кнопками.
    Показ запоминает номера сообщений; повторный (`--resend`) снимает кнопки с
    прежнего и пишет отметки в свежепрочитанную базу, не стирая чужую запись."""
    import send_milestone_drafts as smd

    deal = _site_milestone_deal("dsite9")
    del deal["events"][0]["milestone_drafted_at"]
    path = tmp_path / "deals_promoted.json"
    path.write_text(json.dumps({"deals": [deal], "companies": {}, "telegram_posts": {},
                                "telegram_milestones": {}}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(smd, "DATA", str(path))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.delenv("MODERATION_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    monkeypatch.setattr(smd.send_drafts, "send_targets", lambda: ["-100"])
    monkeypatch.setattr(smd.console_topics, "thread_id", lambda kind: 7)

    class _Resp:
        status_code = 200
        text = ""

        def __init__(self, body):
            self._body = body

        def json(self):
            return self._body

    class _Client:
        def __init__(self):
            self.calls, self.next_id = [], 500

        def post(self, url, json):
            method = url.rsplit("/", 1)[-1]
            self.calls.append((method, json))
            if method == "sendMessage":
                self.next_id += 1
                # Пока идет отправка, базу правит другой прогон — его запись должна уцелеть.
                base = __import__("json").loads(path.read_text(encoding="utf-8"))
                base["telegram_posts"]["чужая-%d" % self.next_id] = None
                path.write_text(__import__("json").dumps(base, ensure_ascii=False), encoding="utf-8")
                return _Resp({"ok": True, "result": {"message_id": self.next_id}})
            return _Resp({"ok": True, "result": True})

    client = _Client()
    assert smd.main(write=True, client=client) == 0
    event = json.loads(path.read_text(encoding="utf-8"))["deals"][0]["events"][0]
    assert event["milestone_draft_msgs"] == [["-100", 501]] and event["milestone_drafted_at"]
    assert [m for m, _b in client.calls] == ["sendMessage"]
    # Уже показанный этап второй раз сам не уходит.
    assert smd.build_plan()[0] == []
    # Заголовок поправили — показываем заново: новый проект, кнопки прежнего сняты.
    base = json.loads(path.read_text(encoding="utf-8"))
    base["deals"][0]["events"][0]["headline"] = "Правкомиссия разрешила сделку Ю"
    path.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    assert smd.main(write=True, resend="dsite9~approval", client=client) == 0
    methods = [m for m, _b in client.calls]
    assert methods == ["sendMessage", "sendMessage", "editMessageReplyMarkup"]
    assert "Правкомиссия разрешила" in client.calls[1][1]["text"]
    assert client.calls[2][1] == {"chat_id": "-100", "message_id": 501, "reply_markup": {"inline_keyboard": []}}
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["deals"][0]["events"][0]["milestone_draft_msgs"] == [["-100", 502]]
    assert set(written["telegram_posts"]) == {"чужая-501", "чужая-502"}


def test_milestone_draft_puts_the_ready_post_on_the_site_first(monkeypatch):
    """Черновик этапа кладет на сайт тот самый текст поста и кнопки, которые
    иначе отправила бы рутина публикации, — и маршрут, по которому сайт
    решает, может ли он опубликовать сам (только основной канал)."""
    import send_milestone_drafts

    class _Resp:
        status_code = 200

    class _Client:
        def __init__(self):
            self.calls = []

        def post(self, url, json):
            self.calls.append((url, json))
            return _Resp()

    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    monkeypatch.setenv("APP_BASE_URL", "https://site.test")
    deal = _site_milestone_deal("dsite3")
    event = deal["events"][0]
    client = _Client()
    assert send_milestone_drafts.store_on_site(deal, event, client)
    url, body = client.calls[0]
    assert url == "https://site.test/api/ops/milestone-draft"
    assert body["token"] == "тайна" and body["combo"] == "dsite3~approval"
    assert body["event_id"] == "dsite3-approval" and body["route"] == ["main"]
    assert body["text"] == format_post.render_milestone(deal, event)
    assert body["buttons"] == format_post.render_buttons(deal)
    # Текст, который не прошел механическую вычитку, сайту не доверяем.
    monkeypatch.setattr(send_milestone_drafts.check_post, "check", lambda text: ["обрыв фразы"])
    assert not send_milestone_drafts.store_on_site(deal, event, client)
    assert len(client.calls) == 1


def test_seed_backlog_marks_every_existing_deal_and_nothing_else(tmp_path, monkeypatch):
    """Каждая существующая на момент запуска сделка получает telegram_posts[id]
    = null; уже присутствовавшие записи (например, реально опубликованные)
    не перезаписываются."""
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps({
        "deals": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
        "telegram_posts": {"a": 555},  # уже реально опубликована — не трогаем
    }), encoding="utf-8")
    monkeypatch.setattr(seed_telegram_posts_backlog, "PATH", str(tmp_data))

    seed_telegram_posts_backlog.main(write=True)

    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"] == {"a": 555, "b": None, "c": None}


# ---------- обнаружение RSS-ленты у сайтов без известного адреса ----------

def test_discover_finds_feed_link_regardless_of_attribute_order(monkeypatch):
    """Реальные сайты пишут атрибуты `<link>` в разном порядке (rel до type и
    наоборот) — правило обязано ловить оба варианта, а не только один."""
    html_rel_first = '<head><link rel="alternate" type="application/rss+xml" href="/feed.xml"></head>'
    html_type_first = '<head><link type="application/rss+xml" rel="alternate" href="/feed.xml"></head>'
    for html in (html_rel_first, html_type_first):
        monkeypatch.setattr(discover_feeds, "http_get", lambda url, html=html: html.encode())
        feed_url, err = discover_feeds.discover("https://example.ru/")
        assert err is None and feed_url == "https://example.ru/feed.xml"


def test_discover_ignores_unrelated_link_tags(monkeypatch):
    html = '<head><link rel="stylesheet" href="/style.css"><link rel="icon" href="/favicon.ico"></head>'
    monkeypatch.setattr(discover_feeds, "http_get", lambda url: html.encode())
    feed_url, err = discover_feeds.discover("https://example.ru/")
    assert feed_url is None and err == "ленты в <head> нет"


def test_discover_resolves_relative_feed_url(monkeypatch):
    monkeypatch.setattr(discover_feeds, "http_get",
                         lambda url: b'<head><link rel="alternate" type="application/atom+xml" href="/feed/"></head>')
    feed_url, err = discover_feeds.discover("https://example.ru/about/")
    assert err is None
    assert feed_url == "https://example.ru/feed/"


def test_discover_reports_http_error_without_raising(monkeypatch):
    import urllib.error

    def boom(url):
        raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
    monkeypatch.setattr(discover_feeds, "http_get", boom)
    feed_url, err = discover_feeds.discover("https://blocked.example/")
    assert feed_url is None and "403" in err


def test_discover_main_dry_run_does_not_write(monkeypatch, tmp_path):
    """Без --write реестр не меняется, даже если все ленты нашлись бы."""
    sources = [{"id": "firm:test", "name": "Test", "kind": "html", "url": "https://test.example/",
                "feed": None, "feed_checked": False, "tier": 3, "enabled": False}]
    tmp_sources = tmp_path / "sources.json"
    tmp_sources.write_text(json.dumps({"sources": sources}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(discover_feeds, "SOURCES", str(tmp_sources))
    monkeypatch.setattr(discover_feeds, "load_sources",
                         lambda: json.loads(tmp_sources.read_text(encoding="utf-8"))["sources"])
    monkeypatch.setattr(discover_feeds, "http_get",
                         lambda url: b'<head><link rel="alternate" type="application/rss+xml" href="/f.xml"></head>'
                         if "f.xml" not in url else b'<rss><channel><item><title>T</title><link>u</link></item></channel></rss>')
    discover_feeds.main([])
    assert json.loads(tmp_sources.read_text(encoding="utf-8"))["sources"][0]["enabled"] is False


# ---------- равномерная выдача постов в канал ----------

def test_publisher_holds_everything_at_night():
    """Ночью новых постов не отправляем — никого не будим.

    Это прямое требование владельца, и оно важнее скорости: сделка, найденная
    в три часа ночи, подождет до утра.
    """
    from datetime import datetime
    import importlib, sys as _sys
    _sys.path.insert(0, str(ROOT / "pipeline" / "publish"))
    sender = importlib.import_module("send_telegram")
    for hour in (0, 3, 7, 9, 21, 22, 23):
        allowed, why = sender.pace_allowance(5, datetime(2026, 8, 4, hour, 0, tzinfo=sender.MSK))
        assert allowed == 0, f"в {hour}:00 отправили бы {allowed} — окно нарушено ({why})"
    for hour in (10, 13, 18, 20):
        allowed, _ = sender.pace_allowance(5, datetime(2026, 8, 4, hour, 0, tzinfo=sender.MSK))
        assert allowed >= 1, f"в {hour}:00 внутри окна не отправили ничего"


def test_publisher_sends_approved_posts_at_once_within_the_window():
    """С 14 октября 2026 очередь не размазывается по дню (владелец: «остальные
    посты должны выкладываться как можно быстрее»): в окне пускается все,
    а несколько новых постов разводит пауза GAP_S (20 минут) в цикле отправки —
    ее держит `test_several_approved_posts_go_out_twenty_minutes_apart`."""
    from datetime import datetime
    import importlib, sys as _sys
    _sys.path.insert(0, str(ROOT / "pipeline" / "publish"))
    sender = importlib.import_module("send_telegram")
    at10, _ = sender.pace_allowance(5, datetime(2026, 8, 4, 10, 0, tzinfo=sender.MSK))
    assert at10 == 5
    assert sender.GAP_S == 20 * 60 and sender.RUN_WAIT_S < 60 * 60
    # Ночью — ничего, пустая очередь не заставляет отправлять «хоть что-нибудь».
    assert sender.pace_allowance(5, datetime(2026, 8, 4, 23, 0, tzinfo=sender.MSK))[0] == 0
    assert sender.pace_allowance(0, datetime(2026, 8, 4, 12, 0, tzinfo=sender.MSK))[0] == 0


# ---------- личные уведомления по подпискам ----------

class _Sub:
    """Подписка как ее видит правило: те же три поля, что у SavedFilter."""

    def __init__(self, industry=None, keyword=None, min_amount_mln_rub=None):
        self.industry = industry
        self.keyword = keyword
        self.min_amount_mln_rub = min_amount_mln_rub


def _subs():
    import importlib
    return importlib.import_module("notify_subscribers")


def test_subscription_amount_is_silent_when_the_sum_is_unreadable():
    """Порог суммы не срабатывает на том, чего мы не сумели прочитать.

    Сумма в карточке — свободный текст, и валюту мы не конвертируем: курса в
    базе нет. Прислать письмо «сделка от 500 млн ₽» по карточке «$1,2 млрд»
    значило бы выдать догадку за факт — то же правило «ошибка дороже
    молчания», что у разбора новостей.
    """
    ns = _subs()
    big = _Sub(min_amount_mln_rub=500)
    for unreadable in ("Не раскрыта", "$1,2 млрд", "€800 млн",
                       "несколько млрд ₽ (точно не указана)"):
        assert ns.match_reason(big, {"sum": unreadable, "ind": "ИТ и интернет"}, {}) is None, \
            f"по сумме «{unreadable}» подписка сработала, хотя разобрать ее нельзя"
    assert ns.match_reason(big, {"sum": "8,7 млрд ₽", "ind": "ИТ и интернет"}, {}), \
        "по разобранной сумме подписка не сработала"


def test_subscription_takes_the_lower_bound_of_a_range():
    """Из диапазона берется нижняя граница, а «300+ млн» — тоже нижняя.

    Подписка «от 500 млн» не должна срабатывать на сделке, которая может
    стоить 200: верхняя граница — это чужая оценка сверху, а не цена.
    """
    ns = _subs()
    assert ns.amount_mln_rub("200–550 млн ₽ (по оценке)") == 200.0
    assert ns.match_reason(_Sub(min_amount_mln_rub=500),
                           {"sum": "200–550 млн ₽ (по оценке)"}, {}) is None
    assert ns.match_reason(_Sub(min_amount_mln_rub=100),
                           {"sum": "200–550 млн ₽ (по оценке)"}, {})
    # Значок без единицы — это рубли, а не миллионы: символическая цена в
    # 1 ₽ не должна проходить порог «от 500 млн».
    assert ns.amount_mln_rub("1 ₽") == 1e-6
    assert ns.match_reason(_Sub(min_amount_mln_rub=500), {"sum": "1 ₽"}, {}) is None


def test_subscription_conditions_are_combined_with_and():
    """«Отрасль X и от Y» — это про сделки в X дороже Y, а не две ленты сразу."""
    ns = _subs()
    both = _Sub(industry="ИТ и интернет", min_amount_mln_rub=1000)
    assert ns.match_reason(both, {"ind": "ИТ и интернет", "sum": "8,7 млрд ₽"}, {})
    assert ns.match_reason(both, {"ind": "ИТ и интернет", "sum": "200 млн ₽"}, {}) is None
    assert ns.match_reason(both, {"ind": "Финансы", "sum": "8,7 млрд ₽"}, {}) is None
    # Пустая подписка не подходит ничему: «сообщать обо всем» — не подписка.
    assert ns.match_reason(_Sub(), {"ind": "Финансы", "sum": "8,7 млрд ₽"}, {}) is None


def test_subscription_keyword_looks_at_names_not_at_the_whole_card():
    """Подписка на компанию — про ее сделки, а не про упоминания в пояснении.

    «Сбер» стоит кредитором в десятках чужих карточек. Если искать слово по
    всему тексту, подписчик получит ленту рынка вместо ленты компании.
    """
    ns = _subs()
    sub = _Sub(keyword="Сбер")
    party = {"title": "Сбербанк увеличил долю в Rambler Group", "extra": ""}
    mention = {"title": "«Магнит» купил сеть «Дикси»",
               "extra": "Сделка профинансирована кредитом Сбербанка."}
    assert ns.match_reason(sub, party, {})
    assert ns.match_reason(sub, mention, {}) is None
    # Профиль стороны сделки — тоже имя: половина карточек хранит сторону
    # ссылкой, и поиск только по заголовку их бы не увидел.
    by_profile = {"title": "Покупка 100% оператора связи", "buyer": "sber"}
    assert ns.match_reason(sub, by_profile, {"sber": {"name": "Сбербанк"}})


def test_filter_is_measured_on_the_live_stream_not_on_a_wishlist():
    """Точность меряется на РЕАЛЬНОМ потоке, а не на придуманном списке.

    Первая версия фильтра показывала «95,3% полноты, 0% ложных» — на списке из
    18 тем, написанных руками. На живом потоке 4 августа (2167 записей за сутки,
    113 кандидатов размечены чтением) точность оказалась 35%: правило считало
    сделками «объем торгов на Мосбирже», «курс юаня вырос на копейку», «цена
    Brent ниже $81». Ручной список этого класса ошибок не содержал вовсе.

    Разметка лежит в `live_labels.json` и коммитится: без нее замер
    невоспроизводим, а «стало лучше» — не проверяемое утверждение.
    """
    labels = json.loads((ROOT / "pipeline" / "ingest" / "live_labels.json").read_text(encoding="utf-8"))
    items = labels["items"]
    assert len(items) >= 100, "разметка живого потока подозрительно мала"

    kept = [x for x in items if classify.looks_like_deal(x["title"], x["summary"])]
    deals = [x for x in kept if x["label"] == "deal"]
    junk = [x for x in kept if x["label"] == "no"]
    precision = len(deals) / len(kept)
    assert precision >= 0.70, (
        f"точность на живом потоке упала до {precision:.0%}: "
        f"мусор {[x['title'][:60] for x in junk][:5]}")

    # Полнота важнее точности: пропущенная сделка — это то, ради чего платформа
    # существует, а лишний кандидат всего лишь уходит человеку на решение.
    missed = [x for x in items if x["label"] == "deal"
              and not classify.looks_like_deal(x["title"], x["summary"])]
    assert not missed, f"фильтр перестал видеть настоящие сделки: {[x['title'][:60] for x in missed]}"


def test_exchange_trading_is_not_an_auction():
    """«Торги» по-русски — и продажа с молотка, и биржевые торги.

    Голое слово было САМОЙ частой ложной сработкой живого потока. Но зарезать
    его целиком нельзя: «Роснефть выкупила Саянскхимпласт на торгах» — наш
    профильный случай, а «IPO GloraX на Мосбирже» — размещение. Первая версия
    правила зарубила 16 настоящих карточек базы именно на этих двух словах.
    """
    for junk in ("Объем торгов на СПБ Бирже снизился на 8,7% в июле",
                 "Курс юаня по итогам торгов вторника вырос на 1 копейку",
                 "Рынок акций РФ завершил торги вторника ростом, несмотря на негатив",
                 "Объем торгов на рынках Мосбиржи вырос более чем на 40% в июле"):
        assert not classify.looks_like_deal(junk), f"биржевые торги приняты за сделку: {junk}"
    for deal in ("Роснефть выкупила Саянскхимпласт на торгах за 30,3 млрд рублей",
                 "Росимущество выставило на торги спиртзавод «Амбер Талвис»",
                 "IPO девелопера GloraX (ПАО «Глоракс») на Московской бирже"):
        assert classify.looks_like_deal(deal), f"продажа с торгов не признана сделкой: {deal}"


def test_deal_sign_must_be_in_the_title():
    """Признак сделки ищется в заголовке; текст может только ОТКАЗАТЬ.

    Обзор, дайджест и аналитическая колонка всегда упоминают чужие сделки
    мимоходом. Половина ложных срабатываний живого потока приходила именно
    оттуда: «Российский разработчик получил патент США» прошло из-за «вложил
    $5 млн в» в аннотации, «В Прикамье жителей проинформируют о выборах» — из-за
    «перешла к».
    """
    assert not classify.looks_like_deal(
        "Российский разработчик получил патент США на распознавание документов",
        "Ранее компания вложил $5 млн в развитие направления")
    # Обратное направление: текст не обязан подтверждать заголовок.
    assert classify.looks_like_deal("«Ригла» приобрела аптечную сеть «Здоровый город»", "")


def test_old_deal_is_posted_as_news_about_a_known_deal():
    """Пост про сделку месячной давности не выдает архив за сегодняшний рынок.

    4 августа в канал ушли посты о сделках 26 июня, 15 июня и 1 марта 2025 —
    каждый читался как объявление о свежей сделке. Причина в том, что правило
    смотрело, видел ли карточку КАНАЛ, а не что нового узнали МЫ: у карточки из
    бэклога обогащение дописало источник, и она ушла первым постом.
    """
    from datetime import date
    today = date(2026, 8, 4)
    old = {"id": "x1", "date": "2026-06-26", "title": "Свеза приобрела упаковочный завод",
           "ind": "Фармацевтика", "src": [["Ъ", "http://a/b"]]}
    text = format_post.render(old, {}, updates=["добавлен источник"], today=today)
    assert "Новое о сделке" in text, "старая сделка подана как свежая новость"
    assert "июнь 2026" in text, "не названа дата самой сделки"
    assert "Что стало известно: добавлен источник" in text, "не сказано, что именно добавилось"

    fresh = dict(old, date="2026-08-01")
    fresh_text = format_post.render(fresh, {}, today=today)
    assert "Новое о сделке" not in fresh_text and "Сделка из базы" not in fresh_text, \
        "свежая сделка не должна получать шапку про архив"

    # Год без месяца свежим не считается: не зная месяца, объявлять сделку
    # сегодняшней нельзя.
    assert "Сделка из базы" in format_post.render(dict(old, date="2026"), {}, today=today)
    # …кроме карточки, которую приток завел на этой неделе из свежей новости
    # (5 сентября 2026, «МорТехПром»: день сделки в статье не назван, но
    # новость свежая) — свежесть считается по `added`. Архивная карточка (без
    # from_ingest), давно добавленная или с другим годом под это не попадает.
    ingest = dict(old, date="2026", from_ingest=True, added="2026-08-03")
    assert "Сделка из базы" not in format_post.render(ingest, {}, today=today)
    assert "Сделка из базы" in format_post.render(dict(ingest, added="2026-06-01"), {}, today=today)
    assert "Сделка из базы" in format_post.render(dict(ingest, from_ingest=False), {}, today=today)
    assert "Сделка из базы" in format_post.render(dict(ingest, date="2025"), {}, today=today)
    # Карточка притока с полной датой старше 30 дней — тоже новость, если приток
    # завел ее на этой неделе («МорТехПром»: доля перешла 4 августа, статья —
    # 4 сентября). Давняя сделка (старше полугода) новостью не становится, а
    # без признака притока действует прежнее правило по дате сделки.
    late = dict(old, date="2026-06-20", from_ingest=True, added="2026-08-03")
    assert "Сделка из базы" not in format_post.render(late, {}, today=today)
    assert "Сделка из базы" in format_post.render(dict(late, date="2025-06-20"), {}, today=today)
    assert "Сделка из базы" in format_post.render(dict(late, from_ingest=False), {}, today=today)
    assert format_post.is_fresh(late, today) and not format_post.is_fresh(dict(late, added="2026-06-01"), today)

    # НОВИЗНУ ОБЕЩАЕМ, ТОЛЬКО ЕСЛИ ЕСТЬ ЧТО СКАЗАТЬ. 7 августа в канал ушел пост
    # «Новое о сделке · май 2026» про бизнес-центр «Обсидиан», в котором про
    # новое не было ни слова, — владелец справедливо спросил, что же в нем
    # нового. Ответ: ничего, просто карточка впервые дошла до канала. Обещание
    # новизны без единого нового факта — это обман читателя, пусть и мелкий.
    silent = format_post.render(old, {}, today=today)          # старая, без updates
    assert "Новое о сделке" not in silent, "обещали новое, не сказав ни слова о нем"
    assert "Сделка из базы" in silent and "июнь 2026" in silent
    assert "Публикуем впервые" in silent, "не объяснили, почему сделка июня всплыла сегодня"

    # А дату появления карточки в базе называем, если она известна: это и есть
    # ответ на «почему я вижу это сегодня».
    dated = format_post.render(dict(old, added="2026-08-04"), {}, today=today)
    assert "карточка появилась в «Компасе» 4 августа 2026" in dated


def test_industry_is_read_from_the_deal_itself():
    """Отрасль перестала быть замкнутым кругом.

    Она бралась только у профиля компании, а у новой компании профиля нет и не
    будет, пока карточка не попадет в базу. Из-за этого «пустить» было равно
    нулю ВСЕГДА — даже со снятым тормозом E9 все 113 черновиков живого потока
    упирались в «отрасль не определилась».
    """
    import draft
    assert draft.industry_for("«Ригла» приобрела аптечную сеть «Здоровый город»", {}) == "Фармацевтика"
    assert draft.industry_for("«Дом.РФ» приобрел бизнес-центр «Обсидиан»", {}) == "Недвижимость"
    assert draft.industry_for("«Тантор Лабс» купил права на СУБД «Персей»", {}) == "ИТ и интернет"
    # Молчание — допустимый ответ: выдуманная отрасль хуже пустой.
    assert draft.industry_by_words("«Альфа» купила «Бету»") is None


def test_industry_profile_is_found_in_an_oblique_case():
    """Заголовок после вычитки 13 ноября 2026 зовет предмет в родительном падеже
    («купил 70% "Рестера"»), профиль — в именительном («Рестер»)."""
    import draft
    comps = {"a": {"name": "Рестер", "ind": "Фармацевтика"},
             "b": {"name": "Масленица", "ind": "Пищепром и напитки"},
             "c": {"name": "AT Consulting", "ind": "ИТ и интернет"}}
    assert draft.industry_for("«Фармасинтез» купил 70% «Рестера»", comps) == "Фармацевтика"
    assert draft.industry_for("ЭФКО купил 100% «Масленицы»", comps) == "Пищепром и напитки"
    # Латинское имя не склоняется — ищется как есть.
    assert draft._name_forms("AT Consulting") == ("at consulting",)
    assert draft.industry_for("«Альфа» купила «Рестерию»", {"a": comps["a"]}) is None


def test_industry_rule_is_measured_on_the_base():
    """Словарь отраслей проверяется на 1538 карточках с известной отраслью.

    Замер 4 августа: покрытие 74%, точность 84,5%. Выше согласованности
    собственной разметки правило не прыгнет — «аэропорт» в базе размечен как
    «Транспорт и логистика» 5 раз и как «Порты и инфраструктура» 5 раз.

    13 ноября 2026 покрытие упало до 64,6%: вычитка переписала заголовки
    короче («купил 70% "Рестера"»), и имя предмета в родительном падеже
    перестало совпадать с профилем. Порог не тронут — правило научилось
    падежам (draft._CASE_ENDINGS): покрытие 70,2%, точность 82,8%.
    """
    import draft
    base = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    deals = [d for d in base["deals"] if d.get("ind") and d["ind"] != "Не определена"]
    hit = fired = 0
    for d in deals:
        got = draft.industry_for(str(d.get("title") or ""), base["companies"])
        if not got:
            continue
        fired += 1
        hit += (got == d["ind"])
    coverage, precision = fired / len(deals), hit / max(fired, 1)
    assert coverage >= 0.65, f"покрытие правила отрасли упало до {coverage:.0%}"
    assert precision >= 0.78, f"точность правила отрасли упала до {precision:.0%}"


def test_industry_stem_is_not_found_inside_another_word():
    """Ствол словаря отраслей обязан быть отдельным словом.

    Без границы слова `рудник` совпадал внутри слова «сотрудники», `сельхоз` —
    внутри «Россельхознадзор», `телеком` — внутри «Ростелеком», `edtech` —
    внутри «MedTech». На живом потоке 4 августа (2167 записей) таких
    срабатываний внутри чужого слова было 65, и почти все — «сотрудники» ->
    «ГМК и добыча»: любая новость со словом «сотрудники» получала отрасль
    горнодобычи. На вычищенной базе дефект не виден вовсе, поэтому проверка
    написана по сырым фразам, а не по заголовкам карточек.
    """
    import draft
    for noise in ("сотрудники компании", "Россельхознадзор запретил ввоз",
                  "«Ростелеком» и «Сбер» обсуждают", "ветроэнергетических установок",
                  "MedTech-стартап Checkme", "союз автостраховщиков"):
        assert draft.industry_by_words(noise) is None, noise
    # Составные слова, где ствол стоит вторым, выписаны в словаре явно.
    for phrase, ind in (("завод железобетонных панелей", "Строительство"),
                        ("Окская судоверфь", "Машиностроение"),
                        ("рудник «Пионер»", "ГМК и добыча"),
                        ("телеком-оператор", "Телеком")):
        assert draft.industry_by_words(phrase) == ind, phrase


def test_buyer_is_found_when_the_verb_carries_a_prefix():
    """«Покупает» четыре прогона было невидимым для разбора сторон.

    `\\bкуп…` требует границы слова перед «куп», а в слове «покупает» перед ним
    стоит приставка — границы там нет. Тот же класс, что `^не\\s+раскры\\b` и
    `продавц\\w*`, не совпадающий со словом «Продавец»: правило молчит, а замер
    выглядит законченным. На базе это 40 заголовков с известным покупателем.
    """
    import draft
    assert draft.guess_parties("Selectel покупает облачного провайдера servers.ru")[0] == "Selectel"
    assert draft.guess_parties("VK покупает сеть школ английского языка Ufirst")[0] == "VK"
    # Существительное «покупку» глаголом не считается: «рассматривает покупку»
    # — это слух, а не сделка.
    assert draft.BUY_VERB.search("рассматривает покупку актива") is None


def test_buyer_is_found_when_the_action_is_a_noun():
    """«Закрыла сделку по покупке» — та же покупка, только существительным.

    Ровно так написан заголовок mergers.ru про «Риглу» и «Здоровый город»,
    из-за которого сделка неделю пролежала в очереди «на решение». Служебные
    глаголы берутся ТОЛЬКО завершающие: «изучает возможность покупки» —
    по-прежнему молчание.
    """
    import draft
    buyer, asset, _, _ = draft.guess_parties(
        "Группа «Ригла-Здравсити» закрыла сделку по покупке сети «Здоровый город» "
        "в Воронежской области")
    assert buyer == "«Ригла-Здравсити»" and asset.startswith("сети «Здоровый город»")
    assert draft.guess_parties("Freedom Holding закрыл сделку по покупке TurkishBank") \
        == ("Freedom Holding", "TurkishBank", None, None)
    for rumour in ("Bloomberg: AstraZeneca изучает возможность покупки Bristol Myers Squibb",
                   "ГК Merlion рассматривает покупку производителя техники Kuppersberg"):
        assert draft.guess_parties(rumour)[0] is None, rumour


def test_a_party_is_a_name_not_a_sentence():
    """Кусок обзорной статьи стороной сделки не становится.

    «Пошли в „отказ". Кто и почему продает пункты выдачи Wildberries» — это
    обзор, и «продает» стоит в нем после КОНЦА первого предложения. Если такой
    кусок записать продавцом, в базе появится карточка, у которой сторона
    сделки — заголовок статьи. Границу предложения ищем правилом «точка,
    пробел, заглавная»: список сокращений ненадежен («18,8 млрд руб.»,
    «Fortum B.V.»), а это правило ошибается в безопасную сторону.
    """
    import draft
    assert draft.guess_parties(
        "Пошли в «отказ». Кто и почему продает пункты выдачи заказов "
        "Wildberries в Челябинске")[2] is None
    assert draft._named("новому собственнику") is None
    # …но точка внутри имени концом предложения не считается.
    assert draft._named("Fortum Russia B.V.") == "Fortum Russia B.V."
    assert draft._named("ООО «Дом.РФ»") == "ООО «Дом.РФ»"


def test_survey_and_trading_digest_headlines_are_not_a_party():
    """Доля демографической группы и обстоятельство места — не сторона сделки.

    14 августа ворота пропустили две карточки без единой настоящей сделки:
    «59% россиян покупают книги на маркетплейсах — исследование» (опросная
    статистика, покупателем стояло «59% россиян») и «На Петербургской бирже
    в первом полугодии продали 505 кг серебра» (сводка объема торгов,
    продавцом стояло «На Петербургской бирже в первом полугодии» — предлог
    и обстоятельство места-времени, не имя). Замер по всей базе: НИ ОДИН
    настоящий buyer_name/seller не начинается ни с «N% строчное слово», ни
    с предлога перед словом (0 из 1571 в обоих случаях) — правило ничего не
    стоит.
    """
    import draft
    assert draft._named("59% россиян") is None
    assert draft._named("70% сотрудников") is None
    assert draft._named("На Петербургской бирже в первом полугодии") is None
    assert draft._named("В Курганской области") is None
    # …но доля предмета (после родового слова «акций»/«долей») не задета —
    # это не подлежащее, и `_named` его вообще не видит в такой роли.
    assert draft._named("ПСБ") == "ПСБ"
    assert draft._named("Все ставки против ЦБ") == "Все ставки против ЦБ"
    buyer, asset, seller, _ = draft.guess_parties(
        "59% россиян покупают книги на маркетплейсах — исследование")
    assert buyer is None, buyer
    buyer, asset, seller, _ = draft.guess_parties(
        "На Петербургской бирже в первом полугодии продали 505 кг серебра")
    assert seller is None, seller


def test_headline_label_before_colon_is_not_a_party():
    """«Тема: подробности» — ярлык жанра, а не подлежащее.

    16 августа ворота ПРОПУСТИЛИ «Акции, облигации, паи: как инвестировали
    кандидаты в Госдуму. Инфографика» — не сделку вовсе, а инфографику РБК.
    «как» перед глаголом покупки разобралось «покупателем», обрезанным ровно
    на двоеточии («Акции, облигации, паи: как»): весь кусок до двоеточия —
    тема-ярлык, не имя стороны. Тот же дефект — на «Nikkei: Sony и TSMC…» и
    «МИД РФ: Европа получила…» (атрибуция источника/подлежащее другой
    новости, тоже не сторона нашей сделки). Замер по всей базе: ни один
    настоящий buyer_name/seller не содержит двоеточия (0 из 1574).
    """
    import draft
    assert draft._named("Акции, облигации, паи: как") is None
    assert draft._named("Nikkei: Sony и TSMC") is None
    assert draft._named("МИД РФ: Европа") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "Акции, облигации, паи: как инвестировали кандидаты в Госдуму. Инфографика")
    assert buyer is None, buyer


def test_quote_cut_open_by_a_verb_is_not_a_party():
    """Заголовок-цитата обрывает голову ровно на открывающей кавычке.

    18 августа ворота пропустили «„Не купят — буду деактивировать". Что
    происходит с рынком ПВЗ маркетплейсов» — глагол покупки («купят») стоит
    ВНУТРИ цитаты-крючка, и голова обрезалась на «„Не» — открывающая кавычка
    без единой закрывающей в оставшемся куске. Отличается от вложенных
    названий («ООО «ТД «Нефтетехснаб»» и подобных, держит
    test_no_company_twins и смежные): те не начинаются с самой кавычки, тут
    же кавычка — первый символ. Замер по базе и кэшу притока (11648
    заголовков): 0 настоящих buyer_name/seller начинаются с незакрытой
    кавычки.
    """
    import draft
    assert draft._named("«Не") is None
    assert draft._named("«Компания") is None  # тоже незакрытая — не имя
    assert draft._named('ООО «ТД «Нефтетехснаб»') == 'ООО «ТД «Нефтетехснаб»'
    buyer, asset, seller, _ = draft.guess_parties(
        "«Не купят — буду деактивировать». Что происходит с рынком ПВЗ маркетплейсов")
    assert buyer is None, buyer


def test_negated_verb_is_not_a_completed_transaction():
    """«Не продал» — это НЕ сделка, а отрицание сделки.

    19 августа ворота пропустили «Пашинян не продал абрикосы европейцам:
    как его курс на ЕС замучил фермеров Армении» — SELL_VERB находил
    «продал» и не проверял, что перед ним стоит «не»: продавцом записался
    «Пашинян не» (частица приклеилась к имени), предметом — обрывок
    заголовка после двоеточия. Источник сообщает об ОТСУТСТВИИ продажи, а
    не о сделке. Замер по базе и кэшу притока (14613 заголовков): 3
    заголовка с «не» перед глаголом покупки/продажи/инвестиции, и ни один
    не был бы настоящей сделкой.
    """
    import draft
    assert draft.guess_parties(
        "Пашинян не продал абрикосы европейцам: как его курс на ЕС "
        "замучил фермеров Армении") == (None, None, None, None)
    # Утвердительная форма по-прежнему разбирается.
    b, a, s, _ = draft.guess_parties("Пашинян продал абрикосы европейцам")
    assert b is None and a == "абрикосы европейцам" and s == "Пашинян"


def test_residents_of_a_place_are_not_a_party():
    """«Жители X» — демографическая группа, а не сторона сделки.

    19 августа ворота пропустили «Жители Подмосковья за месяц купили почти
    22 млн кг мяса» — сводку розничных продаж, а не сделку; покупателем
    записался «Жители Подмосковья за месяц». Родня уже исключенной «N%
    демографической группы» («59% россиян покупают...»). Замер: 0 из 1571
    настоящих buyer_name/seller начинаются с «Жител…».
    """
    import draft
    assert draft._named("Жители Подмосковья за месяц") is None
    assert draft._named("Жительница Хабаровского края") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "Жители Подмосковья за месяц купили почти 22 млн кг мяса")
    assert buyer is None, buyer


def test_russians_as_a_group_are_not_a_party():
    """«Россияне купили…» — демонимическая группа, а не сторона сделки.

    21 августа ворота пропустили «Россияне купили в июле рекордные 549
    тыс. подержанных авто» — сводку вторичного рынка авто, а не сделку.
    Родня «Жителей X»; исключение — только форма множественного числа
    демонима («Россиян…»), а не «Россия»/«Российская Федерация», которая
    дважды в базе — законный продавец (приватизационные сделки).
    """
    import draft
    assert draft._named("Россияне") is None
    assert draft._named("Россиян") is None
    assert draft._named("Российская Федерация") == "Российская Федерация"
    buyer, asset, seller, _ = draft.guess_parties(
        "Россияне купили в июле рекордные 549 тыс. подержанных авто: "
        "в топе продаж — машины Lada, Kia и Toyota")
    assert buyer is None, buyer


def test_player_transfer_is_not_ma():
    """Трансфер футболиста — не M&A, даже когда стороны звучат как компании.

    21 августа ворота пропустили «"Динамо" покупает форварда у
    "Индепендьенте"» — язык трансферов и M&A совпадает («купил», «продал»,
    «у»), но предмет здесь — футбольная позиция, а не актив или компания.
    Оба клуба разобрались бы верно как стороны в кавычках — проблема
    именно в предмете. Замер по базе (1565 карточек) и кэшу притока: 0
    настоящих asset начинаются с позиции футболиста.
    """
    import draft
    assert draft.guess_parties(
        '«Динамо» покупает форварда у «Индепендьенте», пишут СМИ'
    ) == (None, None, None, None)
    assert draft.guess_parties(
        'Итальянский клуб продал вратаря российскому «Спартаку»'
    ) == (None, None, None, None)
    # Настоящая M&A с похожим глаголом по-прежнему разбирается.
    b, a, s, _ = draft.guess_parties('Selectel покупает облачного провайдера servers.ru')
    assert b == 'Selectel' and a == 'облачный провайдер servers.ru'


def test_leading_share_does_not_eat_the_start_of_a_longer_word():
    """`LEADING_SHARE` резал ведущее слово («долю», «пакет», «контроль») без
    границы слова — и «контроль» матчился ПРЕФИКСОМ «контрольную», обрезая
    хвост до «ную долю…». Найдено на карточке НМГ/«Комсомольская правда»
    (3 сентября 2026): «НМГ приобретает контрольную долю издательского дома
    «Комсомольская правда»» разбиралось предметом «ную долю издательского
    дома «Комсомольская правда»» — потерянные первые восемь знаков молча
    портили карточку. `\\b` после словесных вариантов чинит это, не трогая
    настоящую числовую форму («25% акций»), где после «%» границы слова нет
    и `\\b` там не сработал бы вовсе.
    """
    import draft
    buyer, asset, seller, _ = draft.guess_parties(
        'НМГ приобретает контрольную долю издательского дома «Комсомольская правда»')
    assert buyer == 'НМГ'
    assert asset == 'контрольная доля издательского дома «Комсомольская правда»'
    # Настоящие ведущие слова по-прежнему режутся.
    buyer, asset, seller, _ = draft.guess_parties('Сбербанк купил долю в ООО «Ромашка»')
    assert asset == 'ООО «Ромашка»'
    buyer, asset, seller, _ = draft.guess_parties('Фонд купил 25% акций компании «Восход»')
    assert asset == '«Восход»'


def test_asset_declaring_no_name_is_not_written_as_a_fact():
    """Этап 9, П4-9: «неназванная брокерская компания» — заявление
    источника, что имени НЕТ, а не имя предмета. Живет заголовком карточки
    «Алор брокер» (g6bf41023) — пост честно печатал «Предмет: неназванная
    брокерская компания» дословным куском заголовка, и партнеры отдельно
    указали именно на это. Стороны, где реальное имя ЕСТЬ рядом с
    «неизвестному покупателю» (это про ПОКУПАТЕЛЯ, не предмет), asset не
    теряют — стирается только когда во всей строке нет ни одного имени."""
    import draft
    buyer, asset, seller, _ = draft.guess_parties(
        '«Алор брокер» купил неназванную брокерскую компанию')
    assert buyer == '«Алор брокер»'
    assert asset is None, asset

    buyer, asset, seller, hint = draft.guess_parties(
        'Auchan продает российский бизнес неизвестному покупателю')
    # До 25 августа «неизвестному покупателю» оставалось приклеенным к
    # предмету, и УЖЕ ПОЭТОМУ вся строка целиком считалась «заявлением об
    # отсутствии имени» (П4-9) и стиралась в None. П1-10 сначала отрезает
    # датив-хвост о ПОКУПАТЕЛЕ («неизвестному покупателю» — buyer=None,
    # hint=None, имени там и правда нет) — а предмет остается тем, чем и
    # был: «российский бизнес», такое же законное значение, как у структурно
    # идентичных карточек Knauf/Heineken (буквальные примеры реальной базы).
    assert asset == 'российский бизнес', asset
    assert buyer is None and hint is None

    # Настоящее имя в предмете — не стирается. До 25 августа рядом с ним
    # оставался еще и хвост про ДРУГУЮ сторону («неизвестному покупателю» —
    # буквальный кусок реальной базы, g01b8b8f6): П1-10 режет однозначный
    # датив-маркер («покупателю») даже без имени после него, поэтому предлог
    # с прилагательным без ролевого маркера остается, а сам маркер уходит.
    buyer, asset, seller, hint = draft.guess_parties(
        'Восток Инвестиции продает 27,4% акций Ozon неизвестному покупателю')
    assert asset and 'Ozon' in asset, asset
    assert 'покупателю' not in asset, asset
    assert hint is None, hint  # «неизвестному» — не имя, подсказывать нечего


def test_farm_club_is_not_ma():
    """«Фарм-клуб» — спортивный термин в СТОРОНЕ сделки, не в предмете.

    21 августа ворота пропустили «Фарм-клуб "Сакраменто" приобрел права на
    Лахина» (РИА со ссылкой на NBA) — резервная команда баскетбольного
    клуба выкупила права на игрока, а не купила компанию. SPORTS_POSITION
    здесь не срабатывает (предмет — «права на Лахина», не футбольная
    позиция); спортивный термин стоит в buyer_name. Замер: 0 из 1565
    настоящих buyer_name/seller начинаются с «Фарм-клуб».
    """
    import draft
    assert draft._named('Фарм-клуб «Сакраменто»') is None
    buyer, asset, seller, _ = draft.guess_parties(
        'Фарм-клуб «Сакраменто» приобрел права на Лахина')
    assert buyer is None, buyer


def test_spot_commodity_purchase_is_not_ma():
    """«Партия СПГ»/«партия нефти» — спотовая закупка товара, не M&A.

    21 августа ворота пропустили «Индия купила партию СПГ по рекордно
    высокой цене» (Lenta.ru со ссылкой на Bloomberg) — государственная
    компания Gail купила груз топлива на споте, а покупателем в заголовке
    стала целая СТРАНА, а не юрлицо. Стороны разобрались бы верно (страна
    выглядит именем), предмет — груз биржевого товара, не компания и не
    доля. Замер: 0 из 1567 настоящих asset в базе начинаются с
    «партия»/«партию» (омоним «Партия «Новые люди»» тоже не встречается в
    этой позиции).
    """
    import draft
    buyer, asset, seller, _ = draft.guess_parties(
        'Индия купила партию СПГ по рекордно высокой цене')
    assert buyer is None, buyer
    # Настоящую M&A-сделку с обычным предметом правило не трогает.
    buyer, asset, seller, _ = draft.guess_parties(
        'Selectel купил облачного провайдера servers.ru')
    assert buyer == 'Selectel', buyer


def test_party_rules_are_measured_on_the_base(base):
    """Правила сторон меряются на выверенных карточках, а не на глаз.

    Замер 5 августа: покупатель 733 попал / 79 ошибся, продавец 306 / 11.
    Большая часть «ошибок» — наша же линейка: «Selectel» против «ООО
    «Селектел»», «Агрохолдинг „Таврос"» против «ГК „Таврос"». Порог держит
    ошибку дешевле молчания: если точность падает, правило стало выдумывать.

    Кампания #122 (13 сентября) связала стороны сделок притока с профилями
    компаний — и `truth` (через `comps.get(buyer).name`) стало КАНОНИЧЕСКИМ
    именем профиля вместо сырого `buyer_name`, а имя профиля не обязано
    дословно повторять текст заголовка («ВК» в заголовке — «VK» в профиле).
    Строгая подстрока этого не видит — родня уже записанного урока «Линейка
    стареет сама, даже если правило не менялось». Чинится не понижением
    порога, а тем же транслитерационным ключом, которым уже проверяется
    «это одна компания» в `link_parties.py`/`test_no_company_twins`: с ним
    точность на этой же базе не падает, а растет (0,855 → 0,867).

    ИСКЛЮЧЕНИЯ (19 сентября 2026, аудит адреса фактов). 61 находка
    ROLE_WRONG/CONTRADICTION (дословная цитата, см. `pipeline/ingest/fixes/
    fix_role_wrong_contradiction_audit_batch1.py`) сняла с `buyer` неверную
    ссылку на материнский бренд/холдинг и записала ПРЯМОЕ юрлицо-покупателя
    — самый частый подкласс ROLE_WRONG, когда заголовок называет узнаваемый
    бренд («Ростелеком», «МТС», «Авито»), а сделку по факту заключила его
    дочерняя структура, в заголовке не упомянутая вовсе («ООО «Солар-ПТ»»,
    «ООО «Стрим»», «КЕХ Екоммерц»). `guess_parties()` не изменилось и по-
    прежнему верно достает бренд из заголовка — просто с этой карточки
    ПРАВИЛЬНЫЙ ответ больше не равен бренду, и `same()` не умеет узнавать в
    бренде родителя проверенного юрлица без `holding`-связи (она заполнена
    не у всех профилей, см. CLAUDE.md «Незавершенное»). Без исключения
    точность падает 0,867 → 0,844 — ниже честного факта, а не работы
    правила. Список закрытый по тому же принципу, что у
    `test_party_name_is_in_the_nominative_case`.
    """
    import draft
    import link_parties
    comps = base["companies"]

    ROLE_WRONG_PARENT_VS_SUBSIDIARY = {
        "gcc232775", "g55f1c662", "gf9b54ee7", "g4444b396", "gadcc1f58",
        "g1d003324", "g63fc05ab", "g6a4b0a2a", "g7ccf80f9", "g9995eb50",
        "gbd5ad233", "g3b9c077a", "g1a6f4fec", "g2b6c37c1", "g3d0699a8",
        "ga5b0724c", "g6f88ab01", "g5607637d", "g47189119", "g184477ed",
        "g200c00b5", "g0dea398b", "g61b33118",
        "ksk",  # «ГК «Дело»» vs «Группа компаний «Дело»» — то же юрлицо, разное сокращение
    }

    def same(a, b):
        norm = lambda s: re.sub(r"[«»\"'’(),.\s]", "", str(s or "")).lower()
        if norm(a) == norm(b) or norm(a) in norm(b) or norm(b) in norm(a):
            return True
        return link_parties.company_key(a) == link_parties.company_key(b)

    hit = miss = 0
    for d in base["deals"]:
        if d["id"] in ROLE_WRONG_PARENT_VS_SUBSIDIARY:
            continue
        guess = draft.guess_parties(str(d.get("title") or ""))[0]
        truth = (comps.get(d.get("buyer")) or {}).get("name") or d.get("buyer_name")
        if not (guess and truth):
            continue
        hit += same(guess, truth)
        miss += not same(guess, truth)
    assert hit >= 700, f"полнота разбора покупателя упала до {hit}"
    assert hit / (hit + miss) >= 0.85, f"точность разбора покупателя {hit/(hit+miss):.0%}"


# ---------- проверка карточки чтением (review.py) ----------

def test_review_refuses_to_write_what_is_not_in_the_source():
    """Читающий переносит факт, а не формулирует его.

    Шаг проверки чтением опасен ровно тем, чем ценен: он позволяет записать в
    базу то, чего правило не увидело. Граница проверяемая — каждая правка несет
    дословную цитату источника, и значение обязано быть из нее выводимо. Тест
    проверяет ЗАЩИТУ, а не таблицу: шесть заведомо неверных правок обязаны
    получить отказ, иначе шаг превращается в канал для выдумки.
    """
    import review
    base = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    cards = {d["id"]: d for d in base["deals"]}
    inds, texts = review.industries(), review.source_texts()
    card = next(iter(cards.values()))
    quote = "Продавцом актива выступала сеть сервисных офисов Business Club."

    bad_fixes = [
        ("имя не из цитаты", dict(field="seller", old=card.get("seller"),
                                  new="Сбербанк", quote=quote)),
        ("год перенесен", dict(field="date", old="2026-08-03", new="2025-05-04",
                               quote="сделка была закрыта 4 мая")),
        ("дня нет в цитате", dict(field="date", old="2026-08-03", new="2026-05-07",
                                  quote="сделка была закрыта 4 мая")),
        ("отрасль без обоснования", dict(field="ind", old=card.get("ind"), new="Медиа",
                                         quote="JPMorgan продал акции «Роснефти»")),
        ("статус без подтверждения", dict(field="status", old=card.get("status"),
                                          new="Не состоялась",
                                          quote="Visa объявила о приобретении BioCatch.")),
    ]
    for name, fix in bad_fixes:
        fix = dict(fix, id=card["id"])
        reasons = review.check(fix, card, texts, base["companies"], inds)
        assert reasons, f"защита пропустила выдумку: {name}"

    # Выдуманная цитата ловится отдельно — но только пока сырье лежит на диске.
    if texts:
        made_up = dict(id=card["id"], field="seller", old=card.get("seller"),
                       new="Business Club",
                       quote="Продавцом выступил Business Club, сумма 900 млн рублей.")
        assert review.check(made_up, card, texts, base["companies"], inds)


def test_site_visible_matches_the_frontend_rule():
    """`review.site_visible()` обязана совпадать с `isDealShownOnSite()` из
    static/index.html — иначе замер очереди чтения снова примет архивные
    карточки 2017-2021 (191 из 197 «непрочитанных» 18 августа) за настоящую
    очередь, как уже однажды случилось."""
    import review
    assert review.site_min_year() == 2022
    assert review.site_visible({"date": "2022-01-01"}) is True
    assert review.site_visible({"date": "2021-12-31"}) is False
    assert review.site_visible({"date": "2017-05-03"}) is False
    assert review.site_visible({"date": "unknown"}) is True
    assert review.site_visible({}) is True


def test_review_flags_cash_in_and_unlinked_party_without_blocking():
    """Подсказки review.py (18-19 августа, уроки ПСБ/«Атом» и «М.видео») —

    не блокируют запись, но обязаны сработать на всех сигналах, что нашли на
    живых карточках: допэмиссия в тексте при типе, который не «Инвестиция»
    (сначала проверялось только type==M&A — «М.видео» имела другой неверный
    тип и проскочила); сторона текстом, для которой уже есть профиль с точно
    таким именем; продавец текстом совпадает с предметом сделки (компания не
    может продавать саму себя). Проверено и на честном случае: карточка без
    этих признаков не получает подсказок — иначе консоль, куда валят все,
    быстро перестанут читать.
    """
    import review
    companies = {"gdc4235da": {"name": "Банк «Траст»"}, "g444cac01": {"name": "М.Видео"}}

    cash_in_card = dict(type="M&A", seller=None, seller_id=None,
                         extra="Пакет выкуплен в рамках дополнительной эмиссии за денежные средства.")
    hints = review.advisories(cash_in_card, companies)
    assert any("cash-in" in h or "Инвестиция" in h for h in hints), "не поймали допэмиссию под видом M&A"

    wrong_type_card = dict(type="Финансирование · структурная сделка", seller="ПАО «М.видео»", seller_id=None,
                            target="g444cac01",
                            asset="дополнительный выпуск обыкновенных акций ПАО «М.видео» по закрытой подписке")
    hints = review.advisories(wrong_type_card, companies)
    assert any("cash-in" in h or "Инвестиция" in h for h in hints), \
        "не поймали допэмиссию под видом НЕ-M&A типа (карточка «М.видео»)"
    assert any("продавцом самой себя" in h for h in hints), \
        "не поймали продавца, совпадающего с предметом сделки"

    unlinked_card = dict(type="M&A", seller="Банк «Траст»", seller_id=None)
    hints = review.advisories(unlinked_card, companies)
    assert any("gdc4235da" in h for h in hints), "не поймали продавца текстом при готовом профиле"

    clean_card = dict(type="M&A", seller="Частное лицо, имя не раскрыто", seller_id=None,
                       extra="Сделка закрыта, сумма не раскрывается.")
    assert review.advisories(clean_card, companies) == [], "честная карточка не должна получать подсказок"


def _queue_is_a_stale_copy():
    """Очередь взята из запасной копии (GitHub): она отстает от таблицы правок до трех
    часов, и каждый коммит притока краснел (24–25 декабря 2026). Карточки очереди там не
    сверяем — это делает та же проверка перед push, где очередь живая."""
    return os.environ.get("COMPASS_QUEUE_FROM_SNAPSHOT") == "1"


def test_review_table_is_applied_and_not_pending(base):
    """Таблица правок применена: сухой прогон обязан быть пустым.

    Если правка осталась непримененной, `old` в таблице совпадет с тем, что в
    базе, и следующий прогон запишет ее повторно — либо, что хуже, таблица
    начнет расходиться с базой и молча копить отказы.
    """
    import review
    # СМОТРЕТЬ НАДО ТУДА ЖЕ, КУДА ПИШЕТ САМ СКРИПТ. С 5 августа promote кладет
    # прошедшую ворота карточку не в базу, а в static/data/pending.json, и
    # review.py правит оба множества (он их так и читает). Тест же знал только
    # базу — и первая же правка к карточке, ждущей решения основателей, роняла
    # его с «карточки нет в базе», хотя ее там и не должно быть. Тот же класс,
    # что «проверка „чем дополнить" не должна быть уже, чем карточка».
    cards = {d["id"]: d for d in base["deals"]}
    pending_file = ROOT / "static" / "data" / "pending.json"
    stale = _queue_is_a_stale_copy()
    if pending_file.exists() and not stale:
        cards.update({c["id"]: c for c in
                      json.loads(pending_file.read_text(encoding="utf-8"))["cards"]})
    for fix in review.FIXES:
        card = cards.get(fix["id"])
        if stale and not card:
            continue
        assert card, (f"карточки {fix['id']} нет ни в базе, ни в очереди "
                      f"предпросмотра — правку надо снять вместе с карточкой")
        # `src` дописывается в список, а не присваивается, поэтому «применено ли»
        # знает сам скрипт: сравнивать поле со значением правки тут нельзя.
        # `companies` нужен, чтобы узнать имя покупателя, переехавшее из
        # `buyer_name` в ссылку на профиль (link_parties, 11 сентября 2026).
        assert review.already_applied(fix, card, base["companies"]), (
            f"{fix['id']}.{fix['field']}: правка из таблицы не применена к базе")


def test_gate_sees_cards_waiting_in_the_preview_queue(base):
    """Очередь модерации — это тоже уже описанные сделки.

    С 5 августа прошедшая ворота карточка ложится не в базу, а в pending.json и
    ждет решения основателей. Индекс дублей при этом строился по одной базе —
    и второй прогон в те же сутки (перезапуск рутины, ручная проверка) снова
    пропускал те же черновики: 6 августа так задвоились бы 10 карточек из 11, а
    в группу ушли бы те же карточка и пост под новыми id. Тест держит границу с
    двух сторон: без очереди в индексе черновик проходит, с очередью — отвергнут
    как дубль. Односторонняя проверка пропустила бы правило, которое отвергает
    вообще все.
    """
    import promote
    import match as matcher
    inds = promote.industries()
    # Имя вымышленное нарочно: тест держал буквальную сделку из pending.json
    # («Нейропоток»/Frozella) на день, когда она реально лежала только в
    # очереди, — а 6 августа владелец ее одобрил, и она переехала в базу.
    # Премиса «в базе такой сделки нет» тут же стала ложной не из-за дефекта
    # ворот, а из-за того, что тест был завязан на реальные данные, которые
    # меняются. Вымышленное имя не столкнется с базой никогда.
    draft = {
        "title": "«Ромашка-Тест» выкупила линию по производству тестовых "
                 "виджетов под брендом Плейсхолдер",
        "date": "2026-08-05", "status": "Закрыта", "type": "M&A",
        "ind": "Пищепром и напитки", "buyer_name": "«Ромашка-Тест»",
        "asset": "линию по производству тестовых виджетов под брендом Плейсхолдер",
        "src": [["web:kommersant.ru", "https://www.kommersant.ru/doc/0000000-test-fixture"]],
    }
    dup = "уже есть"

    idx = matcher.index_base(base["deals"], base.get("companies"),
                             base.get("match_keys"))
    bad, _ = promote.check(draft, base, idx, inds)
    assert not any(dup in r for r in bad), (
        "в базе такой сделки нет — отвергать как дубль нечему: %s" % bad)

    queued = [dict(draft, id="pending-1")]
    idx_with_queue = matcher.index_base(base["deals"] + queued,
                                        base.get("companies"),
                                        base.get("match_keys"))
    bad_again, _ = promote.check(draft, base, idx_with_queue, inds)
    assert any(dup in r for r in bad_again), (
        "черновик, уже лежащий в очереди предпросмотра, прошел ворота второй раз")

    # А ЭТО — ПРОВОДКА, А НЕ МЕХАНИЗМ. Проверка выше собирает индекс руками и
    # потому переживет откат правки в promote.main: она доказывает, что дубль
    # ЛОВИТСЯ, но не то, что очередь вообще доходит до индекса. Смотрим, из чего
    # main строит индекс на самом деле.
    seen = []
    real_index_base = matcher.index_base
    with tempfile.TemporaryDirectory() as tmp:
        drafts_dir = Path(tmp) / "drafts"
        drafts_dir.mkdir()
        (drafts_dir / "2026-08-06.json").write_text(
            json.dumps({"drafts": [draft]}, ensure_ascii=False), encoding="utf-8")
        pending_file = Path(tmp) / "pending.json"
        pending_file.write_text(json.dumps({"cards": queued}, ensure_ascii=False),
                                encoding="utf-8")
        old = (promote.DRAFTS, promote.PENDING, matcher.index_base)
        try:
            promote.DRAFTS, promote.PENDING = str(drafts_dir), str(pending_file)
            matcher.index_base = lambda deals, *a, **k: (
                seen.append([d.get("id") for d in deals]) or real_index_base(deals, *a, **k))
            promote.main(write=False)
        finally:
            promote.DRAFTS, promote.PENDING, matcher.index_base = old
    assert seen and "pending-1" in seen[0], (
        "promote.main строит индекс дублей без очереди предпросмотра — "
        "повторный прогон заведет те же карточки заново")


def test_gate_remembers_a_card_discarded_by_source_url(capsys):
    """Выкинутая карточка не должна возвращаться под новым id.

    11 августа draft-файл с прошлого дня (промоут перечитывает ВСЕ файлы
    партии на каждом прогоне, а старые никто не чистит) принес тот же
    черновик, что владелец накануне выкинул («RTP Global/Ahead Health»,
    тот же адрес t.me/rusven/7641) — карточка получила новый id и снова
    ушла на решение владельца, хотя решение уже было. Причина: `discard`
    снимал карточку из pending.json, но не оставлял памяти нигде — та же
    болезнь, что raw_titles/decided_raw для сырья решают на уровне
    черновика, а не уже прошедшей ворота карточки. `approve.py` теперь
    пишет `discarded_urls` при вердикте `discard`, `promote.py` фильтрует
    по нему ДО проверки на дубль (см. `test_gate_sees_cards_waiting_in_the_preview_queue`
    для дублей внутри одного прогона — это соседний, но другой случай:
    там очередь еще жива, здесь она уже опустела)."""
    import promote
    marker_title = "«Ромашка-Тест» снова инвестировала в стартап Виджет"
    draft = {
        "title": marker_title,
        "date": "2026-08-05", "type": "Инвестиция", "ind": "ИТ и интернет",
        "buyer_name": "«Ромашка-Тест»", "asset": "стартап Виджет",
        "src": [["tg:test", "https://t.me/test-channel/999"]],
    }
    with tempfile.TemporaryDirectory() as tmp:
        drafts_dir = Path(tmp) / "drafts"
        drafts_dir.mkdir()
        (drafts_dir / "2026-08-05.json").write_text(
            json.dumps({"drafts": [draft]}, ensure_ascii=False), encoding="utf-8")
        pending_file = Path(tmp) / "pending.json"
        pending_file.write_text(json.dumps({"cards": []}, ensure_ascii=False),
                                encoding="utf-8")
        state_file = Path(tmp) / "moderation_state.json"
        state_file.write_text(json.dumps({
            "decided_raw": {}, "sent_raw": [], "raw_titles": {},
            "discarded_urls": {"https://t.me/test-channel/999":
                                {"id": "gold1", "title": "старое решение"}},
        }, ensure_ascii=False), encoding="utf-8")
        old = (promote.DRAFTS, promote.PENDING, promote.STATE)
        try:
            promote.DRAFTS, promote.PENDING, promote.STATE = (
                str(drafts_dir), str(pending_file), str(state_file))
            promote.main(write=False)
        finally:
            promote.DRAFTS, promote.PENDING, promote.STATE = old
    out = capsys.readouterr().out
    assert "Черновиков: 0" in out, (
        "черновик с адресом уже выкинутой карточки не отфильтрован до счета: %s" % out)
    assert marker_title not in out, (
        "черновик с адресом уже выкинутой карточки прошел ворота повторно: %s" % out)


def test_gate_holds_a_deal_with_no_russian_connection(base):
    """Платформа — про российский рынок, и поток приносит чужие сделки.

    3 августа ворота пропустили «Visa купила BioCatch» (США — Израиль) и
    американский Smallest.ai. Признак измерен на 1551 карточке базы: подтвердить
    российский рынок он не может у 4 (0,26%), и лишь ДВЕ из них действительно
    чужие — остальные наши, просто написаны латиницей («MTS StartUp Hub»).
    Поэтому это «на решение», а не отказ: терять сделку молча дороже, чем
    показать четыре карточки человеку за три года.
    """
    import promote
    names = promote.profile_names(base["companies"])
    for foreign in ("Visa купила BioCatch за $2,4 млрд для защиты от кибермошенничества",
                    "TotalEnergies купит у Shell европейские активы в Европе",
                    "Bloomberg: AstraZeneca изучает возможность покупки Bristol Myers Squibb",
                    # 14 августа: «ЦБ» само по себе законное доказательство
                    # (см. ниже, «ВТБ»/акроним), но «ЦБ Кореи» — родительный
                    # падеж чужой страны сразу после аббревиатуры превращает
                    # ее в голову ИНОСТРАННОГО учреждения того же типа, а не
                    # в наш регулятор.
                    "ЦБ Кореи впервые за 13 лет купил активы, связанные с золотом",
                    # 15 августа: обе карточки о продаже доли в «Ливерпуле»
                    # прошли ворота — «Ливерпуле»/«Ливерпуля» (транслитерация
                    # футбольного клуба/города в кавычках) и «Джеффа»/«Безоса»
                    # в косвенном падеже засчитывались за российское имя
                    # собственное. Сделка полностью британская.
                    "Консорциум с участием Джеффа Безоса договорился о покупке доли в «Ливерпуле»",
                    "Консорциум Безоса приобрел 30% акций «Ливерпуля»",
                    # «Информационного» (родительный падеж «информационный») —
                    # обычное прилагательное-описание типа учреждения, а не
                    # имя; все название учреждения нероссийское (НАТО, ЕС).
                    "Грузинские власти продали с аукциона здание Информационного центра НАТО и ЕС",
                    # 18 августа: «Саудовская BinDawood купила обанкротившийся
                    # сырный завод E-Piim в Эстонии» — «Эстонии» прошло как
                    # имя собственное; сделка полностью саудовско-эстонская.
                    "Саудовская BinDawood купила обанкротившийся сырный завод E-Piim в Эстонии",
                    # Родня «„Не купят — буду деактивировать". Что происходит
                    # с рынком ПВЗ маркетплейсов» (18 августа) без самого ПВЗ
                    # (легитимной аббревиатуры «пункт выдачи заказов», она
                    # сама по себе — российский маркер): цитата-крючок в
                    # кавычках («Не» — первое слово) и «Что» (начало
                    # предложения после закрывающей кавычки) оба ловились как
                    # имя собственное кириллицей.
                    "«Не купят». Что происходит с рынком гаджетов",
                    # 18 августа: «Первый серийный электромобиль Ferrari Luce
                    # продали на аукционе за $40 млн» — после починки суммы
                    # (см. test_amount_does_not_cross_a_sentence_boundary,
                    # родственный класс в match.amount) карточка держалась на
                    # профиле базы «Первый» (девелопер, семья основателя
                    # «Марии-Ра») — слово встретилось в тексте как порядковое
                    # числительное, а не имя компании. Сделка — американский
                    # аукцион коллекционного автомобиля, к России отношения
                    # не имеет.
                    "Первый серийный электромобиль Ferrari Luce продали на аукционе "
                    "за $40 млн — в 63 раза дороже стартовой цены модели",
                    # 21 августа: «Марк Цукерберг приобрел старинный замок
                    # Странкалли в Ирландии» — «Цукерберг» уже исключен
                    # (NOT_RUSSIAN_PERSON), но следующим кандидатом прошло
                    # «Странкалли» (замок), а после его исключения — сама
                    # «Ирландия», которой не было в NOT_RUSSIAN_PLACE.
                    "Марк Цукерберг приобрел старинный замок Странкалли в Ирландии",
                    # 17–18 сентября 2026, третий день с одной и той же
                    # историей у разных изданий: Тодд Бели и Марк Уолтер
                    # продали долю в лондонском «Челси» Clearlake Capital
                    # Group. «Челси» (клуб, родня «Ливерпуля»), «Бели» и
                    # «Тодд» (фамилия и имя продавца) снимались по одному —
                    # та же конструктивная неполнота списков, что и у
                    # Цукерберга/Странкалли/Ирландии.
                    "Тодд Бели продал свою долю в «Челси»",
                    "Американский предприниматель Тодд Бели продал свою долю в клубе «Челси»",
                    # Тот же час, четвертый кандидат: британский телеведущий
                    # распродает личную коллекцию машин через британский
                    # аукционный дом — ни одного российского признака, кроме
                    # транслитерированного имени «Джереми».
                    "Экс-ведущий Top Gear Джереми Кларксон продаст три авто из своей коллекции",
                    # 7 ноября 2026: «Медиахолдинг Fox закрыл сделку по покупке
                    # за $22 млрд производителя ТВ-приставок Roku» прошло
                    # ворота по «ТВ» — бытовое сокращение «телевизор», а не
                    # аббревиатура российского учреждения («ФАС»/«ЦБ»).
                    # Сделка целиком американская.
                    "Медиахолдинг Fox закрыл сделку по покупке за $22 млрд "
                    "производителя ТВ-приставок Roku"):
        assert promote.russian_evidence({"title": foreign}, names) is None, foreign
    # Кириллица в ПРОЗЕ заголовка доказательством не является — она есть и у
    # «Visa купила BioCatch». Считаются только имена собственные и маркеры.
    for ours in ("ЭТМ приобрел АВС Электро",
                 "«Лента» покупает розничную сеть «Молл» в Челябинской области",
                 "ВТБ создает агрохолдинг на базе национализированных сельхозактивов",
                 "Mars продает завод соусов в Луховицах"):
        assert promote.russian_evidence({"title": ours}, names), ours


def test_russian_evidence_rule_is_measured_on_the_base(base):
    """Правило прогоняется по УЖЕ ЛЕЖАЩИМ данным: сколько своих же оно отвергает.

    Фильтр на вход, отвергающий заметную долю собственной базы, требует от
    новых сделок того, чего мы сами не делали. Порог 1% выбран по замеру:
    5 августа правило не смогло подтвердить российский рынок у 4 карточек
    из 1551 (0,26%).
    """
    import promote
    names = promote.profile_names(base["companies"])
    unproven = [d for d in base["deals"] if not promote.russian_evidence(d, names)]
    share = len(unproven) / len(base["deals"])
    assert share <= 0.01, (
        f"правило не подтверждает российский рынок у {share:.1%} собственной базы: "
        + "; ".join(str(d.get("title"))[:60] for d in unproven[:5]))


def test_common_word_profile_name_is_not_a_market_signal(base):
    """Профиль компании, названный обычным словом, не годится в маркер рынка.

    18 августа «Первый серийный электромобиль Ferrari Luce продали на
    аукционе за $40 млн» (RM Sotheby's, США — ни одной российской стороны)
    прошло ворота через профиль базы «Первый» (девелопер, семья основателя
    «Марии-Ра»): слово встретилось как порядковое числительное, а не имя
    компании. Замер: без «первый» в списке ни одна карточка базы не теряет
    единственного доказательства (0 из 1562) — у всех, кому эта компания
    реально сторона, есть и другой признак.
    """
    import promote
    names = promote.profile_names(base["companies"])
    assert "первый" not in names
    d = {"title": "Первый серийный электромобиль Ferrari Luce продали на "
                   "аукционе за $40 млн — в 63 раза дороже стартовой цены модели",
         "asset": "на аукционе",
         "seller": "Первый серийный электромобиль Ferrari Luce"}
    assert promote.russian_evidence(d, names) is None


def test_sum_prefers_the_earlier_currency_in_the_sentence():
    """Первая по тексту сумма — цена сделки, а не ее конвертация в скобках.

    18 августа «...продали на аукционе за $40 млн (около 3,38 млрд рублей)»
    (аукцион Ferrari, RM Sotheby's) бралась не первично названная сумма
    ($40 млн), а рублевая конвертация в скобках — `SUM_RE` (число ПЕРЕД
    словом-валютой) проверялся раньше `SUM_RE_PRE` (число ПОСЛЕ значка $/€)
    безусловно, а не по тому, какое совпадение раньше по тексту. Заодно
    чинит независимый случай: «Alibaba продала игровое подразделение за
    $1,5 млрд» в потоке рядом с чужой рублевой цифрой из соседней новости
    («...сумма составляет 15 тыс. ₽») — раньше бралась чужая цифра.
    """
    import draft
    assert draft.guess_sum(
        "Первый серийный экземпляр продали на аукционе RM Sotheby's за "
        "$40 млн (около 3,38 млрд рублей).") == "$40 млн"
    assert draft.guess_sum("12 млн ₽ (примерно $150 тыс.)") == "12 млн ₽"


def test_packaging_is_its_own_industry(base):
    """Упаковка — отдельная отрасль, и это следствие замера, а не вкуса.

    До 5 августа отрасли «Производство тары» не было, и 14 карточек про упаковку
    лежали в ЧЕТЫРЕХ разных: «Химия и удобрения» 6, «Пищепром и напитки» 4,
    «Потребительские товары» 2, «Фармацевтика» 1. Разнобой был не небрежностью
    разметчика, а признаком нехватки категории: сделка про завод упаковки
    попадала то в химию (из чего сделана), то в пищепром (что в нее кладут), то
    в потребительские товары (кто в итоге покупает).

    Граница проведена по продукту: производит саму упаковку — сюда; сырье и
    краски ДЛЯ упаковки, а также переработка отходов упаковки обратно в сырье —
    остаются химией.
    """
    import draft
    for phrase in ("выпускает в Уфе пластиковую упаковку",
                   "Центр фармацевтической упаковки",
                   "три завода по производству упаковки",
                   "производство тары для агрохимии",
                   "производителя БОПП-пленки Manucor",
                   "гофрокартонный комбинат"):
        assert draft.industry_by_words(phrase) == "Производство тары", phrase
    # Сырье и переработка отходов — не тара.
    assert draft.industry_by_words("завод по переработке пластика") == "Химия и удобрения"
    # Настоящий пищепром правило не забирает.
    assert draft.industry_by_words("молочный комбинат") == "Пищепром и напитки"
    assert draft.industry_by_words("хлебозавод в Подмосковье") == "Пищепром и напитки"
    # «Тара» не должна ловиться внутри «миноритарный», «санитарный»,
    # «депозитарный» — та же болезнь, что `рудник` в слове «сотрудники».
    assert draft.industry_by_words("миноритарный акционер") is None
    assert draft.industry_by_words("санитарная авиация") is None
    # «Депозитарные расписки» — это рынок ценных бумаг, но никак не тара.
    assert draft.industry_by_words("депозитарные расписки") == "Рынок ценных бумаг"

    # Отрасль объявлена в интерфейсе и реально используется: значение, которым
    # не помечено ничего, — непроверенный код (урок про «Не определена»).
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert '"Производство тары"' in html
    used = [d for d in base["deals"] if d.get("ind") == "Производство тары"]
    assert len(used) >= 10, f"отраслью помечено всего {len(used)} карточек"


def test_fish_industry_word_ignores_surnames_and_places():
    """«рыб» голым стволом не годится — измерено на живом потоке 21 августа.

    Карточка «Русская рыбная компания» / «Морская миля» (почасовой приток,
    21 августа) прошла ворота с ind=«Не определена»: словарь отраслей вообще
    не знал слова про рыбу и морепродукты. Первая попытка добавить голый
    ствол «рыб» без правой границы слова дала бы 11 ложных срабатываний на
    том же дне живого потока — фамилии («Рыбакина», «Рыбальченко»,
    «Рыбалкин», «Рыбальского») и топоним («Рыбинске») начинаются с тех же
    букв. Правило держит явные формы существительного с правой границей
    (рыба/рыбы/рыбу/рыбой/рыбе) и стволы с суффиксом, где границы не нужно
    (рыбн, рыболовств, рыбхоз, рыбозавод, рыбоперераб, рыбопромышленн,
    морепродукт).
    """
    import draft
    assert draft.industry_by_words("дистрибуторов рыбы и морепродуктов") == "Пищепром и напитки"
    assert draft.industry_by_words("рыбная продукция") == "Пищепром и напитки"
    assert draft.industry_by_words("рыболовство северного бассейна") == "Пищепром и напитки"
    for phrase in ("Елена Рыбакина выиграла турнир",
                   "Светлана Рыбальченко",
                   "в Рыбинске открылся завод",
                   "Иван Рыбалкин",
                   "Рыбальского осудили"):
        assert draft.industry_by_words(phrase) is None, phrase


def test_same_story_from_two_outlets_is_one_console_message(base):
    """Одна новость в двух изданиях — одно сообщение в группу, не два.

    6 августа «аукцион по Рижскому вокзалу не состоялся» пришел из «Ведомостей»
    и «Коммерсанта» двумя одинаковыми сообщениями — владельцу пришлось решать
    дважды. Второй черновик с тем же названием в кавычках помечается
    `dup_in_batch` и в группу не идет, но в hold-файле остается.
    """
    import promote
    hold_files = sorted(Path("data/inbox/hold").glob("2026-08-*.json"))
    assert hold_files, "нет hold-файла для проверки"
    drafts = json.loads(hold_files[-1].read_text(encoding="utf-8"))["drafts"]
    dups = [d for d in drafts if d.get("dup_in_batch")]
    # Свойство машинное, а не про конкретную сделку: у каждого помеченного
    # дубля обязан существовать «оригинал» с общим названием в кавычках,
    # который в группу ушел (не помечен).
    import match as matcher
    for dup in dups:
        names = matcher.quoted(str(dup.get("title")))
        twin = [d for d in drafts if not d.get("dup_in_batch")
                and matcher.quoted_common(matcher.quoted(str(d.get("title"))), names)]
        assert twin, f"{dup.get('draft_id')}: помечен дублем, а оригинала нет"


def test_raw_console_remembers_the_news_not_the_draft_id(monkeypatch):
    """«Не сделка» и «уже показывали» помнятся по ЗАГОЛОВКУ, не по draft_id.

    Одна и та же новость назавтра приходит с новым draft_id: Рижский вокзал
    партнер выкидывал трижды за два дня, «издание Гоголя» и Atomic dohaeris
    показались в консоли повторно. Память по id помнит прогон, память по
    заголовку — новость.
    """
    import promote
    import send_drafts
    drafts = [
        {"draft_id": "d-new-1", "title": "РЖД снова выставила Рижский вокзал на торги",
         "hold_reasons": ["не установлен предмет сделки"]},
        {"draft_id": "d-new-2", "title": "Совершенно новая сделка про завод",
         "hold_reasons": ["не установлен предмет сделки"]},
    ]
    state = {"decided_raw": {}, "sent_raw": [],
             "raw_titles": {promote.raw_key(drafts[0]["title"]): "drop"}}
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: state)
    plan, _p, _s, _deferred, _postponed, _foreign, _unread, _unaccepted, _unread2 = send_drafts.build_plan()
    raw_titles = [item.get("title") for _t, _kb, (kind, item, _m) in plan if kind == "raw"]
    assert drafts[1]["title"] in raw_titles
    assert drafts[0]["title"] not in raw_titles, \
        "новость, выкинутая по заголовку, показана снова под новым draft_id"


def test_raw_console_skips_news_a_card_was_already_built_from(monkeypatch):
    """6 октября 2026: «Печерский вошел в капитал „Каро“» (Mergers.ru) ушел
    владельцу «сомнительной» новостью через минуту после готовой карточки
    g0710e7a1, собранной по той же новости, — и он второй раз нажал «Это
    сделка». Адрес, который уже стоит в источниках карточки или там, где о
    сделке узнали (`discovery_src`), сырьем в консоль не идет."""
    import send_drafts
    url = "https://mergers.ru/news/Soosnovatel-ADG-Group-Grigorij-Pecherskij-voshel-v-kapital-kinoseti-Karo-87611"
    drafts = [
        {"draft_id": "d61744613", "title": "Сооснователь ADG Group Григорий Печерский вошел в капитал киносети «Каро»",
         "src": [["web:mergers.ru", url]], "hold_reasons": ["не установлен предмет сделки"]},
        {"draft_id": "d-other", "title": "Совершенно другая новость про завод",
         "src": [["web:x", "https://x.example/1"]], "hold_reasons": ["не установлен предмет сделки"]},
    ]
    card = {"id": "g0710e7a1", "title": "Печерский вошел в капитал киносети «Каро»", "date": "2026-10-06",
            "src": [["Ведомости", "https://www.vedomosti.ru/media/articles/2026/10/05/1234489"]],
            "discovery_src": [["Mergers.ru", url]], "draft_sent": True, "post_draft_sent": True}
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": [card]})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: {"decided_raw": {}, "sent_raw": []})
    plan, *_rest = send_drafts.build_plan()
    raw_ids = [item.get("draft_id") for _t, _kb, (kind, item, _m) in plan if kind == "raw"]
    assert raw_ids == ["d-other"]


def test_raw_like_a_card_waits_for_intake_then_goes_to_the_console(monkeypatch, tmp_path):
    """30 октября 2026, владелец: «если совпадает — убедиться, не этап ли это
    другой сделки и не нужно ли обогатить сделку; если нет — в консоль».
    Раньше новость, похожая на заголовок карточки, помечалась дублем и
    исчезала, и приток ее уже не видел. Теперь: повтор решенной новости —
    выбрасывается; похожесть на карточку — ждет притока ENRICH_WAIT_H часов и
    потом идет в консоль. С 6 ноября 2026 — не «сомнительной», а конкретным
    предложением «к карточке … добавить: источник» (card_news.py); без адреса
    предлагать нечего — тогда, как раньше, сырьем с подсказкой."""
    import send_drafts
    from datetime import datetime, timedelta, timezone
    drafts = [
        {"draft_id": "d-card", "title": "Путин: турецкие компании готовы выкупить часть пакета в проекте АЭС «Аккую»",
         "src": [["РБК", "https://www.rbc.ru/akkuyu-1"]],
         "hold_reasons": ["не установлен предмет сделки"]},
        {"draft_id": "d-nourl", "title": "Турецкие компании готовы выкупить часть пакета в проекте АЭС «Аккую», заявил Путин",
         "hold_reasons": ["не установлен предмет сделки"]},
        {"draft_id": "d-again", "title": "«Алроса» выставила на аукцион 49% акций ГМК «Тимир»",
         "hold_reasons": ["не установлен предмет сделки"]},
    ]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    base = {"companies": {}, "deals": [{"id": "g1111aaaa", "date": today,
             "title": "Путин заявил о готовности турецких компаний выкупить долю в АЭС «Аккую»"}]}
    state = {"decided_raw": {"d-old": "drop"}, "sent_raw": [],
             "raw_titles": {}}
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": []})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: state)
    monkeypatch.setattr(send_drafts.promote, "known_raw_titles",
                        lambda *a, **k: ["АЛРОСА продает почти половину акций ГМК «Тимир» на торгах"])
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(send_drafts, "DATA", str(data))

    plan, _p, st, *_ = send_drafts.build_plan()
    assert [i.get("draft_id") for _t, _k, (kind, i, _m) in plan if kind == "raw"] == []
    assert st["decided_raw"].get("d-again") == "auto-drop"          # повтор решенной новости
    assert "d-card" not in st["decided_raw"]                         # не выброшена: ждет притока
    assert st["card_news"]["d-card"]["deal_id"] == "g1111aaaa"
    assert st["card_news"]["d-card"]["outcome"] == "read"
    assert not [k for _t, _k, (k, _i, _m) in plan if k == "offer"]

    # три часа спустя приток так ничего и не решил — решается само, без вопроса
    # владельцу (6 ноября 2026): название карточки («Аккую») в новости есть —
    # повтор, снята с причиной.
    for key in ("d-card", "d-nourl"):
        st["card_news"][key]["since"] = (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat()
    plan, _p, st, *_ = send_drafts.build_plan()
    assert not [k for _t, _k, (k, _i, _m) in plan if k == "offer"]
    assert st["card_news"]["d-card"]["outcome"] == "same"
    assert st["decided_raw"].get("d-card") == "enrich:g1111aaaa"


def test_weak_match_with_other_quoted_names_is_a_new_deal():
    """6 ноября 2026: пермский ЖК «Сибирский квартал» предложили владельцу
    дописать к ДЦ «Волна» — общими были «Перми» и «продают». Разные названия в
    кавычках — разные объекты: новость идет как новая сделка, без вопроса."""
    import card_news
    base = {"companies": {}, "deals": [{"id": "g4e184429", "date": "2026-11-03", "status": "Обсуждается",
            "title": "В Перми продают здание делового центра «Волна» за 400 млн рублей",
            "asset": "здание делового центра «Волна»", "src": [["URA", "https://ura.news/1"]]}]}
    news = {"title": "В Перми за полмиллиарда рублей продают торгово-офисный этаж в недостроенном жилом комплексе",
            "summary": "На продажу выставлен этаж в ЖК «Сибирский квартал» в Перми.",
            "url": "https://ura.news/news/1053142146"}
    entry = card_news.sort_news(news, "g4e184429", "общие редкие слова: перми, прода", base, [], "raw")
    assert entry["outcome"] == "new_deal", entry
    assert "сибирский квартал" in entry["reason"].lower()


def test_raw_console_skips_news_about_a_deal_already_in_the_base(monkeypatch, tmp_path):
    """29 октября 2026: «„Бумеранг Капитал“ приобрел 50% сети Baggins Coffee»
    (retailer.ru) пришел владельцу «сомнительной» новостью наутро после поста
    о той же сделке (g25a6766d, собрана по «Коммерсанту»), с подсказкой ворот
    «похоже на уже описанную сделку g25a6766d (общие редкие слова)». Владелец:
    «Что тут нажать? Очевидно у нас уже эта сделка выходила». Новость о
    карточке базы — не вопрос в консоль, а дополнение для притока; подсказка
    на карточку, которой в базе нет (только в очереди), и подсказка «тот же
    предмет у „Обсуждается“» по-прежнему показываются."""
    import send_drafts
    mark = send_drafts.promote.DUP_CANDIDATE_MARK
    drafts = [
        {"draft_id": "d23445631", "title": "«Бумеранг Капитал» приобрел 50% сети Baggins Coffee",
         "src": [["web:retailer.ru", "https://retailer.ru/bumerang-kapital-priobrjol-50-seti-baggins-coffee/"]],
         "hold_reasons": ["не установлен предмет сделки",
                          "%s g25a6766d (общие редкие слова: baggin, coffee) — проверьте, не дубль ли" % mark]},
        {"draft_id": "d-queue", "title": "Новость о карточке из очереди",
         "hold_reasons": ["%s gqueue001 (общие редкие слова: x, y) — проверьте, не дубль ли" % mark]},
        {"draft_id": "d-stale", "title": "Новость о давних переговорах",
         "hold_reasons": ["%s g25a6766d (тот же предмет, что у карточки со статусом «Обсуждается» без движения"
                          " — проверьте, не сорвались ли эти переговоры и не закрылась ли сделка иначе)" % mark]},
    ]
    base = {"companies": {}, "deals": [{"id": "g25a6766d", "title": "Сеть петербургских кофеен Baggins Coffee продали",
                       "date": "2026-10-28", "src": [["Коммерсантъ", "https://www.kommersant.ru/doc/9062986"]]}]}
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": []})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: {"decided_raw": {}, "sent_raw": []})
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(send_drafts, "DATA", str(data))
    plan, *_rest = send_drafts.build_plan()
    raw_ids = [item.get("draft_id") for _t, _kb, (kind, item, _m) in plan if kind == "raw"]
    assert raw_ids == ["d-queue", "d-stale"], raw_ids
    assert send_drafts.covered_by_base_card(drafts[0], {"g25a6766d"}) == "g25a6766d"
    assert send_drafts.covered_by_base_card(drafts[2], {"g25a6766d"}) is None
    # одно общее название в кавычках («Газпром») — показывать, а не прятать
    # (30 октября 2026, особняк на Фурштатской против котельной «Газпрома»)
    weak = {"draft_id": "d73384257", "hold_reasons": [
        "%s g76850877 (общее название в кавычках) — проверьте, не дубль ли" % mark]}
    assert send_drafts.covered_by_base_card(weak, {"g76850877"}) is None


def test_raw_console_hides_foreign_only_deals(monkeypatch):
    """Иностранный контур без российского элемента в консоль не носим.

    Решение владельца 5–6 августа: такие сделки не публикуем. Сырье по
    молчанию не публикуется никогда, так что скрыть его безопасно; черновик
    остается в hold-файле, а вывод прогона называет число скрытых — молчащий
    предел читался бы как «это все».
    """
    import send_drafts
    drafts = [
        {"draft_id": "d-f-1",
         "title": "Atomic dohaeris: стартап привлек $1 млрд на компактные реакторы",
         "hold_reasons": ["не названа ни одна сторона — ни покупатель, ни продавец",
                          "не видно связи с российским рынком — стороны и предмет "
                          "названы латиницей, российских признаков нет"]},
    ]
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_state",
                        lambda: {"decided_raw": {}, "sent_raw": []})
    plan, _p, _s, _deferred, _postponed, foreign, _unread, _unaccepted, _unread2 = send_drafts.build_plan()
    assert foreign == 1
    assert not [1 for _t, _kb, (kind, _i, _m) in plan if kind == "raw"], \
        "иностранный черновик все равно попал в план рассылки"


def test_a_single_source_card_needs_a_written_search():
    """Владелец, 3 ноября 2026, «Концентрация»: «там источник только
    mergers.ru, мы же только сегодня обсуждали, как можно глубже искать».
    Одна ссылка — находка, пока не перечислено пять мест, где искали еще."""
    import accept_card
    base = {"companies": {}, "deals": [], "telegram_posts": {}}
    card = {"id": "gs1", "title": "x", "src": [["Mergers.ru", "https://mergers.ru/news/1"]]}
    codes = [c for c, _ in accept_card.findings(card, base)]
    assert "one_source" in codes
    card["accepted_notes"] = {"searched": ["Интерфакс", "Коммерсантъ", "сайт компании", "Telegram консультанта",
                                           "e-disclosure"]}
    assert "one_source" not in [c for c, _ in accept_card.findings(card, base)]
    card.pop("accepted_notes")
    card["src"].append(["Buzko Legal", "https://t.me/BuzkoLegal/1"])
    assert "one_source" not in [c for c, _ in accept_card.findings(card, base)]


def test_acceptance_findings_point_at_what_the_owner_saw():
    """11 сентября 2026: предмет-описание в косвенном падеже, стороны текстом,
    газетная фраза в поле, «Зачем» об объеме рынка — все это механика обязана
    назвать ДО того, как карточку увидит владелец. Находки — подсказка
    читателю и замок для штампа, а не приговор карточке."""
    import accept_card
    base = {"companies": {"gsb": {"name": "ПАО «Совкомбанк»", "ind": "Банки", "desc": "Банк."}},
            "deals": [], "telegram_posts": {}}
    card = {"id": "gt1", "title": "Positive Technologies купила долю в CyberOK", "type": "M&A",
            "date": FRESH_DATE, "status": "Закрыта", "buyer_name": "Positive Technologies",
            "asset": "долю в компании-разработчике решений в области кибербезопасности CyberOK",
            "src": [["Ведомости", "https://www.vedomosti.ru/x"]],
            "eco": {"rationale": "По оценке компании, объем российского рынка может достичь 8 млрд рублей."},
            "law": {"struct": "Книгу заявок закрыли семь инвесторов, пишут «Ведомости»."}}
    codes = {c for c, _t in accept_card.findings(card, base)}
    assert {"asset_case", "asset_description", "party_unlinked:buyer", "party_unlinked:target", "why"} <= codes, codes
    assert any(c.startswith("press:") for c in codes), codes
    clean = {"id": "gt2", "ind": "ИТ и интернет", "title": "Positive Technologies купила долю в CyberOK", "type": "M&A",
             "date": FRESH_DATE, "status": "Закрыта", "buyer": "gsb", "target": "gsb2", "asset": "CyberOK",
             "src": [["Ведомости", "https://www.vedomosti.ru/x"], ["Интерфакс", "https://www.interfax.ru/y"]],
             "eco": {}, "law": {},
             # С 14 октября 2026 пустой продавец новой покупки — находка, пока
             # читатель не записал, где искал владельца («Соликамскбумпром»).
             "accepted_notes": {"no_profile": {"seller": "искали в истории участников ЕГРЮЛ и статьях о CyberOK — не назван"},
                                # Покупатель — ПАО: сообщения о существенных фактах прочитаны (29 декабря 2026).
                                "checked": {"disclosure": "disclosure.1prime.ru: сообщений о сделке нет"}}}
    base["companies"]["gsb2"] = {"name": "CyberOK", "ind": "ИТ и интернет", "desc": "Разработчик."}
    known = [{"company_id": "gsb"}, {"company_id": "gsb2"}]
    assert not accept_card.findings(clean, base, registry=known), accept_card.findings(clean, base, registry=known)
    no_note = dict(clean); no_note.pop("accepted_notes")
    assert "seller_search" in {c for c, _t in accept_card.findings(no_note, base, registry=known)}
    # Юрлицо, названное в источнике карточки, обязано быть на карточке (5Yes!, 27.10.2026:
    # «стала владельцем ООО «Полигрин»» в статье — а на карточке предмет «бренд»).
    recs = [{"url": "https://www.vedomosti.ru/x", "title": "Positive Technologies купила CyberOK",
             "summary": "Компания стала владельцем ООО «Киберок», которому принадлежит бренд CyberOK."},
            {"url": "https://other.example/y", "title": "x", "summary": "ООО «Чужое» тут ни при чем."}]
    codes = {c for c, _t in accept_card.findings(clean, base, registry=known, source_records=recs)}
    assert "entity_in_source" in codes, codes
    named = dict(clean, asset="100% ООО «Киберок» (бренд CyberOK)")
    assert "entity_in_source" not in {c for c, _t in accept_card.findings(named, base, registry=known, source_records=recs)}
    explained = dict(clean, accepted_notes=dict(clean["accepted_notes"],
                     notes="ООО «Киберок» — юрлицо предмета, профиль CyberOK и есть оно"))
    assert "entity_in_source" not in {c for c, _t in accept_card.findings(explained, base, registry=known, source_records=recs)}
    # Рекламная плашка видеоплеера на странице источника несет СВОЕ юрлицо
    # сети, не сторону сделки (Lenta.ru, gc6fa5d80, 2 ноября 2026).
    ad_recs = [{"url": "https://www.vedomosti.ru/x", "title": "Positive Technologies купила CyberOK",
                "summary": "Компания купила бренд CyberOK. Реклама. 12+. ООО «Единое Видео». "
                           "VK Видео: vkvideo.ru"}]
    assert "entity_in_source" not in {c for c, _t in accept_card.findings(clean, base, registry=known, source_records=ad_recs)}
    # «Реестры закрыты» без проверки истории участников ЕГРЮЛ — не довод (Nomi, 15.10.2026).
    lazy = dict(clean, asset="100% ООО «КиберОК»",
                accepted_notes={"no_profile": {"seller": "rusprofile и checko закрыты (403)"}})
    assert "seller_registry_unchecked" in {c for c, _t in accept_card.findings(lazy, base, registry=known)}
    done = dict(lazy, accepted_notes={"no_profile": {"seller": "datanewton: история участников пуста до 2024"}})
    assert "seller_registry_unchecked" not in {c for c, _t in accept_card.findings(done, base, registry=known)}
    # 19.10.2026, «Стаксель»: юрлицо названо только в заметке этапа, предмет — описанием;
    # и предмет со строкой в реестре ИНН — тоже юрлицо, даже без «ООО» в тексте.
    hidden = dict(clean, asset="разработчик платформы", events=[{"note": "купила 25% ООО «КиберОК»"}],
                  accepted_notes={"no_profile": {"seller": "в статьях не назван"}})
    assert "seller_registry_unchecked" in {c for c, _t in accept_card.findings(hidden, base, registry=known)}
    by_registry = dict(clean, accepted_notes={"no_profile": {"seller": "в статьях не назван"}})
    assert "seller_registry_unchecked" in {c for c, _t in accept_card.findings(by_registry, base, registry=known)}
    # VEON/Perfectum: иностранный предмет — нужен реестр его страны, а не только пресс-релиз покупателя.
    abroad = dict(clean, accepted_notes={"no_profile": {"seller": "не назван в пресс-релизе покупателя"},
                                         "no_inn": {"target": "иностранная компания (Узбекистан)"}})
    assert "seller_registry_unchecked" in {c for c, _t in accept_card.findings(abroad, base, registry=known)}
    abroad_done = dict(abroad, accepted_notes=dict(abroad["accepted_notes"],
                       no_profile={"seller": "госреестр Узбекистана (ЕГРПО) через Spot.uz: участники не продают"}))
    assert "seller_registry_unchecked" not in {c for c, _t in accept_card.findings(abroad_done, base, registry=known)}
    no_buyer = dict(clean); no_buyer.pop("buyer")
    assert "buyer_search" in {c for c, _t in accept_card.findings(no_buyer, base, registry=known)}
    lot = dict(no_buyer, type="Продажа с торгов", status="Обсуждается", seller="Росимущество")
    assert "buyer_search" not in {c for c, _t in accept_card.findings(lot, base, registry=known)}
    # А без строки в реестре ИНН — юрлицо не установлено, и это находка (11 сентября
    # 2026: у «CyberOK» не было ни ИНН, ни отчетности, пока конкурент показал и то и другое).
    assert {"inn_missing:target", "inn_missing:buyer"} <= {c for c, _t in accept_card.findings(clean, base, registry=[])}
    assert not [c for c, _t in accept_card.findings(clean, base, registry=[], waived_inn={"target": "x", "buyer": "y"})
                if c.startswith("inn_missing")]
    clean["eco"]["target_fin"] = "Разрабатывает решения для защиты внешнего периметра."
    assert "target_fin_prose" in {c for c, _t in accept_card.findings(clean, base, registry=known)}


def test_entity_in_source_ignores_typographic_dash_in_already_named_party(monkeypatch):
    """17 ноября 2026, g7a31c3cc (ТК Prisma): карточка называла продавца
    «ООО «Инвест-Проект» и ООО «Инвест-Трейд»» (обычный дефис), а источник —
    «Инвест–Трейд» (типографское тире, en dash) — `entities_missing_from_card`
    сравнивал имена `.lower()` без типографской нормализации и считал
    уже названную сторону пропущенной. Починено: сравнение через
    `review.typo_flat` (тот же, что сверяет правки `FIXES` с базой)."""
    import accept_card
    base = {"companies": {}}
    card = {"id": "gt3", "ind": "Недвижимость", "title": "Участок продан с торгов", "type": "Продажа с торгов",
            "date": FRESH_DATE, "status": "Обсуждается", "seller": "ООО «Инвест-Проект» и ООО «Инвест-Трейд»",
            "asset": "участок", "src": [["Деловой Петербург", "https://www.dp.ru/x"]], "eco": {}, "law": {}}
    recs = [{"url": "https://www.dp.ru/x", "title": "x",
             "summary": "Торги по продаже ООО \"Инвест–Проект\" и \"Инвест–Трейд\"."}]
    codes = {c for c, _t in accept_card.findings(card, base, source_records=recs)}
    assert "entity_in_source" not in codes, codes


def test_the_payment_form_field_is_not_a_financial_report():
    """Сквозной паттерн №1 аудита 13 сентября 2026.

    Поле подписано на карточке «Форма расчетов» и должно отвечать, чем
    платили. У 16 карточек из 122 в нем стояла выручка покупателя — ответ не
    на тот вопрос. Признак ловит отчетность и не трогает настоящий ответ, в
    том числе такой, который начинается с цифр («Структура цены: $82 млн…»)."""
    import accept_card
    base = {"companies": {}, "deals": [], "telegram_posts": {}}
    src = [["Ведомости", "https://www.vedomosti.ru/x"]]
    card = {"id": "x", "type": "M&A", "title": "A купила B", "date": "2026-01-10",
            "status": "Закрыта", "src": src, "eco": {}}

    bad = dict(card, eco={"fin": "Выручка Совкомбанка в 2024 году выросла в два раза, "
                                 "до 722 млрд ₽."})
    assert "fin_is_reporting" in {c for c, _t in accept_card.findings(bad, base)}

    for good in ("Расчет денежными средствами из собственных источников.",
                 "Структура цены: $82 млн — прямая выплата, ~$205 млн — погашение долгов.",
                 "Оплата акциями покупателя и рассрочка на три года.",
                 "—"):
        ok = dict(card, eco={"fin": good})
        assert "fin_is_reporting" not in {c for c, _t in accept_card.findings(ok, base)}, good


def test_on_an_ipo_the_issuer_is_the_subject_not_the_buyer():
    """Аудит адреса фактов 13 сентября 2026, повторяющийся подкласс ROLE_WRONG.

    Из 40 карточек об IPO у двадцати компания, чьи акции размещались, стояла
    ПОКУПАТЕЛЕМ — то есть карточка утверждала, что «Делимобиль» купил
    «Делимобиля». Починено 20 сентября, и признак не пускает это обратно.
    Карточка про ФОНД под признак не попадает: там покупателем стоит
    фонд-инвестор, и это верно — на живой базе таких две из сорока."""
    import accept_card
    base = {"companies": {"gzaymer": {"name": "Займер", "ind": "Банки", "desc": "МФК."},
                          "gvim": {"name": "ВИМ Инвестиции", "ind": "Банки", "desc": "Фонд."}},
            "deals": [], "telegram_posts": {}}
    src = [["Ведомости", "https://www.vedomosti.ru/x"]]

    bad = {"id": "x1", "type": "IPO", "title": "IPO МФК «Займер» на Московской бирже",
           "date": "2026-04-12", "status": "Закрыта", "buyer": "gzaymer", "src": src}
    assert "ipo_issuer_as_buyer" in {c for c, _t in accept_card.findings(bad, base)}

    good = dict(bad, buyer=None, target="gzaymer")
    assert "ipo_issuer_as_buyer" not in {c for c, _t in accept_card.findings(good, base)}

    fund = {"id": "x2", "type": "IPO", "date": "2026-04-12", "status": "Закрыта",
            "title": "«Суточно.ру» привлекло инвестиции pre-IPO фондов ВИМ Инвестиции",
            "buyer": "gvim", "src": src}
    assert "ipo_issuer_as_buyer" not in {c for c, _t in accept_card.findings(fund, base)}


def test_acceptance_findings_catch_the_2026_09_12_audit_classes():
    """Аудит адреса фактов (12 сентября 2026, audit_prompt_fable): четыре
    класса, найденные владельцем на живых карточках — БКС/«Форштадт»
    (денай в law.struct), S8/«Аквариус» (неснятая гипотеза «возможно, будет
    проведена через SPV» в law.struct), Мать и дитя/«Инвитро» (денай в
    law.terms), Dogma/ПИК (имя продавца внутри имени профиля предмета) —
    теперь проверяются механически у КАЖДОЙ новой карточки, а не только
    у тех, что владелец успел открыть сам. `eco.context` НЕ входит в
    проверку денай/гипотезы: это документированное, ЕДИНСТВЕННОЕ место для
    «кто опроверг» (см. семантику поля в READER_BRIEF/CARD_ACCEPTANCE_BRIEF),
    и слово «опроверг» там — не находка, а факт на своем месте."""
    import accept_card
    base = {"companies": {
        "gsb": {"name": "ПАО «Совкомбанк»", "ind": "Банки", "desc": "Банк."},
        "gpik": {"name": "2 участка ГК ПИК в Москве (6 га)", "ind": "Недвижимость", "desc": "x"},
        "glot": {"name": "2 участка ГК ПИК в Москве (6 га)", "ind": "Недвижимость", "desc": "x", "lot": True},
    }, "deals": [], "telegram_posts": {}}
    src = [["Ведомости", "https://www.vedomosti.ru/x"]]

    self_sale = {"id": "gt10", "title": "x", "type": "M&A", "status": "Обсуждается",
                 "seller_id": "gsb", "target": "gsb", "src": src}
    assert "self_sale" in {c for c, _t in accept_card.findings(self_sale, base)}

    party_in_asset = {"id": "gt11", "title": "x", "type": "M&A", "status": "Обсуждается",
                       "target": "gpik", "seller": "ГК ПИК", "src": src}
    assert "party_in_asset_name:seller" in {c for c, _t in accept_card.findings(party_in_asset, base)}
    # У лота (несколько юрлиц в одном предмете) перечисление в имени — конвенция, не дефект.
    lot = dict(party_in_asset, id="gt11b", target="glot")
    assert "party_in_asset_name:seller" not in {c for c, _t in accept_card.findings(lot, base)}

    sum_differ = {"id": "gt12", "title": "x", "type": "M&A", "status": "Обсуждается",
                  "sum": "12 млрд ₽", "eco": {"sum": "15 млрд ₽"}, "src": src}
    assert "sum_fields_differ" in {c for c, _t in accept_card.findings(sum_differ, base)}

    stale = {"id": "gt13", "title": "x", "type": "M&A", "status": "Закрыта",
             "law": {"struct": "Сделка возможно, будет проведена через SPV."}, "src": src}
    assert any(c.startswith("stale_statement:") for c, _t in accept_card.findings(stale, base))
    # Тот же денай в eco.context — на своем месте, не находка.
    denial_in_context = {"id": "gt14", "title": "x", "type": "M&A", "status": "Закрыта",
                          "eco": {"context": "Компания публично опровергала переговоры об этом активе."}, "src": src}
    assert not any(c.startswith("stale_statement:") for c, _t in accept_card.findings(denial_in_context, base))
    # Явные причины читателя снимают обе находки без переименования/переписывания текста.
    assert not any(c.startswith("stale_statement:") for c, _t in
                   accept_card.findings(stale, base, waived_stale={"law.struct": "полная история, оставлено осознанно"}))
    assert "party_in_asset_name:seller" not in \
        {c for c, _t in accept_card.findings(party_in_asset, base, waived_names={"seller": "не Dogma/ПИК"})}


def test_acceptance_findings_catch_the_2026_09_13_audit_classes():
    """Аудит адреса фактов (13 сентября 2026): пять узких классов из
    отчета `pipeline/audit_field_placement/2026-09-13-report.md` (2420
    находок, 62 партии) — служебная вики-разметка TAdviser в тексте
    события, обрыв текста многоточием (та же болезнь, что уже дважды
    чинилась в draft.py, найдена снова), дословный дубль пары прозаических
    полей за пределами уже проверявшейся rationale/extra, имя-описание у
    УЖЕ СУЩЕСТВУЮЩЕГО (не только у нового) привязанного профиля и подпись
    источника, обещающая Telegram, когда ссылка ведет не туда (тот же
    класс, что держит `test_source_label_matches_the_link` для всей базы,
    здесь — раньше, до попадания карточки в базу). Каждое правило измерено
    на живой базе перед принятием: ни одно не дало нового срабатывания,
    кроме уже найденных аудитом карточек."""
    import accept_card
    base = {"companies": {
        "gsb": {"name": "ПАО «Совкомбанк»", "ind": "Банки", "desc": "Банк."},
        "gdesc": {"name": "компания-разработчик решений для ритейла", "ind": "ИТ и интернет", "desc": "x"},
    }, "deals": [], "telegram_posts": {}}
    src = [["Ведомости", "https://www.vedomosti.ru/x"]]

    markup = {"id": "gt20", "title": "x", "type": "M&A", "status": "Обсуждается", "target": "gsb", "src": src,
              "events": [{"kind": "closed", "date": "2026-01-01", "title": "x",
                          "note": "История 2026: компания купила другую в январе…"}]}
    codes = {c for c, _t in accept_card.findings(markup, base)}
    assert "tadviser_markup:events[0].note" in codes, codes
    assert "truncated:events[0].note" in codes, codes
    clean_note = dict(markup, id="gt20b",
                      events=[{"kind": "closed", "date": "2026-01-01", "title": "x",
                               "note": "Сделка закрыта в январе 2026 года."}])
    assert not any(c.startswith(("tadviser_markup", "truncated")) for c, _t in accept_card.findings(clean_note, base))

    dup = {"id": "gt21", "title": "x", "type": "M&A", "status": "Обсуждается", "target": "gsb", "src": src,
           "eco": {"rationale": "Компания расширяет присутствие на рынке за счет нового актива.",
                   "context": "Компания расширяет присутствие на рынке за счет нового актива."}}
    assert "duplicate_text:eco.rationale=eco.context" in {c for c, _t in accept_card.findings(dup, base)}
    not_dup = dict(dup, id="gt21b", eco=dict(dup["eco"], context="Совсем другой факт про сроки закрытия."))
    assert "duplicate_text:eco.rationale=eco.context" not in {c for c, _t in accept_card.findings(not_dup, base)}

    old_profile = {"id": "gt22", "title": "x", "type": "M&A", "status": "Обсуждается",
                   "target": "gdesc", "src": src}
    assert "profile_name_is_description:target" in {c for c, _t in accept_card.findings(old_profile, base)}

    mismatch = {"id": "gt23", "title": "x", "type": "M&A", "status": "Обсуждается", "target": "gsb",
                "src": [["@dealsma (Telegram)", "https://torgi.gov.ru/x"]]}
    assert "source_telegram_mismatch" in {c for c, _t in accept_card.findings(mismatch, base)}
    fixed = dict(mismatch, id="gt23b", src=[["@dealsma (Telegram)", "https://t.me/dealsma/1"]])
    assert "source_telegram_mismatch" not in {c for c, _t in accept_card.findings(fixed, base)}


def test_acceptance_refuses_invented_names_descriptions_and_twins():
    """Ответ читателя не может внести выдумку: новое имя в заголовке, профиль
    с описанием вместо имени, профиль-близнец уже существующего, hold без
    причины, accept с незакрытым чек-листом."""
    import accept_card
    base = {"companies": {"gsb": {"name": "ПАО «Совкомбанк»", "ind": "Банки", "desc": "Банк."}},
            "deals": [], "telegram_posts": {}}
    card = {"id": "gt1", "ind": "Банки", "title": "«Совко капитал партнерс» купил долю в Совкомбанке", "type": "M&A",
            "date": FRESH_DATE, "buyer_name": "«Совко капитал партнерс»", "src": [["В", "https://v.ru/1"]],
            "eco": {}, "law": {}}
    full = {k: True for k in accept_card.CHECKLIST}
    bad = accept_card.check_answer({
        "verdict": "accept", "checklist": full,
        "profiles": [{"role": "buyer", "name": "компания-разработчик решений в области ИБ", "desc": "x" * 30},
                     {"role": "target", "name": "Совкомбанк", "desc": "y" * 30}],
        "title": "Петров купил долю в Совкомбанке"}, card, base)
    assert any("описание" in b for b in bad) and any("уже есть профиль" in b for b in bad) \
        and any("Петров" in b for b in bad), bad
    assert accept_card.check_answer({"verdict": "hold"}, card, base)
    assert any("чек-лист" in b for b in accept_card.check_answer({"verdict": "accept", "checklist": {}}, card, base))
    assert not accept_card.check_answer({
        "verdict": "accept", "checklist": full,
        "profiles": [{"role": "target", "id": "gsb"},
                     {"role": "buyer", "name": "«Совко Капитал Партнерс»", "ind": "Холдинги",
                      "desc": "Холдинговая компания основных акционеров Совкомбанка.", "group": True}],
        "no_profile": {"seller": "один из акционеров, имя не раскрыто"},
        "asset": "акции Совкомбанка"}, card, base)


def test_acceptance_stamps_only_a_card_without_findings_left(tmp_path):
    """Штамп — итог, а не намерение: ответ верный, но проза еще с газетой —
    штампа нет; после вычитки тот же ответ ставит его, заводит профиль,
    привязывает стороны и убирает текстовое имя покупателя."""
    import accept_card
    base = {"companies": {"gsb": {"name": "ПАО «Совкомбанк»", "ind": "Банки", "desc": "Банк."}},
            "deals": [], "telegram_posts": {}}
    card = {"id": "gt1", "ind": "Банки", "title": "«Совко капитал партнерс» купил долю в Совкомбанке", "type": "M&A",
            "date": FRESH_DATE, "status": "Обсуждается", "buyer_name": "«Совко капитал партнерс»",
            "reviewed": FRESH_DATE,
            "src": [["В", "https://v.ru/1"]], "eco": {}, "law": {"struct": "Так пишут «Ведомости»."}}
    ans = {"verdict": "accept", "checklist": {k: True for k in accept_card.CHECKLIST},
           "profiles": [{"role": "target", "id": "gsb", "inn": "4401116480"},
                        {"role": "buyer", "name": "«Совко Капитал Партнерс»", "ind": "Холдинги",
                         "desc": "Холдинговая компания основных акционеров Совкомбанка.", "group": True,
                         "inn": "3906406196", "legal_name": "МКАО «Совко Капитал Партнерс»"}],
           "no_profile": {"seller": "один из акционеров, имя не раскрыто"},
           "checked": {"disclosure": "disclosure.1prime.ru: сообщений о сделке нет"},
           "asset": "акции Совкомбанка", "status": "Закрыта",
           "src_add": [["Совкомбанк", "https://sovcombank.ru/press"]]}
    reg_path = str(tmp_path / "registry.py")
    reg_path_file = open(reg_path, "w", encoding="utf-8")
    reg_path_file.write("REGISTRY = []\n\n\ndef by_company_id() -> dict[str, dict]:\n    return {}\n")
    reg_path_file.close()
    registry = []
    _lines, stamped = accept_card.apply_answer(json.loads(json.dumps(ans)), json.loads(json.dumps(card)),
                                               json.loads(json.dumps(base)), registry=registry, registry_path=reg_path, fns=None)
    assert not stamped
    card["law"]["struct"] = "Пакет продан в формате ускоренного формирования книги заявок."
    lines, stamped = accept_card.apply_answer(ans, card, base, day="2026-09-11", registry=registry,
                                              registry_path=reg_path, fns=None)
    assert stamped and card["accepted"] == "2026-09-11", lines
    # Реестр ИНН пополнен обеими сторонами — в памяти и в файле, который читает сайт;
    # повторный прогон того же ответа строку второй раз не дописывает.
    assert {r["company_id"] for r in registry} == {"gsb", card["buyer"]}
    assert open(reg_path, encoding="utf-8").read().count("REGISTRY += [") == 2
    again = dict(ans, profiles=[{"role": "target", "id": "gsb", "inn": "4401116480"},
                                {"role": "buyer", "id": card["buyer"], "inn": "3906406196"}])
    accept_card.apply_answer(again, json.loads(json.dumps(card)), json.loads(json.dumps(base)),
                             registry=[], registry_path=reg_path, fns=None)
    assert open(reg_path, encoding="utf-8").read().count("REGISTRY += [") == 2
    assert "Юрлицо — МКАО «Совко Капитал Партнерс»." in base["companies"][card["buyer"]]["desc"]
    assert card["target"] == "gsb" and card["buyer"] in base["companies"] and "buyer_name" not in card
    # Непрочитанная карточка штампа не получает, даже с чистым ответом:
    # принятая без прочтения не уходит ни в консоль, ни в канал (OTP Bank,
    # 4 октября 2026, пролежала так весь день).
    unread = json.loads(json.dumps(card))
    unread.pop("reviewed"); unread.pop("accepted")
    lines, stamped = accept_card.apply_answer(json.loads(json.dumps(again)), unread, json.loads(json.dumps(base)),
                                              day="2026-09-11", registry=[], registry_path=reg_path, fns=None)
    assert not stamped and "accepted" not in unread and any("не прочитали" in x for x in lines)
    assert base["companies"][card["buyer"]]["group"] is True
    assert card["src"][-1][1] == "https://sovcombank.ru/press" and card["status"] == "Закрыта"
    assert not accept_card.findings(card, base, registry=registry)


def test_apply_answer_absorbs_stale_fixes_entries_for_directly_written_fields(monkeypatch):
    """16 ноября 2026: приемка меняет title/asset/status/ind прямой записью,
    а не через `review.FIXES` — старая живая запись на то же поле (от
    draft.py/write_card.py, со СТАРЫМ значением) осталась бы непримененной
    навсегда и красила main на следующей сверке (случай — ge42606a4, `ind`
    «Искусственный интеллект» -> «ИТ и интернет»). `apply_answer` обязана
    отмечать отпечаток такой записи в `proofread_absorbed`, как это делают
    разовые скрипты (`_absorb()`)."""
    import accept_card
    import review
    stale = {'id': 'gt1', 'field': 'ind', 'old': 'Не определена', 'new': 'Искусственный интеллект',
             'quote': 'q', 'why': 'w'}
    monkeypatch.setattr(review, 'FIXES', [stale])
    base = {"companies": {}, "deals": [], "telegram_posts": {}}
    card = {"id": "gt1", "ind": "Не определена", "title": "X купил Y", "type": "M&A",
            "date": FRESH_DATE, "status": "Обсуждается", "buyer_name": "X",
            "reviewed": FRESH_DATE, "src": [["В", "https://v.ru/1"]], "eco": {}, "law": {}}
    ans = {"verdict": "accept", "checklist": {k: True for k in accept_card.CHECKLIST},
           "no_profile": {"seller": "не раскрыт"}, "asset": "Y",
           "industry": {"value": "ИТ и интернет", "why": "предмет — приложение"}}
    accept_card.apply_answer(ans, card, base, registry=[], registry_path=None, fns=None)
    assert card["ind"] == "ИТ и интернет"
    assert review.fix_fingerprint(stale['new']) in card.get('proofread_absorbed', {}).get('ind', [])
    assert review.already_applied(stale, card, base["companies"])


def test_console_withholds_cards_that_passed_reading_but_not_acceptance(monkeypatch):
    """Прочитанная, но не принятая карточка в консоль не уходит — иначе
    владелец снова первым читает предмет-описание и некликабельные стороны."""
    import promote
    import send_drafts
    cards = [
        {"id": "g-read-only", "title": "Прочитана, не принята", "reviewed": "2026-09-11",
         "src": [["Т", "https://t.example/1"]]},
        {"id": "g-accepted", "title": "Прочитана и принята", "reviewed": "2026-09-11",
         "accepted": "2026-09-11", "src": [["Т", "https://t.example/2"]]},
    ]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: {})
    plan, *_rest, unaccepted, _unread2 = send_drafts.build_plan()
    ids = {item[1]["id"] for _t, _k, item in plan}
    assert ids == {"g-accepted"}, ids
    assert unaccepted == 1


def test_silence_does_not_publish_an_unaccepted_card():
    """Молчание не публикует ни принятую, ни непринятую карточку (12 ноября
    2026); явное «опубликовать» — сильнее приемки."""
    import approve
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    stale = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    cards = [{"id": "s1", "title": "прочитана, не принята", "draft_sent": True,
              "pending_since": stale, "reviewed": "2026-09-11"},
             {"id": "s2", "title": "принята", "draft_sent": True,
              "pending_since": stale, "reviewed": "2026-09-11", "accepted": "2026-09-11"},
             {"id": "s3", "title": "не принята, но владелец нажал", "draft_sent": True,
              "pending_since": stale, "reviewed": "2026-09-11"}]
    publish, _hold, wait, _discard = approve.plan_actions(
        cards, [{"deal_id": "s3", "verdict": "approve"}], now)
    assert {c["id"] for c, _o, _w in publish} == {"s3"}
    assert any(c["id"] == "s1" and "приемк" in w for c, w in wait), wait
    assert any(c["id"] == "s2" and w == "ждет решения 30 ч" for c, w in wait), wait


def test_console_withholds_unreviewed_cards(monkeypatch):
    """Непрочитанная карточка не уходит в консоль — ни постом, ни карточкой.

    10 августа `g15386e04` дошла до Telegram без единой правки чтением:
    заголовок называл «340 миллионов», поле «Сумма» несло механически
    вырезанные частичные «113 млн ₽» — владелец увидел противоречие раньше
    любого чтения. Документированный порядок притока («promote → сборка
    чтением → консоль») зависел от того, что рутина не забудет прочитать
    карточку перед отправкой, — а это не проверялось нигде в коде. Отметку
    `reviewed` ставит только `review.py`; гейт здесь делает шаг обязательным
    механически, а не по памяти рутины.
    """
    import promote
    import send_drafts
    cards = [
        {"id": "g-unread", "title": "Непрочитанная карточка",
         "src": [["Т", "https://t.example/1"]]},
        {"id": "g-read", "title": "Прочитанная карточка", "reviewed": "2026-08-10", "accepted": "2026-08-10",
         "src": [["Т", "https://t.example/2"]]},
    ]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts.promote, "load_state",
                        lambda: {"decided_raw": {}, "sent_raw": []})
    plan, _p, _s, _deferred, _postponed, _foreign, unread, _unaccepted, _unread2 = send_drafts.build_plan()
    ids_in_plan = {item["id"] for _t, _kb, (kind, item, _m) in plan if kind == "card"}
    assert "g-unread" not in ids_in_plan, "непрочитанная карточка попала в план консоли"
    assert "g-read" in ids_in_plan
    assert unread == 1


def test_console_does_not_ask_about_a_post_that_will_never_go_out(monkeypatch):
    """5 сентября 2026: сделка не первой свежести в канал не публикуется
    (send_telegram.py) — значит, 📣 «проект поста» с кнопкой «пост в канал»
    для нее бессмыслен: вопрос, ответ на который ничего не решает (повод —
    «МорТехПром»: пост получил в консоли шапку архива, был одобрен кнопкой и
    так и ушел). Карточка 🗂 уходит как обычно и сама говорит, что канал
    промолчит; свежая сделка по-прежнему получает оба сообщения; текст,
    продиктованный владельцем (`post_override`), гейт не перекрывает."""
    import promote
    import send_drafts
    cards = [
        {"id": "g-old", "title": "Старая сделка", "date": "2026", "reviewed": "2026-09-05", "accepted": "2026-09-05",
         "src": [["Т", "https://t.example/1"]]},
        {"id": "g-new", "title": "Свежая сделка", "date": FRESH_DATE, "reviewed": "2026-09-05", "accepted": "2026-09-05",
         "src": [["Т", "https://t.example/2"]]},
        {"id": "g-dictated", "title": "Старая, но с текстом владельца", "date": "2024-01-15",
         "reviewed": "2026-09-05", "accepted": "2026-09-05", "post_override": "Текст от владельца",
         "src": [["Т", "https://t.example/3"]]},
    ]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts.promote, "load_state",
                        lambda: {"decided_raw": {}, "sent_raw": []})
    plan, *_rest = send_drafts.build_plan()
    marks = {(item["id"], mark) for _t, _kb, (kind, item, mark) in plan if kind == "card"}
    assert ("g-old", "draft_sent") in marks, "карточка старой сделки на сайт все равно идет"
    assert ("g-old", "post_draft_sent") not in marks, "проект поста для старой сделки не нужен"
    assert ("g-new", "post_draft_sent") in marks
    assert ("g-dictated", "post_draft_sent") in marks, "текст владельца гейт не перекрывает"
    old_text = next(t for t, _kb, (_k, item, mark) in plan if item["id"] == "g-old" and mark == "draft_sent")
    # Формулировка стала громче и с выходом (7 сентября 2026: владелец не
    # заметил прежнюю строку и спросил, почему поста нет) — проверяем
    # смысл: что поста не будет и что делать, если он все-таки нужен.
    assert "Поста в канал не будет" in old_text
    assert "ответьте на это сообщение своим текстом" in old_text.lower()
    assert "известен только год" in old_text or "у сделки известен только год" in old_text
    new_text = next(t for t, _kb, (_k, item, mark) in plan if item["id"] == "g-new" and mark == "draft_sent")
    assert "В канал не пойдет" not in new_text


def test_post_preview_snapshot_is_captured_when_building_the_console_message(monkeypatch):
    """11 сентября 2026, Трамплин Холдинг/«Мальт Систем» (`g6743f902`):
    владелец одобрил кнопкой «Пост в канал» ровно тот текст, что видел в
    консоли, — а в канал ушел ДРУГОЙ, с двумя новыми строками финансов и
    переписанными фразами, потому что `send_telegram.py` всегда собирал
    пост ЗАНОВО из ТЕКУЩИХ полей карточки в момент отправки, а не из того,
    что владелец одобрял. Первый слой починки — `send_drafts.build_plan()`
    обязан положить снимок РОВНО того, что покажет консоли (`_pending_post_
    preview`, временное поле — постоянным `post_preview` оно становится
    только после подтвержденной доставки, см. `main()`), а не ссылку на
    карточку, которая еще будет меняться."""
    import send_drafts
    card = {"id": "g-snap", "title": "«Ромашка» купила «Лютик»", "date": FRESH_DATE,
            "status": "Закрыта", "reviewed": "2026-09-11", "accepted": "2026-09-11",
            "draft_sent": True, "post_draft_sent": False,  # 🗂 ушла, 📣 еще нет
            "src": [["Т", "https://t.example/snap"]]}
    cards = [card]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts.promote, "load_state",
                         lambda: {"decided_raw": {}, "sent_raw": []})
    plan, *_rest = send_drafts.build_plan()
    expected = format_post.render(card, {})
    assert card.get("_pending_post_preview") == expected, \
        "снимок не совпадает с тем, что реально покажется в превью"
    post_entry = next(t for t, _kb, (_k, item, mark) in plan
                       if item["id"] == "g-snap" and mark == "post_draft_sent")
    assert expected in post_entry, "превью в консоли должно нести ровно тот же текст, что снимок"


def test_console_does_not_resend_a_card_with_an_unapplied_answer(monkeypatch):
    """13 октября 2026, «Медси» (g4d7b2e19): партнер владельца ответил на
    проект заметкой и своим текстом поста, а сессия через четыре минуты сняла
    отметки отправки и показала проект заново — старым, без его правок.
    Пока ответ по карточке не применен, повторно в консоль она не идет."""
    import send_drafts
    base = {"date": FRESH_DATE, "status": "Закрыта", "reviewed": "2026-10-13",
            "accepted": "2026-10-13", "second_read": "2026-10-13",
            "src": [["Т", "https://t.example/m"]]}
    cards = [dict(base, id="g-answered", title="«Ромашка» купила «Лютик»"),
             dict(base, id="g-quiet", title="«Мак» купил «Василек»")]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts.promote, "load_state",
                        lambda: {"decided_raw": {}, "sent_raw": []})
    monkeypatch.setattr(send_drafts, "answered_cards",
                        lambda: {"g-answered": ["note", "approve"]})
    plan, *_rest = send_drafts.build_plan()
    ids = {item["id"] for _t, _kb, (kind, item, _m) in plan if kind == "card"}
    assert "g-answered" not in ids, "проект ушел заново поверх ответа партнера"
    assert "g-quiet" in ids


def test_send_telegram_uses_the_approved_snapshot_not_a_fresh_render(monkeypatch):
    """Вторая половина той же починки: `send_telegram.initial_post_text()`
    обязана вернуть ЗАМОРОЖЕННЫЙ текст (`post_preview`), даже если карточка
    успела дообогатиться ПОСЛЕ того, как владелец ее одобрил, — иначе первый
    слой (снимок при показе) ничего не гарантирует на выходе. Проверено на
    точном классе расхождения из инцидента: `eco.target_fin` появляется
    только ПОСЛЕ одобрения, и свежая сборка добавила бы строку «Финансы
    покупаемой компании», которой владелец не видел."""
    import send_telegram
    frozen = "Уже одобренный владельцем текст без финансовой строки."
    deal = {"id": "g-frozen", "title": "«Ромашка» купила «Лютик»",
            "status": "Закрыта", "date": FRESH_DATE, "ind": "ИТ и интернет",
            "post_preview": frozen}
    # Дообогащение ПОСЛЕ одобрения — ровно то, что случилось с g6743f902.
    deal["eco"] = {"target_fin": "Выручка выросла на 20% — новый факт, добавленный позже."}
    text = send_telegram.initial_post_text(deal, {})
    assert text == format_post.with_card_link(frozen, deal), \
        "должен уйти снимок (плюс строка-ссылка на карточку), а не пересборка с новым фактом"
    assert "Выручка" not in text
    # `post_override` (текст, продиктованный владельцем) остается сильнее снимка.
    deal["post_override"] = "Текст, который владелец написал сам поверх снимка."
    text2 = send_telegram.initial_post_text(deal, {})
    assert text2 == format_post.with_card_link(deal["post_override"], deal)
    # Без снимка (карточки до 11 сентября 2026) — обычная свежая сборка.
    del deal["post_preview"]
    del deal["post_override"]
    text3 = send_telegram.initial_post_text(deal, {})
    assert text3 == format_post.render(deal, {})


def test_classifier_rejects_live_console_junk():
    """Госзакупки, советы, антиквариат и операции Минфина — не кандидаты.

    Все четыре примера — живой поток 5–6 августа, дошедший до консоли
    основателей («как это вообще сюда попадает»). Обратная сторона проверена
    тем же тестом: тендерное предложение о выкупе акций (buyout offer) и
    раунд стартапа, АВТОМАТИЗИРУЮЩЕГО закупки, — настоящие сделки, и первая
    версия правила их зарубила.
    """
    import classify
    junk = [
        "В Петербурге еще раз попытаются закупить автобусы особо большого класса",
        "Названы главные юридические риски при покупке жилья за границей",
        "Прижизненное издание Гоголя из типографии в Петербурге продают за 3,5 млн",
        "Минфин увеличит ежедневные покупки валюты на 20%",
        "Осужденная в России блогер Лиза Миллер купила жилье в элитном районе Дубая",
        "Покупатель приобрел три квартиры в доме на острове Балчуг за 511 млн рублей",
        "«Столото» ищет счастливчика из Прикамья — житель края купил лотерейный "
        "билет за 5600 и выиграл почти 22 миллиона рублей",
        "Дети Леонида Куравлева продают его квартиру за 100 миллионов: почему они "
        "избавляются от жилья",
    ]
    for t in junk:
        assert not classify.looks_like_deal(t), "мусор прошел фильтр: %s" % t
    real = [
        "VEON: обязательное тендерное предложение о выкупе 42,31% акций "
        "Global Telecom Holding (GTH) за $600 млн",
        "Привлечение инвестиций раунда А российским сервисом автоматизации "
        "B2B-закупок Bidzaar ($2 млн)",
        "Роснефть выкупила Саянскхимпласт на торгах",
        "ОСК приобрела Кингисеппский машиностроительный завод у семьи Даниленко",
        "Шереметьево приобрел активы Домодедово на аукционе на понижение",
    ]
    for t in real:
        assert classify.looks_like_deal(t), "настоящая сделка отвергнута: %s" % t


# ---------- сборка карточки чтением: полный текст и отметка прочтения ----------

def test_reviewed_stamp_is_idempotent():
    """Отметка «читали» ставится один раз и не переписывается повторным прогоном.

    Иначе каждый прогон review.py выдавал бы старое чтение за свежее, и по
    дате отметки нельзя было бы искать карточки, не читанные давно.
    """
    import review
    card = {"id": "x"}
    assert review.stamp_reviewed(card, day="2026-08-08") is True
    assert card["reviewed"] == "2026-08-08"
    assert review.stamp_reviewed(card, day="2026-09-01") is False
    assert card["reviewed"] == "2026-08-08", "повторный прогон переписал дату чтения"


def test_deep_researched_stamp_is_idempotent_and_separate_from_reviewed():
    """`deep_researched` — отдельная, более сильная планка, чем `reviewed`.

    Владелец 10 августа: обычного чтения одного источника мало, карточку
    надо обыскать по стандарту 2026 года. Отметка идемпотентна, как и
    `reviewed`, и не появляется сама по себе — только по `--mark-deep`.
    """
    import review
    card = {"id": "y"}
    assert review.stamp_reviewed(card, day="2026-08-10") is True
    assert "deep_researched" not in card, "reviewed не должен подразумевать deep_researched"
    assert review.stamp_deep_researched(card, day="2026-08-10") is True
    assert card["deep_researched"] == "2026-08-10"
    assert review.stamp_deep_researched(card, day="2026-09-01") is False
    assert card["deep_researched"] == "2026-08-10", "повторный прогон переписал дату"


def test_milestone_snapshot_captures_resolved_party_names():
    """`build_snapshot` резолвит стороны до имени компании там, где есть
    ссылка (`buyer`/`target`/`seller_id`), а не оставляет id или голый текст,
    если профиль найден. Без ссылки — честный текст, как он есть в карточке."""
    import review
    companies = {"cbuy": {"name": "ООО «Покупатель»"},
                 "ctarget": {"name": "ООО «Предмет»"}}
    card = {"id": "d1", "title": "Тестовая сделка", "type": "M&A",
            "status": "Обсуждается", "sum": "100 млн ₽",
            "buyer": "cbuy", "buyer_name": "текст на случай отсутствия ссылки",
            "target": "ctarget", "asset": "текст предмета",
            "seller": "Иван Иванов", "ind": "ИТ и интернет"}
    snap = review.build_snapshot(card, companies)
    assert snap["buyer"] == "ООО «Покупатель»"
    assert snap["asset"] == "ООО «Предмет»"
    assert snap["seller"] == "Иван Иванов", "без seller_id остается текст"
    assert snap["title"] == "Тестовая сделка" and snap["sum"] == "100 млн ₽"


def test_mark_milestone_finds_event_by_kind_and_assigns_a_stable_id():
    """`mark_milestone` ищет этап по `kind` в `events[]` и, если у него еще
    нет своего `id`, присваивает стабильный — иначе ссылка на этап
    (`#/deal/<id>/stage/<key>`) в старых постах и закладках поплыла бы при
    любой перестановке массива `events`."""
    import review
    card = {"id": "d2", "events": [{"kind": "negotiations", "date": "2026-08-01"},
                                    {"kind": "closed", "date": "2026-08-10"}]}
    event = review.mark_milestone(card, "closed")
    assert event is not None and event["kind"] == "closed"
    assert event["id"] == "d2-closed"
    # этапа такого kind нет — честный None, а не выдуманное совпадение
    assert review.mark_milestone(card, "approval") is None


def test_review_cli_milestone_writes_newsworthy_flag_and_snapshot(tmp_path, monkeypatch):
    """Сквозной прогон: `--milestone <id> <kind> <headline> --write` ставит
    `newsworthy`, снимок и заголовок ОДИН раз; повторный вызов на уже
    помеченном этапе — честный отказ, а не тихая перезапись снимка (тот же
    принцип, что и остальные отметки review.py — идемпотентность против
    случайного повторного прогона)."""
    import json as _json
    import review
    base = {"deals": [{"id": "d3", "title": "Сделка X", "type": "M&A",
                        "status": "Согласование получено", "sum": "—",
                        "ind": "Не определена",
                        "events": [{"kind": "negotiations", "date": "2026-08-01"},
                                   {"kind": "approval", "date": "2026-08-15"}]}],
            "companies": {}}
    data_path = tmp_path / "milestone_base.json"
    pending_path = tmp_path / "milestone_pending.json"
    data_path.write_text(_json.dumps(base), encoding="utf-8")
    pending_path.write_text(_json.dumps({"cards": []}), encoding="utf-8")
    monkeypatch.setattr(review, "DATA", str(data_path))
    monkeypatch.setattr(review, "PENDING", str(pending_path))
    monkeypatch.setattr(review, "FIXES", [])

    rc = review.main(write=True, milestone=("d3", "approval", "Согласование получено по сделке X"))
    assert rc == 0
    written = _json.loads(data_path.read_text(encoding="utf-8"))
    card = written["deals"][0]
    event = next(e for e in card["events"] if e["kind"] == "approval")
    assert event["newsworthy"] is True
    assert event["snapshot"]["title"] == "Сделка X"
    assert event["snapshot"]["status"] == "Согласование получено"
    assert event["headline"] == "Согласование получено по сделке X"

    # тот же вызов повторно — отклонен, снимок не переписан
    written["deals"][0]["events"][1]["snapshot"]["title"] = "не трогать"
    data_path.write_text(_json.dumps(written), encoding="utf-8")
    rc2 = review.main(write=True, milestone=("d3", "approval", "Другой заголовок"))
    assert rc2 == 1
    unchanged = _json.loads(data_path.read_text(encoding="utf-8"))
    assert unchanged["deals"][0]["events"][1]["snapshot"]["title"] == "не трогать"


def test_review_cli_milestone_refuses_an_empty_headline(tmp_path, monkeypatch):
    """Заголовок вехи обязателен — пустая строка не должна тихо создать
    веху без человеческого текста для ленты и поста."""
    import json as _json
    import review
    base = {"deals": [{"id": "d4", "title": "Сделка Y", "type": "M&A",
                        "status": "Закрыта", "sum": "—", "ind": "Не определена",
                        "events": [{"kind": "closed", "date": "2026-08-20"}]}],
            "companies": {}}
    data_path = tmp_path / "milestone_base2.json"
    pending_path = tmp_path / "milestone_pending2.json"
    data_path.write_text(_json.dumps(base), encoding="utf-8")
    pending_path.write_text(_json.dumps({"cards": []}), encoding="utf-8")
    monkeypatch.setattr(review, "DATA", str(data_path))
    monkeypatch.setattr(review, "PENDING", str(pending_path))
    monkeypatch.setattr(review, "FIXES", [])

    rc = review.main(write=True, milestone=("d4", "closed", "   "))
    assert rc == 1
    unchanged = _json.loads(data_path.read_text(encoding="utf-8"))
    assert "newsworthy" not in unchanged["deals"][0]["events"][0]


def test_review_cli_milestone_backfills_headline_without_retaking_snapshot(tmp_path, monkeypatch):
    """До 22 августа `--milestone` ставил `newsworthy`/`snapshot`, но заголовка
    в схеме еще не было — часть 1 уже так пометила два события в живой базе.
    Если бы «уже newsworthy» отклоняло ВСЕГДА, эти события не смогли бы
    получить заголовок никогда. Дописать заголовок задним числом можно, но
    снимок при этом переснимать нельзя — он обязан остаться снимком МОМЕНТА
    первой отметки, а не сегодняшнего дня."""
    import json as _json
    import review
    base = {"deals": [{"id": "d5", "title": "Сделка Z", "type": "M&A",
                        "status": "Закрыта", "sum": "старая сумма", "ind": "Не определена",
                        "events": [{"kind": "closed", "date": "2026-08-01",
                                    "id": "d5-closed", "newsworthy": True,
                                    "snapshot": {"title": "Сделка Z", "sum": "старая сумма"}}]}],
            "companies": {}}
    data_path = tmp_path / "milestone_base3.json"
    pending_path = tmp_path / "milestone_pending3.json"
    data_path.write_text(_json.dumps(base), encoding="utf-8")
    pending_path.write_text(_json.dumps({"cards": []}), encoding="utf-8")
    monkeypatch.setattr(review, "DATA", str(data_path))
    monkeypatch.setattr(review, "PENDING", str(pending_path))
    monkeypatch.setattr(review, "FIXES", [])

    # карточку тем временем обновили — сумма сегодня другая
    base["deals"][0]["sum"] = "новая сумма"
    data_path.write_text(_json.dumps(base), encoding="utf-8")

    rc = review.main(write=True, milestone=("d5", "closed", "Сделка Z закрыта"))
    assert rc == 0
    written = _json.loads(data_path.read_text(encoding="utf-8"))
    event = written["deals"][0]["events"][0]
    assert event["headline"] == "Сделка Z закрыта"
    assert event["snapshot"]["sum"] == "старая сумма", "снимок задним числом переснят — потеряна честность момента"


def test_a_second_publication_of_a_known_stage_becomes_a_source_of_that_stage():
    """Владелец 7 октября 2026, пост о закрытии Росатом/«Дело»: «в консоли
    написал, что Коммерсантъ подтвердил цену, а в посте указал только
    ПРАЙМ». Вторая публикация о том же этапе (тот же вид и день) не заводит
    второй этап — и раньше ее ссылка ложилась только в `src` карточки, а
    пост этапа берет источники ЭТАПА. Теперь она дописывается к этапу, а
    повтор той же ссылки ничего не добавляет."""
    import enrich
    prime = ["ПРАЙМ", "https://1prime.ru/20261007/likhachev-874021694.html"]
    deal = {"id": "g5eb6ff22", "title": "«Росатом» завершил выкуп доли в «Деле»", "type": "M&A",
            "events": [{"id": "g5eb6ff22-closed", "kind": "closed", "date": "2026-10-07",
                        "source": prime}]}
    item = {"title": "«Росатом» завершил сделку по выкупу доли Шишкарева в «Деле»",
            "summary": "Сделка закрыта, сумма составила 77 млрд руб.",
            "url": "https://www.kommersant.ru/doc/9008037", "date": "2026-10-07",
            "source_id": "web:kommersant.ru"}
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), "та же стадия завела второй этап"
    stage_src = [p for p in props if p[0] == "event_source"]
    assert stage_src and stage_src[0][1]["source"] == ["Коммерсантъ", item["url"]], props
    enrich.apply_props(deal, props)
    assert deal["events"][0]["sources"] == [prime, ["Коммерсантъ", item["url"]]]
    assert not any(p[0] == "event_source" for p in enrich.proposals(deal, item, {}, {})), \
        "та же ссылка второй раз дописалась к этапу"


def test_a_stage_post_shows_one_source_and_counts_the_rest():
    """Пост этапа берет источники этапа тем же правилом, что сайт
    (`sources`, иначе `source`), без повторов адреса, и показывает первый —
    остальные одной строкой «Еще N — в карточке сделки», как обычный пост
    (владелец, 7 октября 2026)."""
    import check_post
    deal = {"id": "g5eb6ff22", "type": "M&A"}
    event = {"kind": "closed", "date": "2026-10-07", "headline": "«Росатом» завершил выкуп",
             "source": ["ПРАЙМ", "https://1prime.ru/a"],
             "sources": [["ПРАЙМ", "https://1prime.ru/a"], ["Коммерсантъ", "https://www.kommersant.ru/doc/9008037"],
                         ["ПРАЙМ", "https://1prime.ru/a"], ["РБК", "https://www.rbc.ru/b"],
                         ["Абирег", "https://abireg.ru/c"]],
             "snapshot": {"title": "x", "type": "M&A", "buyer": "Росатом", "seller": "Сергей Шишкарев",
                          "asset": "Группа компаний «Дело»", "sum": "77 млрд ₽", "status": "Закрыта"}}
    lines = format_post.render_milestone(deal, event).split("\n")
    assert lines[-4:-2] == ['<b>Источник:</b> <a href="https://1prime.ru/a">ПРАЙМ</a>',
                            'Еще 3 источника — в карточке сделки']
    assert lines[-1].startswith('Подробнее в <a href') and lines[-1].endswith('>карточке сделки</a>')
    assert "Коммерсантъ" not in "\n".join(lines) and "Источники:" not in "\n".join(lines)
    assert check_post.check("\n".join(lines)) == []
    del event["sources"]
    lines = format_post.render_milestone(deal, event).split("\n")
    assert lines[-3] == '<b>Источник:</b> <a href="https://1prime.ru/a">ПРАЙМ</a>'


def test_postworthy_milestone_kinds_is_the_closed_v1_list():
    """Раздел A: список видов, достойных отдельной строки в ленте и поста в
    канал, закрытый и узкий — `signed` сознательно не в v1, `negotiations`
    никогда не был кандидатом (это состояние сделки, а не новость о ней)."""
    import review
    assert review.POSTWORTHY_MILESTONE_KINDS == {"approval", "closed", "cancelled", "offer"}


def test_enrich_does_not_duplicate_an_event_of_the_same_kind_and_date():
    """Раздел A требует проверить, есть ли у enrich.py защита от дубля
    события того же вида (два издания об одном одобрении ФАС = одно
    событие), — она уже есть, ключ дедупа `(kind, date)`: та же новость в
    тот же день не добавляет вторую строку в `events[]`."""
    import enrich
    deal = {"id": "d6", "title": "Сделка", "type": "M&A",
            "events": [{"kind": "approval", "date": "2026-08-10"}]}
    item = {"title": "Сделка получила одобрение ФАС", "url": "https://x.example/a",
            "date": "2026-08-10", "source_id": "x"}
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), \
        "то же (kind, date) породило вторую запись события"


def test_enrich_allows_a_second_event_of_the_same_kind_on_a_different_date():
    """Дедуп по (kind, date) намеренно НЕ мешает двум РАЗНЫМ одобрениям одной
    сделки в разные даты (например, ФАС и отдельно правкомиссия) — это
    сознательное, уже задокументированное решение (комментарий в
    enrich.proposals), а не пропуск в защите. Раздел A просил ПРОВЕРИТЬ, что
    защита есть и что она не ломает этот легитимный случай, — фиксируем
    поведение тестом, а не меняем его."""
    import enrich
    deal = {"id": "d7", "title": "Сделка", "type": "M&A",
            "events": [{"kind": "approval", "date": "2026-08-10"}]}
    item = {"title": "Сделка получила одобрение регулятора", "url": "https://x.example/b",
            "date": "2026-08-20", "source_id": "x"}
    props = enrich.proposals(deal, item, {}, {})
    assert any(p[0] == "event" for p in props), \
        "второе одобрение в другую дату обязано остаться отдельным событием"


def test_enrich_never_adds_a_second_closing_to_a_closed_deal():
    """29 октября 2026, «Агропромкредит» (g1f8414a3): закрытие 27 октября уже
    стояло в `events[]`, Mergers.ru пересказал его 29-го — приток добавил
    второе «Сделка завершена» с датой пересказа, сайт показал два одинаковых
    этапа, а веха о закрытии повторила первый пост. Закрытие и срыв у сделки
    одно: вторая новость — еще один источник этапа, не новый этап. Два
    согласования в разные даты по-прежнему допустимы."""
    import enrich
    deal = {"id": "g1f8414a3", "title": "«ЭсЭфАй» выиграла торги за банк «Агропромкредит»",
            "type": "Продажа с торгов", "status": "Закрыта",
            "events": [{"kind": "closed", "date": "2026-10-27",
                        "source": ["E1.RU", "https://www.e1.ru/text/business/2026/10/27/76726339/"]}]}
    item = {"title": "Банк «Агропромкредит» продали на аукционе за 1,4 млрд рублей",
            "summary": "Акции банка продали на аукционе за 1,4 млрд руб. Приобретателем стало ПАО «ЭсЭфАй».",
            "url": "https://mergers.ru/news/Bank-Agropromkredit-87709", "date": "2026-10-29", "source_id": "mergers"}
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), "второе закрытие у закрытой сделки"
    src = [p for p in props if p[0] == "event_source"]
    assert src and src[0][1]["date"] == "2026-10-27" and src[0][1]["source"][1] == item["url"]
    enrich.apply_props(deal, props)
    assert len(deal["events"]) == 1
    assert item["url"] in {u for _l, u in __import__("format_post").milestone_sources(deal["events"][0])}


def test_enrich_does_not_duplicate_an_event_from_the_same_source_url_on_a_different_date():
    """3 сентября 2026: одна и та же ссылка на retailer.ru («Магнит»/«Азбука
    вкуса», допокупка доли) переоткрывалась RSS-лентой три часа подряд — у
    каждого повторного захвата свой draft_id и дата СЕГОДНЯШНЕГО прогона, а
    не дата самого события (ее уже поправили вручную на настоящую, июнь
    2026). Дедуп по (kind, date) это пропускал: разные даты — «разные»
    события, и одна и та же допокупка трижды писалась в `events[]`.
    Сверка еще и по (kind, адрес источника) обязана эту ссылку узнать, даже
    когда дата у входящего события не совпадает с уже записанной."""
    import enrich
    url = "https://retailer.ru/magnit-uvelichil-dolju-v-azbuke-vkusa-do-86-68/"
    deal = {"id": "g91ec3558", "title": "«Магнит» покупает «Азбуку вкуса»", "type": "M&A",
            "events": [{"kind": "closed", "date": "2026-06-01",
                        "source": ["RETAILER.ru", url]}]}
    item = {"title": "«Магнит» увеличил долю в «Азбуке вкуса» до 86,68%",
            "summary": "«Магнит» в июне 2026 года приобрел 0,49% ООО «Городской супермаркет».",
            "url": url, "date": "2026-09-03", "source_id": "web:retailer.ru"}
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), \
        "тот же адрес источника породил вторую запись события в другую дату"


def test_enrich_keeps_the_card_stage_when_the_first_new_stage_arrives():
    """UniCredit, 5 октября 2026: карточка «Обсуждается» от 7 мая (подписан
    необязывающий term sheet) получила первое событие — разрешение
    президента, — и «Ход сделки» показал одно согласование: прежний этап,
    который сайт выводил из статуса и даты, пропал. Первое событие теперь
    приходит вместе с прежним этапом карточки — тем же видом, датой,
    заголовком новости и источником, ничего не сформулировано заново."""
    import enrich
    src = ["UniCredit Group", "https://www.unicreditgroup.eu/press"]
    deal = {"id": "dstage1", "title": "UniCredit продаст часть российских активов банка инвестору из ОАЭ",
            "type": "M&A", "status": "Обсуждается", "date": "2026-05-07", "src": [src]}
    item = {"title": "Путин разрешил продажу российских активов «ЮниКредит банка»",
            "url": "https://lenta.ru/news/2026/10/05/unicredit/", "date": "2026-10-05",
            "source_id": "web:lenta.ru"}
    props = enrich.proposals(deal, item, {}, {})
    events = sorted((p[1] for p in props if p[0] == "event"), key=lambda e: e["date"])
    assert [(e["kind"], e["date"]) for e in events] == [("negotiations", "2026-05-07"), ("approval", "2026-10-05")]
    assert events[1]["title"] == "Президент разрешил сделку"
    prior = events[0]
    assert prior["title"] == "Переговоры" and prior["historicalTitle"] == deal["title"]
    assert prior["sources"] == [src]
    after = enrich.apply_props(json.loads(json.dumps(deal)), props)
    assert [e["kind"] for e in after["events"]] == ["negotiations", "approval"]
    assert after["status"] == "Согласование получено"
    # Карточка уже с этапами — прежний этап записан, второй раз не добавляется.
    deal_with_events = dict(deal, events=[prior])
    again = [p[1] for p in enrich.proposals(deal_with_events, item, {}, {}) if p[0] == "event"]
    assert [(e["kind"], e["date"]) for e in again] == [("approval", "2026-10-05")]
    # Тот же этап (закрытая сделка получила еще одну новость о закрытии) — не дублируется.
    closed = dict(deal, status="Закрыта", events=None)
    item_closed = dict(item, title="UniCredit: сделка закрыта", url="https://x.example/closed")
    kinds = [p[1]["kind"] for p in enrich.proposals(closed, item_closed, {}, {}) if p[0] == "event"]
    assert kinds == ["closed"]


def test_enrich_names_a_new_source_by_domain_not_by_feed_id():
    """3 сентября 2026: приток дописал источник карточке Минфин/«Леста» по
    ссылке на rb.ru, но подписал его «@dealsma» — внутренним id
    Telegram-агрегатора из реестра лент, а не именем издания по домену
    самой ссылки. Тот же класс дефекта, что уже чинился для «web:kommersant.ru»
    и для событий (`editions.edition_label` в `proposals()` ниже) — только
    для обычного добавления `src` эта резолвция еще не применялась."""
    import enrich
    deal = {"id": "gd9ccfdd2", "title": "Минфин продает «Лесту»", "type": "M&A", "src": []}
    item = {"title": "Минфин рассчитывает продать «Лесту» частному инвестору",
            "summary": "осенью", "url": "https://rb.ru/news/minfin-lestu/",
            "date": "2026-09-03", "source_id": "tg:dealsma"}
    names = {"tg:dealsma": "@dealsma"}
    props = enrich.proposals(deal, item, names, {})
    src_props = [p for p in props if p[0] == "src"]
    # Сверяем с ОБЩЕЙ таблицей изданий, а не с захардкоженной строкой: 9 сентября
    # 2026 в таблицу добавили «rb.ru → Rusbase» (издание называется так, домен —
    # сокращение), и тест покраснел на верной правке, потому что держал не сам
    # инвариант, а запасной вариант подписи «RB.ru» из `display_name()`.
    from pipeline.source_names import edition_label
    label = src_props[0][1][0]
    assert src_props and label == edition_label("https://rb.ru/news/minfin-lestu/"), \
        "источник обязан называться по домену ссылки, а не по имени ленты"
    assert label != "@dealsma" and not label.startswith("tg:"), \
        "подпись — имя издания, а не внутренний id ленты"


def _write_hold_file(tmp_path, name, drafts):
    import json as _json
    hold_dir = tmp_path / "data" / "inbox" / "hold"
    hold_dir.mkdir(parents=True, exist_ok=True)
    (hold_dir / name).write_text(_json.dumps({"drafts": drafts}), encoding="utf-8")
    return hold_dir


def test_raw_screen_deduplicates_the_same_draft_across_hold_files(tmp_path, monkeypatch):
    """Тот же дефект, что чинили в approve.py: недорешенный черновик
    переносится в КАЖДЫЙ следующий дневной hold-файл, пока по нему нет
    решения — `all_raw_drafts()` обязан вернуть его один раз, а не по разу
    за файл, иначе список на отсев дублируется вместе с решениями."""
    import raw_screen
    draft = {"draft_id": "dX", "title": "Один и тот же черновик", "date": "2026-08-01"}
    _write_hold_file(tmp_path, "2026-08-18.json", [draft])
    _write_hold_file(tmp_path, "2026-08-19.json", [draft])
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    out = raw_screen.all_raw_drafts()
    assert len(out) == 1


def test_raw_screen_undecided_skips_id_title_and_batch_duplicates(tmp_path, monkeypatch):
    """`undecided()` обязан фильтровать теми же тремя признаками, что
    `send_drafts.build_plan()` — решено по draft_id, решено по заголовку
    (id меняется от прогона к прогону), дубль внутри партии."""
    import promote
    import raw_screen
    drafts = [
        {"draft_id": "d1", "title": "Решено по id"},
        {"draft_id": "d2", "title": "Решено по заголовку — новый id"},
        {"draft_id": "d3", "title": "Дубль внутри партии", "dup_in_batch": True},
        {"draft_id": "d4", "title": "Свежее, никем не тронуто"},
    ]
    _write_hold_file(tmp_path, "2026-08-21.json", drafts)
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    state = {"decided_raw": {"d1": "drop"},
             "raw_titles": {promote.raw_key("Решено по заголовку — новый id"): "auto-drop"}}
    left = raw_screen.undecided(state)
    assert [d["draft_id"] for d in left] == ["d4"]


def test_raw_screen_drop_writes_auto_drop_and_blocks_regate(tmp_path, monkeypatch):
    """`--drop --write` метит решенным ОТДЕЛЬНЫМ от ручного 'drop' значением
    ('auto-drop' — аудит различает, кто решил), и то же самое сырье,
    передрафченное завтра под новым draft_id с тем же заголовком, не должно
    заново пройти ворота `promote.py` (rejected_titles)."""
    import promote
    import raw_screen
    draft = {"draft_id": "dW", "title": "Выкуп, каравай и икона в банкетном зале"}
    _write_hold_file(tmp_path, "2026-08-21.json", [draft])
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    state_path = tmp_path / "moderation_state.json"
    monkeypatch.setattr(promote, "STATE", str(state_path))

    rc = raw_screen.apply_drop(["dW"], "свадебный гайд, не сделка", write=True)
    assert rc == 0
    state = promote.load_state()
    assert state["decided_raw"]["dW"] == "auto-drop"
    title_key = promote.raw_key(draft["title"])
    assert state["raw_titles"][title_key] == "auto-drop"

    # то же сырье под новым draft_id, тем же заголовком, назавтра —
    # rejected_titles (promote.py) обязан его знать
    rejected = {k for k, v in state.get("raw_titles", {}).items()
               if v == "drop" or v == "auto-drop" or str(v).startswith("enrich:")}
    assert title_key in rejected


def test_raw_screen_enrich_marks_decided_without_dropping_the_story(tmp_path, monkeypatch):
    """`--enrich draft_id=deal_id` метит черновик решенным (не спросит
    повторно), но НЕ вердиктом 'drop' — это дополнение к уже известной
    сделке (случай Alumni Partners/«Полекс»: объявление консультанта),
    аудит обязан отличать этот случай от мусора."""
    import promote
    import raw_screen
    draft = {"draft_id": "dE", "title": "Юрфирма сопровождала сделку по «Полексу»"}
    _write_hold_file(tmp_path, "2026-08-21.json", [draft])
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    state_path = tmp_path / "moderation_state.json"
    monkeypatch.setattr(promote, "STATE", str(state_path))

    # С 23 ноября 2026 отметка ставится после чтения: исход, цитата из статьи,
    # обоснование; карточка должна существовать.
    monkeypatch.setattr(raw_screen, "_card_by_id", lambda i: {"id": i, "date": "2026-08-20", "status": "Закрыта",
                                                             "title": "Покупка «Полекса»"})
    assert raw_screen.apply_enrich([("dE", "gpoleks123")], write=True) == 1
    rc = raw_screen.apply_enrich(
        [("dE", "gpoleks123")], write=True, mode="nothing_new",
        reason="фирма объявила о сопровождении уже описанной сделки, новых фактов о сделке нет",
        quote="Команда фирмы сопровождала покупателя в сделке по приобретению компании, закрытой в августе")
    assert rc == 0
    state = promote.load_state()
    assert state["decided_raw"]["dE"] == "enrich:gpoleks123"
    assert state["enrich_log"]["dE"]["mode"] == "nothing_new" and state["enrich_log"]["dE"]["quote"]


def test_raw_screen_refuses_dropping_an_unknown_draft_id(tmp_path, monkeypatch):
    """Опечатка в id не должна молча ничего не сделать — честный отказ,
    как и у остальных отметок review.py/approve.py."""
    import raw_screen
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    rc = raw_screen.apply_drop(["не-существует"], "проверка", write=True)
    assert rc == 1


def test_read_notes_reply_sends_to_the_stored_chat_and_message(monkeypatch):
    """`--reply <id> "текст"` бьет в Telegram с `reply_to_message_id` из
    заметки — раздел C MILESTONES_BRIEF.md (22 августа): без этого рутина
    подтверждала заметку мгновенно, но содержательного ответа не давала
    никогда, и второй человек в группе не видел, что рутина вообще прочитала."""
    import read_notes
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(read_notes, "fetch_notes",
                        lambda: [{"id": 56, "deal_id": "gnote1", "chat_id": "111",
                                  "reply_message_id": 777, "verdict": "note"}])
    calls = []

    class _Resp:
        status_code = 200
        def json(self):
            return {"ok": True}

    def _fake_post(url, json=None, timeout=None):
        calls.append((url, json))
        return _Resp()

    import httpx as _httpx
    monkeypatch.setattr(_httpx, "post", _fake_post)

    ok = read_notes.send_reply(56, "Это отдельная веха, а не новая сделка.")
    assert ok is True
    assert calls, "запрос к Telegram не ушел"
    url, body = calls[0]
    assert "bot" in url and "sendMessage" in url
    assert body["chat_id"] == "111" and body["reply_to_message_id"] == 777
    assert body["text"] == "Это отдельная веха, а не новая сделка."


def test_read_notes_reply_refuses_without_a_reply_target(monkeypatch):
    """Заметка без chat_id/reply_message_id (старая, до 22 августа) — честный
    отказ, а не тихая попытка отправить в никуда."""
    import read_notes
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(read_notes, "fetch_notes",
                        lambda: [{"id": 1, "deal_id": "gx", "chat_id": None,
                                  "reply_message_id": None, "verdict": "note"}])
    ok = read_notes.send_reply(1, "текст")
    assert ok is False


def test_weekly_researched_stamp_requires_deep_researched_first():
    """`weekly_researched` — второй из трех уровней (неделя после появления
    карточки), дельта ПОВЕРХ `deep_researched`, а не независимая отметка.
    Отметка идемпотентна тем же способом, что `reviewed` и `deep_researched`.
    """
    import review
    card = {"id": "w"}
    assert review.stamp_weekly_researched(card, day="2026-08-17") is False, \
        "без deep_researched второй уровень не должен ставиться"
    assert "weekly_researched" not in card

    assert review.stamp_deep_researched(card, day="2026-08-10") is True
    assert review.stamp_weekly_researched(card, day="2026-08-17") is True
    assert card["weekly_researched"] == "2026-08-17"
    assert review.stamp_weekly_researched(card, day="2026-08-20") is False
    assert card["weekly_researched"] == "2026-08-17", "повторный прогон переписал дату"


def test_followup_researched_stamp_requires_weekly_researched_first():
    """`followup_researched` — третий, самый поздний уровень (месяц после
    появления карточки), дельта ПОВЕРХ `weekly_researched` (а через него —
    и поверх `deep_researched`), а не независимая отметка. Владелец
    16 августа: приток видит только 51 источник реестра, а то, что
    публикуется позже — поздние объявления консультантов, смена статуса, —
    сейчас не ловится ничем; нужен третий проход, но он не имеет смысла без
    второго. Отметка идемпотентна тем же способом, что `reviewed` и
    `deep_researched`.
    """
    import review
    card = {"id": "z"}
    assert review.stamp_followup_researched(card, day="2026-09-15") is False, \
        "без weekly_researched третий уровень не должен ставиться"
    assert "followup_researched" not in card

    assert review.stamp_deep_researched(card, day="2026-08-10") is True
    assert review.stamp_followup_researched(card, day="2026-09-15") is False, \
        "deep_researched без weekly_researched — третий уровень все еще рано"
    assert review.stamp_weekly_researched(card, day="2026-08-17") is True
    assert review.stamp_followup_researched(card, day="2026-09-15") is True
    assert card["followup_researched"] == "2026-09-15"
    assert review.stamp_followup_researched(card, day="2026-10-01") is False
    assert card["followup_researched"] == "2026-09-15", "повторный прогон переписал дату"


def test_mark_deep_auto_backfills_weekly_and_followup_when_window_already_passed():
    """Владелец 16 августа: «нам же нет смысла эти же которые сейчас
    просматриваем месячно делать?» — и был прав. Почти весь бэклог
    REVISION_BRIEF несет `added=2026-07-15`; к моменту, когда до карточки
    доходят руки, с добавления в базу прошло больше месяца, и `--mark-deep`
    в этот день значит, что `deep_researched` УЖЕ случился на 30+ день
    после `added`. Без этой правки такая карточка немедленно попадала бы
    в очереди второго и третьего уровня с нулевым отступом от только что
    законченного первого прохода — 40 карточек партий 2 и 3 обнаружились в
    этом состоянии прямо в базе. `stamp_deep_researched` теперь закрывает
    оба следующих уровня сам, тем же днем, что и первый — второй при
    разрыве от 7 дней, третий при разрыве от 30, независимо друг от друга.
    """
    import review
    old_card = {"id": "old", "added": "2026-07-15"}
    assert review.stamp_deep_researched(old_card, day="2026-08-16") is True
    assert old_card["weekly_researched"] == "2026-08-16", \
        "32 дня между added и deep_researched — недельное окно тоже пройдено"
    assert old_card["followup_researched"] == "2026-08-16", \
        "32 дня между added и deep_researched — месячное окно тоже пройдено"

    # Свежая карточка — ни одно окно еще не пройдено, автозакрытия быть не должно.
    fresh_card = {"id": "fresh", "added": "2026-08-10"}
    assert review.stamp_deep_researched(fresh_card, day="2026-08-16") is True
    assert "weekly_researched" not in fresh_card, \
        "6 дней между added и deep_researched — рано закрывать даже второй уровень"
    assert "followup_researched" not in fresh_card

    # Между неделей и месяцем — только второй уровень закрыт, третий еще впереди.
    mid_card = {"id": "mid", "added": "2026-08-06"}
    assert review.stamp_deep_researched(mid_card, day="2026-08-16") is True
    assert mid_card["weekly_researched"] == "2026-08-16", \
        "10 дней между added и deep_researched — недельное окно пройдено"
    assert "followup_researched" not in mid_card, \
        "10 дней — месячное окно еще не пройдено"

    # Ровно на границе недели (7 дней).
    week_boundary_card = {"id": "week-boundary", "added": "2026-08-09"}
    assert review.stamp_deep_researched(week_boundary_card, day="2026-08-16") is True
    assert week_boundary_card["weekly_researched"] == "2026-08-16"
    assert "followup_researched" not in week_boundary_card

    # Ровно на границе месяца (30 дней).
    boundary_card = {"id": "boundary", "added": "2026-07-17"}
    assert review.stamp_deep_researched(boundary_card, day="2026-08-16") is True
    assert boundary_card["weekly_researched"] == "2026-08-16"
    assert boundary_card["followup_researched"] == "2026-08-16"

    # Без added (кураторская запись без даты) — не падает, просто не бэкфиллит.
    no_added_card = {"id": "no-added"}
    assert review.stamp_deep_researched(no_added_card, day="2026-08-16") is True
    assert "weekly_researched" not in no_added_card
    assert "followup_researched" not in no_added_card


def test_every_fixed_card_carries_a_reviewed_mark():
    """Карточка, к которой применялась правка чтением, помечена прочитанной.

    Отметка — единственное, что отличает «не читали» от «читали, добавить
    нечего»: без нее пропуск шага чтения незаметен, пока источник не откроет
    человек (так владелец 8 августа нашел пустую карточку NexTouch/«Квант»
    при 326 КБ текста статьи в кэше притока).
    """
    import review
    base = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    cards = {d["id"]: d for d in base["deals"]}
    pending_file = ROOT / "static" / "data" / "pending.json"
    if pending_file.exists():
        cards.update({c["id"]: c for c in
                      json.loads(pending_file.read_text(encoding="utf-8"))["cards"]})
    unmarked = [f["id"] for f in review.FIXES
                if f["id"] in cards and not cards[f["id"]].get("reviewed")]
    assert not unmarked, ("карточки с правками чтения не помечены прочитанными "
                          "(запустите review.py --write): %s" % sorted(set(unmarked))[:5])
    # Формат отметки — дата, а не булево: по ней ищут давно не читанные.
    for d in cards.values():
        if d.get("reviewed"):
            assert re.match(r"^\d{4}-\d{2}-\d{2}$", str(d["reviewed"])), \
                "reviewed должен быть датой ГГГГ-ММ-ДД: %r" % d["reviewed"]


def test_full_text_fetch_skips_already_cached_urls(monkeypatch, tmp_path):
    """Дозабор не качает статью второй раз: повторный прогон promote не должен
    ходить по тем же адресам (лимиты чужих сайтов, время прогона).

    Проверяется без сети и без реального data/inbox/raw — эта папка в git не
    хранится (.gitignore), значит в свежем контейнере ее нет вовсе: тест,
    полагавшийся на файл в НАСТОЯЩЕМ data/inbox/raw, зелен только в той
    сессии, где он уже был создан вручную, и красен в любой другой (см. урок
    CLAUDE.md про сетевую политику одной сессии — родня того же класса
    ошибки). Кэш строится тут же, во временной директории.
    """
    import fetch_article_texts as articles
    monkeypatch.setattr(articles, "RAW", str(tmp_path))
    cache_file = tmp_path / "2026-08-01-articles.jsonl"
    cache_file.write_text(json.dumps({
        "url": "https://www.tadviser.ru/a/589723",
        "title": "проверка кэша",
        "summary": "текст статьи для проверки кэша" * 10,
    }, ensure_ascii=False) + "\n", encoding="utf-8")

    cached = articles.already_fetched()
    assert "https://www.tadviser.ru/a/589723" in cached, \
        "кэш полных текстов не читается (метод already_fetched)"
    got, lost = articles.fetch_and_store(
        [("test", "https://www.tadviser.ru/a/589723", "проверка кэша")], write=False)
    assert (got, lost) == (0, 0), "закэшированный адрес ушел в сеть повторно"


def test_triage_ignores_the_full_text_article_cache(monkeypatch, tmp_path):
    """`triage.py` не должен принимать кэш `fetch_article_texts.py` за свежую
    ленту: `<дата>-articles.jsonl` начинается с той же даты, что и
    `<дата>.jsonl`, и без явного исключения оба файла проходили один и тот же
    `startswith(day)`. Запись кэша несет только `url`/`title`/`summary` (без
    `date`/`source_id`) — 1 сентября 2026 это трижды подряд породило
    дублирующий мусорный `events[]` на уже известной карточке
    (`draft.guess_event()` получал `date=None` -> `'unknown'`, и дедуп по
    `(kind, date)` в `enrich.py` не срабатывал против настоящей даты первого
    события). Проверяем сам источник данных — `read_raw` — а не косвенно
    через `guess_event`, чтобы тест падал ровно там, где было сломано.
    """
    from datetime import datetime, timezone
    import triage
    monkeypatch.setattr(triage, "RAW", str(tmp_path))
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    feed_row = {"title": "настоящая новость дня", "url": "https://example.ru/a",
                "date": day, "source_id": "web:example.ru"}
    (tmp_path / f"{day}.jsonl").write_text(
        json.dumps(feed_row, ensure_ascii=False) + "\n", encoding="utf-8")

    cache_row = {"url": "https://example.ru/a", "title": "настоящая новость дня",
                 "summary": "полный текст статьи, скачанный отдельным шагом"}
    (tmp_path / f"{day}-articles.jsonl").write_text(
        json.dumps(cache_row, ensure_ascii=False) + "\n", encoding="utf-8")

    rows = triage.read_raw(False)
    assert rows == [feed_row], (
        "read_raw обязан читать только настоящую ленту дня, "
        "а не кэш полных текстов статей: %r" % rows)


# ---------- статус прогона в консоль основателей (ops_status.py) ----------

sys.path.insert(0, str(ROOT / "pipeline"))
import ops_status  # noqa: E402
import source_names  # noqa: E402


def test_ops_status_reports_success_to_the_console():
    """«Прогон был, ничего не нашлось» и «прогона не было вовсе» до 9 августа
    выглядели снаружи одинаково — молчанием (см. урок в CLAUDE.md про
    пропавший из расписания триггер притока). Статус обязан реально уйти
    подставному клиенту, а не только напечататься в лог, который никто не
    читает."""
    client = _FakeClient([{"ok": True, "result": {"message_id": 1}}])
    ok, why = ops_status.post_status(client, "TOKEN", "-1001", "приток: 32 кандидата, 0 новых")
    assert ok and why is None
    url, payload = client.calls[0]
    assert url == "https://api.telegram.org/botTOKEN/sendMessage"
    assert payload["chat_id"] == "-1001"
    assert "0 новых" in payload["text"]


def test_ops_status_honestly_reports_telegram_error():
    client = _FakeClient([{"ok": False, "description": "chat not found"}])
    ok, why = ops_status.post_status(client, "TOKEN", "-1001", "качество: нечего доработать")
    assert not ok
    assert "chat not found" in why


def test_quality_report_links_cards_and_counts_the_whole_queue():
    """Просьба владельца 21 августа, две части сразу.

    1. Имена дополненных карточек — ссылки на сами карточки, а не голый
       текст: из отчета «дополнили X» должно быть видно, что именно
       дополнили, в один клик.
    2. Остаток считает САМ скрипт по всем трем уровням очереди и печатает
       всегда: рутина передавала `--left` только по уровню, по которому
       работала, — закрыла дневной в ноль, и строка исчезала, хотя
       недельная и месячная очереди не пусты («как узнать, сколько еще
       переносить?»)."""
    base = {
        "deals": [
            # дополненная карточка — имя должно стать ссылкой
            {"id": "gaaa11111", "title": "Сделка «Альфа-Тест»",
             "added": "2026-08-01", "reviewed": "2026-08-01",
             "deep_researched": "2026-08-01", "weekly_researched": "2026-08-10",
             "followup_researched": "2026-08-10"},
            # дневная очередь: прочитана, полного обыска нет, старше суток
            {"id": "gbbb22222", "title": "Сделка «Бета-Тест»",
             "added": "2026-08-01", "reviewed": "2026-08-01"},
            # недельная: обыск был, недельной сверки нет, старше 7 дней
            {"id": "gccc33333", "title": "Сделка «Гамма-Тест»",
             "added": "2026-08-01", "reviewed": "2026-08-01",
             "deep_researched": "2026-08-02"},
            # слишком свежая для любой очереди — не должна считаться
            {"id": "gddd44444", "title": "Сделка «Дельта-Тест»",
             "added": "2099-01-01", "reviewed": "2099-01-01"},
        ],
        "companies": {},
    }
    from datetime import date
    day, week, month = ops_status.reading_queues(base, today=date(2026, 8, 21))
    assert (day, week, month) == (1, 1, 0)

    text = ops_status.render_quality(did="", ids=["gaaa11111"], facts=2, base=base)
    assert '/#/deal/gaaa11111"' in text, text
    assert "«Альфа-Тест»" in text
    assert "Еще в очереди на проверку" in text
    assert "1 — первое полное чтение" in text
    assert "1 — недельная сверка" in text
    # пустая очередь называется пустой, а не пропадает из отчета
    empty = {"deals": [], "companies": {}}
    text2 = ops_status.render_quality(did="Проверили платформу.", base=empty)
    assert "очередь пуста" in text2


def test_quality_report_month_line_does_not_read_as_posts_this_month():
    """22 августа владелец прочитал «837 — месячная» как «837 постов вышло
    за месяц» и спросил, не бесполезна ли такая проверка для месячного
    поста. Строка на самом деле про СТАРЫЕ карточки (обычно давно в базе, а
    не опубликованные недавно), которым положена легкая сверка на новые
    факты, — и число просто растет разом, когда опустевает недельная
    очередь. Голое «N — месячная» это не объясняло; текст обязан называть,
    что именно проверяется."""
    from datetime import date
    base = {
        "deals": [
            {"id": "geee55555", "title": "Сделка «Эпсилон-Тест»",
             "added": "2026-01-01", "reviewed": "2026-01-01",
             "deep_researched": "2026-01-02", "weekly_researched": "2026-01-10"},
        ],
        "companies": {},
    }
    day, week, month = ops_status.reading_queues(base, today=date(2026, 8, 21))
    assert (day, week, month) == (0, 0, 1)
    text = ops_status.render_quality(did="Проверили платформу.", base=base)
    assert "1 — месячная" not in text
    assert "старых карточек" in text and "новые факты" in text


def test_quality_report_shows_fns_budget_line_only_when_routine_provides_it():
    """23 августа: строку остатка квоты ФНС печатаем, только если рутина в
    этот прогон реально ходила в API-ФНС и передала готовую строку —
    ops_status.py сам сети не касается, чтобы отчет не стал источником
    побочных трат."""
    text_with = ops_status.render_quality(
        did="Проверили платформу.",
        fns_budget="Квота ФНС: search 482/3000, bo 164/3000 (до 2027-08-17)")
    assert "💳" in text_with and "Квота ФНС" in text_with

    text_without = ops_status.render_quality(did="Проверили платформу.")
    assert "💳" not in text_without and "Квота ФНС" not in text_without


def test_ops_status_main_without_token_does_not_pretend_to_send(monkeypatch, capsys):
    """Без токена/чата — честная строка в лог прогона, а не тихая имитация
    успеха (тот же принцип, что у send_telegram.py без TELEGRAM_BOT_TOKEN)."""
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_REVIEW_GROUP_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_REVIEW_CHAT_IDS", raising=False)
    assert ops_status.main(["публикация", "--nothing"]) == 1
    # Формулировка сменилась 7 сентября 2026 вместе с переходом на общий
    # адрес консоли (console_chats): проверяем смысл — что отправки не было
    # и что текст показан целиком, а не буквальную фразу.
    out = capsys.readouterr().out
    assert "Некому отправлять" in out and "вот что ушло бы" in out


def test_ops_status_main_requires_text():
    assert ops_status.main([]) == 1


def test_ops_status_intake_report_goes_to_the_site_and_only_a_failure_to_the_console(monkeypatch, capsys):
    """5 октября 2026, владелец: сводку притока — «1 раз в день в 18:00».
    Обычный отчет прогона уходит сайту (там копится до вечерней сводки) и в
    консоль не пишется; сбой уходит в консоль сразу; сайт не принял цифры —
    отчет идет в консоль по-старому, чтобы молчание рутины не выглядело
    тихим днем."""
    calls = []
    monkeypatch.setattr(ops_status, "post_status",
                        lambda *a, **k: (calls.append(1) or (True, None)))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setattr(ops_status.console_topics, "console_chats", lambda: ["-1001"])
    monkeypatch.setattr(ops_status.console_topics, "channel_leak_note", lambda: None)
    handed = []
    monkeypatch.setattr(ops_status, "send_intake_run",
                        lambda *a, **k: (handed.append(a) or (True, "прогонов в копилке дня: 4")))
    assert ops_status.main(["приток", "--looked", "50", "--cards", "3", "--screened", "2"]) == 0
    assert handed == [(50, 0, 3, 2)] and calls == []
    assert "18:00" in capsys.readouterr().out

    assert ops_status.main(["приток", "--broken", "лента ТАСС не отвечает"]) == 0
    assert calls == [1] and len(handed) == 1

    calls.clear()
    monkeypatch.setattr(ops_status, "send_intake_run", lambda *a, **k: (False, "сайт ответил 502"))
    assert ops_status.main(["приток", "--looked", "50", "--cards", "0", "--screened", "0"]) == 0
    assert calls == [1]
    assert "сайт ответил 502" in capsys.readouterr().out


def test_ops_status_refuses_internal_jargon_reaching_the_console():
    """Ровно те две фразы, которые владелец прислал 9 августа как непонятные
    партнеру. Тот же класс ошибки, что «знаменатель» и «bulk» на экране сайта
    (CLAUDE.md), только вылез в отчетах рутин."""
    assert ops_status.find_jargon('G7 — дочитана карточка, 6 полей заполнено')
    assert ops_status.find_jargon('очередь решений пуста, 6 внутри 24ч тишины')
    assert ops_status.find_jargon('карточка ушла в предпросмотр, from_ingest')
    # Человеческая формулировка того же самого проходит.
    assert not ops_status.find_jargon(
        'Дополнили карточку «Родные поля» — перенесли 6 фактов из статьи.')


def test_ops_status_jargon_pattern_does_not_catch_deal_names():
    """23 августа 2026 отчет про карточку Capital Group/ТВК «Тишинка»
    отклонило собственное правило ops_status.py: `тишин\\w+` без границы
    слова совпадало внутри имени сделки. Тот же класс дефекта, что уже
    записан в CLAUDE.md («ствол словаря без границы слова ловится внутри
    чужого слова»), только здесь — в JARGON, а не в словаре отраслей."""
    assert not ops_status.find_jargon(
        'Нашли суд по несостоявшейся сделке Capital Group/ТВК «Тишинка».')
    assert not ops_status.find_jargon(
        'Иск подан по объекту на Тишинской площади.')
    # Настоящий жаргон по-прежнему ловится во всех словоформах.
    assert ops_status.find_jargon('карточки выйдут сами в тишине')
    assert ops_status.find_jargon('6 внутри 24ч тишины')
    assert ops_status.find_jargon('решение примут в тишину')


def test_ops_status_does_not_send_when_jargon_slipped_in(monkeypatch, capsys):
    """Мало найти жаргон — надо не отправить. Иначе проверка декоративная."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-1001")
    monkeypatch.setattr(ops_status, "post_status",
                        lambda *a, **k: pytest.fail("жаргон ушел в консоль"))
    assert ops_status.main(["качество", "--did", "G7: дочитана карточка"]) == 1
    assert "жаргон" in capsys.readouterr().out


def test_ops_status_writes_human_russian_with_correct_plurals():
    """Партнер читает «6 карточек», а не «6 карточка»: склонение — часть
    понятности, а не украшение."""
    assert "1 карточка выйдут" not in ops_status.render_publish(nothing=True, soon=1)
    assert "1 проект карточки" in ops_status.render_publish(nothing=True, soon=1)
    assert "3 проекта карточек" in ops_status.render_publish(nothing=True, soon=3)
    assert "6 проектов карточек" in ops_status.render_publish(nothing=True, soon=6)
    # 1633 -> «новости» (оканчивается на 3), 1635 -> «новостей», 11 -> «новостей»
    # (11–14 — исключение, несмотря на последнюю цифру).
    assert "1633 новости" in ops_status.render_intake(looked=1633)
    assert "1635 новостей" in ops_status.render_intake(looked=1635)
    assert "11 новостей" in ops_status.render_intake(looked=11)
    assert "1 новость" in ops_status.render_intake(looked=1)


def test_ops_status_empty_run_says_so_plainly():
    """Пустой прогон обязан быть внятным, а не молчаливым — иначе возвращаемся
    к тому, из-за чего приток простоял несколько дней незамеченным."""
    text = ops_status.render_publish(nothing=True)
    assert "публиковать нечего" in text.lower()
    assert "тихие дни" in ops_status.render_intake(looked=1633)
    assert "чинить нечего" in ops_status.render_quality()


def test_ops_status_offers_buttons_only_when_there_is_something_to_show():
    assert ops_status.queue_keyboard(0, 0) is None
    kb = ops_status.queue_keyboard(6, 4)["inline_keyboard"][0]
    assert [b["callback_data"] for b in kb] == ["show:soon", "show:held"]
    assert ops_status.queue_keyboard(6, 0)["inline_keyboard"][0][0]["callback_data"] == "show:soon"
    # «Ждет прочтения» — третья, отдельная причина ждать (не «скоро выйдет»,
    # не «придержано человеком») — своя кнопка между ними.
    kb3 = ops_status.queue_keyboard(6, 4, 2)["inline_keyboard"][0]
    assert [b["callback_data"] for b in kb3] == ["show:soon", "show:held"]  # очередь притока — не владельцу


def test_site_answers_the_queue_buttons():
    """Кнопка, на которую никто не отвечает, выглядит рабочей и молчит — тот
    же класс, что забытый callback_query в подписке вебхука (CLAUDE.md)."""
    src = (ROOT / "app" / "console.py").read_text(encoding="utf-8")
    assert "show:(soon|held|raw|unread)" in src, "сайт не разбирает callback_data кнопок отчета"
    assert "Очередь видят только владелец и партнер" in src, "нет проверки права"


# ---------- предмет сделки в именительном падеже (casing.py) ----------

def test_asset_case_matches_the_four_examples_owner_reported():
    """9 августа владелец нашел падеж в постах канала — ровно эти четыре
    карточки на скриншотах ('МКБ/Дальневосточный банк', 'Еврострой',
    'Ситилинк/Lay's', 'Аптечная сеть 36,6/Диалог')."""
    cases = [
        ("Дальневосточного банка", "Дальневосточный банк"),
        ("производственную базу", "производственная база"),
        ("производителе картошки для чипсов Lay’s",
         "производитель картошки для чипсов Lay’s"),
        ("московского фармритейлера «Диалог»",
         "московский фармритейлер «Диалог»"),
    ]
    for old, new in cases:
        got, changed = casing.to_nominative_asset(old)
        assert changed and got == new, (old, got)


def test_asset_case_leaves_percent_and_number_phrases_alone():
    """После «%» или числительного дальше идет управляемый родительный
    («96% акций», «45% сети», «5 гектаров земли») — это НЕ сказуемое,
    трогать нельзя. Первая версия правила именно тут дала ложные срабатывания
    ('45% сети X' -> '45% сеть X')."""
    for phrase in ("96% акций Челябинского завода металлоконструкций",
                   "45% сети «Глобус Гурмэ»",
                   "5 гектаров земли в бывшей промзоне «Свиблово»",
                   "14% в группе «Полипластик»"):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_never_touches_quoted_names():
    """Имя/бренд в кавычках не склоняем — но узнаем его по ЗАГЛАВНОЙ БУКВЕ
    ядра, а не по самому факту кавычек.

    Первая версия правила отказывалась работать, если кавычки встречались
    где угодно во фразе, — и молчала на 244 предметах из 1027 (замер по
    точке производства, см. docstring casing.py): у предмета почти всегда
    есть хвост с названием, и запрет, написанный для головы, глушил всю
    фразу. Теперь запрет проверяется там, где он и задуман."""
    for phrase in ('сети «Здоровый город» в Воронежской области',
                   '«Моторику» (производителя бионических протезов)',
                   '«Уфабурмаша»'):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase
    # А нарицательное в кавычках — склоняем, кавычки остаются на месте.
    got, changed = casing.to_nominative_asset('бывшую лизинговую «дочку» Mercedes-Benz')
    assert changed and got == 'бывшая лизинговая «дочка» Mercedes-Benz'


def test_asset_case_skips_ambiguous_word_forms():
    """«права» — одна и та же словоформа для родительного ед. числа («права»
    закона) и именительного/винительного мн. числа («права» = rights); без
    контекста предложения смена числа исказила бы смысл ('право' вместо
    'права'). Тот же класс защиты, что для plural/singular неоднозначности."""
    for phrase in ('права на СУБД «Персей»', 'права на три гинекологических препарата'):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_skips_capitalized_bare_words():
    """Слово с заглавной буквы похоже на имя/бренд — pymorphy угадывает
    падеж бренда наугад ('Рив Гош' -> 'Рив Гоши', 'Квант' -> 'Кванты',
    'Оней Банк' -> 'Они Банк' были реальными ложными срабатываниями)."""
    for phrase in ('Рив Гош', 'Квант', 'Оней Банк', 'Синтезе'):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_leaves_dependent_genitive_after_the_head_alone():
    """Голова словосочетания — ПЕРВОЕ существительное; все, что после нее
    (зависимый родительный/предложный оборот), не трогаем. 'Группа компаний
    X' и 'Магазин приложений X' уже согласованы — голова 'Группа'/'Магазин'
    стоит в именительном, а 'компаний'/'приложений' — верный родительный."""
    for phrase in ('Группа компаний «Зельгрос Россия»', 'Магазин приложений RuStore'):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_is_a_noop_on_already_nominative_phrases():
    for phrase in ('здание Рижского вокзала', 'мажоритарная доля в «Еаптеке»',
                   'торговый комплекс «Среда. Царицыно» на юге Москвы'):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_keeps_the_prefix_of_a_compound_word():
    """Регистр берем посимвольно у исходного слова: pymorphy отдает лемму
    строчными, и «ИТ-компанию» превращалось в «Ит-компания». Заодно проверка,
    что аббревиатура в начале слова не считается именем бренда — имя узнаем
    по ПОСЛЕДНЕЙ части составного слова («Рив-Гош» — имя, «ИТ-компанию» —
    нарицательное)."""
    got, changed = casing.to_nominative_asset("казахстанскую ИТ-компанию Bilim Group")
    assert changed and got == "казахстанская ИТ-компания Bilim Group"


def test_asset_case_refuses_when_the_word_form_may_be_nominative_already():
    """«телеком провайдера «Уфанета»» превращалось в «телек провайдера»:
    лучший разбор «телеком» — творительный от «телек» (score 0,333), а два
    других дают именительный от «телеком» с ТОЙ ЖЕ вероятностью. Сравнивать
    надо словоформу, а не лемму. При этом шумный именительный терять нельзя:
    у «банка» он есть («банка» как емкость), но со score 0,045 против 0,955 —
    и именно на нем держится правка, с которой все началось."""
    got, changed = casing.to_nominative_asset("телеком провайдера «Уфанета»")
    assert not changed and got == "телеком провайдера «Уфанета»"
    got, changed = casing.to_nominative_asset("Дальневосточного банка")
    assert changed and got == "Дальневосточный банк"


def test_asset_case_uses_the_adjective_as_a_witness_of_the_case():
    """У женского 3-го склонения винительный совпадает с именительным
    («сеть»), и правило считало фразу уже нормальной — «частную сеть АЗС
    Elke Auto» уезжало в канал как есть. Падеж выдает прилагательное: если ни
    один его разбор не дает именительный, согласуем прилагательные, голову не
    трогая. Неоднозначное прилагательное («российская» — и им., и род.) такой
    уверенности не дает и правило молчит."""
    got, changed = casing.to_nominative_asset("частную сеть АЗС Elke Auto в Томске")
    assert changed and got == "частная сеть АЗС Elke Auto в Томске"
    for phrase in ("розничная сеть «Пятерочка»", "торговая сеть в Сибири"):
        got, changed = casing.to_nominative_asset(phrase)
        assert not changed and got == phrase


def test_asset_case_rule_measured_on_the_whole_base():
    """ЗАМЕР ВАЖНЕЕ ВПЕЧАТЛЕНИЯ, и мерить надо в точке ПРОИЗВОДСТВА.

    Первый замер правила («19 срабатываний на 183 сохраненных полях `asset`»)
    выглядел законченным — а по заголовкам, из которых предмет РОЖДАЕТСЯ,
    правило чинило 0 из 26 найденных косвенных. Здесь замер закреплен: гоняем
    `guess_parties()` с выключенной нормализацией по всем заголовкам базы и
    считаем, скольким предметам правило меняет падеж. Порог снизу — чтобы
    правка, снова заглушившая правило целиком (как запрет на кавычки во всей
    фразе), упала тестом, а не через месяц в канале.
    """
    import json
    import draft as drafter
    base = json.loads((ROOT / "static/data/deals_promoted.json").read_text(encoding="utf-8"))
    cards = base.get("deals") or base.get("cards") or []
    real = casing.to_nominative_asset
    drafter.to_nominative_asset = lambda s: (s, False)
    try:
        assets = []
        for c in cards:
            try:
                _, asset, _, _ = drafter.guess_parties(str(c.get("title") or ""))
            except Exception:
                continue
            if asset:
                assets.append(asset)
    finally:
        drafter.to_nominative_asset = real
    assert len(assets) > 900, f"предмет разбирается лишь у {len(assets)} заголовков"
    fixed = sum(1 for a in assets if real(a)[1])
    assert fixed >= 200, f"правило падежа чинит всего {fixed} предметов из {len(assets)}"


def test_draft_extraction_normalizes_asset_case():
    """Правило подключено в draft.py — тот же путь, каким собираются черновики
    притока, а не только отдельно проверенная функция."""
    import draft as drafter
    _, asset, _, _ = drafter.guess_parties("МКБ завершил присоединение Дальневосточного банка")
    assert asset == "Дальневосточный банк"


# ---------- механика учится на правках чтением (learn.py) ----------

def test_sum_is_refused_when_the_sentence_is_about_another_figure():
    """Самый дорогой класс вранья механики: число есть, оно верное, но это НЕ
    цена сделки. Три пойманных чтением случая — чистые инвестиции в лизинг,
    бухгалтерский убыток продавца, выручка предмета."""
    import draft as drafter
    cases = [
        'Сумму сделки в компании не раскрывают, однако уточняют, что после ее '
        'завершения чистые инвестиции в лизинг (ЧИЛ) «Флит Лизинга» превысят 32 млрд руб.',
        'Сумма сделки не раскрывается. Но по ее итогу Reckitt ожидает убыток '
        'на £175 млн (около 18 млрд руб.)',
        'По итогам 2025 года выручка операционной компании «Пролайф» сократилась '
        'примерно на пятую часть, до 711,7 млн руб.',
        # 23 октября 2026 (g5e1a7c24, tg:dealsma): заявление о нераскрытии и
        # число-оценка — в РАЗНЫХ предложениях, без общего ключевого слова
        # NOT_A_PRICE во втором; ловится отдельной глобальной проверкой
        # DEAL_SUM_UNDISCLOSED, а не построчной защитой.
        'Сумма сделки Официально не раскрывается. 300–500 млн руб. - оценка с '
        'учетом CAPEX советника управляющего фондом «Индустриальный код».',
    ]
    for text in cases:
        assert drafter.guess_sum(text), 'предпосылка теста: число тут вообще есть'
        assert drafter.sum_from_text(text) is None, text[:60]


def test_real_deal_sum_still_survives_the_guard():
    """Защита обязана быть узкой: обычная цена сделки проходит как раньше."""
    import draft as drafter
    assert drafter.sum_from_text('Сделка оценивается в 2 млрд руб.') == '2 млрд ₽'
    assert drafter.sum_from_text('«Флит Лизинг» купил актив за 404 млн рублей') == '404 млн ₽'


def test_generic_role_description_is_not_accepted_as_a_party_name():
    """«Владелец Yadro» — это не имя покупателя, а описание роли; настоящее имя
    в статье обычно есть, просто ниже заголовка. Молчание честнее."""
    import draft as drafter
    for name in ('Владелец Yadro', 'Бывший топ-менеджер «Лукойла»', 'ресторатора Флеганова',
                 'Экс-акционер Башкирской содовой компании', 'Группа инвесторов',
                 'Совладелец R-Vision', 'фонд под управлением «ВИМ Сбережения»'):
        assert drafter.is_generic_description(name), name
        assert drafter._named(name) is None, name


def test_real_party_names_pass_the_generic_description_guard():
    """Проверено на себе с обеих сторон: у роли-ОРГАНИЗАЦИИ имя свое
    («Группа «Астра»», «Группа Циан»), у роли-ЧЕЛОВЕКА — чужое."""
    import draft as drafter
    for name in ('«Аптечная сеть 36,6»', 'МКБ', 'Wildberries', 'ООО «Икс Холдинг»',
                 'Freedom Тимура Турлова', 'Семья бизнесмена Говора',
                 'Создатели «Ситилинка»', 'Группа «Астра»', 'Группа Циан', 'Холдинг Т1'):
        assert not drafter.is_generic_description(name), name


def test_learning_log_records_every_rejected_hypothesis_with_numbers():
    """Отвергнутая гипотеза с цифрами ценнее ненаписанного правила: без записи
    следующий прогон переоткрывает ее за токены. Каждая запись обязана нести
    замер и причину, а не только формулировку."""
    import learn
    assert learn.REJECTED and learn.LEARNED
    for entry in learn.REJECTED + learn.LEARNED:
        for key in ('date', 'field', 'rule', 'measured', 'result'):
            assert entry.get(key), (entry.get('rule'), key)
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', entry['date'])
    for entry in learn.REJECTED:
        assert entry.get('why'), entry['rule']


def test_post_proofreading_catches_the_case_that_reached_readers():
    """Вычитка обязана ловить ровно то, что 9 августа ушло в канал четырьмя
    постами подряд. Проверено на себе: на исправленном тексте — молчит."""
    import check_post
    bad = ('<b>МКБ завершил присоединение</b>\n\n'
           'Предмет: Дальневосточного банка\nПокупатель: МКБ\n\nСтатус: Закрыта')
    assert any('косвенный падеж' in p for p in check_post.check(bad))
    good = bad.replace('Дальневосточного банка', 'Дальневосточный банк')
    assert not check_post.check(good)


def test_post_proofreading_catches_a_sentence_masquerading_as_a_party_name():
    """25 августа владелец увидел в канале «Покупатель: В периметр сделки
    вошли четыре объекта…» — целое предложение-описание вместо имени
    (Pridex/Multispace, ge283bafc). is_generic_description() его не ловит:
    он ищет родовое слово («Группа»/«Компания») В НАЧАЛЕ значения, а тут в
    начале обычный предлог. Правило иное — предлог в начале И точка в
    конце — проверено на всей базе (1436 строк Продавец/Покупатель, ни
    одного ложного срабатывания) отдельным замером до внедрения."""
    import check_post
    bad = ('<b>X</b>\n\nПокупатель: В периметр сделки вошли четыре объекта '
           'общей площадью 18,2 тысячи квадратных метров в Москве.')
    assert any('предложение-описание' in p for p in check_post.check(bad))
    # Деталь через тире законно бывает целым предложением — с именем ДО
    # тире правило молчит, проверяется только часть до тире.
    with_detail = ('<b>X</b>\n\nПокупатель: «Ромашка» — В 2024 году компания '
                  'вышла на рынок Санкт-Петербурга.')
    assert not check_post.check(with_detail), check_post.check(with_detail)


def test_post_proofreading_does_not_flag_legitimate_subjects():
    """Правило узкое: множественное число, прилагательное в именительном и
    доля с процентом — законные значения, их трогать нельзя."""
    import check_post
    for value in ('права на СУБД «Персей»', 'производственная база',
                  'московский фармритейлер «Диалог»', '96% акций Челябинского завода',
                  'Дальневосточный банк', 'здание Рижского вокзала',
                  'платформа персонализированных добавок Bioniq'):
        post = '<b>Заголовок</b>\n\nПредмет: %s\nПокупатель: МКБ' % value
        assert not check_post.check(post), (value, check_post.check(post))


def test_post_proofreading_catches_placeholders_and_empty_posts():
    import check_post
    assert any('undefined' in p for p in
               check_post.check('<b>X</b>\n\nСтатус: undefined\nСумма: 1 млрд ₽'))
    assert any('заглушкой' in p for p in
               check_post.check('<b>X</b>\n\nПредмет: —\nСумма: 1 млрд ₽'))
    assert any('нечего узнать' in p for p in
               check_post.check('<b>Просто заголовок</b>\n\nОтрасль: Банки'))


def test_send_telegram_proofreads_before_the_dry_run_report():
    """Задержанный пост должен быть виден В ПЛАНЕ: план читает человек, и
    первая версия проверки стояла ПОСЛЕ выхода из сухого прогона — то есть в
    плане ее не было видно вовсе."""
    import inspect
    import send_telegram
    src = inspect.getsource(send_telegram.main)
    proof = src.index('check_post.check')
    dry_exit = src.index('Сухой прогон с настоящим токеном')
    assert proof < dry_exit, 'вычитка стоит после выхода из сухого прогона'


def test_learning_log_separates_lies_from_silence():
    """Механика, которая соврала, и механика, которая промолчала, — разные
    классы: первое уезжает в базу и в канал как факт, второе дочитывается."""
    import learn, review
    classes = learn.failure_classes(review.FIXES)
    assert any(k[1] == 'СОВРАЛА' for k in classes)
    assert any(k[1] == 'промолчала' for k in classes)
    lied = sum(v for k, v in classes.items() if k[1] == 'СОВРАЛА')
    # «Промолчала» — пустое поле по одному канону (placeholders, бэклог D5):
    # «не раскрыта» на месте значения — тоже молчание, а не ложь.
    from pipeline import placeholders
    assert lied == sum(1 for f in review.FIXES if not placeholders.is_empty(f['old']))


def test_no_duplicate_fix_for_one_field():
    """Две записи на одно поле одной карточки — запрещены, теперь и между файлами.

    `main()` читает состояние карточки ОДИН раз в начале прогона и сверяет
    КАЖДУЮ запись таблицы с этим состоянием, не применяя промежуточные правки
    по цепочке. Поэтому две записи на одно поле не могут обе описывать текущую
    реальность: вторая всегда получит «поле уже другое». Когда таблица была
    одна, это ловилось глазами при редактировании; после разрезания на файлы
    партий (`fixes/*.py`) задвоение может приехать из ДВУХ РАЗНЫХ файлов —
    например, когда два потока читают пересекающиеся партии. Тест это ловит.

    Исключение — `src`: поле аддитивное, `already_applied` проверяет наличие
    адреса в списке, а не равенство, и несколько записей туда законны.
    """
    import collections
    import review
    seen = collections.Counter((f["id"], f["field"]) for f in review.FIXES
                               if f["field"] != "src")
    # Пересказ по фактам (write_card.py, 14.10.2026) — законная вторая запись:
    # прежние записи поля учтены отпечатком в `proofread_absorbed`, и
    # `already_applied` признает их до сверки состояния поля.
    # Карточка, ждущая решения владельца (`pending.json`, еще не в базе), несет
    # свой `proofread_absorbed` там же — смотреть только в базу дает ложный
    # дубль на карточке, которую придержали (28 октября 2026, g25a6766d).
    base = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    cards = {d["id"]: d for d in base["deals"]}
    pending_file = ROOT / "static" / "data" / "pending.json"
    stale = _queue_is_a_stale_copy()
    if pending_file.exists() and not stale:
        cards.update({c["id"]: c for c in
                      json.loads(pending_file.read_text(encoding="utf-8"))["cards"]})

    # Живая запись цепочки — та, чей отпечаток не поглощен; она одна и она
    # совпадает с тем, что поле несет сейчас. Где она стоит в порядке файлов,
    # не важно. До 13 ноября 2026 тест считал живой ПОСЛЕДНЮЮ запись
    # (`recs[:-1]`), а порядок `review.FIXES` — алфавит имен партий, не время:
    # архивные партии до 31 октября названы по карточке
    # (`written_<id>_2026_10_15`), новые — по дню (`written_2026_11_13_m208`,
    # `reread_2026_11_12_*`), и новая сортируется раньше старой (known_issues/
    # card.md, «absorb_fix_chain.py считает живой последнюю запись по порядку
    # файлов»: там же записано, как чинить — по совпадению с полем). Замер 13
    # ноября: 180 цепочек после вычитки 12–13 ноября, у всех прежние записи уже
    # поглощены, а единственная живая совпадает с полем — и стояла не последней.
    def absorbed_chain(key):
        recs = [f for f in review.FIXES if (f["id"], f["field"]) == key]
        card = cards.get(key[0]) or {}
        marks = (card.get("proofread_absorbed") or {}).get(key[1]) or []
        live = [f for f in recs if review.fix_fingerprint(f["new"]) not in marks]
        return not live or (len(live) == 1 and review.already_applied(live[0], card, base["companies"]))

    dups = [k for k, n in seen.items() if n > 1 and not absorbed_chain(k)
            and (k[0] in cards or not stale)]
    assert not dups, f"на одно поле приходится больше одной правки: {dups[:5]}"


def test_draft_self_checks_pass():
    """Самопроверки правил черновика и таблицы правок — здесь, а не при импорте.

    До 31 октября 2026 `draft.py` гонял `_industry_self_check()` и
    `_parties_self_check()` на каждом `import draft` (то есть в каждом посте,
    консоли и приемке), а `review.main()` — `_self_check()` на каждом прогоне.
    Теперь они проверяются тестом (и `review.py --self-check` по желанию)."""
    import draft as drafter
    import review
    drafter._industry_self_check()
    drafter._parties_self_check()
    review._self_check()
    src = (ROOT / "pipeline" / "ingest" / "draft.py").read_text(encoding="utf-8")
    assert not re.search(r"(?m)^_(industry|parties)_self_check\(\)", src), \
        "самопроверка draft.py снова выполняется при импорте"


def test_write_card_save_batch_appends_to_a_daily_file(tmp_path, monkeypatch):
    """Бэклог H6: write_card писал файл на каждую карточку (1183 файла за
    полмесяца). Теперь — дневной файл с суффиксом сессии, повторный вызов
    дописывает в него, файл остается верным Python, записи — в порядке записи."""
    import os
    import datetime as _dt
    import write_card
    monkeypatch.setenv("FIXES_SESSION", "Test-Session")
    day = _dt.date(2026, 10, 31)
    p1 = write_card.save_batch("g0000aaaa", [{"id": "g0000aaaa", "field": "sum", "old": None, "new": "1 млрд ₽"}],
                               folder=str(tmp_path), day=day)
    p2 = write_card.save_batch("g0000bbbb", [{"id": "g0000bbbb", "field": "status", "old": None, "new": "Закрыта"}],
                               folder=str(tmp_path), day=day)
    assert p1 == p2 and os.path.basename(p1) == "written_2026_10_31_testsession.py"
    assert [f.name for f in tmp_path.glob("*.py")] == ["written_2026_10_31_testsession.py"]
    ns = {}
    exec(compile(open(p1, encoding="utf-8").read(), p1, "exec"), ns)
    assert [f["id"] for f in ns["FIXES"]] == ["g0000aaaa", "g0000bbbb"] and ns["CARDS"] == ["g0000aaaa", "g0000bbbb"]
    assert "g0000aaaa, g0000bbbb" in ns["__doc__"]


def test_discard_drops_fixes_from_daily_files_and_the_archive(tmp_path):
    """«Выкинуть» снимает записи карточки и из дневного файла write_card (он
    переписывается без нее, чужие записи остаются), и из JSON-архива партий."""
    import os
    import fix_files
    import write_card
    fixes = tmp_path / "fixes"
    fixes.mkdir()
    (fixes / "__init__.py").write_text("")
    write_card.save_batch("g0000aaaa", [{"id": "g0000aaaa", "field": "sum", "old": None, "new": "1 млрд ₽"}],
                          folder=str(fixes))
    daily = write_card.save_batch("g0000bbbb", [{"id": "g0000bbbb", "field": "status", "old": None, "new": "Закрыта"}],
                                  folder=str(fixes))
    archive = tmp_path / "fixes_archive"
    archive.mkdir()
    (archive / "2026-09.json").write_text(json.dumps({"files": {"batch_2026_09_01": {
        "date": "2026-09-01", "applied_on": "2026-10-31", "doc": "партия",
        "fixes": [{"id": "g0000aaaa", "field": "asset", "old": None, "new": "завод"},
                  {"id": "g0000cccc", "field": "asset", "old": None, "new": "сеть"}]}}}, ensure_ascii=False),
        encoding="utf-8")
    touched = fix_files.drop_fixes_for("g0000aaaa", folder=str(fixes))
    assert {os.path.basename(p) for p in touched} == {os.path.basename(daily), "2026-09.json"}
    ns = {}
    exec(compile(open(daily, encoding="utf-8").read(), daily, "exec"), ns)
    assert [f["id"] for f in ns["FIXES"]] == ["g0000bbbb"] and ns["CARDS"] == ["g0000bbbb"]
    store = json.loads((archive / "2026-09.json").read_text(encoding="utf-8"))
    assert [f["id"] for f in store["files"]["batch_2026_09_01"]["fixes"]] == ["g0000cccc"]


def test_fixes_compact_archives_only_applied_batches_older_than_n_days(tmp_path):
    """Бэклог H6: примененные партии старше N дней уезжают в
    fixes_archive/<ГГГГ-ММ>.json, свежие и непримененные остаются в .py;
    архив несет те же словари, дату партии и первую строку докстринга."""
    import datetime as _dt
    import fixes_compact
    fixes = tmp_path / "fixes"
    fixes.mkdir()
    (fixes / "__init__.py").write_text("")
    (fixes / "batch_2026_09_01.py").write_text(
        '"""Партия сентября.\n\nПодробности."""\n'
        "FIXES = [{'id': 'g1', 'field': 'sum', 'old': None, 'new': '1 млрд ₽', 'quote': 'q', 'why': 'w'}]\n",
        encoding="utf-8")
    (fixes / "batch_2026_09_02.py").write_text(
        "FIXES = [{'id': 'g1', 'field': 'status', 'old': None, 'new': 'Закрыта', 'quote': 'q', 'why': 'w'}]\n",
        encoding="utf-8")
    (fixes / "batch_2026_10_30.py").write_text(
        "FIXES = [{'id': 'g1', 'field': 'asset', 'old': None, 'new': 'завод', 'quote': 'q', 'why': 'w'}]\n",
        encoding="utf-8")
    cards = {"g1": {"id": "g1", "sum": "1 млрд ₽", "status": "Обсуждается", "asset": "завод"}}
    archive = tmp_path / "fixes_archive"
    today = _dt.date(2026, 10, 31)
    n = fixes_compact.compact(14, write=False, folder=str(fixes), archive=str(archive), today=today, cards=cards)
    assert n == 1 and not archive.exists(), "сухой прогон ничего не пишет"
    n = fixes_compact.compact(14, write=True, folder=str(fixes), archive=str(archive), today=today, cards=cards)
    assert n == 1
    assert sorted(f.name for f in fixes.glob("*.py")) == ["__init__.py", "batch_2026_09_02.py", "batch_2026_10_30.py"], \
        "непримененная (status) и свежая партии остаются в .py"
    store = json.loads((archive / "2026-09.json").read_text(encoding="utf-8"))
    batch = store["files"]["batch_2026_09_01"]
    assert batch["date"] == "2026-09-01" and batch["applied_on"] == "2026-10-31" and batch["doc"] == "Партия сентября."
    assert batch["fixes"] == [{"id": "g1", "field": "sum", "old": None, "new": "1 млрд ₽", "quote": "q", "why": "w"}]


def test_fix_batches_live_in_separate_files():
    """Партии правок разложены по файлам — иначе параллельное чтение невозможно.

    Пока таблица одна, два потока, читающие разные партии, конфликтуют в git на
    каждом коммите: 9 августа это случилось при ДВУХ параллельных прогонах, и
    слияние пришлось разбирать руками. Плюс единая таблица росла на ~3 тыс.
    знаков с каждой прочитанной карточки — на 1210 карточках дочитывания она
    перестала бы помещаться в контекст.
    """
    folder = ROOT / "pipeline" / "ingest" / "fixes"
    assert folder.is_dir(), "папки с партиями правок нет"
    batches = sorted(p.name for p in folder.glob("*.py") if p.name != "__init__.py")
    assert batches, "в папке нет ни одной партии"
    src = (ROOT / "pipeline" / "ingest" / "review.py").read_text(encoding="utf-8")
    assert "FIXES = load_fixes()" in src, "review.py снова держит таблицу в себе"
    # 62 000 с 14 октября 2026 (ветка текстовых полей, +700 к 59 985); 63 000
    # с 12 ноября 2026 — кэш сплющенных текстов и правило заголовка вехи
    # (обе правки кода, не таблицы правок) подняли файл до 62 440. 64 000 с
    # 23 декабря 2026 — inserted_text (дописка к прозе проверяется по вставке),
    # тоже код, не таблица: файл 63 849.
    assert len(src) < 64000, (
        f"review.py разбух до {len(src)} знаков — правки снова пишут в него, "
        "а не в отдельный файл партии")


def test_report_never_invents_a_deal_category():
    """«Восемь заводских и биржевых сделок» — категория, которой у нас нет.

    Владелец 9 августа прислал из консоли два вопроса: что значит «восемь
    заводских и биржевых сделок» и что значит «показатели компаний и
    терминалов». Ответа не нашлось — обе фразы родились из попытки свести
    партию РАЗНОРОДНЫХ карточек (завод, приватизация, фонд, торговый комплекс)
    к одному ярлыку. Пока рутина читала одну карточку за прогон, обобщать было
    нечего; с переходом на партии обобщение стало обязательным — и выдуманным.

    Признак узкий намеренно: величина и наши настоящие типы сделок проходят.
    """
    assert ops_status.find_invented_category("Дополнили восемь заводских и биржевых сделок")
    assert ops_status.find_invented_category("шесть портовых и складских сделок")
    for ok in ("восемь крупных сделок", "12 инвестиционных сделок",
               "три новые карточки", "Дополнили двенадцать карточек"):
        assert not ops_status.find_invented_category(ok), ok


def test_report_names_deals_from_the_base_not_from_the_head():
    """Первую фразу отчета строит скрипт из заголовков карточек.

    Так исчезает сама нужда обобщать: рутина передает id, имена берутся из
    базы, и выдумать категорию негде. `did` остается — но описывает НАХОДКИ
    («независимые оценки экспертов», «кто владел активом до сделки»), где
    обобщение уместно и ничего не сочиняет.
    """
    base = json.loads((ROOT / "static/data/deals_promoted.json").read_text(encoding="utf-8"))
    ids = [d["id"] for d in base["deals"][:5]]
    text = ops_status.render_quality(did="", left=1297, ids=ids, facts=42)
    assert "Дополнили 5 карточек:" in text
    assert "42 факта" in text
    # Имена — настоящие: каждое лежит в самой карточке (заголовок дословно
    # ИЛИ структурное поле стороны/предмета), а не выдумано.
    by_id = {d["id"]: d for d in base["deals"]}
    companies = base["companies"]
    for cid in ids[:3]:
        card = by_id[cid]
        name = ops_status.short_name(card, companies).strip("«»")
        assert name
        grounded = (
            name in card["title"]
            or name == companies.get(card.get("target") or "", {}).get("name")
            or name == card.get("asset")
            or name == companies.get(card.get("buyer") or "", {}).get("name")
            or name == card.get("buyer_name")
            or name == card.get("seller")
        )
        assert grounded, "%r не выводится ни из одного поля карточки %s" % (name, cid)
    # Остаток очереди скрипт с 21 августа считает САМ по базе и печатает
    # всегда; переданное рукой `--left` при живой базе игнорируется —
    # замер важнее записанной цифры (владелец: «как узнать, сколько еще
    # переносить?» — ответ не должен зависеть от того, что рутина не
    # забыла передать).
    assert "1297" not in text
    assert "Еще в очереди на проверку" in text or "очередь пуста" in text


def test_report_deal_name_is_not_the_first_capitalized_word():
    """Владелец 16 августа прислал два отчета подряд, назвавшие сделки
    «Российские», «Продажа», «Яндексу», «Слияние», «Государственный» — и
    справедливо спросил, что это за карточки. Причина: в русском заголовке
    с заглавной буквы начинается ЛЮБОЕ первое слово, а не только имя
    собственное, а старая `short_name` брала именно первое слово с
    заглавной. `short_name` теперь смотрит на структурные поля (предмет,
    покупатель, продавец) раньше текста заголовка — тест держит РЕАЛЬНЫЕ
    карточки, на которых нашелся баг, а не синтетический пример.
    """
    base = json.loads((ROOT / "static/data/deals_promoted.json").read_text(encoding="utf-8"))
    by_id = {d["id"]: d for d in base["deals"]}
    companies = base["companies"]
    cases = {
        # g6f83d85e (Продажа Veeam Software…) — карточка 2020 года удалена 27 октября 2026
        "gdde6bef5": "Слияние",           # Слияние Whoosh и МТС Юрент...
        "g9c4b80a7": "Российские",        # Российские активы CanPack...
        # g3074f98b (Государственный пенсионный фонд Норвегии…) — снята 7 ноября 2026 как не сделка
        "ga5336065": "Продажа",           # Продажа золоторудного месторождения Ямалзолото
    }
    for cid, banned in cases.items():
        name = ops_status.short_name(by_id[cid], companies)
        assert name != banned, "%s: имя снова свелось к слову «%s»" % (cid, banned)


# ---------- имя издания по адресу (source_names.py) ----------

def test_telegram_channel_gets_a_name_not_a_raw_feed_id():
    """Карточка ПСБ/«Атом» несла источником «tg:rusven» — внутренний id ленты
    (build_sources.py: `'id': 'tg:' + name`), а не имя канала. Тот же класс
    дефекта, что уже чинили для «web:kommersant.ru» (докстрока файла), только
    для t.me: домен в адресе не несет имени канала, только @username.
    """
    assert source_names.edition_label("https://t.me/rusven/7661") == "Телеграм-канал: Русский Венчур"
    # Незнакомый канал — честно по @username, а не выдуманное название и не
    # голый домен «T.me».
    assert source_names.edition_label("https://t.me/unknownchannel/1") == "Телеграм-канал @unknownchannel"
    # Обычные http(s)-адреса эта правка не трогает.
    assert source_names.edition_label("https://www.kommersant.ru/doc/1") == "Коммерсантъ"


# ---------- месячная сводка рынка (2 сентября 2026) ----------
# Просьба владельца: «ежемесячную сводку в тг канале добавить, интересная
# аналитика должна выходить, чтобы люди пересылали друг другу».

def _digest_month(base):
    """Последний месяц базы, по которому сводка вообще выпускается."""
    months = sorted({str(d.get("date") or "")[:7] for d in base["deals"]
                     if re.fullmatch(r"\d{4}-\d{2}", str(d.get("date") or "")[:7])})
    for key in reversed(months):
        y, m = int(key[:4]), int(key[5:7])
        if monthly_digest.enough(monthly_digest.stats(base, y, m)):
            return y, m
    raise AssertionError("в базе нет ни одного месяца, по которому выйдет сводка")


def test_old_override_does_not_show_the_same_links_twice(base):
    """Текст, одобренный в консоли ДО перехода на кнопки, нес ссылки на
    карточку и линзы прямо в теле. Теперь они кнопками — старый текст без
    чистки показал бы их дважды. Чистим только строки, состоящие ровно из
    нашей ссылки: источник и ссылка внутри предложения остаются."""
    override = ('<b>Заголовок</b>\n\n'
                'Статус: Обсуждается\n\n'
                '<a href="%s/#/deal/g1">Карточка сделки</a>\n'
                '<a href="%s/#/deal/g1?lens=eco">→ Экономист</a>\n'
                'Источник: <a href="https://kommersant.ru/doc/1">Коммерсантъ</a>'
                % (format_post.SITE, format_post.SITE))
    cleaned = format_post.strip_platform_links(override)
    assert "/#/deal/" not in cleaned
    assert "kommersant.ru/doc/1" in cleaned and "Статус: Обсуждается" in cleaned
    assert "\n\n\n" not in cleaned


def test_owner_text_loses_the_buttons_caption_from_the_preview():
    """13 октября 2026: владелец поправил пост «Чемодан Про», скопировав
    предпросмотр из консоли целиком, и подпись «Кнопки под постом: Открыть
    карточку сделки — https://…» ушла подписчикам текстом. Подпись — часть
    предпросмотра, а не поста; кнопка и так стоит под постом."""
    override = ('<b>Заголовок</b>\n\n<b>Источник:</b> <a href="https://kommersant.ru/doc/1">Коммерсантъ</a>\n\n'
                '#ритейл\n\nКнопки под постом: Открыть карточку сделки — %s/#/deal/g1' % format_post.SITE)
    cleaned = format_post.strip_platform_links(override)
    assert "Кнопки под постом" not in cleaned and "/#/deal/" not in cleaned
    assert cleaned.endswith("#ритейл")


def test_monthly_digest_tells_the_month_in_human_words_and_links_to_deals(base):
    y, m = _digest_month(base)
    st = monthly_digest.stats(base, y, m)
    text = monthly_digest.render(base, y, m)
    assert monthly_digest.MONTHS_GEN[m - 1] in text and str(y) in text
    assert str(st["total"]) in text
    assert text.count("/#/deal/") == len(st["top"]) and st["top"], text[:400]
    # Число называет свое множество — закрытые сделки (владелец, 2 ноября 2026);
    # оговорку о публичных данных владелец снял своим текстом.
    # Заголовок раздела — «с раскрытой суммой» или тот, что выбрал владелец (ноябрь 2026).
    assert "закрыт" in text and st["top_heading"] in text and "Особенности месяца" not in text
    # Никакого нашего диалекта — сводку читают в канале, а не в репозитории.
    low = text.lower()
    for word in ("карточк", "база", "знаменател", "bulk", "json", "инвариант"):
        assert word not in low, word


def test_monthly_digest_counts_money_by_the_same_rule_as_the_analytics_screen(base):
    """Сумма месяца и «крупнейшие» в канале — ровно те цены, что допущены к
    «Аналитике» (`facts.admitted`), в рублях из `facts.price.value_rub`.
    До 1 ноября 2026 сводка разбирала строку `sum` сама: складывала раунды,
    непрочитанные цены, обсуждаемые оферты и теряла валютные сделки."""
    deal = lambda adm, top, rub: {"facts": {"admitted": {"purchase_sums": adm, "top_purchases": top},
                                            "price": {"value_rub": rub}}, "sum": "999 млрд ₽"}
    assert monthly_digest.admitted_price(deal(True, True, 4.2e9)) == 4.2
    assert monthly_digest.admitted_price(deal(False, False, 4.2e9)) is None      # раунд, непрочитанная цена…
    assert monthly_digest.admitted_price(deal(True, False, 7e9), "top_purchases") is None  # «Обсуждается»
    assert monthly_digest.admitted_price({"sum": "40 млрд ₽"}) is None             # строка sum не считается
    y, m = 2026, 9
    st = monthly_digest.stats(base, y, m)
    cur = [d for d in base["deals"] if str(d.get("date") or "").startswith("2026-09")]
    want = sum(d["facts"]["price"]["value_rub"] for d in cur
               if d.get("facts", {}).get("admitted", {}).get("purchase_sums") and d["facts"]["price"].get("value_rub"))
    assert abs(st["priced_sum"] - want / 1e9) < 1e-6


def test_monthly_digest_shows_themes_only_when_they_say_something(base):
    """Строка «продажа с торгов — 1» не наблюдение, а случайность: тема идет
    в сводку от двух сделок, а весь раздел — от двух таких тем."""
    deals = [{"id": "a%d" % i, "title": "Сделка %d" % i, "date": "2030-05-0%d" % (i + 1),
              "themes": ["Продажа с торгов"] if i < 3 else (["IPO / SPO"] if i < 5 else [])}
             for i in range(9)]
    st = monthly_digest.stats({"deals": deals, "companies": {}}, 2030, 5)
    assert st["themes"] == [("Продажа с торгов", 3), ("IPO / SPO", 2)]
    # Одна тема с двумя сделками — не «особенности месяца».
    lonely = [dict(d, themes=["Продажа с торгов"] if i < 2 else []) for i, d in enumerate(deals)]
    assert monthly_digest.stats({"deals": lonely, "companies": {}}, 2030, 5)["themes"] == []


def test_monthly_digest_skips_a_month_without_enough_deals(base):
    """Пост «за месяц две сделки» — не аналитика, а признак того, что приток
    стоял: такой месяц сводкой не выпускается вовсе."""
    thin = {"deals": [{"id": "a", "title": "Т", "date": "2019-04-02", "sum": "1 млрд ₽"}],
            "companies": {}}
    assert monthly_digest.render(thin, 2019, 4) == ""


def test_monthly_digest_goes_out_once_and_only_after_a_day_in_the_console(base):
    """Путь сводки — тот же, что у вехи: черновик в консоль, явное решение,
    публикация (молчание не публикует с 12 ноября 2026). И ровно один раз за
    месяц."""
    import datetime
    now = datetime.datetime(2026, 9, 3, 12, 0, tzinfo=datetime.timezone.utc)
    data = {"deals": base["deals"], "companies": base["companies"]}
    y, m = monthly_digest.previous_month(datetime.date(2026, 9, 3))
    key = monthly_digest.month_key(y, m)

    action, k, _why, _ids = send_telegram.plan_digest(data, [], now)
    assert (action, k) == ("draft", key)
    # Первого числа не выпускаем: за последние дни месяца сделки еще приезжают.
    assert send_telegram.plan_digest(data, [], now, today=datetime.date(2026, 9, 1))[0] is None

    data["telegram_digests"] = {key: {"drafted_at": "2026-09-03T11:00:00+00:00"}}
    assert send_telegram.plan_digest(data, [], now)[0] is None, "решения нет"
    data["telegram_digests"][key]["drafted_at"] = "2026-09-02T09:00:00+00:00"
    action, _k, why, _ids = send_telegram.plan_digest(data, [], now)
    assert action is None and why == "ждет решения 27 ч", "сутки молчания не публикуют"
    yes = [{"deal_id": "digest~%s" % key, "verdict": "post_yes", "id": 41}]
    assert send_telegram.plan_digest(data, yes, now)[:2] == ("send", key)

    no = [{"deal_id": "digest~%s" % key, "verdict": "post_no", "id": 42}]
    action, _k, _why, ids = send_telegram.plan_digest(data, no, now)
    assert action is None and ids == [42], "решение «без поста» должно и отменить, и консуммироваться"
    # Решение по сводке не должно читаться как решение по вехе: разделитель тот же.
    assert send_telegram.milestone_decisions(no) == {}

    data["telegram_digests"][key]["message_id"] = 777
    assert send_telegram.plan_digest(data, [], now)[0] is None, "сводка за месяц выходит один раз"


def test_monthly_digest_actually_goes_to_the_channel_with_buttons(monkeypatch, tmp_path, base):
    """Планирование проверено отдельно — здесь путь целиком: прогон публикации
    с настоящим `--write` обязан отправить сводку в канал, приложить кнопки и
    записать message_id, чтобы в следующем месяце она не ушла второй раз."""
    import datetime
    data = json.loads(json.dumps({"deals": base["deals"], "companies": base["companies"],
                                  "telegram_posts": {d["id"]: None for d in base["deals"]}}))
    # `telegram_posts=None` для каждой сделки нейтрализует кандидатуру в
    # «новый пост», но веха с `milestone_drafted_at` в реальной базе может
    # ждать отправки по молчанию независимо от этого — тест должен слать
    # РОВНО сводку, а не то, что реальная база успела накопить к моменту
    # прогона; снимаем эту же кандидатуру у вех.
    for deal in data["deals"]:
        for event in deal.get("events") or []:
            event.pop("milestone_drafted_at", None)
    real_today = datetime.date.today()
    y, m = monthly_digest.previous_month(real_today)
    key = monthly_digest.month_key(y, m)
    if not monthly_digest.enough(monthly_digest.stats(data, y, m)):
        pytest.skip("за прошлый месяц в базе слишком мало сделок для сводки")
    # Черновик показан давно, и в консоли нажали «пост в канал» (молчание с
    # 12 ноября 2026 не публикует).
    data["telegram_digests"] = {key: {"drafted_at": "2000-01-01T00:00:00+00:00"}}
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(data), encoding="utf-8")
    # `send_telegram.plan_digest` отказывает в сводке в первый день месяца
    # (`DIGEST_FROM_DAY = 2`, см. его докстроку) — честное правило, не баг,
    # но этот тест гонит путь целиком через `main()`, который берет
    # «сегодня» из реального времени: 1 числа каждого месяца он падал бы
    # по календарю, а не по содержанию. Сдвигаем день (не месяц и не год —
    # иначе «предыдущий месяц» разойдется с уже посчитанным `y, m` выше) на
    # безопасный, если реальный день еще не наступил.
    safe_day = max(real_today.day, send_telegram.DIGEST_FROM_DAY)
    frozen_now = datetime.datetime(real_today.year, real_today.month, safe_day, 12, 0,
                                    tzinfo=datetime.timezone.utc)

    class _FrozenDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return frozen_now.astimezone(tz) if tz else frozen_now

    monkeypatch.setattr(send_telegram, "datetime", _FrozenDatetime)
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setattr(send_telegram.approve, "fetch_decisions", lambda: (
        [{"id": 7, "deal_id": "digest~%s" % key, "verdict": "post_yes",
          "created_at": frozen_now.isoformat()}], None))
    monkeypatch.setattr(send_telegram.approve, "consume", lambda *a, **k: None)
    monkeypatch.setattr(send_telegram.time, "sleep", lambda s: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    fake = _FakeClient([{"ok": True, "result": {"message_id": 555}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)

    send_telegram.main(write=True, ignore_pace=True)

    assert len(fake.calls) == 1, "в канал ушло не одно сообщение (сводка)"
    _url, body = fake.calls[0]
    assert monthly_digest.MONTHS_GEN[m - 1] in body["text"]
    assert body["reply_markup"]["inline_keyboard"], "сводка ушла без кнопок"
    saved = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert saved["telegram_digests"][key]["message_id"] == 555
    # Второй прогон уже ничего не шлет: сводка за месяц выходит один раз.
    assert send_telegram.plan_digest(saved, [], datetime.datetime.now(datetime.timezone.utc))[0] is None


def test_monthly_digest_is_proofread_by_its_own_rules(base):
    """Общая вычитка поста требует строку «Предмет/Покупатель/Сумма» — у
    сводки таких строк нет по устройству, и она браковала бы каждую."""
    import check_post
    y, m = _digest_month(base)
    text = monthly_digest.render(base, y, m)
    assert not check_post.check_digest(text), check_post.check_digest(text)
    assert check_post.check(text), "общая проверка не должна признавать сводку постом о сделке"


# ---------- темы: приток и дочитывание проставляют их сами (3 сентября 2026) ----------

def test_new_card_is_born_with_themes():
    """До 3 сентября 2026 темы не проставлял никто после промоута: у августа
    их стояло 0 из 44. Карточка обязана получать тему сразу, по тому, что
    уже известно из заголовка."""
    import promote
    card = promote.to_card({"date": "2026-09-01", "title": "IPO «Тест» на Московской бирже",
                            "src": [["Ъ", "https://k.ru/1"]], "events": []}, "gtest")
    assert card.get("themes") == ["IPO / SPO"], card.get("themes")


def test_themes_are_added_but_never_removed():
    """Поле `themes` давно живет своей жизнью: у 82 карточек стоят темы,
    которых нынешние правила не подтверждают, и среди них есть верные.
    Дописываем, не удаляя."""
    import tag_themes
    deal = {"title": "Обычная покупка доли", "themes": ["Поставлено человеком"]}
    assert tag_themes.add_themes(deal) == []
    assert deal["themes"] == ["Поставлено человеком"]
    ipo = {"title": "IPO «Тест» на бирже", "themes": ["Поставлено человеком"]}
    assert tag_themes.add_themes(ipo) == ["IPO / SPO"]
    assert ipo["themes"] == ["Поставлено человеком", "IPO / SPO"]


def test_theme_rules_do_not_confuse_an_exchange_with_an_auction():
    """«Торги» — это и продажа с молотка, и биржа (урок CLAUDE.md). Голое
    слово ловило «приостановку торгов на бирже» и «30 дней после начала
    торгов» у IPO."""
    import tag_themes
    exchange = {"title": "IPO банка", "eco": {"share": "через 30 дней после начала торгов на бирже"}}
    assert "Продажа с торгов" not in tag_themes.themes_of(exchange)
    auction = {"title": "Продажа завода", "eco": {"share": "актив продан на открытых торгах"}}
    assert "Продажа с торгов" in tag_themes.themes_of(auction)


def test_theme_is_about_the_deal_itself_not_a_word_in_the_text():
    """«IPO» и «ИИ» ловились в любом месте текста: карточка о покупке доли
    получала «IPO / SPO» из-за фразы «компания рассматривает возможность
    проведения IPO», а карточка о продаже аптечной сети — «Искусственный
    интеллект» из-за «сосредоточиться на разработках в области ИИ»."""
    import tag_themes
    someone_elses_ipo = {"title": "VK приобрела 25% Р7",
                         "eco": {"share": "компания рассматривает возможность проведения IPO"}}
    assert "IPO / SPO" not in tag_themes.themes_of(someone_elses_ipo)
    assert "IPO / SPO" in tag_themes.themes_of({"title": "IPO «Группа Астра» на Московской бирже"})
    ai_in_passing = {"title": "Сбер продал 45% Еаптеки",
                     "eco": {"rationale": "сосредоточиться на разработках в области ИИ"}}
    assert "Искусственный интеллект" not in tag_themes.themes_of(ai_in_passing)
    assert "Искусственный интеллект" in tag_themes.themes_of({"title": "ИИ-платформа Wegosty привлекла 23 млн ₽"})


def test_bankruptcy_theme_is_not_set_by_a_denial():
    """У карточки «Шереметьево приобрел активы Домодедово» в тексте прямо
    написано «(по иску Генпрокуратуры, не банкротство)» — и тема ставилась
    именно на этих словах."""
    import tag_themes
    denial = {"title": "Шереметьево приобрело активы",
              "eco": {"share": "по иску Генпрокуратуры, не банкротство"}}
    assert "Банкротство / долги" not in tag_themes.themes_of(denial)


def test_post_says_where_the_other_sources_are(base):
    """«Еще источников: 2» — пустая информация: непонятно, где они
    (замечание владельца 3 сентября 2026)."""
    deal = next(d for d in base["deals"]
                if len([s for s in (d.get("src") or [])
                        if len(s) > 1 and str(s[1]).startswith("http")]) > 1)
    text = format_post.render(deal, base["companies"])
    assert "Еще источников:" not in text
    assert re.search(r"Еще \d+ источник\w* — в карточке сделки", text), text[-200:]


# ---------- темы группы-консоли (console_topics.py) ----------

def test_console_topics_slug_matches_the_site():
    """Слаг здесь и в main.py — один и тот же алгоритм: если они разойдутся,
    рутина будет спрашивать по одному ключу, а сайт хранить по другому, и
    номер темы не найдется никогда."""
    sys.path.insert(0, str(ROOT))
    import console_topics
    assert console_topics._slug("Подтверждение постов") == "подтверждение-постов"
    assert console_topics._slug("Обновления") == "обновления"
    assert console_topics._slug("Общая информация") == "общая-информация"


def test_console_topics_thread_id_prefers_env_override(monkeypatch):
    """`TELEGRAM_TOPIC_<KIND>` — числовой оверрайд для случая, когда сайт еще
    не узнал номер темы, а ждать неохота. Непохожая на число строка (старое
    @имя, пустота) не считается — падаем на запрос к сайту."""
    sys.path.insert(0, str(ROOT))
    import console_topics
    console_topics._cache = None
    monkeypatch.setenv("TELEGRAM_TOPIC_DECISION", "555")
    assert console_topics.thread_id("decision") == 555
    monkeypatch.delenv("TELEGRAM_TOPIC_DECISION", raising=False)
    console_topics._cache = None


def test_console_topics_thread_id_asks_the_site(monkeypatch):
    """Без оверрайда — спросить сайт по тому же токену, что и решения
    модерации, и запомнить ответ на весь прогон (не по сообщению за раз)."""
    sys.path.insert(0, str(ROOT))
    import console_topics
    console_topics._cache = None
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    monkeypatch.delenv("TELEGRAM_TOPIC_UPDATE", raising=False)
    calls = []

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"topics": {"обновления": "77"}}

    import httpx

    def fake_get(url, params=None, timeout=None):
        calls.append(url)
        return FakeResponse()
    monkeypatch.setattr(httpx, "get", fake_get)
    assert console_topics.thread_id("update") == 77
    assert console_topics.thread_id("update") == 77
    assert len(calls) == 1, "второй вызов обязан взять из кэша, не ходить в сеть снова"
    console_topics._cache = None


def test_send_one_includes_message_thread_id_only_when_given(monkeypatch):
    """Ключ `message_thread_id` кладется в тело запроса, только если тема
    известна — Telegram не принимает явный null там, где ждет число."""
    import send_drafts

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"ok": True}
    captured = {}

    class FakeClient:
        def post(self, url, json):
            captured.update(json)
            return FakeResponse()
    send_drafts.send_one(FakeClient(), "tok", "chat", "текст", None, 123)
    assert captured.get("message_thread_id") == 123
    captured.clear()
    send_drafts.send_one(FakeClient(), "tok", "chat", "текст", None, None)
    assert "message_thread_id" not in captured


def test_ops_status_post_status_uses_the_update_topic(monkeypatch):
    """Отчеты рутин — тема «Обновления», не «Подтверждение постов»: это
    информация о прогоне, а не то, чего ждут кнопкой."""
    import console_topics
    import ops_status
    console_topics._cache = {"обновления": "88"}

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"ok": True}
    captured = {}

    class FakeClient:
        def post(self, url, json):
            captured.update(json)
            return FakeResponse()
    ops_status.post_status(FakeClient(), "tok", "chat", "текст прогона")
    assert captured.get("message_thread_id") == 88
    console_topics._cache = None


def test_console_chats_prefers_the_site_over_env(monkeypatch):
    """Та же болезнь, что у номера темы: включение тем сменило id группы, и
    переменная окружения могла остаться со старым, мертвым значением. Сайт —
    источник истины первым, переменная — запасной путь."""
    sys.path.insert(0, str(ROOT))
    import console_topics
    console_topics._group_cache = None
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-100000000000")
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")

    class FakeResponse:
        status_code = 200

        def __init__(self, payload):
            self._payload = payload

        def json(self):
            return self._payload

    import httpx
    # Сайт отвечает по-разному на два разных вопроса: адрес консоли и адрес
    # канала. Один ответ на все делал бы группу «каналом», и заслон от
    # утечки (7 сентября 2026) справедливо отверг бы ее.
    def fake_get(url, *a, **kw):
        if url.endswith('/api/moderation/channel'):
            return FakeResponse({"chat_id": None})
        return FakeResponse({"chat_id": "-1009998887777"})
    monkeypatch.setattr(httpx, "get", fake_get)
    console_topics._channel_cache = None
    console_topics._type_cache.clear()
    monkeypatch.delenv("TELEGRAM_CHANNEL_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert console_topics.console_chats() == ["-1009998887777"]
    console_topics._group_cache = None
    console_topics._channel_cache = None


def test_console_chats_falls_back_to_env_when_the_site_does_not_know(monkeypatch):
    """Сайт еще не услышал ни одного сообщения из группы (свежий деплой,
    тишина) — переменная окружения остается рабочим путем, не тишиной."""
    sys.path.insert(0, str(ROOT))
    import console_topics
    console_topics._group_cache = None
    monkeypatch.delenv("MODERATION_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-100222333444")
    assert console_topics.console_chats() == ["-100222333444"]
    console_topics._group_cache = None



def test_console_send_follows_the_chat_id_telegram_hands_back_on_migration():
    """6 сентября 2026: включение тем превратило группу в супергруппу, номер
    сменился, и рутина час за часом писала владельцу, что ждет от него
    сообщения. Ждать было нечего: Telegram называет новый номер прямо в
    отказе (`parameters.migrate_to_chat_id`) — по нему и надо слать."""
    import sys, types, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "pipeline"))
    import console_topics
    отказ = {"ok": False, "error_code": 400,
             "description": "Bad Request: group chat was upgraded to a supergroup chat",
             "parameters": {"migrate_to_chat_id": -1004389405776}}
    assert console_topics.migrated_chat_id(отказ) == "-1004389405776"
    assert console_topics.migrated_chat_id({"ok": True, "result": {}}) is None
    assert console_topics.migrated_chat_id({"ok": False, "description": "chat not found"}) is None
    assert console_topics.migrated_chat_id(None) is None

    # send_drafts повторяет отправку по новому номеру, а не считает это сбоем
    from pipeline.ingest import send_drafts
    calls = []

    class Ответ:
        def __init__(self, data):
            self._data, self.status_code = data, 200 if data.get("ok") else 400
            self.text = str(data)

        def json(self):
            return self._data

    class Клиент:
        def post(self, url, json=None):
            calls.append(json["chat_id"])
            if json["chat_id"] == "-100старый":
                return Ответ(отказ)
            return Ответ({"ok": True, "result": {"message_id": 1}})

    assert send_drafts.send_one(Клиент(), "токен", "-100старый", "текст", None) is True
    assert calls == ["-100старый", "-1004389405776"], calls


def test_console_card_names_parties_even_when_they_are_linked_to_profiles():
    """Найдено владельцем 7 сентября 2026 на «Базис»/Proto: строки
    «Покупатель» и «Предмет» в консоли читали ТОЛЬКО текстовые поля
    (`buyer_name`, `asset`). У правильно собранной карточки — где стороны
    привязаны к профилям компаний — эти поля пусты, и строки просто
    исчезали: хорошо собранная карточка выглядела в консоли хуже плохо
    собранной."""
    import importlib
    send_drafts = importlib.import_module("pipeline.ingest.send_drafts")
    card = {"id": "gx1", "title": "«Базис» купил 70% компании Proto",
            "date": "2026-09-07", "buyer": "b1", "target": "t1",
            "seller": "Денис Бескоровайный и Надежда Фердман"}
    companies = {"b1": {"name": "«Базис»"}, "t1": {"name": "ООО «Протосервисез»"}}
    text = send_drafts.card_message(card, companies)
    assert "Покупатель: «Базис»" in text
    assert "Предмет: ООО «Протосервисез»" in text
    assert "Продавец: Денис Бескоровайный и Надежда Фердман" in text


def test_a_raw_decision_without_its_draft_on_disk_is_not_reported_as_applied(
        tmp_path, monkeypatch, capsys):
    """Нажатие владельца нельзя объявлять примененным, если применить его
    было нечем.

    7 сентября 2026, в тот же день, когда кнопки наконец начали доходить:
    владелец нажал «это сделка — в работу» по сырью d15201933. Черновики
    сырья лежат в `data/inbox/hold/`, а эта папка не хранится в git и живет
    на диске той рутины, которая ее создала, — прогон в другом контейнере
    черновика не видит. `plan_raw` молча его пропускал, а `--consume` все
    равно подтверждал сайту ВСЕ решения подряд: нажатие исчезало бесследно
    и без единой строки в отчете. Тот же класс, что «Уведомлений создано: 0»
    — ноль, который значит «мы смотрели не туда», а выглядит как «нечего
    делать».

    Теперь такое решение остается у сайта живым (его применит рутина, у
    которой черновик есть) и называется вслух."""
    import approve

    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps({"deals": [], "companies": {}}, ensure_ascii=False),
                    encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}},
                                ensure_ascii=False), encoding="utf-8")
    consume_file = tmp_path / "consume_pending.json"
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)   # пустая: черновиков нет

    decisions = [
        {"id": 549, "deal_id": "d15201933", "verdict": "take", "edited_text": None},
        {"id": 546, "deal_id": "d51441351", "verdict": "drop", "edited_text": None},
    ]
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(consume_file))
    monkeypatch.setattr(approve, "fetch_decisions",
                        lambda: (decisions, ("https://example.test", "t")))
    import promote
    monkeypatch.setattr(promote, "STATE", str(state))

    approve.main(write=True)
    out = capsys.readouterr().out
    assert "НЕ ПРИМЕНЕНО" in out and "d15201933" in out, (
        "решение, которое некуда применить, не названо в отчете: %s" % out)
    saved = (json.loads(consume_file.read_text(encoding="utf-8"))["ids"]
             if consume_file.exists() else [])
    assert saved == [], (
        "непримененные решения отправлены на подтверждение сайту — "
        "нажатие владельца будет потеряно: %s" % saved)


def test_approve_never_consumes_milestone_digest_edit_or_inn_decisions(tmp_path, monkeypatch, capsys):
    """30 октября 2026, третий пост «Агропромкредита»: approve.py --consume
    гасил ВСЕ решения, кроме заметок, в том числе «в канал» по этапу
    (`<id>~closed`), правку поста (`<id>~edit`) и сводку (`digest~…`), а
    send_telegram идет после него и чужого гашения не видит: пост, выпущенный
    сайтом, не записывался вышедшим, и этап выходил снова по молчанию."""
    import approve, promote
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps({"deals": [], "companies": {}}, ensure_ascii=False), encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}}), encoding="utf-8")
    consume_file = tmp_path / "consume_pending.json"
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)
    decisions = [
        {"id": 901, "deal_id": "g1f8414a3~closed", "verdict": "post_yes",
         "edited_text": json.dumps({"posted_message_id": 240})},
        {"id": 902, "deal_id": "g1f8414a3~edit", "verdict": "post_yes", "edited_text": None},
        {"id": 903, "deal_id": "digest~2026-10", "verdict": "post_no", "edited_text": None},
        {"id": 904, "deal_id": "инн~g1", "verdict": "note", "edited_text": "7701"},
        {"id": 905, "deal_id": "gf0f0f0f0", "verdict": "approve", "edited_text": None},
    ]
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(consume_file))
    monkeypatch.setattr(approve, "fetch_decisions", lambda: (decisions, ("https://example.test", "t")))
    monkeypatch.setattr(promote, "STATE", str(state))
    approve.main(write=True)
    saved = json.loads(consume_file.read_text(encoding="utf-8"))["ids"] if consume_file.exists() else []
    assert saved == [905], saved
    assert all(approve.foreign_decision(d) for d in decisions[:4]) and not approve.foreign_decision(decisions[4])


def test_promote_holds_the_same_deal_told_from_the_other_side(base):
    """Продавец и покупатель об одной сделке — не две карточки.

    Владелец 8 сентября 2026 открыл карточку «Очень плохая карта про тц родник
    и алмаз» и оказался прав дважды: карточка была бедной И была дублем. В базе
    с 31 июля лежала подробная запись той же сделки, написанная со стороны
    продавца («ПСБ выставил на продажу компании, владеющие двумя ТРК в
    Челябинске»), а приток 7 сентября завел вторую — со стороны покупателя
    («…купил ТЦ «Родник» и «Алмаз»…»). Ни одна проверка на дубли этого не
    увидела, потому что все они читали ЗАГОЛОВОК против ЗАГОЛОВКА: общее слово
    там одно («челяби»), а у продавцовой формулировки в заголовке нет ни одного
    названия в кавычках — имена обоих ТРК и обоих проданных юрлиц стоят в
    предмете и в «Предмете / доле».

    Правило сверяет имена из заголовка новой карточки с именами из ТЕЛА старой
    и требует ДВУХ совпадений: одного мало (замер по базе — 22 пары, почти все
    серийные игроки вроде банка «Траст»), двух — 5 пар за три года.

    Индекс здесь синтетический, без настоящей базы: сама сделка после слияния
    дубля живет в базе с обоими названиями уже в ЗАГОЛОВКЕ, и на ней сработало
    бы старое правило — тест проверял бы не то, что чинили.
    """
    import promote
    existing = {
        "id": "gtest-trk", "date": "2026-08-17",
        "title": "ПСБ выставил на продажу компании, владеющие двумя ТРК в Челябинске",
        "ind": "Недвижимость", "type": "Продажа с торгов", "status": "Закрыта",
        "asset": "ООО «Родник» и ООО «Управляющая компания «Содействие»»",
        "eco": {"share": "ПСБ выставил на аукцион 100% уставного капитала ООО «Родник» "
                         "и ООО «Управляющая компания «Содействие»», управляющих "
                         "комплексами «Родник» и «Алмаз» в Челябинске."},
        "src": [["источник", "https://example.invalid/trk"]]}
    idx = matcher.index_base([existing])
    df = promote.stem_frequency(idx)
    twin = {"title": "«Центр инжиниринговых услуг при проектировании и строительстве» "
                     "купил ТЦ «Родник» и «Алмаз» в Челябинске за 6 млрд рублей",
            "date": "2026-08-06"}
    found = promote.near_duplicate(twin, idx, df)
    assert found and found[0] == "gtest-trk", (
        "карточка о той же сделке со стороны покупателя прошла как новая: %r" % (found,))
    assert "предмете" in found[1], (
        "сработало не то правило, ради которого писался тест: %r" % (found[1],))

    # Правило проверено на себе: ОДНОГО общего имени мало. Иначе банк «Траст»,
    # продающий десятки активов, слипался бы сам с собой каждую неделю (замер
    # 8 сентября 2026: одно имя — 22 пары по базе, два — 5).
    one_name = {"title": "Инвестор купил комплекс «Алмаз» в другом городе",
                "date": "2026-09-05"}
    assert promote.near_duplicate(one_name, idx, df) is None, (
        "одного общего названия оказалось достаточно — правило слишком мягкое")


def test_near_duplicate_catches_a_stalled_negotiation_on_the_same_asset():
    """Сорвавшиеся переговоры и реальное закрытие на том же активе — правило
    ловит их даже через годы и при разных покупателях, без окна по дате.

    Владелец сам нашел дубль 13 сентября 2026: карточка про переговоры
    2022 года («М Холдинг Лтд приобретает ТЦ Метрополис») простояла в базе
    со статусом «Обсуждается» до тех пор, пока реальное закрытие 2023 года
    с ДРУГИМ покупателем (Balchug Capital) не завели отдельной карточкой —
    три прежних правила `near_duplicate` ее не поймали бы: все три
    ограничены окном 7 или 30 дней, а между сорвавшейся сделкой и ее
    исходом обычно проходят месяцы или годы. Матчим ТОЛЬКО предмет — не
    покупателя, он и есть то, что меняется.
    """
    import promote
    existing = {
        "id": "gtest-stalled", "date": "2022",
        "title": "М Холдинг Лтд приобретает ТЦ «Тестpolis» у Morgan Stanley и Hines",
        "ind": "Недвижимость", "type": "M&A", "status": "Обсуждается",
        "target": "gtest-target-company",
        "src": [["источник", "https://example.invalid/testpolis-2022"]]}
    companies = {"gtest-target-company": {"name": "Торгово-развлекательный центр «Тестполис»"}}
    idx = matcher.index_base([existing], companies)
    df = promote.stem_frequency(idx)

    real_close = {"title": "Продажа ТРЦ «Тестполис» фонду Balchug Capital",
                  "date": "2023-04-06", "asset": "Торгово-развлекательный центр «Тестполис»"}
    found = promote.near_duplicate(real_close, idx, df)
    assert found and found[0] == "gtest-stalled", (
        "реальное закрытие на том же активе не связано со стоящими на месте "
        "переговорами: %r" % (found,))
    assert "Обсуждается" in found[1], (
        "сработало не то правило, ради которого писался тест: %r" % (found[1],))

    # `separate_transaction_reviewed` снимает срабатывание — та же метка,
    # что уже держит `match.match()` для ровно такого класса пар.
    reviewed = dict(existing, separate_transaction_reviewed=True)
    idx2 = matcher.index_base([reviewed], companies)
    assert promote.near_duplicate(real_close, idx2, promote.stem_frequency(idx2)) is None, (
        "помеченную человеком пару правило нашло снова")

    # Закрытая карточка на том же предмете — не сигнал: последовательные
    # сделки на одном активе (перепродажа) не должны считаться дублями.
    closed = dict(existing, status="Закрыта")
    idx3 = matcher.index_base([closed], companies)
    assert promote.near_duplicate(real_close, idx3, promote.stem_frequency(idx3)) is None, (
        "правило сработало на уже закрытой карточке — должно ловить только «Обсуждается»")


def test_link_parties_key_matches_the_twins_test():
    """Ключ «одна и та же компания» у привязки сторон и у теста близнецов —
    один и тот же.

    `link_parties.company_key` держит копию ключа из
    `test_data.py::test_no_company_twins` (импортировать из теста нельзя —
    тесты не модуль пайплайна). Если копии разойдутся, привязка начнет
    считать одной компанией то, что тест считает разными профилями, —
    поэтому расхождение ловится здесь, а не глазами.
    """
    import link_parties

    # Проверяется ПОВЕДЕНИЕ, а не текст файла: пары имен, которые тест
    # близнецов обязан считать одной компанией, должны давать один ключ и
    # здесь. Пара «Альфа-Банк»/«Alfa-Bank» — та самая, ради которой ключ и
    # писался (прогон 51).
    for a, b in (("Альфа-Банк", "Alfa-Bank"),
                 ("ООО «Селектел»", "Selectel"),
                 ("ПАО «Группа Астра»", "Группа Астра")):
        assert link_parties.company_key(a) == link_parties.company_key(b), \
            "ключ перестал узнавать %r и %r как одну компанию" % (a, b)
    assert link_parties.company_key("Ростех") != link_parties.company_key("Росатом")


def test_link_parties_links_sides_and_is_idempotent():
    """Стороны с текстом получают ссылку на профиль; повтор ничего не меняет.

    Ради этого шага все и затевалось: 11 сентября 2026 владелец спросил,
    почему в свежей карточке не кликабельны ни предмет, ни покупатель —
    замер показал 107 таких карточек из 145.
    """
    import link_parties

    companies = {"gx": {"name": "ООО «Селектел»"}, "gy": {"name": "Ростех"}}
    index = link_parties.build_index(companies)
    card = {"id": "gtest", "asset": "Selectel", "buyer_name": "«Ростех»"}

    done = link_parties.link_card(card, index, companies)
    assert len(done) == 2, done
    assert card["target"] == "gx"
    assert card["buyer"] == "gy"
    # Пара «ссылка + текст» у покупателя запрещена (test_buyer_is_named_once).
    assert "buyer_name" not in card

    assert link_parties.link_card(card, index, companies) == [], \
        "повторный вызов снова что-то связал — шаг не идемпотентен"


def test_link_parties_ignores_aliases_and_known_different_companies():
    """Псевдоним не связывает, и прочитанные «разные компании» не слипаются.

    Псевдонимы `match_keys` заведены для поиска упоминаний, а не для
    отождествления: по ним продавец «JetBrains» уезжал в профиль «JetBrains
    (офисная недвижимость СПб)» — профиль ПРЕДМЕТА сделки, а не стороны
    (7 таких привязок в первом прогоне).
    """
    import link_parties

    companies = {"gz": {"name": "JetBrains (офисная недвижимость СПб)"}}
    index = link_parties.build_index(companies, {"gz": ["JetBrains"]})
    card = {"id": "gtest", "seller": "JetBrains"}
    assert link_parties.link_card(card, index, companies) == []
    assert "seller_id" not in card

    # Пара, прочитанная и признанная разными компаниями, не связывается.
    companies2 = {"ga": {"name": "ООО «Аутолив»"}}
    index2 = link_parties.build_index(companies2)
    card2 = {"id": "gtest2", "seller": "Autoliv"}
    assert link_parties.link_card(card2, index2, companies2) == [], \
        "шведский продавец связался с профилем проданного им завода"


def test_review_rejects_a_description_in_the_asset_field():
    """Предмет — имя компании, а не пересказ ее занятий.

    Дочитывание заменило `asset` «CyberOK» на «долю в компании‑разработчике
    решений в области кибербезопасности CyberOK»: фраза дословно лежала в
    источнике, и проверка дословности пропустила ее честно. На экране это
    напечаталось как «ПРЕДМЕТ СДЕЛКИ: долю в компании‑разработчике…».
    """
    import review

    card = {"id": "gtest", "asset": "CyberOK", "eco": {}, "law": {}}
    bad = review.check(
        dict(field="asset", old="CyberOK",
             new="долю в компании‑разработчике решений в области кибербезопасности CyberOK",
             quote="долю в компании‑разработчике решений в области кибербезопасности CyberOK"),
        card, texts=[], companies={}, inds=[])
    assert any("косвенном падеже" in b for b in bad), bad
    assert any("имя компании, а не описание" in b for b in bad), bad

    # Настоящее имя и короткая формула с долей проходят.
    for good in ("«Полекс»", "49% ООО «Полиматика Рус»"):
        assert review.check(dict(field="asset", old="CyberOK", new=good, quote=good),
                            card, texts=[], companies={}, inds=[]) == [], good


def test_acceptance_reads_publications_the_enrichment_step_set_aside(tmp_path, monkeypatch):
    """11 сентября 2026: CNews о Positive Technologies/CyberOK лежал в
    `hold/<день>-enrich.json` как «слабое совпадение» — файл, который не
    читал ни один шаг, — а конкурент его цитировал. Теперь приемка видит
    такие публикации: пока адрес не в `src` и не отведен в `no_source` с
    причиной, штампа нет."""
    import accept_card
    hold = tmp_path / "hold"
    hold.mkdir()
    day = accept_card.date.today().isoformat()
    (hold / (day + "-enrich.json")).write_text(json.dumps({"made": day, "items": [
        {"news": "https://www.cnews.ru/news/line/pt-cyberok", "title": "Positive Technologies приобрела долю в CyberOK",
         "verdict": "enrich:gt9", "why": "общие слова заголовка: 3", "reasons": ["слабое совпадение"]},
        {"news": "https://example.org/other", "title": "Другая сделка", "verdict": "enrich:gother",
         "why": "общие слова заголовка: 3", "reasons": ["слабое совпадение"]},
    ]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(accept_card, "HOLD_DIR", str(hold))
    monkeypatch.setattr(accept_card, "TRIAGE_DIR", str(tmp_path / "нет-такой-папки"))
    base = {"companies": {"gb": {"name": "Positive Technologies", "ind": "ИТ и интернет", "desc": "Разработчик."},
                          "gt": {"name": "CyberOK", "ind": "ИТ и интернет", "desc": "Разработчик."}},
            "deals": [], "telegram_posts": {}}
    card = {"id": "gt9", "title": "Positive Technologies приобрела долю в CyberOK", "type": "M&A",
            "date": FRESH_DATE, "status": "Закрыта", "buyer": "gb", "target": "gt", "asset": "CyberOK",
            "src": [["РБК", "https://www.rbc.ru/x"]], "eco": {}, "law": {}}
    cov = accept_card.coverage(card)
    assert [c["url"] for c in cov] == ["https://www.cnews.ru/news/line/pt-cyberok"], cov
    known = [{"company_id": "gb"}, {"company_id": "gt"}]
    codes = {c for c, _t in accept_card.findings(card, base, registry=known)}
    assert "coverage:https://www.cnews.ru/news/line/pt-cyberok" in codes, codes
    # Прочитана и добавлена источником — находки нет; отведена с причиной — тоже нет.
    card["src"].append(["CNews", "https://www.cnews.ru/news/line/pt-cyberok"])
    assert not [c for c, _t in accept_card.findings(card, base, registry=known) if c.startswith("coverage:")]
    card["src"].pop()
    assert not [c for c, _t in accept_card.findings(card, base, registry=known,
                                                    waived_sources={"https://www.cnews.ru/news/line/pt-cyberok": "о другой сделке"})
                if c.startswith("coverage:")]
    # Ответ без причины — отказ.
    bad = accept_card.check_answer({"verdict": "accept", "checklist": {k: True for k in accept_card.CHECKLIST},
                                    "no_source": {"https://www.cnews.ru/news/line/pt-cyberok": ""}}, card, base)
    assert any("no_source" in b for b in bad), bad
    assert "Другие публикации об этой сделке" in accept_card.dossier(card, base)


def test_gate_shows_a_complete_latin_named_draft_instead_of_hiding_it(monkeypatch):
    """11 сентября 2026: «Positive Technologies приобрела долю в CyberOK» —
    обе стороны российские, обе латиницей — ворота спрятали под «не видно
    связи с российским рынком», и консоль этого не показала; черновик спас
    только ручной разбор рутины, через час после конкурента. Полностью
    собранный черновик (предмет и сторона разобраны) получает свою причину,
    которую консоль показывает; недособранный остается скрытым."""
    import promote
    import send_drafts
    complete = {"draft_id": "d-lat-1", "title": "Positive Technologies приобрела долю в CyberOK",
                "hold_reasons": ["стороны названы латиницей — если компании российские, это наша сделка: "
                                 "нажмите «это сделка — в работу»; если иностранная — «не сделка»"],
                "buyer_name": "Positive Technologies", "asset": "CyberOK", "src": [["web:rbc.ru", "https://www.rbc.ru/x"]]}
    incomplete = {"draft_id": "d-lat-2", "title": "Atomic dohaeris: стартап привлек $1 млрд на компактные реакторы",
                  "hold_reasons": ["не названа ни одна сторона — ни покупатель, ни продавец",
                                   "не видно связи с российским рынком — стороны и предмет названы латиницей, "
                                   "российских признаков нет"]}
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [complete, incomplete])
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: {"decided_raw": {}, "sent_raw": []})
    # сделка о CyberOK уже есть в базе — проверка «та же новость другими словами»
    # спрятала бы черновик по делу; здесь проверяем другое, память отключаем
    monkeypatch.setattr(send_drafts.promote, "known_raw_titles", lambda *a, **k: [])
    monkeypatch.setattr(send_drafts.promote, "known_card_titles", lambda *a, **k: [])
    plan, _p, _s, _deferred, _postponed, foreign, _unread, _unaccepted, _unread2 = send_drafts.build_plan()
    raw_ids = [item[1]["draft_id"] for _t, _kb, item in plan if item[0] == "raw"]
    assert raw_ids == ["d-lat-1"], raw_ids
    assert foreign == 1
    # Сами ворота: у собранного черновика — новая причина, у пустого — старая.
    assert promote.russian_evidence({"title": "Positive Technologies приобрела долю в CyberOK",
                                     "buyer_name": "Positive Technologies", "asset": "CyberOK"}, []) is None
    # Одна чужая новость в шести изданиях — один черновик в консоли: латинские
    # имена склеивают партию так же, как названия в кавычках.
    a = promote.batch_names_of("Nvidia покупает ИИ-стартап Hugging Face за $13 млрд")
    b = promote.batch_names_of("Nvidia договорилась о приобретении Hugging Face")
    c = promote.batch_names_of("IBS купила разработчика ИИ-решений Rubbles")
    assert promote.matcher.quoted_common(a, b) and not promote.matcher.quoted_common(a, c)


def test_gate_names_the_true_reason_for_a_cyrillic_draft_without_russian_marks(base):
    """Приток 11 сентября 2026 разбирал «Северную верфь» как загадку: весь
    текст русский, а ворота писали «стороны и предмет названы латиницей».
    Прятать такой черновик по-прежнему верно (замер: 44 за 36 дней, сделка —
    одна, и у нее не разобран предмет), но причина обязана называть то, что
    случилось: российских признаков разбор не нашел, а не «латиница»."""
    import promote
    import send_drafts
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    cyr = {"title": "Женщины все чаще покупают сами себе бриллианты", "date": "2026-08-14",
           "buyer_name": "Женщины", "asset": "бриллианты", "src": [["web:x", "https://x.ru/1"]]}
    lat = {"title": "Atomic dohaeris: стартап привлек $1 млрд на компактные реакторы", "date": "2026-08-14",
           "src": [["web:x", "https://x.ru/2"]]}
    _bad, hold_cyr = promote.check(cyr, base, idx, inds)
    _bad, hold_lat = promote.check(lat, base, idx, inds)
    r_cyr = [r for r in hold_cyr if r.startswith("не видно связи с российским рынком")]
    r_lat = [r for r in hold_lat if r.startswith("не видно связи с российским рынком")]
    assert r_cyr and "латиницей" not in r_cyr[0] and "ни ООО/АО" in r_cyr[0], hold_cyr
    assert r_lat and "латиницей" in r_lat[0], hold_lat
    # И консоль по-прежнему прячет обоих: префикс причины тот же.
    assert all(any(str(r).startswith("не видно связи с российским рынком") for r in h)
               for h in (hold_cyr, hold_lat))
    assert send_drafts is not None


def _dup_base():
    existing = {
        "id": "gtest-dupcand", "date": "2022",
        "title": "М Холдинг Лтд приобретает ТЦ «Тестpolis» у Morgan Stanley и Hines",
        "ind": "Недвижимость", "type": "M&A", "status": "Обсуждается",
        "target": "gtest-target-company",
        "src": [["источник", "https://example.invalid/testpolis-2022"]]}
    companies = {"gtest-target-company": {"name": "Торгово-развлекательный центр «Тестполис»"}}
    return existing, companies


def test_check_dup_out_flags_only_the_pure_duplicate_candidate():
    """`dup_out` из `promote.check()` наполняется ровно тогда, когда подозрение
    на дубль — ЕДИНСТВЕННАЯ причина hold, — а не при любом ее появлении.

    13 сентября 2026 владелец возразил на план развивать консольную кнопку
    «это этап уже описанной сделки»: «мне бы хотелось, чтобы ты сам понимал,
    что это дубль». `main()` теперь отличает черновик, у которого near_duplicate
    — единственная причина (уходит на чтение, не владельцу), от черновика,
    у которого дубль — лишь одна из нескольких причин (латиница, нет стороны
    и т. п. — дочитывание пары ничего бы не решило, нужен человек все равно)."""
    import promote
    existing, companies = _dup_base()
    idx = matcher.index_base([existing], companies)
    df = promote.stem_frequency(idx)

    # Единственная причина — near_duplicate: dup_out получает кандидата.
    pure = {"title": "Продажа ТРЦ «Тестполис» фонду Balchug Capital",
           "date": "2023-04-06", "asset": "Торгово-развлекательный центр «Тестполис»",
           "buyer_name": "Balchug Capital",
           "src": [["источник", "https://example.invalid/testpolis-close"]]}
    out = []
    bad, hold = promote.check(pure, {"deals": [], "companies": companies}, idx,
                              promote.industries(), df, dup_out=out)
    assert not bad
    assert len(hold) == 1, "у черновика должна быть ровно одна причина hold: %r" % hold
    assert out and out[0][0] == "gtest-dupcand", (
        "dup_out не наполнился, хотя near_duplicate — единственная причина: %r" % out)

    # Дубль — не единственная причина (сторона не названа вовсе, предмет
    # остается): dup_out наполняется все равно (near_duplicate сработал по
    # предмету), но у hold больше одной причины, и main() не должен
    # маршрутизировать такой черновик в очередь разрешения — читать пару
    # само по себе вопрос о стороне не снимет.
    messy = dict(pure)
    messy.pop("buyer_name")
    out2 = []
    bad2, hold2 = promote.check(messy, {"deals": [], "companies": companies}, idx,
                                promote.industries(), df, dup_out=out2)
    assert not bad2
    assert out2, "near_duplicate должен был сработать и по предмету без стороны"
    assert len(hold2) > 1, "тест должен создавать черновик с НЕСКОЛЬКИМИ причинами: %r" % hold2


def test_promote_routes_a_pure_duplicate_candidate_to_the_resolution_queue(tmp_path, monkeypatch):
    """Живой прогон `promote.py`: черновик, у которого подозрение на дубль —
    единственная причина, уходит в `data/inbox/duplicates/`, а НЕ в
    `data/inbox/hold/` (откуда send_drafts.py спросил бы владельца)."""
    import promote
    existing, companies = _dup_base()
    data_path = tmp_path / "deals.json"
    data_path.write_text(json.dumps({"deals": [existing], "companies": companies,
                                     "match_keys": {}}, ensure_ascii=False), encoding="utf-8")
    pending_path = tmp_path / "pending.json"
    pending_path.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}},
                                     ensure_ascii=False), encoding="utf-8")
    drafts_dir = tmp_path / "drafts"
    drafts_dir.mkdir()
    (drafts_dir / "d1.json").write_text(json.dumps({"drafts": [
        {"draft_id": "dtest1", "title": "Продажа ТРЦ «Тестполис» фонду Balchug Capital",
         "date": "2023-04-06", "asset": "Торгово-развлекательный центр «Тестполис»",
         "buyer_name": "Balchug Capital",
         "src": [["источник", "https://example.invalid/testpolis-close"]]}]},
        ensure_ascii=False), encoding="utf-8")

    monkeypatch.setattr(promote, "ROOT", str(tmp_path))
    monkeypatch.setattr(promote, "DATA", str(data_path))
    monkeypatch.setattr(promote, "PENDING", str(pending_path))
    monkeypatch.setattr(promote, "STATE", str(state_path))
    monkeypatch.setattr(promote, "DRAFTS", str(drafts_dir))
    monkeypatch.setattr(promote, "NEW_CARDS_NEED_REVIEW", False)

    promote.main(write=True)

    hold_files = list((tmp_path / "data" / "inbox" / "hold").glob("*.json")) \
        if (tmp_path / "data" / "inbox" / "hold").exists() else []
    assert not hold_files, "чистый дубль-кандидат не должен попасть в hold/консоль: %s" % hold_files
    dup_files = list((tmp_path / "data" / "inbox" / "duplicates").glob("*.json"))
    assert dup_files, "кандидат должен лечь в data/inbox/duplicates/"
    payload = json.loads(dup_files[0].read_text(encoding="utf-8"))
    assert payload["items"] and payload["items"][0]["candidate_id"] == "gtest-dupcand"
    assert payload["items"][0]["draft"]["title"].startswith("Продажа ТРЦ")


def test_resolve_duplicates_validate_rejects_a_verdict_without_a_real_quote(tmp_path, monkeypatch):
    """Чтение может решить `new_stage`/`enrich`, только если факт дословно
    лежит в закэшированном тексте источника — та же граница, что у обычной
    правки через `review.py`, переиспользованная, а не скопированная."""
    import resolve_duplicates as rd
    existing, companies = _dup_base()
    data_path = tmp_path / "deals.json"
    data_path.write_text(json.dumps({"deals": [existing], "companies": companies},
                                    ensure_ascii=False), encoding="utf-8")
    pending_path = tmp_path / "pending.json"
    pending_path.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(rd, "DATA", str(data_path))
    monkeypatch.setattr(rd, "PENDING", str(pending_path))

    item = {"key": "k1", "candidate_id": "gtest-dupcand",
           "draft": {"title": "x"}, "reason": "тест"}
    texts, inds = [], rd.review.industries()
    data = json.load(open(data_path, encoding="utf-8"))

    # event.note — выдуманная цитата, которой нет ни в одном источнике.
    ans_bad = {"resolved": [{"key": "k1", "candidate_id": "gtest-dupcand", "verdict": "new_stage",
                             "reasoning": "источник сообщил о закрытии сделки, дословно",
                             "event": {"kind": "closed", "date": "2023-04-06",
                                      "title": "Сделка закрыта",
                                      "note": "Сделка закрыта на выдуманных условиях.",
                                      "source": ["x", "https://x.invalid"]}}]}
    out_bad = rd.validate(ans_bad, {"k1": item}, texts, inds, companies, set())
    assert out_bad[0][2], "выдуманная цитата должна быть отклонена"

    # enrich без дословной цитаты — тоже отказ.
    ans_enrich = {"resolved": [{"key": "k1", "candidate_id": "gtest-dupcand", "verdict": "enrich",
                                "reasoning": "источник называет точную сумму сделки",
                                "field_fixes": [{"field": "sum", "new": "6,08 млрд ₽",
                                                "quote": "этой фразы нет ни в одном источнике",
                                                "why": "точная цена"}]}]}
    out_enrich = rd.validate(ans_enrich, {"k1": item}, texts, inds, companies, set())
    assert out_enrich[0][2], "правка без дословной цитаты должна быть отклонена"

    # same_fact и unclear не требуют цитаты — только содержательное обоснование.
    ans_ok = {"resolved": [{"key": "k1", "candidate_id": "gtest-dupcand", "verdict": "same_fact",
                            "reasoning": "то же объявление, что уже стоит в карточке-кандидате"}]}
    out_ok = rd.validate(ans_ok, {"k1": item}, texts, inds, companies, set())
    assert not out_ok[0][2], "содержательный same_fact без цитаты не должен отклоняться: %r" % out_ok[0][2]

    # Пустое/штампованное обоснование отклоняется даже для same_fact.
    ans_lazy = {"resolved": [{"key": "k1", "candidate_id": "gtest-dupcand", "verdict": "same_fact",
                              "reasoning": "дубль"}]}
    out_lazy = rd.validate(ans_lazy, {"k1": item}, texts, inds, companies, set())
    assert out_lazy[0][2], "штамп вместо обоснования должен быть отклонен"

    # Неизвестный verdict отклоняется.
    ans_unknown = {"resolved": [{"key": "k1", "candidate_id": "gtest-dupcand",
                                 "verdict": "ignore_it", "reasoning": "неважно, достаточно длинный текст"}]}
    out_unknown = rd.validate(ans_unknown, {"k1": item}, texts, inds, companies, set())
    assert out_unknown[0][2], "неизвестный verdict должен быть отклонен"


def test_resolve_duplicates_apply_same_fact_discards_the_draft(tmp_path, monkeypatch):
    """`same_fact` не пишет ничего в карточку-кандидата — только помечает
    заголовок черновика так же, как это делает `match.py` для сильных
    совпадений (`enrich:<id>`), чтобы promote.py больше не заводил под него
    новую карточку."""
    import resolve_duplicates as rd
    import promote
    existing, companies = _dup_base()
    data_path = tmp_path / "deals.json"
    data_path.write_text(json.dumps({"deals": [existing], "companies": companies},
                                    ensure_ascii=False), encoding="utf-8")
    pending_path = tmp_path / "pending.json"
    pending_path.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    dup_dir = tmp_path / "duplicates"
    dup_dir.mkdir()
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}},
                                     ensure_ascii=False), encoding="utf-8")

    draft = {"title": "Продажа ТРЦ «Тестполис» фонду Balchug Capital", "date": "2023-04-06",
            "src": [["источник", "https://example.invalid/testpolis-close"]]}
    queue_path = dup_dir / "2026-09-13.json"
    queue_path.write_text(json.dumps({"made": "2026-09-13", "items": [
        {"key": "u::gtest-dupcand", "candidate_id": "gtest-dupcand",
         "reason": "тест", "draft": draft, "queued": "2026-09-13"}]},
        ensure_ascii=False), encoding="utf-8")

    monkeypatch.setattr(rd, "DATA", str(data_path))
    monkeypatch.setattr(rd, "PENDING", str(pending_path))
    monkeypatch.setattr(rd, "DUP_DIR", str(dup_dir))
    monkeypatch.setattr(rd, "RESOLVED_PATH", str(dup_dir / "resolved.json"))
    monkeypatch.setattr(promote, "STATE", str(state_path))

    answers_path = tmp_path / "answers.json"
    answers_path.write_text(json.dumps({"resolved": [
        {"key": "u::gtest-dupcand", "candidate_id": "gtest-dupcand", "verdict": "same_fact",
         "reasoning": "то же объявление, что уже описано в карточке-кандидате"}]},
        ensure_ascii=False), encoding="utf-8")

    rc = rd.cmd_apply(str(answers_path), write=True)
    assert rc == 0

    state = json.loads(state_path.read_text(encoding="utf-8"))
    key = promote.raw_key(draft["title"])
    assert state["raw_titles"].get(key) == "enrich:gtest-dupcand", (
        "same_fact обязан пометить заголовок как принадлежащий кандидату: %r" % state["raw_titles"])
    resolved = json.loads((dup_dir / "resolved.json").read_text(encoding="utf-8"))
    assert "u::gtest-dupcand" in resolved
    # Карточка-кандидат не тронута — same_fact ничего в нее не пишет.
    data_after = json.loads(data_path.read_text(encoding="utf-8"))
    assert data_after["deals"][0] == existing


def test_resolve_duplicates_apply_separate_releases_the_draft_as_its_own_card(tmp_path, monkeypatch):
    """`separate` не подменяет карточку-кандидата и не выбрасывает черновик —
    ставит `separate_transaction_reviewed` и отпускает черновик как отдельную
    сделку, ровно как поступил бы promote.py, не сработай near_duplicate()."""
    import resolve_duplicates as rd
    import promote
    existing, companies = _dup_base()
    data_path = tmp_path / "deals.json"
    data_path.write_text(json.dumps({"deals": [existing], "companies": companies},
                                    ensure_ascii=False), encoding="utf-8")
    pending_path = tmp_path / "pending.json"
    pending_path.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    dup_dir = tmp_path / "duplicates"
    dup_dir.mkdir()
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}},
                                     ensure_ascii=False), encoding="utf-8")

    draft = {"title": "«Тестполис-2» купил другой инвестор годы спустя", "date": "2026-01-10",
            "src": [["источник", "https://example.invalid/testpolis-second"]]}
    queue_path = dup_dir / "2026-09-13.json"
    queue_path.write_text(json.dumps({"made": "2026-09-13", "items": [
        {"key": "v::gtest-dupcand", "candidate_id": "gtest-dupcand",
         "reason": "тест", "draft": draft, "queued": "2026-09-13"}]},
        ensure_ascii=False), encoding="utf-8")

    monkeypatch.setattr(rd, "DATA", str(data_path))
    monkeypatch.setattr(rd, "PENDING", str(pending_path))
    monkeypatch.setattr(rd, "DUP_DIR", str(dup_dir))
    monkeypatch.setattr(rd, "RESOLVED_PATH", str(dup_dir / "resolved.json"))
    monkeypatch.setattr(promote, "PENDING", str(pending_path))
    monkeypatch.setattr(promote, "STATE", str(state_path))

    answers_path = tmp_path / "answers.json"
    answers_path.write_text(json.dumps({"resolved": [
        {"key": "v::gtest-dupcand", "candidate_id": "gtest-dupcand", "verdict": "separate",
         "reasoning": "другой год, другой покупатель — не тот же переговорный процесс"}]},
        ensure_ascii=False), encoding="utf-8")

    rc = rd.cmd_apply(str(answers_path), write=True)
    assert rc == 0

    data_after = json.loads(data_path.read_text(encoding="utf-8"))
    assert data_after["deals"][0]["separate_transaction_reviewed"] is True
    pending_after = json.loads(pending_path.read_text(encoding="utf-8"))
    assert len(pending_after["cards"]) == 1, "черновик должен стать своей карточкой в предпросмотре"
    assert pending_after["cards"][0]["title"] == draft["title"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    key = promote.raw_key(draft["title"])
    assert key not in state.get("raw_titles", {}), (
        "separate не должен помечать черновик как чужое обогащение — он стал своей карточкой")


def test_parent_company_is_not_linked_to_the_subsidiary_it_sold():
    """Продавец «Faurecia» не становится профилем «Faurecia (российские активы)».

    У 17 профилей-дочек («Knauf (российский бизнес)», «Avon (российское
    подразделение)», «Caterpillar (российские активы)») среди псевдонимов
    стоит голое имя МАТЕРИ. Ключ поиска у них поэтому один, и сторона,
    названная в карточке просто «Avon», связалась бы с профилем того
    самого актива, который она продала: одна запись оказалась бы и
    продавцом, и предметом. Нашли читатели очереди аудита 21 сентября
    2026 на парах Natura&Co / Avon и SoftwareONE.

    Псевдонимы при этом остаются: по ним профиль дочки ищут законно
    («продан российский бизнес Knauf»). Запрет стоит там, где решается
    роль, и только на случае «текст — голое имя матери».
    """
    import link_parties

    for text, profile in (("Faurecia", "Faurecia (российские активы)"),
                          ("Avon", "Avon (российское подразделение)"),
                          ("Knauf", "Knauf (российский бизнес)"),
                          ("Реккитт", "Reckitt (российский бизнес)")):
        assert link_parties._is_parent_of_subsidiary(text, profile) or \
            link_parties.company_key(text) != link_parties.company_key(
                link_parties.SUBSIDIARY_MARK.sub("", profile).strip()), (text, profile)

    # Обычные профили запрет не трогает — иначе он ломал бы привязку вообще.
    for text, profile in (("Knauf", "Knauf"), ("Яндекс", "Яндекс"),
                          ("Ponsse Plc", "Ponsse (российский бизнес)")):
        assert not link_parties._is_parent_of_subsidiary(text, profile), (text, profile)


def test_a_move_between_fields_never_drops_a_sentence_another_reader_just_moved_in():
    """Второй читатель переписывает поле целиком — и чужой перенос исчезает.

    Случай из очереди аудита 21 сентября 2026 (`g1f098415`, Kellogg →
    «Черноголовка»). Две находки одной карточки разбирали разные читатели.
    Первый перенес предложение из «Зачем» в пустой «Контекст». Второй читал
    карточку уже ПОСЛЕ него, увидел в «Контексте» чужое предложение — и
    честно вернул туда свое описание завода целиком, как и требует формат
    ответа («new_full_text — полный текст поля»). Сверка `old_full_text` тут
    молчит: «до» у второго было свежим, откатывать нечего. А предложение
    пропало из базы совсем.

    Сторож смотрит ТОЛЬКО на перенесенное другим читателем. Удалять текст
    читателю можно и нужно — классы STALE_STATEMENT и CONTRADICTION ровно об
    этом, — и сторож «пропало любое предложение» откатил бы пять законных
    удалений из шести (замер той же партии).
    """
    import importlib.util

    path = Path(__file__).resolve().parent / "pipeline" / "fix_audit_close_2026_09_21.py"
    spec = importlib.util.spec_from_file_location("audit_applier", path)
    applier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(applier)

    moved_in = ("Об интересе «Черноголовки» к бизнесу Kellogg стало известно "
                "в декабре 2022 года.")
    factory = ("«Келлогг Рус» была ключевой производственной площадкой Kellogg "
               "в России. На заводе выпускают печенье и готовые завтраки.")

    # Ответ первого читателя: предложение уехало из «Зачем» в «Контекст».
    first = [{"field": "eco.rationale", "old_full_text": moved_in, "new_full_text": "—"},
             {"field": "eco.context", "old_full_text": "—", "new_full_text": moved_in}]
    # Ответ второго: он видел «Контекст» уже с чужим предложением.
    second = [{"field": "eco.share", "old_full_text": factory, "new_full_text": "—"},
              {"field": "eco.context", "old_full_text": moved_in, "new_full_text": factory}]
    placed = applier.sentences_readers_placed(first + second)

    before = {"id": "x", "eco": {"context": moved_in, "share": factory}}
    after = {"id": "x", "eco": {"context": factory, "share": "—"}}
    assert moved_in in applier.lost_sentences(before, after, placed)

    # Тот же перенос, но с сохранением чужого предложения, — не потеря.
    kept = {"id": "x", "eco": {"context": moved_in + " " + factory, "share": "—"}}
    assert applier.lost_sentences(before, kept, placed) == []

    # Умышленное удаление устаревшей фразы сторож не трогает: ее никто не
    # переносил, читатель сам решил ее снять.
    stale = ("Теперь компания намерена увеличить свою долю во владимирском "
             "предприятии до 100%, и для этого нужно одобрение ФАС.")
    was = {"id": "y", "law": {"struct": stale}}
    now = {"id": "y", "law": {"struct": "—"}}
    drop = [{"field": "law.struct", "old_full_text": stale, "new_full_text": "—"}]
    assert applier.lost_sentences(
        was, now, applier.sentences_readers_placed(drop)) == []


def test_decision_topic_holds_posts_and_admin_topic_holds_service_queues(monkeypatch):
    """Разделение тем 22 сентября 2026 — по ВИДУ сообщения, не по привычке.

    Владелец: «Главное чтобы мы подтверждали посты в подтверждении постов».
    До этого дня в «Подтверждение постов» писали девять отправителей: и
    черновики постов, и заявки на вход, и вопросы про ИНН, и однофамильцы, и
    пары возможных дублей. Пост тонул среди служебного.

    Теперь «Подтверждение постов» — только то, где решается судьба поста или
    карточки; служебные очереди ушли в «Админ». Тест держит обе половины: и
    что служебное уехало, и что посты остались.
    """
    sys.path.insert(0, str(ROOT))
    import console_topics

    admin = ("send_access_requests.py", "fns_unresolved_queue.py",
             "fns_homonym_queue.py", "send_duplicate_candidates.py")
    for name in admin:
        text = (ROOT / "pipeline" / name).read_text(encoding="utf-8")
        assert "thread_id('admin')" in text, name
        assert "thread_id('decision')" not in text, name

    posts = (("ingest", "send_drafts.py"), ("ingest", "send_milestone_drafts.py"),
             ("publish", "send_telegram.py"))
    for sub, name in posts:
        text = (ROOT / "pipeline" / sub / name).read_text(encoding="utf-8")
        assert "thread_id('decision')" in text, name

    # Пока номер «Админа» не закреплен, очередь не пропадает в общей ленте,
    # а идет в запасную тему — потерять заявку на вход хуже, чем положить ее
    # не туда.
    console_topics._cache = None
    monkeypatch.delenv("TELEGRAM_TOPIC_ADMIN", raising=False)
    monkeypatch.setenv("TELEGRAM_TOPIC_DECISION", "5")
    monkeypatch.delenv("MODERATION_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    assert console_topics.thread_id("admin") == 5
    monkeypatch.setenv("TELEGRAM_TOPIC_ADMIN", "99")
    assert console_topics.thread_id("admin") == 99
    console_topics._cache = None


def test_a_transfer_to_state_management_is_recognised_in_the_active_voice_too():
    """«Путин передал во временное управление» — такая же сделка, как «переданы».

    22 сентября 2026 владелец спросил, почему в базе нет «Аптар Владимир»:
    президент передал компанию во временное управление, новость была в лентах,
    а карточки нет. Причина — фильтр знал только СТРАДАТЕЛЬНЫЙ оборот
    («активы переданы во временное управление»), а ленты пишут
    действительным: «Путин передал…». CanPack в базе есть ровно потому, что
    тот заголовок оказался страдательным.

    Классический случай «правило написали по одному примеру и оно не
    работает на соседнем» — тот же класс, что падежи и `\\b` в регулярках.

    Вторая половина теста важнее первой: «внешнее управление» — это еще и
    процедура банкротства по 127-ФЗ, и такие заголовки сделкой НЕ являются.
    Граница держится обеими сторонами, иначе, расширив правило, мы впустим
    в приток все банкротства страны.
    """
    sys.path.insert(0, str(ROOT / "pipeline" / "ingest"))
    import classify

    for title in ("Путин передал во временное управление Росимущества компанию «Аптар Владимир»",
                  "Путин подписал указ о передаче во временное управление активов «Аптар Владимир»",
                  "Российские активы Aptar переданы во временное управление",
                  "Путин передал во временное управление российские активы CanPack",
                  "Путин подписал указ о временном управлении активами Uniper и Fortum",
                  "Владимир Путин передал во внешнее управление «Аптар Владимир»"):
        assert classify.looks_like_deal(title, ""), title

    for title in ("Арбитражный суд ввел внешнее управление в ООО «Ромашка»",
                  "Собрание кредиторов продлило внешнее управление на полгода",
                  "В компании введено внешнее управление по заявлению кредитора",
                  "Внешнее управление в «Тракторных заводах» продлено до 2027 года"):
        assert not classify.looks_like_deal(title, ""), title


def test_a_post_never_shows_a_stale_report_or_a_holding_companys_rsbu():
    """Обе находки владельца 23 сентября 2026 на посте «Лента»/«Мария-Ра».

    В консоль ушла строка «Финансы покупателя, 2021 год: Выручка 855 тыс. ₽ ·
    Чистая прибыль 1,2 млрд ₽» — про сеть гипермаркетов с выручкой больше
    триллиона. Две разные причины в одной строке: брался последний ОТЧЕТ,
    какой есть (а он за 2021 год), и это была РСБУ головной структуры группы,
    где выручки почти нет, а прибыль — дивиденды дочерних компаний.
    """
    import datetime
    today = datetime.date(2026, 9, 23)
    holding = [{"year": 2021, "revenue_rub": 855_000, "net_profit_rub": 1_200_000_000}]
    assert format_post.fin_summary(holding, today=today) is None

    # каждая причина по отдельности тоже отказывает
    fresh_holding = [{"year": 2025, "revenue_rub": 855_000, "net_profit_rub": 1_200_000_000}]
    assert format_post.fin_summary(fresh_holding, today=today) is None
    stale_normal = [{"year": 2023, "revenue_rub": 100_000_000_000, "net_profit_rub": 2_000_000_000}]
    assert format_post.fin_summary(stale_normal, today=today) is None

    # 2024 — та граница, которую владелец назвал вслух: «2024 год максимум»
    ok_2024 = [{"year": 2024, "revenue_rub": 100_000_000_000, "net_profit_rub": 2_000_000_000}]
    assert format_post.fin_summary(ok_2024, today=today)[0] == 2024

    # настоящие показатели «Марии-Ра» за 2025-й проходят целиком
    maria = [{"year": 2025, "revenue_rub": 127_500_000_000, "net_profit_rub": 2_600_000_000}]
    year, text = format_post.fin_summary(maria, today=today)
    assert year == 2025 and "127,5 млрд ₽" in text


def test_a_nine_day_old_draft_no_longer_swallows_a_fresh_update():
    """Дедупликатор партии обязан смотреть на ВОЗРАСТ, а не только на имена.

    23 сентября 2026 приток молча проглотил материальное обновление: черновик
    «сотрудникам объявили о смене собственника» («Лента»/«Мария-Ра») был
    помечен вторым изданием ДЕВЯТИДНЕВНОГО черновика о переговорах — те же
    имена в кавычках, но другое событие. Карточку собрали руками, а владелец
    увидел новость на девять дней позже рынка.

    Правило писалось для «одной новости в двух изданиях за сутки», но в пул
    попадают черновики всех накопленных дней, и возраст никто не проверял.
    """
    import promote
    import match as matcher

    def twin_of(new_date, old_date):
        names_old = promote.batch_names_of('«Лента» ведет переговоры о покупке «Мария-Ра»')
        names_new = promote.batch_names_of('СМИ сообщили о продаже магазинов «Мария-Ра» сети «Лента»')
        return (matcher.quoted_common(names_new, names_old)
                and matcher.days_between(new_date, old_date) <= promote.DUP_IN_BATCH_DAYS)

    # имена совпадают в обоих случаях — решает только возраст
    assert not twin_of('2026-09-23', '2026-09-14'), 'девятидневный черновик снова глотает свежий'
    assert twin_of('2026-09-23', '2026-09-23'), 'одна новость того же дня должна склеиваться'
    assert twin_of('2026-09-23', '2026-09-22'), 'издания пишут об одном событии не строго в один день'
    assert not twin_of('2026-09-23', '2026-09-19')


def test_a_named_legal_entity_cannot_be_postponed_as_missing_a_profile():
    """«Профиля еще нет» — не причина отложить, когда юрлицо уже названо.

    Владелец 23 сентября 2026: «мы же на этапе черновика уже можем найти
    профиль и посмотреть отчетность». На карточке «Лента»/«Мария-Ра»
    предмет стоял текстом «ООО «Розница К-1»», читатель отложил профиль с
    причиной «профиля в базе еще нет» — и пост вышел без финансов предмета,
    хотя имя юрлица было прямо в карточке, а по нему ищется ИНН и отчетность.

    Откладывать по-прежнему можно лот, список сторон и физлицо: замер по базе
    в тот же день дал 29 отложенных профилей, юрлицо названо у четырех, и у
    двух из них откладывать правильно.
    """
    import accept_card

    single = accept_card.single_legal_entity
    assert single('ООО «Розница К-1»') == 'ООО «Розница К-1»'
    # вложенные кавычки — все еще одно имя
    assert single('ООО «Кинокомпания «Парадиз продакшнз»»')
    # перечисления и физлица откладывать можно
    assert single('АО «Норд-Вест СВ», «Инструмент-СВ», «Машиностроение СВ»') is None
    assert single('ООО «Некстеп», Теймур Штернлиб и Дмитрий Васильев') is None
    assert single('ПАО «Лента» и ООО «Монетка»') is None
    assert single('Александр Ракшин') is None
    assert single('бизнес-центр на Арбате') is None
    assert single('') is None

    base = {'companies': {}, 'deals': [], 'telegram_posts': {}}
    card = {'id': 'gtestlegal', 'title': 'x', 'type': 'M&A', 'status': 'Обсуждается',
            'asset': 'ООО «Розница К-1»', 'seller': 'Александр Ракшин',
            'src': [['Retailer.ru', 'https://retailer.ru/x']]}
    ans = {'id': 'gtestlegal', 'checklist': {}, 'profiles': [],
           'no_profile': {'target': 'профиля в базе еще нет',
                          'seller': 'физлицо, профиля нет'}}
    bad = accept_card.check_answer(ans, card, base)
    assert any('Розница К-1' in b for b in bad), bad
    # у физлица причина по-прежнему принимается
    assert not any('seller' in b and 'заведите профиль' in b for b in bad), bad


# ---------- Канал «Компас - Недвижимость» (решение владельца 2 октября 2026) ----------
import channels  # noqa: E402

MAIN_CH, REALTY_CH = "-1001111111111", "-1002222222222"


def test_first_post_waits_for_the_post_button_not_for_the_card_approval(monkeypatch, tmp_path, capsys):
    """Владелец, 3 ноября 2026: «вышел пост, который я не одобрял» — Шерегеш:
    ✅ стояло у карточки, кнопку «Пост в канал» никто не нажимал. «Без кнопки
    никогда»: одобренная карточка без `post_approved` первого поста не получает."""
    deal = _realty_deal("gW1", "2 млрд ₽")
    deal.pop("post_approved")
    _channels_world(monkeypatch, tmp_path, [deal])
    send_telegram.main(write=False, ignore_pace=True)
    out = capsys.readouterr().out
    assert "Ждут кнопки «Пост в канал» в консоли: 1 — gW1" in out, out[-600:]
    assert "Новых постов: 0" in out


def test_our_own_preset_post_text_still_waits_for_the_button(monkeypatch, tmp_path, capsys):
    """25 декабря 2026, ВТБ/БКС: пост об опровержении написали мы, он лежит в
    `post_override`, как и текст владельца. Без `post_text_draft` он ушел бы в канал
    сразу после одобрения карточки, без кнопки «Пост в канал»."""
    ours = dict(_realty_deal("gW2", "2 млрд ₽"), post_override="<b>Наш текст</b>\n\n<b>Сумма:</b> 2 млрд ₽\n<b>Статус:</b> Закрыта", post_text_draft=True)
    owner = dict(_realty_deal("gW3", "2 млрд ₽"), post_override="<b>Текст владельца</b>\n\n<b>Сумма:</b> 2 млрд ₽\n<b>Статус:</b> Закрыта")
    ours.pop("post_approved"), owner.pop("post_approved")
    _channels_world(monkeypatch, tmp_path, [ours, owner])
    send_telegram.main(write=False, ignore_pace=True)
    out = capsys.readouterr().out
    assert "Ждут кнопки «Пост в канал» в консоли: 1 — gW2" in out, out[-600:]
    assert "Новых постов: 1" in out


def _realty_deal(did, sum_, status="Закрыта", ind="Недвижимость", type_="M&A"):
    return {"id": did, "title": "«Ромашка» купила бизнес-центр «Лютик»", "ind": ind,
            "type": type_, "status": status, "sum": sum_, "date": FRESH_DATE,
            "reviewed": "2026-08-01", "accepted": "2026-08-01", "post_approved": True}


def _channels_world(monkeypatch, tmp_path, deals, posts=None, realty_posts=None,
                    updates=None, realty=REALTY_CH):
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["deals"] = deals
    real_data["companies"] = {}
    real_data["telegram_posts"] = posts or {}
    real_data["telegram_milestones"] = {}
    real_data.pop("telegram_posts_realty", None)
    if realty_posts is not None:
        real_data["telegram_posts_realty"] = realty_posts
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: updates or {})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setattr(send_telegram.time, "sleep", lambda s: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", MAIN_CH)
    if realty:
        monkeypatch.setenv("TELEGRAM_REALTY_CHANNEL_ID", realty)
    else:
        monkeypatch.delenv("TELEGRAM_REALTY_CHANNEL_ID", raising=False)
    return tmp_data


def _ok(mid=None):
    return {"ok": True, "result": {"message_id": mid} if mid else {}}


def test_small_realty_news_goes_only_to_the_realty_channel(monkeypatch, tmp_path):
    """Торги «Дом.РФ» на особняк — новость о недвижимости, но не крупная
    сделка: подписчику основного канала это шум. Пост уходит только в канал
    недвижимости, а в `telegram_posts` остается null — «в основном канале не
    выходил», и очередь первых постов видит карточку обработанной."""
    deal = _realty_deal("gR1", "48,7 млн ₽", status="Обсуждается", type_="Продажа с торгов")
    tmp_data = _channels_world(monkeypatch, tmp_path, [deal])
    fake = _FakeClient([_ok(501)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    assert [(u.rsplit("/", 1)[-1], j["chat_id"]) for u, j in fake.calls] == [("sendMessage", REALTY_CH)]
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"]["gR1"] is None
    assert written["telegram_posts_realty"] == {"gR1": 501}


def test_big_realty_deal_goes_to_both_channels_with_the_same_keyboard(monkeypatch, tmp_path):
    """Состоявшаяся сделка с недвижимостью от 1 млрд ₽ — в оба канала одним
    текстом и одной клавиатурой. Ссылки на пару нет ни в тексте, ни кнопкой
    (снята владельцем 29 октября 2026), первый пост после второго не правится."""
    deal = _realty_deal("gR2", "2 млрд ₽")
    tmp_data = _channels_world(monkeypatch, tmp_path, [deal])
    fake = _FakeClient([_ok(601), _ok(701)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    methods = [(u.rsplit("/", 1)[-1], j["chat_id"]) for u, j in fake.calls]
    assert methods == [("sendMessage", MAIN_CH), ("sendMessage", REALTY_CH)], methods
    for _u, j in fake.calls:
        assert "t.me/c/" not in str(j.get("reply_markup")) and "t.me/c/" not in j["text"]
    assert fake.calls[0][1]["reply_markup"] == fake.calls[1][1]["reply_markup"]
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"]["gR2"] == 601
    assert written["telegram_posts_realty"]["gR2"] == 701


def test_realty_post_never_goes_to_main_channel_when_realty_address_is_unknown(monkeypatch, tmp_path):
    """Владелец, 13 ноября 2026: «как после того, как я нажал кнопку, когда на
    посте было написано «Опубликуется в канал недвижимость», пост публикуется в
    основной канал?» Правило 2 октября («адреса нет — в основной») снято: пост
    идет только туда, куда его одобрили, иначе ждет."""
    deal = _realty_deal("gR3", "48,7 млн ₽", status="Обсуждается")
    tmp_data = _channels_world(monkeypatch, tmp_path, [deal], realty="")
    monkeypatch.setattr(send_telegram, "site_channels", lambda: {})
    fake = _FakeClient([_ok(801)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    assert not [j for u, j in fake.calls if u.endswith("sendMessage")], fake.calls
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert "gR3" not in (written.get("telegram_posts") or {})

def test_realty_post_waits_when_the_site_did_not_answer(monkeypatch, tmp_path):
    """13 ноября 2026: связь с сайтом рвалась, адрес канала недвижимости не
    узнали — пост «Газпром межрегионгаза» (офис в Челябинске) ушел в основной
    канал. Сайт не ответил — пост ждет следующего прогона."""
    deal = _realty_deal("gR5", "48,7 млн ₽", status="Обсуждается")
    tmp_data = _channels_world(monkeypatch, tmp_path, [deal], realty="")
    def _silent_site():
        send_telegram.SITE_UNREACHABLE = True
        return {}
    monkeypatch.setattr(send_telegram, "site_channels", _silent_site)
    fake = _FakeClient([_ok(802)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    assert not [j for u, j in fake.calls if u.endswith("sendMessage")], fake.calls
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert "gR5" not in (written.get("telegram_posts") or {})


def test_old_posts_are_not_edited_automatically(monkeypatch, tmp_path):
    """Владелец, 13 ноября 2026: «Старые посты править не надо». После вычитки
    базы публикация собиралась переписать 95 давно вышедших постов. Пост
    карточки старше трех дней сам не правится, снимок обновляется."""
    from datetime import date
    assert send_telegram.post_is_old({"added": "2026-11-01"}, today=date(2026, 11, 13))
    assert not send_telegram.post_is_old({"added": "2026-11-12"}, today=date(2026, 11, 13))
    assert send_telegram.post_is_old({}, today=date(2026, 11, 13))
    deal = _realty_deal("gR9", "2 млрд ₽")
    deal["added"] = "2026-09-01"
    tmp_data = _channels_world(monkeypatch, tmp_path, [deal], posts={"gR9": 601},
                               realty_posts={"gR9": 701}, updates={"gR9": ["появилась сумма"]})
    fake = _FakeClient([_ok(), _ok()])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    assert not [u for u, _j in fake.calls if u.endswith("editMessageText")], fake.calls


def test_update_edits_the_post_in_every_channel_it_went_to(monkeypatch, tmp_path):
    """Новый факт правит пост там, где он вышел, — в обоих каналах, и кнопка
    «Открыть карточку сделки» при правке не теряется (без ссылки на пару)."""
    monkeypatch.setattr(send_telegram, "post_is_old", lambda *a, **k: False)  # пост свежий
    deal = _realty_deal("gR4", "2 млрд ₽")
    _channels_world(monkeypatch, tmp_path, [deal], posts={"gR4": 601},
                    realty_posts={"gR4": 701}, updates={"gR4": ["появилась сумма"]})
    fake = _FakeClient([_ok(), _ok()])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    edits = {j["chat_id"]: j for u, j in fake.calls if u.endswith("editMessageText")}
    assert set(edits) == {MAIN_CH, REALTY_CH}, fake.calls
    assert edits[MAIN_CH]["message_id"] == 601 and edits[REALTY_CH]["message_id"] == 701
    for j in edits.values():
        assert "Открыть карточку сделки" in str(j["reply_markup"]) and "t.me/c/" not in str(j["reply_markup"])


def test_an_approved_proposal_edits_an_owner_text_post_and_becomes_its_text(monkeypatch, tmp_path):
    """29 октября 2026, «Агропромкредит»: пост вышел текстом владельца без суммы,
    карточка узнала цену, автоправка текст владельца не трогает, второй пост
    владелец запретил («его просто нужно изменить с указанием новых вводных»).
    `propose_post_edit.py` шлет новый текст в консоль; «Пост в канал»
    (решение `<id>~edit`) — пост правится там, где вышел, новый текст
    становится текстом владельца; «Без поста» — предложение снимается.
    Решения по правке не путаются с вехами."""
    import approve
    NEW = ('<b>«ЭсЭфАй» выиграла торги</b>\n\n<b>Покупатель:</b> ПАО «ЭсЭфАй»\n<b>Продавец:</b> ПСБ\n'
           '<b>Предмет:</b> Агропромкредит\n<b>Сумма:</b> 1,427 млрд ₽\n<b>Статус:</b> Закрыта · октябрь 2026\n\n'
           '<b>Источник:</b> <a href="https://e1.ru/1">E1.RU</a>')
    deal = {"id": "gE1", "title": "«ЭсЭфАй» выиграла торги", "date": "2026-10-27", "status": "Закрыта",
            "type": "Продажа с торгов", "buyer": "ПАО «ЭсЭфАй»", "seller": "ПСБ", "asset": "Агропромкредит",
            "sum": "1,427 млрд ₽", "ind": "Банки", "src": [["E1.RU", "https://e1.ru/1"]],
            "reviewed": "2026-10-27", "accepted": "2026-10-27",
            "post_override": "<b>старый текст владельца</b>", "post_edit_proposal": NEW}
    other = dict(deal, id="gE2", post_edit_proposal="<b>другое предложение</b>")
    _channels_world(monkeypatch, tmp_path, [deal, other], posts={"gE1": 601, "gE2": 602},
                    updates={"gE1": ["появилась сумма"]})
    decisions = [{"id": 31, "deal_id": "gE1~edit", "verdict": "post_yes", "created_at": "2026-10-29T10:00:00+00:00"},
                 {"id": 32, "deal_id": "gE2~edit", "verdict": "post_no", "created_at": "2026-10-29T10:00:00+00:00"}]
    consumed = []
    monkeypatch.setattr(approve, "fetch_decisions", lambda: (decisions, ("site", "t")))
    monkeypatch.setattr(approve, "consume", lambda handle, ids: consumed.extend(ids))
    monkeypatch.setattr(send_telegram, "site_channel_edits", lambda: {"%s:%s" % (MAIN_CH, 601): True})
    assert send_telegram.milestone_decisions(decisions) == {}
    assert send_telegram.post_edit_decisions(decisions) == {"gE1": ("post_yes", 31, None), "gE2": ("post_no", 32, None)}
    # своя редакция владельца сильнее предложения: текст уходит с ссылкой на карточку
    own = [{"id": 33, "deal_id": "gE1~edit", "verdict": "post_yes", "edited_text": "Своя редакция\n\nПокупатель: ПАО «ЭсЭфАй»",
            "created_at": "2026-10-29T11:00:00+00:00"}]
    own_edits, _d, _ids = send_telegram.plan_post_edits([dict(deal)], own, {"gE1": 601}, {})
    assert own_edits and own_edits[0][2].startswith("Своя редакция") and "карточке сделки" in own_edits[0][2]
    fake = _FakeClient([_ok()])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    edits = [(u.rsplit("/", 1)[-1], j) for u, j in fake.calls]
    assert [m for m, _j in edits] == ["editMessageText"], edits
    assert edits[0][1]["message_id"] == 601 and edits[0][1]["text"] == NEW
    written = {d["id"]: d for d in json.loads((tmp_path / "deals_promoted.json").read_text(encoding="utf-8"))["deals"]}
    assert written["gE1"]["post_override"] == NEW and "post_edit_proposal" not in written["gE1"]
    assert "post_edit_proposal" not in written["gE2"] and written["gE2"]["post_override"] == "<b>старый текст владельца</b>"
    assert sorted(consumed) == [31, 32]


def test_owner_text_sent_after_the_decision_was_taken_still_becomes_the_first_post(monkeypatch, tmp_path):
    """29 октября 2026, Velle (g3555ea6e): «опубликовать» нажато, approve.py
    применил, прогон ушел в pytest; за это время владелец ответил на проект
    поста своим текстом — пост вышел автотекстом («выложил пост без моих
    правок, это возмутимо»). Первый пост берет текст владельца из решения
    прямо перед отправкой и гасит это решение."""
    import approve
    # Дата — сегодняшняя: зашитая «2026-10-29» через 30 дней стала несвежей, и пост
    # засевался без отправки (тест упал 29 ноября 2026 не из-за кода, а из-за календаря).
    day = date.today().isoformat()
    deal = {"id": "gV1", "title": "«Логика молока» купила владельца бренда Velle", "date": day,
            "status": "Закрыта", "type": "M&A", "buyer_name": "Логика молока", "seller": "Владислав Романовский",
            "asset": "ООО «Велле Холдинг»", "ind": "Пищепром и напитки", "src": [["ТАСС", "https://tass.ru/1"]],
            "reviewed": day, "post_approved": True, "accepted": day}
    _channels_world(monkeypatch, tmp_path, [deal], realty="")
    owner = "«Логика молока» купила бренд растительных продуктов Velle\n\nПокупатель: Логика молока\nПродавцы: Владислав Романовский, Петр Жуков\nСтатус: Закрыта"
    decisions = [{"id": 1092, "deal_id": "gV1", "verdict": "approve", "edited_text": owner,
                  "created_at": "2026-10-29T11:12:28+00:00"}]
    consumed = []
    monkeypatch.setattr(approve, "fetch_decisions", lambda: (decisions, ("site", "t")))
    monkeypatch.setattr(approve, "consume", lambda handle, ids: consumed.extend(ids))
    fake = _FakeClient([_ok(901)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    send_telegram.main(write=True, ignore_pace=True)
    sent = [j for u, j in fake.calls if u.endswith("sendMessage")]
    assert len(sent) == 1 and sent[0]["text"].startswith("«Логика молока» купила бренд растительных продуктов Velle")
    assert "Продавцы: Владислав Романовский" in sent[0]["text"] and "карточке сделки" in sent[0]["text"]
    assert 1092 in consumed
    written = json.loads((tmp_path / "deals_promoted.json").read_text(encoding="utf-8"))
    assert written["deals"][0]["post_override"].startswith("«Логика молока» купила бренд")
    assert written["telegram_posts"]["gV1"] == 901


def test_channel_rule_counts_a_deal_sum_but_not_an_auction_start_or_a_rumour():
    """«Прям сделка и сумма больше миллиарда»: состоялась или подписана, и
    число в карточке — цена сделки. Стартовая цена торгов — не цена;
    «Обсуждается» — не сделка; не недвижимость — основной канал."""
    route = channels.channels_for
    assert route(_realty_deal("a", "2 млрд ₽")) == ("main", "realty")
    assert route(_realty_deal("b", "около 1,5 млрд ₽")) == ("main", "realty")
    assert route(_realty_deal("c", "900 млн ₽")) == ("realty",)
    assert route(_realty_deal("d", "2 млрд ₽", status="Обсуждается")) == ("realty",)
    assert route(_realty_deal("e", "стартовая цена 3 млрд ₽", type_="Продажа с торгов")) == ("realty",)
    assert route(_realty_deal("f", "Не раскрыта")) == ("realty",)
    assert route(_realty_deal("g", "5 млрд ₽", ind="ИТ и интернет")) == ("main",)
    assert route(_realty_deal("h", "48 млн ₽"), realty_known=False) == ("main",)
    converted = dict(_realty_deal("i", "$20 млн"),
                     facts={"price": {"meaning": "foreign_currency", "value_rub": 1.9e9}})
    assert route(converted) == ("main", "realty")


def test_console_draft_says_which_channel_the_post_goes_to():
    """Владелец одобряет пост в консоли — и должен видеть, куда он уйдет."""
    import send_drafts
    small = _realty_deal("gR5", "48 млн ₽", status="Обсуждается")
    big = _realty_deal("gR6", "2 млрд ₽")
    assert "В КАНАЛ «Компас - Недвижимость»" in send_drafts.post_message_text(small, {}, rendered="текст")
    assert "В ОБА КАНАЛА" in send_drafts.post_message_text(big, {}, rendered="текст")
    other = dict(big, ind="ИТ и интернет")
    assert send_drafts.post_message_text(other, {}, rendered="текст").startswith("📣 [пост gR6] — В ОСНОВНОЙ КАНАЛ, на проверку")
    # Отрасль не определена: пост пойдет в основной — консоль говорит это и предупреждает (Главпочтамт, 2 ноября 2026).
    unknown = dict(small, ind="Не определена")
    assert "ОТРАСЛЬ НЕ ОПРЕДЕЛЕНА" in send_drafts.post_message_text(unknown, {}, rendered="текст")


def test_realty_channel_from_the_site_is_never_taken_for_the_main_one(monkeypatch):
    """2 октября 2026 сайт записал канал недвижимости в ячейку основного.
    Рутина без переменной окружения не должна принять его за основной."""
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@projectcompassru")
    monkeypatch.delenv("TELEGRAM_REALTY_CHANNEL_ID", raising=False)
    site = {"chat_id": REALTY_CH, "realty_chat_id": REALTY_CH}
    assert send_telegram.channel_address(site) != REALTY_CH
    site = {"chat_id": MAIN_CH, "realty_chat_id": REALTY_CH}
    assert send_telegram.channel_address(site) == MAIN_CH
    assert send_telegram.realty_channel_address(site, MAIN_CH) == REALTY_CH
    assert send_telegram.realty_channel_address({"realty_chat_id": MAIN_CH}, MAIN_CH) == ""


def test_aggregator_moves_to_discovery_when_an_original_source_appears():
    """Правило владельца 3 октября 2026: агрегатор — место, где о сделке
    узнали, а не где факт подтвержден. Пока он единственный источник —
    остается на виду; появился первоисточник — уходит в `discovery_src`."""
    from pipeline import source_names as sn
    assert sn.is_aggregator("https://mergers.ru/news/x-123")
    assert sn.is_aggregator("https://t.me/dealsma/7426")
    assert sn.is_aggregator("https://t.me/s/LawFirms/55")
    assert not sn.is_aggregator("https://t.me/LevelLegalServices/12")   # канал самой фирмы
    assert not sn.is_aggregator("https://www.rbc.ru/business/1")
    card = {"id": "x", "src": [["@dealsma (Telegram)", "https://t.me/dealsma/7426"]]}
    assert sn.settle_sources(card) is False and len(card["src"]) == 1
    card["src"].append(["РБК", "https://www.rbc.ru/business/1"])
    assert sn.settle_sources(card) is True
    assert card["src"] == [["РБК", "https://www.rbc.ru/business/1"]]
    assert card["discovery_src"] == [["@dealsma (Telegram)", "https://t.me/dealsma/7426"]]
    assert sn.settle_sources(card) is False, "повторный вызов ничего не меняет"


# ---------- 3 октября 2026: правила владельца по постам 28–29 сентября ----------

def test_approval_stage_names_the_body():
    """Этап согласования называет, чье это согласование — из текста новости."""
    import draft
    ev = lambda t: (draft.guess_event({"title": t, "summary": "", "date": "2026-01-01"}) or {}).get("title")
    assert ev("ФАС одобрила покупку сети «Пеко»") == "ФАС одобрила сделку"
    assert ev("Президент разрешил «НордЛайн» купить долю в «Арктик СПГ 2»") == "Президент разрешил сделку"
    assert ev("Правкомиссия одобрила продажу завода") == "Правкомиссия одобрила сделку"
    assert ev("Компания получила одобрение регулятора на сделку") == "Согласование получено"


def test_post_subject_has_no_registry_ids_or_party_narrative():
    """«Предмет» — что покупают, не «кто что получил»; ИНН/ОГРН в канал не
    выносятся (владелец, 28–29 сентября 2026)."""
    deal = {"id": "x", "title": "Тест", "date": "2026-09-01", "status": "Закрыта", "ind": "Ритейл",
            "type": "M&A", "buyer_name": "ООО «Альфа»", "seller": "Иван Иванов",
            "asset": "100% ООО «Бета» (магазин) — ИНН 1234567890, ОГРН 1234567890123",
            "sum": "Не раскрыта",
            "eco": {"share": "ООО «Альфа» получила 100% в уставном капитале компании, управляющей магазином. "
                             "Магазин работает с 2010 года."},
            "src": [["Ъ", "https://www.kommersant.ru/doc/1"]]}
    text = format_post.render(deal, {})
    plain = [re.sub(r"<[^>]+>", "", l) for l in text.splitlines()]
    subject = next(l for l in plain if l.startswith("Предмет"))
    import check_post
    assert "ИНН" not in text and "ОГРН" not in text, text
    assert "получила 100%" not in subject and "100% ООО «Бета»" in subject, subject
    # С 28 октября 2026 рассказ в `eco.share` к предмету не клеится вовсе.
    assert subject == "Предмет: 100% ООО «Бета» (магазин)", subject
    assert check_post.check(text) == []
    bad = check_post.check("Предмет: «УК» получила 100% в капитале — ИНН 1234567890.\nСтатус: Закрыта")
    assert any("действие стороны" in p for p in bad) and any("ИНН" in p for p in bad), bad


def test_exit_from_russia_headlines_are_deals_with_seller_and_subject():
    """28 сентября 2026 «Ведомости», «Известия» и Sostav написали об уходе
    OTP Bank из России — фильтр не знал этих слов и молча отбросил все три;
    сделку мы узнали через шесть дней из поста конкурента. Теперь заголовок
    проходит фильтр и разбирается сторонами: продавец — компания, предмет —
    ее российский бизнес. Отрицание — не сделка."""
    import classify
    import draft
    for title in ("Венгерский OTP Bank рассматривает возможность полного ухода из России",
                  "Венгерский OTP Bank хочет уйти из России",
                  "Bloomberg стало известно о рассмотрении «ОТП Банком» выхода с российского рынка",
                  "Венгерский OTP Bank задумался об уходе из России"):
        assert classify.looks_like_deal(title), title
    assert draft.guess_parties("Венгерский OTP Bank рассматривает возможность полного ухода из России") \
        == (None, "российский бизнес OTP Bank", "OTP Bank", None)
    assert draft.guess_parties("Немецкая компания Henkel объявила об уходе из России")[2] == "Henkel"
    assert draft.guess_parties("Henkel не планирует уходить из России") == (None, None, None, None)
    assert not classify.looks_like_deal("Футболист Иванов объявил об уходе из «Зенита»")



def test_silence_clock_runs_without_pending_since():
    """Карточка без `pending_since` не должна ждать вечно: 18 сентября три
    карточки (Мадрид, Nestlé, «Ашан») завели мимо promote.py, и три недели
    отчет обещал «выйдут сами в ближайшие сутки» при «0 ч из 24». Молчание
    с 12 ноября 2026 не публикует, но часы ожидания (по ним напоминание в
    личку) обязаны идти и без `pending_since`."""
    import approve
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    old_day = (now - timedelta(days=3)).date().isoformat()
    cards = [{"id": "n1", "draft_sent": True, "reviewed": old_day, "accepted": old_day}]
    publish, _hold, wait, _discard = approve.plan_actions(cards, [], now)
    assert publish == []
    assert [c["id"] for c, _w in wait] == ["n1"]
    assert approve.hours_pending(cards[0], now) >= 48


def test_a_no_post_decision_survives_a_hold_and_a_resend(tmp_path, monkeypatch):
    """28 октября 2026, лицензия на участок в Башкирии (gf2b5f78c): партнер
    нажал «без поста», карточку придержали из-за тестов, решения подтвердились
    сайту, карточку показали заново, владелец нажал «публикуем» — и утром пост
    вышел в канал («мы вроде вчера обсудили, что только на сайт»). Вердикт о
    посте запоминается у карточки в очереди и применяется при публикации."""
    import approve
    from datetime import datetime, timedelta, timezone
    stale = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec="seconds")
    card = {"id": "gf2b5f78c", "title": "Лицензия", "date": "2026-10-28", "draft_sent": True,
            "pending_since": stale, "reviewed": "2026-10-28", "accepted": "2026-10-28", "held": True}
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": [card]}, ensure_ascii=False), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps({"deals": [], "companies": {}}, ensure_ascii=False), encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}}), encoding="utf-8")
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(tmp_path / "consume.json"))
    import promote
    monkeypatch.setattr(promote, "STATE", str(state))
    monkeypatch.setattr(promote, "notify", lambda *a, **k: None)
    # прогон 1: «без поста» и «придержать» — карточка остается в очереди
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 1, "deal_id": "gf2b5f78c", "verdict": "post_no", "created_at": "2026-10-28T16:00:00+00:00"},
        {"id": 2, "deal_id": "gf2b5f78c", "verdict": "hold", "created_at": "2026-10-28T16:01:00+00:00"}], None))
    approve.main(write=True)
    left = json.loads(pending.read_text(encoding="utf-8"))["cards"]
    assert left and left[0]["post_verdict"] == "post_no"
    # прогон 2: решения подтверждены сайту и забыты им, карточку показали заново, «публикуем»
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 3, "deal_id": "gf2b5f78c", "verdict": "approve", "created_at": "2026-10-28T18:00:00+00:00"}], None))
    approve.main(write=True)
    deals = json.loads(data.read_text(encoding="utf-8"))["deals"]
    assert [d["id"] for d in deals] == ["gf2b5f78c"]
    assert deals[0].get("no_post") is True and "post_verdict" not in deals[0]


def test_approve_keeps_a_preset_added_date(tmp_path, monkeypatch):
    """Старая новость, выпущенная с опозданием, встает в ленту по своей дате.

    Лента сайта сортирует по `added`; approve.py ставил его сегодняшним днем,
    и три сентябрьские карточки (Мадрид, Nestlé, «Ашан») встали бы наверх.
    Владелец 9 октября 2026: «вставь нормально по дате»."""
    import approve
    from datetime import datetime, timedelta, timezone
    stale = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec="seconds")
    card = {"id": "gold1", "title": "старая", "date": "2026-09-16", "added": "2026-09-16",
            "draft_sent": True, "pending_since": stale, "reviewed": "2026-09-18",
            "accepted": "2026-09-18", "no_post": True}
    fresh_card = dict(card, id="gnew1", title="свежая")
    fresh_card.pop("added")
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": [card, fresh_card]}, ensure_ascii=False),
                       encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps({"deals": [], "companies": {}}, ensure_ascii=False),
                    encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}}), encoding="utf-8")
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(tmp_path / "consume.json"))
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 1, "deal_id": "gold1", "verdict": "approve", "created_at": stale},
        {"id": 2, "deal_id": "gnew1", "verdict": "approve", "created_at": stale}], None))
    import promote
    monkeypatch.setattr(promote, "STATE", str(state))
    monkeypatch.setattr(promote, "notify", lambda *a, **k: None)
    approve.main(write=True)
    added = {d["id"]: d["added"] for d in json.loads(data.read_text(encoding="utf-8"))["deals"]}
    assert added["gold1"] == "2026-09-16"
    assert added["gnew1"] == datetime.now(timezone.utc).date().isoformat()


def test_card_prose_is_written_from_facts_not_copied_from_the_quote():
    """Текст карточки пишется по фактам, цитата — доказательство (14.10.2026).

    Владелец об «Азимуте» в Ярославле: «он не переписывает, тупо забирает
    куски». review.py требовал дословности и от прозы — и 4097 из 5862
    текстовых правок были цитатами слово в слово. Теперь текстовое поле
    обязано НЕ повторять цитату: ни подряд, ни скелетом с заменой слов, ни
    числом, которого в цитатах нет. Структурные поля — по-прежнему перенос.
    """
    import review
    import write_card
    card = {"id": "x", "eco": {"val": "—"}, "law": {"terms": "—"}}
    q1 = ("Продажа состоялась по минимальной цене, поскольку других претендентов "
          "на актив не нашлось, сообщили в министерстве.")
    q2 = "Итоговая цена составила 361,9 млн рублей."
    quote = q1 + " … " + q2

    def refused(new, field="eco.val", quote=quote):
        return review.check(dict(id="x", field=field, old="—", new=new, quote=quote),
                            card, [q1 + " Затем было еще. " + q2], {}, set())

    assert refused(q1)                                         # копия
    assert refused("Продажа состоялась по самой минимальной цене, так как других "
                   "претендентов на этот актив не нашлось.")  # скелет с заменой слов
    assert refused("Других покупателей не было, и объект ушел за 400 млн ₽.")  # чужое число
    assert refused("Как пишет «Коммерсантъ», других покупателей не было.")     # пометка издания
    assert not refused("Других покупателей не было, поэтому объект ушел по нижнему "
                       "порогу — за 361,9 млн ₽.")
    # Каждая из нескольких цитат обязана быть настоящей.
    assert any("цитаты нет" in b for b in
               refused("Других покупателей не было.", quote=q1 + " … выдуманная фраза"))
    # Структурное поле — как раньше, дословный перенос.
    assert review.check(dict(id="x", field="asset", old=None, new="Отель «Альфа»",
                             quote="продан отель «Бета»"), card, [], {}, set())

    # write_card: пишущий видит факты без цитат; правка несет цитаты своих фактов.
    evidence = [{"field": "eco.val", "fact": "Других участников не было", "quote": q1,
                 "source": "Ъ", "url": "https://x"},
                {"field": "eco.val", "fact": "Цена 361,9 млн ₽", "quote": q2,
                 "source": "Ъ", "url": "https://x"}]
    shown = write_card.facts_text(evidence)
    assert "Других участников" in shown and q1 not in shown and "Ъ" not in shown
    written = {"eco.val": {"text": "Других покупателей не было, поэтому объект ушел по "
                                   "нижнему порогу — за 361,9 млн ₽.", "facts": [1, 2]},
               "law.terms": {"text": "—", "facts": []},
               "eco.context": {"text": "Что-то без опоры.", "facts": []}}
    fixes, notes = write_card.build_fixes("x", card, evidence, written)
    assert [f["field"] for f in fixes] == ["eco.val"]
    assert fixes[0]["quote"] == q1 + " … " + q2 and fixes[0]["old"] == "—"
    assert any("eco.context" in n for n in notes)              # без фактов — не пишется


def test_several_approved_posts_go_out_twenty_minutes_apart(monkeypatch, tmp_path):
    """Владелец, 14 октября 2026: «если я одобряю одновременно несколько —
    по 20 минут; остальные посты — как можно быстрее». Дневной размазки нет;
    новый пост ждет 20 минут от предыдущего (и от последнего поста прошлого
    прогона), прогон ждет не дольше RUN_WAIT_S, остальное — следующим
    прогоном; каждый пост пишется на диск сразу после отправки."""
    from datetime import datetime, timezone
    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data["telegram_posts"] = {}
    real_data["telegram_last_post_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "MAX_SENDS_PER_RUN", 3)
    monkeypatch.setattr(send_telegram, "PUBLISH_WINDOW", "0-24")
    monkeypatch.setattr(send_telegram, "in_window_after", lambda *a, **k: True)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@channel")
    monkeypatch.setenv("TELEGRAM_REALTY_CHANNEL_ID", "@realty")  # без адреса посты о недвижимости ждут
    sleeps, saved_after_first = [], []

    def fake_sleep(s):
        sleeps.append(s)
        if len(sleeps) == 2:      # перед вторым постом первый уже на диске
            disk = json.loads(tmp_data.read_text(encoding="utf-8"))
            saved_after_first.append({**disk["telegram_posts"], **(disk.get("telegram_posts_realty") or {})})
    monkeypatch.setattr(send_telegram.time, "sleep", fake_sleep)
    fake = _FakeClient([{"ok": True, "result": {"message_id": 2000 + i}} for i in range(3)])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setattr(send_telegram, "plan_digest", lambda *a, **k: (None, None, "выключена в тесте", []))

    send_telegram.main(write=True)

    assert len(fake.calls) == 2, "третий пост не помещается в 45 минут ожидания — уходит следующим прогоном"
    assert len(sleeps) == 2 and all(1150 < s <= 1200 for s in sleeps), sleeps
    assert any(v in (2000, 2001, 2002) for v in saved_after_first[0].values()), "первый пост не записан до ожидания второго"
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    sent = [v for v in list(written["telegram_posts"].values()) + list((written.get("telegram_posts_realty") or {}).values())
            if v in (2000, 2001, 2002)]
    assert written["telegram_last_post_at"] and len(sent) == 2
    # Один пост и давно не было постов — уходит сразу, без паузы.
    assert send_telegram.gap_wait_s("2026-01-01T00:00:00+00:00") == 0


def test_reworded_target_finances_are_not_news_for_the_channel():
    """Пересказ карточки (16 октября 2026) переставил числа в финансах
    покупаемой компании — публикация собиралась править 19 постов шапкой
    «Новое о сделке · уточнены финансы», хотя нового ничего. Те же числа в
    другом порядке — не новость; новое число — новость."""
    import send_telegram
    assert send_telegram._same_numbers('выручка 711,7 млн, прибыль 94,3 млн (2025)',
                                       'За 2025 год прибыль 94,3 млн при выручке 711,7 млн')
    assert not send_telegram._same_numbers('выручка 711,7 млн', 'выручка 711,7 млн, 200 сотрудников')
    assert not send_telegram._same_numbers('', 'выручка 5 млн')



# ---------- временное управление по указу (решение владельца 16 октября 2026) ----------

def test_temporary_management_gets_its_own_type_on_intake(base):
    """Новость о передаче во временное управление по указу получает тип
    «Временное управление», а не «M&A»; ворота не требуют от нее покупателя
    или продавца — их у временного управления нет; приемка ловит такую
    карточку с типом «M&A» и с заполненными сторонами."""
    import draft as draft_mod
    import promote
    import accept_card
    title = "Путин передал во временное управление «Центр Капиталу» активы Tarkett"
    assert draft_mod.guess_type(title) == "Временное управление"
    assert draft_mod.guess_type("«Ромашка» купила 100% «Лютика»") == "M&A"
    # «Внешнее управление» — еще и процедура банкротства: типа не меняет.
    assert draft_mod.guess_type("Суд ввел внешнее управление на заводе") != "Временное управление"
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": title, "date": FRESH_DATE, "ind": sorted(inds)[0], "type": "Временное управление",
             "src": [["источник", "https://example.invalid/custody-738"]],
             "asset": "российские активы Tarkett"}
    _bad, hold = promote.check(draft, base, idx, inds)
    assert not any("не названа ни одна сторона" in r for r in hold), hold
    as_ma = dict(draft, type="M&A")
    _bad, hold = promote.check(as_ma, base, idx, inds)
    assert any("не названа ни одна сторона" in r for r in hold), hold
    card = {"id": "gtm1", "title": "Активы Tarkett переданы во временное управление «Центр Капиталу»",
            "type": "M&A", "buyer_name": "«Центр Капитал»", "seller": "Tarkett",
            "asset": "российские активы Tarkett", "eco": {}, "law": {}}
    codes = [c for c, _ in accept_card.findings(card, {"companies": {}})]
    assert "custody_type" in codes, codes
    codes = [c for c, _ in accept_card.findings(dict(card, type="Временное управление"), {"companies": {}})]
    assert "custody_parties" in codes and "custody_no_parties" in codes, codes
    clean = dict(card, type="Временное управление", no_parties="Временное управление по указу")
    for f in ("buyer_name", "seller"):
        clean.pop(f)
    codes = [c for c, _ in accept_card.findings(clean, {"companies": {}})]
    assert not {"custody_type", "custody_parties", "custody_no_parties"} & set(codes), codes


def test_temporary_management_post_names_no_buyer_or_seller():
    """Пост о временном управлении не называет покупателя и продавца:
    только временного управляющего и собственника — и только если названы."""
    deal = {"id": "gtm2", "title": "Активы «Тест» переданы во временное управление",
            "type": "Временное управление", "status": "Закрыта", "date": FRESH_DATE,
            "asset": "российские активы «Тест»", "ind": "Производство тары"}
    text = format_post.render(deal, {})
    assert "Покупатель" not in text and "Продавец" not in text, text
    assert "не раскрыт" not in text, text
    assert "#MA" not in text and "#временное_управление" in text, text
    named = format_post.render(dict(deal, buyer_name="«Центр Капитал»", seller="Tarkett"), {})
    assert "<b>Временный управляющий:</b> «Центр Капитал»" in named, named
    assert "<b>Собственник:</b> Tarkett" in named, named
    import send_drafts
    msg = send_drafts.card_message(dict(deal, buyer_name="«Центр Капитал»"), {})
    assert "Временный управляющий: «Центр Капитал»" in msg and "Покупатель" not in msg, msg


# ---------- передача в управление и оферта (решения владельца 6 ноября 2026) ----------

def test_management_handover_gets_its_own_type_on_intake(base):
    """Собственник сам (не указом) передал управление компанией управляющей
    компании — тип «Передача в управление» (птицефабрика «Островная»), не
    «Временное управление» и не «M&A». Приемка требует управляющую компанию
    стороной и не пускает продавца; временное управление без указа — находка."""
    import draft as draft_mod
    import promote
    import accept_card
    import review
    title = "Сахалинскую птицефабрику передали в управление частной компании"
    assert draft_mod.guess_type(title) == "Передача в управление"
    assert draft_mod.guess_type("Путин передал во временное управление «Центр Капиталу» активы") \
        == "Временное управление"
    assert draft_mod.guess_type("Акции переданы в доверительное управление") == "M&A"
    assert review.TYPE_WORDS["Передача в управление"]
    assert any(w in "фабрика передана в управление ооо"
               for w in review.status_words("Закрыта", "Передача в управление"))
    idx, inds = matcher.index_base(base["deals"]), promote.industries()
    draft = {"title": title, "date": FRESH_DATE, "ind": sorted(inds)[0], "type": "Передача в управление",
             "src": [["источник", "https://example.invalid/mgmt-1"]], "asset": "птицефабрика «Тест»"}
    _bad, hold = promote.check(draft, base, idx, inds)
    assert not any("не названа ни одна сторона" in r for r in hold), hold
    comps = {"gmgr": {"name": "Тест-Управление", "ind": "Агро", "desc": "Управляет фабриками."}}
    card = {"id": "gmg1", "title": "Птицефабрика «Тест» передана в управление «Тест-Управлению»",
            "type": "M&A", "asset": "управление птицефабрикой «Тест»", "eco": {}, "law": {}}
    codes = [c for c, _ in accept_card.findings(card, {"companies": comps})]
    assert "management_type" in codes, codes
    mg = dict(card, type="Передача в управление", seller="Правительство области")
    codes = [c for c, _ in accept_card.findings(mg, {"companies": comps})]
    assert "management_manager" in codes and "management_seller" in codes, codes
    ok = dict(card, type="Передача в управление", buyer="gmgr")
    codes = [c for c, _ in accept_card.findings(ok, {"companies": comps})]
    assert not {"management_type", "management_manager", "management_seller", "management_title"} & set(codes), codes
    codes = [c for c, _ in accept_card.findings(dict(ok, title="«Тест» сменила руководство"),
                                                {"companies": comps})]
    assert "management_title" in codes, codes
    # Временное управление без указа — повод сменить тип.
    custody = dict(card, type="Временное управление", buyer=None,
                   no_parties="Управление передано по конкурсу, собственность не переходила.")
    codes = [c for c, _ in accept_card.findings(custody, {"companies": comps})]
    assert "custody_not_decree" in codes, codes


def test_management_handover_post_names_the_managing_company():
    """Пост о передаче в управление: строка «Управляющая компания» вместо
    «Покупатель», без «Продавец: не раскрыт», хэштег #передача_в_управление;
    так же консоль (`send_drafts.card_message`)."""
    comps = {"gmgr": {"name": "Тест-Управление", "ind": "Агро", "desc": "Компания с опытом управления фабриками."}}
    deal = {"id": "gmg2", "title": "Птицефабрика «Тест» передана в управление «Тест-Управлению»",
            "type": "Передача в управление", "status": "Закрыта", "date": FRESH_DATE,
            "buyer": "gmgr", "asset": "управление птицефабрикой «Тест»", "ind": "Агро"}
    text = format_post.render(deal, comps)
    assert "<b>Управляющая компания:</b> Тест-Управление" in text, text
    assert "Покупатель" not in text and "Продавец" not in text and "не раскрыт" not in text, text
    assert "#передача_в_управление" in text and "#MA" not in text and "#временное_управление" not in text, text
    assert format_post.deal_kind(deal) == "management"
    import send_drafts
    msg = send_drafts.card_message(deal, comps)
    assert "Управляющая компания: Тест-Управление" in msg and "Покупатель" not in msg, msg
    # Без управляющей компании — «не раскрыт», а не молчание: это сторона карточки.
    bare = format_post.render(dict(deal, buyer=None), comps)
    assert "<b>Управляющая компания:</b> не раскрыт" in bare, bare



def test_management_handover_to_a_person_is_signed_manager_not_company():
    """Доли переданы в доверительное управление человеку — подпись «Управляющий»,
    а не «Управляющая компания» (владелец, 8 декабря 2026, «Четыре лапы»:
    «Управляющая компания Дмитрий Цыпин? Ты серьезно?»). Пост и консоль."""
    deal = {"id": "gmg3", "title": "«Тест» передан в управление Ивану Петрову",
            "type": "Передача в управление", "status": "Закрыта", "date": FRESH_DATE,
            "buyer_name": "Иван Петров", "asset": "100% долей ООО «Тест»", "ind": "Ритейл"}
    text = format_post.render(deal, {})
    assert "<b>Управляющий:</b> Иван Петров" in text and "Управляющая компания" not in text, text
    import send_drafts
    msg = send_drafts.card_message(deal, {})
    assert "Управляющий: Иван Петров" in msg and "Управляющая компания" not in msg, msg
    assert format_post.manager_label("УК «Альфа-Капитал»") == "Управляющая компания"
    assert format_post.manager_label("Иван Петрович Сидоров") == "Управляющий"

def test_post_shows_price_per_share_without_premium():
    """Цена за акцию (оферта, выкуп) — строка «Цена: 993,05 ₽ за акцию» из
    `eco.price_per_share`; премию («на 29,3% выше») пост не печатает
    (владелец, 6 ноября 2026: «не пиши, что выше»), `check_post` ее ловит."""
    import check_post
    deal = {"id": "gof1", "title": "«Тест-Покупатель» собирается купить до 100% «Тест-Сервиса»",
            "type": "M&A", "status": "Обсуждается", "date": FRESH_DATE, "ind": "ИТ и интернет",
            "buyer_name": "«Тест-Покупатель»", "seller": "Акционеры «Тест-Сервиса»",
            "asset": "акции «Тест-Сервиса»",
            "eco": {"price_per_share": "993,05 ₽ за акцию",
                    "val": "Цена предложения на 29,3% выше цены закрытия торгов."}}
    text = format_post.render(deal, {})
    assert "<b>Цена:</b> 993,05 ₽ за акцию" in text, text
    assert "29,3" not in text and "выше" not in text, text
    assert "<b>Продавец:</b> Акционеры «Тест-Сервиса»" in text, text
    lines = text.splitlines()
    assert lines.index("<b>Цена:</b> 993,05 ₽ за акцию") < next(i for i, l in enumerate(lines) if "Статус" in l)
    # Премия, вписанная в само поле, строку не дает вовсе.
    with_premium = dict(deal, eco={"price_per_share": "993,05 ₽ за акцию, на 29,3% выше рынка"})
    assert "<b>Цена:</b>" not in format_post.render(with_premium, {})
    assert format_post.price_per_share_line({"eco": {}}) is None
    assert any("премия" in p for p in check_post.check("<b>Цена:</b> 993 ₽ за акцию, на 29% выше"))


def test_joint_post_goes_out_once_for_all_its_cards(monkeypatch, tmp_path):
    """Пять карточек указа № 738 — на сайт по отдельности, в канал один общий
    пост (владелец, 16 октября 2026). Общий пост (`post_override` +
    `post_covers` у одной карточки) показывается в консоли своим текстом,
    уходит без кнопки и строки на одну карточку, ждет, пока на сайте будут
    ВСЕ его карточки, и не переписывается правкой одной из них; остальные
    карточки (`no_post`) поста не получают."""
    joint = ("<b>Пять компаний переданы во временное управление</b>\n\n"
             "<b>Временный управляющий:</b> «Центр Капитал»\n<b>Статус:</b> указ подписан")
    lead = {"id": "gJ1", "title": "Активы «А» переданы во временное управление", "type": "Временное управление",
            "status": "Закрыта", "date": FRESH_DATE, "asset": "активы «А»", "accepted": "2026-10-16",
            "reviewed": "2026-10-16", "post_override": joint, "post_covers": ["gJ1", "gJ2"]}
    other = {"id": "gJ2", "title": "Активы «Б» переданы во временное управление", "type": "Временное управление",
             "status": "Закрыта", "date": FRESH_DATE, "asset": "активы «Б»", "accepted": "2026-10-16",
             "reviewed": "2026-10-16", "no_post": True}
    import send_drafts
    preview = send_drafts.post_message_text(lead, {})
    assert "ОБЩИЙ пост на 2 карточек" in preview and "Пять компаний переданы" in preview, preview
    assert "Кнопки под постом" not in preview, preview
    assert send_drafts.draft_post_text(lead, {}) == joint
    assert format_post.render_buttons(lead) is None

    real_data = json.loads(Path(send_telegram.DATA).read_text(encoding="utf-8"))
    real_data.update(deals=[lead], companies={}, telegram_posts={}, telegram_post_state={})
    tmp_data = tmp_path / "deals_promoted.json"
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    monkeypatch.setattr(send_telegram, "DATA", str(tmp_data))
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {})
    monkeypatch.setattr(send_telegram, "fns_client_or_none", lambda: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-100123")
    fake = _FakeClient([{"ok": True, "result": {"message_id": 501}}])
    monkeypatch.setattr(send_telegram, "_client", lambda: fake)
    # Вторая карточка еще в очереди — общий пост ждет.
    send_telegram.main(write=True, ignore_pace=True)
    assert not fake.calls, "общий пост ушел раньше, чем на сайт вышли все его карточки"

    real_data.update(deals=[lead, other])
    tmp_data.write_text(json.dumps(real_data), encoding="utf-8")
    send_telegram.main(write=True, ignore_pace=True)
    assert len(fake.calls) == 1, fake.calls
    url, payload = fake.calls[0]
    assert "sendMessage" in url and payload["text"] == joint, payload["text"]
    assert "reply_markup" not in payload
    written = json.loads(tmp_data.read_text(encoding="utf-8"))
    assert written["telegram_posts"] == {"gJ1": 501, "gJ2": None}, written["telegram_posts"]

    # Новый факт о главной карточке не переписывает общий пост постом про одну компанию.
    monkeypatch.setattr(send_telegram, "load_today_updates", lambda: {"gJ1": ["появилась сумма"]})
    send_telegram.main(write=True, ignore_pace=True)
    assert len(fake.calls) == 1, "общий пост правится из полей одной карточки"


def test_post_subject_names_the_company_then_says_what_it_is():
    """19 октября 2026, VEON/Perfectum (`g28941fd8`): пост печатал «Предмет: У
    Perfectum 115 МГц спектра…» — имени впереди нет, что за компания —
    непонятно. Строка «Предмет» — имя, затем описание профиля, затем деталь
    сделки; имя опускается, только если деталь с него начинается."""
    deal = {"id": "x", "title": "VEON покупает 100% мобильного оператора Perfectum в Узбекистане",
            "status": "Подписана", "date": "2026-10-19", "target": "t1",
            "eco": {"target_fin": "У Perfectum 115 МГц спектра: диапазоны 850 и 3800 МГц."}}
    companies = {"t1": {"name": "Perfectum",
                        "desc": "Узбекский мобильный оператор, работает с 1995 года."}}
    line = [l for l in format_post.render(deal, companies).split("\n") if "Предмет" in l][0]
    # С 12 ноября 2026 (владелец, ВТС) описание профиля в «Предмет» не идет.
    assert "мобильный оператор" not in line, line


def test_post_subject_is_entity_and_share_without_profile_description():
    """Владелец, 12 ноября 2026: предмет — правильное название общества и доля,
    без описания. «Город Лефортово» (gf30ca8c1) печатался ««Город Лефортово» —
    торгово-развлекательный центр… 100% доли в ООО «Город Лефортово»»."""
    deal = {"id": "x", "title": "Сбербанк выставил на торги ТРЦ «Город Лефортово» в Москве",
            "status": "Обсуждается", "date": "2026-11-12", "target": "t1", "type": "M&A",
            "asset": "ООО «Город Лефортово»", "eco": {"share": "100% доли в ООО «Город Лефортово»"}}
    companies = {"t1": {"name": "«Город Лефортово»",
                        "desc": "«Город Лефортово» — торгово-развлекательный центр на востоке Москвы."}}
    line = [l for l in format_post.render(deal, companies).split("\n") if "Предмет" in l][0]
    assert line == "<b>Предмет:</b> 100% доли в ООО «Город Лефортово»", line



def test_post_subject_share_then_name_is_not_repeated():
    """g707211ba, 26 ноября 2026: «Предмет: LUKOIL International GmbH — 100% LUKOIL
    International GmbH.» Деталь с доли и имени предмета сама называет предмет."""
    deal = {"id": "x", "title": "Консорциум покупает зарубежные активы ЛУКОЙЛа",
            "status": "Подписана", "date": "2026-11-25", "target": "t1", "type": "M&A",
            "asset": "LUKOIL International GmbH",
            "eco": {"share": "100% LUKOIL International GmbH (LIG). LIG владеет зарубежными активами."}}
    companies = {"t1": {"name": "LUKOIL International GmbH", "desc": ""}}
    line = [l for l in format_post.render(deal, companies).split("\n") if "Предмет" in l][0]
    assert line.count("LUKOIL International GmbH") == 1, line
    assert "100%" in line, line

# --- Признаки будущих сделок (pipeline/ingest/signals.py, 19 октября 2026) ---

def _signals_fixture():
    import signals
    companies = {
        "vtb": {"name": "ВТБ", "ind": "Банки", "desc": ""},
        "rgs": {"name": "Росгосстрах", "ind": "Страхование", "desc": ""},
        "sber": {"name": "Сбербанк", "ind": "Банки", "desc": ""},
        "astra": {"name": "ПАО «Группа Астра»", "ind": "ИТ и интернет", "desc": ""},
        "lukoil": {"name": "ЛУКОЙЛ", "ind": "Нефть и газ", "desc": ""},
        "pik": {"name": "ГК ПИК", "ind": "Строительство", "desc": ""},
        "knauf": {"name": "Knauf (российский бизнес)", "ind": "Строительство", "desc": ""},
        "dom": {"name": "АО «ДОМ.РФ»", "ind": "Профессиональные услуги", "desc": ""},
    }
    keys = {"sber": ["сбербанк", "сбер"], "knauf": ["knauf"]}
    return signals, signals.Profiles(companies, keys), companies


@pytest.mark.parametrize("title,kind", [
    ("ВТБ намерен продать Росгосстрах в этом году", "sell"),
    ("«Группа Астра» ищет стратегического инвестора", "investor"),
    ("«Сбер» планирует выкупить на торгах лизинговую компанию «Вектор рейл»", "buy"),
    ("«Т Плюс» рассматривает строительство или покупку генерации на Дальнем Востоке", "buy"),
    ("ЛУКОЙЛ готовится к IPO своей дочерней компании", "ipo"),
    ("Совладелец SPLAT Global назвал 2029 год сроком для возможного IPO", "ipo"),
    ("Металлург решил выйти из непрофильных активов", "exit"),
    ("OTP Bank рассматривает возможность полного ухода из России", "exit"),
    ("Семейный бизнес экс-главы Роспотребнадзора готовят к продаже", "sell"),
    ("Холдинг не исключает привлечения стратегического партнера", "investor"),
])
def test_signal_detector_finds_stated_intentions(title, kind):
    signals, _, _ = _signals_fixture()
    hit = signals.detect(title)
    assert hit and hit[0] == kind, (title, hit and hit[0])


@pytest.mark.parametrize("title", [
    # отрицание — не признак
    "«Сбер» не планирует проводить IPO компаний экосистемы",
    "«Сбер» не видит перспектив для IPO компаний своей экосистемы",
    "Компания опровергла планы продать завод",
    # недвижимость, вещи, частные покупки — не сделка с бизнесом
    "Каждый третий житель регионов рассматривает покупку жилья в Москве",
    "В Москве выставили на продажу особняк XIX века",
    "Известные фэшн-блогеры выставят вещи из своего гардероба на большой распродаже",
    "ГК ПИК продает бизнес-парк River City",
    # чужие классы шума фильтра сделок
    "Российские авиакомпании планируют продавать билеты за цифровые рубли",
    "Акции «Магнита» подорожали после новости о планах купить «Дикси»",
    # уже случившаяся сделка — не намерение
    "ВТБ продал Росгосстрах",
    "«Сбер» купил долю в «Вектор Рейл»",
])
def test_signal_detector_ignores_non_intentions(title):
    signals, _, _ = _signals_fixture()
    assert signals.detect(title) is None, title


def test_signal_is_linked_to_the_company_profile_by_party_keys():
    """Привязка — ключами привязки сторон (link_parties): имя профиля, падеж
    («активы «Лукойла»»), псевдоним «Сбер» из match_keys; профиль российской
    части иностранной матери по голому имени матери не находится."""
    signals, profiles, _ = _signals_fixture()
    rows = signals.from_item("ВТБ намерен продать Росгосстрах в этом году", "https://iz.ru/1",
                             "2026-09-11", "Известия", profiles, set())
    assert [(r["company_id"], r["kind"], r.get("object_id")) for r in rows] == [("vtb", "sell", "rgs")]
    assert rows[0]["summary"] == "ВТБ — возможная продажа: Росгосстрах"
    assert rows[0]["source"] == ["Известия", "https://iz.ru/1"] and rows[0]["strength"] == "strong"
    rows = signals.from_item("«Сбер» планирует выкупить долю в компании", "https://a.ru/2",
                             "2026-09-11", "a.ru", profiles, set())
    assert [r["company_id"] for r in rows] == ["sber"]
    rows = signals.from_item("Американский инвестор планирует выкупить активы «Лукойла»", "https://b.ru/3",
                             "2026-09-23", "b.ru", profiles, set())
    assert [(r["company_id"], r["kind"]) for r in rows] == [("lukoil", "for_sale")]
    assert profiles.find("Knauf") is None
    # профиля нет — признака нет; госорган — не компания с будущей сделкой
    assert signals.from_item("Тайвань намерен купить ракеты", "https://c.ru/4", "2026-10-15", "c", profiles, set()) == []
    # слово вплотную перед названием в кавычках — описание, а не компания:
    # «Звезда «Барселоны»…» уходила в профиль застройщика «Звезда» (4 декабря 2026)
    star = signals.Profiles({"zv": {"name": "Звезда", "ind": "Недвижимость", "desc": ""}}, {})
    assert signals.from_item("Звезда «Барселоны» Ламин Ямаль может вывести бизнес на IPO", "https://rb.ru/6",
                             "2026-12-04", "rb.ru", star, set()) == []
    assert [r["company_id"] for r in signals.from_item("Звезда может выйти на IPO в 2027 году", "https://rb.ru/7",
                                                       "2026-12-04", "rb.ru", star, set())] == ["zv"]
    assert signals.from_item("«ДОМ.РФ» намерен продать долю в проекте", "https://c.ru/5", "2026-10-15", "c",
                             profiles, set()) == []


def test_signal_keeps_its_wording_away_from_the_source_and_aggregators():
    """Пересказ — шаблоном, не словами заголовка; агрегатор — способ узнать,
    а не источник (docs/sources_legal.md); адрес, уже ставший источником
    карточки, — сделка, а не признак."""
    signals, profiles, _ = _signals_fixture()
    title = "ВТБ намерены продать страховую компанию Росгосстрах в этом году ради капитала"
    rows = signals.from_item(title, "https://iz.ru/9", "2026-09-11", "Известия", profiles, set())
    assert rows and "намерены" not in rows[0]["summary"] and "ради капитала" not in rows[0]["summary"]
    assert signals.from_item(title, "https://mergers.ru/news/x", "2026-09-11", "m", profiles, set()) == []
    assert signals.from_item(title, "https://iz.ru/9", "2026-09-11", "m", profiles, {"https://iz.ru/9"}) == []


def test_signal_that_became_a_deal_is_dropped():
    """«Росатом планирует выкупить «Дело»» в августе, карточка закрытия — в
    октябре: признак уже стал сделкой, его покажет карточка."""
    signals, profiles, _ = _signals_fixture()
    cards = [{"id": "d1", "date": "2026-10-07", "buyer": "sber", "status": "Закрыта"}]
    rows = signals.from_item("«Сбер» планирует купить долю в банке", "https://a.ru/1", "2026-08-25", "a",
                             profiles, set(), cards)
    assert rows == []


def test_discussed_cards_become_signals_and_closed_ones_do_not():
    signals, _, companies = _signals_fixture()
    data = {"companies": companies, "deals": [
        {"id": "g1", "date": "2026-09-01", "status": "Обсуждается", "type": "M&A", "title": "ВТБ продает Росгосстрах",
         "seller_id": "vtb", "target": "rgs", "src": [["@dealsma", "https://t.me/dealsma/1"],
                                                      ["Коммерсантъ", "https://www.kommersant.ru/doc/1"]]},
        {"id": "g2", "date": "2026-09-01", "status": "Закрыта", "type": "M&A", "title": "Сбербанк купил X",
         "buyer": "sber", "src": [["РБК", "https://rbc.ru/1"]]},
        {"id": "g3", "date": "2026-09-02", "status": "Обсуждается", "type": "M&A", "title": "ГК ПИК продает участок",
         "seller_id": "pik", "asset": "участок 5 га", "src": [["РБК", "https://rbc.ru/2"]]},
        {"id": "g4", "date": "2020-01-01", "status": "Обсуждается", "type": "M&A", "title": "Старое",
         "buyer": "sber", "src": [["РБК", "https://rbc.ru/3"]]},
    ]}
    rows = signals.from_cards(data, today=date(2026, 10, 19))
    got = {(r["company_id"], r["kind"], r["deal_id"]) for r in rows}
    assert got == {("vtb", "sell", "g1"), ("rgs", "for_sale", "g1")}, got
    # источник для читателя — издание, а не агрегатор
    assert all(r["source"] == ["Коммерсантъ", "https://www.kommersant.ru/doc/1"] for r in rows)


def test_signals_file_rebuild_keeps_news_and_recomputes_cards():
    signals, _, companies = _signals_fixture()
    data = {"companies": companies, "deals": [], "match_keys": {}}
    old = [{"id": "sold", "company_id": "vtb", "date": "2026-09-11", "kind": "sell", "summary": "ВТБ — x",
            "source": ["Известия", "https://iz.ru/1"], "origin": "news"},
           {"id": "card-gone", "company_id": "vtb", "date": "2026-09-11", "kind": "sell", "summary": "ВТБ — y",
            "source": ["РБК", "https://rbc.ru/1"], "origin": "card", "deal_id": "gone"}]
    rows, added = signals.build(data, [], old, today=date(2026, 10, 19))
    assert [r["id"] for r in rows] == ["sold"] and added == []


def test_signals_measure_on_live_labels_has_no_false_signs():
    """Разметка живого потока (signal_labels.json: hold-файлы притока и
    анти-примеры): ни один заголовок, размеченный «не признак», признаком
    не становится. Полнота ниже — заголовки об иностранных компаниях без
    профиля в базе; точность важнее."""
    import signals
    labels = json.loads((ROOT / "pipeline" / "ingest" / "signal_labels.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    profiles = signals.Profiles(data["companies"], data.get("match_keys"))
    false = [t for t, want in labels.items() if not want
             and signals.from_item(t, "measure://" + t, "2026-01-01", "m", profiles, set())]
    assert not false, false
    found = [t for t, want in labels.items() if want
             and signals.from_item(t, "measure://" + t, "2026-01-01", "m", profiles, set())]
    assert len(found) >= 8, found


def test_signals_digest_picks_fresh_and_strong_only():
    sys.path.insert(0, str(ROOT / "pipeline"))
    import signals_digest
    companies = {"a": {"name": "Альфа"}, "b": {"name": "Бета"}, "c": {"name": "Гамма"}}
    today = date(2026, 10, 19)
    rows = [
        {"company_id": "a", "date": "2026-10-10", "kind": "buy", "summary": "Альфа — присматривает новые покупки",
         "source": ["РБК", "https://rbc.ru/1"]},
        {"company_id": "a", "date": "2026-10-01", "kind": "investor", "summary": "Альфа — ищет инвестора или партнера",
         "source": ["РБК", "https://rbc.ru/2"]},
        {"company_id": "b", "date": "2026-10-12", "kind": "buy", "summary": "Бета — присматривает новые покупки",
         "source": ["РБК", "https://rbc.ru/3"]},
        {"company_id": "c", "date": "2026-10-15", "kind": "sell", "summary": "Гамма — готовит продажу части бизнеса",
         "source": ["Коммерсантъ", "https://kommersant.ru/1"]},
        {"company_id": "c", "date": "2026-08-01", "kind": "buy", "summary": "Гамма — старое",
         "source": ["Коммерсантъ", "https://kommersant.ru/2"]},
    ]
    chosen = [cid for cid, _ in signals_digest.pick(rows, companies, today)]
    assert chosen == ["a", "c"], "Бета — один обычный признак; Гамма — один сильный"
    text = signals_digest.render(rows, companies, today)
    assert text.startswith("🧭 <b>Кто готовится к сделкам: 2 компании и почему</b>")
    assert "/#/companies/a" in text and "/#/companies/c" in text and "/#/companies/b" not in text
    assert "• 10 октября — присматривает новые покупки" in text and "старое" not in text
    assert signals_digest.check(text) == []
    assert signals_digest.check(text.replace("не прогноз", "прогноз")) != []
    assert signals_digest.check(text + "\nВероятность сделки 70%") != []
    assert signals_digest.render([], companies, today) == ""
    kb = signals_digest.keyboard(signals_digest.week_key(today))
    datas = [b["callback_data"] for b in kb["inline_keyboard"][0]]
    # та же форма решения, что у месячной сводки: сайт не примет ее за этап сделки
    assert datas == ["mod:digest~signals-2026-W43:post_ok", "mod:digest~signals-2026-W43:post_no"]


def test_signals_digest_draft_goes_to_the_decision_topic_and_not_to_the_channel(monkeypatch, tmp_path):
    sys.path.insert(0, str(ROOT / "pipeline"))
    import signals_digest
    import send_drafts
    import console_topics
    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["-100"])
    monkeypatch.setattr(send_drafts, "PAUSE", 0)
    monkeypatch.setattr(console_topics, "thread_id", lambda kind: {"decision": 7}.get(kind))
    monkeypatch.setattr(send_drafts, "send_one",
                        lambda client, token, chat, text, kb, thread=None, html=False: sent.append((chat, text, kb, thread, html)) or True)
    monkeypatch.setattr(signals_digest, "STATE", str(tmp_path / "state.json"))
    assert signals_digest.send_draft("<b>текст</b>", "signals-2026-W43")
    assert len(sent) == 1 and sent[0][3] == 7 and sent[0][4] is True
    assert "пробный черновик" in sent[0][1] and "Сама в канал она не уйдет" in sent[0][1]
    assert not signals_digest.send_draft("<b>текст</b>", "signals-2026-W43"), "второй раз за неделю — только с --force"


def test_resend_shows_only_that_card_again_with_fresh_clock(monkeypatch):
    """«Направь снова на проверку» (20 октября 2026, «Стаксель»): --resend
    показывает заново и карточку, и проект поста — только эту карточку, без
    сырья и чужих карточек — и запускает сутки молчания с нуля."""
    import send_drafts
    cards = [
        {"id": "g-again", "title": "Уже показана, поправлена", "date": "2026-10-19",
         "reviewed": "2026-10-19", "accepted": "2026-10-19", "second_read": "2026-10-19", "draft_sent": True,
         "post_draft_sent": True, "post_preview": "старый текст",
         "pending_since": "2026-10-19T13:25:01+00:00", "src": [["Т", "https://t.example/1"]]},
        {"id": "g-other", "title": "Чужая, еще не показана", "reviewed": "2026-10-19",
         "accepted": "2026-10-19", "src": [["Т", "https://t.example/2"]]},
    ]
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": cards})
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts",
                        lambda: [{"draft_id": "d1", "title": "Сырье", "src": [["x", "https://x.example/1"]]}])
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {"g-again": ["note"]})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: {})
    monkeypatch.setattr(send_drafts, "goes_to_channel", lambda card: True)
    plan, *_rest = send_drafts.build_plan("g-again")
    marks = [(item["id"], mark) for _t, _k, (kind, item, mark) in plan]
    assert marks == [("g-again", "draft_sent"), ("g-again", "post_draft_sent")], marks
    assert "post_preview" not in cards[0]
    assert cards[0]["pending_since"] > "2026-10-20"


def test_resend_never_drops_a_live_human_answer(monkeypatch):
    """20 октября 2026, 09:48: партнер ответил на проект поста своим текстом, а
    `--resend` в ту же минуту снял его ответ как «прежний». Живое решение по
    карточке пересылку отменяет; снимаются только кнопки поста."""
    import approve
    import send_drafts
    eaten = []
    monkeypatch.setattr(approve, "consume", lambda handle, ids: eaten.extend(ids))
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 1, "deal_id": "g1", "verdict": "post_yes", "created_at": "2026-10-20T06:28"},
        {"id": 2, "deal_id": "g1", "verdict": "approve", "edited_text": "текст партнера",
         "created_at": "2026-10-20T06:48"}], ("site", "token")))
    assert send_drafts.drop_old_decisions("g1") is False
    assert eaten == []
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 1, "deal_id": "g1", "verdict": "post_yes", "created_at": "2026-10-20T06:28"}], ("site", "token")))
    assert send_drafts.drop_old_decisions("g1") is True
    assert eaten == [1]


def test_detail_after_dash_always_starts_lowercase():
    """Владелец, 21 октября 2026: «Swordfish Security — Выступает интегратором» —
    после тире единообразно со строчной; аббревиатуры и латиница — как есть."""
    import format_post
    assert format_post._after_dash("Выступает интегратором.").startswith("выступает")
    assert format_post._after_dash("Модульная платформа.").startswith("модульная")
    assert format_post._after_dash("ВТБ владеет долей.").startswith("ВТБ")
    assert format_post._after_dash("Ozon владеет долей.").startswith("Ozon")


def test_owner_text_post_is_not_rewritten_when_the_card_grows():
    """21 октября 2026: пост Swordfish Security вышел текстом владельца, а через
    три часа «⟳ Обновлено» переписало его автотекстом после дополнения карточки."""
    import inspect
    import send_telegram
    src = inspect.getsource(send_telegram)
    assert "not format_post.is_joint_post(deal) and not deal.get('post_override')" in src


def test_acceptance_rejects_inn_excuse_not_in_the_article():
    """21 октября 2026, «Туроператор БГ» («Библио-Глобус»): приемка пропустила
    no_inn с причиной «ИНН в источнике не назван», и «Финансовый контекст»
    показал продавца вместо актива. ИНН ищется по названию, не в статье."""
    import accept_card
    card = {"id": "gx", "title": "Т", "target": "gt"}
    base = {"companies": {"gt": {"name": "Туроператор БГ"}}, "deals": []}
    bad = accept_card.check_answer({"no_inn": {"target": "ИНН ООО «Туроператор БГ» в источнике не назван."}},
                                   card, base)
    assert any("не причина" in b for b in bad), bad
    ok = accept_card.check_answer({"no_inn": {"target": "иностранная компания, ИНН нет; проверено в ЕГРЮЛ"}},
                                  card, base)
    assert not any("не причина" in b for b in ok), ok


def test_place_name_before_the_verb_is_not_a_party_even_in_latin_script():
    """«На Sotheby's в Нью-Йорке продали...» — обстоятельство места, а не сторона,
    даже когда имя площадки после предлога — латиницей, не кириллицей.

    21 октября 2026 ворота пропустили «На Sotheby's в Нью-Йорке продали первые
    издания Коперника, Галилея и Ньютона» (аукцион редких книг в Нью-Йорке, не
    M&A и не российский рынок) — seller записался «На Sotheby's в Нью-Йорке».
    Существующий NOT_A_PARTY уже исключал этот оборот для кириллицы («На
    Петербургской бирже...»), но требовал кириллицу сразу после предлога.
    Замер: 0 из 1571 настоящих buyer_name/seller начинаются с предлога, за
    которым следует латиница.
    """
    import draft
    assert draft._named("На Sotheby's в Нью-Йорке") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "На Sotheby's в Нью-Йорке продали первые издания Коперника, Галилея и Ньютона")
    assert seller is None, seller


def test_reporting_verb_preamble_is_not_a_party():
    """«X сообщил, что продал Y» — голова обрезана на глаголе сообщения, не на
    подлежащем самой сделки.

    21 октября 2026 ворота пропустили «ЦСКА сообщил, что продал все билеты на
    матч со "Спартаком"» (продажа билетов на футбольный матч, не M&A) —
    seller записался «ЦСКА сообщил, что». Замер: 0 из 1571 настоящих
    buyer_name/seller заканчиваются глаголом речи перед «что».
    """
    import draft
    assert draft._named("ЦСКА сообщил, что") is None
    assert draft._named("Компания заявила, что") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "ЦСКА сообщил, что продал все билеты на матч со «Спартаком»")
    assert seller is None, seller


def test_za_period_phrase_before_the_verb_is_not_a_party():
    """«За два месяца в Петербурге купили...» — обстоятельство времени-места,
    а не сторона.

    22 октября 2026 ворота пропустили «За два месяца в Петербурге купили
    пять автомобилей Lada Aura» (розничная статистика продаж модели, не
    сделка) — buyer_name записался «За два месяца в Петербурге». Тот же
    обстоятельственный оборот, что у «На Петербургской бирже...», с
    предлогом «За». Замер: 0 из 1702 настоящих buyer_name/seller
    начинаются с «За + слово».
    """
    import draft
    assert draft._named("За два месяца в Петербурге") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "За два месяца в Петербурге купили пять автомобилей Lada Aura")
    assert buyer is None, buyer


def test_full_preposition_list_before_the_verb_is_not_a_party():
    """Предлоги «На/В/Во/От/Для/У/С/Со/За» ловились по одному за два дня —
    22 октября 2026 нашелся пятый случай («Под»), и список расширен сразу
    до полного набора обычных русских предлогов (замер: 0 из 1702 для
    каждого из 27, см. комментарий в NOT_A_PARTY).

    «Под строительство ВСМ Москва — Петербург выкупили почти 95%
    земельных участков» — обстоятельство цели, не сторона; buyer_name
    записался «Под строительство ВСМ Москва - Петербург».
    """
    import draft
    assert draft._named("Под строительство ВСМ Москва - Петербург") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "Под строительство ВСМ Москва - Петербург выкупили почти 95% "
        "земельных участков")
    assert buyer is None, buyer
    for prep in ("По", "При", "Из", "К", "Через", "Над", "Перед", "Между",
                 "Без", "До", "После", "Про", "О", "Об"):
        assert draft._named("%s Компанией" % prep) is None, prep


def test_reporting_verb_with_what_in_the_middle_is_not_a_party():
    """«ЦСКА сообщил, что» ловился только когда обрывок заканчивается ровно
    на «что» — 22 октября 2026 нашелся вариант, где реальное подлежащее
    идет ПОСЛЕ «что»: «СМИ сообщили, что Маск инвестировал около $1 млрд
    в Skydance» разобралось buyer_name «СМИ сообщили, что Маск». Замер:
    0 из 1702 настоящих buyer_name/seller начинаются с «[Подлежащее]
    глагол речи, что».
    """
    import draft
    assert draft._named("СМИ сообщили, что Маск") is None
    buyer, asset, seller, _ = draft.guess_parties(
        "СМИ сообщили, что Маск инвестировал около $1 млрд в Skydance")
    assert buyer is None, buyer


def test_stake_entry_into_a_project_counts_as_a_deal():
    """23 октября 2026: «Структуры «Ареал» вошли в золотодобывающий проект в
    Карелии» (Коммерсантъ, 75% ООО «Аврора-Ресурс») прошло мимо фильтра:
    «вошли» во множественном числе и «проект» вместо «капитала»."""
    import classify
    assert classify.looks_like_deal("Структуры «Ареал» вошли в золотодобывающий проект в Карелии")
    assert classify.looks_like_deal("Фонд получил 25% в разработчике ПО")
    for t in ("Россия вошла в топ-10 стран по добыче", "Игрок вошел в историю клуба",
              "Глава банка вошел в состав совета директоров"):
        assert not classify.looks_like_deal(t), t


def test_ownership_phrasings_without_buy_or_sell_count_as_deals():
    """23 октября 2026, после «Ареала»: 147 заголовков базы (9%) фильтр не
    узнавал — выход из капитала, «довел долю», «акционером стал», «продан
    компании», «взяла под управление», «обратил в доход государства»,
    «500 млн руб. в» (точка сокращения рвала окно). Правила OWNERSHIP
    проверены на 2962 записях живых лент: новых ложных кандидатов не дали."""
    import classify
    for t in ("ВИМ Инвестиции вышли из капитала производителя косметики Mixit",
              "Выход Marathon Group из состава владельцев Деметра-Холдинга",
              "Ростелеком довел долю в разработчике Linux «Базальт СПО» до 25%",
              "VK увеличила пакет в Нота-РТК до контрольного",
              "Казахстанский фонд Fonte Capital сократил долю в «Самолете» с 15% до менее 5%",
              "ГК Русагро получила полный контроль над Агро-Белогорьем",
              "По данным РБК, акционером «Медскана» стал Газпромбанк (через «Строй-профит»)",
              "«Приосколье» перешло от Геннадия Бобрицкого к «Инвест-трейду» Сергея Феськова",
              "Tetra Pak передает российский бизнес местному менеджменту",
              "Сеть «Ригла» взяла под управление 62 аптеки «Столичных аптек»",
              "АО «Калашников» назначена управляющей компанией АО «ЛОМО»",
              "ТЦ «Июнь» в Красногорске продан компании «Литекс»",
              "Розничная сеть «Гулливер» выставлена на продажу",
              "Alshaya Group ищет покупателя на сеть Mothercare в России",
              "«Геотек» и «Башнефтегеофизика» объединяют нефтесервисные активы",
              "Мираторг и «Вкусно — и точка» создают СП по переработке картофеля",
              "Суд обратил в доход государства бизнес-центр Kellermann Center",
              "Банк России готовит частичную приватизацию НСПК",
              "Отель «Азимут» в Ярославле ушел на торгах его собственному оператору",
              "Группа АДВ привлекла стратегического инвестора АО «Эрлан» в медийный бизнес",
              "VEB Ventures инвестировала 500 млн руб. в B2B-платформу Deliver",
              "My.Games выставила платформу Boosty на продажу"):
        assert classify.looks_like_deal(t), t
    for t in classify.NOT_DEALS:
        assert not classify.looks_like_deal(t), t


def test_a_company_brand_cannot_be_left_without_a_profile():
    """Владелец 23 октября 2026: «каждый раз когда ты карту делаешь, надо
    идентифицировать компании». Приемка отвергала отсрочку профиля только для
    имени с ООО/АО, и «Газпром добыча Уренгой», Группа «Норебо» прошли с
    причиной «отдельный профиль не заводится». Бренд — тоже компания."""
    from pipeline.ingest import accept_card
    for t in ("«Газпром добыча Уренгой»", "Группа «Норебо»", "ГК «Самолет»", "Shell", "Prosus N.V."):
        assert accept_card.single_brand(t), t
    for t in ("Игорь Гукасян и Андрей Заславский", "Правительство Москвы", "частные инвесторы",
              "гостиница «Урал» площадью 3 тыс. кв. м", "российские активы «Онтэкс РУ»",
              "АО «Московский Центр Упаковки» (49%), Ольга Истомина (41%)"):
        assert not accept_card.single_brand(t), t


def test_other_routines_wait_with_push_only_for_fresh_human_decisions():
    """Владелец 24 октября 2026: «приоритетно всегда заканчивать с выпуском
    постов». Пока на сайте лежат непримененные решения из консоли, другие
    рутины ждут с push; заметка — не решение, а решение старше трех часов
    значит, что публикация сломалась, и ждать ее нельзя."""
    from datetime import datetime, timedelta, timezone
    import importlib.util
    spec = importlib.util.spec_from_file_location('publication_busy', 'pipeline/publication_busy.py')
    pb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pb)
    now = datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc)
    fresh = (now - timedelta(minutes=30)).isoformat()
    stale = (now - timedelta(hours=4)).isoformat()
    rows = [{'deal_id': 'a', 'verdict': 'approve', 'created_at': fresh},
            {'deal_id': 'b', 'verdict': 'note', 'created_at': fresh},
            {'deal_id': 'c', 'verdict': 'approve', 'created_at': stale}]
    assert [r['deal_id'] for r in pb.waiting(rows, now)] == ['a']
    assert pb.waiting([], now) == []
    # 13 ноября 2026: решения по выкинутой карточке и по карточке, которая уже
    # в базе, никого не держат — публикации по ним делать нечего.
    import approve
    base = {'deals': [{'id': 'in_base'}, {'id': 'wants_post'}], 'telegram_posts': {}}
    rows = [{'deal_id': 'dropped', 'verdict': 'approve'}, {'deal_id': 'dropped', 'verdict': 'post_yes'},
            {'deal_id': 'in_base', 'verdict': 'approve'}, {'deal_id': 'wants_post', 'verdict': 'post_yes'},
            {'deal_id': 'queued', 'verdict': 'post_yes'}, {'deal_id': 'raw1', 'verdict': 'take'}]
    held = pb.holding(rows, base, {'queued'}, approve.unproven)
    assert [(r['deal_id'], r['verdict']) for r in held] == [
        ('wants_post', 'post_yes'), ('queued', 'post_yes'), ('raw1', 'take')]
    # 30 декабря 2026: «Без поста» нажато, а карточка еще ждет «Публикуем» — применять нечего.
    alone = [{'deal_id': 'queued', 'verdict': 'post_no'}]
    assert pb.holding(alone, base, {'queued'}, approve.unproven) == []
    both = alone + [{'deal_id': 'queued', 'verdict': 'approve'}]
    assert pb.holding(both, base, {'queued'}, approve.unproven) == both


def test_drop_pending_removes_card_and_remembers_its_sources():
    """Явная не-сделка выкидывается рутиной без вопроса владельцу (24 октября
    2026) — как кнопка «выкинуть»: из очереди насовсем, а адрес источника
    запоминается, чтобы та же новость не вернулась под новым id."""
    from datetime import datetime, timezone
    import importlib.util
    spec = importlib.util.spec_from_file_location('drop_pending', 'pipeline/ingest/drop_pending.py')
    dp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dp)
    pending = {'cards': [{'id': 'g1', 'title': 'Майку Джордана продали', 'src': [['ТАСС', 'https://x.ru/a']]},
                         {'id': 'g2', 'title': 'Сделка', 'src': []}]}
    state = {}
    dp.drop(pending, state, ['g1'], 'не сделка', datetime(2026, 10, 24, tzinfo=timezone.utc))
    assert [c['id'] for c in pending['cards']] == ['g2']
    assert state['discarded_urls']['https://x.ru/a']['by'] == 'routine'
    import pytest
    with pytest.raises(AssertionError):
        dp.drop(pending, state, ['g404'], 'не сделка', datetime(2026, 10, 24, tzinfo=timezone.utc))


def test_drop_pending_remembers_the_title_so_a_reprint_does_not_regate(tmp_path):
    """16 ноября 2026: источник переиздал ту же личную историю под новым
    адресом, и `promote.py` пустил ее заново — discarded_urls (по адресу) не
    сработал, а raw_titles (по заголовку, тот же ключ, что у
    raw_screen.py --drop) не писался вовсе. Теперь drop_pending.py пишет
    raw_titles сразу, как и источник-переиздание под другим заголовком
    (from_raw.title отличается от собранного card['title'])."""
    from datetime import datetime, timezone
    import importlib.util
    spec = importlib.util.spec_from_file_location('drop_pending', 'pipeline/ingest/drop_pending.py')
    dp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dp)
    import promote
    pending = {'cards': [{'id': 'g1', 'title': 'Чистовой заголовок карточки',
                          'from_raw': {'title': 'Обрывок исходного заголовка источника'}, 'src': []}]}
    state = {}
    dp.drop(pending, state, ['g1'], 'не сделка', datetime(2026, 11, 16, tzinfo=timezone.utc))
    assert state['raw_titles'][promote.raw_key('Чистовой заголовок карточки')] == 'drop'
    assert state['raw_titles'][promote.raw_key('Обрывок исходного заголовка источника')] == 'drop'


def test_accepted_cards_not_yet_shown_in_the_console_are_counted_and_named(tmp_path):
    """27 октября 2026: 13 принятых карточек (в том числе 5Yes!) трое суток
    не показывались в консоли, и отчет публикации их не считал ни в одной
    группе. Теперь у состояния есть имя и строка в отчете."""
    import ops_status
    pend = tmp_path / "pending.json"
    pend.write_text(json.dumps({"cards": [
        {"id": "a", "reviewed": "d", "accepted": "d"},                      # готова, не показана
        {"id": "b", "reviewed": "d", "accepted": "d", "draft_sent": True},  # показана — скоро выйдет
        {"id": "c", "reviewed": "d"},                                       # не принята
        {"id": "d", "reviewed": "d", "accepted": "d", "held": True},
    ]}), encoding="utf-8")
    assert ops_status.unsent_count(str(pend)) == 1
    args = argparse.Namespace(routine="публикация", broken="", posted=0, edited=0, applied=0,
                              soon=0, held=0, unread=0, nothing=True, pending=str(pend))
    args.inbox = str(tmp_path / "no-inbox")
    text, kb = ops_status.build(args)
    # Не очередь, а сбой (владелец 27 октября: «не должно быть готовых карточек,
    # которые нам не показывают»): строка-тревога, без кнопки.
    assert "⛔ Сбой: 1 карточка готова, но не показана вам" in text, text
    assert not any(b["callback_data"] == "show:unsent" for row in kb["inline_keyboard"] for b in row)


def test_silence_clock_starts_when_the_card_is_first_shown():
    """Сутки молчания — от показа в консоли, не от приемки: иначе карточка,
    застрявшая до консоли на трое суток, вышла бы молчанием через час."""
    import send_drafts
    from datetime import datetime, timezone
    now = datetime(2026, 10, 27, 9, 0, tzinfo=timezone.utc)
    card = {"id": "x", "pending_since": "2026-10-24T07:00:00+00:00"}
    send_drafts.mark_sent(card, "draft_sent", now)
    assert card["draft_sent"] is True and card["pending_since"] == "2026-10-27T09:00:00+00:00"
    send_drafts.mark_sent(card, "post_draft_sent", now.replace(hour=10))
    assert card["pending_since"] == "2026-10-27T09:00:00+00:00"  # второе сообщение часы не сдвигает


def test_ship_decisions_reads_failed_test_ids_from_the_pytest_tail():
    """29 октября 2026: два теста падали только в полном прогоне (сеть, порядок) и
    каждый раз останавливали выпуск решений владельца на час. ship_decisions
    повторяет только упавшие; настоящая поломка красная и во второй раз."""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('ship_decisions', pathlib.Path('pipeline/publish/ship_decisions.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    tail = ("FAILED test_kompas.py::test_feedback_is_stored_and_a_down_vote_reaches_the_console - AssertionError: x\n"
            "FAILED test_ui.py::test_assistant_button_opens_a_sheet_from_any_page\n"
            "2 failed, 1711 passed, 36 skipped in 1022.49s")
    assert mod.failed_nodeids(tail) == ["test_kompas.py::test_feedback_is_stored_and_a_down_vote_reaches_the_console",
                                        "test_ui.py::test_assistant_button_opens_a_sheet_from_any_page"]
    assert mod.failed_nodeids("1711 passed") == []


def test_ship_decisions_notices_a_lost_deal_or_post_before_push():
    """Владелец, 28 октября 2026: «пост больше двух часов назад одобрил» — цепочка
    «решение → база → push → пост» теперь одна команда (ship_decisions.py); перед
    push она сверяет базу с origin/main и не пушит, если что-то пропало."""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('ship_decisions', pathlib.Path('pipeline/publish/ship_decisions.py'))
    sd = importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
    old = {'deals': [{'id': 'g1'}, {'id': 'g2'}], 'companies': {'c1': {}}, 'match_keys': {'k': 'g1'}, 'telegram_posts': {'g1': {}}}
    assert sd.base_lost(old, dict(old, deals=[{'id': 'g1'}, {'id': 'g2'}, {'id': 'g3'}])) == []
    assert sd.base_lost(old, dict(old, deals=[{'id': 'g1'}])) == ['сделок: g2']
    assert sd.base_lost(old, dict(old, telegram_posts={})) == ['telegram_posts: 1']
    assert sd.base_lost(old, dict(old, companies={})) == ['профилей компаний: c1']


def test_same_news_in_other_words_is_not_shown_twice():
    """Владелец, 28 октября 2026: по «Аккую» он уже нажал «это сделка», а назавтра
    та же новость с другим источником и заголовком пришла снова как сомнительная.
    Сырье сравнивается по смыслу: основы слов и имена в кавычках."""
    import promote
    a = 'Путин заявил о готовности турецких компаний выкупить долю в АЭС «Аккую»'
    assert promote.raw_same_news('Путин: турецкие компании готовы выкупить часть пакета в проекте АЭС «Аккую»', [a]) == a
    assert promote.raw_same_news('Путин: РФ приветствует желание компаний Турции выкупить доли в АЭС «Аккую»', [a]) == a
    assert promote.raw_same_news('АЛРОСА продает почти половину акций ГМК «Тимир» на торгах',
                                 ['«Алроса» выставила на аукцион 49% акций ГМК «Тимир»'])
    # разные новости одного продавца — не дубль
    assert promote.raw_same_news('ВТБ продал московский отель Holiday Inn в Сокольниках',
                                 ['ВТБ продал отель Hyatt Regency Moscow Petrovsky Park']) is None
    assert promote.raw_same_news('Мосбиржа проводит дискретный аукцион по акциям группы ЛСР',
                                 ['Группа ЛСР выкупит свои акции по 675 рублей']) is None
    # 30 октября 2026: «Газпрома» и «Газпромбанк-инвест» — разные имена; особняк
    # на Фурштатской не дубль торгового центра «Город Косино» (обрезка до 6 букв)
    assert promote.raw_same_news('Особняк на Фурштатской, который связывали с главой «Газпрома», продан на торгах',
                                 ['«Газпромбанк-инвест» продал торговый центр «Город Косино»']) is None
    assert promote._same_name('газпром', 'газпрома') and not promote._same_name('газпрома', 'газпромбанкинвест')
    # то же имя «Газпром», но общие слова — только имя и «торги»: разные сделки
    assert promote.raw_same_news('Особняк на Фурштатской, который связывали с главой «Газпрома», продан на торгах',
                                 ['«Газпром» выставил на торги гостиницу «Урал» в Новом Уренгое']) is None


def test_dropping_a_card_born_from_the_owners_click_tells_him_why():
    """«Аккую» (28 октября 2026): карточку из решения «в работу» слили с существующей,
    владелец узнал об этом только спросив. Теперь выкидывание такой карточки —
    ответ в консоль: слияние, если в причине назван id карточки, иначе причина."""
    import drop_pending
    card = {'id': 'g1', 'title': 'Т', 'from_raw': {'draft_id': 'd1', 'title': 'Путин о турецких компаниях и «Аккую»'}}
    t = drop_pending.closure_text(card, 'дубль сюжета, слит в g2f22b1dc')
    assert 'применено' in t and '#/deal/g2f22b1dc' in t and 'отдельной карточки и поста не будет' in t
    t2 = drop_pending.closure_text(card, 'не сделка: статистика продаж')
    assert 'пришлось снять' in t2 and 'статистика продаж' in t2
    assert drop_pending.closure_text({'id': 'g2', 'title': 'Т'}, 'дубль g2f22b1dc') is None


def test_two_duplicates_dropped_together_each_point_to_its_own_card():
    """6 ноября 2026: одной командой сняли два дубля с общей причиной, и обе
    новости владельцу отослали к первому номеру в тексте — к самой выкинутой
    gf18c700f, а «Циан» к карточке про КИТ. Каждая выкинутая — к своей цели;
    карточка из очереди — ссылкой на предпросмотр, а не на несуществующую
    страницу сделки."""
    import drop_pending
    reason = ('дубль: gf18c700f — та же сделка, что g1eda1117 (Денисенков/КИТ), без новых фактов; '
              'gc3faa809 — та же сделка, что g9b4c2e71 (Т-Технологии/Циан)')
    ids = ['gf18c700f', 'gc3faa809']
    assert drop_pending.merge_target('gf18c700f', reason, ids) == 'g1eda1117'
    assert drop_pending.merge_target('gc3faa809', reason, ids) == 'g9b4c2e71'
    raw = {'draft_id': 'd1', 'title': 'Т-Банк покупает Циан'}
    t = drop_pending.closure_text({'id': 'gc3faa809', 'from_raw': raw}, reason, ids,
                                  base_ids={'g1eda1117'}, pending_ids={'g9b4c2e71'})
    assert '#/preview/g9b4c2e71' in t and 'gf18c700f' not in t.split('применено')[1].split('Т-Технологии')[0]
    # Две возможные цели без указания, какая чья — без ссылки, с причиной.
    assert drop_pending.merge_target('gx0000001', 'дубль g1eda1117 и g9b4c2e71', ['gx0000001']) is None
    # Цели нет ни в базе, ни в очереди — не ссылаемся в пустоту.
    t2 = drop_pending.closure_text({'id': 'gc3faa809', 'from_raw': raw}, reason, ids,
                                   base_ids=set(), pending_ids=set())
    assert 'пришлось снять' in t2


def test_merge_message_says_added_only_when_the_news_reached_the_card():
    """6 ноября 2026, BIRCH/Swordfish: владельцу ответили «новое из новости
    добавлено в ту карточку», а в карточке не было ни поста BIRCH, ни BIRCH
    консультантом. «Добавлено» — только если источник выкинутой есть в той
    карточке; иначе ответ говорит, что не добавлено и почему."""
    import drop_pending
    card = {'id': 'g73f77d93', 'from_raw': {'draft_id': 'd1', 'title': 'BIRCH консультировала ВИМ'},
            'src': [['BIRCH', 'https://t.me/BIRCHLEGAL/2343']]}
    reason = 'дубль: та же сделка, что уже в базе (gf6c084b9), без единого нового факта'
    bare = {'gf6c084b9': {'id': 'gf6c084b9', 'src': [['Ведомости', 'https://www.vedomosti.ru/x']]}}
    t = drop_pending.closure_text(card, reason, ['g73f77d93'], {'gf6c084b9'}, set(), bare)
    assert 'не добавлена' in t and 'без единого нового факта' in t and 'добавлено в ту карточку' not in t
    fed = {'gf6c084b9': {'id': 'gf6c084b9', 'src': bare['gf6c084b9']['src'] + card['src']}}
    t2 = drop_pending.closure_text(card, reason, ['g73f77d93'], {'gf6c084b9'}, set(), fed)
    assert 'добавлено в ту карточку' in t2


def test_draft_reads_became_co_owner_as_a_purchase():
    """«Коммерсантъ» о Baggins Coffee (28 октября 2026): «Фонд «Бумеранг Капитал»
    стал совладельцем Baggins Coffee» — разбор не видел ни сторон, ни предмета,
    и сделка ждала нажатия владельца в «сомнительных», пока конкурент выпустил
    пост. Подлежащее — покупатель, хвост — предмет; «у Y сменился владелец» —
    предмет без сторон."""
    import draft
    buyer, asset, seller, _ = draft.guess_parties('Фонд «Бумеранг Капитал» стал совладельцем Baggins Coffee')
    assert asset == 'Baggins Coffee' and buyer and 'Бумеранг' in buyer and seller is None
    buyer, asset, _s, _ = draft.guess_parties('«Бумеранг Капитал» и сооснователь «Цех 85» стали совладельцами Baggins Coffee')
    assert asset == 'Baggins Coffee' and buyer
    _b, asset, _s, _ = draft.guess_parties('У сети кофеен Baggins Coffee сменился владелец')
    assert asset and 'Baggins Coffee' in asset
    # отрицание — не сделка
    assert draft.guess_parties('Фонд не стал совладельцем Baggins Coffee')[1] is None


def test_acceptance_refuses_a_title_copied_from_the_source():
    """Владелец, 28 октября 2026 (Baggins Coffee): «как так вышло, что название
    дословно списано с коммерсанта?» Заголовок карточки сверяется с заголовком
    сырья и заголовками источников: дословно или те же слова в другом порядке —
    отказ; своя конструкция фразы — проходит."""
    import accept_card
    src = [["Коммерсантъ", "https://www.kommersant.ru/doc/1"]]
    recs = [{"url": "https://www.kommersant.ru/doc/1", "title": "Фонд «Бумеранг Капитал» стал совладельцем Baggins Coffee", "summary": ""}]
    codes = lambda t, raw=None: [c for c, _ in accept_card.findings(
        {"id": "gs1", "title": t, "src": src, **({"from_raw": {"draft_id": "d1", "title": raw}} if raw else {})},
        {"companies": {}}, source_records=recs)]
    assert "title_copied" in codes("Фонд «Бумеранг Капитал» стал совладельцем Baggins Coffee")
    assert "title_copied" in codes("Совладельцем Baggins Coffee стал фонд «Бумеранг Капитал»")
    assert "title_copied" in codes("РЖД выставили на торги 25% плюс 1 акцию «ПНК»", raw="РЖД выставили на торги 25% плюс 1 акцию ПНК")
    assert "title_copied" not in codes("Фонд «Бумеранг Капитал» и сооснователь «Цех 85» Антон Петров выкупили сеть кофеен Baggins Coffee")


def test_card_waiting_for_second_reading_is_a_queue_not_a_failure(tmp_path, monkeypatch):
    """28 октября 2026: ЛСР (g0f479af0) принята, второго чтения не прошла —
    отчет назвал ее «⛔ Сбой», а владелец спросил, как ее посмотреть. Такая
    карточка ждет приток, считается в «ждут прочтения»; настоящий сбой
    называется по имени и со ссылкой."""
    # придержанные посты живой базы к этому тесту не относятся (17 ноября 2026: один
    # придержанный пост в базе ронял тест и красил main)
    import ops_status as _ops
    monkeypatch.setattr(_ops, 'held_posts_count', lambda *a, **k: 0)
    import ops_status
    # held_posts_count() без пути читает настоящий deals_promoted.json — тест
    # карточек pending.json не связан с живыми придержанными постами базы.
    monkeypatch.setattr(ops_status, "held_posts_count", lambda path=None: 0)
    pend = tmp_path / "pending.json"
    pend.write_text(json.dumps({"cards": [
        {"id": "g2nd", "title": "ЛСР выкупит акции", "reviewed": "2026-10-28", "accepted": "2026-10-28"},
        {"id": "gbad", "title": "Готова, не показана", "reviewed": "2026-10-28",
         "accepted": "2026-10-28", "second_read": "2026-10-28"},
    ]}), encoding="utf-8")
    assert ops_status.queue_counts(str(pend)) == (0, 0, 1)
    assert ops_status.unsent_cards(str(pend)) == [("gbad", "Готова, не показана")]
    args = argparse.Namespace(routine="публикация", broken="", posted=0, edited=0, applied=0,
                              soon=0, held=0, unread=0, nothing=True, pending=str(pend))
    args.inbox = str(tmp_path / "no-inbox")
    text, _kb = ops_status.build(args)
    assert "⛔ Сбой: 1 карточка" in text and "#/preview/gbad" in text and "Готова, не показана" in text, text
    assert "прочтения" not in text, text   # очередь притока владельцу не выносится (10 ноября 2026)
    assert "1 проект карточки" in ops_status.render_publish(nothing=True, soon=1)


def test_stale_raw_decision_without_a_draft_is_remembered_and_consumed(tmp_path, monkeypatch, capsys):
    """28 октября 2026: 40 нажатий по сырью с 22 сентября висели у сайта
    непримененными — их черновики давно уехали из hold, и консоль считала их
    нерешенными при каждом /start. Старше недели — запоминается по id и
    подтверждается сайту; свежее — по-прежнему ждет рутину с черновиком."""
    import approve
    from datetime import datetime, timezone
    now = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)
    old = {"id": 1, "deal_id": "d_old", "verdict": "drop", "created_at": "2026-09-22T10:00:00+00:00"}
    new = {"id": 2, "deal_id": "d_new", "verdict": "take", "created_at": "2026-10-28T10:00:00+00:00"}
    assert approve._older_than(old, now, approve.ORPHAN_MAX_DAYS)
    assert not approve._older_than(new, now, approve.ORPHAN_MAX_DAYS)
    assert not approve._older_than({"created_at": None}, now, 7)


def test_draft_id_is_stable_across_processes_and_a_decision_by_an_old_id_finds_the_news(tmp_path):
    """28 октября 2026: номер сырья считался через hash() и менялся в каждом
    процессе — 10 решений за день (в том числе два «это сделка») сослались на
    номера, которых час спустя не было ни в одном hold. Теперь номер — sha1
    адреса, а решение по старому номеру переходит на новость с тем же
    заголовком (send_drafts помнит «номер -> заголовок»)."""
    import os, subprocess, sys as _sys
    import draft, approve
    item = {"url": "https://ria.ru/20261028/putin-2127559449.html", "title": "Путин: турецкие компании готовы выкупить часть пакета в проекте АЭС «Аккую»"}
    code = ("import sys; sys.path.insert(0, %r); import draft; print(draft.draft_id_for(%r))"
            % (str(ROOT / "pipeline" / "ingest"), item))
    other = subprocess.run([_sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    assert draft.draft_id_for(item) == other and re.fullmatch(r"d\d{8}", other), other
    assert draft.draft_id_for({"title": "без адреса"}) == draft.draft_id_for({"title": "без адреса"})

    new = {"draft_id": "d00000002", "title": item["title"]}
    decisions = [{"id": 1, "deal_id": "d00000001", "verdict": "take", "created_at": "2026-10-28T16:05:00+00:00"}]
    assert approve.plan_raw([new], decisions) == ([], [])
    take, drop = approve.plan_raw([new], decisions, sent_titles={"d00000001": item["title"]})
    assert take == [new] and drop == []
    assert approve._old_ids_for(new, {"d00000001": item["title"], "d9": "другая новость"}) == ["d00000001"]


def test_post_in_both_channels_carries_no_link_to_its_pair():
    """Кнопка «Этот же пост в …» между каналами жила один день (28 октября
    2026) и снята владельцем 29 октября: «выглядит плохо». Пост в оба канала
    выходит с одинаковой клавиатурой, первый пост после второго не правится,
    в предпросмотре про пару ничего не сказано."""
    import channels, send_telegram, send_drafts
    assert not hasattr(channels, 'with_crosslink') and not hasattr(channels, 'CROSSLINK_BUTTON')
    base = {'inline_keyboard': [[{'text': 'Открыть карточку сделки', 'url': 'https://x/#/deal/g1'}]]}
    addr = {channels.MAIN: '-1001111', channels.REALTY: '-1002222'}
    calls = []

    class Client:
        def post(self, url, json=None):
            calls.append((url.rsplit('/', 1)[-1], json))

            class R:
                text = ''

                def json(self_inner):
                    return {'ok': True, 'result': {'message_id': 100 + len(calls)}}
            return R()

    mids, err = send_telegram.post_to_channels(Client(), 't', addr, (channels.MAIN, channels.REALTY),
                                               'текст', base)
    assert err is None and mids == {channels.MAIN: 101, channels.REALTY: 102}
    assert [m for m, _ in calls] == ['sendMessage', 'sendMessage']
    for _, payload in calls:
        assert payload['reply_markup'] == base and 'Этот же пост' not in str(payload)

    big = {'id': 'g1', 'title': 'Сделка', 'ind': 'Недвижимость', 'sum': '2 млрд ₽', 'status': 'Закрыта'}
    assert channels.channels_for(big) == (channels.MAIN, channels.REALTY)
    preview = send_drafts.post_message_text(big, {}, rendered='текст')
    assert 'В ОБА КАНАЛА' in preview and 'Этот же пост' not in preview, preview


def test_send_lock_lets_only_one_publication_send(tmp_path):
    """29 октября 2026: два прогона публикации шли одновременно, посты в канал
    недвижимости вышли по два раза. Второй процесс замок не получает."""
    import subprocess, sys as _s
    sys.path.insert(0, str(ROOT / 'pipeline' / 'publish'))
    import send_telegram as st
    lock = str(tmp_path / 'send.lock')
    code = ("import sys,time; sys.path.insert(0,%r); import send_telegram as st; "
            "print(st.take_send_lock(%r), flush=True); time.sleep(3)") % (str(ROOT / 'pipeline' / 'publish'), lock)
    p = subprocess.Popen([_s.executable, '-c', code], stdout=subprocess.PIPE, text=True, cwd=str(ROOT))
    assert p.stdout.readline().strip() == 'True'
    assert st.take_send_lock(lock) is False
    p.wait()
    assert st.take_send_lock(lock) is True
    data = tmp_path / 'd.json'
    data.write_text('{"telegram_posts": {"a": 5, "b": null}, "telegram_posts_realty": {"c": 7}}', encoding='utf-8')
    assert st.already_posted_on_disk('a', str(data)) and st.already_posted_on_disk('c', str(data))
    assert not st.already_posted_on_disk('b', str(data))


def _gate_on_real_base(draft):
    """Ворота против настоящей базы: (id, причина, отказ ли)."""
    import promote, match as m
    d = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    idx = m.index_base(d["deals"], d.get("companies"), d.get("match_keys"))
    found, why = m.match({"title": draft["title"], "date": draft["date"], "buyer": draft.get("buyer_name"),
                          "asset": draft.get("asset"), "seller": draft.get("seller")}, idx)
    if found:
        return found, why, m.is_strong(why)
    near = promote.near_duplicate(draft, idx, promote.stem_frequency(idx))
    return (near[0], near[1], False) if near else (None, None, False)


def test_known_deal_is_found_across_the_whole_base_at_any_age():
    """31 октября 2026: «Росатом купил в Мали компанию для проекта Бугула»
    прошел ворота новой карточкой, хотя с 2024 года в базе есть «Росатом
    развивает литиевый проект в Мали (Бугула)». Все правила были ограничены
    7–90 днями или двумя годами. Владелец: «естественно, нужно смотреть по всей
    базе». Этап известной сделки любой давности находится — на проверку."""
    cases = [
        ({"title": "«Росатом» купил в Мали компанию для проекта на месторождении лития Бугула",
          "date": "2026-10-30", "asset": "в Мали компанию для проекта на месторождении лития Бугула"}, "rosatom-mali"),
        ({"title": "Qiwi закрыла покупку рекламного агентства RealWeb", "date": "2027-03-01",
          "buyer_name": "Qiwi", "asset": "RealWeb"}, {"gecc48c49", "g0a6f7569"}),
        ({"title": "Danone окончательно вышла из российского бизнеса, продав его «Вамин Р»", "date": "2027-01-10",
          "buyer_name": "Вамин Р", "seller": "Danone"}, {"g96da922c", "ga4d82b1c"}),
    ]
    for draft, expect in cases:
        found, why, _strong = _gate_on_real_base(draft)
        ok = found in expect if isinstance(expect, set) else found == expect
        assert ok, (draft["title"], found, why)


def test_new_deal_of_a_frequent_player_is_not_rejected_as_existing():
    """Обратная сторона: новая сделка частого игрока не отклоняется как уже
    существующая. «Газпром выставил на торги базу отдыха» склеивался с
    «…гостиницу „Урал“» по словам «выставил» и «торги» — и терялся. Теперь
    такие совпадения либо не находятся, либо идут на чтение, но не в отказ."""
    drafts = [
        {"title": "«Газпром» выставил на торги базу отдыха в Тверской области", "date": "2026-11-01",
         "seller": "Газпром", "asset": "база отдыха"},
        {"title": "Банк «Траст» продал птицефабрику в Курской области", "date": "2026-11-01",
         "seller": "Траст", "asset": "птицефабрика"},
        {"title": "ВТБ продал гостиницу в Сочи", "date": "2026-11-01", "seller": "ВТБ", "asset": "гостиница в Сочи"},
        {"title": "ГК «Медси» приобрела сеть клиник «Здоровье» в Казани", "date": "2026-11-01",
         "buyer_name": "Медси", "asset": "Здоровье"},
        {"title": "IPO ПАО «Новый ритейлер» на Московской бирже", "date": "2026-11-01", "asset": "Новый ритейлер"},
    ]
    for draft in drafts:
        found, why, strong = _gate_on_real_base(draft)
        assert not strong, (draft["title"], found, why)


def test_triage_sends_a_weak_match_through_the_gate_not_into_enrich():
    """Слабое совпадение в фильтре уводило новость в «дополнить», где enrich
    отбрасывал ее как слабую, — новая сделка не доходила никуда."""
    import match as m
    assert m.is_strong("тот же адрес источника") and m.is_strong("совпали покупатель и предмет открытой сделки; новая стадия")
    assert not m.is_strong("общие слова заголовка: 3")
    assert not m.is_strong("общее название в кавычках и общие слова: 1")
    src = (ROOT / "pipeline" / "ingest" / "triage.py").read_text(encoding="utf-8")
    assert "if deal_id and not matcher.is_strong(why):" in src


def test_discard_drops_fix_files_only_about_that_card(tmp_path):
    """Бэклог A25: «выкинуть» снимает файлы правок выкинутой карточки, но не
    трогает файл партии, где есть записи про другие карточки."""
    import os
    import fix_files
    (tmp_path / '__init__.py').write_text('')
    (tmp_path / 'written_g0000aaaa_2026_10_31.py').write_text(
        "FIXES = [{'id': 'g0000aaaa', 'field': 'sum', 'old': None, 'new': '1 млрд ₽'},\n"
        " {'id': 'g0000aaaa', 'field': 'status', 'old': None, 'new': 'Закрыта'}]\n",
        encoding='utf-8')
    (tmp_path / 'batch_2026_10_31.py').write_text(
        "FIXES = [{'id': 'g0000aaaa', 'field': 'sum', 'old': None, 'new': '1 млрд ₽'},\n"
        " {'id': 'g0000bbbb', 'field': 'sum', 'old': None, 'new': '2 млрд ₽'}]\n",
        encoding='utf-8')
    dry = fix_files.drop_fixes_for('g0000aaaa', folder=str(tmp_path), write=False)
    assert sorted(os.path.basename(p) for p in dry) == ['batch_2026_10_31.py', 'written_g0000aaaa_2026_10_31.py']
    assert (tmp_path / 'written_g0000aaaa_2026_10_31.py').exists(), 'сухой прогон не удаляет'
    assert "g0000aaaa" in (tmp_path / 'batch_2026_10_31.py').read_text(encoding='utf-8'), 'сухой прогон не пишет'
    fix_files.drop_fixes_for('g0000aaaa', folder=str(tmp_path))
    assert not (tmp_path / 'written_g0000aaaa_2026_10_31.py').exists()
    # С 14 декабря 2026 смешанный файл партии остается, но без записей выкинутой карточки:
    # запись без карточки роняет test_review_table_is_applied_and_not_pending (IXcellerate).
    ns = {}
    exec((tmp_path / 'batch_2026_10_31.py').read_text(encoding='utf-8'), ns)
    assert [f['id'] for f in ns['FIXES']] == ['g0000bbbb']
    assert fix_files.drop_fixes_for('g0000zzzz', folder=str(tmp_path)) == []


def test_discard_cuts_records_given_through_variables_and_helpers(tmp_path):
    """14 декабря 2026: IXcellerate (g9ee462fd) выкинута, а ее записи в смешанном файле
    партии остались — они были заданы через помощник `src('g9ee462fd', ...)` и через
    переменную, и текстовый поиск их не видел; main был красным час. Запись ищется по
    вычисленному значению, остальные записи файла не меняются."""
    import fix_files
    (tmp_path / '__init__.py').write_text('')
    (tmp_path / 'zzz0_intake_2026_12_12_four_cards.py').write_text(
        "_IX = 'g0000aaaa'\n"
        "Q = 'цитата'\n"
        "def src(i, name, url, quote, why):\n"
        "    return {'id': i, 'field': 'src', 'old': None, 'new': [name, url], 'quote': quote, 'why': why}\n"
        "FIXES = [\n"
        " src('g0000bbbb', 'РБК', 'https://example.org/1', Q, 'источник'),\n"
        " src(_IX, 'Интерфакс', 'https://example.org/2', Q, 'источник'),\n"
        " {'id': _IX, 'field': 'asset', 'old': None, 'new': 'X', 'quote': Q, 'why': 'предмет'},\n"
        " {'id': 'g0000bbbb', 'field': 'asset', 'old': None, 'new': 'Y', 'quote': Q, 'why': 'предмет'},\n"
        "]\n"
        "FIXES = [f for f in FIXES if f['quote']]\n", encoding='utf-8')
    path = tmp_path / 'zzz0_intake_2026_12_12_four_cards.py'
    ns = {}
    exec(path.read_text(encoding='utf-8'), ns)
    others = [f for f in ns['FIXES'] if f['id'] != 'g0000aaaa']
    fix_files.drop_fixes_for('g0000aaaa', folder=str(tmp_path))
    ns = {}
    exec(path.read_text(encoding='utf-8'), ns)
    assert ns['FIXES'] == others


def test_auction_starting_price_is_not_a_deal_sum():
    """Бэклог A25: стартовая цена торгов — не цена сделки."""
    import draft as drafter
    for text in ('Начальная цена объекта снизилась до 143,6 млн рублей.',
                 'Стартовая стоимость лота составляет 16,1 млрд рублей.',
                 'Минимальная цена продажи — 290 млн руб.'):
        assert drafter.guess_sum(text), 'предпосылка: число тут есть'
        assert drafter.sum_from_text(text) is None, text
    assert drafter.sum_from_text('Начальная цена была 1 млрд руб. Актив продан за 1,4 млрд руб.') == '1,4 млрд ₽'


def test_ship_decisions_sends_posts_from_the_worktree_and_notices_silence():
    """Бэклог D4 (29 октября 2026): send_telegram запускался из основной копии и
    читал базу без только что одобренной карточки — «очередь пуста», посты
    уходили руками. Скрипт отправки берется из рабочей копии, а карточка без
    поста и без «без поста» после отправки — громкое предупреждение."""
    import importlib.util, os, pathlib
    spec = importlib.util.spec_from_file_location('ship_decisions', pathlib.Path('pipeline/publish/ship_decisions.py'))
    sd = importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
    assert sd.SEND_TELEGRAM.startswith(sd.WORK + os.sep)
    assert os.path.dirname(sd.BASE).startswith(sd.WORK + os.sep)
    base = {'deals': [{'id': 'g1'}, {'id': 'g2', 'no_post': True}, {'id': 'g3'}],
            'telegram_posts': {'g1': {}}, 'telegram_posts_realty': {}}
    assert sd.posts_not_sent(base, ['g1', 'g2', 'g3', 'g9']) == ['g3']


def test_late_discard_on_a_published_card_is_seen_and_applied():
    """Бэклог H1 (g4f594e81, 27 октября 2026): владелец нажал «выкинуть» после
    того, как карточка вышла на сайт, — решение не применялось и молча гасилось.
    Теперь такое решение видно и снимает карточку с сайта; пост остается."""
    import approve
    from datetime import datetime, timezone
    deals = [{'id': 'g1', 'title': 'Один', 'src': [['Ъ', 'https://k.ru/1']]}, {'id': 'g2', 'title': 'Два'}]
    cards = [{'id': 'g3'}]
    decisions = [{'id': 1, 'deal_id': 'g1', 'verdict': 'approve', 'created_at': '1'},
                 {'id': 2, 'deal_id': 'g1', 'verdict': 'discard', 'created_at': '2'},
                 {'id': 3, 'deal_id': 'g3', 'verdict': 'discard', 'created_at': '3'},
                 {'id': 4, 'deal_id': 'g2~closed', 'verdict': 'post_yes', 'created_at': '4'}]
    late = approve.late_decisions(deals, cards, decisions)
    assert [(d['id'], x['verdict']) for d, x in late] == [('g1', 'discard')], 'g3 в очереди — не позднее; этап — не карточное'
    data = {'deals': list(deals), 'telegram_posts': {'g1': {'message_id': 5}}}
    state = {}
    approve.apply_late_discard(data, state, deals[0], datetime.now(timezone.utc))
    assert [d['id'] for d in data['deals']] == ['g2']
    assert state['discarded_urls']['https://k.ru/1']['id'] == 'g1'
    assert 'g1' in data['telegram_posts'], 'отметка о посте не трогается — пост в канале решает человек'


def test_readiness_state_is_one_table_for_all_gates():
    """H3 аудита кода (31 октября 2026): «карточка готова» было записано в
    восьми местах и расходилось. Теперь одно слово readiness.state, и каждый
    гейт читает его: таблица карточка → состояние."""
    from datetime import datetime, timezone
    import readiness
    table = [
        ({}, "unreviewed"),
        ({"draft_sent": True}, "unreviewed"),
        ({"accepted": "2026-10-04"}, "accepted_unread"),
        ({"reviewed": "2026-10-01"}, "unaccepted"),
        ({"reviewed": "d", "accepted": "d"}, "ready_unsent"),
        ({"reviewed": "d", "accepted": True}, "ready_unsent"),
        ({"reviewed": "d", "accepted": "2026-10-08"}, "ready_unsent"),
        ({"reviewed": "d", "accepted": "2026-10-09"}, "unread2"),
        ({"reviewed": "d", "accepted": "2026-10-09", "second_read": "2026-10-10"}, "ready_unsent"),
        ({"reviewed": "d", "accepted": "2026-10-09", "draft_sent": True}, "shown"),
        ({"reviewed": "d", "accepted": "d", "post_draft_sent": True}, "shown"),
        ({"reviewed": "d", "accepted": "d", "hold_reason": "не сделка"}, "doubted"),
        ({"hold_reason": "не сделка"}, "doubted"),
        ({"held": True, "hold_reason": "x", "reviewed": "d", "accepted": "d"}, "held"),
    ]
    for card, expected in table:
        assert readiness.state(card) == expected, (card, readiness.state(card))
    assert readiness.needs_second_reading({"accepted": "2026-10-09"})
    assert not readiness.needs_second_reading({"accepted": True})
    assert not readiness.needs_second_reading({"accepted": "d"})
    # Все, кто раньше держал свою копию, читают одно место.
    import approve
    import ops_status
    import second_reading
    assert second_reading.SINCE == readiness.SECOND_READING_SINCE
    assert ops_status.is_unsent({"reviewed": "d", "accepted": "d"})
    assert not ops_status.is_unsent({"reviewed": "d", "accepted": "2026-10-09"})
    assert ops_status.state_counts([{}, {"held": True}, {"reviewed": "d", "accepted": "d", "draft_sent": True}]) \
        == {"unreviewed": 1, "held": 1, "shown": 1}
    assert approve.hours_pending({"pending_since": "2026-10-30T00:00:00+00:00"},
                                 datetime(2026, 10, 31, tzinfo=timezone.utc)) == 24.0


def test_approve_treats_a_card_waiting_for_second_reading_as_a_queue_not_a_dead_end():
    """До 31 октября 2026 approve не знал о втором чтении: принятая с
    9 октября без `second_read` печаталась «ТУПИК» и «ждем решения (0 ч из
    24)», хотя ждала приток. Теперь — «ждет второго чтения», и в тупиках ее
    нет; не пропущенная приемкой (`hold_reason`) ждет решения. Показанная
    с 12 ноября 2026 молчанием тоже не выходит — «ждет решения N ч»."""
    from datetime import datetime, timedelta, timezone
    import approve
    now = datetime.now(timezone.utc)
    stale = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    cards = [
        {"id": "r2", "title": "ждет второго чтения", "reviewed": "2026-10-20", "accepted": "2026-10-20",
         "pending_since": stale},
        {"id": "ok", "title": "готова, не показана", "reviewed": "2026-10-20", "accepted": "2026-10-20",
         "second_read": "2026-10-20", "pending_since": stale},
        {"id": "db", "title": "приемка не пропустила", "reviewed": "2026-10-20", "accepted": "2026-10-20",
         "hold_reason": "не сделка", "draft_sent": True, "pending_since": stale},
        {"id": "sh", "title": "показана, молчание", "reviewed": "2026-10-20", "accepted": "2026-10-20",
         "second_read": "2026-10-20", "draft_sent": True, "pending_since": stale},
    ]
    assert [c["id"] for c in approve.dead_ends(cards)] == ["ok"]
    publish, _hold, wait, _discard = approve.plan_actions(cards, [], now)
    assert publish == []
    why = {c["id"]: w for c, w in wait}
    assert "второго чтения" in why["r2"] and "ТУПИК" not in why["r2"]
    assert "не показана" in why["ok"]
    assert "решения" in why["db"]
    assert why["sh"] == "ждет решения 30 ч"


def test_stamp_is_bound_to_content_until_the_card_is_shown(tmp_path):
    """H4 аудита кода (31 октября 2026): после `review/proofread/enrich --write`
    поля менялись, штампы оставались. Теперь приемка и второе чтение пишут
    отпечаток содержимого; разошелся у непоказанной карточки — `stale`, ее
    берут заново приемка и не показывает консоль. С 7 ноября 2026 (D7) так же
    и у показанной, но не опубликованной. Старый штамп без отпечатка свежим
    не считается несвежим."""
    from datetime import datetime, timedelta, timezone
    import accept_card
    import approve
    import readiness
    import second_reading
    comps = {"b1": {"name": "ООО «Ромашка»"}}
    card = {"id": "gh1", "title": "«Ромашка» купила «Лютик»", "reviewed": "2026-10-20",
            "accepted": "2026-10-20", "buyer": "b1", "eco": {"context": "Актив продан из-за долгов."},
            "law": {"appr": "ФАС."}, "src": [["Т", "https://t.example/1"]]}
    # Старый штамп без отпечатка — не stale, а обычная очередь второго чтения.
    assert readiness.state(card, comps) == "unread2"
    ok = {"id": "gh1", "fields": {f: "ok" for f in second_reading.filled_fields(card)},
          "general": {k: "ok" for k in second_reading.GENERAL_QUESTIONS}, "verdict": "ok"}
    assert second_reading.apply(ok, card, day="2026-10-21", comps=comps)[0] == "stamped"
    assert card["second_read_hash"] == readiness.fingerprint(card, comps)
    card["accepted_hash"] = readiness.fingerprint(card, comps)
    assert readiness.state(card, comps) == "ready_unsent"
    # Правка после приемки на непоказанной карточке — переприемка.
    edited = dict(card, eco={"context": "Актив продан из-за санкций."})
    assert readiness.state(edited, comps) == "stale"
    assert readiness.state(edited) == "stale", "без справочника компаний часть полей все равно сверяется"
    base = {"companies": comps, "deals": [], "telegram_posts": {}}
    assert [c["id"] for c in accept_card.queue(base, {"cards": [edited]})] == ["gh1"]
    assert [c["id"] for c in accept_card.queue(base, {"cards": [card]})] == []
    now = datetime.now(timezone.utc)
    stale_since = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    publish, _h, wait, _d = approve.plan_actions([dict(edited, pending_since=stale_since)], [], now, comps)
    assert not publish and "переприемка" in wait[0][1]
    assert approve.dead_ends([edited], comps) == []
    # Показанная без правки ждет решения (молчание не публикует с 12 ноября
    # 2026); правка показанной — переприемка (бэклог D7, 7 ноября 2026; весь
    # путь — test_an_edited_shown_card_is_reaccepted_reread_and_shown_again).
    publish, _h, wait, _d = approve.plan_actions([dict(card, draft_sent=True, pending_since=stale_since)], [], now, comps)
    assert not publish and wait[0][1].startswith("ждет решения")
    assert readiness.state(dict(card, draft_sent=True), comps) == "shown"
    shown = dict(edited, draft_sent=True)
    assert readiness.state(shown, comps) == "stale"
    publish, _h, wait, _d = approve.plan_actions([dict(shown, pending_since=stale_since)], [], now, comps)
    assert not publish and "переприемка" in wait[0][1]
    # Типографика штамп не снимает; переименование профиля стороны — снимает.
    typo = dict(card, eco={"context": "Актив продан - из за долгов"})
    assert readiness.state(typo, comps) == "ready_unsent"
    assert readiness.state(card, {"b1": {"name": "ООО «Лютик»"}}) == "stale"
    # После переприемки правленой карточки — снова второе чтение, не вечный stale.
    reaccepted = dict(edited, accepted_hash=readiness.fingerprint(edited, comps))
    assert readiness.state(reaccepted, comps) == "unread2"
    assert [c["id"] for c in second_reading.queue(base, {"cards": [reaccepted]})] == ["gh1"]
    # Бэкфилл ставит отпечатки только туда, где штамп есть, а отпечатка нет.
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "backfill_stamp_hashes", str(Path(__file__).parent / "pipeline" / "backfill_stamp_hashes_2026_10_31.py"))
    bf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bf)
    old = {"id": "old", "accepted": "2026-09-01", "second_read": "2026-10-10", "reviewed": "d"}
    plan = bf.stamp_hashes({"companies": comps, "deals": [old, {"id": "none"}]}, {"cards": [card]})
    assert [(w, i, s) for w, i, s, _f in plan] == [("base", "old", "accepted"), ("base", "old", "second_read")]
    assert plan[0][3] == readiness.fingerprint(old, comps)


def test_title_style_findings():
    """Бэклог G3 (31 октября 2026): владелец велел привести заголовки к одному
    стилю, старые — партией правок, новые держит `title_style.title_style_findings`
    (чистая функция, приемка подключает ее после слияния). Проверяются правила
    docs/card_parties.md «Заголовок»: длина, юрлицо при узнаваемом имени,
    канцелярит, «вложился», вторая мысль, глагол по статусу."""
    from title_style import title_style_findings as f
    ok = {'c1': {'name': 'Иль МИО Мороженко'}}
    spv = {'c1': {'name': 'ООО «Гранит»'}}
    # юрлицо в начале при узнаваемом имени профиля — дефект; при имени-юрлице — нет
    assert any('юрлица' in x for x in f('ООО «Иль МИО Мороженко» выкупила 100% ООО «Йошкар-Олинский хладокомбинат»', ok, 'Закрыта'))
    assert f('ООО «Гранит» купило бизнес-центр «Константа» у Raven Russia', spv, 'Закрыта') == []
    assert f('«Иль МИО Мороженко» купило Йошкар-Олинский хладокомбинат', ok, 'Закрыта') == []
    # профили можно передать списком имен
    assert any('юрлица' in x for x in f('АО «Е1 Групп» купила завод', ['Е1 Групп'], 'Закрыта'))
    # «НАО» без кавычек — округ, не юрлицо
    assert f('«Газпром нефть» купила участок в НАО у «Зарубежнефти»', ['Газпром нефть'], 'Закрыта') == []
    # длина
    long = ('АО «СТГ» (материнская компания CarMoney) привлекла 225–229 млн рублей в акционерный '
            'капитал через закрытую подписку на платформе Rounds')
    assert any('длиннее' in x for x in f(long, [], 'Закрыта'))
    # канцелярит
    for t in ('VK консолидировала 100% «Учи.ру»', 'Nordgold стал владельцем «НСК»',
              'Завод продан на торгах в рамках банкротства', 'Погашение облигаций путем поставки акций',
              'Реализация комплекса «Евродон-Юг» на торгах'):
        assert any('канцелярит' in x for x in f(t, [], 'Закрыта')), t
    # «вложился»
    assert any('проинвестировал' in x for x in f('Фонд вложился в стартап «Икс»', [], 'Закрыта'))
    # вторая мысль: придаточное после тире или запятой, две фразы через точку
    assert any('вторая мысль' in x for x in f('«Эталон» купил «Сити» — доля структур Евтушенкова размыта', [], 'Закрыта'))
    assert any('вторая мысль' in x for x in f('ЦБ продал банк «Икс», не назвав покупателя', [], 'Закрыта'))
    assert any('через точку' in x for x in f('«ВИМ» выкупили БЦ «Фрейм». Сделку оценили в 45 млрд рублей', [], 'Закрыта'))
    # точка после сокращения, инициала или внутри названия — не вторая фраза (G3b, 1 ноября 2026)
    for t in ('Агрокомплекс им. Ткачева приобрел ГК «Юг Руси»', '«Вертекс» продала Dr. Reddy’s права на три препарата',
              '«Страна Девелопмент» продала торговый комплекс «Среда. Царицыно»',
              'Власти Ярославской области готовят к продаже усадьбу В. Ф. Некрасова',
              'Yum! Brands продала российский бизнес KFC компании Смарт Сервис'):
        assert not any('через точку' in x for x in f(t, [], 'Закрыта')), t
    # тире между сторонами и перед приложением-именем — допустимо
    assert f('«Е1 Групп» купила «Энгельс Электроинструменты» — бывший завод Bosch', ['Е1 Групп'], 'Закрыта') == []
    assert f('Mondi — «Готэк»: продажа трех заводов упаковки', [], 'Закрыта') == []
    # глагол по статусу
    assert any('закрыта' in x for x in f('«Лента» покупает «Утконос» у «Севергрупп»', [], 'Закрыта'))
    assert any('еще идет' in x for x in f('«Лента» купила «Утконос» у «Севергрупп»', [], 'Обсуждается'))
    assert f('«Лента» покупает «Утконос» у «Севергрупп»', [], 'Обсуждается') == []
    assert f('', [], None) == ['пустой заголовок']


def test_acceptance_flags_a_title_off_the_house_style():
    """G3 (31 октября 2026): база переписана под единый стиль заголовка, и
    приемка держит его для новых карточек находкой `title_style`."""
    import accept_card
    base = {'deals': [], 'companies': {'b1': {'name': 'Ромашка'}, 't1': {'name': 'Лютик'}}}
    card = {'id': 'gX', 'title': 'ООО «Ромашка» осуществила приобретение 100% долей ООО «Лютик» в рамках реализации стратегии',
            'buyer': 'b1', 'target': 't1', 'status': 'Закрыта', 'src': [['Ъ', 'https://k.ru/1']]}
    kinds = [k for k, _ in accept_card.findings(card, base)]
    assert 'title_style' in kinds
    card['title'] = '«Ромашка» купила 100% «Лютика»'
    kinds = [k for k, _ in accept_card.findings(card, base)]
    assert 'title_style' not in kinds
    # юрлицо сверяется с профилями сторон карточки, а не со всей базой: ЗАО «Глобус»
    # (покупатель и есть юрлицо) не ловится об авиакомпанию «Глобус» (G3b, 1 ноября 2026)
    base['companies']['g1'] = {'name': 'ЗАО «Глобус»'}
    base['companies']['g2'] = {'name': 'Глобус (авиакомпания S7)'}
    card2 = {'id': 'gY', 'title': 'ЗАО «Глобус» купило у ВЭБ.РФ «Сибирский Молл»', 'buyer': 'g1', 'target': 't1',
             'status': 'Закрыта', 'src': [['Ъ', 'https://k.ru/2']]}
    kinds = [k for k, _ in accept_card.findings(card2, base)]
    assert 'title_style' not in kinds


def test_monthly_digest_does_not_show_an_industry_as_a_theme():
    """Сводка за октябрь 2026: «Недвижимость — 44» в отраслях и «Недвижимость —
    13» в особенностях месяца — тег-тема совпал по названию с отраслью, но стоит
    у части сделок. Такая тема в «Особенностях месяца» не показывается."""
    deals = ([{"id": "r%d" % i, "date": "2030-05-0%d" % (i + 1), "ind": "Недвижимость", "themes": ["Недвижимость"]}
              for i in range(3)]
             + [{"id": "q%d" % i, "date": "2030-05-1%d" % i, "ind": "Недвижимость", "themes": []} for i in range(3)]
             + [{"id": "t%d" % i, "date": "2030-05-2%d" % i, "ind": "Ритейл", "themes": ["Продажа с торгов"]} for i in range(3)]
             + [{"id": "n%d" % i, "date": "2030-05-2%d" % (i + 3), "ind": "Ритейл", "themes": ["Национализация"]} for i in range(3)])
    deals = [dict(d, status="Закрыта") for d in deals]   # отрасли — по закрытым (2 ноября 2026)
    st = monthly_digest.stats({"deals": deals, "companies": {}}, 2030, 5)
    assert dict(st["industries"])["Недвижимость"] == 6
    names = [t for t, _n in st["themes"]]
    assert "Недвижимость" not in names and "Продажа с торгов" in names


def test_digest_goes_out_with_the_owner_text_from_the_console(monkeypatch):
    """Ответ своим текстом на черновик сводки В КОНСОЛИ — публикация этим
    текстом (владелец, 2 ноября 2026: «ответ в консоли — это публикация
    всегда»). Текст из чата сессии решением не является."""
    import datetime
    import send_telegram
    yes = [{"deal_id": "digest~2030-04", "verdict": "post_yes", "id": 7, "edited_text": " Мой текст сводки "}]
    data = {"deals": [], "telegram_digests": {"2030-04": {"drafted_at": "2030-05-02T07:00:00+00:00"}}}
    monkeypatch.setattr(send_telegram, "digest_due", lambda d, today: (2030, 4))
    now = datetime.datetime(2030, 5, 2, 9, 0, tzinfo=datetime.timezone.utc)
    assert send_telegram.plan_digest(data, [], now)[0] is None                      # ждет решения
    assert send_telegram.plan_digest(data, yes, now)[:2] == ("send", "2030-04")
    assert send_telegram.digest_owner_text(data, yes, "2030-04") == "Мой текст сводки"
    assert send_telegram.digest_owner_text(data, [], "2030-04") == ""
    # Текст в состоянии (owner_text) — чем выйдет, а не когда: без кнопки/ответа не выходит.
    data["telegram_digests"]["2030-04"]["owner_text"] = "Текст из состояния"
    assert send_telegram.plan_digest(data, [], now)[0] is None
    assert send_telegram.digest_owner_text(data, [], "2030-04") == "Текст из состояния"
    late = datetime.datetime(2030, 5, 3, 9, 0, tzinfo=datetime.timezone.utc)
    assert send_telegram.plan_digest(data, [], late)[0] is None             # сутки молчания не публикуют (12.11.2026)
    assert "заменит пост" in send_telegram.digest_draft_message("т", "2030-04", monthly_digest.render_buttons(2030, 4))


def test_edit_of_a_published_card_goes_back_to_checks():
    """Правка опубликованной карточки — снова на проверку (владелец, 2 ноября 2026).

    Октябрьский пересказ переписал 76% базы мимо приемки и второго чтения:
    у опубликованной карточки отпечаток ни на что не влиял. Теперь
    правка ставит ее первой в очередь вычитки, а массовая правка без пробы
    на десяти отказывает."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import readiness
    import mass_edit_guard
    import reread_queue
    readiness._self_check()
    mass_edit_guard._self_check()
    reread_queue._self_check()
    comps = {}
    card = {"id": "g1", "title": "Покупатель купил актив", "draft_sent": True}
    card["gate_baseline_hash"] = readiness.fingerprint(card, comps)
    assert not readiness.changed_after_check(card, comps)
    card["eco"] = {"rationale": "Выдуманная цель сделки."}
    assert readiness.changed_after_check(card, comps)
    data = {"companies": {}, "deals": [card]}
    assert [c["id"] for c, w in reread_queue.queue(data) if w == "изменена после проверки"] == ["g1"]
    approvals = json.loads((ROOT / "pipeline" / "mass_edit_approvals.json").read_text(encoding="utf-8"))
    assert all(a.get("key") and a.get("pilot") and a.get("owner") for a in approvals), \
        "запись пробы без ключа, карточек пробы или ответа владельца"


def test_founders_text_skips_the_full_pytest_only_when_every_decision_is_their_text():
    """Владелец, 2 ноября 2026: посты, которые основатели правят в консоли,
    выпускаются без полного pytest (тесты данных остаются); все прочее —
    полный прогон, как велит правило 20 октября."""
    sys.path.insert(0, str(ROOT / "pipeline" / "publish"))
    import ship_decisions as sd
    rows = ["ПУБЛИКУЕМ g1 «Пост»"]
    assert sd.founders_text_only(rows, [{"verdict": "post_yes", "edited_text": "Мой текст"}])
    assert not sd.founders_text_only(rows, [{"verdict": "post_yes", "edited_text": ""}])
    assert not sd.founders_text_only(rows + ["ВЫКИНУТА g2"], [{"verdict": "post_yes", "edited_text": "т"}])
    assert not sd.founders_text_only([], [])



def test_second_reading_ok_with_a_note_is_ok_but_a_hidden_remark_is_not():
    """«ok (цифры сверены)» — ok (6 ноября 2026: лишний круг чтения по двум карточкам);
    «ok, но …» и пояснение с признаком правки — замечание, оно не теряется."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline" / "ingest"))
    import second_reading as sr
    assert sr.is_ok("ok") and sr.is_ok(" OK ")
    assert sr.is_ok("ok (цифры оценки и 43 участка прав аренды сверены с Коммерсантом)")
    assert sr.is_ok("ok: 246,93 млн ₽ на Обзоре, в посте и на Финансах одинаково")
    assert not sr.is_ok("ok, но в посте стоит уточнить дату")
    assert not sr.is_ok("ok (кроме пункта про Пескова в law.struct)")
    assert not sr.is_ok("ok (лучше убрать вторую фразу)")
    assert not sr.is_ok("ok (мелочь: фраза тяжеловата)")
    assert not sr.is_ok("цифры верны, но источник — сообщение самой группы")
    assert not sr.is_ok("okay")


def test_important_news_is_marked_and_goes_first_but_still_through_the_console():
    """Важное (указ, оферта, сумма от 1 млрд ₽, крупная компания) помечается «⚡» в консоли
    и встает первым в очередь приемки; само ничего не публикует (6 ноября 2026)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline" / "ingest"))
    import priority
    import send_drafts
    assert priority.reason("Путин передал во временное управление активы JTI")
    assert priority.reason("«Т-Технологии» планируют выкупить до 100% «Циана»")
    assert priority.reason("Росатом купил завод за 3 млрд рублей")
    assert not priority.reason("В Тюмени по частям продают торговый центр «Премьер»")
    msg = send_drafts.raw_message({"draft_id": "d1", "title": "Путин передал во временное управление активы JTI",
                                   "src": [["x", "https://example.com"]], "hold_reasons": ["r"]})
    assert msg.startswith("⚡ ВАЖНОЕ") and "«Это сделка»" in msg
    plain = send_drafts.raw_message({"draft_id": "d2", "title": "Продают дом в Перми", "src": [], "hold_reasons": ["r"]})
    assert not plain.startswith("⚡")


def test_ship_decisions_stops_when_the_site_did_not_return_decisions():
    """6 ноября 2026: сайт три раза за день не отдал решения, approve.py
    напечатал причину, а ship_decisions ответила «Решений нет» кодом 0 — и
    решения владельца ждали повторного запуска. Такой ответ — СТОП с причиной."""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('ship_decisions', pathlib.Path('pipeline/publish/ship_decisions.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.site_failure('Сайт ответил 502 на запрос решений — работаем без них.\nСухой прогон.') == \
        'Сайт ответил 502 на запрос решений — работаем без них.'
    assert mod.site_failure('Решения недоступны (ReadTimeout) — работаем без них.').startswith('Решения недоступны')
    assert mod.site_failure('  ЖДЕТ        g9b4c2e71   ждем решения (3 ч из 24)\nСухой прогон. Применение — с ключом --write.') == ''


def test_post_not_before_holds_the_first_post_until_the_date():
    """Владелец, 6 ноября 2026: посты подтверждены, но выйти должны не сегодня.
    `post_not_before` держит пост между прогонами, `--skip` — только один вызов."""
    import datetime as _dt
    import importlib.util
    spec = importlib.util.spec_from_file_location('send_telegram_hold', 'pipeline/publish/send_telegram.py')
    st = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(st)
    deals = [{'id': 'a', 'post_not_before': '2026-11-07'}, {'id': 'b'}, {'id': 'c', 'post_not_before': '2026-11-06'}]
    assert st.held_until(deals, _dt.date(2026, 11, 6)) == frozenset({'a'})
    assert st.held_until(deals, _dt.date(2026, 11, 7)) == frozenset()


def test_acceptance_holds_a_new_card_whose_title_breaks_the_standard():
    """Владелец одобрил стандарт заголовков 6 ноября 2026 («Заголовки ок»): новые
    карточки сразу по стандарту — приемка не пропускает «Собственник
    агрохолдинга продает бизнес и уезжает в Сочи»; старые ждут своей партии."""
    import accept_card
    base = {"deals": [], "companies": {}}
    card = {"id": "gt1", "date": "2026-11-07", "type": "M&A", "status": "Обсуждается",
            "title": "Собственник агрохолдинга под Омском продает бизнес и уезжает в Сочи"}
    codes = [c for c, _t in accept_card.findings(card, base)]
    assert "title_standard" in codes
    good = dict(card, title="Агрохолдинг в Омской области выставлен на продажу за 970 млн ₽")
    assert "title_standard" not in [c for c, _t in accept_card.findings(good, base)]
    # Дата сделки не освобождает: «Хогвартс» (5 ноября) прошел приемку 6 ноября.
    old = dict(card, date="2026-10-01")
    assert "title_standard" in [c for c, _t in accept_card.findings(old, base)]
    # Освобождает только вышедший пост — их переписывают партиями.
    posted = dict(base, telegram_posts={"gt1": 101})
    assert "title_standard" not in [c for c, _t in accept_card.findings(old, posted)]


def test_post_subject_prints_the_entity_named_in_the_share_record():
    """«Предмет» поста — юрлицо и доля (владелец, 12 ноября 2026). 13 декабря 2026 пост Finn Flare
    печатал «Предмет: Finn Flare», хотя eco.share называл оба общества: сборка строки брала запись
    доли только короче 100 знаков и с цифры. Владелец: «если ты нашел, что за ООО или АО продается,
    почему это в предмете не написано? Мы договаривались». Теперь первое предложение записи идет в
    пост, а приемка не пускает карточку, у которой общество до поста не дошло."""
    import format_post
    head = format_post.subject_share_head
    assert head('До 50% долей в ООО «Ньюфэшн» и ООО «ФФ Стайл». Эти общества ведут бизнес Finn Flare, '
                'в обоих Ксении Рясовой принадлежит 100%.') == 'До 50% долей в ООО «Ньюфэшн» и ООО «ФФ Стайл»'
    assert head('Доля в ООО «Модная розница». Размер не раскрыт.') == 'Доля в ООО «Модная розница»'
    assert head('20% ООО «Врач на дом»: по 10% у Анатолия Макеева и Игоря Школьникова') == '20% ООО «Врач на дом»'
    assert head('Сеть из 69 магазинов одежды в России и Казахстане.') == ''      # описание — не предмет
    card = {'id': 'gtest0001', 'type': 'M&A', 'status': 'Обсуждается', 'date': '2026-12-09',
            'title': '50% Finn Flare выставлены на продажу', 'asset': 'Finn Flare', 'seller': 'Ксения Рясова',
            'sum': 'Не раскрыта', 'ind': 'Ритейл', 'src': [['Ведомости', 'https://example.org/a']],
            'eco': {'share': 'До 50% долей в ООО «Ньюфэшн» и ООО «ФФ Стайл». Эти общества ведут бизнес Finn Flare.'}}
    line = [l for l in format_post.render(card, {}).splitlines() if 'Предмет:' in l][0]
    assert 'ООО «Ньюфэшн» и ООО «ФФ Стайл»' in line, line
    # Доля в проекте без общества — тоже предмет (владелец, 14 декабря 2026, Chevron / ЛУКОЙЛ, g9f87ccde:
    # пост печатал «Предмет: Западная Курна — 2» при записанных 75%). Запись не называет предмет —
    # имя остается впереди; точка в «B.V.» — часть имени.
    assert head('75% в проекте «Западная Курна — 2» в Ираке. ЛУКОЙЛ был оператором проекта.') \
        == '75% в проекте «Западная Курна — 2» в Ираке'
    qurna = {'id': 'gtest0002', 'type': 'M&A', 'status': 'Согласование получено', 'date': '2026',
             'title': 'Chevron покупает у ЛУКОЙЛа 75% проекта «Западная Курна — 2»', 'asset': 'Западная Курна — 2',
             'seller': 'ЛУКОЙЛ', 'buyer_name': 'Chevron', 'ind': 'Нефть и газ', 'src': [['Интерфакс', 'https://example.org/b']],
             'eco': {'share': '75% в проекте «Западная Курна — 2» в Ираке. ЛУКОЙЛ был оператором проекта.'}}
    assert '<b>Предмет:</b> 75% в проекте «Западная Курна — 2» в Ираке' in format_post.render(qurna, {})
    assert format_post._drop_final_dot('100% капитала Fieldwood Mexico B.V.') == '100% капитала Fieldwood Mexico B.V.'
    # Заголовок уже называет и долю, и страну — строка «Предмет» все равно печатает долю, а не голое имя
    # (после правки заголовка 14 декабря отсев «нет новых слов» молча вернул «Предмет: Западная Курна — 2»).
    full = dict(qurna, title='Chevron покупает у ЛУКОЙЛа 75% проекта «Западная Курна — 2» в Ираке')
    assert '<b>Предмет:</b> 75% в проекте «Западная Курна — 2» в Ираке' in format_post.render(full, {})
    # Актив только выставлен на продажу — покупателя еще нет (владелец, 14 декабря 2026: «с какой
    # стати покупатель „не раскрыт“? Его же еще нет»); у закрытой сделки без имени — «не раскрыт».
    post = format_post.render(card, {})
    assert 'Покупатель:</b> пока не определен' in post and 'не раскрыт' not in post.split('Продавец')[0], post
    closed = dict(card, status='Закрыта', title='Ксения Рясова продала 50% Finn Flare')
    assert 'Покупатель:</b> не раскрыт' in format_post.render(closed, {})


def test_explicit_post_fields_beat_guessing_and_acceptance_asks_for_them():
    """Шаг 5 ревизии (14 декабря 2026): «Предмет» и «вместо покупателя» — явные поля карточки,
    пост печатает поле, а не угадывает по тексту. По базе 48 карточек называли общество в записи
    доли так, что разбор его не находил («Почти 20% акций ПАО «Детский мир»», «Все доли ООО
    «Понссе»»), и пост печатал бренд; «не раскрыт» стоял у неподписанных сделок, где покупателя,
    может быть, еще нет. Приемка теперь спрашивает поле там, где угадывание ненадежно."""
    import format_post, deal_lines, accept_card
    card = {'id': 'gtest0003', 'type': 'M&A', 'status': 'Обсуждается', 'date': '2026-12-14',
            'title': '«Магнит» продаст почти 30% своих акций', 'asset': 'Магнит', 'seller': '«Магнит»',
            'sum': 'Не раскрыта', 'ind': 'Ритейл', 'src': [['Коммерсантъ', 'https://example.org/m']],
            'eco': {'share': 'Почти 30% акций ПАО «Магнит» через ООО «Магнит Альянс». Покупатель не выбран.'}}
    html = format_post.render(card, {})
    jv = False
    codes = {c for c, _ in deal_lines.field_questions(card, html, jv=jv)}
    assert codes == {'subject_field_needed', 'buyer_absent_needed'}, (codes, html)
    done = dict(card, post_subject='100% долей ООО «Магнит Альянс», владельца 29,7% акций ПАО «Магнит».',
                buyer_absent='пока не определен')
    html = format_post.render(done, {})
    assert '<b>Предмет:</b> 100% долей ООО «Магнит Альянс», владельца 29,7% акций ПАО «Магнит»\n' in html + '\n', html
    assert '<b>Покупатель:</b> пока не определен' in html, html
    assert not deal_lines.field_questions(done, html) and not deal_lines.post_line_problems(done, html)
    assert not deal_lines.field_problems(done)
    # пост, который не печатает поле, — нарушение (тест по базе ловит его тем же модулем)
    stale = html.replace('пока не определен', 'не раскрыт')
    assert 'post_buyer_field' in {c for c, _ in deal_lines.post_line_problems(done, stale)}
    # формула вместо покупателя — короткая, со строчной; пустое поле — ошибка
    assert deal_lines.field_problems(dict(card, buyer_absent='Пока не определен.'))
    assert deal_lines.field_problems(dict(card, post_subject=''))
    # закрытая сделка без имени покупателя — «не раскрыт» без вопроса: покупатель есть, но скрыт
    closed = dict(card, status='Закрыта', title='«Магнит» продал почти 30% своих акций')
    assert 'buyer_absent_needed' not in {c for c, _ in deal_lines.field_questions(
        closed, format_post.render(closed, {}))}
    # пост об этапе-закрытии не тянет «пока не определен» из поля сделки
    view = format_post.milestone_view(done, {'snapshot': {'status': 'Закрыта', 'title': 'X купил Y'}})
    assert deal_lines.absent_buyer_text(view) == 'не раскрыт'
    view = format_post.milestone_view(done, {'snapshot': {'status': 'Обсуждается', 'title': 'Y ищет покупателя'}})
    assert deal_lines.absent_buyer_text(view) == 'пока не определен'
    # ответ приемки: числа строки «Предмет» — из карточки
    base = {'companies': {}, 'deals': []}
    bad = accept_card.check_answer({'id': card['id'], 'post_subject': '45% акций ПАО «Магнит»'}, card, base)
    assert any('45' in b for b in bad), bad
    bad = accept_card.check_answer({'id': card['id'], 'buyer_absent': 'Пока не определен'}, card, base)
    assert any('buyer_absent_bad' in b for b in bad), bad


def test_word_share_in_title_is_caught_before_any_company_word():
    """Доля в заголовке — числом (владелец, 10 ноября 2026). 13 декабря 2026 «Половина сети
    одежды Finn Flare выставлена на продажу» прошла приемку: проверка знала только «половину
    акций / доли / капитала». Партнер прочитал заголовок как «часть магазинов». Теперь словесная
    доля ловится перед любым словом, кроме части объекта, и правило стоит в RULES пишущего."""
    import accept_card
    import title_standard as ts
    rx = accept_card.WORD_SHARE_TITLE
    for bad in ("Половина сети одежды Finn Flare выставлена на продажу",
                "Холдинг VK купил четверть акций «Р7»",
                "«ПромИнвест» купил четверть Ключевского завода ферросплавов",
                "X может купить треть компании Y"):
        assert rx.search(bad), bad
    for ok in ("«Брусника» купила у Level Group половину проекта на Перовском шоссе",
               "НПО «РТС» купило на торгах треть здания бывшего ЦНТИ в Челябинске",
               "50% Finn Flare выставлены на продажу"):
        assert not rx.search(ok), ok
    assert "50% Finn Flare выставлены на продажу" in ts.RULES


def test_title_standard_knows_a_seller_who_walked_away_and_a_free_transfer():
    """6 ноября 2026: у сорвавшейся сделки отказаться может и продавец — Flowwow
    не устроили условия «Яндекса» (g718e3d0e): «Z отказался продать Y X». Доля,
    перешедшая без денег («Боржоми», g7cb5d8f8), — «X безвозмездно получил N% Y
    от Z». Голое «получил» глаголом покупки не считается («получил одобрение ФАС»)."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import title_standard as ts
    failed = {"type": "M&A", "status": "Не состоялась"}
    assert ts.verb_ok(failed, "Flowwow отказался продать «Яндексу» российский бизнес") is True
    assert ts.verb_ok(failed, "Совладельцы отказались от продажи сети «Бетта»") is True
    assert ts.verb_ok(failed, "«Яндекс» отказался от покупки Flowwow") is True
    assert ts.verb_ok(failed, "Продажа российского бизнеса Flowwow «Яндексу» сорвалась") is False
    assert "отказался продать" in ts.hint(failed)
    closed = {"type": "M&A", "status": "Закрыта"}
    assert ts.verb_ok(closed, "Правительство Грузии безвозмездно получило от «Альфа-Групп» 7,73% владельца «Боржоми»") is True
    assert ts.verb_ok(closed, "Правительство бесплатно получило 10% завода") is True
    assert ts.verb_ok(closed, "«Маяк» получил одобрение ФАС на покупку «Воркутаугля»") is False
    assert ts.verb_ok(closed, "«Литекс» купил ТЦ «Июнь» в Красногорске у «Финансовых решений»") is True


def test_title_standard_knows_a_decree_transfer_not_yet_completed():
    """27 ноября 2026, указ № 601 (g121443b6): государство вносит акции цементных
    обществ в Военно-строительную компанию без денег, передача еще не оформлена.
    Владелец: «пишем как написано в распоряжении» — «Акции Y передадут X»;
    «покупает» было бы неправдой. Передача в управление сюда не попадает."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import title_standard as ts
    signed = {"type": "M&A", "status": "Согласование получено"}
    assert ts.verb_ok(signed, "Акции «Якутцемента», «Спасскцемента» и еще шести обществ передадут Военно-строительной компании") is True
    assert ts.verb_ok(signed, "«Группа УКМ» покупает 20% ИИ-стартапа «АрхиТех ИИ»") is True
    assert ts.verb_ok(signed, "Аэропорт передадут в управление холдингу") is False
    assert ts.verb_ok(signed, "Военно-строительная компания получит акции «Якутцемента»") is False


# ---------- новость о карточке базы: сравнение по фактам (card_news.py, 6 ноября 2026) ----------

def _cn_base():
    """Маленькая база: Selectel/M1Cloud без консультантов, офис «Билайна»,
    слитая карточка и «ВИМ»/Swordfish со стадией «Подписана»."""
    return {
        "companies": {"selectel": {"name": "Selectel"}, "m1": {"name": "M1Cloud"}},
        "merged": {"gold0001": "gsel0001"},
        "deals": [
            {"id": "gsel0001", "date": "2026-09-18", "title": "Selectel купил облачного провайдера M1Cloud",
             "buyer": "selectel", "target": "m1", "status": "Закрыта", "type": "M&A", "sum": "2,6 млрд ₽",
             "eco": {"sum": "2,6 млрд ₽", "share": "—", "finadv": "Публично не сообщалось"},
             "law": {"adv": [["Стороны сделки", "Не раскрывались",
                              "Юридические консультанты в публичных источниках не раскрывались"]]},
             "src": [["ComNews", "https://www.comnews.ru/content/247422"]]},
            {"id": "gbee0001", "date": "2026-10-05", "title": "«Билайн» продает свой офис на 1-й Тверской-Ямской",
             "seller": "ВымпелКом", "asset": "офисное здание на 1-й Тверской-Ямской улице",
             "status": "Обсуждается", "type": "M&A", "src": [["CNews", "https://www.cnews.ru/bilajn"]]},
            {"id": "gswo0001", "date": "2026-11-01", "title": "«ВИМ Инвестиции» договорились о покупке доли Swordfish Security",
             "buyer_name": "«ВИМ Инвестиции»", "asset": "Swordfish Security", "status": "Подписана",
             "type": "M&A", "src": [["РБК", "https://www.rbc.ru/swordfish"]], "eco": {}, "law": {"adv": []}},
        ]}


NSP_POST = {"title": "АБ NSP сообщает: NSP сопровождало облачного провайдера Selectel в сделке по "
                     "приобретению компании M1Cloud (ООО \"Стек Групп\")",
            "url": "https://t.me/LawFirms/11405", "date": "2026-09-18", "source_id": "tg:LawFirms"}
# Тот же пост, но через полгода после сделки: стороны те же, а сделка могла
# быть другой — это уже сомнение, и решает владелец (предложение в консоль).
NSP_DOUBT = dict(NSP_POST, date="2026-02-01")


def datetime_utc(day):
    from datetime import datetime, timezone
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc, hour=12)


def test_card_news_lawfirm_post_is_an_offer_with_the_adviser_and_its_quote():
    """6 ноября 2026: пост @LawFirms о том, что NSP вела покупателя Selectel/
    M1Cloud, семь недель пролежал в hold/*-enrich.json «слабым совпадением».
    Объявление фирмы о своей роли — новый факт. С 7 ноября 2026 пост о той же
    сделке (Selectel и M1Cloud названы, дата та же) вносится сам (`apply`);
    тот же пост через полгода — сомнение: владельцу конкретное предложение с
    цитатой, кнопками и строкой «Почему спрашиваем»."""
    import card_news
    import draft as drafter
    base = _cn_base()
    sure = card_news.sort_news(NSP_POST, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    assert sure["outcome"] == "apply" and "предмет" in sure["reason"], sure
    entry = card_news.sort_news(NSP_DOUBT, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    assert entry["outcome"] == "offer", entry
    assert "Почему спрашиваем: не уверены, что это та же сделка" in card_news.offer_message(entry)
    adv = [f for f in entry["facts"] if f["field"] == "law.adv"]
    assert adv and adv[0]["value"][1] == "NSP" and adv[0]["value"][0].startswith("Юридический консультант")
    assert "NSP сопровождало" in adv[0]["quote"]
    assert any(f["field"] == "src" for f in entry["facts"])
    text = card_news.offer_message(entry)
    assert "К карточке «Selectel купил облачного провайдера M1Cloud»" in text
    assert "https://projectcompass.ru/#/deal/gsel0001" in text
    assert "NSP" in text and "Источник: https://t.me/LawFirms/11405" in text
    assert "СОМНИТЕЛЬНАЯ" not in text and "ё" not in text
    keys = [b["callback_data"] for row in card_news.offer_keyboard(entry)["inline_keyboard"] for b in row]
    assert keys == ["mod:%s:add" % entry["id"], "mod:%s:other" % entry["id"]]       # этапа нет — кнопки нет
    assert entry["id"] == drafter.draft_id_for(NSP_POST)                               # тот же номер, что у сырья


def test_card_news_known_source_without_new_facts_is_dropped_with_a_reason():
    """Адрес уже стоит в источниках карточки — читающий этот текст видел; что
    в карточку не попало, не попало сознательно. Новость снимается молча, с
    причиной, и для сырья помечается решенной (не всплывет снова)."""
    import card_news
    base = _cn_base()
    news = {"title": "«Билайн» выставил офис за 1,05 млрд рублей", "url": "https://www.cnews.ru/bilajn",
            "draft_id": "d-bee"}
    entry = card_news.sort_news(news, "gbee0001", "тот же адрес источника", base, [], "raw")
    assert entry["outcome"] == "same" and "уже в карточке" in entry["reason"]
    state = {}
    card_news.register(state, entry)
    assert state["decided_raw"]["d-bee"] == "enrich:gbee0001"
    assert state["auto_drop_reasons"]["d-bee"] == entry["reason"]


def test_card_news_changed_stake_is_read_not_dropped_as_a_repeat():
    """28 декабря 2026: «Альфа-банк увеличил долю в «Медси» почти в полтора раза»
    снята повтором октябрьской карточки — числа в заголовке нет, а факт новый."""
    import card_news
    from datetime import timedelta
    base = {"companies": {}, "merged": {}, "deals": [
        {"id": "gmed0001", "date": "2026-10-13", "title": "Альфа-Банк купил долю в «Медси»",
         "buyer_name": "Альфа-Банк", "asset": "доля в АО «Группа компаний «Медси»»", "status": "Закрыта",
         "type": "M&A", "src": [["Коммерсантъ", "https://www.kommersant.ru/doc/9025051"]], "eco": {}, "law": {"adv": []}}]}
    news = {"title": "Альфа-банк увеличил долю в сети клиник «Медси» почти в полтора раза",
            "url": "https://www.rbc.ru/medsi", "date": "2026-12-28", "draft_id": "d-med"}
    entry = card_news.sort_news(news, "gmed0001", "похожий заголовок", base, [], "raw")
    assert entry["outcome"] == "read" and entry["stake_move"]
    late = datetime_utc("2026-12-30") + timedelta(days=400)
    assert card_news.escalate(entry, late) and entry["outcome"] == "new_deal"
    repeat = dict(news, title="Альфа-банк купил долю в сети клиник «Медси»")
    assert card_news.sort_news(repeat, "gmed0001", "похожий заголовок", base, [], "raw")["outcome"] == "same"
    base["deals"][0]["events"] = [{"date": "2026-12-28", "title": "Банк увеличил долю", "note": ""}]
    assert card_news.sort_news(news, "gmed0001", "похожий заголовок", base, [], "raw")["outcome"] == "same"


def test_card_news_wrong_card_goes_the_new_deal_way():
    """DDX/Vesper (6 ноября 2026): ворота привязали две новости о покупке
    здания структурой DDX к карточке офиса «Билайна» по общим словам
    («здание в центре Москвы»), а ту карточку позже слили — сделка не дошла
    никуда. Признаки ошибки: карточки нет, или общие только общие слова."""
    import card_news
    base = _cn_base()
    ddx = {"title": "Структуры сети фитнес-клубов DDX приобрели здание в центре Москвы",
           "url": "https://www.kommersant.ru/doc/9008598", "date": "2026-11-05"}
    weak = card_news.sort_news(ddx, "gbee0001", "общие слова заголовка: 3", base, [], "enrich")
    assert weak["outcome"] == "new_deal" and "общие только общие слова" in weak["reason"]
    gone = card_news.sort_news(ddx, "gnone0001", "название в кавычках и сумма", base, [], "enrich")
    assert gone["outcome"] == "new_deal" and "нет ни в базе, ни в очереди" in gone["reason"]
    # обычный путь — ворота: черновик из записи новости, пока она свежая
    state = {}
    card_news.register(state, weak)
    drafts = card_news.rerouted_drafts(state, {}, base["deals"], now=datetime_utc("2026-11-06"))
    assert [d["draft_id"] for d in drafts] == [weak["id"]] and drafts[0]["title"] == ddx["title"]
    assert drafts[0]["src"][0][1] == ddx["url"]
    # карточка по этой новости уже собрана — в ворота второй раз не идет
    carded = base["deals"] + [{"id": "gddx0001", "src": [["Ъ", ddx["url"]]]}]
    assert card_news.rerouted_drafts(state, {}, carded, now=datetime_utc("2026-11-06")) == []
    # давняя — не в ворота (карточки о давних сделках без чтения), а агенту
    assert card_news.rerouted_drafts(state, {}, base["deals"], now=datetime_utc("2026-12-31")) == []
    _reads, old_new, _stages = card_news.queue(state, now=datetime_utc("2026-12-31"))
    assert [e["id"] for e in old_new] == [weak["id"]]


def test_card_news_follows_a_merged_card_and_a_stale_same_url():
    """Слитая карточка живет под номером той, в которую ее слили; «тот же адрес
    источника», которого в карточке больше нет, — уже не сильное совпадение
    («Софтэкс»/Western Union висел на карточке Metro по адресу общего указа)."""
    import card_news
    base = _cn_base()
    entry = card_news.sort_news(NSP_POST, "gold0001", "общие слова заголовка: 3", base, [], "enrich")
    assert entry["deal_id"] == "gsel0001" and entry["outcome"] == "apply"
    softex = {"title": "«Софтэкс» получил разрешение на покупку российской «дочки» Western Union",
              "url": "https://www.interfax.ru/business/1048850"}
    stale = card_news.sort_news(softex, "gbee0001", "тот же адрес источника", base, [], "enrich")
    assert stale["outcome"] == "new_deal"


def test_card_news_rounded_sum_is_not_a_clash_but_another_number_is_read():
    """«1,3 млрд» против «1,318 млрд» и «42%» против «42,152%» — одна величина
    с разной точностью; другое число — расхождение, его читает агент, в базу
    оно само не идет."""
    import card_news
    assert card_news.same_money("6 млрд ₽", "6 082 198 500 ₽")
    assert card_news.same_money("1,3 млрд ₽", "1,318 млрд ₽")
    assert not card_news.same_money("3 млрд ₽", "5–6 млрд ₽ (по оценке)")
    assert card_news.same_share(42.0, [42.152]) and not card_news.same_share(51.0, [49.0])
    base = _cn_base()
    news = {"title": "Selectel купил M1Cloud за 3,1 млрд рублей", "url": "https://www.vedomosti.ru/sel"}
    entry = card_news.sort_news(news, "gsel0001", "совпали покупатель и предмет", base, [], "enrich")
    assert entry["outcome"] == "read" and "сумма" in entry["reason"]
    same = card_news.sort_news(dict(news, title="Selectel купил M1Cloud за 2,6 млрд рублей",
                                    url="https://www.vedomosti.ru/sel2"),
                               "gsel0001", "совпали покупатель и предмет", base, [], "enrich")
    assert same["outcome"] == "same"


def test_card_news_weak_match_without_facts_waits_for_reading_and_reading_is_checked():
    """Слабое совпадение без новых фактов — не решение механики: статью читает
    агент в рутине притока. Его ответ проходит ту же проверку цитаты, что
    review.py: цитаты нет в тексте — ответ не принят целиком."""
    import card_news
    base = _cn_base()
    news = {"title": "Selectel рассказал о планах после покупки M1Cloud", "url": "https://www.cnews.ru/sel-plans",
            "summary": "Команда M1Cloud останется в компании. Консультантом покупателя выступил Альфа-Банк."}
    entry = card_news.sort_news(news, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    assert entry["outcome"] == "read", entry
    state = {}
    card_news.register(state, entry)
    reads, _old, _st = card_news.queue(state)
    assert [e["id"] for e in reads] == [entry["id"]]
    bad = [{"id": entry["id"], "outcome": "offer", "reason": "консультант покупателя",
            "facts": [{"field": "law.adv", "value": "Альфа-Банк", "role": "Финансовый консультант покупателя",
                       "quote": "Альфа-Банк консультировал Selectel"}]}]
    problems = card_news.check_answer(bad, state, base, texts=[])
    assert any("цитаты нет" in p for p in problems[entry["id"]])
    good = [{"id": entry["id"], "outcome": "offer", "reason": "консультант покупателя",
             "doubt": "в статье не сказано, что это та же покупка",
             "facts": [{"field": "law.adv", "value": "Альфа-Банк", "role": "Финансовый консультант покупателя",
                        "quote": "Консультантом покупателя выступил Альфа-Банк."}]}]
    # offer без сомнения — отказ: та же сделка и факт в статье вносятся сами (apply)
    no_doubt = [dict(good[0], doubt="")]
    assert any("offer без сомнения" in p for p in card_news.check_answer(no_doubt, state, base, texts=[])[entry["id"]])
    assert card_news.check_answer(good, state, base, texts=[]) == {}
    card_news.apply_answer(good, state)
    got = state["card_news"][entry["id"]]
    assert got["outcome"] == "offer" and got["read_by"] == "agent"
    assert [f["field"] for f in got["facts"]] == ["law.adv", "src"]
    assert "Что увидели при чтении" in card_news.offer_message(got)
    assert "Почему спрашиваем: в статье не сказано" in card_news.offer_message(got)
    same = [{"id": entry["id"], "outcome": "same", "reason": "пересказ той же новости"}]
    card_news.apply_answer(same, state)
    assert state["card_news"][entry["id"]]["outcome"] == "same"


def test_card_news_stage_offer_and_applying_add_and_stage():
    """Новость об этапе — кнопка «Новый этап сделки»; «Добавить» вносит факты
    с цитатой и источник, этап — только по «Новому этапу». Ответ владельцу
    говорит «добавлено» только о том, что правда дошло до карточки."""
    import card_news
    base = _cn_base()
    news = {"title": "«ВИМ Инвестиции» закрыли сделку по покупке 42% Swordfish Security",
            "summary": "BIRCH консультировала «ВИМ Инвестиции» в сделке по приобретению доли в Swordfish Security.",
            "url": "https://t.me/LawFirms/12001", "date": "2026-11-06"}
    entry = card_news.sort_news(news, "gswo0001", "совпали покупатель и предмет", base, [], "enrich")
    assert entry["outcome"] == "offer"
    fields = {f["field"] for f in entry["facts"]}
    assert {"law.adv", "stage", "stake_acquired", "src"} <= fields, fields
    keys = [b["callback_data"] for row in card_news.offer_keyboard(entry)["inline_keyboard"] for b in row]
    assert "mod:%s:stage" % entry["id"] in keys
    assert "Новый этап сделки" in card_news.offer_message(entry)

    plain = json.loads(json.dumps(base))
    done, failed, where = card_news.apply_offer(json.loads(json.dumps(entry)), "card_add", plain, {"cards": []})
    card = plain["deals"][2]
    assert where == "base" and not failed, failed
    assert card["law"]["adv"][0][1] == "BIRCH" and card["law"]["adv"][0][0].startswith("Юридический консультант")
    assert card["stake_acquired"] == 42.0 and card["eco"]["share"] == "42%"
    assert news["url"] in card_news.card_urls(card)
    assert card["status"] == "Подписана" and not card.get("events")       # этап — только по своей кнопке
    text = card_news.closure_text(entry, card, done, failed, where)
    assert "добавлено" in text and "BIRCH" in text and "источник встал в список" in text

    staged = json.loads(json.dumps(base))
    card_news.apply_offer(json.loads(json.dumps(entry)), "card_stage", staged, {"cards": []})
    card = staged["deals"][2]
    assert card["status"] == "Закрыта"
    assert [e["kind"] for e in card["events"]] == ["signed", "closed"]     # прежний этап не теряется

    gone = card_news.apply_offer(json.loads(json.dumps(entry)), "card_add", {"deals": [], "companies": {}},
                                 {"cards": []})
    assert gone[0] == [] and gone[2] is None
    text = card_news.closure_text(entry, None, gone[0], gone[1], None)
    assert "ничего не добавлено" in text and "BIRCH" not in text


def test_console_offer_buttons_are_routed_as_their_own_verdicts():
    """Кнопки предложения — свои вердикты, не take/drop: старые кнопки сырья
    работают как раньше."""
    src = (ROOT / "app" / "console.py").read_text(encoding="utf-8")
    assert "take|drop|edit|add|stage|other" in src
    assert '"add": "card_add", "stage": "card_stage", "other": "card_other"' in src
    import card_news
    assert set(card_news.OFFER_VERDICTS) == {"card_add", "card_stage", "card_other"}


def test_approve_applies_offer_decisions_and_answers_after_push(tmp_path, monkeypatch):
    """«Добавить в карточку» пишет факт в карточку базы, «Это другая сделка»
    собирает карточку в очередь тем же путем, что «в работу»; решение по
    предложению, которого нет в памяти, сайту остается живым. Ответ владельцу
    ждет `--consume` — после push."""
    import approve, promote, card_news
    base = _cn_base()
    entry = card_news.sort_news(NSP_DOUBT, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    assert entry["outcome"] == "offer"
    other_news = {"title": "Структуры сети фитнес-клубов DDX приобрели здание в центре Москвы",
                  "url": "https://www.kommersant.ru/doc/9008598", "date": "2026-11-05"}
    other = card_news.sort_news(other_news, "gsel0001", "совпали покупатель и предмет", base, [], "enrich")
    other.update(outcome="offer", sent_at="2026-11-06T10:00:00+00:00")
    state = {"decided_raw": {}, "raw_titles": {}, "card_news": {entry["id"]: entry, other["id"]: other}}
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}, ensure_ascii=False), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    st = tmp_path / "state.json"
    st.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    consume_file = tmp_path / "consume_pending.json"
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)
    decisions = [{"id": 1, "deal_id": entry["id"], "verdict": "card_add", "edited_text": None},
                 {"id": 2, "deal_id": other["id"], "verdict": "card_other", "edited_text": None},
                 {"id": 3, "deal_id": "d00000000", "verdict": "card_add", "edited_text": None}]
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(consume_file))
    monkeypatch.setattr(approve, "fetch_decisions", lambda: (decisions, ("https://example.test", "t")))
    monkeypatch.setattr(promote, "STATE", str(st))
    import send_drafts
    monkeypatch.setattr(send_drafts, "main", lambda **k: 0)          # без рассылки
    approve.main(write=True)
    card = next(d for d in json.loads(data.read_text(encoding="utf-8"))["deals"] if d["id"] == "gsel0001")
    assert [r[1] for r in card["law"]["adv"]] == ["NSP"]               # заглушка «Не раскрывались» снята
    assert NSP_POST["url"] in card_news.card_urls(card)
    cards = json.loads(pending.read_text(encoding="utf-8"))["cards"]
    assert [c["title"] for c in cards] == [other_news["title"]]
    saved_state = json.loads(st.read_text(encoding="utf-8"))
    assert saved_state["card_news"][entry["id"]]["outcome"] == "decided"
    assert saved_state["decided_raw"][other["id"]] == "take"
    saved = json.loads(consume_file.read_text(encoding="utf-8"))
    assert sorted(saved["ids"]) == [1, 2]                              # решение без записи — сайту живым
    assert any("NSP" in a and "добавлено" in a for a in saved["answers"])
    assert any("отдельную карточку" in a for a in saved["answers"])


def test_send_drafts_sends_an_offer_once_and_remembers_it(monkeypatch, tmp_path):
    """Предложение уходит в консоль одним сообщением с кнопками и больше не
    повторяется: отметка `sent_at` у записи и память показа на сайте."""
    import send_drafts, card_news
    base = _cn_base()
    entry = card_news.sort_news(NSP_DOUBT, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    state = {"decided_raw": {}, "sent_raw": [], "raw_titles": {}, "card_news": {entry["id"]: entry}}
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}), encoding="utf-8")
    monkeypatch.setattr(send_drafts, "DATA", str(data))
    monkeypatch.setattr(send_drafts, "PENDING", str(pending))
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: {})
    recorded = []
    monkeypatch.setattr(send_drafts, "record_shown", lambda cards=(), raw=(): recorded.extend(raw))
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": []})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: state)
    monkeypatch.setattr(send_drafts.promote, "save_state", lambda s: None)
    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["111"])
    sent = []
    monkeypatch.setattr(send_drafts, "send_one", lambda c, t, chat, text, kb, thread=None, html=False:
                        sent.append((text, kb)) or True)
    monkeypatch.setattr(send_drafts.time, "sleep", lambda s: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    send_drafts.main(write=True)
    assert len(sent) == 1 and sent[0][0].startswith("🧩 [дополнение %s]" % entry["id"])
    assert state["card_news"][entry["id"]]["sent_at"]
    assert recorded == ["offer:%s" % entry["id"]]
    sent.clear()
    send_drafts.main(write=True)
    assert sent == []


def test_enrich_gives_every_unapplied_news_an_outcome(monkeypatch, tmp_path):
    """hold/*-enrich.json перестает быть ящиком: у каждой записи — исход и
    причина, а предложения и обычный путь новой сделки попадают в память
    (moderation_state.json). Новость, источник которой уже в карточке, снята."""
    import enrich, promote
    from datetime import datetime, timezone
    base = _cn_base()
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    triage_dir = tmp_path / "triage"
    triage_dir.mkdir()
    items = [dict(NSP_POST, verdict="enrich:gsel0001", why="общие слова заголовка: 3"),
             {"title": "Структуры сети фитнес-клубов DDX приобрели здание в центре Москвы",
              "url": "https://www.kommersant.ru/doc/9008598", "date": day,
              "verdict": "enrich:gbee0001", "why": "общие слова заголовка: 3"},
             {"title": "«Билайн» продает свой офис", "url": "https://www.cnews.ru/bilajn", "date": day,
              "verdict": "enrich:gbee0001", "why": "тот же адрес источника"}]
    (triage_dir / (day + ".json")).write_text(json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    st = tmp_path / "state.json"
    st.write_text(json.dumps({}), encoding="utf-8")
    monkeypatch.setattr(enrich, "DATA", str(data))
    monkeypatch.setattr(enrich, "TRIAGE", str(triage_dir))
    monkeypatch.setattr(enrich, "HOLD", str(tmp_path / "hold"))
    monkeypatch.setattr(enrich, "UPDATES", str(tmp_path / "updates"))
    monkeypatch.setattr(promote, "STATE", str(st))
    monkeypatch.setattr(promote, "load_pending", lambda: {"cards": []})
    enrich.main(["--write"])
    log = json.loads((tmp_path / "hold" / (day + "-enrich.json")).read_text(encoding="utf-8"))["items"]
    outcomes = {i["news"]: i["outcome"] for i in log}
    assert outcomes == {NSP_POST["url"]: "apply", items[1]["url"]: "new_deal"}, outcomes
    assert all(i["reasons"][0] for i in log)
    book = json.loads(st.read_text(encoding="utf-8"))["card_news"]
    # пост NSP о той же сделке внесен сам, тем же прогоном (7 ноября 2026)
    assert {e["outcome"] for e in book.values()} == {"decided", "new_deal"}
    assert {e.get("decision") for e in book.values()} >= {"card_auto"}
    card = next(d for d in json.loads(data.read_text(encoding="utf-8"))["deals"] if d["id"] == "gsel0001")
    assert [r[1] for r in card["law"]["adv"]] == ["NSP"] and NSP_POST["url"] in card_news_urls(card)
    # агрегатор рядом с первоисточником (ComNews) — не видимым источником
    assert NSP_POST["url"] not in [s[1] for s in card["src"]]
    assert NSP_POST["url"] in [s[1] for s in card["discovery_src"]]


def card_news_urls(card):
    import card_news
    return card_news.card_urls(card)


def _kosino_base():
    """Торговый центр «Город Косино» (7 ноября 2026) и офис «Открытия» у RWB."""
    return {
        "companies": {"afkap": {"name": "Афкап"}, "gpbi": {"name": "Газпромбанк-инвест"},
                      "kosino": {"name": "Город Косино"}, "rwb": {"name": "Wildberries & Russ"},
                      "bm": {"name": "БМ-банк"}},
        "deals": [
            {"id": "gkos0001", "date": "2026-09-04", "title": "«Газпромбанк-инвест» продал торговый центр «Город Косино»",
             "buyer": "afkap", "seller": "«Газпромбанк-инвест»", "seller_id": "gpbi", "target": "kosino",
             "asset": "торговый центр «Город Косино»", "status": "Закрыта", "type": "M&A",
             "src": [["Ведомости", "https://www.vedomosti.ru/kosino"]], "eco": {}, "law": {"adv": []}},
            {"id": "grwb0001", "date": "2026-08-07", "title": "Wildberries и Russ (RWB) выкупили офис «Открытия» у ВТБ",
             "buyer": "rwb", "seller": "БМ-банк (входит в ВТБ)", "seller_id": "bm",
             "asset": "бывший офис банка «Открытие»", "status": "Закрыта", "type": "M&A",
             "sum": "7,7–13,5 млрд ₽ (по оценке)",
             "src": [["РБК", "https://www.rbc.ru/rwb-office"]], "eco": {}, "law": {"adv": []}},
        ]}


KOSINO = {"title": "Азербайджанский предприниматель выкупил торговый центр «Город Косино» в Москве. "
                   "Сделку оценили в 10 млрд рублей",
          "url": "https://www.tadviser.ru/a/972280", "date": "2026-10-13"}
WB_BANK = {"title": "ВТБ перенес покупку 5% WB Банка на сентябрь ВТБ сохраняет планы по приобретению "
                    "миноритарной доли в WB Банке и других финтех-активах объединенной компании "
                    "Wildberries & Russ (RWB)",
           "url": "https://t.me/dealsma/7339", "date": "2026-09-08"}


def test_card_news_same_deal_is_applied_by_itself_and_only_doubt_goes_to_console(monkeypatch, tmp_path):
    """Владелец, 7 ноября 2026: «Блин зачем ты это предлагаешь? Ты бы и сам по
    ним легко понял… Тут только wb вообще не то». «Город Косино» — та же сделка
    (название предмета в кавычках, месяц спустя): сумма с цитатой и источник
    вносятся сами, в консоль ничего. Покупка ВТБ 5% WB Банка у карточки офиса
    «Открытия» — стороны общие, предмета нет: это и только это — предложение.
    Вышедший пост о «Городе Косино» правится тем механизмом, что уже есть."""
    import send_drafts, card_news
    sys.path.insert(0, str(ROOT / "pipeline" / "publish"))
    import send_telegram
    base = _kosino_base()
    sure = card_news.sort_news(KOSINO, "gkos0001", "общее название в кавычках и общие слова: 2", base, [], "enrich")
    doubt = card_news.sort_news(WB_BANK, "grwb0001", "общие слова заголовка: 4", base, [], "enrich")
    assert sure["outcome"] == "apply" and [f["field"] for f in sure["facts"]] == ["src", "sum"], sure
    assert doubt["outcome"] == "offer" and "не уверены" in doubt["doubt"], doubt
    post_state = {}
    send_telegram.card_changes_since_post(base["deals"], {"gkos0001": 101}, {}, post_state)   # пост вышел
    state = {"decided_raw": {}, "sent_raw": [], "raw_titles": {},
             "card_news": {sure["id"]: sure, doubt["id"]: doubt}}
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}), encoding="utf-8")
    monkeypatch.setattr(send_drafts, "DATA", str(data))
    monkeypatch.setattr(send_drafts, "PENDING", str(pending))
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: {})
    monkeypatch.setattr(send_drafts, "record_shown", lambda cards=(), raw=(): None)
    monkeypatch.setattr(send_drafts.promote, "load_pending", lambda: {"cards": []})
    monkeypatch.setattr(send_drafts.promote, "load_state", lambda: state)
    monkeypatch.setattr(send_drafts.promote, "save_state", lambda s: None)
    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["111"])
    sent = []
    monkeypatch.setattr(send_drafts, "send_one", lambda c, t, chat, text, kb, thread=None, html=False:
                        sent.append(text) or True)
    monkeypatch.setattr(send_drafts.time, "sleep", lambda s: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    send_drafts.main(write=True)
    assert len(sent) == 1 and sent[0].startswith("🧩 [дополнение %s]" % doubt["id"])     # только WB
    assert "Почему спрашиваем" in sent[0] and "Город Косино" not in sent[0]
    deals = {d["id"]: d for d in json.loads(data.read_text(encoding="utf-8"))["deals"]}
    kos = deals["gkos0001"]
    assert kos["sum"] == "10 млрд ₽ (по оценке)" and KOSINO["url"] in card_news.card_urls(kos)
    rwb = {k: v for k, v in deals["grwb0001"].items() if k != "facts"}               # facts — пересчет витрины
    assert rwb == base["deals"][1]                                                     # чужая карточка не тронута
    got = state["card_news"][sure["id"]]
    assert got["outcome"] == "decided" and got["decision"] == "card_auto" and got["decided_by"] == "mechanics"
    assert state["decided_raw"][sure["id"]] == "enrich:gkos0001"
    # пост о той же сделке правится существующим механизмом: «добавлена сумма»
    changed = send_telegram.card_changes_since_post(list(deals.values()), {"gkos0001": 101}, {}, post_state)
    assert any("сумма" in c for c in changed.get("gkos0001") or []), changed
    sent.clear()
    send_drafts.main(write=True)                                                       # второй прогон — тишина
    assert sent == [] and json.loads(data.read_text(encoding="utf-8"))["deals"][0]["sum"] == "10 млрд ₽ (по оценке)"


def test_card_news_sure_fact_without_its_quote_is_not_applied(tmp_path):
    """Уверенность в сделке не заменяет цитату: факта нет дословно в тексте
    новости — карточка не меняется вовсе (ни сумма, ни источник), новость
    уходит на чтение агенту."""
    import card_news
    base = _kosino_base()
    entry = card_news.sort_news(KOSINO, "gkos0001", "общее название в кавычках", base, [], "enrich")
    assert entry["outcome"] == "apply"
    for f in entry["facts"]:
        if f["field"] == "sum":
            f["quote"] = "Сделку оценили в 12 млрд рублей"
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    state = {"card_news": {entry["id"]: entry}}
    out = card_news.apply_ready(state=state, pending={"cards": []}, data_path=str(data))
    assert out and out[0][1] is None
    assert json.loads(data.read_text(encoding="utf-8")) == base                       # база не тронута
    got = state["card_news"][entry["id"]]
    assert got["outcome"] == "read" and "цитаты нет" in got["reason"]
    reads, _o, _s = card_news.queue(state)
    assert [e["id"] for e in reads] == [entry["id"]]


def test_card_news_agent_answer_apply_goes_into_the_card(tmp_path, monkeypatch):
    """Шаг 13а: агент прочитал статью — та же сделка (стороны и предмет те же),
    факт дословно в статье — ответ `apply`, вносится тем же `--apply --write`.
    Этап сам не вносится (двигает статус и зовет пост) — только offer."""
    import card_news, promote
    base = _cn_base()
    news = {"title": "Selectel рассказал о планах после покупки M1Cloud", "url": "https://www.cnews.ru/sel-plans",
            "summary": "Команда M1Cloud останется в компании. Консультантом покупателя выступил Альфа-Банк."}
    entry = card_news.sort_news(news, "gsel0001", "общие слова заголовка: 3", base, [], "enrich")
    assert entry["outcome"] == "read"
    state = {"card_news": {entry["id"]: entry}}
    fact = {"field": "law.adv", "value": "Альфа-Банк", "role": "Финансовый консультант покупателя",
            "quote": "Консультантом покупателя выступил Альфа-Банк."}
    stage = [{"id": entry["id"], "outcome": "apply", "reason": "те же Selectel и M1Cloud",
              "facts": [fact, {"field": "stage", "value": "closed", "quote": "после покупки M1Cloud"}]}]
    assert any("само не вносится" in p for p in card_news.check_answer(stage, state, base, texts=[])[entry["id"]])
    answer = [{"id": entry["id"], "outcome": "apply", "reason": "те же Selectel и M1Cloud", "facts": [fact]}]
    assert card_news.check_answer(answer, state, base, texts=[]) == {}
    card_news.apply_answer(answer, state)
    data = tmp_path / "deals.json"
    data.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    card_news.apply_ready(state=state, pending={"cards": []}, data_path=str(data))
    card = json.loads(data.read_text(encoding="utf-8"))["deals"][0]
    assert [r[1] for r in card["law"]["adv"]] == ["Альфа-Банк"] and news["url"] in card_news.card_urls(card)
    got = state["card_news"][entry["id"]]
    assert got["outcome"] == "decided" and got["decided_by"] == "agent"
    assert card_news.plan_offers(state, base) == []                                  # в консоль ничего


def test_acceptance_self_check_passes():
    """accept_card.py падает до чтения карточек, если не проходит собственная
    самопроверка (6 ноября 2026: стандарт заголовков отверг пример внутри
    самопроверки — и приемка встала у всех рутин)."""
    import accept_card
    accept_card._self_check()


def test_reread_holds_the_stamp_on_a_title_off_the_standard():
    """Владелец, 6 ноября 2026: заголовок переписывается в вычитке, вместе с
    остальными полями, а не отдельной партией. Досье вычитки показывает находку
    `title_standard` с «!», и отметка без исправления не ставится."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('reread_queue_t', 'pipeline/reread_queue.py')
    rq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rq)
    data = {"deals": [], "companies": {}, "telegram_posts": {"gr1": 5}}
    card = {"id": "gr1", "type": "M&A", "status": "Закрыта", "title": "Сыктывкарский ЛПК выкупил «ПармаВуд»"}
    assert "title_standard" in [c for c, _t in rq._findings(card, data)]
    assert "title_standard" in rq.BLOCKING
    good = dict(card, title="Сыктывкарский ЛПК купил лесозаготовителя «ПармаВуд»")
    assert "title_standard" not in [c for c, _t in rq._findings(good, data)]


def test_reread_needs_every_card_source_opened_or_named_unavailable():
    """Владелец, 18 ноября 2026: вычитка не снимает факты из источника, который не открыла.
    Отметка не ставится, пока каждый адрес из src не открыт или не назван недоступным."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('reread_queue_s', 'pipeline/reread_queue.py')
    rq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rq)
    card = {"id": "gS1", "type": "M&A", "status": "Закрыта", "title": "А купил Б",
            "src": [["Коммерсантъ", "https://k.ru/1"], ["Ведомости", "https://v.ru/2"]]}
    data = {"deals": [card], "companies": {}}
    ans = {"id": "gS1", "sources_opened": ["https://k.ru/1"], "fields": {}, "general": {}, "verdict": "ok"}
    assert any("не открыты" in b and "https://v.ru/2" in b for b in rq.check(ans, card, data))
    ans["sources_unavailable"] = {"https://v.ru/2": "платный доступ, копии в других изданиях нет"}
    assert not any("не открыты" in b for b in rq.check(ans, card, data))


def test_acceptance_needs_registry_owners_for_a_russian_llc_even_with_seller():
    """Владелец, 18 ноября 2026: историю собственников проверять при создании карточки.
    Продавец из статьи реестр не заменяет — находка держит штамп до checked.registry_owners."""
    import accept_card
    card = {"id": "gR1", "type": "M&A", "status": "Закрыта", "title": "А купил 100% ООО «Бета»",
            "seller": "Иван Петров", "asset": "100% долей в ООО «Бета»"}
    assert "registry_owners_unchecked" in [c for c, _t in accept_card.findings(card, {"companies": {}})]
    card["accepted_notes"] = {"checked": {"registry_owners": "история участников ЕГРЮЛ (datanewton): Петров 100% → А"}}
    assert "registry_owners_unchecked" not in [c for c, _t in accept_card.findings(card, {"companies": {}})]


def test_reread_title_fix_does_not_rewrite_the_channel_post():
    """Вычитка пост в канале не переписывает: заголовок, исправленный по стандарту,
    обновляет снимок поста, и публикация не правит вышедший пост (6 ноября 2026)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('reread_queue_p', 'pipeline/reread_queue.py')
    rq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rq)
    import send_telegram
    card = {"id": "gP1", "title": "«Росатом» купил 51% группы «Дело»", "status": "Закрыта", "sum": "1 млрд ₽"}
    state = {"gP1": dict(send_telegram.post_snapshot(card), title="«Росатом» завершил выкуп 51% «Дела»")}
    data = {"deals": [card], "telegram_post_state": state}
    assert rq.keep_post_title(data, card) is True
    assert send_telegram.card_changes_since_post([card], {"gP1": 7}, {}, state) == {}


def test_central_bank_currency_purchase_is_not_a_deal():
    """Ежедневная валютная операция ЦБ «на внутреннем рынке» — не сделка.

    2 ноября 2026 она третий раз прошла ворота новой карточкой (g162e3085;
    known_issues/intake.md): «купил» и сумма в рублях проходят положительные
    признаки. Держит фраза «<валюта> на внутреннем рынке», а покупка
    компании «на внутреннем рынке» остается сделкой.
    """
    assert not classify.looks_like_deal(
        "ЦБ РФ с 30 октября купил юаней на внутреннем рынке на 12,1 млрд рублей")
    assert not classify.looks_like_deal(
        "Банк России продаст валюту на внутреннем рынке на 4,5 млрд рублей в день")
    assert classify.looks_like_deal(
        "Сбербанк купил 100% банка, работающего на внутреннем рынке")


def test_to_card_puts_the_sum_in_the_economist_too():
    """Сумма черновика — и на «Обзоре», и в «Экономисте» (бэклог E12).

    До 7 ноября 2026 `to_card` писал только `sum`, а `eco.sum` оставался
    «—»: цена торгов пять раз за неделю роняла полный pytest при выпуске
    постов (test_audit_queue::test_the_sum_on_the_overview_is_the_sum_in_the_economist).
    Без суммы «Экономист» остается заглушкой, а не выдумывается.
    """
    import promote
    base = {"date": "2026-11-05", "title": "Имущество «Садов Бештау» продано с торгов",
            "src": [["источник", "https://example.invalid/z"]]}
    card = promote.to_card(dict(base, sum="247 млн ₽"), "gtest0003")
    assert card["sum"] == card["eco"]["sum"] == "247 млн ₽"
    empty = promote.to_card(dict(base, sum="—"), "gtest0004")
    assert "sum" not in empty and empty["eco"]["sum"] == "—"


def test_console_line_about_no_post_names_the_same_age_limit_as_the_channel():
    """Строка «поста не будет» называет тот же порог, что применяет канал.

    Аудит 1 ноября 2026 (бэклог D5): строка всегда писала «не старше 30 дней»,
    а `format_post.is_fresh` для свежей карточки притока пускает сделку до 180
    дней от ее даты. Старая архивная карточка — по-прежнему 30.
    """
    import send_drafts
    from datetime import timedelta
    today = date.today()
    ingest = {"id": "gtest0005", "from_ingest": True, "added": today.isoformat(),
              "date": (today - timedelta(days=200)).isoformat()}
    assert not format_post.is_fresh(ingest)
    assert "не старше 180 дней" in send_drafts._channel_gate_line(ingest)
    archive = {"id": "gtest0006", "date": (today - timedelta(days=45)).isoformat()}
    assert not format_post.is_fresh(archive)
    assert "не старше 30 дней" in send_drafts._channel_gate_line(archive)


def test_owner_can_send_a_realty_post_to_both_channels():
    """Владелец, 7 ноября 2026: пост «Сезона» (сумма не раскрыта) — «и в недвижимости
    и в основном». `post_channels` в карточке главнее правила суммы."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'pipeline', 'publish'))
    import channels
    deal = {'ind': 'Недвижимость', 'status': 'Закрыта', 'sum': 'Не раскрыта'}
    assert channels.channels_for(deal) == (channels.REALTY,)
    deal['post_channels'] = ['realty', 'main']
    assert channels.channels_for(deal) == (channels.MAIN, channels.REALTY)
    assert 'ОБА КАНАЛА' in channels.destination(deal)
    assert channels.channels_for(deal, realty_known=False) == (channels.MAIN,)


# --- комментарии читателей не попадают в сохраненный текст статьи (A30, 7 ноября 2026) ---

COMMENT_FIXTURES = ROOT / "pipeline" / "fixtures" / "comments"


@pytest.mark.parametrize("name, body, comments", [
    # 93.ru и вся сеть (fontanka, e1, 74, ngs, ufa1, 161): «Читайте также»
    # стоит ПОСРЕДИ статьи — абзац после него тоже статья.
    ("93ru.html",
     ["уже 15 лет стоит недостроенным здание", "ООО «Кубаньагроторг»",
      "Читайте также", "спустя 5 лет решение отменили", "130 млн рублей",
      "Ctrl+Enter", "Дожди и похолодание"],
     ["первышов", "Читать все комментарии", "Гость 26 октября"]),
    # Абирег — сам случай g004a92b7: «Грин парк» только в комментарии.
    ("abireg_118131.html",
     ["учебные корпуса и общежития ВГТУ", "136,96 млн рублей", "Выходные данные"],
     ["Грин парк", "Юдинков", "Подпись под комментарием", "Ваш комментарий"]),
    ("bnkomi.html",
     ["Сумма сделки составила 15 млрд рублей", "Материалы по теме"],
     ["крепостными", "Безработный шахтер", "Ответить", "вежливость и уважение"]),
    ("ura.html",
     ["Ему перешло 50% долей", "Ксения Фикс", "Умерла актриса"],
     ["Свердловской области построят", "Светлана", "Ответить"]),
    ("chelny.html",
     ["Сделка закрыта в июне", "Артемия Лебедева", "Другая новость"],
     ["зачем это всем знать", "Татарин", "Ответить"]),
])
def test_article_text_drops_reader_comments(name, body, comments):
    """`fetch_article_texts.article_text()` вырезает блок комментариев по
    разметке страницы, а тело статьи оставляет целиком. Карточка g004a92b7
    получила «Грин парк» из читательского комментария под статьей Абирега:
    проверка цитат ищет подстроку во всем тексте страницы и не знает, где
    кончилась статья."""
    import fetch_article_texts as articles
    text = articles.article_text((COMMENT_FIXTURES / name).read_text(encoding="utf-8"))
    for piece in body:
        assert piece in text, "%s: пропал кусок статьи %r" % (name, piece)
    for piece in comments:
        assert piece not in text, "%s: в тексте остался комментарий %r" % (name, piece)


def test_comment_markup_keeps_expert_comment_and_page_wrappers():
    """Одинокое `comment` и `expert-comment` — врезка эксперта, это статья;
    `has-comments` на `<article>` — признак, а не блок; `correspondent` —
    подпись автора (в нем есть буквы «respond»)."""
    import fetch_article_texts as articles
    page = ('<html><body class="page comments-open"><article class="post has-comments">'
            '<p>Сделка закрыта в октябре.</p>'
            '<div class="expert-comment"><p>Партнер фирмы: цена выше рынка.</p></div>'
            '<div class="comment"><p>Аналитик: покупатель переплатил.</p></div>'
            '<span class="article__correspondent">Иван Петров</span>'
            + '<p>Еще абзац статьи.</p>' * 20 +
            '</article><div id="disqus_thread"><p>Читатель: все куплено</p></div>'
            '<div id="hypercomments_widget"><p>Читатель два</p></div>'
            '<div id="mc-container"><p>Читатель три</p></div>'
            '<div id="respond"><p>Оставить ответ</p></div></body></html>')
    text = articles.article_text(page)
    for piece in ("Сделка закрыта", "цена выше рынка", "покупатель переплатил", "Иван Петров"):
        assert piece in text
    for piece in ("все куплено", "Читатель два", "Читатель три", "Оставить ответ"):
        assert piece not in text


def test_article_text_without_comments_is_unchanged():
    """Страница без блока комментариев дает ровно прежний текст: правка не
    меняет кэш для остальных сайтов."""
    import fetch_article_texts as articles
    page = ('<html><head><style>p{}</style><script>var a="<div class=comments>"</script></head>'
            '<body><h1>Заголовок</h1><p>Компания &laquo;Ромашка&raquo; купила завод.</p>'
            + '<p>Абзац статьи без комментариев.</p>' * 15 + '</body></html>')
    raw = re.sub(r'<script\b.*?</script>|<style\b.*?</style>', ' ', page, flags=re.S | re.I)
    import html as html_lib
    old = re.sub(r'\s+', ' ', html_lib.unescape(re.sub(r'<[^>]+>', ' ', raw))).strip()
    assert articles.article_text(page) == old


def test_cut_comment_text_on_saved_text_without_markup():
    """`save_source.py` получает готовый текст (WebFetch), разметки нет: хвост
    режется по словам начала блока, но только после статьи. «Написать
    комментарий» под заголовком у старой «Фонтанки» — кнопка ДО статьи, и
    статья после нее остается."""
    from strip_comments import cut_comment_text
    article = "Компания купила завод за 1 млрд рублей. " * 40
    hearst = (article + "Увидели опечатку? Выделите фрагмент и нажмите Ctrl+Enter \n Комментарии 5 \n Гость \n"
              " 26 октября, 08:13 \n казалось бы, а при чем здесь первышов ))) \n +2 –0 \n Новости СМИ2")
    head, cut = cut_comment_text(hearst)
    assert "первышов" not in head and head.startswith(article.strip()[:200]) and cut > 0
    bnkomi = (article + "\n Комментарии (22) \n Добавить комментарий\n Имя * \n Сообщение * \n Ввп \n"
              " 26 марта 2026 г., 8:22:18\n Ответить \n Сказал будем национализировать все\n"
              " Игорь \n 26 марта 2026 г., 9:20:48\n Ответить \n Деньги любят тишину")
    head, _ = cut_comment_text(bnkomi)
    assert "национализировать" not in head and "Ввп" not in head and "1 млрд рублей" in head
    fontanka = ("Бизнес РБК: Компания купила производителя 30 сентября 2024, 19:22 14 814 "
                "Написать комментарий " + article + "О покупке сообщает РБК.")
    pad = "Меню сайта. " * 60
    head, cut = cut_comment_text(pad + fontanka)
    assert cut == 0, "кнопка «Написать комментарий» над статьей отрезала статью"
    ria = article + "Обсуждение закрыто. Участвовать в дискуссии можно в течение 24 часов. Вход на сайт"
    assert "Обсуждение закрыто" not in cut_comment_text(ria)[0]
    # метка в шапке, до статьи, — не начало комментариев
    head, cut = cut_comment_text("Обсуждение закрыто " + article)
    assert cut == 0


def test_save_source_drops_comment_tail(tmp_path):
    import save_source
    article = "Компания купила завод за 1 млрд рублей. " * 40
    text = article + "Комментарии Комментариев к материалу пока нет. Ваш комментарий Подпись"
    path = save_source.save("https://example.org/c", "Заголовок", text, day="2026-11-07", folder=str(tmp_path))
    saved = json.load(open(path, encoding="utf-8"))["items"][0]["summary"]
    assert "пока нет" not in saved and saved.endswith("1 млрд рублей.")


def test_an_edited_shown_card_is_reaccepted_reread_and_shown_again(tmp_path, monkeypatch):
    """Бэклог D7 (6 ноября 2026): заголовки «Островного», «Циана», Омска,
    «Хогвартса» (geddb685d) и «Сезона» (gfd435463) поправили ПОСЛЕ показа в
    консоли. Карточка оставалась «показанной»: приемка ее не брала, молчание
    выпустило бы новый текст, которого владелец не видел, а `--resend` молча
    не слал (после снятия отметок она «несвежая»). Теперь правка показанной —
    снова приемка, второе чтение и повторный показ с пометкой «поправили»;
    непримененный ответ владельца повторный показ держит."""
    from datetime import datetime, timedelta, timezone
    import accept_card
    import approve
    import promote
    import readiness
    import second_reading
    import send_drafts
    now = datetime.now(timezone.utc)
    comps = {"b1": {"name": "ООО «Ромашка»"}}
    card = {"id": "gd7", "title": "«Ромашка» купила «Лютик»", "date": FRESH_DATE, "status": "Закрыта",
            "type": "M&A", "reviewed": "2026-11-05", "accepted": "2026-11-05", "second_read": "2026-11-05",
            "buyer": "b1", "asset": "ООО «Лютик»", "eco": {"context": "Актив продан из-за долгов."}, "law": {},
            "src": [["Т", "https://t.example/d7"]], "draft_sent": True, "post_draft_sent": True,
            "post_preview": "старый пост", "pending_since": (now - timedelta(hours=30)).isoformat(timespec="seconds")}
    card["accepted_hash"] = card["second_read_hash"] = readiness.fingerprint(card, comps)
    assert readiness.state(card, comps) == "shown"
    posted = {"id": "gpub", "title": "«Мак» купил «Василек»", "reviewed": "2026-11-01", "accepted": "2026-11-01",
              "second_read": "2026-11-01", "src": [["Т", "https://t.example/p"]]}
    posted["accepted_hash"] = posted["second_read_hash"] = readiness.fingerprint(posted, comps)
    posted["title"] = "«Мак» купил 100% «Василька»"
    base = {"companies": comps, "deals": [posted], "telegram_posts": {"gpub": {"id": 1}}}

    card["title"] = "«Ромашка» купила 100% «Лютика»"          # правка показанной карточки
    # 1. Снова приемка: очередь берет, молчание не публикует, консоль молчит.
    assert readiness.state(card, comps) == "stale" and readiness.state(card) == "stale"
    assert [c["id"] for c in accept_card.queue(base, {"cards": [card]})] == ["gd7"], \
        "опубликованная карточка (есть в telegram_posts) идет своим путем — вычиткой"
    publish, _h, wait, _d = approve.plan_actions([card], [], now, comps)
    assert not publish and "переприемка" in wait[0][1]
    # 2. Приемка ставит штамп — текст, который видел владелец, запоминается.
    readiness.stamp_hash(card, "accepted", comps)
    assert card["shown_hash"] != readiness.fingerprint(card, comps)
    assert readiness.state(card, comps) == "unread2"
    assert [c["id"] for c in second_reading.queue(base, {"cards": [card]})] == ["gd7"]
    # 3. Второе чтение — карточка ждет повторного показа, молчание ее все еще не публикует.
    ok = {"id": "gd7", "fields": {f: "ok" for f in second_reading.filled_fields(card)},
          "general": {k: "ok" for k in second_reading.GENERAL_QUESTIONS}, "verdict": "ok"}
    assert second_reading.apply(ok, card, day="2026-11-07", comps=comps)[0] == "stamped"
    assert readiness.state(card, comps) == "reshow"
    publish, _h, wait, _d = approve.plan_actions([card], [], now, comps)
    assert not publish and wait
    assert [c["id"] for c in approve.dead_ends([card], comps)] == ["gd7"]

    # 4. send_drafts показывает заново — с пометкой; пока есть непримененный ответ — нет.
    pending_path, data_path = tmp_path / "pending.json", tmp_path / "deals.json"
    pending_path.write_text(json.dumps({"cards": [card]}, ensure_ascii=False), encoding="utf-8")
    data_path.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    state_path = tmp_path / "state.json"
    state_path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(send_drafts, "PENDING", str(pending_path))
    monkeypatch.setattr(send_drafts, "DATA", str(data_path))
    monkeypatch.setattr(promote, "PENDING", str(pending_path))
    monkeypatch.setattr(promote, "STATE", str(state_path))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["-100"])
    monkeypatch.setattr(send_drafts, "PAUSE", 0)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: None)
    monkeypatch.setattr(send_drafts, "record_shown", lambda **k: True)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts, "goes_to_channel", lambda c: True)
    monkeypatch.setattr(send_drafts.console_topics, "thread_id", lambda kind: None)
    monkeypatch.setattr(approve, "consume", lambda handle, ids: None)
    sent = []
    monkeypatch.setattr(send_drafts, "send_one",
                        lambda client, token, chat, text, kb, thread=None, html=False: sent.append(text) or True)
    monkeypatch.setattr(approve, "fetch_decisions", lambda: (
        [{"id": 9, "deal_id": "gd7", "verdict": "note", "created_at": "2026-11-07T08:00"}], ("site", "t")))
    send_drafts.main(write=True)
    assert sent == [], "показали заново поверх непримененного ответа («Медси»)"
    assert readiness.state(json.loads(pending_path.read_text(encoding="utf-8"))["cards"][0], comps) == "reshow"
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([], None))
    send_drafts.main(write=True)
    assert sent == [], "решения консоли не прочитаны — заново не показываем"
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([], ("site", "t")))
    send_drafts.main(write=True)
    assert len(sent) == 2, sent
    assert sent[0].startswith("🔁 ПОКАЗЫВАЕМ ЗАНОВО: карточку поправили") and "100%" in sent[0]
    after = json.loads(pending_path.read_text(encoding="utf-8"))["cards"][0]
    assert readiness.state(after, comps) == "shown"
    assert after["shown_hash"] == readiness.fingerprint(after, comps)
    assert after["pending_since"] > card["pending_since"], "сутки молчания — с нового показа"
    assert after["post_preview"] != "старый пост"
    send_drafts.main(write=True)
    assert len(sent) == 2, "второй раз не шлем"


def test_doubted_count_skips_raw_decided_by_title_and_batch_duplicates(tmp_path):
    """8 ноября 2026: отчет публикации писал «Сомнительных: 33», а решения ждали 0 —
    счетчик смотрел только `decided_raw` и не видел повторов одной новости,
    уже решенных по заголовку (`raw_titles`), и дублей внутри партии."""
    import json, sys
    sys.path[:0] = ['pipeline', 'pipeline/ingest']
    import ops_status, readiness, promote
    assert readiness.raw_key('«Циан» — 100%!') == promote.raw_key('«Циан» — 100%!')
    inbox = tmp_path / 'inbox'; (inbox / 'hold').mkdir(parents=True)
    drafts = [{'draft_id': 'd1', 'title': 'Новость А'},            # решена по id
              {'draft_id': 'd2', 'title': 'Новость Б (повтор)'},   # решена по заголовку
              {'draft_id': 'd3', 'title': 'Новость В', 'dup_in_batch': True},
              {'draft_id': 'd4', 'title': 'Новость Г'}]            # ждет человека
    (inbox / 'hold' / '2026-11-08.json').write_text(json.dumps({'drafts': drafts}, ensure_ascii=False))
    state = {'decided_raw': {'d1': 'drop'}, 'raw_titles': {promote.raw_key('Новость Б (повтор)'): 'drop'},
             'raw_sent_titles': {'d1': 'Новость А', 'd2': 'Новость Б (повтор)', 'd3': 'Новость В', 'd4': 'Новость Г'}}
    (inbox / 'moderation_state.json').write_text(json.dumps(state, ensure_ascii=False))
    pending = tmp_path / 'pending.json'; pending.write_text('{"cards": []}')
    assert ops_status.doubted_count(str(pending), str(inbox)) == 1


def test_sweep_settles_rebase_conflict_in_hold_files(tmp_path, monkeypatch):
    """9 ноября 2026: приток и забор одновременно записали hold/<день>.json,
    ребейз забора встал на конфликте и оставил файл с маркерами. Конфликт в
    служебных файлах сырья решается версией из main, ребейз доводится."""
    import subprocess, sys
    sys.path.insert(0, 'pipeline/ingest')
    import sweep

    def g(*a, cwd):
        return subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True, check=False)
    up, me = tmp_path / 'up', tmp_path / 'me'
    up.mkdir(); g('init', '-q', '-b', 'main', cwd=up)
    g('config', 'user.email', 't@t', cwd=up); g('config', 'user.name', 't', cwd=up)
    (up / 'data/inbox/hold').mkdir(parents=True)
    f = up / 'data/inbox/hold/d.json'
    f.write_text('{"drafts": []}\n'); g('add', '.', cwd=up); g('commit', '-qm', 'base', cwd=up)
    g('clone', '-q', str(up), str(me), cwd=tmp_path)
    g('config', 'user.email', 't@t', cwd=me); g('config', 'user.name', 't', cwd=me)
    f.write_text('{"drafts": [1]}\n'); g('commit', '-qam', 'upstream', cwd=up)
    (me / 'data/inbox/hold/d.json').write_text('{"drafts": [2]}\n'); g('commit', '-qam', 'mine', cwd=me)
    assert g('pull', '--rebase', 'origin', 'main', cwd=me).returncode
    monkeypatch.setattr(sweep, 'ROOT', str(me))
    assert sweep.settle_rebase()
    assert (me / 'data/inbox/hold/d.json').read_text() == '{"drafts": [1]}\n'
    assert not sweep.rebasing()


def test_sweep_settles_rebase_conflict_in_the_moderation_journal(tmp_path, monkeypatch):
    """18 декабря 2026: забор пять раз за утро вставал на конфликте в журнале
    модерации с другим прогоном, и его сводили вручную. Теперь журнал и очередь
    карточек сводятся по записям: обе правки остаются, ребейз доводится."""
    import json, subprocess, sys
    sys.path.insert(0, 'pipeline/ingest')
    import sweep

    def g(*a, cwd):
        return subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True, check=False)
    up, me = tmp_path / 'up', tmp_path / 'me'
    up.mkdir(); g('init', '-q', '-b', 'main', cwd=up)
    g('config', 'user.email', 't@t', cwd=up); g('config', 'user.name', 't', cwd=up)
    (up / 'data/inbox').mkdir(parents=True)
    f = up / 'data/inbox/moderation_state.json'
    dump = lambda d: json.dumps(d, indent=1, ensure_ascii=False)
    f.write_text(dump({'decided_raw': {'a': 'take', 'b': 'drop'}})); g('add', '.', cwd=up)
    g('commit', '-qm', 'base', cwd=up)
    g('clone', '-q', str(up), str(me), cwd=tmp_path)
    g('config', 'user.email', 't@t', cwd=me); g('config', 'user.name', 't', cwd=me)
    f.write_text(dump({'decided_raw': {'a': 'take', 'b': 'take'}})); g('commit', '-qam', 'upstream', cwd=up)
    (me / 'data/inbox/moderation_state.json').write_text(dump({'decided_raw': {'a': 'drop', 'b': 'drop'}}))
    g('commit', '-qam', 'mine', cwd=me)
    assert g('pull', '--rebase', 'origin', 'main', cwd=me).returncode
    monkeypatch.setattr(sweep, 'ROOT', str(me))
    assert sweep.settle_rebase()
    assert not sweep.rebasing()
    got = json.loads((me / 'data/inbox/moderation_state.json').read_text())
    assert got == {'decided_raw': {'a': 'drop', 'b': 'take'}}


def test_title_style_catches_animate_noun_after_numeral():
    """Владелец, 9 ноября 2026: «ГК „ССК“ купила два застройщика» — нужно
    «двух застройщиков». Заводы и бизнес-центры неодушевленные — их не трогаем."""
    import sys
    sys.path.insert(0, 'pipeline/ingest')
    import title_style
    bad = lambda t: any('одушевленные' in f for f in title_style.title_style_findings(t, {}, 'Закрыта'))
    assert bad('ГК «ССК» купила два застройщика группы «Носта»')
    assert bad('Фонд купил три региональных оператора связи')
    assert not bad('ГК «ССК» купила двух застройщиков группы «Носта»')
    assert not bad('Холдинг «Адамант» купил два стекольных завода AGC в России')
    assert not bad('Softline приобрел три компании-разработчика бизнес-приложений')


def test_firm_channel_post_is_recognized_as_advisory_deal():
    """9 ноября 2026 («Как мы эту сделку упустили?», t.me/kkmpconnect/700):
    пост юрфирмы о сделке, которую она вела, ворота держали за «заголовок
    обрезан» и «не названа сторона». Такой пост теперь узнается, а пост той
    же фирмы о рейтинге — нет."""
    import promote
    deal = {"title": "ККМП выступила юридическим консультантом при приобретении 100% долей компании",
            "src": [["ККМП", "https://t.me/kkmpconnect/700"]]}
    assert promote.is_firm_advisory_post(deal)
    rating = {"title": "ККМП вошла в рейтинг Право-300", "src": [["ККМП", "https://t.me/kkmpconnect/701"]]}
    assert not promote.is_firm_advisory_post(rating)
    media = dict(deal, src=[["РБК", "https://www.rbc.ru/x"]])
    assert not promote.is_firm_advisory_post(media)


def test_short_reread_is_only_for_cards_added_after_october_3_and_marks_its_scope():
    """Владелец, 9 ноября 2026: карточки, созданные с 3 октября, проходят короткую
    проверку (стороны, дата, сумма, доля, консультанты, заголовок), полная вычитка —
    для более старых. Короткий ответ не годится для старой карточки, а отметка
    помечает объем проверки."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('reread_queue_s', 'pipeline/reread_queue.py')
    rq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rq)
    data = {"deals": [], "companies": {}}
    card = {"id": "gs1", "type": "M&A", "status": "Закрыта", "added": "2026-10-20",
            "title": "«Альфа» купила 100% «Беты» у «Гаммы»"}
    ans = {"id": "gs1", "scope": "short", "verdict": "ok", "sources_opened": ["https://example.ru/a"],
           "fields": {"title": "ok"}, "general": {k: "ok" for k in rq.SHORT_GENERAL}}
    assert not [b for b in rq.check(ans, card, data) if "нет ответа" in b or "короткая" in b]
    old = dict(card, added="2026-08-01")
    assert any("короткая проверка" in b for b in rq.check(ans, old, data))
    rq.stamp(card, ans, {})
    assert card["reread_scope"] == "short" and card["reread"]


def test_title_standard_accepts_the_confiscation_construction():
    """9 ноября 2026: правило «Изъятие» в стандарте заголовка было, а глагола в проверке
    не было, и находка горела на ~60 изъятиях при любом заголовке."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import title_standard
    card = {"type": "M&A", "status": "Закрыта"}
    assert title_standard.verb_ok(card, "Активы вице-губернатора Кубани обращены в доход государства")
    assert title_standard.verb_ok(card, "79,6% акций «Порта Пермь» истребованы в пользу государства")
    assert not title_standard.verb_ok(card, "Активы X изъяты по иску прокуратуры")


def test_title_standard_accepts_a_loss_of_control_without_a_named_buyer():
    """11 ноября 2026, «О23» / Ozon (g90767425): компания сообщила, что прежний владелец
    утратил контроль, покупатель не назван — «X купил Y» было бы выдумкой (предложено,
    на одобрение владельца)."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import title_standard
    card = {"type": "M&A", "status": "Закрыта"}
    assert title_standard.verb_ok(card, "Александр Чачава лишился контроля над «О23», крупнейшим акционером Ozon")
    assert title_standard.verb_ok(card, "Александр Чачава утратил контроль над «О23»")
    # Решение владельца 12 ноября 2026: Чачава — продавец, покупатель не раскрыт.
    assert title_standard.verb_ok(card, "Александр Чачава передал контролирующий пакет в «О23», крупнейшем акционере Ozon")
    assert not title_standard.verb_ok(card, "«О23» сменил владельца")
    # «вышел из-под контроля» читается как «стал неуправляемым» (второе чтение, 11 ноября 2026)
    assert not title_standard.verb_ok(card, "Крупнейший акционер Ozon «О23» вышел из-под контроля Александра Чачавы")


def test_title_standard_auction_without_a_named_winner_and_no_parties_hint():
    """Бэклог G27 и G31 (27 ноября 2026). Победитель торгов не назван, продавец
    известен — общее правило владельца от 19 ноября («если есть продавец, но нет
    покупателя») на торгах: «Z продал на торгах Y». Не названы обе стороны — правила
    владельца нет («потом решим»): находка не выдумывает формулу, а говорит, что
    делать (аукцион личной вещи — не сделка; у M&A — заголовок от рода покупателей)."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import title_standard as ts
    auction = {"type": "Продажа с торгов", "status": "Закрыта", "seller": "Росимущество"}
    assert ts.verb_ok(auction, "Росимущество продало на торгах 100% «Башспирта»") is True
    assert ts.verb_ok(auction, "УГМК-Инвест купил на торгах активы Petropavlovsk") is True
    assert ts.verb_ok(auction, "Портсигар Николая II ушел с молотка за $1,2 млн") is False
    assert "продал на торгах" in ts.hint(auction) and "потом решим" not in ts.hint(auction)
    nameless = {"type": "Продажа с торгов", "status": "Закрыта"}
    assert ts.no_parties(nameless) and not ts.no_parties(auction)
    assert "drop_pending" in ts.hint(nameless) and "потом решим" in ts.hint(nameless)
    abb = {"type": "M&A", "status": "Закрыта"}
    assert ts.no_parties(abb) and "Группа инвесторов" in ts.hint(abb)
    assert ts.verb_ok(abb, "Группа инвесторов купила 2,1% Совкомбанка у крупного частного акционера") is True
    # Идущая сделка без сторон — «Y выставлен на продажу», подсказка о двух сторонах не нужна.
    assert not ts.no_parties({"type": "M&A", "status": "Обсуждается"})
    assert not ts.no_parties(dict(abb, buyer_id="c1"))


# --- Короткая проверка 9 ноября 2026: как ошибки попадали в карточки и что их теперь ловит
# (known_issues/card.md, «Короткая проверка 9 ноября 2026»). Примеры — реальные карточки.

def _codes_9nov(card, recs, base=None, **kw):
    import accept_card
    return [c for c, _ in accept_card.findings(card, base or {"companies": {}}, source_records=recs, **kw)]


def test_9nov_date_not_named_in_any_source_is_refused():
    """«ССК»/«Носта» (gaa5d4eb6): «закрыта в сентябре 2026 года» — в карточке стояло
    1 сентября; Uppetit (g00f36bab): «сделка закрылась летом» — стоял день
    добавления карточки. День, которого нет ни в одной статье, не из статьи."""
    url = "https://161.ru/text/business/2026/11/02/76740160/"
    recs = [{"url": url, "title": "Застройщик долгостроя на Гвардейской площади сменил владельца",
             "summary": "Статус сделки: закрыта в сентябре 2026 года. Покупатель — ГК «ССК»."}]
    card = {"id": "gaa5d4eb6", "title": "ГК «ССК» купила двух застройщиков группы «Носта»", "type": "M&A",
            "status": "Закрыта", "date": "2026-09-01", "src": [["161.RU", url]]}
    assert "date_not_in_source" in _codes_9nov(card, recs)
    assert "date_not_in_source" not in _codes_9nov(dict(card, date="2026"), recs)
    assert "date_not_in_source" not in _codes_9nov(dict(card, date_basis="registry"), recs)
    assert "date_not_in_source" not in _codes_9nov(dict(card, status="Обсуждается"), recs)
    said = [dict(recs[0], summary="Сделку закрыли 1 сентября 2026 года.")]
    assert "date_not_in_source" not in _codes_9nov(card, said)
    # причина читателя закрывает находку
    assert "date_not_in_source" not in _codes_9nov(card, recs, waived_checked={"date_not_in_source": "x" * 20})


def test_9nov_custody_dated_by_the_news_day_is_refused():
    """«Каппа Рус» (g19410fc2): указ № 738 подписан 15 октября, в карточке — 16-е,
    день новостей. Временное управление датируется днем указа."""
    url = "https://runews24.ru/politics/16/10/2026/putin-podpisal-ukaz-4-upakovoc"
    card = {"id": "g19410fc2", "title": "Акции «Каппа Рус» переданы во временное управление",
            "type": "Временное управление", "status": "Закрыта", "date": "2026-10-16", "src": [["Runews24", url]]}
    assert "custody_news_day" in _codes_9nov(card, [])
    assert "custody_news_day" not in _codes_9nov(dict(card, date="2026-10-15"), [])
    assert "custody_news_day" not in _codes_9nov(dict(card, date_basis="signing"), [])


def test_9nov_estimate_written_as_a_price_is_refused():
    """«Карат» (g62577a1d): «может составлять 1,5–2 млрд руб., оценивает источник РБК» —
    в сумме стояло «2 млрд ₽»; Desport (g4a53d81b): «как оценивают аналитики… 458 млн»;
    «Масловский» (g221460e5): «оценили в 395 млн рублей»."""
    url = "https://www.rbc.ru/business/14/10/2026/6ace399d9a79476d4244c153"
    recs = [{"url": url, "title": "«Карат» купил Павловский молочный завод",
             "summary": "Стоимость производственного комплекса может составлять 1,5–2 млрд руб., "
                        "оценивает источник РБК на рынке. Компания ООО «Карат» сделку подтвердила."}]
    card = {"id": "g62577a1d", "title": "«Карат» купил Павловский молочный завод", "type": "M&A",
            "status": "Закрыта", "sum": "2 млрд ₽", "sum_basis": "range", "src": [["РБК", url]]}
    assert "sum_is_estimate" in _codes_9nov(card, recs)
    assert "sum_is_estimate" not in _codes_9nov(dict(card, sum="2 млрд ₽ (по оценке)"), recs)
    assert "sum_is_estimate" not in _codes_9nov(dict(card, sum_basis="disclosed"), recs)
    price = [dict(recs[0], summary="Сумма сделки составила 2 млрд руб., сообщил покупатель.")]
    assert "sum_is_estimate" not in _codes_9nov(card, price)
    url2 = "https://abireg.ru/newsitem/118711"
    recs2 = [{"url": url2, "title": "Производственную базу выставили на продажу",
              "summary": "Два здания, оборудование и участок на 27,5 сотки оценили в 395 млн рублей."}]
    card2 = {"id": "g221460e5", "title": "База выставлена на продажу", "type": "M&A", "status": "Обсуждается",
             "sum": "395 млн ₽", "src": [["Абирег", url2]]}
    assert "sum_is_estimate" in _codes_9nov(card2, recs2)


def test_9nov_buyer_named_as_the_target_itself_is_refused():
    """Stora Enso (g3e6171f4): покупателем записан ООО «Ново Пакаджинг ББ» — сам
    покупаемый завод (бывшее ООО «Стора Энсо Пакаджинг ББ»); долю получило ООО «Новопак»."""
    card = {"id": "g3e6171f4", "title": "Stora Enso продала три завода гофроупаковки", "type": "M&A",
            "status": "Закрыта", "buyer_name": "Местное руководство заводов (ООО «Ново Пакаджинг ББ»)",
            "asset": "Три завода гофроупаковки (ООО «Стора Энсо Пакаджинг ББ», теперь «Ново Пакаджинг ББ»)"}
    assert "party_is_target" in _codes_9nov(card, [])
    assert "party_is_target" not in _codes_9nov(dict(card, buyer_name="ООО «Новопак»"), [])


def test_9nov_adviser_named_in_the_source_must_be_on_the_card():
    """Huhtamaki (g11e381eb): на castren.fi — «We advised Huhtamaki in the sale of its
    operations in Russia», а в карточке «Не раскрывались»."""
    url = "https://www.castren.fi/cases/huhtamaki-sale-of-russian-operations/"
    recs = [{"url": url, "title": "Huhtamaki – Sale of Russian operations",
             "summary": "We advised Huhtamaki in the sale of its operations in Russia to Espetina Ltd."}]
    card = {"id": "g11e381eb", "title": "Huhtamaki продала российский бизнес", "type": "M&A", "status": "Закрыта",
            "src": [["Castrén & Snellman", url]],
            "law": {"adv": [["Стороны сделки", "Не раскрывались", "—"]]}, "eco": {"finadv": "—"}}
    assert "adviser_in_source" in _codes_9nov(card, recs)
    named = dict(card, law={"adv": [["Юридический консультант продавца (Huhtamaki)", "Castrén & Snellman", "—"]]})
    assert "adviser_in_source" not in _codes_9nov(named, recs)


def test_9nov_seller_adviser_means_there_is_a_seller():
    """ВИМ/Swordfish Security (gf6c084b9): ALUMNI — «консультант продавца», а карточка
    вышла «Инвестицией» без продавца; доли основателей упали с 50% до 28,92%."""
    card = {"id": "gf6c084b9", "title": "ЗПИФ «ВИМ инвестиций» проинвестировал в 42% Swordfish Security",
            "type": "Инвестиция", "status": "Закрыта", "buyer": "g1",
            "law": {"adv": [["Консультант продавца", "ALUMNI Partners", "—"]]}}
    assert "seller_adviser_no_seller" in _codes_9nov(card, [])
    assert "seller_adviser_no_seller" not in _codes_9nov(dict(card, seller="Александр Пинаев и Юрий Сергеев"), [])


def test_9nov_owners_named_in_the_no_seller_note_are_the_sellers():
    """Umbrella IT (g5b2cf7bd): в заметке «продавца нет» — учредители с долями и смена
    состава участников 24 сентября; продавцы известны."""
    note = ("продавцы в источниках не названы; по агрегаторам учредители ООО «Амбрелла Альянс» — Станислав "
            "Мешков (90%) и Михаил Меньшинский (10%), история участников показывает изменение состава 24 сентября 2026")
    card = {"id": "g5b2cf7bd", "title": "«Цифровые привычки» покупают Umbrella IT", "type": "M&A",
            "status": "Подписана", "buyer": "g1", "accepted_notes": {"no_profile": {"seller": note}}}
    assert "seller_known" in _codes_9nov(card, [])
    seizure = dict(card, accepted_notes={"no_profile": {"seller": "Продавца нет: изъятие по суду. " + note}})
    assert "seller_known" not in _codes_9nov(seizure, [])


def test_9nov_status_must_match_the_title_auction_and_fund():
    """Изъятия 4 ноября (gad9394d1): «обращены в доход государства» при «Обсуждается»;
    ТРК Mari (g37e971b1): торги с типом M&A; Indie GO (g4ae30fd2): фонд объявлен — «Закрыта»."""
    seized = {"id": "gad9394d1", "title": "Акции Климовского патронного завода обращены в доход государства",
              "type": "M&A", "status": "Обсуждается"}
    assert "status_title_done" in _codes_9nov(seized, [])
    assert "status_title_done" not in _codes_9nov(dict(seized, status="Закрыта"), [])
    mari = {"id": "g37e971b1", "title": "ФСК продает торгово-развлекательный комплекс Mari", "type": "M&A",
            "status": "Обсуждается", "sum": "3,5 млрд ₽ (стартовая цена)"}
    assert "auction_type" in _codes_9nov(mari, [])
    assert "auction_type" not in _codes_9nov(dict(mari, type="Продажа с торгов"), [])
    fund = {"id": "g4ae30fd2", "title": "Indie GO запустила венчурный фонд Indie GO Fund II объемом 5 млрд ₽",
            "type": "Инвестиция", "status": "Закрыта"}
    assert "fund_status" in _codes_9nov(fund, [])
    assert "fund_status" not in _codes_9nov(dict(fund, status="Обсуждается"), [])


def test_9nov_title_copied_through_page_tail_and_word_endings():
    """«Уралбиофарм» (g53389708): заголовок страницы на диске — «… выставили на торги — РБК
    Поиск Смена региона…», хвост сайта уводил долю общих слов ниже порога; «Экспанта»
    (ga09376f6): «купила 25% в разработчике» → «купила 25% разработчика» — те же слова
    в том же порядке с другими окончаниями."""
    import accept_card
    u1 = "https://ekb.rbc.ru/ekb/freenews/6ac8952cff1d1491484b8f7f"
    recs = [{"url": u1, "title": "Национализированный «Уралбиофарм» выставили на торги — РБК Поиск Смена "
                                "региона Написать в поддержку Войти Другие проекты", "summary": ""}]
    card = {"id": "g53389708", "title": "Национализированный «Уралбиофарм» выставили на торги", "src": [["РБК", u1]]}
    assert accept_card.title_copied_from(card, recs)
    u2 = "https://www.kommersant.ru/doc/9042127"
    recs2 = [{"url": u2, "title": "Экспанта купила 25% в разработчике PLM-платформы Стаксель Реклама "
                                 "www.kommersant.ru/ad КоммерсантЪ", "summary": ""}]
    card2 = {"id": "ga09376f6", "title": "«Экспанта» купила 25% разработчика PLM-платформы «Стаксель»",
             "src": [["Коммерсантъ", u2]]}
    assert accept_card.title_copied_from(card2, recs2)
    assert not accept_card.title_copied_from(
        dict(card2, title="«Экспанта» вошла в капитал «СиЭс Технологии» — разработчика «Стакселя»"), recs2)


def test_9nov_news_about_another_subject_is_not_attached_as_a_source():
    """«Экспанта»/«Стаксель» (ga09376f6): приток приложил к карточке CNews о другой
    сделке того же покупателя («Ирактис Трекер») — в источники и в этап."""
    import enrich
    deal = {"id": "ga09376f6", "title": "«Экспанта» купила 25% разработчика PLM-платформы «Стаксель»",
            "asset": "«Стаксель»", "src": [["Коммерсантъ", "https://www.kommersant.ru/doc/9042127"]]}
    item = {"title": "«Экспанта» вошла в капитал разработчика AI-native платформы «Ирактис Трекер»",
            "summary": "", "url": "https://www.cnews.ru/news/line/2026-11-06_ekspanta"}
    props = enrich.proposals(deal, item, {}, {}, {})
    assert not [p for p in props if p[2] != "расхождение"], props
    same = dict(item, title="«Экспанта» купила 25% разработчика «Стаксель»")
    assert any(p[0] == "src" and p[2] == "добавить" for p in enrich.proposals(deal, same, {}, {}, {}))
    landmark = {"title": "Дистрибутор VVP Group купил офис недалеко от «Москва-Сити»", "summary": "",
                "url": "https://www.kommersant.ru/doc/1"}
    office = {"id": "gde69fa27", "title": "VVP Group купил офис", "asset": "офис в бизнес-центре", "src": []}
    assert any(p[0] == "src" for p in enrich.proposals(office, landmark, {}, {}, {}))


def test_9nov_checked_waiver_needs_a_known_code_and_a_reason():
    import accept_card
    card = {"id": "gx", "title": "x"}
    base = {"companies": {}}
    bad = accept_card.check_answer({"verdict": "hold", "hold_reason": "x", "checked": {"title_copied": "причина длинная"}},
                                   card, base)
    assert any("причиной не закрыть" in b for b in bad)
    bad = accept_card.check_answer({"verdict": "hold", "hold_reason": "x", "checked": {"date_not_in_source": ""}},
                                   card, base)
    assert any("нет причины" in b for b in bad)


# Карточки, положенные в базу разовым скриптом мимо приемки до этого правила
# (Novus Capital, 9 октября 2026, pipeline/archive/2026-10/add_cards_novus_capital_2026_10_09.py).
# Список не растет: новая карточка без штампа приемки — ошибка пути, а не исключение.
NOT_ACCEPTED_LEGACY = {"g8e027018", "ge9d4edaa", "gcb1ce023"}


def test_9nov_every_card_added_since_october_3_passed_acceptance(base):
    """«Универсальные пищевые технологии» (gcb1ce023): карточку положил в базу разовый
    скрипт с сайта консультанта, приемка ее не видела — покупатель и продавец остались
    «не названы», хотя оба есть в реестре."""
    missing = [d["id"] for d in base["deals"] if str(d.get("added") or "") >= "2026-10-03"
               and not d.get("accepted") and d["id"] not in NOT_ACCEPTED_LEGACY]
    assert not missing, "в базе без приемки (accept_card.py): %s" % missing


def test_aggregator_cited_primary_link_is_kept_and_required():
    """«Медприбор» (gb89d3a84, 10 ноября 2026): заметка mergers.ru пересказывала
    «Коммерсантъ» со ссылкой в тексте, а карточка и пост вышли со ссылкой на
    mergers. Ссылка из абзаца заметки сохраняется (`cites`), меню и реклама — нет;
    приемка не пускает карточку, пока первоисточник не стоит в src."""
    import fetch_article_texts as fat
    page = ('<div class="menu"><a href="https://investfunds.ru/indexes/1/">Индекс</a></div>'
            '<p>Как стало известно «<a href="https://www.kommersant.ru/doc/9092327" target="_blank">'
            'Коммерсанту</a>», сделка прошла осенью. <a href="https://t.me/x/1">tg</a> '
            '<a href="https://mergers.ru/news/other">своя</a></p>')
    assert fat.cited_links(page, "https://mergers.ru/news/a-1") == ["https://www.kommersant.ru/doc/9092327"]
    agg = "https://mergers.ru/news/a-1"
    recs = [{"url": agg, "title": "", "summary": "", "cites": ["https://www.kommersant.ru/doc/9092327"]}]
    card = {"id": "t", "title": "АО «Медприбор» купило долю в ООО «ВТС»", "status": "Закрыта",
            "date": "2026", "src": [["Mergers.ru", agg]]}
    assert "aggregator_cites_primary" in _codes_9nov(card, recs)
    fixed = dict(card, src=[["Коммерсантъ", "https://kommersant.ru/doc/9092327/"]],
                 discovery_src=[["Mergers.ru", agg]])
    assert "aggregator_cites_primary" not in _codes_9nov(fixed, recs)


def test_reread_asks_for_the_primary_source_behind_an_aggregator():
    """Владелец, 10 ноября 2026: «добавь этот момент в серьезную проверку» — вычитка
    (полная и короткая) спрашивает о первоисточнике, и находка про ссылку агрегатора
    держит отметку."""
    import reread_queue as rq
    assert "primary_source" in rq.SOURCE_QUESTIONS and "primary_source" in rq.SHORT_GENERAL
    assert "aggregator_cites_primary" in rq.BLOCKING and "aggregator_cites_primary" in rq.SHORT_BLOCKING
    agg = "https://mergers.ru/news/x-1"
    card = {"id": "t", "src": [["Mergers.ru", agg]]}
    recs = [{"url": agg, "cites": ["https://www.interfax.ru/business/1"]}]
    assert rq.primary_lines(card, recs) and "interfax.ru/business/1" in rq.primary_lines(card, recs)[0]
    assert not rq.primary_lines(dict(card, src=[["Интерфакс", "https://interfax.ru/business/1"]],
                                     discovery_src=[["Mergers.ru", agg]]), recs)


def test_unsent_report_trusts_the_site_memory(monkeypatch, tmp_path):
    """10 ноября 2026: четыре карточки показал другой прогон, отметка в pending.json
    этого чекаута не записалась — отчет публикации назвал их «⛔ Сбой». Сбой — только
    то, чего не помнит и сайт."""
    sys.path.insert(0, str(ROOT / "pipeline"))
    import ops_status
    p = tmp_path / "pending.json"
    p.write_text(json.dumps({"cards": [{"id": "a", "title": "A"}, {"id": "b", "title": "B"}]}), encoding="utf-8")
    monkeypatch.setattr(ops_status, "is_unsent", lambda c: True)
    monkeypatch.setattr(ops_status, "_site_shown_ids", lambda: {"a"})
    assert ops_status.unsent_cards(str(p)) == [("b", "B")]


def test_post_keyboard_has_channel_buttons_and_approve_reads_them():
    """Карандаш снят; кнопки канала — под кнопкой «как предложено». Решение `post_realty` для всех
    читателей — одобрение поста, канал едет в `channels` и попадает в `post_channels`."""
    import send_drafts, approve
    sys.path.insert(0, str(ROOT / "pipeline" / "publish"))
    import channels
    kb = send_drafts.post_keyboard({"id": "g1"})["inline_keyboard"]
    datas = [b["callback_data"] for row in kb for b in row]
    assert datas == ["mod:g1:post_ok", "mod:g1:post_main", "mod:g1:post_realty", "mod:g1:post_both",
                     "mod:g1:post_no", "mod:g1:post_hold"]
    card_datas = [b["callback_data"] for row in send_drafts.card_keyboard({"id": "g1"})["inline_keyboard"] for b in row]
    assert "mod:g1:hold" not in card_datas and "mod:g1:ok" in card_datas
    assert not any(b["text"].startswith("✏") for row in kb for b in row)
    out = approve.normalize_channels([{"deal_id": "g1", "verdict": "post_realty"},
                                      {"deal_id": "g2", "verdict": "post_main"}, {"deal_id": "g3", "verdict": "post_yes"}])
    assert [(d["verdict"], d.get("channels")) for d in out] == [("post_yes", ["realty"]), ("post_yes", ["main"]),
                                                               ("post_yes", None)]
    big_realty = {"ind": "Недвижимость", "status": "Закрыта", "sum": "5 млрд ₽"}
    assert channels.channels_for(dict(big_realty, post_channels=["realty"])) == ("realty",)
    assert channels.channels_for(dict(big_realty, post_channels=["main"])) == ("main",)


def test_fact_edit_needs_a_source_quote():
    """Правка факта в существующей карточке — только с цитатой (владелец, 11 ноября 2026).

    Смена формы («2 500 млн ₽» → «2,5 млрд ₽», привязка текста к профилю того же
    имени) проходит; новый продавец или заголовок без записи с цитатой — отказ.
    """
    import fact_edit_guard
    fact_edit_guard._self_check()
    old = {'companies': {'p1': {'name': 'Ромашка'}},
           'deals': [{'id': 'a', 'title': 'X купил Ромашку', 'asset': 'сеть «Ромашка»', 'target': None}]}
    linked = {'companies': old['companies'],
              'deals': [dict(old['deals'][0], target='p1')]}
    assert fact_edit_guard.unbacked(old, linked, []) == []
    wrong = {'companies': {'p2': {'name': 'Лютик'}},
             'deals': [dict(old['deals'][0], target='p2')]}
    assert fact_edit_guard.unbacked(old, wrong, [])


def test_consume_only_what_main_proves():
    """Решение о посте гасится на сайте, только если отметка уже в origin/main
    (11 ноября 2026: «АГР Холдинг» и Hefei — решения погасили, а пост не вышел)."""
    import approve
    base = {'deals': [{'id': 'g1', 'post_approved': True}, {'id': 'g2'}], 'telegram_posts': {'g3': 1}}
    keep = approve.unproven([{'id': 1, 'deal_id': 'g1', 'verdict': 'post_yes'},
                             {'id': 2, 'deal_id': 'g2', 'verdict': 'post_yes'},
                             {'id': 3, 'deal_id': 'g3', 'verdict': 'post_yes'},
                             {'id': 4, 'deal_id': 'd1', 'verdict': 'take'}], base)
    assert [d['id'] for d in keep] == [2]


def test_owner_text_for_card_already_on_site_is_not_dropped():
    """Ответ своим текстом на проект поста карточки, которая уже на сайте, —
    это текст поста, а не «уже вышла» (11 ноября 2026, «АГР Холдинг»)."""
    import approve
    deals = [{'id': 'g1', 'title': 'т'}]
    late = approve.late_decisions(deals, [], [{'id': 1, 'deal_id': 'g1', 'verdict': 'approve',
                                               'edited_text': 'Мой текст', 'created_at': '2026-11-10T20:48:00'}])
    assert late and late[0][1]['edited_text'] == 'Мой текст'
    base = {'deals': [{'id': 'g1'}], 'telegram_posts': {}}
    assert approve.unproven([{'id': 1, 'deal_id': 'g1', 'verdict': 'approve', 'has_text': True}], base)
    base['deals'][0]['post_override'] = 'Мой текст'
    assert not approve.unproven([{'id': 1, 'deal_id': 'g1', 'verdict': 'approve', 'has_text': True}], base)


def test_milestone_headline_names_the_actor_in_neutral_words():
    """Владелец, 12 ноября 2026 («Что с заголовками»): пост об этапе вышел в консоль с
    «Сделку по покупке … группой «Арнест» закрыли» и «…дал добро … почти за 40 млрд»."""
    import accept_card
    bad = ['Сделку по покупке подмосковного завода бытовой химии Reckitt группой «Арнест» закрыли',
           'Совет директоров Шереметьево дал добро на продажу 75% «Библио-Глобуса»',
           'Wildberries покупает «Библио-Глобус» почти за 40 млрд рублей',
           'Продажу завода «Арнесту» одобрили']
    good = ['«Арнест» завершил покупку подмосковного завода бытовой химии Reckitt',
            'Совет директоров Шереметьево одобрил продажу 75% «Библио-Глобуса» Wildberries & Russ примерно за 40 млрд рублей',
            'Сделка Z закрыта']
    for h in bad:
        assert accept_card.milestone_headline_style(h), h
    for h in good:
        assert accept_card.milestone_headline_style(h) is None, h


# ---------- молчание не публикует; напоминание в личку (12 ноября 2026) ----------

def _silence_fixture(now):
    """Карточка, этап и сводка — все показаны в консоли 30 часов назад."""
    from datetime import timedelta
    old = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    card = {"id": "gq1", "title": "«Ромашка» купила «Лютик»", "draft_sent": True,
            "pending_since": old, "reviewed": "2026-11-01", "accepted": "2026-11-01"}
    deal = {"id": "gm1", "title": "Сделка", "events": [
        {"kind": "closed", "newsworthy": True, "headline": "«Ромашка» закрыла сделку",
         "id": "gm1-closed", "milestone_drafted_at": old}]}
    data = {"deals": [deal], "companies": {}, "telegram_milestones": {},
            "telegram_digests": {"2026-10": {"drafted_at": old}}}
    return card, data


def _frozen_digest(monkeypatch):
    import send_telegram
    monkeypatch.setattr(send_telegram, "digest_due", lambda d, today: (2026, 10))


def test_silence_publishes_none_of_the_three_kinds(monkeypatch):
    """Решение владельца 12 ноября 2026: «Отмени правило молчания 1 день что
    выпускается пост». Сутки и больше без решения не выпускают ни карточку,
    ни пост об этапе, ни сводку; явное решение — выпускает."""
    from datetime import datetime, timezone
    import approve
    import send_telegram
    _frozen_digest(monkeypatch)
    now = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
    card, data = _silence_fixture(now)
    publish, _h, wait, _d = approve.plan_actions([card], [], now)
    assert publish == [] and wait[0][1] == "ждет решения 30 ч"
    send, hold, _di, _s = send_telegram.plan_milestones(data["deals"], {}, [], now)
    assert send == [] and hold[0][2] == "ждет решения 30 ч"
    action, key, why, _ids = send_telegram.plan_digest(data, [], now)
    assert action is None and key == "2026-10" and why == "ждет решения 30 ч"
    # Неделя молчания — тоже нет.
    from datetime import timedelta
    week = now + timedelta(days=7)
    assert approve.plan_actions([card], [], week)[0] == []
    assert send_telegram.plan_milestones(data["deals"], {}, [], week)[0] == []
    assert send_telegram.plan_digest(data, [], week)[0] is None
    # Явное решение выпускает все три.
    yes = [{"id": 1, "deal_id": "gq1", "verdict": "approve", "created_at": now.isoformat()},
           {"id": 2, "deal_id": "gm1~closed", "verdict": "post_yes", "created_at": now.isoformat()},
           {"id": 3, "deal_id": "digest~2026-10", "verdict": "post_yes", "created_at": now.isoformat()}]
    assert [c["id"] for c, _o, _w in approve.plan_actions([card], yes, now)[0]] == ["gq1"]
    assert [e["id"] for _d, e in send_telegram.plan_milestones(data["deals"], {}, yes, now)[0]] == ["gm1-closed"]
    assert send_telegram.plan_digest(data, yes, now)[0] == "send"
    # Константы выпуска по молчанию убраны насовсем.
    assert not hasattr(approve, "SILENCE_HOURS")
    assert not hasattr(send_telegram, "MILESTONE_SILENCE_HOURS")
    assert not hasattr(send_telegram, "DIGEST_SILENCE_HOURS")


def test_console_texts_no_longer_promise_publication_by_silence():
    """Консоль, кнопки и отчеты не обещают «молчание сутки — выйдет»."""
    import send_drafts
    import send_telegram
    import ops_status
    card = {"id": "gq1", "title": "Т", "src": [["Ъ", "https://k.ru/1"]]}
    text = send_drafts.card_message(card, {})
    assert "напомним в личку" in text
    for src in ("pipeline/ingest/send_drafts.py", "pipeline/publish/send_telegram.py",
                "app/console.py", "pipeline/ops_status.py", "app/ops.py"):
        body = (ROOT / src).read_text(encoding="utf-8")
        for phrase in ("Молчание сутки", "промолчать сутки", "выйдет на сайт через сутки",
                       "выйдут сами в течение суток", "уйдет на сайт как есть"):
            assert phrase not in body, (src, phrase)
    assert "напомним в личку" in send_telegram.digest_draft_message("т", "2026-10", monthly_digest.render_buttons(2026, 10))
    assert "напомним в личку" in ops_status.render_publish(posted=1, soon=2)
    assert "ё" not in text.lower()


def test_reminder_finds_what_waits_longer_than_a_day(monkeypatch):
    """remind_undecided.waiting/due: все три вида, ждущие дольше суток;
    свежее и уже решенное — нет."""
    from datetime import datetime, timedelta, timezone
    import remind_undecided as ru
    _frozen_digest(monkeypatch)
    now = datetime(2026, 11, 12, 9, 0, tzinfo=timezone.utc)      # 12:00 МСК
    card, data = _silence_fixture(now)
    fresh = dict(card, id="gq2", title="Свежая", pending_since=(now - timedelta(hours=3)).isoformat())
    items = ru.waiting(data, [card, fresh], [], now)
    assert {it["key"] for it in items} == {"card:gq1", "card:gq2", "milestone:gm1-closed", "digest:2026-10"}
    todo = ru.due(items, {}, now)
    assert {it["key"] for it in todo} == {"card:gq1", "milestone:gm1-closed", "digest:2026-10"}
    # Нажатое, но еще не примененное — не напоминаем.
    pressed = [{"id": 5, "deal_id": "gq1", "verdict": "approve", "created_at": now.isoformat()}]
    assert "card:gq1" not in {it["key"] for it in ru.waiting(data, [card], pressed, now)}
    text = ru.message(todo)
    assert "Не опубликовано, ждет вашего решения в консоли: 3." in text
    assert "«Ромашка» купила «Лютик»" in text and "/#/preview/gq1" in text and "/#/deal/gm1" in text
    assert "11 ноября, 06:00 МСК" in text            # 30 ч назад от 12:00 МСК
    assert "ё" not in text.lower() and "молчани" not in text.lower()
    one = ru.message(todo[:1])
    assert one.startswith("Сделка не опубликована: «Ромашка» купила «Лютик». Ждет вашего решения в консоли с ")


def _reminder_files(tmp_path, card, data):
    d = tmp_path / "deals.json"
    d.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    p = tmp_path / "pending.json"
    p.write_text(json.dumps({"cards": [card]}, ensure_ascii=False), encoding="utf-8")
    return dict(data_path=str(d), pending_path=str(p), state_path=str(tmp_path / "rem.json"),
                fetch=lambda: ([], ("site", "t")))


def test_reminder_goes_to_each_private_chat_once_a_day_and_only_in_the_window(monkeypatch, tmp_path):
    """Напоминание уходит каждому из TELEGRAM_REVIEW_CHAT_IDS одним сообщением;
    в те же сутки повторно не уходит; вне 10:00–21:00 МСК не уходит вовсе;
    без --write — только печать. Сеть и Telegram не трогаются."""
    from datetime import datetime, timedelta, timezone
    import remind_undecided as ru
    _frozen_digest(monkeypatch)
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "111, 222")
    noon = datetime(2026, 11, 12, 9, 0, tzinfo=timezone.utc)     # 12:00 МСК
    card, data = _silence_fixture(noon)
    files = _reminder_files(tmp_path, card, data)
    sent = []

    def sender(chat, text):
        sent.append((chat, text))
        return True

    # Сухой прогон — ничего не шлет и отметок не пишет.
    ru.run(write=False, now=noon, sender=sender, **files)
    assert sent == [] and not (tmp_path / "rem.json").exists()
    # Ночь (23:00 МСК) — не шлет.
    night = datetime(2026, 11, 12, 20, 0, tzinfo=timezone.utc)
    ru.run(write=True, now=night, sender=sender, **files)
    assert sent == []
    assert not ru.in_window(datetime(2026, 11, 12, 6, 59, tzinfo=timezone.utc))    # 09:59 МСК
    assert ru.in_window(datetime(2026, 11, 12, 7, 0, tzinfo=timezone.utc))         # 10:00 МСК
    assert not ru.in_window(datetime(2026, 11, 12, 18, 0, tzinfo=timezone.utc))    # 21:00 МСК
    # День — одно сообщение в каждый личный чат, со всеми тремя.
    ru.run(write=True, now=noon, sender=sender, **files)
    assert [c for c, _t in sent] == ["111", "222"]
    assert sent[0][1] == sent[1][1] and "ждет вашего решения в консоли: 3" in sent[0][1]
    marks = json.loads((tmp_path / "rem.json").read_text(encoding="utf-8"))
    assert set(marks) == {"card:gq1", "milestone:gm1-closed", "digest:2026-10"}
    # Через час и через 20 часов — не повторяет.
    for later in (noon + timedelta(hours=1), noon + timedelta(hours=20)):
        ru.run(write=True, now=later, sender=sender, **files)
    assert len(sent) == 2
    # Через сутки решения все нет — напоминает снова.
    ru.run(write=True, now=noon + timedelta(hours=24), sender=sender, **files)
    assert len(sent) == 4
    # Решение пришло — запись уходит из отметок, напоминаний больше нет.
    files["fetch"] = lambda: ([{"id": 1, "deal_id": "gq1", "verdict": "approve",
                                "created_at": noon.isoformat()},
                               {"id": 2, "deal_id": "gm1~closed", "verdict": "post_no",
                                "created_at": noon.isoformat()},
                               {"id": 3, "deal_id": "digest~2026-10", "verdict": "post_no",
                                "created_at": noon.isoformat()}], ("site", "t"))
    ru.run(write=True, now=noon + timedelta(hours=48), sender=sender, **files)
    assert len(sent) == 4
    assert json.loads((tmp_path / "rem.json").read_text(encoding="utf-8")) == {}


def test_reminder_is_called_by_sweep_and_ship_decisions_without_breaking_them():
    """sweep.py --send и ship_decisions.py --write зовут напоминание, и его
    сбой их не роняет (try/except); отметки коммитятся."""
    sweep = (ROOT / "pipeline" / "ingest" / "sweep.py").read_text(encoding="utf-8")
    ship = (ROOT / "pipeline" / "publish" / "ship_decisions.py").read_text(encoding="utf-8")
    assert "remind_undecided()" in sweep and "'data/inbox/undecided_reminders.json'" in sweep
    assert "remind_undecided()" in ship and "REMINDERS = 'data/inbox/undecided_reminders.json'" in ship
    import importlib
    sys.path.insert(0, str(ROOT / "pipeline" / "ingest"))
    sw = importlib.import_module("sweep")
    calls = []

    def boom(*a, **k):
        calls.append(a)
        raise OSError("нет python")
    orig = sw.subprocess.run
    sw.subprocess.run = boom
    try:
        sw.remind_undecided()                      # не падает
    finally:
        sw.subprocess.run = orig
    assert calls and calls[0][0][-1] == "--write"


def test_reread_writer_survives_stale_index_lock_and_names_dirty_files(tmp_path, monkeypatch):
    """Писатель вычитки, 13 ноября 2026: (1) Bus error оставил пустой .git/index.lock —
    девять партий подряд получили «git pull --rebase не прошел»; теперь пустой замок
    без живого git снимается; (2) rebase не шел из-за чужих грязных файлов — журнал
    обязан их назвать; (3) commit не создан — HEAD сверяется (здесь — сама сверка)."""
    import subprocess as sp
    sys.path.insert(0, str(ROOT / "pipeline"))
    import reread_writer as rw
    git = lambda cwd, *a: sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd,
                                 capture_output=True, text=True, check=True)
    origin = tmp_path / "o.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    a, b = tmp_path / "a", tmp_path / "b"
    git(tmp_path, "clone", "-q", str(origin), str(a))
    (a / "x.txt").write_text("1")
    (a / "y.txt").write_text("1")
    git(a, "add", ".")
    git(a, "commit", "-q", "-m", "1")
    git(a, "push", "-q", "origin", "HEAD:main")
    git(tmp_path, "clone", "-q", str(origin), str(b))
    (b / "x.txt").write_text("2")
    git(b, "commit", "-q", "-am", "2")
    git(b, "push", "-q", "origin", "HEAD:main")
    monkeypatch.setattr(rw.ra, "ROOT", str(a))
    monkeypatch.setattr(rw.ra, "LOG", str(tmp_path / "log"))
    lock = a / ".git" / "index.lock"
    lock.write_text("")
    assert not rw.clear_stale_index_lock(git_running=True) and lock.exists(), "живой git — замок не трогаем"
    assert rw.clear_stale_index_lock(git_running=False) and not lock.exists()
    lock.write_text("x")
    assert not rw.clear_stale_index_lock(git_running=False), "непустой замок — не наш случай"
    lock.unlink()
    (a / "x.txt").write_text("чужая правка")
    before = rw.head()
    code, out = rw.pull()
    assert code and "x.txt" in out and "Грязные отслеживаемые файлы" in out
    assert rw.head() == before
    assert "x.txt" in (tmp_path / "log").read_text()


def test_removed_card_takes_its_signals_with_it(tmp_path):
    """Снятая карточка («не сделка», слияние) уносит свои признаки будущих сделок —
    в одном месте, `signals.sync_with_base` (13 ноября 2026: m216b чистил signals.json
    разовым скриптом, другие пути забывали). Настоящий случай — g0748e794
    («Росспиртпром» и «Башспирт»), у нее же дата одним годом: признак обязан остаться,
    пока карточка в базе."""
    import copy
    import signals
    data = json.loads((ROOT / "static" / "data" / "deals_promoted.json").read_text(encoding="utf-8"))
    path = str(tmp_path / "signals.json")
    signals._save(signals.load_existing(), path)
    card = next(d for d in data["deals"] if d["id"] == "g0748e794")
    assert card.get("status") == "Обсуждается"
    signals.sync_with_base(data, path)
    rows = signals.load_existing(path)
    assert any(r.get("deal_id") == "g0748e794" for r in rows), "карточка с годом вместо дня потеряла признаки"
    gone = copy.deepcopy(data)
    gone["deals"] = [d for d in gone["deals"] if d["id"] != "g0748e794"]
    signals.sync_with_base(gone, path)
    rows = signals.load_existing(path)
    assert not any(r.get("deal_id") == "g0748e794" for r in rows)
    deal_ids = {d["id"] for d in gone["deals"]}
    assert all(not r.get("deal_id") or r["deal_id"] in deal_ids for r in rows)


def test_reread_marathon_findings_on_real_cards():
    """Находки марафона вычитки 13 ноября 2026 — на настоящих карточках базы (значения
    полей скопированы: карточки поправят, а граница правила должна остаться).
    Блокирующие: сторона «менеджмент» и оценка эксперта в sum; остальные — подсказки."""
    import accept_card as ac
    import reread_queue as rq
    # (а) g88dcf73e: покупатель «Местный менеджмент»
    assert ac.party_placeholder({"buyer_name": "Местный менеджмент"}) == [("buyer_name", "Местный менеджмент")]
    for ok in ("Менеджмент «Ростелекома» во главе с Иваном Петровым", "ООО «Менеджмент Групп»", "Сергей Иванов"):
        assert not ac.party_placeholder({"buyer_name": ok}), ok
    assert ac.party_placeholder({"seller": "руководство компании"})
    # (б) g15b9d8e2: «Бурмистров оценивает покупку в 300–350 млн ₽», сумма «(по оценке)»
    est = {"id": "g15b9d8e2", "type": "M&A", "sum": "300–350 млн ₽ (по оценке)",
           "eco": {"sum": "300–350 млн ₽ (по оценке)", "val": "Конов цену не назвал. Гендиректор «INFOLine-Аналитики» "
                   "Михаил Бурмистров оценивает покупку в 300–350 млн ₽."}}
    assert ac.sum_is_expert_estimate(est)
    # Владелец, 18 ноября 2026: оценка эксперта в сумме — правильно; находка выключена.
    assert "sum_is_expert_estimate" not in {c for c, _t in ac.marathon_findings(est, {})}
    # g0bbc9e9e: «по неофициальным данным могла составить» — неофициальная цена сделки, не блокирует
    unoff = dict(est, sum="≈2 млрд ₽ (по оценке)", eco={"val": "Стороны цену не раскрывают; по неофициальным данным, "
                                                         "она могла составить около 2 млрд ₽."})
    assert not ac.sum_is_expert_estimate(unoff) and ac.sum_estimate_in_prose(unoff)
    assert "sum_estimate_prose" in {c for c, _t in ac.hints(unoff)}
    # g075e9738: «VK заплатила 2,5 млрд ₽; исходя из этой цены…» — цена, никаких находок
    paid = {"type": "M&A", "sum": "2,5 млрд ₽", "eco": {"val": "VK заплатила 2,5 млрд ₽; исходя из этой цены вся "
                                                         "компания стоит около 10 млрд ₽."}}
    assert not ac.sum_estimate_in_prose(paid)
    # (в) дата = день публикации первого источника, без date_basis
    day = {"type": "M&A", "status": "Закрыта", "date": "2026-07-01", "src": [["РБК", "https://x.ru/2026/07/01/a"]]}
    assert ac.date_is_article_day(day, records=[])
    assert not ac.date_is_article_day(dict(day, date_basis="registry"), records=[])
    assert not ac.date_is_article_day(dict(day, status="Обсуждается"), records=[])
    # (г) g3cd0f85e: M&A, а в прозе «аукцион на повышение с начальной ценой 10 млрд ₽»
    auc = {"type": "M&A", "eco": {"context": "Продажу на торгах объявил «Галс-Девелопмент»: аукцион на повышение с "
                                             "начальной ценой 10 млрд ₽ прошел 8 августа 2025 года."}}
    assert ac.auction_in_text(auc)
    assert not ac.auction_in_text(dict(auc, type="Продажа с торгов"))
    assert not ac.auction_in_text({"type": "M&A", "eco": {"context": "«Траст» продал пакет не через аукцион, а напрямую."}})
    # (д) g74fd5cdb: закрыта в декабре 2025, в law.struct — «в начале июня 2026 года … перешли к «Ленте»»
    late = {"status": "Закрыта", "date": "2025-12-10",
            "law": {"struct": "ООО «Земун» получило 99% в декабре 2025 года. В начале июня 2026 года 100% «РБФ Ритейл» "
                              "перешли к «Ленте».", "terms": "Покупатель обязан достроить завод до 2029 года."}}
    got = ac.late_event_in_terms(late, today="2026-11-13")
    assert [f for f, _s in got] == ["law.struct"] and "Ленте" in got[0][1]
    # блокирующие — только две; подсказки отметку не держат
    assert "party_placeholder" in set(rq.BLOCKING) & set(rq.SHORT_BLOCKING)
    assert "sum_is_expert_estimate" not in set(rq.BLOCKING) | set(rq.SHORT_BLOCKING)
    for hint in ("sum_estimate_prose", "date_is_article_day", "auction_in_text", "late_event_in_terms"):
        assert hint not in rq.BLOCKING


def test_milestone_snapshot_subject_is_entity_and_share():
    """Пост об этапе «Библио-Глобуса» (12 ноября 2026) вышел с «Предмет:
    Туроператор БГ» — именем профиля. Предмет снимка — общество и доля."""
    import review
    card = {"title": "x", "target": "t", "asset": "75% доли в ООО «Библио-Глобус Туроператор»",
            "eco": {"share": "75% доли в ООО «Библио-Глобус Туроператор»"}}
    snap = review.build_snapshot(card, {"t": {"name": "Туроператор БГ"}})
    assert snap["asset"] == "75% доли в ООО «Библио-Глобус Туроператор»"
    card2 = {"title": "y", "target": "t", "asset": "ООО «Рекитт Бенкизер» (завод бытовой химии в Клину)", "eco": {}}
    assert review.build_snapshot(card2, {"t": {"name": "Рекитт Бенкизер"}})["asset"] == "ООО «Рекитт Бенкизер»"


def test_sweep_commits_even_when_a_tracked_file_does_not_exist_yet(tmp_path, monkeypatch):
    """13 ноября 2026: файла напоминаний еще не было, `git add` со всеми путями
    отказывался добавлять что-либо, коммит не создавался, а прогон писал
    «Запушено» — отсев новостей с 12 ноября не доходил до main."""
    import subprocess, sweep
    repo = tmp_path / "r"; repo.mkdir()
    def g(*a):
        return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
    (repo / "data" / "inbox").mkdir(parents=True)
    (repo / "data" / "inbox" / "moderation_state.json").write_text("{}")
    g("add", "-A"); g("commit", "-qm", "init")
    (repo / "data" / "inbox" / "moderation_state.json").write_text('{"x": 1}')
    monkeypatch.setattr(sweep, "ROOT", str(repo))
    monkeypatch.setattr(sweep, "git", lambda *a: g(*a))
    calls = []
    real = sweep.git
    monkeypatch.setattr(sweep, "git", lambda *a: (calls.append(a), g(*a))[1] if a[0] not in ("pull", "push") else
                        subprocess.CompletedProcess(a, 0, "", ""))
    assert sweep.commit_and_push("тест") == 0
    assert "moderation_state" in g("show", "--stat", "HEAD").stdout, "коммит не создан"


# --- Карточка-двойник: новая карточка о сделке, которая уже есть в базе (13 ноября 2026) ---

def _twin_base():
    """Срез базы 13 ноября 2026: две карточки, чьи дубли дошли до кнопки владельца,
    и законные пары, которые блокировать нельзя."""
    comps = {
        "g9da3df10": {"name": "ФСК"}, "g54ecc168": {"name": "Комфорт"}, "g2aba7ae9": {"name": "К+"},
        "g1279140f": {"name": "Библио-Глобус Туроператор"},
        "g549ab474": {"name": "ООО «РВБ» (Wildberries & Russ)"},
        "sheremetyevo": {"name": "Международный аэропорт Шереметьево (МАШ)"},
        "g1581ce50": {"name": "Агро-Белогорье"}, "g924985ab": {"name": "Русагро"},
        "g04181f17": {"name": "Polymatica"}, "gda7d982b": {"name": "Софтлайн"}, "ged6b4e16": {"name": "БФТ-Холдинг"},
        "g4a98b303": {"name": "Rockwool Россия"}, "gtrust": {"name": "Банк «Траст»"},
    }
    deals = [
        {"id": "g93df6a58", "date": "2026-09-14", "status": "Закрыта", "sum": "700 млн ₽",
         "title": "Группа «К+» купила 50% группы «Комфорт» у ГК ФСК",
         "asset": "50% долей в группе «Комфорт»", "seller": "ГК ФСК", "seller_id": "g9da3df10",
         "target": "g54ecc168", "buyer": "g2aba7ae9",
         "src": [["Ведомости", "https://www.vedomosti.ru/realty/articles/2026/11/10/1243876-fsk-vishla-iz-kapitala"]],
         "discovery_src": [["dealsma (Telegram)", "https://t.me/dealsma/7558"]]},
        {"id": "g4afd35d0", "date": "2026", "status": "Обсуждается", "sum": "40 млрд ₽ (по оценке)",
         "title": "Wildberries & Russ может купить 75% «Библио-Глобуса»",
         "asset": "75% доли в ООО «Библио-Глобус Туроператор»", "target": "g1279140f",
         "seller": "Международный аэропорт Шереметьево", "seller_id": "sheremetyevo",
         "buyer_name": "Wildberries & Russ",
         "src": [["РБК", "https://www.rbc.ru/business/21/10/2026/6a984fb19a794798cb018b5c"]],
         "events": [{"kind": "approval", "date": "2026-11-12",
                     "source": ["Rusbase", "https://rb.ru/news/wildberries-kupit-75-biblio-globusa/"]}]},
        {"id": "g97d9fa60", "date": "2024-11-13", "status": "Закрыта", "sum": "31 млрд ₽",
         "title": "«Русагро» купила 77,5% «Агро-Белогорья»", "target": "g1581ce50", "buyer": "g924985ab",
         "seller": "Владимир Зотов и Лариса Ковалева",
         "src": [["Интерфакс", "https://www.interfax.ru/business/991408"]]},
        {"id": "g91ef0733", "date": "2022-12-22", "status": "Закрыта", "sum": "239 млн ₽",
         "title": "Softline купил 51% Polymatica", "target": "g04181f17", "buyer": "gda7d982b",
         "seller": "Григорий Воротынцев",
         "src": [["CNews", "https://www.cnews.ru/news/top/2026-04-06_softline_za_230_millionov_pereprodal"]]},
        {"id": "g8d64901c", "date": "2025-12-31", "status": "Закрыта", "sum": None,
         "title": "Российские заводы Rockwool переданы во временное управление указом президента",
         "target": "g4a98b303", "asset": "100% ООО «Роквул»",
         "src": [["Интерфакс", "https://www.interfax.ru/business/1090450"]]},
        {"id": "gtrust1", "date": "2026-10-01", "status": "Закрыта", "sum": "1,2 млрд ₽",
         "title": "Банк «Траст» продал завод «Алмаз»", "asset": "завод «Алмаз»",
         "seller": "Банк «Траст»", "seller_id": "gtrust",
         "src": [["Интерфакс", "https://www.interfax.ru/business/1"]]},
    ]
    return {"deals": deals, "companies": comps,
            "match_keys": {"g9da3df10": ["фск", "группа фск"],
                           "g549ab474": ["ооо рвб (wildberries & russ)", "рвб", "wildberries & russ"]}}


def _twin_cases():
    komfort = {"id": "g5540db5e", "date": "2026-09-14", "status": "Закрыта", "sum": "700 млн ₽",
               "title": "Группа «К+» купила у ФСК 50% управляющей компании «Комфорт»",
               "asset": "50% УК «Комфорт»", "seller": "ГК ФСК", "seller_id": "g9da3df10", "buyer_name": "Группа «К+»",
               "src": [["Ведомости", "https://www.vedomosti.ru/realty/articles/2026/11/10/1243876-fsk-vishla-iz-kapitala"]],
               "discovery_src": [["Mergers.ru", "https://mergers.ru/news/GK-FSK-vyshla-iz-kapitala-87771"]]}
    biblio = {"id": "ga241b1af", "date": "2026-11-12", "status": "Обсуждается", "sum": "40 млрд ₽",
              "title": "РВБ может купить 75% туроператора «Библио-Глобус» у «Шереметьево»",
              "asset": "Библио-Глобус Туроператор", "target": "g1279140f", "buyer": "g549ab474",
              "seller": "Шереметьево", "seller_id": "sheremetyevo",
              "src": [["ТАСС", "https://tass.ru/ekonomika/28312079"],
                      ["Интерфакс", "https://www.interfax.ru/business/1128644"]]}
    return komfort, biblio


def test_card_twin_catches_both_duplicates_of_13_november():
    """«К+» / «Комфорт» (та же статья, сумма и дата) и «Библио-Глобус» (тот же
    предмет и продавец, сделка открыта) — обе карточки дошли до кнопки владельца
    при живых карточках базы. Двойник назван по id."""
    import card_twin
    base = _twin_base()
    komfort, biblio = _twin_cases()
    assert [t[0] for t in card_twin.twins(komfort, base)] == ["g93df6a58"]
    assert [t[0] for t in card_twin.twins(biblio, base)] == ["g4afd35d0"]
    # «Библио-Глобус» ловится и без суммы (предмет + продавец + обе открыты),
    # и без профиля предмета — по названию в кавычках с падежом.
    no_sum = dict(biblio, sum="Не раскрыта")
    assert card_twin.twins(no_sum, base)
    by_name = dict(biblio, target=None, asset="75% туроператора «Библио-Глобуса»")
    assert card_twin.twins(by_name, base)
    text = card_twin.finding_text(card_twin.twins(biblio, base))
    assert "g4afd35d0" in text and "checked.duplicate_card" in text and "ё" not in text


def test_card_twin_catches_a_closing_of_a_purchase_we_already_follow():
    """29 декабря 2026: новость о закрытии ВТБ / финтех Wildberries завела новую
    карточку рядом с открытой «ВТБ собирается купить долю в WB Банке»."""
    import card_twin
    comps = {"gvtb": {"name": "ВТБ"}, "gwb": {"name": "Wildberries"}, "gx": {"name": "Икс"}}
    plan = {"id": "o1", "title": "ВТБ собирается купить долю в WB Банке", "status": "Обсуждается", "date": "2026",
            "buyer": "gvtb", "target": "gwb", "src": [["А", "https://a.ru/1"]], "eco": {}}
    done = {"id": "n1", "title": "ВТБ купил долю в финтех-активах Wildberries", "status": "Закрыта",
            "date": "2026-12-29", "buyer": "gvtb", "target": "gwb", "src": [["Б", "https://b.ru/2"]], "eco": {}}
    base = {"deals": [plan], "companies": comps, "match_keys": {}}
    assert [t[0] for t in card_twin.twins(done, base)] == ["o1"]
    # Другой покупатель того же предмета — другая сделка; закрытая прежняя покупка — тоже.
    assert card_twin.twins(dict(done, buyer="gx"), base) == []
    assert card_twin.twins(done, {"deals": [dict(plan, status="Закрыта")], "companies": comps, "match_keys": {}}) == []


def test_card_twin_does_not_block_lawful_pairs():
    """У одного предмета и одной стороны законно бывает несколько сделок."""
    import card_twin
    base = _twin_base()
    lawful = [
        # второй пакет тому же покупателю у того же продавца: другая сумма, обе закрыты
        {"id": "n1", "date": "2024-09-27", "status": "Закрыта", "sum": "2,5 тыс. ₽",
         "title": "Группа «Русагро» купила 25% ГК «Агро-Белогорье»", "target": "g1581ce50",
         "buyer": "g924985ab", "seller": "Владимир Зотов",
         "src": [["Интерфакс", "https://www.interfax.ru/business/991408"]]},
        # перепродажа через три года: та же статья в источниках, тот же предмет,
        # близкая сумма — но покупатель прошлой сделки теперь продавец
        {"id": "n2", "date": "2026-01-14", "status": "Закрыта", "sum": "230 млн ₽ за 49%",
         "title": "БФТ-Холдинг купил у «Софтлайна» 49% разработчика платформы Polymatica",
         "asset": "49% ООО «Полиматика Рус»", "target": "g04181f17", "buyer": "ged6b4e16",
         "seller": "ГК «Софтлайн»", "seller_id": "gda7d982b",
         "src": [["CNews", "https://www.cnews.ru/news/top/2026-04-06_softline_za_230_millionov_pereprodal"]]},
        # покупка актива после временного управления: тот же предмет и общая статья
        {"id": "n3", "date": "2026-02-09", "status": "Обсуждается", "sum": "Не раскрыта",
         "title": "РСА собирается купить российские заводы Rockwool", "target": "g4a98b303",
         "seller": "Rockwool A/S", "src": [["Интерфакс", "https://www.interfax.ru/business/1090450"]]},
        # серийный продавец: «Траст» продает другой актив за ту же сумму в те же дни
        {"id": "n4", "date": "2026-10-10", "status": "Закрыта", "sum": "1,2 млрд ₽",
         "title": "Банк «Траст» продал ТЦ «Родник»", "asset": "ТЦ «Родник»",
         "seller": "Банк «Траст»", "seller_id": "gtrust",
         "src": [["Интерфакс", "https://www.interfax.ru/business/2"]]},
    ]
    for card in lawful:
        assert card_twin.twins(card, base) == [], (card["id"], card_twin.twins(card, base))
    # карточка базы с соседями не сверяется: проверка — для новой карточки
    assert card_twin.twins(base["deals"][0], base) == []


def test_acceptance_blocks_card_twin_until_reader_names_a_reason():
    """Находка `duplicate_card` держит штамп приемки; «это другая сделка» —
    причиной в accepted_notes.checked."""
    import accept_card
    base = _twin_base()
    base["telegram_posts"] = {}
    _komfort, biblio = _twin_cases()
    found = [t for c, t in accept_card.findings(biblio, base) if c == "duplicate_card"]
    assert len(found) == 1 and "g4afd35d0" in found[0], found
    assert "duplicate_card" in accept_card.CHECKED_CODES
    closed = accept_card.findings(biblio, base, waived_checked={"duplicate_card": "другой пакет"})
    assert "duplicate_card" not in {c for c, _t in closed}


def test_send_plan_does_not_show_card_twin(monkeypatch, tmp_path):
    """Принятая и дважды прочитанная карточка-двойник в консоль не уходит: показ
    сверяет ее с базой еще раз (базу могла дополнить другая сессия) и с соседями
    по очереди. С причиной читателя — уходит."""
    import send_drafts
    import promote
    base = _twin_base()
    base_path = tmp_path / "deals_promoted.json"
    base_path.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    stamps = {"type": "M&A", "ind": "Недвижимость", "reviewed": "2026-10-27", "accepted": "2026-10-27",
              "second_read": "2026-10-27", "eco": {}, "law": {}}
    komfort, _biblio = _twin_cases()
    komfort.update(stamps)
    other = dict(stamps, id="gA", title="Сделка А", status="Закрыта", date="2026-10-27",
                 buyer_name="ООО «А»", asset="сеть «Б»", src=[["Ъ", "https://www.kommersant.ru/doc/1"]])
    # вторая карточка очереди о той же сделке, что `other`: тот же адрес, сумма, дата
    other.update(sum="5 млрд ₽")
    queue_twin = dict(other, id="gA2", title="Сделка А, пересказ")
    pending = {"cards": [komfort, other, queue_twin]}
    monkeypatch.setattr(send_drafts, "DATA", str(base_path))
    monkeypatch.setattr(promote, "load_pending", lambda: pending)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: {"g5540db5e", "gA", "gA2"})
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {})
    monkeypatch.setattr(send_drafts, "site_shown", lambda: {})
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(promote, "load_state", lambda: {}, raising=False)

    def shown_ids():
        plan, *_rest = send_drafts.build_plan()
        return {item["id"] for _t, _k, (kind, item, _m) in plan if kind == "card"}

    assert shown_ids() == set(), "двойники базы и очереди ушли в консоль"
    komfort["accepted_notes"] = {"checked": {"duplicate_card": "другой пакет: вторые 50%"}}
    pending["cards"].remove(queue_twin)
    assert shown_ids() == {"g5540db5e", "gA"}


def test_party_name_check_spares_camelcase_brand():
    """13 ноября 2026: «НордЭнергоГрупп» (продавец g4d2a7b61) проверка падежа
    приняла за родительный и остановила публикацию; «Автодома» ловится как раньше."""
    import review
    assert review.name_is_nominative("НордЭнергоГрупп") is None
    assert review.name_is_nominative("Сетново Групп") is None
    assert review.name_is_nominative("Автодома")


def test_stake_acquired_is_stored_as_a_number_and_text_is_caught():
    """14 ноября 2026: доля из таблицы правок легла в очередь текстом («29.99»),
    приемка ее пропустила, а тест базы остановил выпуск одобренных карточек."""
    import deal_multiples
    import accept_card
    assert deal_multiples.stake_number('29.99') == 29.99 and deal_multiples.stake_number('5') == 5
    assert isinstance(deal_multiples.stake_number('5'), int) and deal_multiples.stake_number('9,72') == 9.72
    base = {'deals': [], 'companies': {}}
    card = {'id': 'x', 'title': 'А купил 5% Б', 'stake_acquired': '5'}
    assert 'stake_acquired_invalid' in [k for k, _ in accept_card.findings(card, base)]
    card['stake_acquired'] = 5
    assert 'stake_acquired_invalid' not in [k for k, _ in accept_card.findings(card, base)]


def test_a_posted_milestone_is_not_waiting_whatever_id_the_event_carries():
    """14 ноября 2026: пост об этапе «Арнеста» вышел по кнопке, а напоминалка
    два дня писала «не опубликован»: событие от притока носило номер
    «closed-2026-11-12», отметку поста сайт ставит по «<сделка>-<вид>»."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('send_telegram_m', 'pipeline/publish/send_telegram.py')
    st = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(st)
    event = {'id': 'closed-2026-11-12', 'kind': 'closed', 'date': '2026-11-12', 'newsworthy': True,
             'headline': 'А завершил покупку Б', 'milestone_drafted_at': '2026-11-12T16:55:42+00:00'}
    deals = [{'id': 'dealx', 'title': 'А покупает Б', 'events': [event]}]
    assert st.milestone_candidates(deals, {}) and not st.milestone_candidates(deals, {'dealx-closed': {'message_id': 1}})
    assert not st.milestone_candidates(deals, {'closed-2026-11-12': {'message_id': 1}})
    import review
    card = {'id': 'dealx', 'title': 'А покупает Б', 'type': 'M&A', 'status': 'Закрыта', 'date': '2026-11-12',
            'events': [dict(event, newsworthy=False)]}
    marked = review.mark_milestone(card, 'closed')
    assert marked is not None and card['events'][0]['id'] == 'dealx-closed'


def test_raw_screen_refuses_to_drop_news_already_shown_or_decided(tmp_path, monkeypatch):
    """Новость, которая уже ушла в консоль или по которой на сайте лежит
    решение, автоотсев не трогает (ТК Prisma, 16 ноября 2026)."""
    import approve
    import promote
    import raw_screen
    drafts = [{"draft_id": "dS", "title": "Показанная владельцу новость о продаже комплекса"},
              {"draft_id": "dD", "title": "Новость, по которой уже нажали кнопку"}]
    _write_hold_file(tmp_path, "2026-11-16.json", drafts)
    monkeypatch.setattr(raw_screen, "HOLD_DIR", str(tmp_path / "data" / "inbox" / "hold"))
    state_path = tmp_path / "moderation_state.json"
    monkeypatch.setattr(promote, "STATE", str(state_path))
    promote.save_state({"decided_raw": {}, "sent_raw": ["dS"]})
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([{"deal_id": "dD", "verdict": "take"}], None))
    assert raw_screen.apply_drop(["dS"], "повтор", write=True) == 1
    assert raw_screen.apply_drop(["dD"], "повтор", write=True) == 1
    assert promote.load_state()["decided_raw"] == {}
    # в смешанном списке показанная остается, остальные отсеиваются (18 ноября 2026)
    _write_hold_file(tmp_path, "2026-11-16.json", drafts + [{"draft_id": "dX", "title": "Обзор рынка вейпов"}])
    assert raw_screen.apply_drop(["dS", "dX"], "не сделка", write=True) == 0
    assert promote.load_state()["decided_raw"] == {"dX": "auto-drop"}


def test_private_reminder_reshows_the_same_items_in_the_console(monkeypatch, tmp_path):
    """Напомнили в личку — то же самое тут же показано в консоли заново, с кнопками
    (владелец, 17 ноября 2026: «чтобы мы смогли ткнуть»). Вне окна и без отправки — не показываем."""
    from datetime import datetime, timedelta, timezone
    import remind_undecided as ru
    _frozen_digest(monkeypatch)
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "111")
    noon = datetime(2026, 11, 12, 9, 0, tzinfo=timezone.utc)
    card, data = _silence_fixture(noon)
    files = _reminder_files(tmp_path, card, data)
    shown = []
    ru.run(write=True, now=noon - timedelta(hours=12), sender=lambda c, t: True, reshow=shown.append, **files)
    assert shown == []                                   # ночь: не напомнили — и не показали
    ru.run(write=True, now=noon, sender=lambda c, t: True, reshow=shown.append, **files)
    assert len(shown) == 1 and "card:%s" % card["id"] in shown[0]
    assert all(k.startswith(("card:", "milestone:")) for k in shown[0])
    ru.run(write=True, now=noon + timedelta(hours=1), sender=lambda c, t: True, reshow=shown.append, **files)
    assert len(shown) == 1                               # в те же сутки повторно не показываем


def test_reshow_waiting_builds_post_messages_with_buttons():
    """Карточка на сайте, чей пост ждет кнопки, показывается заново проектом поста
    с теми же кнопками и пометкой, что это напоминание."""
    import sys
    sys.path.insert(0, str(Path("pipeline/publish")))
    import reshow_waiting
    data = json.loads(Path("static/data/deals_promoted.json").read_text(encoding="utf-8"))
    deal = next(d for d in data["deals"] if d.get("status") == "Закрыта" and d.get("buyer"))
    out = reshow_waiting.messages(["post:%s" % deal["id"], "post:нет-такой"], data)
    assert len(out) == 1
    key, text, keyboard = out[0]
    assert key == "post:%s" % deal["id"] and text.startswith(reshow_waiting.AGAIN)
    assert "mod:%s:post_ok" % deal["id"] in json.dumps(keyboard)
    assert reshow_waiting.awaiting_post_ids(run=lambda: "x\nЖдут кнопки «Пост в канал» в консоли: 2 — g1, g2\n") == ["g1", "g2"]
    assert reshow_waiting.awaiting_post_ids(run=lambda: "ничего") == []


def test_post_draft_is_caught_up_when_the_site_showed_only_the_card():
    """Сайт показал карточку, а проект поста у него не ушел (снимка поста нет) —
    рутина досылает пост, а не ставит отметку «показан» (17 ноября 2026, «Битл»/«Раундс»)."""
    from datetime import datetime, timedelta, timezone
    import send_drafts
    now = datetime(2026, 11, 17, 9, 0, tzinfo=timezone.utc)
    # дата сделки — от сегодняшнего дня: свежесть (30 дней) считается по часам машины, и
    # вписанное «2026-11-10» 11 декабря 2026 перестало быть свежим — тест упал сам собой
    fresh = {"id": "g1", "date": (datetime.now(timezone.utc) - timedelta(days=3)).date().isoformat(),
             "title": "A купил B", "from_ingest": True}
    old = (now - timedelta(minutes=10)).replace(tzinfo=None).isoformat()
    just = (now - timedelta(seconds=30)).replace(tzinfo=None).isoformat()
    assert send_drafts.post_missing({"shown_at": old}, fresh, now) is True
    assert send_drafts.post_missing({"shown_at": just}, fresh, now) is False          # сервер еще шлет пост
    assert send_drafts.post_missing({"shown_at": old, "post_preview": "<b>x</b>"}, fresh, now) is False
    assert send_drafts.post_missing({"shown_at": old}, dict(fresh, date="2019-01-01"), now) is False   # в канал не идет
    assert send_drafts.post_missing(None, fresh, now) is False


def test_console_topics_tell_unreachable_from_missing(monkeypatch):
    """Сайт не ответил списком тем — это «номер темы неизвестен», а не «темы нет»:
    по этому признаку показ карточек откладывается, а не уходит в общую ленту
    (17 ноября 2026, «Логика молока» в «Общей информации»)."""
    import sys
    sys.path.insert(0, str(Path("pipeline")))
    import console_topics
    import httpx
    monkeypatch.setenv("MODERATION_TOKEN", "t")
    monkeypatch.delenv("TELEGRAM_TOPIC_DECISION", raising=False)
    monkeypatch.setattr(console_topics, "_cache", None)

    def boom(*a, **k):
        raise httpx.ConnectError("reset")
    monkeypatch.setattr(httpx, "get", boom)
    assert console_topics.thread_id("decision") is None and console_topics.unreachable() is True

    class Ok:
        status_code = 200

        def json(self):
            return {"topics": {}}
    monkeypatch.setattr(console_topics, "_cache", None)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: Ok())
    assert console_topics.thread_id("decision") is None and console_topics.unreachable() is False


# ---- Показ в консоли: захват на сайте, сбой базы, сбой отправки (ревизия 17 ноября 2026) ----

class _FakeSite:
    """Память показа на сайте для тестов send_drafts: захват, запись, снятие."""

    def __init__(self):
        self.cards, self.mode, self.calls = {}, "ok", []

    @staticmethod
    def _now():
        from datetime import datetime
        return datetime.utcnow().isoformat(timespec="seconds")

    def shown(self):
        return None if self.mode == "down" else {"cards": {k: dict(v) for k, v in self.cards.items()}, "raw": []}

    def post(self, url, json=None, timeout=None):
        self.calls.append((url.rsplit("/api/moderation/", 1)[-1], json))
        ids = [c["id"] for c in (json or {}).get("cards") or []]

        class R:
            status_code = 200
            body = {}

            def json(self):
                return self.body
        r = R()
        if self.mode == "down":
            r.status_code = 503
        elif self.mode == "empty":          # сервер старой версии при сбое базы: 200 и пустой список
            r.body = {"claimed": []}
        elif url.endswith("/shown/release"):
            for i in ids:
                self.cards.pop(i, None)
            r.body = {"released": len(ids)}
        elif (json or {}).get("claim"):
            r.body = {"claimed": [i for i in ids if i not in self.cards]}
            for i in r.body["claimed"]:
                self.cards[i] = {"shown_at": self._now()}
        else:
            for c in (json or {}).get("cards") or []:
                self.cards.setdefault(c["id"], {"shown_at": self._now()})
                if c.get("post_preview"):
                    self.cards[c["id"]]["post_preview"] = c["post_preview"]
            r.body = {"recorded": len(ids)}
        return r


def _send_drafts_with_site(monkeypatch, tmp_path, send_ok=lambda text: True):
    """send_drafts.main(write=True) на одной готовой карточке gS и подменном сайте."""
    import httpx
    import promote
    import send_drafts
    card = {"id": "gS", "title": "Сделка S", "status": "Закрыта", "date": "2026-10-27", "type": "M&A", "ind": "Банки",
            "buyer_name": "ООО «С»", "asset": "сеть «Т»", "src": [["Ъ", "https://www.kommersant.ru/doc/3"]],
            "reviewed": "2026-10-27", "accepted": "2026-10-27", "second_read": "2026-10-27", "eco": {}, "law": {}}
    pending_path, state_path = tmp_path / "pending.json", tmp_path / "state.json"
    pending_path.write_text(json.dumps({"cards": [card]}, ensure_ascii=False), encoding="utf-8")
    state_path.write_text("{}", encoding="utf-8")
    site, sent = _FakeSite(), []
    monkeypatch.setattr(send_drafts, "PENDING", str(pending_path))
    monkeypatch.setattr(promote, "PENDING", str(pending_path))
    monkeypatch.setattr(promote, "STATE", str(state_path))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["-100"])
    monkeypatch.setattr(send_drafts, "PAUSE", 0)
    monkeypatch.setattr(send_drafts.time, "sleep", lambda s: None)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "answered_cards", lambda: {})
    monkeypatch.setattr(send_drafts, "site_shown", site.shown)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: [])
    monkeypatch.setattr(send_drafts, "goes_to_channel", lambda c: True)
    monkeypatch.setattr(send_drafts.console_topics, "thread_id", lambda kind: None)
    monkeypatch.setattr(send_drafts.card_twin, "blocked", lambda *a, **k: None)
    monkeypatch.setattr(httpx, "post", site.post)
    monkeypatch.setattr(send_drafts, "send_one",
                        lambda client, token, chat, text, kb, thread=None, html=False:
                        bool(send_ok(text)) and (sent.append(text) or True))
    read = lambda: json.loads(pending_path.read_text(encoding="utf-8"))["cards"][0]
    return send_drafts, site, sent, read


def test_site_failure_on_claim_is_not_read_as_shown_by_another(monkeypatch, tmp_path):
    """17 ноября 2026 (gcdfb645f): база сайта отвечала ошибкой, захват показа вернул
    пустой список, рутина прочитала это как «показал другой» и поставила карточке обе
    отметки показа — хотя карточку не показывал никто. Отметки — только когда память
    сайта карточку помнит; сбой и отказ без записи — «не шлю и не помечаю»."""
    send_drafts, site, sent, read = _send_drafts_with_site(monkeypatch, tmp_path)
    for mode in ("empty", "down"):
        site.mode = mode
        assert send_drafts.claim_show("gS") is None, mode
    site.mode = "empty"
    send_drafts.main(write=True)
    assert sent == [] and not read().get("draft_sent") and not read().get("post_draft_sent"), read()
    # Память сайта карточку помнит — это и есть явное «показал другой».
    site.mode = "ok"
    site.cards["gS"] = {"shown_at": "2026-11-17T09:00:00", "post_preview": "<b>Пост</b>"}
    assert send_drafts.claim_show("gS") is False
    send_drafts.main(write=True)
    assert sent == [] and read().get("draft_sent") and read().get("post_draft_sent")


def test_failed_card_send_releases_the_show_claim(monkeypatch, tmp_path):
    """Ревизия 17 ноября 2026: запуск занял показ карточки на сайте, а отправка в
    Telegram не прошла — запись показа оставалась, следующий запуск считал карточку
    показанной и досылал один пост. Захват снимается, пост без карточки не уходит."""
    send_drafts, site, sent, read = _send_drafts_with_site(
        monkeypatch, tmp_path, send_ok=lambda text: not text.startswith("🗂"))
    send_drafts.main(write=True)
    assert sent == [], "пост ушел без карточки: %r" % sent
    assert "gS" not in site.cards, "захват показа остался на сайте"
    assert [c for c in site.calls if c[0] == "shown/release"]
    assert not read().get("draft_sent") and not read().get("post_draft_sent"), read()
    assert "_skip_this_run" not in read()


def test_a_run_that_claimed_the_card_sends_its_post_draft_too(monkeypatch, tmp_path):
    """Ревизия 17 ноября 2026: захват показа пишет на сайт запись ДО отправки карточки.
    Проект поста той же карточки видел эту запись, принимал свой захват за чужой показ и
    не уходил: запуск показывал карточку без проекта поста («почему скинули проект
    карточки, но не скинули проект поста?»), пост досылался только следующим запуском."""
    send_drafts, site, sent, read = _send_drafts_with_site(monkeypatch, tmp_path)
    send_drafts.main(write=True)
    assert len(sent) == 2 and sent[0].startswith("🗂") and "📣" in sent[1], [t[:40] for t in sent]
    assert read().get("draft_sent") and read().get("post_draft_sent") and read().get("post_preview")
    assert site.cards["gS"].get("post_preview"), "снимок поста не записан на сайт"
    send_drafts.main(write=True)
    assert len(sent) == 2, "второй запуск показал то же самое еще раз"


def test_shown_raw_news_without_an_answer_still_counts_as_waiting(tmp_path, monkeypatch):
    """Ревизия 17 ноября 2026: показ пишет в `raw_titles` значение `sent`, а общий счет
    «ждет человека» читал любую запись как решение — показанная и не отвеченная новость
    выпадала из отчета, сводки дня и кнопки «Сомнительные новости» (в файле дня ждали
    четыре, счетчик говорил 0). Показ — не решение; второй раз новость при этом не
    показывается, и отсеву она не предлагается."""
    import ops_status, readiness, promote, raw_screen, send_drafts
    drafts = [{"draft_id": "d1", "title": "Показана, ответа нет", "url": "https://example.com/1", "date": "2026-11-17"},
              {"draft_id": "d2", "title": "Показана, отброшена", "url": "https://example.com/2", "date": "2026-11-17"},
              {"draft_id": "d3", "title": "Еще не показана", "url": "https://example.com/3", "date": "2026-11-17"}]
    state = {"decided_raw": {"d2": "drop"}, "sent_raw": ["d1", "d2"],
             "raw_titles": {promote.raw_key("Показана, ответа нет"): "sent",
                            promote.raw_key("Показана, отброшена"): "drop"},
             "raw_sent_titles": {"d1": "Показана, ответа нет", "d2": "Показана, отброшена"}}
    assert [d["draft_id"] for d in readiness.undecided_raw(drafts, state)] == ["d1", "d3"]
    inbox = tmp_path / "inbox"
    (inbox / "hold").mkdir(parents=True)
    (inbox / "hold" / "2026-11-17.json").write_text(json.dumps({"drafts": drafts}, ensure_ascii=False), encoding="utf-8")
    (inbox / "moderation_state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    pending = tmp_path / "pending.json"
    pending.write_text('{"cards": []}', encoding="utf-8")
    assert ops_status.doubted_count(str(pending), str(inbox)) == 1, "показанная без ответа не посчитана"
    # Отсеву показанное не предлагается.
    monkeypatch.setattr(raw_screen, "all_raw_drafts", lambda: drafts)
    assert [d["draft_id"] for d in raw_screen.undecided(state)] == ["d3"]
    # И второй раз владельцу не уходит.
    monkeypatch.setattr(promote, "load_pending", lambda: {"cards": []})
    monkeypatch.setattr(promote, "load_state", lambda: json.loads(json.dumps(state)), raising=False)
    monkeypatch.setattr(send_drafts, "site_pending_ids", lambda: None)
    monkeypatch.setattr(send_drafts, "site_shown", lambda: None)
    monkeypatch.setattr(send_drafts, "latest_hold_drafts", lambda: drafts)
    plan, *_rest = send_drafts.build_plan()
    assert [item["draft_id"] for _t, _k, (kind, item, _m) in plan if kind == "raw"] == ["d3"]


def test_sweep_warns_about_an_unapplied_decision_of_any_age(monkeypatch, capsys):
    """Ревизия 17 ноября 2026: решение, нажатое вечером в 21:55, к утреннему забору
    (08:50) старше трех часов. `publication_busy` такие отбрасывает (ждать с push из-за
    них незачем), и забор по тому же списку о решении не предупреждал — оно ждало
    публикации в 10:05. Предупреждение — о любом не примененном решении старше 30 минут."""
    import sys
    from datetime import datetime, timedelta, timezone
    sys.path.insert(0, "pipeline")
    sys.path.insert(0, "pipeline/ingest")
    import publication_busy
    import sweep
    now = datetime(2026, 11, 18, 5, 50, tzinfo=timezone.utc)                 # 08:50 МСК
    evening = {"id": 1, "deal_id": "gnight1", "verdict": "approve",
               "created_at": (now - timedelta(hours=11)).replace(tzinfo=None).isoformat()}   # 21:55 МСК
    fresh = {"id": 2, "deal_id": "gfresh1", "verdict": "approve",
             "created_at": (now - timedelta(minutes=5)).replace(tzinfo=None).isoformat()}
    note = dict(evening, id=3, verdict="note")
    assert publication_busy.waiting([evening, fresh, note], now) == [fresh], "ожидание перед push — без старых"
    assert publication_busy.waiting([evening, fresh, note], now, stale_h=None) == [evening, fresh]
    monkeypatch.setattr(publication_busy, "busy",
                        lambda stale_h=publication_busy.STALE_H:
                        publication_busy.waiting([evening, fresh, note], now, stale_h=stale_h))
    old = sweep.stale_decisions_warning(now)
    assert [d["deal_id"] for d in old] == ["gnight1"], old
    assert "gnight1" in capsys.readouterr().out


def test_ship_decisions_derives_facts_in_its_worktree_and_names_unpushed_commits(tmp_path, monkeypatch):
    """Ревизия 17 ноября 2026. (1) Пересчет фактов запускался скриптом ОСНОВНОЙ копии, а
    тот берет базу по своему расположению — пересчитывалась не та база, в которую
    применили решение. (2) Команда пушит только свою рабочую копию; коммит, оставшийся в
    основной, не уезжал, а в конце стояло «ГОТОВО». Теперь такие коммиты названы."""
    import importlib.util, os, pathlib, subprocess
    spec = importlib.util.spec_from_file_location('ship_decisions', pathlib.Path('pipeline/publish/ship_decisions.py'))
    sd = importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
    assert sd.FACTS_DERIVE.startswith(sd.WORK + os.sep)
    source = pathlib.Path('pipeline/publish/ship_decisions.py').read_text(encoding='utf-8')
    assert "os.path.join(ROOT, 'pipeline', 'facts_derive.py')" not in source
    assert source.index('left = unpushed_in_main()') < source.index("log('ГОТОВО: решения применены, база в main")

    def g(*a, cwd):
        r = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd,
                           capture_output=True, text=True, check=False)
        assert r.returncode == 0, r.stderr
        return r.stdout
    origin, work = tmp_path / 'origin.git', tmp_path / 'main'
    g('init', '-q', '--bare', '-b', 'main', str(origin), cwd=tmp_path)
    g('clone', '-q', str(origin), str(work), cwd=tmp_path)
    (work / 'a.txt').write_text('1', encoding='utf-8')
    g('add', 'a.txt', cwd=work); g('commit', '-q', '-m', 'первый', cwd=work)
    g('push', '-q', 'origin', 'HEAD:main', cwd=work)
    monkeypatch.setattr(sd, 'ROOT', str(work))
    assert sd.unpushed_in_main() == []
    (work / 'a.txt').write_text('2', encoding='utf-8')
    g('commit', '-q', '-am', 'коммит, который не уехал', cwd=work)
    left = sd.unpushed_in_main()
    assert len(left) == 1 and 'не уехал' in left[0], left
    g('push', '-q', 'origin', 'HEAD:main', cwd=work)
    assert sd.unpushed_in_main() == []


def test_drop_pending_asks_the_site_for_an_owner_decision_first(tmp_path, monkeypatch, capsys):
    """13 ноября 2026: агент снял из очереди карточки, по которым владелец уже нажал
    «Опубликовать», — решение осталось на сайте навсегда, владельцу никто не ответил.
    Перед снятием спрашивается сайт: есть не примененное решение — отказ; сайт не
    ответил — с --write тоже отказ; заметка решением не считается."""
    import approve, drop_pending, promote
    card = {"id": "gdrop1", "title": "Аукцион вещей", "src": [["Ъ", "https://example.com/a"]]}
    pending_path, base_path = tmp_path / "pending.json", tmp_path / "base.json"
    pending_path.write_text(json.dumps({"cards": [card]}, ensure_ascii=False), encoding="utf-8")
    base_path.write_text('{"deals": []}', encoding="utf-8")
    monkeypatch.setattr(drop_pending, "PENDING", str(pending_path))
    monkeypatch.setattr(drop_pending, "BASE", str(base_path))
    monkeypatch.setattr(promote, "load_state", lambda: {})
    monkeypatch.setattr(promote, "save_state", lambda state: None)
    monkeypatch.setattr(drop_pending, "drop_fix_files", lambda ids: None)
    monkeypatch.setattr(drop_pending, "notify_console", lambda texts: None)
    monkeypatch.setenv("MODERATION_TOKEN", "тайна")
    queued = lambda: [c["id"] for c in json.loads(pending_path.read_text(encoding="utf-8"))["cards"]]
    args = ["gdrop1", "--reason", "не сделка: аукцион вещей", "--write"]

    approve_row = {"id": 5, "deal_id": "gdrop1", "verdict": "approve", "created_at": "2026-11-13T10:00:00"}
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([approve_row], ("site", "t")))
    assert drop_pending.main(args) == 1 and queued() == ["gdrop1"]
    assert "ОТКАЗ" in capsys.readouterr().out
    assert drop_pending.main(args[:-1]) == 1, "и сухой запуск говорит об отказе"

    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([], None))
    assert drop_pending.main(args) == 1 and queued() == ["gdrop1"], "сайт не ответил — не снимаем"

    note = dict(approve_row, verdict="note")
    other = dict(approve_row, deal_id="gother")
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([note, other], ("site", "t")))
    assert drop_pending.main(args) == 0 and queued() == []


def test_post_keyboard_names_the_suggested_channel_and_every_choice():
    """Под проектом поста (владелец, 17 ноября 2026): первая кнопка — куда пост предлагается
    по правилу, затем основной, недвижимость, оба канала, «без поста» и «придержать»;
    «в оба канала» одобряет пост с двумя каналами."""
    import send_drafts
    import approve
    it = {"id": "g1", "ind": "ИТ и интернет", "status": "Закрыта"}
    realty = {"id": "g2", "ind": "Недвижимость", "status": "Обсуждается"}
    rows = send_drafts.post_keyboard(it)["inline_keyboard"]
    texts = [b["text"] for row in rows for b in row]
    data = [b["callback_data"] for row in rows for b in row]
    assert texts[0] == "📣 Как предложено: в основной канал"
    assert data == ["mod:g1:post_ok", "mod:g1:post_main", "mod:g1:post_realty", "mod:g1:post_both",
                    "mod:g1:post_no", "mod:g1:post_hold"]
    assert send_drafts.post_keyboard(realty)["inline_keyboard"][0][0]["text"] == "📣 Как предложено: в недвижимость"
    assert "mod:g1:post_hold" not in str(send_drafts.post_keyboard(it, hold_button=False))
    [norm] = approve.normalize_channels([{"deal_id": "g1", "verdict": "post_both"}])
    assert norm["verdict"] == "post_yes" and norm["channels"] == ["main", "realty"]


def test_acceptance_rejects_refusal_and_existing_profile_as_no_profile():
    """«Медскан»/KDL (владелец, 20 ноября 2026: «где профиль KDL и отчетность?»):
    приемка записала «отдельного профиля нет; заводить ради одной сделки не
    стали», а профиль KDL и «Медскан Лаб» в базе были. Отказ — не причина, а
    профиль с именем из текста стороны нужно привязать."""
    import accept_card
    assert accept_card.REFUSAL_REASON.search('заводить профиль ради одной сделки не стали')
    assert not accept_card.REFUSAL_REASON.search('искали в ЕГРЮЛ, Saby и СПАРК — юрлица нет')
    comps = {'k1': {'name': 'KDL'}, 'k2': {'name': 'Управление'}, 'k3': {'name': 'ГК «Медскан»'}}
    assert accept_card.existing_profiles_named('49% лабораторной сети KDL', comps) == ['k1']
    assert accept_card.existing_profiles_named('передано во временное Управление', comps) == []
    assert accept_card.existing_profiles_named('лаборатории KDLX', comps) == []


def test_enrich_mark_needs_reading_and_refuses_another_deal():
    """Владелец, 23 ноября 2026: «если новость отмечается как дополнение к
    существующей карте, то нужно читать и проверять». Сырье о выходе фонда из
    «Юрента» (10,49% перешли МТС) пометили дополнением к карточке покупки
    контроля 2024 года и ничего не внесли — сделка пропала. Отметка теперь
    требует исхода чтения и цитаты, а признаки другой сделки ее не пускают."""
    import raw_screen
    card = {"id": "gtest1", "date": "2024-01-15", "status": "Закрыта",
            "title": "МТС купил 68,8% «Юрента»", "src": [["Ведомости", "https://example.invalid/2024"]]}
    draft = {"draft_id": "d1", "date": "2026-11-23",
             "title": "ЗПИФ вышел из капитала «Юрента»: 10,49% перешли структуре МТС",
             "src": [["rusven", "https://example.invalid/2026"]]}
    # владелец признал сделкой, новость на два года позже, в заголовке новая доля
    why = raw_screen.enrich_refusals(draft, card, {"decided_raw": {"d1": "take"}}, "nothing_new")
    assert why and "владелец признал" in why[0] and "10,49" in why[0] and "позже" in why[0]
    # «факты внесены» без следа новости в карточке — тоже отказ
    assert raw_screen.enrich_refusals(draft, card, {}, "added")
    # этап внесен: адрес новости стоит в карточке — отметку ставить можно
    carried = dict(card, events=[{"kind": "stage", "source": ["rusven", "https://example.invalid/2026"]}])
    assert raw_screen.enrich_refusals(draft, carried, {"decided_raw": {"d1": "take"}}, "added") == []
    # настоящий повтор: тот же день, чисел сверх карточки нет
    repeat = {"draft_id": "d2", "date": "2024-01-16", "title": "МТС купил 68,8% «Юрента»",
              "src": [["РБК", "https://example.invalid/rbc"]]}
    assert raw_screen.enrich_refusals(repeat, card, {}, "nothing_new") == []
    # без исхода чтения, цитаты и обоснования отметка не ставится
    assert raw_screen.apply_enrich([("d2", "gtest1")], False) == 1


def test_sweep_notices_a_take_whose_card_vanished():
    """Сырье, признанное владельцем сделкой, не может пропасть молча (23 ноября
    2026, «Юрент»): забор называет его, пока карточки нет ни в очереди, ни в
    базе; слитая и выкинутая владельцем карточка пропажей не считается."""
    import sweep
    from datetime import datetime, timezone
    now = datetime(2026, 11, 23, 18, 0, tzinfo=timezone.utc)
    state = {"take_log": {
        "d1": {"at": "2026-11-23T08:25:00+00:00", "card": "g1", "title": "ЗПИФ вышел из «Юрента»", "url": "u1"},
        "d2": {"at": "2026-11-23T08:25:00+00:00", "card": "g2", "title": "есть карточка", "url": "u2"},
        "d3": {"at": "2026-11-23T08:25:00+00:00", "card": "g3", "title": "слита", "url": "u3"},
        "d4": {"at": "2026-11-23T08:25:00+00:00", "card": "g4", "title": "выкинута владельцем", "url": "u4"},
        "d5": {"at": "2026-11-23T17:30:00+00:00", "card": "g5", "title": "только что", "url": "u5"},
        # 9 декабря 2026, здание на Покровке: карточку собрали по другому
        # источнику (заметку сырья сняли с сайта), владелец ее выкинул —
        # адреса сырья среди выкинутых нет, но id карточки там есть
        "d6": {"at": "2026-11-23T08:25:00+00:00", "card": "g6", "title": "выкинута, источник сменили", "url": "u6"}},
        "discarded_urls": {"u4": "2026-11-23", "u6-other": {"id": "g6", "title": "t", "at": "2026-11-23T09:00:00+00:00"}}}
    cards = [{"id": "gNEW", "from_raw": {"draft_id": "d2"}}, {"id": "gBASE"}]
    lost = sweep.lost_takes(state, cards, {"g3": "gBASE"}, now)
    assert [d for d, _ in lost] == ["d1"]


def test_post_decision_on_a_card_already_on_the_site_counts_as_a_decision():
    """«Без поста» у карточки на сайте — решение, которое публикация обязана
    увидеть (24 ноября 2026, `gcdfb645f`: «Решений нет», кнопка висела)."""
    from pipeline.ingest import approve
    deals = [{'id': 'a', 'post_held': True}, {'id': 'b', 'no_post': True},
             {'id': 'c'}, {'id': 'd', 'post_approved': True}, {'id': 'e'}]
    decisions = [{'deal_id': i, 'verdict': 'post_no', 'created_at': '2026-11-24T16:41:18'}
                 for i in 'abcd'] + [{'deal_id': 'e', 'verdict': 'post_hold', 'created_at': '2026-11-24T16:41:18'}]
    got = approve.base_post_decisions(deals, {'c'}, decisions)
    assert [(d['id'], v) for d, v in got] == [('a', 'post_no'), ('e', 'post_hold')]
    src = open('pipeline/publish/ship_decisions.py', encoding='utf-8').read()
    assert "'ПОСТ '" in src


def test_no_post_pressed_for_a_card_on_the_site_is_written_to_the_base(tmp_path, monkeypatch):
    """24 ноября 2026 (`gcdfb645f`): «Без поста» у придержанного поста карточки
    базы применялось в памяти, а файл базы не записывался — в прогоне не было
    ни новой карточки, ни позднего решения."""
    import approve
    pending = tmp_path / "pending.json"
    pending.write_text(json.dumps({"cards": []}), encoding="utf-8")
    data = tmp_path / "deals.json"
    data.write_text(json.dumps({"deals": [{"id": "gcdfb645f", "title": "Сделка", "date": "2026-11-17",
                                           "status": "Закрыта", "post_held": True}],
                                "companies": {}}, ensure_ascii=False), encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"decided_raw": {}, "raw_titles": {}}), encoding="utf-8")
    (tmp_path / "data" / "inbox" / "hold").mkdir(parents=True)
    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(pending))
    monkeypatch.setattr(approve, "DATA", str(data))
    monkeypatch.setattr(approve, "PENDING_CONSUME", str(tmp_path / "consume.json"))
    import promote
    monkeypatch.setattr(promote, "STATE", str(state))
    monkeypatch.setattr(promote, "notify", lambda *a, **k: None)
    monkeypatch.setattr(approve, "fetch_decisions", lambda: ([
        {"id": 1752, "deal_id": "gcdfb645f", "verdict": "post_no", "created_at": "2026-11-24T16:41:18+00:00"}], None))
    approve.main(write=True)
    deal = json.loads(data.read_text(encoding="utf-8"))["deals"][0]
    assert deal.get("no_post") is True and "post_held" not in deal


def test_open_lot_that_became_a_lot_after_the_gates_never_reaches_the_console():
    """24 ноября 2026 (`g69f9b746`, «Дом.РФ», Дмитров): тип «Продажа с торгов»
    поставило чтение, ворота его не видели — владелец получил лот в консоль.
    Забор снимает такие карточки, приемка их не пропускает."""
    import purge_open_lots
    import accept_card
    lot = {"id": "g69f9b746", "type": "Продажа с торгов", "status": "Обсуждается", "title": "Лот",
           "src": [["РИА Недвижимость", "https://realty.ria.ru/20261113/dmitrov-2131316990.html"]]}
    sold = dict(lot, id="gsold", status="Закрыта")
    deal = {"id": "gdeal", "type": "M&A", "status": "Обсуждается"}
    keep, gone = purge_open_lots.split([lot, sold, deal])
    assert [c["id"] for c in gone] == ["g69f9b746"] and [c["id"] for c in keep] == ["gsold", "gdeal"]
    state = {}
    from datetime import datetime, timezone
    purge_open_lots.remember(state, lot, datetime.now(timezone.utc))
    assert "https://realty.ria.ru/20261113/dmitrov-2131316990.html" in state["discarded_urls"]
    assert "open_lot" in [c for c, _ in accept_card.findings(lot, {"companies": {}, "deals": []})]
    assert "open_lot" not in [c for c, _ in accept_card.findings(sold, {"companies": {}, "deals": []})]
    src = open("pipeline/ingest/sweep.py", encoding="utf-8").read()
    assert src.count("purge_open_lots.py") >= 2


def test_for_sale_listing_of_an_object_is_not_a_deal_but_a_business_for_sale_is():
    """Владелец, 24 ноября 2026: «торги только закрытые без объявлений» — в
    консоль дошли цеха «Кеммы» и спортбаза «Барселона». Объявление о продаже
    объекта без покупателя ворота не пускают; продажа компании или пакета —
    новость рынка сделок и остается."""
    import promote
    gone = [
        {"title": "Два цеха завода «Кемма» в Челябинске выставлены на продажу за 387 млн рублей",
         "status": "Обсуждается", "ind": "Машиностроение", "asset": "Два цеха"},
        {"title": "Спортивная база «Барселона» в Миассе выставлена на продажу за 185 млн рублей",
         "status": "Обсуждается", "ind": "Гостиницы и туризм"},
        {"title": "В Тюмени продают здание с популярным фитнес-клубом", "status": "Обсуждается"},
        {"title": "Особняк в Тюмени выставлен на продажу", "status": "Обсуждается", "ind": "Недвижимость",
         "target": "gx"},
        {"title": "Лот", "type": "Продажа с торгов", "status": "Обсуждается"},
    ]
    stay = [
        {"title": "Российский Райффайзенбанк выставлен на продажу", "status": "Обсуждается", "ind": "Банки"},
        {"title": "Доля ВТБ в аэропорту «Пулково» выставлена на продажу", "status": "Обсуждается",
         "ind": "Порты и инфраструктура", "target": "gp"},
        {"title": "«Шустер Эстейт» купил на торгах здание", "type": "Продажа с торгов", "status": "Закрыта",
         "ind": "Недвижимость"},
        {"title": "Здание театра в Тюмени продано за 109 млн ₽", "status": "Закрыта", "ind": "Недвижимость"},
    ]
    assert all(promote.is_open_listing(c) for c in gone), [c["title"] for c in gone if not promote.is_open_listing(c)]
    assert not any(promote.is_open_listing(c) for c in stay), [c["title"] for c in stay if promote.is_open_listing(c)]


def test_post_check_accepts_shareholders_of_a_named_company_as_the_seller():
    """Оферта всем акционерам («Т-Технологии»/«Циан», 25 ноября 2026): продавец
    «Акционеры «Циана»» — точное имя, вычитка пост не задерживает; безымянные
    «Акционеры компании» по-прежнему ловятся."""
    import check_post
    ok = "<b>Заголовок</b>\n\n<b>Покупатель:</b> Группа Т-Технологии\n<b>Продавец:</b> Акционеры «Циана»\n<b>Статус:</b> Обсуждается"
    bad = ok.replace("Акционеры «Циана»", "Акционеры компании")
    assert not [p for p in check_post.check(ok) if "родовое" in p]
    assert [p for p in check_post.check(bad) if "родовое" in p]


def test_stage_post_goes_out_as_a_reply_to_the_first_post_of_the_deal():
    """Владелец, 25 ноября 2026 (оферта «Т-Технологий»/«Циан»): пост об этапе —
    ответом на первый пост о сделке. Номер первого поста уходит и в запрос
    Telegram рутины, и в черновик, который по кнопке публикует сайт."""
    import send_telegram
    import send_milestone_drafts

    class _R:
        def json(self):
            return {"ok": True, "result": {"message_id": 7}}

    class _C:
        def __init__(self):
            self.sent = []

        def post(self, url, json=None):
            self.sent.append(json)
            return _R()

    c = _C()
    assert send_telegram.post_message(c, "t", "@ch", "текст", None, reply_to=258) == 7
    assert c.sent[0]["reply_parameters"] == {"message_id": 258, "allow_sending_without_reply": True}
    send_telegram.post_message(c, "t", "@ch", "текст", None)
    assert "reply_parameters" not in c.sent[1]
    deal = {"id": "gx", "title": "А купил Б", "type": "M&A", "status": "Обсуждается", "ind": "ИТ и интернет",
            "src": [["РБК", "https://rbc.ru/a"]]}
    event = {"id": "gx-offer", "kind": "offer", "date": "2026-11-24", "headline": "А направил оферту акционерам «Б»",
             "source": ["РБК", "https://rbc.ru/a"],
             "snapshot": {"title": "А купил Б", "type": "M&A", "status": "Обсуждается", "buyer": "А",
                          "seller": "Акционеры «Б»", "asset": "100% акций «Б»", "ind": "ИТ и интернет"}}
    draft = send_milestone_drafts.site_draft(deal, event, reply_to=258)
    assert draft and draft["reply_to"] == 258
    assert "reply_to" not in send_milestone_drafts.site_draft(deal, event)
    src = open("app/console.py", encoding="utf-8").read()
    assert '"reply_parameters"' in src and "reply_to: int | None = None" in src


def test_ship_decisions_counts_a_stage_post_decision_as_a_decision(monkeypatch):
    """25 ноября 2026 (g9b4c2e71~offer): сайт выпустил этап по кнопке, других
    решений не было — команда отвечала «Решений нет» и номер поста в базу не
    переносила."""
    import ship_decisions
    import publication_busy
    monkeypatch.setattr(publication_busy, "busy", lambda stale_h=None: [
        {"deal_id": "g9b4c2e71~offer", "verdict": "post_yes"},
        {"deal_id": "gabc", "verdict": "approve"}])
    rows = ship_decisions.stage_decision_rows()
    assert len(rows) == 1 and rows[0].startswith("ЭТАП") and "g9b4c2e71~offer" in rows[0]


def test_prepush_refuses_a_base_that_lost_post_marks():
    """23 ноября 2026: коммит притока стер 1593 отметки «пост не нужен»
    (`telegram_posts` 1814 → 221); 25 ноября владельцу пришли проектами постов
    давно вышедшие сделки. Пропажа отметки у сделки, оставшейся в базе, — стоп."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("prepush_check", "pipeline/prepush_check.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    old = {"deals": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
           "telegram_posts": {"a": None, "b": 12, "c": None}, "telegram_milestones": {"a-closed": {"message_id": 5}}}
    same = {"deals": [{"id": "a"}, {"id": "b"}], "telegram_posts": {"a": None, "b": 12},
            "telegram_milestones": {"a-closed": {"message_id": 5}}}
    assert pc.lost_post_marks(old, same) == []          # сделку c удалили вместе с отметкой — не пропажа
    wiped = {"deals": [{"id": "a"}, {"id": "b"}, {"id": "c"}], "telegram_posts": {"b": 12}, "telegram_milestones": {}}
    got = pc.lost_post_marks(old, wiped)
    assert len(got) == 2 and got[0].startswith("telegram_posts: 2") and "a-closed" in got[1]


def test_prose_gate_sees_english_numbers_before_units_but_not_names():
    """26 ноября 2026: суммы и даты из английских отчетов («€16.5 million»,
    «59 restaurants», «31 May») проверка не видела, и находки не записывались.
    Название «800 Degrees» по-прежнему не число."""
    import prose_gate
    nums = prose_gate._numbers("EUR 16.5 million, 59 restaurants, 31 May 2022, SEK35m, 800 Degrees")
    assert {"16.5", "59", "31", "2022", "35"} <= nums
    assert "800" not in nums


def test_prose_gate_sees_numbers_before_lowercase_foreign_words():
    """11 декабря 2026, ЛУКОЙЛ / Fieldwood Mexico: сумма сделки стояла только в
    испанском сообщении покупателя бирже («US$600 Millones», «12 meses»,
    «19 de enero de 2026», «2025 la producción») — проверка ее не видела и
    называла «числом вне цитат». Именем считается только слово с заглавной."""
    import prose_gate
    nums = prose_gate._numbers("US$600 Millones de Dólares, U$75 millones en 12 meses; a 19 de enero de 2026. "
                               "Al cierre de 2025 la producción; 30 a 45 metros; 800 Degrees")
    assert {"600", "75", "12", "19", "2026", "2025", "30", "45"} <= nums
    assert "800" not in nums


def test_date_check_accepts_digits_and_english_but_not_other_days():
    """26 ноября 2026: даты из реестра («2026-07-07»), с нулем («02 декабря»),
    цифрами («02.12.2025») и из английских отчетов («31 May», «August 3») не
    проходили, хотя день и месяц в источнике названы."""
    import review
    f = review.date_is_supported
    assert f("2025", "2025-12-02", "отчет от 02 декабря") is None
    assert f("2026", "2026-07-07", "дата 2026-07-07 участник") is None
    assert f("2025", "2025-12-02", "решение от 02.12.2025") is None
    assert f("2022", "2022-05-31", "completed on 31 May 2022") is None
    assert f("2022", "2022-08-03", "on August 3, 2022") is None
    assert f("2025", "2025-12-02", "12 декабря") is not None
    assert f("2022", "2022-05-31", "31 March") is not None
    assert f("2022", "2022-05-31", "31.05.2023") is not None


def test_status_closed_confirmed_by_english_report_wording():
    """26 ноября 2026, Oerlikon: годовой отчет «have been sold» подтверждает
    «Закрыта»; само «signed a contract» — нет."""
    import review
    words = review.status_words("Закрыта")
    assert any(w in "consequently, the subsidiaries have been sold." for w in words)
    assert not any(w in "oerlikon signed a contract for the sale" for w in words)


def test_share_form_and_plain_words_hold_every_write_not_only_acceptance():
    """27.11.2026: правки после приемки (дочитывание, вычитка) внесли «сам/сама» в 37 карточек
    и заменили долю описанием в 11 — проверки стояли только на приемке. Теперь они на записи."""
    import prose_gate
    from pipeline import text_rules
    assert prose_gate.share_regressed('eco.share', '100% доли в ООО «Олвин»', 'Завод в Истре мощностью 32 тыс. т')
    assert not prose_gate.share_regressed('eco.share', 'Завод в Истре', '100% доли в ООО «Олвин»')
    assert not prose_gate.share_regressed('eco.context', '100% доли в ООО «Олвин»', 'Завод')
    assert text_rules.problems('Сам Aspace говорит прямо', 'eco.context')
    assert not text_rules.problems('В сделку вошли бренды «Умница» и «Сами с усами».', 'extra')


def test_second_reading_asks_for_party_words_but_accepts_older_answers():
    """27.11.2026: узкий вопрос о цели и согласованиях со слов стороны — в списке вопросов;
    ответ, начатый по прежнему списку (без него), не отклоняется; замечание по нему возвращает на правку."""
    import second_reading
    card = {"id": "x", "accepted": "2026-11-27", "title": "А купил Б", "eco": {"rationale": "—"}, "law": {}}
    assert "party_words" in second_reading.GENERAL_QUESTIONS
    assert "[party_words]" in second_reading.questionnaire(card, {"companies": {}})
    old = {"fields": {"title": "ok"},
           "general": {k: "ok" for k in second_reading.GENERAL_QUESTIONS if k != "party_words"}, "verdict": "ok"}
    assert second_reading.apply(old, dict(card), day="2026-11-27")[0] == "stamped"
    found = {"fields": {"title": "ok"},
             "general": dict({k: "ok" for k in second_reading.GENERAL_QUESTIONS},
                             party_words="eco.rationale: «привлечь финансирование», пресс-служба, retailer.ru"),
             "verdict": "fix"}
    assert second_reading.apply(found, dict(card))[0] == "fix"


def test_thing_auctions_are_not_deals_but_property_and_companies_at_auction_are(base):
    """G38, 21–22 ноября 2026: кольцо с «Титаника» и прядь волос Вашингтона
    прошли фильтр («продали») и ворота (кириллическое имя в заголовке) и
    встали в очередь типом M&A. Аукцион вещи — не сделка; здание, завод или
    доля на торгах — наш профиль и должны проходить, как и имена в кавычках
    («Садовое кольцо»)."""
    import promote
    things = [
        "Кольцо британского модельера Дафф-Гордон с «Титаника» продали за 110 000 фунтов",
        "В Британии кольцо пассажира «Титаника» ушло с молотка за £150 тыс.",
        "Прядь волос Джорджа Вашингтона продали на аукционе за $4 тыс.",
        "Прядь волос Джорджа Вашингтона продали всего за 4 тысячи долларов",
        "Картину Айвазовского продали за $1,4 млн на торгах Sotheby's",
        "Работа Кандинского установила рекорд на аукционе Christie's",
        "Световой меч Дарта Вейдера из «Звездных войн» продали в США почти за $5 млн",
        "Майку Коби Брайанта продали на аукционе за рекордные $2,2 млн",
        "Икону «Чудо Георгия о змие» XVI века выставят на торги в США",
        "Саблю Наполеона продали на аукционе за 320 миллионов рублей",
    ]
    deals = [
        "Компания «СК С.Т.С.» (ГК «Садовое кольцо») купила на торгах Серпуховский лифтостроительный завод",
        "ТЦ «Кольцо» в Казани продан на торгах за 2 млрд",
        "«Почта России» выставила здание Главпочтамта на аукцион за 7,7 млрд рублей",
        "Часовой завод «Полет» продали на торгах",
        "Росимущество продало на аукционе 100% акций завода «Квант»",
    ]
    wrong = [t for t in things if classify.looks_like_deal(t) or not classify.is_thing_auction(t)]
    assert not wrong, f"аукцион вещи прошел фильтр: {wrong}"
    lost = [t for t in deals if not classify.looks_like_deal(t) or classify.is_thing_auction(t)]
    assert not lost, f"настоящая продажа с торгов принята за аукцион вещи: {lost}"
    hit = [d["id"] for d in base["deals"] if classify.is_thing_auction(d.get("title"))]
    assert not hit, f"карточки базы приняты за аукцион вещи: {hit[:5]}"
    # второй замок — ворота: черновик, пришедший мимо фильтра сырья
    draft = {"title": things[0], "date": "2026-11-21", "type": "M&A", "status": "Закрыта",
             "asset": "Кольцо", "seller": "Дафф-Гордон", "src": [["РИА", "https://ria.ru/20261121/kolco.html"]]}
    bad, _hold = promote.check(draft, {"companies": {}, "deals": []},
                               promote.matcher.index_base([], {}, {}), promote.industries())
    assert any("аукцион вещи" in b for b in bad), bad
    # размещение ОФЗ и дискретный аукцион биржи — не продажа имущества
    assert not classify.looks_like_deal("Минфин разместил на безлимитном аукционе ОФЗ на 20,57 миллиарда рублей")
    assert not classify.looks_like_deal("Мосбиржа проводит дискретный аукцион по акциям МГКЛ")


def test_filter_lets_a_change_of_shareholders_through():
    """E19, 27 ноября 2026: «„Циан“ сменил основных акционеров» (РБК) фильтр
    счел не сделкой — в заголовке нет ни глагола покупки, ни сторон, а в
    тексте продажа 52%. «Сменил владельца/собственника» фильтр знал,
    «акционеров» — нет."""
    for title in ("«Циан» сменил основных акционеров",
                  "У «Циана» сменились ключевые акционеры",
                  "Смена акционеров в «Циане»",
                  "Оператор сменил состав участников ООО «Ромашка»"):
        assert classify.looks_like_deal(title), title
    assert not classify.looks_like_deal("Сборная сменила состав участников перед чемпионатом")
    assert not classify.looks_like_deal("Акции «Циана» упали на фоне сообщения о новом составе акционеров")


def test_paywalled_rbc_article_is_read_from_its_open_amp_part(monkeypatch, tmp_path):
    """E19: статья РБК по подписке отдает роботу пустую страницу (0 знаков),
    а amp-версия того же адреса — заголовок и вводку. Дозабор пробует ее
    вторым адресом и кладет текст в кэш под ИСХОДНЫМ адресом, по которому
    его ищет `review.py`. Сеть не нужна: загрузка подменена."""
    import fetch_article_texts as articles
    monkeypatch.setattr(articles, "RAW", str(tmp_path))
    url = "https://www.rbc.ru/business/27/11/2026/6b0879f6d31da4b02bb5fea9"
    amp = "https://amp.rbc.ru/rbcnews/business/27/11/2026/6b0879f6d31da4b02bb5fea9"
    assert articles.open_part_url(url) == amp
    assert articles.open_part_url("https://www.kommersant.ru/doc/9130738") is None
    assert articles.open_part_url("https://www.rbc.ru/") is None
    asked = []
    lead = "Ключевые акционеры «Циана» вышли из капитала компании. Собственники сменились у 52% акций. " * 4

    def fake(fetch_url):
        asked.append(fetch_url)
        return "" if fetch_url == url else "<html><title>«Циан» сменил основных акционеров</title><p>%s</p></html>" % lead

    monkeypatch.setattr(articles, "_download", fake)
    got, lost = articles.fetch_and_store([("g1a8709ea", url, "заголовок карточки")], write=True)
    assert (got, lost) == (1, 0) and asked == [url, amp], asked
    rec = json.loads(next(tmp_path.iterdir()).read_text(encoding="utf-8").strip())
    assert rec["url"] == url and "52% акций" in rec["summary"]
    assert rec["title"] == "«Циан» сменил основных акционеров"
    # у издания без запасного адреса пустая страница — по-прежнему «не забран»
    asked.clear()
    monkeypatch.setattr(articles, "_download", lambda u: "")
    assert articles.fetch_and_store([("x", "https://www.kommersant.ru/doc/1", "")], write=False) == (0, 1)


def test_enrich_does_not_step_back_to_an_earlier_stage_after_a_later_one():
    """G45, 26 ноября 2026, ЛУКОЙЛ/консорциум Боэли (g707211ba): карточка
    стояла «Подписана», «Коммерсантъ» на следующий день пересказал то же
    соглашение словами о переговорах — и после «Документы подписаны» в ходе
    сделки появились «Переговоры». Более поздняя статья с этапом более
    раннего вида — второй источник текущего этапа, а не новый этап. Старая
    новость (дата раньше текущего этапа) по-прежнему дополняет историю."""
    import enrich
    signed_src = ["Интерфакс", "https://www.interfax.ru/business/1060001"]
    deal = {"id": "g707211ba", "title": "ЛУКОЙЛ подписал соглашение о продаже зарубежных активов",
            "type": "M&A", "status": "Подписана", "date": "2026-11-24", "src": [signed_src],
            "events": [{"id": "s", "kind": "signed", "date": "2026-11-24", "title": "Документы подписаны",
                        "source": signed_src}]}
    item = {"title": "ЛУКОЙЛ ведет переговоры о продаже зарубежных активов консорциуму",
            "summary": "Компания ведет переговоры о продаже зарубежного бизнеса.",
            "url": "https://www.kommersant.ru/doc/9130738", "date": "2026-11-25",
            "source_id": "web:kommersant.ru"}
    assert enrich.draft.guess_event(item)["kind"] == "negotiations"
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), "после подписания дописан этап «Переговоры»"
    stage_src = [p for p in props if p[0] == "event_source"]
    assert stage_src and stage_src[0][1]["kind"] == "signed" and stage_src[0][1]["date"] == "2026-11-24", props
    enrich.apply_props(deal, props)
    assert [e["kind"] for e in deal["events"]] == ["signed"]
    assert deal["events"][0]["sources"] == [signed_src, ["Коммерсантъ", item["url"]]]
    assert not any(p[0] in ("event", "event_source") for p in enrich.proposals(deal, item, {}, {}))
    # карточка без записей events: этап выведен из статуса — нового этапа тоже нет
    bare = {k: v for k, v in deal.items() if k != "events"}
    bare["src"] = [signed_src]
    assert not any(p[0] in ("event", "event_source") for p in enrich.proposals(bare, item, {}, {}))
    # новость с датой ДО подписания — настоящая история переговоров, этап остается
    early = dict(item, url="https://www.kommersant.ru/doc/9100000", date="2026-10-01")
    fresh = {"id": "g1", "title": deal["title"], "type": "M&A", "status": "Подписана", "date": "2026-11-24",
             "src": [signed_src], "events": [dict(deal["events"][0], sources=[signed_src])]}
    assert any(p[0] == "event" and p[1]["kind"] == "negotiations" for p in enrich.proposals(fresh, early, {}, {}))
    # движение вперед не задето: закрытие после подписания — новый этап
    closed = dict(item, title="ЛУКОЙЛ закрыл сделку по продаже зарубежных активов",
                  summary="Сделка закрыта.", url="https://www.kommersant.ru/doc/9140000", date="2026-12-20")
    assert any(p[0] == "event" and p[1]["kind"] == "closed" for p in enrich.proposals(fresh, closed, {}, {}))


def test_enrich_does_not_write_second_talks_stage_after_the_deal_moved_on():
    """11 декабря 2026, «Черкизово»/«Останкино» (gb8e42aa0): карточка закрыта 11-го,
    в ходе сделки уже стояли «Переговоры» 9 декабря, а статья от 10-го дописала вторые
    «Переговоры». Для карточки, прошедшей переговоры, такая статья — второй источник
    записанных переговоров. Карточке без записи о переговорах старая новость этап дает."""
    import enrich
    talks_src = ["Деловой Петербург", "https://www.dp.ru/a/2026/12/09/x"]
    closed_src = ["Интерфакс", "https://www.interfax.ru/business/1135053"]
    deal = {"id": "g1", "title": "Группа «Черкизово» купила Останкинский комбинат", "type": "M&A",
            "status": "Закрыта", "date": "2026-12-11", "src": [talks_src, closed_src],
            "events": [{"kind": "negotiations", "date": "2026-12-09", "title": "Переговоры", "source": talks_src},
                       {"kind": "closed", "date": "2026-12-11", "title": "Сделка завершена", "source": closed_src}]}
    item = {"title": "«Черкизово» ведет переговоры о покупке Останкинского комбината",
            "summary": "Компания ведет переговоры о покупке.", "date": "2026-12-10",
            "url": "https://www.agroinvestor.ru/companies/news/1/", "source_id": "web:agroinvestor.ru"}
    assert enrich.draft.guess_event(item)["kind"] == "negotiations"
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), props
    stage_src = [p for p in props if p[0] == "event_source"]
    assert stage_src and (stage_src[0][1]["kind"], stage_src[0][1]["date"]) == ("negotiations", "2026-12-09"), props
    enrich.apply_props(deal, props)
    assert [e["kind"] for e in deal["events"]] == ["negotiations", "closed"]
    assert not any(p[0] in ("event", "event_source") for p in enrich.proposals(deal, item, {}, {}))


def test_enrich_does_not_write_second_talks_stage_while_card_is_still_in_talks():
    """14 декабря 2026, Finn Flare (g11d3ff3a): карточка «Обсуждается» с записью
    «Переговоры» 10 декабря («Ведомости»), New Retail 11-го пересказал то же заявление —
    в ходе сделки встали вторые «Переговоры». Такая статья — второй источник записи."""
    import enrich
    ved = ["Ведомости", "https://www.vedomosti.ru/business/articles/2026/12/10/x"]
    deal = {"id": "g1", "title": "50% Finn Flare выставлены на продажу", "type": "M&A",
            "status": "Обсуждается", "date": "2026-12-09", "src": [ved],
            "events": [{"kind": "negotiations", "date": "2026-12-10", "title": "Переговоры", "source": ved}]}
    item = {"title": "Ксения Рясова рассматривает продажу доли в Finn Flare",
            "summary": "Владелица Finn Flare рассматривает возможность продажи до 50% бизнеса инвестору.",
            "date": "2026-12-11", "url": "https://new-retail.ru/novosti/retail/x/", "source_id": "web:new-retail.ru"}
    assert enrich.draft.guess_event(item)["kind"] == "negotiations"
    props = enrich.proposals(deal, item, {}, {})
    assert not any(p[0] == "event" for p in props), props
    stage_src = [p for p in props if p[0] == "event_source"]
    assert stage_src and stage_src[0][1]["date"] == "2026-12-10", props
    enrich.apply_props(deal, props)
    assert len(deal["events"]) == 1 and len(deal["events"][0]["sources"]) == 2
    assert not any(p[0] in ("event", "event_source") for p in enrich.proposals(deal, item, {}, {}))


def test_seizure_post_has_no_buyer_and_seller_lines(base):
    """28.11.2026, владелец о посте g93c93cbc: «Какой покупатель, продавец, когда в доход
    государства? Стыдно». 85 из 99 постов об изъятиях несли «Покупатель: не раскрыт /
    Продавец: не раскрыт». У изъятия таких ролей нет: названные стороны печатаются как
    «Получатель» и «Прежние владельцы», неназванные не печатаются вовсе."""
    import format_post
    import check_post
    comps = base["companies"]
    bare = {"id": "x1", "type": "M&A", "status": "Закрыта", "date": "2026-11-27", "ind": "Транспорт и логистика",
            "title": "Челябинские дорожные компании обращены в доход государства",
            "asset": "ООО «ГК Автодор», ООО «Уралдорпроект»",
            "no_parties": "Изъятие по решению суда: покупателя и продавца нет, актив перешел государству.",
            "src": [["Ведомости", "https://www.vedomosti.ru/x"]]}
    text = re.sub(r"<[^>]+>", "", format_post.render(bare, comps))
    assert "Покупатель" not in text and "Продав" not in text and "не раскрыт" not in text, text
    assert "Предмет: ООО «ГК Автодор», ООО «Уралдорпроект»" in text
    named = dict(bare, id="x2", title="Активы Алексея Митюшова обращены в доход государства",
                 buyer_name="Российская Федерация", seller="Алексей Митюшов", asset="АО «Салаватнефтемаш»")
    named.pop("no_parties")
    text = re.sub(r"<[^>]+>", "", format_post.render(named, comps))
    assert "Получатель: Российская Федерация" in text and "Прежний владелец: Алексей Митюшов" in text, text
    assert "Покупатель" not in text and "Продавец" not in text
    # обычная покупка не задета: неизвестная сторона по-прежнему «не раскрыт» (владелец, 24.09.2026)
    plain = dict(bare, id="x3", title="«Альфа» купила завод «Бета»", buyer_name="«Альфа»", asset="ООО «Бета»")
    plain.pop("no_parties")
    text = re.sub(r"<[^>]+>", "", format_post.render(plain, comps))
    assert "Покупатель: «Альфа»" in text and "Продавец: не раскрыт" in text, text
    # страховка проверки перед отправкой
    bad = "<b>Завод обращен в доход государства</b>\n\n<b>Покупатель:</b> не раскрыт\n<b>Предмет:</b> Завод\n<b>Статус:</b> Закрыта"
    assert any("изъяти" in p for p in check_post.check(bad))


def test_enrich_does_not_close_an_ipo_card_again_or_make_the_issuer_its_buyer():
    """IPO GloraX (g6206d0f7), 30 ноября 2026: новость «„Глоракс“ выкупил 18,8 млн
    акций в рамках обещанной при IPO оферты» предлагала карточке размещения
    покупателем самого эмитента и этап «Сделка завершена» с датой статьи, хотя
    размещение закрыто годом раньше."""
    import enrich
    comps = {"gglx": {"name": "Глоракс"}}
    deal = {"id": "dipo1", "title": "Девелопер GloraX провел IPO на Московской бирже", "type": "IPO",
            "kind": "ipo", "status": "Закрыта", "date": "2025-10-31", "target": "gglx", "buyer": None,
            "src": [["Ведомости", "https://v.example/offer"]],
            "events": [{"kind": "announced", "date": "2026-10-21", "title": "Оферта размещена"}]}
    item = {"title": "«Глоракс» выкупил 18,8 млн акций в рамках обещанной при IPO оферты",
            "url": "https://v.example/offer", "date": "2026-11-30", "source_id": "web:v.example"}
    props = enrich.proposals(deal, item, {}, comps)
    assert [p for p in props if p[0] in ("event", "buyer", "buyer_name", "party_evidence")] == [], props


def test_monthly_digest_uses_deals_chosen_by_the_owner_when_none_pass_the_strict_check():
    """2 декабря 2026, сводка за ноябрь: ни одна закрытая сделка месяца не прошла
    строгий допуск к «крупнейшим», и сводка молча не вышла. Владелец назвал сделки
    сам — `telegram_digests[месяц].owner_top`; допуск «Аналитики» при этом не меняется."""
    def deal(i, rub):
        return {"id": i, "title": "Сделка " + i, "date": "2030-05-10", "status": "Закрыта", "sum": "%d млн ₽" % (rub / 1e6),
                "ind": "ИТ и интернет", "facts": {"admitted": {"top_purchases": False, "purchase_sums": False},
                                                   "price": {"value_rub": rub}}}
    deals = [deal("g%d" % k, (k + 1) * 1e8) for k in range(10)]
    base = {"deals": deals, "companies": {}}
    assert not monthly_digest.enough(monthly_digest.stats(base, 2030, 5))
    base["telegram_digests"] = {"2030-05": {"owner_top": ["g9", "g3", "нет-такой"]}}
    st = monthly_digest.stats(base, 2030, 5)
    assert [d["id"] for d in st["top"]] == ["g9", "g3"] and monthly_digest.enough(st)
    text = monthly_digest.render(base, 2030, 5)
    assert text.startswith("📊 <b>Сделки мая 2030</b>") and text.count("/#/deal/") == 2
    assert monthly_digest.admitted_price(deals[9], "top_purchases") is None
    deals[9]["title"] = "Фонд купил долю в холдинге за 1,2 млрд ₽"
    assert "холдинге</a> — " in monthly_digest.render(base, 2030, 5)
    # «Самые знаковые» без сумм; сделка вне месяца (год без месяца) тоже берется.
    base["deals"].append(dict(deal("cian", 5e9), date="2030"))
    base["telegram_digests"]["2030-05"] = {"owner_top": ["cian", "g9"], "owner_top_heading": "Самые знаковые сделки",
                                           "owner_top_sums": False}
    text = monthly_digest.render(base, 2030, 5)
    assert "<b>Самые знаковые сделки</b>" in text and "/#/deal/cian" in text and " — 5000 млн ₽" not in text
    assert monthly_digest.stats(base, 2030, 5)["total"] == 10


def test_a_due_digest_draft_keeps_the_publication_run_going_without_decisions(monkeypatch):
    """2 декабря 2026: прогон публикации без решений заканчивался на «Решений нет» и до
    send_telegram (там живет месячная сводка) не доходил — черновик сводки уходил в
    консоль, только если в тот же час кто-то нажал кнопку."""
    import importlib.util, pathlib, send_telegram
    spec = importlib.util.spec_from_file_location("ship_decisions", pathlib.Path("pipeline/publish/ship_decisions.py"))
    ship_decisions = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ship_decisions)
    monkeypatch.setattr(send_telegram, "plan_digest", lambda *a, **k: ("draft", "2030-04", "черновик еще не отправлен в консоль", []))
    assert ship_decisions.digest_draft_rows() == ["СВОДКА      2030-04   черновик еще не отправлен в консоль"]
    monkeypatch.setattr(send_telegram, "plan_digest", lambda *a, **k: (None, None, "уже выходила", []))
    assert ship_decisions.digest_draft_rows() == []


def test_a_news_item_like_an_addition_to_a_card_is_not_dropped_unread():
    """2 декабря 2026: забор отсеивал новость, похожую на дополнение к карточке, как «повтор» по
    одному заголовку — и новые факты (спецкомитет «Циана», подробности продажи НСПК) терялись."""
    import raw_screen
    assert raw_screen.unread_drop_refusal([], "свадьбы, не сделка") == ""
    assert raw_screen.unread_drop_refusal([("d1", "g1")], "прочитано: нового нет — все факты уже на карточке") == ""
    refusal = raw_screen.unread_drop_refusal([("d1", "g1")], "повтор")
    assert refusal.startswith("ОТКАЗ") and "d1 → g1" in refusal and "--nothing-new" in refusal


def test_shares_sold_and_bought_must_balance_when_sellers_exit_fully():
    """«Циан», 2 декабря 2026: продавцы вышли полностью с 46,39%, покупатели получили 43,38%, и
    текст этого не объяснял — владелец: «не бьются проценты»."""
    import accept_card
    old = {"law": {"struct": (
        "Продавцами выступили компании трех акционеров; все трое вышли из капитала полностью: "
        "у структур Крюкова было 32,99% акций, Демина — 7,16%, Мельникова — 6,24%.\n\n"
        "ООО «Технологии недвижимости» получило 21,97% акций, группа «Атон» — 21,41%.\n\n"
        "Доля каждого покупателя не превышает 30%: владелец большего пакета обязан предложить "
        "остальным акционерам выкупить их акции.")}}
    assert accept_card.share_gap(old) == (46.39, 43.38)
    explained = {"law": {"struct": old["law"]["struct"] + "\n\nКому перешли остальные акции, компания не раскрыла."}}
    assert accept_card.share_gap(explained) is None
    partial = {"law": {"struct": "Продавцу принадлежало 70%, покупатель купил 30%."}}
    assert accept_card.share_gap(partial) is None
    base = {"companies": {}}
    assert "share_gap" in [c for c, _ in accept_card.findings(old, base)]
    old["accepted_notes"] = {"checked": {"share_gap": "многоступенчатая история"}}
    assert "share_gap" not in [c for c, _ in accept_card.findings(old, base)]


def test_fns_owners_reads_history_from_our_paid_registry():
    """Владелец, 2 декабря 2026: реестр — только через наш API-ФНС, а не datanewton.
    История участников строится из ответа `changes` строками «дата | было | стало»;
    перестановка тех же участников в ответе — не смена владельцев."""
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pipeline"))
    import fns_owners
    a = {"УчрЮЛ": {"ИНН": "7736328675", "НаимСокрЮЛ": "АО \"А\""}, "Процент": "100"}
    a51 = dict(a, Процент="51")
    b = {"УчрПИФ": {"ИНН": "9731111231", "НаимСокрЮЛ": "ООО \"УК\""}, "Процент": "49"}
    data = {"egr": {"items": [{"ЮЛ": {"ИНН": "1", "ОГРН": "2", "НаимСокрЮЛ": "ООО \"Б\"", "Учредители": [b, a51]}}]},
            "changes": {"items": [{"ЮЛ": {"Изменения": {
                "2022-08-10": {"Учредители": [a]},
                "2023-02-01": {"Учредители": [a]},
                "2026-11-25": {"Учредители": [a51, b]},
                "2026-11-26": {"СПВЗ": "Внесение сведений о недостоверности сведений о юридическом лице"},
                "2026-12-01": {"Учредители": [b, a51]}}}}]}}
    lines = fns_owners.history_lines(data)
    assert lines == [
        '2022-08-10 | было: — | стало: АО "А" (ИНН 7736328675) 100%',
        '2026-11-25 | было: АО "А" (ИНН 7736328675) 100% | стало: '
        'АО "А" (ИНН 7736328675) 51%; ПИФ под управлением ООО "УК" (ИНН 9731111231) 49%']
    assert fns_owners.other_events(data) == ["2026-11-26 | Внесение сведений о недостоверности сведений о юридическом лице"]
    inn, name, text = fns_owners.render(data)
    assert "Участники сейчас: АО \"А\" (ИНН 7736328675) 51%; ПИФ под управлением" in text


def test_fns_owners_names_the_state_as_owner():
    """28 декабря 2026: изъятые в доход государства челябинские дорожные компании —
    участник «УчрРФСубМО» строкой, ведомство в «СвОргОсущПр»; печаталось «?»."""
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pipeline"))
    import fns_owners
    w = {"УчрРФСубМО": "Российская Федерация", "Процент": "100",
         "СвОргОсущПр": {"УчрЮЛ": {"ИНН": "7710723134", "НаимСокрЮЛ": "РОСИМУЩЕСТВО"}}}
    assert fns_owners.owner_line(w) == "Российская Федерация в лице РОСИМУЩЕСТВО (ИНН 7710723134) 100%"


def test_fns_owners_cache_is_only_good_for_today(tmp_path, monkeypatch):
    """26 декабря 2026: снимок реестра от 3 декабря выдавался за свежий — сессия
    рутины живет месяц, а кэш не старел; декабрьские записи «Бифоркома» не видны.
    Кэш годен в тот же день; вчерашний запрашивается заново (повтор за год бесплатен)."""
    import sys as _sys, os as _os, json as _json, time as _time, types
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pipeline"))
    import fns_owners
    monkeypatch.setattr(fns_owners, "CACHE", str(tmp_path))
    calls = []

    class Client:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def egr(self, req): calls.append(req); return {"fresh": True}
        def changes(self, req): return {}
    monkeypatch.setitem(_sys.modules, "fns_client", types.SimpleNamespace(ApiFnsClient=Client))
    path = tmp_path / "7728313442.json"
    path.write_text(_json.dumps({"egr": {"fresh": False}, "changes": {}}), encoding="utf-8")
    old = _time.time() - 23 * 86400
    _os.utime(path, (old, old))
    assert fns_owners.fetch("7728313442")["egr"] == {"fresh": True} and calls == ["7728313442"]
    assert fns_owners.fetch("7728313442")["egr"] == {"fresh": True} and calls == ["7728313442"]


def test_post_quotes_are_all_guillemets():
    """Владелец, 4 декабря 2026: «Кавычки одинаковые сделай» — вложенные „лапки“ в посте становятся «елочками»."""
    import format_post
    assert format_post.esc("АО «АБ „Капитал“»") == "АО «АБ «Капитал»»"
    assert format_post.esc("просто “так”") == "просто «так»"
    assert format_post.esc("«Лента» & <b>") == "«Лента» &amp; &lt;b&gt;"


def test_an_approved_post_also_publishes_its_queued_card():
    """Hugo Boss, 4 декабря 2026: владелец нажал «📰 В основной канал» под проектом поста,
    а карточка ждала отдельного «Опубликовать» десять часов. Кнопка поста теперь выпускает
    и карточку; «придержать» у карточки сильнее."""
    import approve
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    cards = [{"id": "p1", "draft_sent": True, "reviewed": "2026-12-04", "accepted": "2026-12-04"},
             {"id": "p2", "draft_sent": True, "reviewed": "2026-12-04", "accepted": "2026-12-04"}]
    decisions = approve.normalize_channels([{"deal_id": "p1", "verdict": "post_main"},
                                            {"deal_id": "p2", "verdict": "post_main"},
                                            {"deal_id": "p2", "verdict": "hold"}])
    publish, hold, _wait, _discard = approve.plan_actions(cards, decisions, now)
    assert {c["id"] for c, _o, _w in publish} == {"p1"}
    assert {c["id"] for c, _w in hold} == {"p2"}


def test_discard_drops_fix_file_that_names_the_card_through_a_variable(tmp_path):
    """Партия пишет `'id': ID` через переменную — «выкинуть» обязано ее снять
    (5 декабря 2026: партия выкинутой g81d0b5d1 осталась и main стал красным)."""
    sys.path.insert(0, str(ROOT / "pipeline" / "ingest"))
    import fix_files
    own = tmp_path / "intake_one_card.py"
    own.write_text("ID = 'g0000aaaa'\nFIXES = [{'id': ID, 'field': 'title', 'old': 'a', 'new': 'b'}]\n",
                   encoding="utf-8")
    other = tmp_path / "intake_other.py"
    other.write_text("ID = 'g0000bbbb'\nFIXES = [{'id': ID, 'field': 'title', 'old': 'a', 'new': 'b'}]\n",
                     encoding="utf-8")
    fix_files.drop_fixes_for('g0000aaaa', folder=str(tmp_path))
    assert not own.exists() and other.exists()


def test_quoted_common_word_is_not_a_name_for_same_news():
    """«Дочка» в кавычках — не имя: два указа о разных компаниях не одна новость
    (8 декабря 2026, Sinopec/НИПИгаз против ЛУКОЙЛа/КТК)."""
    import promote
    lukoil = 'Путин разрешил ЛУКОЙЛу выкупить у австрийской «дочки» долю в КТК'
    assert promote.raw_same_news(
        'Путин разрешил гонконгской «дочке» Sinopec купить акции НИПИгаза у ее кипрской структуры',
        [lukoil]) is None
    assert promote.raw_same_news('Путин разрешил ЛУКОЙЛу выкупить долю в КТК у своей австрийской компании',
                                 [lukoil]) == lukoil



def test_second_half_of_hyphenated_name_is_not_shared_content():
    """Вторая половина имени через дефис — не «общее слово по существу»: две разные
    новости об одной компании не одна новость (13 декабря 2026, «Деметра-Холдинг»:
    терминал Тамань против опровержения о «Волжском пароходстве»)."""
    import promote
    volga = '«Деметра-Холдинг» опроверг сделку по покупке «Волжского пароходства»'
    assert promote.raw_same_news('Контроль в зерновом терминале Тамань перешел к «Деметра-Холдинг»', [volga]) is None
    assert promote.raw_same_news('«Деметра-Холдинг» опровергает покупку «Волжского пароходства»', [volga]) == volga


def test_post_seller_prints_the_legal_entity_not_the_group_name():
    """«Продавец» — юрлицо, а не имя группы (владелец, 16 декабря 2026, пост «Деметры» ga5e0b137:
    «Мы обсуждали, что нельзя бренд писать. Непонятно, доставка морем — это что вообще»). Продавец
    был записан как ООО «Терминал ДМ», а пост печатал имя привязанного профиля «Доставка морем».
    Явное поле post_seller печатается как есть; без поля юрлицо из карточки главнее имени профиля."""
    import format_post
    import deal_lines
    companies = {'gtestdm01': {'id': 'gtestdm01', 'name': 'Доставка морем'}}
    card = {'id': 'gtest0003', 'type': 'M&A', 'status': 'Закрыта', 'date': '2026-12',
            'title': '«Деметра-Холдинг» купил 1% зернового терминала «Тамань»', 'buyer_name': 'Деметра-Холдинг',
            'seller': 'ООО «Терминал ДМ»', 'seller_id': 'gtestdm01', 'asset': 'Зерновой терминал «Тамань»',
            'ind': 'Порты и инфраструктура', 'src': [['Коммерсантъ', 'https://example.org/c']]}
    seller_line = lambda d: [l for l in format_post.render(d, companies).splitlines() if 'Продавец:' in l][0]
    assert seller_line(card).endswith('ООО «Терминал ДМ»'), seller_line(card)
    named = dict(card, post_seller='ООО «Терминал ДМ» (холдинг «Доставка морем», экспортер зерна)')
    assert seller_line(named).endswith('ООО «Терминал ДМ» (холдинг «Доставка морем», экспортер зерна)')
    # Юрлицо называет ту же компанию, что профиль, — имя профиля как раньше.
    same = dict(card, seller='ООО «Доставка морем»')
    assert seller_line(same).endswith('Доставка морем'), seller_line(same)
    assert deal_lines.field_problems(dict(card, post_seller='')) == [
        ('post_seller_bad', 'поле post_seller пустое — снимите его или запишите строку')]


def test_an_approved_card_waits_for_its_party_profiles():
    """18 декабря 2026: одобренная карточка ссылалась на профили, которых еще не
    было в базе (приток коммитит их позже очереди), — публикация падала на
    test_company_refs_resolve. Такая карточка ждет, а не публикуется."""
    from datetime import datetime, timezone
    from pipeline.ingest import approve
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    card = {'id': 'gtest0001', 'buyer': 'gnoprof01', 'target': 'ghasprof1'}
    decisions = [{'deal_id': 'gtest0001', 'verdict': 'approve', 'at': '2026-12-18T11:00:00+00:00'}]
    comps = {'ghasprof1': {'name': 'X'}}
    publish, _h, wait, _d = approve.plan_actions([card], decisions, now, comps)
    assert not publish
    assert any(c['id'] == 'gtest0001' and 'gnoprof01' in why for c, why in wait)
    comps['gnoprof01'] = {'name': 'Y'}
    publish, _h, wait, _d = approve.plan_actions([card], decisions, now, comps)
    assert [c['id'] for c, *_ in publish] == ['gtest0001']


def test_telegram_post_cache_title_is_not_the_card_title(monkeypatch, tmp_path):
    """У поста Telegram в кэше статей заголовок — первое предложение поста, а
    не метка вызова (заголовок карточки): иначе приемка сравнивает заголовок
    карточки сам с собой и отказывает `title_copied` (g37b0daa0, 18 декабря 2026)."""
    import fetch_article_texts as articles
    post = "Медтех-стартап PROLABS привлек инвестиции от предпринимателя. " + "Подробности раунда и оценка компании. " * 8
    monkeypatch.setattr(articles, "RAW", str(tmp_path), raising=False)
    monkeypatch.setattr(articles, "_download", lambda u: "<html></html>")
    monkeypatch.setattr(articles, "telegram_post_text", lambda body, *a: post)
    monkeypatch.setattr(articles, "already_fetched", lambda: set())
    got, lost = articles.fetch_and_store(
        [("g37b0daa0", "https://t.me/rusven/7922", "Павел Леонов купил 40% сервиса PROLABS")], write=True)
    assert (got, lost) == (1, 0)
    rec = json.loads(next(tmp_path.iterdir()).read_text(encoding="utf-8").strip())
    assert rec["title"] == "Медтех-стартап PROLABS привлек инвестиции от предпринимателя."


def test_an_approved_post_names_a_party_that_became_known_after_the_snapshot():
    """18 декабря 2026: посты про «ПО «ТОК»» и LBL вышли с «Покупатель: не
    раскрыт» — снимок снят при показе в консоли, профиль покупателя пришел
    позже. Строка стороны берется из свежей сборки, прочее — из снимка."""
    import send_telegram
    comps = {'gbuy00001': {'name': 'ООО «Покупатель»'}}
    deal = {'id': 'gtest0002', 'type': 'M&A', 'status': 'Закрыта', 'buyer': 'gbuy00001',
            'asset': 'Завод', 'title': 'Покупатель купил завод',
            'post_preview': '<b>Покупатель купил завод</b>\n\n<b>Покупатель:</b> не раскрыт\n'
                            '<b>Предмет:</b> Завод\nТекст, одобренный владельцем'}
    text = send_telegram.initial_post_text(deal, comps)
    assert 'не раскрыт' not in text.split('Предмет')[0]
    assert 'ООО «Покупатель»' in text
    assert 'Текст, одобренный владельцем' in text
    unknown = dict(deal, buyer=None)
    assert '<b>Покупатель:</b> не раскрыт' in send_telegram.initial_post_text(unknown, {})


def test_pdf_source_is_stored_as_text_not_as_bytes(tmp_path, monkeypatch):
    """Декабрь 2026: пресс-релиз MD Medical и отчет Росимущества в PDF лежали в
    кэше потоком байтов («%PDF-1.4 …»), и подтверждение фактов не находило в них
    ни одной цитаты. PDF переводится в текст, а мусорная запись прежнего кэша не
    считается скачанной — адрес забирается заново."""
    import fetch_article_texts as articles

    class Resp:
        headers = {}
        def __init__(self, body): self.body = body
        def read(self): return self.body

    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=25: Resp(b"%PDF-1.4\n...binary..."))
    monkeypatch.setattr(articles, "pdf_text", lambda raw: "Общая сумма сделки составила 2 240 млн рублей." * 8)
    body = articles._download("https://example.ru/release.pdf")
    assert "2 240 млн рублей" in articles.article_text(body) and "%PDF" not in body

    monkeypatch.setattr(articles, "RAW", str(tmp_path))
    (tmp_path / "2026-12-17-articles.jsonl").write_text(json.dumps(
        {"url": "https://example.ru/release.pdf", "summary": "%PDF-1.4 %\u00e2\u00e3 1 0 obj" * 20}) + "\n", encoding="utf-8")
    assert "https://example.ru/release.pdf" not in articles.already_fetched()


def test_appending_to_prose_checks_only_the_appended_numbers():
    """G70, 17–22 декабря 2026: дописка абзаца к «Контексту», где уже стоят
    числа, отклонялась — числа ПРЕЖНЕГО текста не лежат в цитате новой правки.
    Дописка проверяется по дописанному; подмена цифры внутри числа — нет."""
    import review
    old = 'Сделку оценили в 200 млн руб. в 2025 году.'
    quote = 'Выкуп прошел в два раунда — на 48,5 млрд и 17,5 млрд рублей.'
    card = {'id': 'g1', 'eco': {'context': old}}
    fix = {'id': 'g1', 'field': 'eco.context', 'old': old, 'quote': quote,
           'new': old + '\n\nВыкуп прошел в два раунда: на 48,5 и 17,5 млрд ₽.'}
    assert not [b for b in review.check(fix, card, {}, {}, set()) if 'числа' in b]
    sneaky = dict(fix, new=old.replace('200', '2100'))
    assert [b for b in review.check(sneaky, card, {}, {}, set()) if 'числа' in b]
    # 24 декабря 2026: прежний текст кончается числом («1,47%.»), дописка
    # через пробел — граница не уходит назад в старое число
    tail_old = 'Миноритариям осталось 1,47%.'
    tail = dict(fix, old=tail_old, new=tail_old + ' Выкуп прошел на 48,5 млрд ₽.')
    assert review.inserted_text(tail['old'], tail['new']) == 'Выкуп прошел на 48,5 млрд ₽.'
    assert not [b for b in review.check(tail, dict(card, eco={'context': tail_old}),
                                        {}, {}, set()) if 'числа' in b]


def test_shown_draft_is_found_after_the_day_file_was_overwritten(tmp_path):
    """26 декабря 2026: приток показал «Электроагрегат», забор перезаписал файл
    дня, владелец нажал «в работу» — и применить решение было не к чему."""
    import subprocess
    import approve

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
                       + list(args), cwd=tmp_path, check=True, capture_output=True)
    day = tmp_path / "data" / "inbox" / "hold" / "2026-12-26.json"
    day.parent.mkdir(parents=True)
    git("init", "-q")
    for drafts in ([{"draft_id": "d1", "title": "показан"}], [{"draft_id": "d2", "title": "новый"}]):
        day.write_text(json.dumps({"drafts": drafts}, ensure_ascii=False), encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "hold")
    assert [d["title"] for d in approve.drafts_from_history({"d1"}, root=str(tmp_path))] == ["показан"]
    assert approve.drafts_from_history({"d9"}, root=str(tmp_path)) == []
    assert approve.drafts_from_history(set(), root=str(tmp_path)) == []


# ---------------------------------------------------------------------------
# Раскрытие эмитентов (29 декабря 2026, Selectel: пост вышел без продавцов)

DISCLOSURE_LIST = """<table><tr><td>1</td><td>Начисленные доходы по эмиссионным ценным бумагам эмитента</td>
<td>29.12.2026</td><td>29.12.2026</td><td><a href="GetMessage.aspx?emId=7810962785&amp;guid={AAA-1}">Загрузить</a></td></tr>
<tr><td>2</td><td>Прекращение у лица права распоряжаться определенным количеством голосов</td>
<td>29.12.2026</td><td>29.12.2026</td><td><a href="GetMessage.aspx?emId=7810962785&amp;guid={BBB-2}">Загрузить</a></td></tr>
<tr><td>3</td><td>Крупная сделка</td><td>01.03.2020</td><td>01.03.2020</td>
<td><a href="GetMessage.aspx?emId=7810962785&amp;guid={CCC-3}">Загрузить</a></td></tr></table>"""


def test_disclosure_reads_the_seller_message_and_not_the_coupons(capsys):
    """Лента ПРАЙМ: по ИНН — список сообщений за дни вокруг сделки и полный текст
    тех, что о долях и голосах; купоны не читаются, старое не показывается."""
    import disclosure
    asked = []

    def get(url):
        asked.append(url)
        if "GetMessage" not in url:
            return DISCLOSURE_LIST
        return "<div>1. Общие сведения 2. Содержание сообщения 2.1. Servertech Holding Ltd, было 38,594%, стало 6,504%</div>"

    note = disclosure.report({"7810962785": "Selectel"}, "2026-12-15", "2027-01-05", get=get)
    text = capsys.readouterr().out
    assert "Servertech Holding Ltd" in text and "Крупная сделка" not in text
    assert [u for u in asked if "GetMessage" in u] == [
        "https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7810962785&guid=%7BBBB-2%7D"]
    assert "disclosure.1prime.ru" in note and "сообщений" not in note.split("Selectel")[0][:5]


def test_disclosure_does_not_call_a_silent_feed_an_empty_one(capsys):
    """Лента не ответила — заметки для приемки нет: «не раскрыт» писать рано."""
    import disclosure

    def down(url):
        raise OSError("лента не ответила")

    assert disclosure.report({"7810962785": "Selectel"}, "2026-12-15", "2027-01-05", get=down) is None
    assert disclosure.report({"7810962785": "Selectel"}, "2026-12-15", "2027-01-05",
                             get=lambda u: "<html>вы не робот?</html>") is None
    assert "НЕ ПРОЧИТАНО" in capsys.readouterr().out


def test_acceptance_needs_disclosure_when_a_party_is_a_joint_stock_company():
    """Selectel (g44155306): «e-disclosure.ru закрыт защитой от роботов» — не ответ,
    находка держит штамп, пока не прочитана открытая лента."""
    import accept_card
    card = {"id": "g44155306", "type": "M&A", "status": "Закрыта", "title": "«Т-Технологии» купили 58% Selectel",
            "asset": "58% АО «Селектел»", "buyer_name": "«Т-Технологии»", "eco": {}, "law": {}}
    base = {"companies": {}}
    codes = lambda c: [x for x, _t in accept_card.findings(c, base)]
    assert "disclosure_unchecked" in codes(card)
    for bad in ("e-disclosure.ru закрыт защитой от роботов",
                "disclosure.1prime.ru: Selectel — 15; о сделке в них: <впишите, что сказано>"):
        assert "disclosure_unchecked" in codes(dict(card, accepted_notes={"checked": {"disclosure": bad}})), bad
    good = "disclosure.1prime.ru: Selectel — 15, прочитано 9; продавцы Servertech и «Тир Пять Инвестиций»"
    assert "disclosure_unchecked" not in codes(dict(card, accepted_notes={"checked": {"disclosure": good}}))
    assert "disclosure" in accept_card.CHECKED_CODES
    llc = dict(card, asset="58% ООО «Ромашка»", title="«Лютик» купил 58% «Ромашки»", buyer_name="ООО «Лютик»")
    assert "disclosure_unchecked" not in codes(llc)


def test_a_stage_post_links_our_post_about_a_related_deal():
    """Владелец, 29 декабря 2026 (ВТБ / WB Банк): в посте о закрытии — ссылка на наш пост о допэмиссии."""
    import format_post
    event = {"kind": "closed", "date": "2026-12-24", "headline": "А купил долю в Б",
             "snapshot": {"type": "M&A", "status": "Закрыта", "buyer": "А", "seller": "В", "asset": "доля в Б"},
             "source": ["Интерфакс", "https://www.interfax.ru/1"]}
    deal = {"id": "g1", "type": "M&A"}
    plain = format_post.render_milestone(deal, event)
    linked = format_post.render_milestone(deal, dict(event, related_post=[
        "Деньги на покупку А привлек через", "допэмиссию", "https://t.me/projectcompassru/333"]))
    line = 'Деньги на покупку А привлек через <a href="https://t.me/projectcompassru/333">допэмиссию</a>\n\n'
    assert line in linked and linked.replace(line, "") == plain


def test_same_words_about_different_companies_are_not_one_news():
    """29 декабря 2026: выкуп «Евраза» при делистинге ушел в дубли такой же новости о ПИК."""
    import promote
    pik = "Совет директоров ПИК установил цену выкупа акций при делистинге"
    assert promote.raw_same_news("Совет директоров «Евраза» определил цену выкупа акций", [pik]) is None
    assert promote.raw_same_news("Совет директоров «Евраза» определил цену выкупа акций при делистинге",
                                 ["«Евраз»: совет директоров назвал цену выкупа акций"])
    assert promote.raw_same_news("Совет директоров группы «ПИК» назвал цену выкупа акций при делистинге", [pik]) == pik


def test_filter_knows_a_new_owner_without_the_word_bought():
    """30 декабря 2026: «Агроном-Сад» пять дней лежал отсеянным — в заголовке нет слова «купил»."""
    import classify
    for t in ("Убыточный липецкий производитель яблок получил нового владельца и директора",
              "Новым владельцем сети «Кофепорт» стал инвестиционный фонд «Бумеранг Капитал»",
              "Российский бизнес производителя красок Akzo Nobel обрёл нового владельца"):
        assert classify.looks_like_deal(t), t
    assert not classify.looks_like_deal("Новый владелец рассказал, что планирует сделать со зданием")
