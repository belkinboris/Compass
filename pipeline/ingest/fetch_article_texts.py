# -*- coding: utf-8 -*-
"""Дозабор ПОЛНЫХ текстов статей-источников для сборки карточки чтением.

ЗАЧЕМ. Лента отдает заголовок и короткую аннотацию — замер по сырью за август:
медиана 130 знаков, 87% записей короче 300, у четверти аннотации нет вовсе.
А факты живут в теле статьи: «Прежний собственник — Патвакан Мкртчян»,
«стоимость актива могла составить от 370 млн до 430 млн руб.», оценка завода
«Квант» в 1–1,5 млрд ₽ — ничего из этого в аннотациях не было. Полный текст —
медиана 6383 знака, в ~49 раз больше того, что видит разбор. review.py
принимает правку только с цитатой, дословно лежащей в сыром тексте на диске
(data/inbox/raw), — значит, тело статьи надо забрать и положить туда же, как
обычную запись притока: {'url', 'title', 'summary': <текст без разметки>}.

КТО ЗОВЕТ. С 8 августа — САМ promote.py, сразу после того как карточка прошла
ворота: до этого дозабор был отдельной командой, которую надо было не забыть
запустить, и из 84 карточек притока полный текст был скачан для 13 — карточка
NexTouch/«Квант» два дня простояла с пустыми линзами при 326 КБ текста в
кэше. Ручной запуск по id карточки остался для дочитывания старых карточек
(приоритет G7).

Кроме адресов из самих карточек скрипт забирает и адрес, ПРЯМО НАЗВАННЫЙ в
аргументах, — это второй источник, найденный поиском для карточки, у которой
первый исчерпан (см. докстроку `main`). Доверия это адресу не прибавляет:
чтобы факт из него попал в карточку, `review.py` потребует и дословную цитату,
и присутствие адреса в кэше.

Запуск:
    python3 pipeline/ingest/fetch_article_texts.py <id карточки> [...]  # сухой
    python3 pipeline/ingest/fetch_article_texts.py <id> [...] --write   # записать
    python3 pipeline/ingest/fetch_article_texts.py https://... --write  # второй источник
"""
import html as html_lib
import json
import os
import re
import sys
from datetime import date
from urllib.parse import quote, urlsplit, urlunsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
RAW = os.path.join(ROOT, 'data', 'inbox', 'raw')

sys.path.insert(0, HERE)
from strip_comments import cut_comment_text, strip_comment_html  # noqa: E402
sys.path.insert(0, os.path.dirname(HERE))
from source_names import is_aggregator  # noqa: E402


def page_title(raw_html):
    """Настоящий заголовок страницы (`<title>`/og:title) — или `None`, если
    не нашелся. `card_urls()` раньше клала в `title` записи кэша заголовок
    самой КАРТОЧКИ (известная ошибка, known_issues/card.md, 26 октября
    2026): читающий видел собственный же заголовок и рисковал принять его
    за независимое подтверждение. Настоящий заголовок страницы вместо
    этого — честная проверка, не циклическая."""
    m = re.search(r'<title[^>]*>(.*?)</title>', raw_html, flags=re.S | re.I)
    if not m:
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']',
                       raw_html, flags=re.I)
    if not m:
        return None
    title = html_lib.unescape(re.sub(r'<[^>]+>', ' ', m.group(1)))
    title = re.sub(r'\s+', ' ', title).strip()
    return title or None


def article_text(raw_html):
    """Текст без разметки. Скрипты и стили выкидываются целиком: внутри них
    цитат не бывает, а мусора — мегабайты. Комментарии читателей под статьей
    тоже (с 7 ноября 2026, бэклог A30): иначе обрывок чужого мнения проходит
    проверку цитат как факт источника — `strip_comments.py`."""
    def plain(page):
        page = re.sub(r'<script\b.*?</script>|<style\b.*?</style>', ' ',
                      page, flags=re.S | re.I)
        text = html_lib.unescape(re.sub(r'<[^>]+>', ' ', page))
        return cut_comment_text(re.sub(r'\s+', ' ', text).strip())[0]
    text = plain(strip_comment_html(raw_html))
    # Класс «comments» на обертке всей страницы срезал бы и статью: тогда
    # остается только отрез хвоста по словам (ярус 2).
    return text if len(text) > 200 else plain(raw_html)


