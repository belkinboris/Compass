# -*- coding: utf-8 -*-
"""Отчет рутины в консоль основателей — человеческим языком, а не жаргоном.

ЗАЧЕМ ВООБЩЕ. До 9 августа рутины писали в Telegram, только когда есть ЧТО
показать, — и «прогон был, ничего не нашлось» было неотличимо от «рутина
сломалась»: и то и другое выглядело молчанием. Так суточный приток простоял
несколько дней незамеченным. Теперь каждая рутина отчитывается в конце ЛЮБОГО
прогона, включая пустой.

ЗАЧЕМ ПЕРЕПИСАНО (в тот же день). Первая версия принимала готовую строку — и
рутины немедленно принесли в канал свою внутреннюю кухню: «G7: дочитана
карточка, 6 полей заполнено», «очередь решений пуста, 6 внутри 24ч тишины».
Партнер такое читать не может: «G7» — наш код бэклога, «поля» — устройство
базы, «в тишине» — вообще не по-русски. Это тот же класс ошибки, что уже
записан в CLAUDE.md («пояснение объясняет смысл числа, а не устройство базы»),
только вылез в отчетах рутин.

КАК ЧИНИТСЯ. Рутина больше НЕ пишет текст — она передает цифры и факты, а
слова подбирает этот файл. Плюс `JARGON`: если во free-text описание работы
(единственное место, где рутина все же пишет прозой) просочился внутренний
термин, отправка ОТКЛОНЯЕТСЯ с подсказкой, чем заменить. Проверка на себе —
в `_self_check()`.

Запуск (так его зовут рутины):
    python3 pipeline/ops_status.py приток --looked 1633 --found 32 --cards 6
    python3 pipeline/ops_status.py публикация --posted 3 --edited 1
    python3 pipeline/ops_status.py публикация --nothing --soon 6 --held 4
    python3 pipeline/ops_status.py качество --did "Дополнили карточку «Пеко»…" --left 57
    python3 pipeline/ops_status.py вычитка --proofread 58 --refused 3 --left 1334 --ids g1,g2,g3
    python3 pipeline/ops_status.py приток --broken "Источники не отвечают"
"""
import argparse
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import console_topics                                      # noqa: E402
import telegram_endpoint                                  # noqa: E402

# ВНУТРЕННЯЯ КУХНЯ, КОТОРОЙ НЕ МЕСТО В КОНСОЛИ. Слева — что писать нельзя,
# справа — чем сказать то же самое человеку. Список пополняется каждый раз,
# когда в канал прилетает очередная невнятица.
JARGON = [
    (r'\bG[1-9]\b', 'код нашего бэклога — скажите словами, что сделали'),
    (r'\bpending\b|предпросмотр', '«ждет вашей проверки»'),
    (r'\bfrom_ingest\b|\breviewed\b|\beco\b|\blaw\b', 'название поля в базе — назовите факт, а не поле'),
    (r'полей\s+заполнено|поля\s+заполнены', '«перенесли N фактов из статьи»'),
    (r'очередь\s+решений', '«карточки, которые ждут вашей кнопки»'),
    # Только словоформы «тишина/тишины/тишине/тишину/тишиной» — не
    # `\w+` без границы: он совпадал внутри имени сделки («ТВК
    # «Тишинка»», «Тишинки», «Тишинской площади») и 23 августа 2026
    # отклонил честный отчет о карточке Capital Group. Тот же класс
    # дефекта, что уже записан в CLAUDE.md («ствол словаря без границы
    # слова ловится внутри чужого слова»), только здесь — в отчетах
    # рутин, а не в разборе притока.
    (r'\bтишин(?:а|е|ы|у|ой)\b', '«выйдут сами, если не трогать»'),
    (r'\bдрафт\w*|\bпромоут\w*|\bмердж\w*|\bbulk\b', 'разработческий жаргон'),
    (r'дочитан\w+\s+карточк', '«дополнили карточку»'),
    # 9 августа владелец прочитал в консоли «восемь заводских и биржевых
    # сделок» и «показатели компаний и терминалов» и спросил, что это значит.
    # Ответа не было: таких категорий у нас нет. Партия из двенадцати
    # РАЗНОРОДНЫХ карточек (завод, приватизация, фонд, торговый комплекс)
    # не сводится к одному ярлыку, и попытка свести рождает выдумку.
    # «сделк\w*» не совпадает с «сделок» — там «о» перед «к» (сдел-О-к, не
    # сдел-к), а не суффикс после общего «сделк»; тот же класс дефекта, что
    # уже записан в CLAUDE.md про стемы без учета конкретной словоформы.
    # Оба варианта — явно, а не понадеявшись на общий стем.
    (r'заводск\w+\s+(и\s+\w+\s+)?(?:сделок|сделк\w*)', 'такого типа сделок у нас нет — назовите компании по именам'),
    (r'биржев\w+\s+(?:сделок|сделк\w*)', 'у нас есть «Продажа с торгов», а «биржевых сделок» нет'),
    # Слова диалекта из CLAUDE.md («Язык для людей»), которые до 20 ноября 2026
    # держались только на памяти пишущего: отчет качества пришел владельцу с
    # «честно проверили еще раз» и «натягивать слабую цитату не стали».
    (r'\bчестн\w*', 'диалект («честный пустой результат») — скажите прямо: «проверили, подтверждения не нашли»'),
    (r'\bнатяг\w*', 'разговорное — «не стали записывать долю без прямой цитаты»'),
    (r'\bзнаменател\w*|\bлинз\w*|\bинвариант\w*|\bидемпотент\w*', 'внутреннее слово — объясните смысл'),
    (r'\bдочитыван\w*|\bобыск\w*|\bштамп\w*|\bпрогон\w*', 'внутреннее слово — «проверка», «проверили»'),
    (r'ё', 'без буквы «ё» (владелец, 26 октября 2026)'),
]

# ТИПЫ СДЕЛОК, КОТОРЫЕ У НАС ЕСТЬ. Все остальное перед словом «сделка» —
# выдуманная категория: см. историю выше.
DEAL_TYPES = ('m&a', 'инвестиционн', 'инвестиц', 'ipo', 'торг', 'структурн',
              'финансирован')