# ПЕРВОИСТОЧНИК ЗА АГРЕГАТОРОМ (владелец, 10 ноября 2026, «Медприбор»
# gb89d3a84: «статья mergers отсылает на статью коммерсанта… ты плохо читаешь
# статью и не видишь, что там важный источник отмечен»). Заметка агрегатора
# часто пересказывает чужую статью и ставит на нее ссылку прямо в тексте
# («Как стало известно „Коммерсанту“»). Текст без разметки эту ссылку теряет,
# поэтому адреса из абзацев заметки сохраняются в записи (`cites`) и
# скачиваются вместе с ней, а приемка (`accept_card`, aggregator_cites_primary)
# не пускает карточку, пока процитированный первоисточник не стоит в `src`.
CITE_SKIP_HOSTS = ('t.me', 'telegram.me', 'vk.com', 'ok.ru', 'twitter.com', 'x.com', 'facebook.com',
                   'youtube.com', 'dzen.ru', 'zen.yandex.ru', 'yandex.ru', 'google.com', 'apple.com',
                   'instagram.com', 'linkedin.com', 'wa.me')


def cited_links(raw_html, page_url):
    """Адреса, на которые заметка ссылается В ТЕКСТЕ (внутри абзацев <p>):
    чужие сайты, не соцсети и не главная страница. Меню, реклама и счетчики
    стоят вне абзацев и сюда не попадают."""
    from source_names import host_of, is_undesirable
    own = host_of(page_url)
    out = []
    for para in re.findall(r'<p\b[^>]*>(.*?)</p>', raw_html, re.S | re.I):
        for href in re.findall(r'href="(https?://[^"#]+)"', para, re.I):
            href = html_lib.unescape(href).strip()
            host = host_of(href)
            path = urlsplit(href).path.strip('/')
            if not host or host == own or not path or is_undesirable(href):
                continue
            if any(host == h or host.endswith('.' + h) for h in CITE_SKIP_HOSTS):
                continue
            if href not in out:
                out.append(href)
    return out


TG_POST_RE = re.compile(r'^https://t\.me/([^/s][^/]*)/(\d+)/?$')


def telegram_preview_url(url):
    """t.me/<канал>/<id> отдает только виджет на JS (страница пуста без
    браузера) — превью-версия t.me/s/<канал>/<id> отдает готовый HTML с
    текстом поста, ее и просят у сайта роботы. None, если url не похож на
    прямую ссылку на пост канала (обсуждения, /s/ уже стоит и т. п.).
    Возвращает (адрес превью, канал, id) — канал и id нужны потом, чтобы
    найти СВОЙ пост среди окна соседних на превью-странице."""
    m = TG_POST_RE.match(url.split('?', 1)[0])
    if not m:
        return None
    channel, post_id = m.groups()
    return 'https://t.me/s/%s/%s' % (channel, post_id), channel, post_id


def telegram_post_text(raw_html, channel, post_id):
    """Текст ИМЕННО поста <channel>/<post_id>, а не всей ленты канала вокруг
    него: превью-страница отдает окно из ~20 соседних сообщений разом, у
    каждого свой `data-post="<канал>/<id>"` на обертке. Первый попавшийся
    `tgme_widget_message_text` в файле — почти всегда ЧУЖОЙ пост (сосед по
    ленте, не запрошенный) — соответствие ищем по этому атрибуту, а не по
    порядку в файле."""
    anchor = re.search(r'data-post="%s/%s"' % (re.escape(channel), post_id), raw_html)
    if not anchor:
        return None
    # следующий тег .tgme_widget_message_text ПОСЛЕ найденной обертки —
    # он и до следующего data-post (соседнего сообщения) включительно
    tail = raw_html[anchor.end():]
    next_post = re.search(r'data-post="', tail)
    window = tail[:next_post.start()] if next_post else tail
    m = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',
                  window, re.S)
    if not m:
        return None
    text = html_lib.unescape(re.sub(r'<br\s*/?>', '\n', m.group(1)))
    return re.sub(r'[ \t]+', ' ', re.sub(r'<[^>]+>', ' ', text)).strip()


def encode_url(url):
    """Процент-кодирует путь/запрос, оставляя домен и схему как есть.

    tadviser.ru и подобные держат кириллицу прямо в пути статьи
    (.../index.php/Компания:АЛД_Автомотив). `urllib.request` пытается
    закодировать строку запроса как ASCII и падает с
    `'ascii' codec can't encode characters` — не сетевая ошибка, а то, что
    адрес ни разу не был процент-кодирован. `quote(safe=...)` не трогает
    уже закодированные адреса (в них нет кириллицы, save остается тем же)."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc,
                        quote(parts.path, safe="/%"),
                        quote(parts.query, safe="=&%"),
                        parts.fragment))


RBC_HOSTS = ('rbc.ru', 'www.rbc.ru')


def open_part_url(url):
    """Запасной адрес с открытой частью статьи за подпиской — или None.

    РБК (27 ноября 2026, «Циан сменил основных акционеров», E19): основная
    страница статьи по подписке отдает роботу пустое тело (200 и 0 знаков), а
    amp-версия того же адреса — заголовок и вводку, в которых уже есть
    стороны и размер пакета. Адрес строится механически:
    www.rbc.ru/<рубрика>/<дата>/<id> -> amp.rbc.ru/rbcnews/<рубрика>/<дата>/<id>.
    В кэш запись ложится под ИСХОДНЫМ адресом — тем, что стоит в `src`
    карточки: `review.py` ищет текст по нему."""
    parts = urlsplit(url)
    path = parts.path.strip('/')
    if parts.netloc.lower() not in RBC_HOSTS or path.count('/') < 2:
        return None
    return 'https://amp.rbc.ru/rbcnews/' + path


def _download(fetch_url):
    """Тело страницы по адресу. Сервер (или его CDN) иногда сжимает ответ
    gzip'ом, даже когда запрос не просил Accept-Encoding — так было с
    printindustry.ru: `read().decode('utf-8', 'ignore')` без распаковки
    превращал тело в мусорные байты, которые проходили проверку длины
    (>200 знаков) и оседали в кэше нечитаемыми — цитата из НАСТОЯЩЕЙ статьи
    потом не находилась вообще, хотя страница была скачана."""
    import urllib.request
    req = urllib.request.Request(fetch_url, headers={
        'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                       'AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/124.0.0.0 Safari/537.36'),
        'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
    })
    resp = urllib.request.urlopen(req, timeout=25)
    raw = resp.read()
    if resp.headers.get('Content-Encoding', '').lower() == 'gzip':
        import gzip as gzip_lib
        raw = gzip_lib.decompress(raw)
    if is_pdf_bytes(raw):
        # Пресс-релиз или отчет в PDF (MD Medical, Росимущество, декабрь 2026):
        # `decode` превращал его в поток байтов, который проходил проверку длины
        # и оседал в кэше — цитата из документа потом не находилась.
        return '<html><body><p>%s</p></body></html>' % html_lib.escape(pdf_text(raw))
    return decode_page(raw)


def decode_page(raw):
    """Текст страницы: UTF-8, а если русские буквы в нем теряются — windows-1251.

    29 декабря 2026: лента раскрытия ПРАЙМ отдает windows-1251, и прежнее чтение
    только как UTF-8 сохранило сообщение «Магнита» без единой русской буквы."""
    text = raw.decode('utf-8', 'ignore')
    lost = len(raw) - len(text.encode('utf-8'))
    if lost > len(re.findall('[а-яё]', text, re.I)):
        return raw.decode('cp1251', 'replace')
    return text


def is_pdf_bytes(raw):
    return raw[:1024].lstrip().startswith(b'%PDF-')


def is_pdf_garbage(text):
    """Запись кэша, где вместо текста лежит PDF как байты (скачано до 20 декабря 2026)."""
    return str(text or '').lstrip().startswith('%PDF-')


def pdf_text(raw):
    """Текст PDF через pdftotext (poppler). Нет программы или текста — ошибка:
    честнее не забрать документ, чем положить в кэш нечитаемое."""
    import shutil
    import subprocess
    if not shutil.which('pdftotext'):
        raise ValueError('PDF: нет программы pdftotext')
    out = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw, capture_output=True, timeout=60)
    text = out.stdout.decode('utf-8', 'ignore')
    if out.returncode != 0 or len(text.strip()) <= 200:
        raise ValueError('PDF: текст не извлекается (скан или пустой документ)')
    return text


def already_fetched():
    """Адреса, чей полный текст уже лежит на диске: второй раз не качаем.

    Без этого повторный прогон promote (перезапуск рутины, ручная проверка)
    скачивал бы те же статьи заново — а поверх лимитов чужих сайтов лучше
    не ходить дважды за тем же."""
    urls = set()
    if not os.path.isdir(RAW):
        return urls
    for name in os.listdir(RAW):
        if not name.endswith('-articles.jsonl'):
            continue
        for line in open(os.path.join(RAW, name), encoding='utf-8'):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if not is_pdf_garbage(rec.get('summary')):
                urls.add(str(rec.get('url')))
    return urls


def fetch_and_store(targets, write=True):
    """Скачать полные тексты и дописать в data/inbox/raw/<дата>-articles.jsonl.

    `targets` — список (метка, url, заголовок); метка нужна только для отчета.
    Сетевые ошибки НЕ валят вызывающего: недоступная статья — обычное дело
    (пейволл, защита от роботов), и провал одного адреса не должен останавливать
    ворота. Возвращает (сколько скачано, сколько не вышло)."""
    skip = already_fetched()
    out = os.path.join(RAW, '%s-articles.jsonl' % date.today().isoformat())
    records, failed = [], 0
    targets = list(targets)
    i = 0
    while i < len(targets):
        label, url, title = targets[i]
        i += 1
        if url in skip:
            print('  УЖЕ ЕСТЬ  %s %s' % (label, url))
            continue
        skip.add(url)
        tg = telegram_preview_url(url)
        fetch_url = encode_url(tg[0] if tg else url)
        # Основной адрес, затем открытая часть статьи за подпиской (если у
        # издания она есть): пустая или короткая страница — повод попробовать
        # запасной адрес, а не сдаться.
        body, text, error = '', '', None
        for attempt in [fetch_url] + ([] if tg else [u for u in [open_part_url(url)] if u]):
            try:
                body = _download(attempt)
                text = (telegram_post_text(body, tg[1], tg[2]) if tg else None) or article_text(body)
                if len(text) <= 200:
                    raise ValueError('подозрительно короткий текст (%d знаков)' % len(text))
                error = None
                break
            except Exception as e:
                error = error or e
        if error is not None:
            print('  НЕ ЗАБРАН %s %s (%s)' % (label, url, error))
            failed += 1
            continue
        # У поста Telegram заголовка страницы нет: его «заголовок» — первое
        # предложение самого поста, а не переданная метка (ею бывает заголовок
        # карточки, и приемка тогда сравнивает заголовок сам с собой —
        # g37b0daa0, 18 декабря 2026, known_issues/card.md).
        real_title = (page_title(body) if not tg
                      else re.split(r'(?<=[.!?…])\s|\n', text.strip(), maxsplit=1)[0][:200].strip() or None)
        # Страница без своего заголовка (лента ПРАЙМ) — пустой заголовок, а не переданная метка: с ней
        # приемка сравнивала заголовок карточки сам с собой (g6fe67201, 29 декабря 2026).
        rec = {'url': url, 'title': real_title or '', 'summary': text}
        if not tg and is_aggregator(url):
            cites = cited_links(body, url)
            if cites:
                rec['cites'] = cites
                targets += [('первоисточник агрегатора', c, title) for c in cites]
        records.append(rec)
        print('  ЗАБРАН    %s %s (%d знаков)' % (label, url, len(text)))
        for c in rec.get('cites') or []:
            print('            ссылается на %s' % c)
    if write and records:
        os.makedirs(RAW, exist_ok=True)
        with open(out, 'a', encoding='utf-8') as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return len(records), failed


def card_urls(ids):
    cards = {d['id']: d for d in json.load(open(BASE, encoding='utf-8'))['deals']}
    if os.path.exists(PENDING):
        cards.update({c['id']: c for c in
                      json.load(open(PENDING, encoding='utf-8'))['cards']})
    urls = []
    for cid in ids:
        card = cards.get(cid)
        assert card, 'карточки %s нет ни в базе, ни в предпросмотре' % cid
        for s in card.get('src') or []:
            if len(s) > 1 and str(s[1]).startswith('http'):
                urls.append((cid, str(s[1]), str(card.get('title') or '')))
    return urls


def main(args, write=False):
    """Аргументы — id карточек и/или прямые адреса статей.

    Прямой адрес — это ВТОРОЙ ИСТОЧНИК, найденный поиском для карточки, у
    которой первый источник исчерпан. Замер 10 августа: у 80% прочитанных
    карточек источник ровно один, и после честного чтения линза «Юрист»
    остается пустой у 56%, а обе линзы бедны у 29% — потолок здесь не в
    чтении, а в том, что одна заметка про сделку не пишет ни о заверениях,
    ни о согласованиях.

    Скачать статью — не то же самое, что поверить ей. Дальше действует
    обычный порядок: адрес дописывается в `src` карточки через `review.py`,
    который проверяет, что этот адрес ДЕЙСТВИТЕЛЬНО забран и лежит в кэше, а
    каждая цитата дословно лежит в скачанном тексте. Поэтому найденное
    поиском попадает в карточку ровно теми же воротами, что и все остальное,
    и «правдоподобный пересказ из выдачи» через них не проходит.
    """
    ids = [a for a in args if not a.startswith('http')]
    found = [a for a in args if a.startswith('http')]
    targets = card_urls(ids) + [('найден поиском', u, '') for u in found]
    fetched, failed = fetch_and_store(targets, write=write)
    if not write:
        print('Сухой прогон: %d статей скачано, %d недоступно. Запись — с ключом --write.'
              % (fetched, failed))
    else:
        print('Дописано: %d записей, недоступно: %d.' % (fetched, failed))
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--write']
    sys.exit(main(args, write='--write' in sys.argv))