# Слова, которые характеризуют сделку по величине или новизне, а не по типу, —
# они законны и категории не выдумывают.
SIZE_WORDS = ('крупн', 'нов', 'стар', 'свеж', 'мелк', 'небольш', 'закрыт',
              'объявленн', 'несостоявш', 'прошлогодн', 'недавн')
COUNTED_DEALS = re.compile(
    r'(?:\d+|дв[ае]|три|четыре|пять|шесть|семь|восемь|девять|десять|'
    r'одиннадцать|двенадцать)\s+((?:[а-яё]+(?:ых|их|ые|ие)\s+(?:и\s+)?){1,3})'
    r'(?:сделок|сделки|карточек|карточки)', re.I)


def find_invented_category(text):
    """«Восемь заводских и биржевых сделок» — категория, которой у нас нет.

    Признак узкий НАРОЧНО: ловим только попытку обобщить ПАРТИЮ одним
    прилагательным («N <каких-то> сделок»), потому что именно она и рождает
    выдумку — двенадцать разнородных карточек не сводятся к ярлыку. Обычные
    характеристики величины и новизны («восемь крупных сделок») проходят: они
    ничего не выдумывают.
    """
    m = COUNTED_DEALS.search(str(text or ''))
    if not m:
        return None
    words = [w for w in re.split(r'\s+|\bи\b', m.group(1)) if w.strip()]
    unknown = [w for w in words
               if not any(w.lower().startswith(t) for t in DEAL_TYPES + SIZE_WORDS)]
    if not unknown:
        return None
    return ('«%s» — такой категории сделок у нас нет. Партия из разных сделок '
            'не сводится к одному ярлыку: назовите две-три компании по именам, '
            'а про остальные скажите «и еще N».' % m.group(0).strip())


def find_jargon(text):
    """Список (что нашли, чем заменить) — пусто, если текст человеческий."""
    found = []
    for pattern, hint in JARGON:
        m = re.search(pattern, str(text or ''), re.I)
        if m:
            found.append((m.group(0), hint))
    return found


def _plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def render_intake(looked=0, found=0, cards=0, screened=0):
    """Приток: что просмотрели за сутки и что из этого вышло.

    `screened` — сколько сомнительного сырья отсеяно автоматически ДО
    консоли (шаг D, `raw_screen.py --drop`/`--enrich`): владелец 21 августа
    жаловался на поток мусора вроде свадебных заметок в «сомнительных» —
    печатается ВСЕГДА, включая ноль, чтобы «отсеивали и просто нечего было»
    и «шаг не сработал» не выглядели одинаково молчанием.

    Заголовок был «утренний обзор рынка» — приток идет весь день (08–21
    МСК), а не только утром; слово снято 13 сентября 2026 (см.
    `send_intake_run` — с 5 октября 2026 обычный отчет прогона копится на
    сайте и уходит одной сводкой в 18:00; этот текст — запасной путь, если
    сайт цифры не принял)."""
    lines = ['🌅 <b>Компас · приток</b>', '']
    if looked:
        lines.append('Просмотрели %d %s.' % (looked, _plural(looked, 'новость', 'новости', 'новостей')))
    lines.append('Отсеяли как явный мусор еще до консоли — %d.' % screened)
    if not cards:
        lines.append('Новых сделок сегодня нет — бывают тихие дни, это нормально.')
        return '\n'.join(lines)
    if found:
        lines.append('Похожих на сделки — %d.' % found)
    lines.append('')
    # Владелец 27 октября 2026: «не понимаю, про какие кнопки написано» — отчет
    # приходит в тему «Обновления», а карточки с кнопками лежат в теме
    # «Подтверждение постов»; называем тему и сами кнопки.
    lines.append('📋 <b>%d %s %s вашей проверки</b> — в теме «Подтверждение постов», '
                 'под каждой кнопки «Опубликовать» и «Придержать».'
                 % (cards, _plural(cards, 'карточка', 'карточки', 'карточек'),
                    _plural(cards, 'ждет', 'ждут', 'ждут')))
    return '\n'.join(lines)


def send_intake_run(looked=0, found=0, cards=0, screened=0, client=None):
    """Приток: цифры прогона — на сайт, в копилку вечерней сводки.

    Владелец 5 октября 2026: сводку притока — «1 раз в день в 18:00» вместе со
    статистикой Яндекс Метрики. Рутина идет в новом контейнере каждый час и
    помнить день не может, поэтому копит не она, а сайт: `POST
    /api/ops/intake-run`, и в 18:00 МСК сайт сам отправляет одну сводку
    (`main._intake_summary_once`). До этого здесь была «тихая» логика: отчет
    уходил после каждого прогона с карточками и один раз в 21:00 без них —
    до шести сообщений в день. Сбой (`--broken`) по-прежнему уходит сразу.

    Возвращает (успех, пояснение)."""
    import httpx
    site = os.environ.get('APP_BASE_URL', 'https://projectcompass.ru').rstrip('/')
    token = os.environ.get('MODERATION_TOKEN') or os.environ.get('TELEGRAM_WEBHOOK_SECRET') or ''
    if not token:
        return False, 'нет ключа для сайта (MODERATION_TOKEN / TELEGRAM_WEBHOOK_SECRET)'
    body = {'token': token, 'looked': looked, 'found': found, 'cards': cards, 'screened': screened}
    own = client is None
    client = client or httpx.Client(timeout=20)
    try:
        r = client.post('%s/api/ops/intake-run' % site, json=body)
        if r.status_code != 200:
            return False, 'сайт ответил %s' % r.status_code
        return True, 'прогонов в копилке дня: %s' % (r.json() or {}).get('runs_today', '?')
    except Exception as exc:                               # noqa: BLE001
        return False, 'сайт недоступен (%s)' % exc
    finally:
        if own:
            client.close()


def render_publish(posted=0, edited=0, applied=0, soon=0, held=0, unread=0, nothing=False, doubted=0, unsent=0,
                   unsent_names=None, waiting_posts=0):
    """Публикация: что вышло в канал и что еще ждет.

    `soon` и `unread` — РАЗНЫЕ причины ждать, и путать их нельзя: `soon` —
    карточка показана в консоли и ждет решения (до 12 ноября 2026 ее
    публиковала тишина через сутки; теперь — только решение, через сутки
    напоминание в личку); `unread` — карточку еще никто не сверил со статьей, и по молчанию
    она не выйдет НИКОГДА, сколько бы часов ни прошло (защита от каркасных
    дефектов черновика, approve.py/`plan_actions`). До 18 августа обе группы
    считались одним числом «soon» — и владелец час за часом получал «карточка
    выйдет сама», хотя она была не прочитана и не могла выйти: «Ленобласть»/
    «М.видео» простояли так больше суток без единого изменения в отчете.
    """
    lines = []
    if nothing or not (posted or edited or applied):
        lines += ['😴 <b>Компас · публикация</b>', '', 'Сейчас публиковать нечего.']
    else:
        lines += ['📣 <b>Компас · публикация</b>', '']
        done = []
        if posted:
            done.append('опубликовали %d %s' % (posted, _plural(posted, 'сделку', 'сделки', 'сделок')))
        if edited:
            done.append('обновили %d %s' % (edited, _plural(edited, 'пост', 'поста', 'постов')))
        if applied:
            done.append('применили %d %s' % (applied, _plural(applied, 'ваше решение', 'ваших решения', 'ваших решений')))
        lines.append('Готово: %s.' % ', '.join(done))
    if soon or held or waiting_posts or doubted or unsent:
        lines.append('')
        if unsent:
            # 27 октября 2026: 13 принятых карточек (в том числе 5Yes!) трое
            # суток не показывались в консоли — и ни одна строка отчета их не
            # считала: «скоро выйдут» требует показа, «ждут прочтения» —
            # непрочитанности. Состояние без имени — состояние, которого никто
            # не видит. Теперь оно названо и стоит первым.
            # Владелец 27 октября: «вообще не должно быть готовых карточек,
            # которые нам не показывают». Это не очередь, а сбой: публикация
            # сама отправляет такие карточки каждый час (шаг 3а), и строка
            # появляется, только если отправка не удалась.
            lines.append('⛔ Сбой: %d %s %s, но не %s вам — отправка в консоль не прошла, нужна проверка'
                         % (unsent, _plural(unsent, 'карточка', 'карточки', 'карточек'),
                            _plural(unsent, 'готова', 'готовы', 'готовы'),
                            _plural(unsent, 'показана', 'показаны', 'показаны')))
            # Имя и ссылка: иначе строку не на что нажать и нечего открыть
            # (владелец 28 октября 2026: «как посмотреть ту, которая сбой?»).
            for cid, title in (unsent_names or [])[:5]:
                lines.append('   • <a href="https://projectcompass.ru/#/preview/%s">%s</a> — %s'
                             % (html.escape(cid), html.escape(cid), html.escape(_trim(title, 60)) or 'без заголовка'))
        # ВЛАДЕЛЬЦУ — ТОЛЬКО ТО, ЧТО ЖДЕТ ЕГО (10 ноября 2026: «если я должен принимать
        # решения, то какие и где, а если нет, то зачем эта цифра?»). Очередь притока
        # (карточки, которые еще сверяются со статьей) — внутренняя работа рутины, в
        # отчет не выносится; `unread` оставлен в сигнатуре ради совместимости.
        if soon or waiting_posts:
            parts = []
            if soon:
                parts.append('%d %s' % (soon, _plural(soon, 'проект карточки', 'проекта карточек', 'проектов карточек')))
            if waiting_posts:
                parts.append('%d %s' % (waiting_posts, _plural(waiting_posts, 'проект поста', 'проекта постов',
                                                               'проектов постов')))
            lines.append('🗂 Вы еще не ответили: %s. Без вашего решения не выйдет; через сутки '
                         'напомним в личку' % ' и '.join(parts))
        if held:
            lines.append('✋ %d %s вы придержали — %s вашего слова'
                         % (held, _plural(held, 'карточку', 'карточки', 'карточек'),
                            _plural(held, 'ждет', 'ждут', 'ждут')))
        if doubted:
            # Владелец 9 октября 2026: «если карточки какие-то ждут решения, то
            # пиши нам об этом, с количеством и кнопкой». Сомнительные — те, что
            # проверку не прошли: без вашего слова не выйдут никогда.
            # Число то же, что у кнопки «Сомнительные»: новости, не прошедшие
            # проверку, и прочитанные, но не принятые карточки (29 октября
            # 2026: «написано 2 сомнительные, нажимаю — кидают 11»).
            lines.append('⚠️ Новостей без вашего ответа: %d — мы присылали их с вопросом «сделка или нет», '
                         'без ответа не выйдут' % doubted)
    return '\n'.join(lines)


def _trim(s, limit=45):
    """Обрезать по границе слова, не разрубая слово и не оставляя повисшую
    открывающую скобку — профили компаний нередко несут пояснение в скобках
    («CanPack Group, Inc. (владелец активов, американская компания)»), и
    обрезка ровно посередине такого пояснения выглядит сломанной."""
    s = str(s or '').strip()
    if len(s) <= limit:
        return s
    cut = s[:limit].rsplit(' ', 1)[0]
    if '(' in cut and ')' not in cut:
        cut = cut[:cut.rindex('(')].rstrip()
    return cut


def short_name(deal, companies=None):
    """Короткое узнаваемое имя сделки для отчета — по СТРУКТУРНЫМ полям, а
    не по первому попавшемуся капитализированному слову заголовка.

    ПОЧЕМУ ПЕРЕПИСАНО. В русском предложении с заглавной буквы начинается
    ЛЮБОЕ первое слово, а не только имя собственное. Прежняя версия брала
    первое слово заголовка с заглавной буквы как «имя» — и получала
    «Продажа», «Слияние», «Российские», «Государственный» у трех десятков
    заголовков, начинающихся с описания типа сделки, а не со стороны или
    предмета («Продажа Veeam Software фонду Insight Partners…», «Слияние
    Whoosh и МТС Юрент…»). Владелец 16 августа прислал два таких отчета и
    назвал это «безумными косяками».

    Порядок источников — от самого надежного к самому слабому:
    1. название в кавычках из заголовка (почти всегда точное и короткое);
    2. профиль предмета сделки (`target`) или его текст (`asset`);
    3. профиль покупателя (`buyer`) или его текст (`buyer_name`);
    4. продавец текстом (`seller`);
    5. первые три слова заголовка — честно урезанный заголовок, а не
       выдуманное «имя», для редких карточек без единого структурного поля
       (кураторские записи).
    Ничего не сочиняем: каждый источник — то, что уже стоит в базе фактом.
    """
    companies = companies or {}
    title = re.sub(r'\s+', ' ', str(deal.get('title') or '')).strip()
    quoted = re.findall(r'[«"]([^»"]{2,40})[»"]', title)
    if quoted:
        return '«%s»' % quoted[0]
    target = companies.get(deal.get('target') or '', {}).get('name')
    if target:
        return _trim(target)
    if deal.get('asset'):
        return _trim(deal['asset'])
    buyer = companies.get(deal.get('buyer') or '', {}).get('name')
    if buyer:
        return _trim(buyer)
    if deal.get('buyer_name'):
        return _trim(deal['buyer_name'])
    if deal.get('seller'):
        return _trim(deal['seller'])
    return ' '.join(title.split()[:3]) if title else '(без названия)'


def load_base():
    path = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    return json.load(open(path, encoding='utf-8'))


def deal_names(ids, base=None):
    """Короткие имена карточек по их id — из базы, а не из головы."""
    if base is None:
        base = load_base()
    by_id = {d['id']: d for d in base.get('deals', [])}
    companies = base.get('companies', {})
    return [short_name(by_id[i], companies) for i in ids if i in by_id]


def _esc(text):
    return (str(text).replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;'))


def deal_links(ids, base=None):
    """Имена карточек как ссылки на сами карточки — просьба владельца
    21 августа: из отчета «дополнили X» должно быть видно, ЧТО именно
    дополнили, в один клик, а не поиском по сайту."""
    if base is None:
        base = load_base()
    by_id = {d['id']: d for d in base.get('deals', [])}
    companies = base.get('companies', {})
    site = os.environ.get('APP_BASE_URL', 'https://projectcompass.ru').rstrip('/')
    return ['<a href="%s/#/deal/%s">%s</a>'
            % (site, i, _esc(short_name(by_id[i], companies)))
            for i in ids if i in by_id]


def reading_queues(base=None, today=None):
    """(первый проход, недельная, месячная) — размеры трех очередей
    дочитывания, посчитанные ЗДЕСЬ, а не переданные рутиной.

    Просьба владельца 21 августа: отчет «дополнили 3 карточки» не
    отвечал на вопрос «а сколько еще осталось». Рутина передавала
    `--left` только по уровню, по которому работала, — закрыла дневной в
    ноль, и строка исчезала, хотя недельная и месячная очереди не пусты.
    Число, которое печатается каждый раз, надежнее числа, которое надо
    не забыть передать (тот же принцип, что имена карточек из базы, а не
    из головы). Формулы — дословно из REVISION_BRIEF.md («Три уровня
    очереди»)."""
    from datetime import date
    if base is None:
        base = load_base()
    if today is None:
        today = date.today()

    def age_days(c):
        try:
            y, m, d = map(int, str(c.get('added', '')).split('-'))
            return (today - date(y, m, d)).days
        except Exception:
            return None

    deals = base.get('deals', [])
    day = sum(1 for c in deals
              if c.get('reviewed') and not c.get('deep_researched')
              and (age_days(c) or 0) >= 1)
    week = sum(1 for c in deals
               if c.get('deep_researched') and not c.get('weekly_researched')
               and (age_days(c) or 0) >= 7)
    month = sum(1 for c in deals
                if c.get('weekly_researched') and not c.get('followup_researched')
                and (age_days(c) or 0) >= 30)
    return day, week, month


def render_quality(did='', left=0, ids=(), facts=0, base=None, fns_budget=''):
    """Качество: что именно дополнили — ИМЕНАМИ, а не ярлыком партии.

    ПОЧЕМУ ИМЕНАМИ. Пока рутина читала одну карточку за прогон, обобщать было
    нечего — ее называли по имени. С переходом на партии из двенадцати
    РАЗНОРОДНЫХ сделок фраза «что сделал» стала требовать ярлыка на всех, и
    ярлык получался выдуманным: «восемь заводских и биржевых сделок»,
    «показатели компаний и терминалов». Владелец 9 августа спросил, что это
    значит, — и правильного ответа не было. Теперь скрипт строит первую фразу
    сам из заголовков карточек, а `did` описывает НАХОДКИ, где обобщение
    уместно и ничего не выдумывает («независимые оценки экспертов», «кто
    владел активом до сделки»).
    """
    lines = ['🔧 <b>Компас · качество</b>', '']
    if base is None:
        try:
            base = load_base()
        except Exception:
            base = None
    names = deal_links(ids, base) if ids and base else (deal_names(ids) if ids else [])
    if names:
        head = 'Дополнили %d %s: %s' % (
            len(ids), _plural(len(ids), 'карточку', 'карточки', 'карточек'),
            ', '.join(names[:3]))
        if len(names) > 3:
            head += ' и еще %d' % (len(names) - 3)
        if facts:
            head += '. Перенесли из статей %d %s, %s на сайте не было' % (
                facts, _plural(facts, 'факт', 'факта', 'фактов'),
                _plural(facts, 'которого', 'которых', 'которых'))
        lines.append(head + '.')
        if did and did.strip():
            lines.append('')
            lines.append(did.strip())
    else:
        lines.append(did.strip() if did and did.strip()
                     else 'Проверили платформу — все в порядке, чинить нечего.')
    # Остаток очередей считает сам скрипт и печатает ВСЕГДА — «закрыли
    # уровень» без общей картины читалось как «все готово», хотя две
    # другие очереди не пусты (замечание владельца 21 августа).
    if base:
        day, week, month = reading_queues(base)
        lines.append('')
        if day or week or month:
            parts = []
            if day:
                parts.append('%d — первое полное чтение источников' % day)
            if week:
                parts.append('%d — недельная сверка, что вышло нового' % week)
            if month:
                # Не «837 постов за месяц» — владелец 22 августа прочитал
                # именно так. Это старые карточки (обычно давно в базе, не
                # вышедшие недавно), у которых уже была первая и недельная
                # проверка, и раз в месяц им полагается легкая сверка: не
                # изменилось ли что-то с тех пор (сделка закрылась, сорвалась,
                # вышли новые цифры). Число выросло разом, когда опустела
                # недельная очередь, — не потому что за месяц вышло 837 постов.
                parts.append('%d — повторная сверка старых карточек на новые факты' % month)
            lines.append('📚 Еще в очереди на проверку: %s.' % '; '.join(parts))
        else:
            lines.append('📚 Все карточки проверены по своим срокам — очередь пуста.')
    elif left:
        lines.append('')
        lines.append('📚 Еще не дополнены по источникам: %d %s'
                     % (left, _plural(left, 'карточка', 'карточки', 'карточек')))
    # Строку остатка квоты ФНС печатаем, только если рутина сегодня реально
    # ходила в API-ФНС и передала готовую строку (format_stat_summary из
    # fns_client.py) — ops_status.py сам живых запросов не делает, чтобы
    # отчет не превращался в источник побочных трат.
    if fns_budget:
        lines.append('')
        lines.append('💳 %s' % fns_budget)
    return '\n'.join(lines)


def render_proofread(done=0, refused=0, left=0, ids=(), base=None):
    """Вычитка (2 сентября 2026): сколько карточек переписано понятным языком.

    Владельцу важно одно обещание — «факты, цифры и имена не менялись»: это
    не вежливая фраза, а то, что proofread.py проверяет на каждой правке, и
    отчет повторяет его каждый раз, чтобы партнер знал, ЧТО именно делает
    рутина с базой. Отказы — не тревога, а норма: правка, не прошедшая
    проверку, просто не записана, текст остался прежним."""
    lines = ['✍️ <b>Компас · вычитка</b>', '']
    if base is None:
        try:
            base = load_base()
        except Exception:
            base = None
    names = deal_links(ids, base) if ids and base else (deal_names(ids) if ids else [])
    if done:
        head = 'Переписали понятным языком %d %s' % (
            done, _plural(done, 'карточку', 'карточки', 'карточек'))
        if names:
            head += ': ' + ', '.join(names[:3])
            if len(names) > 3:
                head += ' и еще %d' % (len(names) - 3)
        lines.append(head + '. Факты, цифры и имена не менялись — только язык.')
    else:
        lines.append('За этот час вычитать ничего не удалось.')
    if refused:
        lines.append('')
        lines.append('%d %s не %s проверку и не %s — тексты этих полей остались как были.' % (
            refused, _plural(refused, 'правка', 'правки', 'правок'),
            _plural(refused, 'прошла', 'прошли', 'прошли'),
            _plural(refused, 'записана', 'записаны', 'записаны')))
    lines.append('')
    if left:
        lines.append('📚 Еще не вычитаны: %d %s.'
                     % (left, _plural(left, 'карточка', 'карточки', 'карточек')))
    else:
        lines.append('📚 Все карточки вычитаны — очередь пуста.')
    return '\n'.join(lines)


def render_broken(routine, why):
    return ('🚨 <b>Компас · сбой</b>\n\nНе сработало: %s.\n\n<i>%s</i>\n\n'
            'Платформа продолжает работать, но этот шаг сегодня не выполнен.'
            % (routine, why))


def queue_keyboard(soon=0, held=0, unread=0, doubted=0, unsent=0):
    """Кнопки «показать, что там» — чтобы не идти искать руками."""
    row = []
    if soon:
        row.append({'text': '🗂 Без ответа', 'callback_data': 'show:soon'})
    if held:
        row.append({'text': '✋ Что придержано', 'callback_data': 'show:held'})
    rows = [row] if row else []
    if doubted:
        rows.append([{'text': '⚠️ Новости без ответа', 'callback_data': 'show:raw'}])
    return {'inline_keyboard': rows} if rows else None


def post_status(client, token, chat, text, keyboard=None):
    """(отправлено?, причина отказа). Сеть недоступна — не бросаем: отчет о
    прогоне не должен ронять сам прогон. Тема — «Обновления»: это отчет о
    прогоне, не решение, которое от вас ждут."""
    body = {'chat_id': chat, 'text': text, 'parse_mode': 'HTML',
            'disable_web_page_preview': True}
    if keyboard:
        body['reply_markup'] = keyboard
    thread = console_topics.thread_id('update')
    if thread:
        body['message_thread_id'] = thread
    try:
        r = client.post(telegram_endpoint.method_url(token, 'sendMessage'), json=body)
        data = r.json()
    except Exception as e:                                 # noqa: BLE001
        return False, '%s: %s' % (type(e).__name__, e)
    if data.get('ok'):
        return True, None
    # «Группа стала супергруппой» — не сбой, а новый номер чата: Telegram
    # называет его в самом отказе. Повторяем по нему и говорим об этом вслух,
    # чтобы человек знал, куда ушел отчет.
    moved = console_topics.migrated_chat_id(data)
    if moved:
        body['chat_id'] = moved
        try:
            again = client.post(telegram_endpoint.method_url(token, 'sendMessage'), json=body).json()
        except Exception as e:                             # noqa: BLE001
            return False, '%s: %s' % (type(e).__name__, e)
        if again.get('ok'):
            return True, 'адрес консоли изменился, отчет ушел по новому номеру %s' % moved
        return False, again.get('description') or str(again)
    return False, data.get('description') or str(data)


PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def _readiness():
    ingest = os.path.join(ROOT, 'pipeline', 'ingest')
    if ingest not in sys.path:
        sys.path.insert(0, ingest)
    import readiness
    return readiness


def queue_counts(path=PENDING):
    """(soon, held, unread) из pending.json — те же три группы и те же условия,
    что у кнопок «Что скоро выйдет / Что придержано / Что ждет прочтения»
    (`main._queue_reply`). До 9 октября 2026 числа считала рутина и
    передавала ключами, и отчет сказал «5 карточек вы придержали», а кнопка
    ответила «Вы придержали: 0» — в pending.json ни одной `held` не было.
    Файл не прочитался — None, и тогда берутся числа из ключей.
    Состояние карточки — одно место, readiness.state (31 октября 2026):
    «ждет решения» — только показанная в консоли (молчание не публикует
    ничего с 12 ноября 2026); «ждет прочтения» — все, что ждет приток
    (чтение, приемку, второе чтение); не пропущенная приемкой — в
    «сомнительных», не здесь."""
    try:
        cards = json.load(open(path, encoding='utf-8')).get('cards') or []
    except (OSError, ValueError):
        return None
    counts = state_counts(cards)
    return (counts['shown'], counts['held'] + held_posts_count(),
            sum(counts[s] for s in _readiness().WAITING_INTAKE))


def waiting_posts(base):
    """Карточки на сайте, чей пост показан владельцу и ждет кнопки: решения о посте
    нет (не одобрен, не «без поста», не придержан), пост не вышел ни в одном канале,
    сделка свежая (иначе в канал она не пойдет вовсе).

    БЕЗ СРОКА (ревизия 17 ноября 2026): до правки считались только карточки, вышедшие
    за последние семь дней, и карточка, по посту которой решения так и не было,
    через неделю выпадала из отчета. Неделя заменяла другое условие — оно теперь
    записано прямо: пустая отметка в `telegram_posts` значит «пост закрыт без
    отправки» (так же читает `send_telegram.py`), такая карточка кнопки не ждет."""
    ingest = os.path.join(ROOT, 'pipeline', 'ingest')
    if ingest not in sys.path:
        sys.path.insert(0, ingest)
    import send_drafts
    posted = base.get('telegram_posts') or {}
    realty = base.get('telegram_posts_realty') or {}
    return [d for d in base.get('deals') or []
            if d.get('id') not in posted and not realty.get(d.get('id'))
            and not (d.get('post_approved') or d.get('no_post') or d.get('post_held')
                     or (d.get('post_override') and not d.get('post_text_draft')))
            and send_drafts.goes_to_channel(d)]


def waiting_posts_count(path=None):
    path = path or os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    try:
        return len(waiting_posts(json.load(open(path, encoding='utf-8'))))
    except (OSError, ValueError):
        return 0


def held_posts_count(path=None):
    """Посты, придержанные кнопкой «✋ Придержать пост» (10 ноября 2026): карточка на
    сайте, пост ждет в «Что придержано» — кнопка отчета должна их показывать."""
    path = path or os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    try:
        base = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return 0
    posted = base.get('telegram_posts') or {}
    return sum(1 for d in base.get('deals') or [] if d.get('post_held') and not posted.get(d.get('id')))


def state_counts(cards):
    """Counter по состояниям readiness.state — одна таблица для отчета."""
    from collections import Counter
    readiness = _readiness()
    return Counter(readiness.state(c) for c in cards)


def needs_second_reading(card):
    """Одно определение — readiness.needs_second_reading."""
    return _readiness().needs_second_reading(card)


def is_read_through(card):
    """Прочитана, принята и, если нужно, прочитана второй раз — то есть
    консоль вправе ее показать. 28 октября 2026: карточка ЛСР (g0f479af0)
    была принята, но второго чтения не прошла — и попала в строку «⛔ Сбой»,
    хотя ждала обычного шага притока. Состояние «ждет второго чтения» —
    очередь, а не сбой, и считается вместе с «ждут прочтения»."""
    return _readiness().state(card) in ('shown', 'ready_unsent', 'reshow')


def is_unsent(card):
    """Принята, прочитана, но в консоли еще не показана — ни в «скоро выйдут»,
    ни в «ждут прочтения» такая карточка не попадала (27 октября 2026)."""
    return _readiness().state(card) in ('ready_unsent', 'reshow')   # reshow — новая версия не показана (D7)


def unsent_cards(path=PENDING):
    """[(id, заголовок)] карточек-«сбоев» — отчет называет их по имени, чтобы
    было что открыть (владелец 28 октября 2026: «как посмотреть ту, которая
    сбой?» — у строки с числом не было ни имени, ни кнопки)."""
    try:
        cards = json.load(open(path, encoding='utf-8')).get('cards') or []
    except (OSError, ValueError):
        return []
    out = [(str(c.get('id') or ''), str(c.get('title') or '')) for c in cards if is_unsent(c)]
    if out:
        # Карточку мог показать другой прогон: сайт помнит показ, а отметка
        # `draft_sent` в pending.json этого чекаута еще не записана (10 ноября
        # 2026: четыре карточки, показанные в 10:00 МСК, отчет назвал «⛔ Сбой»).
        # Сбой — только то, чего не помнит и сайт.
        shown = _site_shown_ids()
        out = [(cid, t) for cid, t in out if cid not in shown]
    return out


def _site_shown_ids():
    """id карточек, которые сайт помнит показанными в консоли; пусто, если сайт не ответил."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest'))
        import send_drafts
        return set(((send_drafts.site_shown() or {}).get('cards') or {}).keys())
    except Exception:
        return set()


def unsent_count(path=PENDING):
    return len(unsent_cards(path))


def doubted_count(path=PENDING, inbox=None):
    """Сомнительные — так же, как кнопка «Сомнительные» (`main._queue_reply`,
    kind=raw): карточки с вердиктом приемки «не пропущена» (`hold_reason`, не
    придержанные) плюс нерешенное сырье последнего файла `data/inbox/hold`.
    Сырья в контейнере может не быть — тогда считаются только карточки."""
    try:
        cards = json.load(open(path, encoding='utf-8')).get('cards') or []
    except (OSError, ValueError):
        cards = []
    # Только новости, которые МЫ ПРИСЛАЛИ владельцу с вопросом «сделка или нет» и на
    # которые он не ответил (владелец, 10 ноября 2026: «зачем выносить сомнительные,
    # где ты и сам можешь принять решение»). Прочитанные и не принятые карточки решает
    # рутина притока, в отчет владельцу они не идут.
    n = 0
    inbox = inbox or os.path.join(ROOT, 'data', 'inbox')
    hold_dir = os.path.join(inbox, 'hold')
    try:
        names = sorted(x for x in os.listdir(hold_dir) if x.endswith('.json'))
        state = json.load(open(os.path.join(inbox, 'moderation_state.json'), encoding='utf-8')) \
            if os.path.exists(os.path.join(inbox, 'moderation_state.json')) else {}
        drafts = json.load(open(os.path.join(hold_dir, names[-1]), encoding='utf-8')).get('drafts') or [] if names else []
        shown = set((state.get('raw_sent_titles') or {}))
        n += sum(1 for d in _readiness().undecided_raw(drafts, state) if str(d.get('draft_id')) in shown)
    except (OSError, ValueError):
        pass
    return n


def build(args):
    """(текст, клавиатура) по разобранным аргументам."""
    if args.broken:
        return render_broken(args.routine, args.broken), None
    if args.routine == 'приток':
        return render_intake(args.looked, args.found, args.cards, args.screened), None
    if args.routine == 'публикация':
        path = getattr(args, 'pending', None) or PENDING
        counts = queue_counts(path)
        if counts is not None:
            args.soon, args.held, args.unread = counts
        doubted = doubted_count(path, getattr(args, 'inbox', None))
        names = unsent_cards(path)
        unsent = len(names)
        # Посты, ждущие кнопки, — из базы рядом с этой очередью (тест с чужим
        # pending.json не видит боевую базу).
        base_path = os.path.join(os.path.dirname(os.path.abspath(path)), 'deals_promoted.json')
        waiting = waiting_posts_count(base_path) if os.path.exists(base_path) else 0
        text = render_publish(args.posted, args.edited, args.applied,
                              args.soon, args.held, args.unread, args.nothing, doubted, unsent,
                              unsent_names=names, waiting_posts=waiting)
        return text, queue_keyboard(args.soon + waiting, args.held, 0, doubted, unsent)
    ids = [i.strip() for i in args.ids.split(',') if i.strip()]
    if args.routine == 'вычитка':
        return render_proofread(args.proofread, args.refused, args.left, ids), None
    return render_quality(args.did, args.left, ids, args.facts, fns_budget=args.fns_budget), None


def main(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('routine', choices=['приток', 'публикация', 'качество', 'вычитка'])
    p.add_argument('--proofread', type=int, default=0,
                   help='вычитка: сколько карточек переписано и получило штамп proofread')
    p.add_argument('--refused', type=int, default=0,
                   help='вычитка: сколько правок не прошли проверку proofread.py')
    p.add_argument('--looked', type=int, default=0)
    p.add_argument('--found', type=int, default=0)
    p.add_argument('--cards', type=int, default=0)
    p.add_argument('--screened', type=int, default=0,
                   help='сомнительного сырья отсеяно автоматически (raw_screen.py) до консоли')
    p.add_argument('--posted', type=int, default=0)
    p.add_argument('--edited', type=int, default=0)
    p.add_argument('--applied', type=int, default=0)
    p.add_argument('--soon', type=int, default=0)
    p.add_argument('--held', type=int, default=0)
    p.add_argument('--unread', type=int, default=0,
                   help='ждут прочтения против источника')
    p.add_argument('--pending', default='',
                   help='публикация: путь к pending.json (по умолчанию static/data/pending.json); '
                        'числа --soon/--held/--unread считаются из него, ключи — запасной вариант')
    p.add_argument('--nothing', action='store_true')
    p.add_argument('--did', default='')
    p.add_argument('--left', type=int, default=0)
    p.add_argument('--ids', default='',
                   help='id карточек партии через запятую — имена скрипт возьмет из базы')
    p.add_argument('--facts', type=int, default=0,
                   help='сколько фактов перенесено из статей')
    p.add_argument('--fns-budget', default='',
                   help='готовая строка format_stat_summary() из fns_client.py — только если '
                        'рутина сегодня реально ходила в API-ФНС; сам ops_status.py в API не ходит')
    p.add_argument('--broken', default='')
    try:
        args = p.parse_args(argv)
    except SystemExit:
        print(__doc__)
        return 1

    bad = find_jargon(args.did) + find_jargon(args.broken)
    if bad:
        print('НЕ ОТПРАВЛЕНО: в тексте внутренний жаргон, партнер его не поймет.')
        for word, hint in bad:
            print('   «%s» -> %s' % (word, hint))
        return 1
    invented = find_invented_category(args.did) or find_invented_category(args.broken)
    if invented:
        print('НЕ ОТПРАВЛЕНО: %s' % invented)
        return 1

    if args.routine == 'приток' and not args.broken:
        ok, why = send_intake_run(args.looked, args.found, args.cards, args.screened)
        if ok:
            print('Цифры прогона переданы сайту (%s); сводка дня уйдет в консоль в 18:00 МСК.' % why)
            return 0
        # Сайт не принял цифры — не теряем сигнал «приток жив»: отчет уходит
        # в консоль по-старому, сразу, с пометкой.
        print('Сайт не принял цифры (%s) — отправляю отчет прогона в консоль сразу.' % why)

    text, keyboard = build(args)
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    # ЗДЕСЬ И БЫЛА УТЕЧКА 7 сентября 2026. Этот шаг читал
    # `TELEGRAM_REVIEW_GROUP_ID` НАПРЯМУЮ, мимо `console_chats()`, — а в
    # контейнере рутин эта переменная содержала номер публичного КАНАЛА. Сайт
    # в ту минуту перезапускался после сборки, запасной путь честно
    # отработал, и отчет «🔧 Компас · качество» ушел подписчикам. Общая точка
    # входа для этого и заводилась («раньше каждый читал переменные
    # по-своему»), но ops_status.py к ней так и не перевели — правило,
    # записанное в одном месте, ничего не значит для кода, который его не
    # зовет. Теперь адрес берется там же, где у остальных трех скриптов
    # консоли, и канал из кандидатов вычеркнут.
    chats = console_topics.console_chats()
    leak = console_topics.channel_leak_note()
    if leak:
        print('ВНИМАНИЕ: %s' % leak)
    if not token or not chats:
        print('Некому отправлять отчет (нет токена или адреса консоли) — вот что ушло бы:')
        print(re.sub(r'<[^>]+>', '', text))
        return 1
    import httpx
    sent, last_why = 0, None
    with httpx.Client(timeout=20) as client:
        for chat in chats:
            ok, why = post_status(client, token, chat, text, keyboard)
            if ok:
                sent += 1
                if why:
                    print(why)
            else:
                last_why = why
    if not sent:
        print('Отчет не ушел (%s).' % last_why)
        return 1
    print('Отчет отправлен в консоль (адресов: %d).' % sent)
    return 0


def _self_check():
    """Правила проверяются на себе — иначе жаргон снова уедет в канал."""
    # Ровно те две фразы, которые владелец прислал как непонятные.
    assert find_jargon('G7 — дочитана карточка, 6 полей заполнено')
    assert find_jargon('очередь решений пуста, 6 внутри 24ч тишины')
    # Человеческий текст проходит.
    assert not find_jargon('Дополнили карточку «Родные поля» — перенесли 6 фактов из статьи.')
    assert find_jargon('На девяти сделках честно проверили еще раз — натягивать слабую цитату не стали')
    assert not find_jargon('Проверили еще раз девять сделок: прямой цитаты о доле не нашли, долю не записали.')
    # ВЫДУМАННАЯ КАТЕГОРИЯ ПАРТИИ. Владелец 9 августа прислал два вопроса:
    # «что значит „восемь заводских и биржевых сделок"» и «что значит
    # „показатели компаний и терминалов"». Ответа не было — таких категорий у
    # нас нет; их породила попытка свести двенадцать разнородных карточек к
    # одному ярлыку.
    assert find_jargon('Дополнили восемь заводских и биржевых сделок')
    assert find_invented_category('Дополнили восемь заводских и биржевых сделок')
    assert find_invented_category('шесть портовых и складских сделок')
    # А величина и наши настоящие типы сделок — проходят: они ничего не выдумывают.
    assert not find_invented_category('восемь крупных сделок')
    assert not find_invented_category('12 инвестиционных сделок')
    assert not find_invented_category('Дополнили двенадцать карточек')
    # Имена берутся из базы, а не из головы. Название в кавычках — точнее
    # всего, берется первым, даже когда структурных полей тоже хватает.
    assert short_name({'title': '«Росхим» может приобрести Восточный нефтехимический терминал',
                       'target': 'x'}, {'x': {'name': 'АО «Росхим»'}}) == '«Росхим»'
    # ГЛАВНАЯ ЗАЩИТА ЭТОЙ ПРАВКИ: заголовок начинается с описания ТИПА
    # сделки («Продажа», «Слияние»), а не со стороны — старая версия взяла
    # бы именно это слово с заглавной. Профиль предмета сделки перебивает
    # такое заглавное слово и дает настоящее имя.
    assert short_name({'title': 'Продажа Veeam Software фонду Insight Partners за $5 млрд',
                       'target': 'v'}, {'v': {'name': 'Veeam Software'}}) == 'Veeam Software'
    assert short_name({'title': 'Слияние Whoosh и МТС Юрент (ЮрентБайк.ру)'}) \
        != 'Слияние'
    assert short_name({'title': 'Российские активы CanPack переданы во временное управление'}) \
        != 'Российские'
    # Ни кавычек, ни структурных полей — честно урезанный заголовок, а не
    # выдуманное «имя» по первой заглавной букве.
    assert short_name({'title': 'ВЭБ.РФ объявила о приобретении ГТЛК'}) == 'ВЭБ.РФ объявила о'
    # Склонения, ради которых все и затевалось.
    assert '1 проект карточки' in render_publish(nothing=True, soon=1)
    assert '3 проекта карточек' in render_publish(nothing=True, soon=3)
    assert '6 проектов карточек' in render_publish(nothing=True, soon=6)
    assert '2 проекта постов' in render_publish(nothing=True, waiting_posts=2)
    # Пустой прогон обязан быть внятным, а не молчаливым.
    assert 'публиковать нечего' in render_publish(nothing=True).lower()
    assert 'тихие дни' in render_intake(looked=1633)
    assert 'утренний' not in render_intake(looked=1633).lower()
    # Отсев сырья (раздел D) печатается даже нулем — иначе «отсеивать
    # нечего» и «шаг отсева не запускался» снова неотличимы в отчете.
    assert 'Отсеяли' in render_intake(looked=100, screened=0)
    assert '7' in render_intake(looked=100, screened=7)
    # Кнопки появляются только там, где есть что показать.
    assert queue_keyboard(0, 0) is None
    assert queue_keyboard(6, 4)['inline_keyboard'][0][0]['callback_data'] == 'show:soon'
    # «Скоро выйдет» и «ждет прочтения» — РАЗНЫЕ утверждения, путать их
    # нельзя (18 августа так и застряли «Ленобласть»/«М.видео»): у карточки,
    # которую еще не прочитали, текст не должен обещать, что она выйдет сама.
    # Очередь притока владельцу не выносится (10 ноября 2026: «если я должен принимать
    # решения, то какие и где, а если нет, то зачем эта цифра?»).
    unread_text = render_publish(nothing=True, unread=2)
    assert 'прочтения' not in unread_text
    assert queue_keyboard(0, 0, 3) is None
    # Вычитка: обещание «факты не менялись» — в каждом отчете, отказы названы
    # по-человечески, пустой час не выглядит как молчание.
    text = render_proofread(58, 3, 1334, base={'deals': []})
    assert '58 карточек' in text and 'не менялись' in text and '3 правки не прошли' in text
    assert '1334' in text and not find_jargon(text)
    assert 'ничего не удалось' in render_proofread(0, 0, 10, base={'deals': []})
    assert 'очередь пуста' in render_proofread(5, 0, 0, base={'deals': []})
    print('Самопроверка отчетов пройдена.')


if __name__ == '__main__':
    if '--self-check' in sys.argv:
        _self_check()
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
