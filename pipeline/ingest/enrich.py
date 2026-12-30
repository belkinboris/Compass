# -*- coding: utf-8 -*-
"""Приток, шаг 3б: новость о сделке, которая УЖЕ ЕСТЬ в базе.

ЗАЧЕМ ОТДЕЛЬНЫЙ ШАГ. `triage.py` делит сырье на «новая сделка» и
«дополнить карточку N», но потребитель был только у первого: `draft.py` берет
записи с вердиктом `new` и молча выбрасывает `enrich:<id>`. Между тем это самый
частый случай в жизни: об одной сделке пишут пять изданий за два дня, и вторая
новость обычно приносит то, чего не было в первой, — сумму, продавца,
подтверждение закрытия. Сейчас **923 карточки из 1333 держатся на одном
источнике**, а сумма пуста у 486, продавец — у 694.

ЧТО ДОПИСЫВАЕТСЯ.
  * ССЫЛКА НА ИСТОЧНИК — главный и самый надежный вклад: ее не надо угадывать.
  * ПУСТОЕ поле: сумма, продавец, покупатель. Значение обязано стоять в тексте
    новости — правила те же, что в `draft.py`, ничего не «формулируется».
  * СТАТУС — единственное поле, которое ОБНОВЛЯЕТСЯ, и только вперед:
    «Обсуждается» → «Подписана» / «Согласование получено» → «Закрыта». Замер на 1333 выверенных карточках: правило ни
    разу не назвало закрытой сделку, которая в базе не закрыта (0 раз из 256),
    а все 6 расхождений статуса — в обратную сторону (карточка закрыта, а
    заголовок звучит как намерение). Поэтому вперед двигать можно, назад — нет.
    «Не состоялась» — терминальный статус: сорванная сделка не закрывается
    следующей новостью автоматически.
  * ЭТАП СДЕЛКИ (`events`) — новость о переговорах, подписании, согласовании,
    закрытии или срыве дополняет ту же карточку. Это позволяет показывать один
    маршрут сделки вместо нескольких карточек-новостей.

ЧЕГО НЕ ДЕЛАЕТСЯ И ПОЧЕМУ.
  * ЗАПОЛНЕННОЕ ПОЛЕ НЕ ПЕРЕПИСЫВАЕТСЯ. Замер на своих же заголовках: 933
    подтверждения против 114 расхождений — то есть каждое девятое выверенное
    значение правило заменило бы догадкой. Расхождение — не повод для правки,
    а повод показать его человеку: «новость называет другую сумму».
  * ПО СЛАБОМУ СОВПАДЕНИЮ НЕ ДОПИСЫВАЕТСЯ НИЧЕГО. У `match.py` четыре сигнала
    разной силы, и они измеримо разные: в корзине «общие слова заголовка» 33 из
    541 совпадений ведут на ЧУЖУЮ карточку (6,1%), а в корзине с названием в
    кавычках — 4 из 568 (0,7%), причем половина из этих четырех — настоящий
    дубль базы (две карточки про выход Volkswagen), а не ошибка правила.
    Дописать факт не в ту карточку хуже, чем не дописать вовсе, поэтому слабое
    совпадение сравнивается с карточкой по фактам в `card_news.py` (с 6 ноября
    2026): нового нет — снимается с причиной, новое есть — предложение
    владельцу в консоль, ворота ошиблись карточкой — обычный путь новой сделки,
    механика не решает — чтение агентом. `data/inbox/hold/<день>-enrich.json`
    теперь журнал этих исходов, а не очередь.
  * ПРЕДМЕТ СДЕЛКИ НЕ ДОПИСЫВАЕТСЯ. Его качество не измерено (в замере
    `draft.py --measure` столбца «предмет» нет), а неизмеренному правилу базу не
    доверяем.
  * СОЗНАТЕЛЬНО СНЯТОЕ ЗНАЧЕНИЕ НЕ ВОССТАНАВЛИВАЕТСЯ МОЛЧА. Пустое поле для
    этого шага не отличимо от «поле проверили и подтвердили пустым, потому
    что найденное число оказалось не о той сделке» — 18 сентября 2026 одна и
    та же статья вернулась в ленту на следующий день и дважды подряд тихо
    вернула уже снятое неверное значение. Одноразовый скрипт, СНИМАЮЩИЙ
    значение (а не просто заполняющий пустое поле впервые), обязан записать
    его в `deal['retracted'][field]` — тогда `is_retracted()` превращает
    повторную догадку в «расхождение» (человеку), а не в тихую правку.

СВЯЗЬ С ТЕЛЕГРАМОМ. Каждое обогащение — это еще и правка поста: список
изменений считает `publish/format_post.changes`, а решение «будить читателя или
нет» — `should_notify` (уведомляем, только когда факт ДОБАВИЛСЯ). Результат
кладется в `data/inbox/updates/<дата>.json` — это готовое задание для отправки,
когда появится токен бота (E6).

Запуск:
    python3 pipeline/ingest/enrich.py --measure   # замер правил на своей базе
    python3 pipeline/ingest/enrich.py            # сухой прогон по разбору за сегодня
    python3 pipeline/ingest/enrich.py --write    # дописать в базу
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'publish'))
sys.path.insert(0, os.path.dirname(HERE))

import draft                                        # noqa: E402
import format_post                                  # noqa: E402
import source_names as editions                     # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
SOURCES = os.path.join(HERE, 'sources.json')
TRIAGE = os.path.join(ROOT, 'data', 'inbox', 'triage')
HOLD = os.path.join(ROOT, 'data', 'inbox', 'hold')
UPDATES = os.path.join(ROOT, 'data', 'inbox', 'updates')

# Сильное совпадение — то, в котором название сделки совпало дословно (в
# кавычках) или совпал адрес источника. Слабое — только общие слова заголовка.
STRONG = ('тот же адрес источника', 'название в кавычках', 'названия в кавычках', 'названий в кавычках', 'совпали покупатель и предмет')

STATUS_RANK = {
    'Обсуждается': 10,
    'Подписана': 20,
    'Согласование получено': 30,
    'Закрыта': 40,
}

has = format_post.has

# Какой статус утверждает этап. Нужен, чтобы снятый статус не возвращался
# в карточку через этап того же смысла (см. `retracted` у is_retracted).
EVENT_STATUS = format_post.STAGE_STATUS


def is_strong(why):
    # Одно определение с match.py и воротами (31 октября 2026): прежняя проверка
    # «есть ли в причине слова „название в кавычках“» считала сильным и слабое
    # правило «общее название в кавычках и общие слова».
    import match as _matcher
    return _matcher.is_strong(why)


def norm(text):
    return re.sub(r'[«»"\'(),.\s]', '', str(text or '')).lower()


def agree(a, b):
    """Одно и то же значение, записанное по-разному, — не расхождение."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def is_retracted(deal, field, value):
    """Поле было пустым не потому, что его никогда не проверяли, а потому,
    что значение сознательно СНЯЛИ (число оказалось не о той сделке/величине,
    имя — предметом, а не стороной, и т.п.) — см. запись в PRODUCT_ROADMAP.md
    от 18.09.2026: `enrich.py` не отличает «поле никогда не заполняли» от
    «поле проверили и подтвердили пустым», и одна и та же статья, вернувшаяся
    в ленту на следующий день, восстанавливала уже снятую ошибку дважды за
    один прогон. Одноразовый скрипт, снимающий значение, обязан записать его
    сюда — тогда та же догадка уходит человеку («расхождение»), а не тихо
    возвращается в базу."""
    retracted = (deal.get('retracted') or {}).get(field) or []
    return any(agree(value, old) for old in retracted)


def exact_company_id(value, comps, match_keys=None):
    """Однозначное точное совпадение имени с профилем; эвристики запрещены."""
    key = norm(value)
    if not key:
        return None
    found = []
    for cid, row in (comps or {}).items():
        values = [row.get('name'), row.get('legal_name'), *((match_keys or {}).get(cid) or [])]
        if any(norm(x) == key for x in values if x):
            found.append(cid)
    return found[0] if len(found) == 1 else None


def other_subject(deal, asset_guess, comps, match_keys=None):
    """Имя в кавычках из предмета, разобранного по заголовку новости, которого
    в карточке нет нигде (предмет, профиль предмета и его ключи, заголовок,
    проза), — или None. Нет кавычек в разобранном предмете — нет и вывода."""
    text = str(asset_guess or '')
    # «офис недалеко от «Москва-Сити»» — ориентир, а не предмет (VVP Group, gde69fa27)
    names = [m.group(1) for m in re.finditer(r'[«"]([^»"]{2,80})[»"]', text)
             if not re.search(r'(?:недалеко\s+от|рядом\s+с|возле|около|напротив|в\s+районе|у)\s*$',
                              text[:m.start()], re.I)]
    if not names:
        return None
    tc = deal.get('target') or deal.get('asset_id')
    parts = [deal.get('title'), deal.get('asset'), deal.get('extra'), deal.get('buyer_name'), deal.get('seller')]
    for cid in (tc, deal.get('buyer'), deal.get('seller_id')):
        row = (comps or {}).get(cid) or {}
        parts += [row.get('name'), row.get('legal_short'), row.get('legal_name'), *((match_keys or {}).get(cid) or [])]
    for sec in ('eco', 'law'):
        parts += [v for v in (deal.get(sec) or {}).values() if isinstance(v, str)]
    blob = norm(' '.join(str(p) for p in parts if p))
    for name in names:
        key = norm(name)
        if len(key) >= 3 and key not in blob:
            return name
    return None


def evidence_prop(role, value, item, field):
    url = str(item.get('url') or '')
    if not value or not url.startswith('http'):
        return None
    return ('party_evidence', {
        'role': role, 'value': value, 'field': field,
        'method': 'explicit_news_title', 'url': url,
    }, 'добавить', 'роль подтверждена заголовком источника')


def informative_title_update(old, new):
    """Новый заголовок должен сохранять узнаваемость карточки.

    При смене стадии берем формулировку свежего источника, но не заменяем
    содержательный заголовок на безымянное «Сделка завершена». Достаточно
    общего названия в кавычках либо двух значимых слов.
    """
    old, new = str(old or '').strip(), str(new or '').strip()
    if len(new) < 18 or norm(old) == norm(new):
        return False
    q = lambda t: {m.group(1).lower() for m in re.finditer(r'«([^»]{2,60})»', t)}
    if q(old) & q(new):
        return True
    stop = {'сделка', 'сделки', 'компания', 'группа', 'покупка', 'продажа', 'акции', 'доля'}
    words = lambda t: {w[:7] for w in re.findall(r'[а-яёa-z]{5,}', t.lower()) if w not in stop}
    return len(words(old) & words(new)) >= 2


def source_names():
    try:
        reg = json.load(open(SOURCES, encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {s['id']: s.get('name') or s['id'] for s in reg.get('sources', [])}


def current_value(deal, field, comps):
    """Что в карточке стоит сейчас — с учетом того, что сторона может быть
    записана ссылкой на профиль, а не текстом. Без этого продавец, стоящий
    профилем, выглядел бы пустым полем, и обогащение его бы затерло."""
    if field == 'seller':
        ref = (comps.get(deal.get('seller_id')) or {}).get('name')
        return ref or (deal.get('seller') if has(deal.get('seller')) else None)
    if field == 'buyer_name':
        ref = (comps.get(deal.get('buyer')) or {}).get('name')
        return ref or (deal.get('buyer_name') if has(deal.get('buyer_name')) else None)
    if field == 'asset':
        ref = (comps.get(deal.get('target') or deal.get('asset_id')) or {}).get('name')
        return ref or (deal.get('asset') if has(deal.get('asset')) else None)
    return deal.get(field) if has(deal.get(field)) else None


STAGE_KIND = {'Обсуждается': 'negotiations', 'Подписана': 'signed',
              'Согласование получено': 'approval', 'Закрыта': 'closed',
              'Не состоялась': 'cancelled'}
STAGE_TITLE = {'negotiations': 'Переговоры', 'signed': 'Документы подписаны',
               'approval': 'Согласование получено', 'closed': 'Сделка завершена',
               'cancelled': 'Сделка не состоялась'}
ISO_DAY = re.compile(r'\d{4}-\d{2}-\d{2}')
# Порядок этапов. Подписание и согласование стоят на одной ступени: согласие
# ФАС бывает и до подписания, и после. Срыв в порядок не входит: сорванная
# сделка может вернуться к переговорам, и это новость.
STAGE_RANK = {'negotiations': 0, 'signed': 1, 'approval': 1, 'closed': 2}


def later_stage_reached(deal, existing_events, event):
    """Новость дает этап БОЛЕЕ РАННЕГО вида, чем тот, на котором карточка уже
    стоит, а датирована не раньше него — значит, это пересказ того же
    события, а не шаг назад.

    26 ноября 2026, ЛУКОЙЛ/консорциум Боэли (g707211ba, бэклог G45): карточка
    стояла «Подписана», «Коммерсантъ» на следующий день рассказал подробности
    того же соглашения словами «договорился о продаже» — и в ходе сделки
    после «Документы подписаны» появились «Переговоры». Старая новость с
    датой ДО текущего этапа сюда не попадает: она честно дополняет историю.

    Возвращает (True, этап-запись или None) либо (False, None). Запись — тот
    этап карточки, которому новость годится вторым источником; None — у
    карточки нет записей `events` (этап выведен из статуса), тогда ссылка
    остается только в `src`."""
    kind = STAGE_KIND.get(deal.get('status'))
    new_rank, cur_rank = STAGE_RANK.get(event.get('kind')), STAGE_RANK.get(kind)
    if new_rank is None or cur_rank is None or new_rank >= cur_rank:
        return False, None
    stages = [e for e in existing_events if str(e.get('kind') or '') == kind]
    stage = max(stages, key=lambda e: str(e.get('date') or '')) if stages else None
    day = str((stage or deal).get('date') or '')
    new_day = str(event.get('date') or '')
    if not ISO_DAY.fullmatch(day) or not ISO_DAY.fullmatch(new_day) or new_day < day:
        return False, None
    return True, stage


def prior_stage_event(deal, event):
    """Этап, на котором карточка стоит СЕЙЧАС, — записью в `events`, пока
    первое событие о новом этапе его не вытеснило.

    Карточка без `events` показывает в «Ходе сделки» один этап, выведенный из
    статуса и даты. Первое дописанное событие этот вывод отменяет, и прежний
    этап пропадал: у UniCredit после разрешения президента (5 октября 2026)
    исчезло подписание необязывающего term sheet 7 мая. Ничего не
    формулируется: вид — из статуса, заголовок этапа — тот же, что сайт
    показывал до сих пор, заголовок новости и источник — самой карточки.
    None — записывать нечего (этап тот же или даты не сравнить)."""
    kind = STAGE_KIND.get(deal.get('status'))
    day = str(deal.get('date') or '')
    if not kind or kind == event.get('kind') or not ISO_DAY.fullmatch(day):
        return None
    new_day = str(event.get('date') or '')
    if ISO_DAY.fullmatch(new_day) and new_day <= day:
        return None
    out = {'id': '%s-%s' % (kind, day), 'kind': kind, 'date': day, 'title': STAGE_TITLE[kind],
           'historicalTitle': str(deal.get('title') or ''), 'note': ''}
    src = [list(s[:2]) for s in deal.get('src') or [] if len(s) > 1 and str(s[1]).startswith('http')]
    if src:
        out['sources'] = src[:1]
    return out


_SUM_QUOTES = {}      # (id карточки, сумма) -> предложение источника, которое ее подтверждает


def checked_sum(text):
    """(сумма, предложение) — сумма сделки, которую подтверждает само предложение источника,
    или None. Вилка остается вилкой, оценка получает «(по оценке)»."""
    import review
    text = str(text or '')
    if draft.DEAL_SUM_UNDISCLOSED.search(text) and not review.ESTIMATE_WORDS.search(text):
        return None
    for sentence in re.split(r'(?<=[.!?])\s+', text):
        base = draft.guess_sum(sentence)
        if not base or draft.NOT_A_PRICE.search(sentence):
            continue
        m = re.match(r'^(\D*?)(\d[\d,]*)\s*(млн|млрд)(.*)$', base)
        cands = []
        if m:
            rng = re.search(r'(\d+(?:,\d+)?)\s*[–—-]\s*' + re.escape(m.group(2)) + r'(?![\d,])', sentence)
            if rng:
                cands.append('%s%s–%s %s%s' % (m.group(1), rng.group(1), m.group(2), m.group(3), m.group(4)))
        cands.append(base)
        for c in cands:
            for value in (c, c + ' (по оценке)'):
                if review.sum_is_supported(value, sentence) is None:
                    return value, sentence
    return None


def proposals(deal, item, names, comps, match_keys=None):
    """Что новость может дать карточке: список (поле, значение, вид, пояснение).

    Вид: «добавить» — поле пусто; «обновить» — статус вперед; «расхождение» —
    новость называет другое значение заполненного поля (в базу не идет).
    """
    text = ' '.join(x for x in (item.get('title'), item.get('summary')) if x)
    buyer, asset, seller, _ = draft.guess_parties(item.get('title'))
    other = other_subject(deal, asset, comps, match_keys)
    if other:
        # Новость о ДРУГОМ предмете того же покупателя — не источник этой
        # сделки (короткая проверка 9 ноября 2026, «Экспанта»/«Стаксель»,
        # ga09376f6: CNews о 15% «Ирактис Трекер» легла в src и в этап).
        return [('asset', asset, 'расхождение',
                 'новость называет другой предмет «%s» — похоже на другую сделку, источник не добавлен' % other)]
    out = []

    url = str(item.get('url') or '')
    # Источник уже известен, если он лежит в `src` ИЛИ в `discovery_src` —
    # туда `settle_sources()` переносит агрегаторы сразу после записи, и
    # без этой проверки `enrich.py` предлагал их заново каждый час
    # (`known_issues/intake.md`, Mergers.ru у Главпочтамта/Росатома).
    if url.startswith('http') and not editions.has_source(deal, url):
        # Имя издания — по домену ссылки, не по внутреннему id ленты
        # («Источник — то, что подтверждает факт, а не то, как о нем
        # узнали»): у агрегаторов вроде `tg:dealsma` реестр называет канал,
        # а ссылка ведет на настоящую статью («@dealsma» вместо «RB.ru»
        # для карточки Минфин/«Леста», 3 сентября 2026). `promote.to_card()`
        # и добавление источника события ниже уже резолвят так же — только
        # это добавление источника шло в обход.
        label = editions.edition_label(url) or names.get(item.get('source_id')) \
            or item.get('source_id') or 'источник'
        out.append(('src', [label, url], 'добавить', 'еще один источник'))

    # `guess_sum` берет первое число во ВСЕМ тексте без разбора по
    # предложениям — «Сумма сделки официально не раскрывается. 300–500 млн
    # руб. — оценка эксперта» отдавала 500 млн ₽ как будто это цена сделки
    # (23 октября 2026, g5e1a7c24 через tg:dealsma). `sum_from_text` ищет по
    # предложениям и отбраковывает то, где рядом с числом — NOT_A_PRICE
    # («не раскрывается», выручка, убыток и т.п.), как и сборка черновика.
    # СУММА ПИШЕТСЯ ТОЛЬКО ПРОВЕРЕННОЙ ПО ПРЕДЛОЖЕНИЮ ИСТОЧНИКА (владелец, 19 ноября 2026:
    # «когда ты что-то пишешь в карту, ты должен сам перепроверить, соответствует ли это
    # действительности»). «Туту»/«Ракета»: из «может вложить 500–600 млн руб.» в карточку ушло
    # «600 млн ₽» фактом, с цитатой другой статьи без числа. `checked_sum` находит предложение
    # с числом и подбирает запись (вилка, «(по оценке)»), которую подтверждает
    # `review.sum_is_supported` — та же проверка, что у правок чтения. Не подтверждается —
    # сумма не предлагается вовсе. «Не раскрыта» у карточки — не помеха: оценка специалиста
    # идет в сумму с пометкой (docs/card_money.md, «Что идет в сумму»).
    checked = checked_sum(text)
    if checked:
        sum_guess, sentence = checked
        _SUM_QUOTES[(str(deal.get('id')), sum_guess)] = sentence
        current = current_value(deal, 'sum', comps)
        if not current:
            if is_retracted(deal, 'sum', sum_guess):
                out.append(('sum', sum_guess, 'расхождение',
                            'это значение уже снимали как неверное — не восстанавливаем автоматически'))
            else:
                out.append(('sum', sum_guess, 'добавить', 'в карточке поле пусто'))
        elif not agree(sum_guess, current):
            out.append(('sum', sum_guess, 'расхождение', 'в карточке «%s»' % str(current)[:60]))

    # Стороны и предмет не теряются: при однозначном совпадении сохраняем ссылку
    # на профиль, иначе — дословное имя из заголовка. Заполненное поле не трогаем.
    role_specs = [
        ('buyer_name', 'buyer', buyer, 'buyer'),
        ('asset', 'target', asset, 'target'),
        ('seller', 'seller_id', seller, 'seller'),
    ]
    for text_field, ref_field, guess, role in role_specs:
        if not guess:
            continue
        current = current_value(deal, text_field, comps)
        if current:
            if not agree(guess, current):
                out.append((text_field, guess, 'расхождение', 'в карточке «%s»' % str(current)[:60]))
            continue
        if is_retracted(deal, text_field, guess):
            out.append((text_field, guess, 'расхождение',
                        'это значение уже снимали как неверное — не восстанавливаем автоматически'))
            continue
        cid = exact_company_id(guess, comps, match_keys)
        if cid and role == 'buyer' and cid == deal.get('target'):
            # Заголовок «X выкупил свои акции» у карточки, где X — предмет
            # (IPO GloraX `g6206d0f7`, исполнение оферты, 30 ноября 2026):
            # эмитент не покупатель собственного размещения.
            continue
        if cid:
            out.append((ref_field, cid, 'добавить', 'однозначно найден профиль компании'))
            ev = evidence_prop(role, guess, item, ref_field)
        else:
            out.append((text_field, guess, 'добавить', 'в карточке поле пусто'))
            ev = evidence_prop(role, guess, item, text_field)
        if ev:
            out.append(ev)

    status = draft.guess_status(text)
    current_status = deal.get('status')
    moved = False
    # Статус, который уже СНИМАЛИ как неверный (человек прочитал источник и
    # откатил преждевременное «Закрыта»/«Не состоялась»), не восстанавливаем
    # автоматически — та же логика, что уже есть для sum/buyer_name/asset/
    # seller выше. Нужен, потому что у enrich.py нет памяти уже разобранных
    # новостей: один и тот же кэшированный источник (или новый агрегатор,
    # пересказывающий тот же неподтвержденный слух) поднимает статус заново
    # на каждом прогоне, пока в ленте лежит хоть одна такая запись — см.
    # KNOWN_ISSUES.md, «Лента»/«Мария-Ра» (откачено четыре раза за сутки
    # 24 сентября 2026, прежде чем статус попал в `retracted`).
    status_retracted = bool(status) and is_retracted(deal, 'status', status)
    if current_status != 'Не состоялась' and status != 'Не состоялась':
        if STATUS_RANK.get(status, -1) > STATUS_RANK.get(current_status, -1):
            if status_retracted:
                # 24 сентября 2026 «Лента»/«Мария-Ра» трижды за утро получила
                # «Закрыта» по заголовку «„Лента“ купила…»: каждый час та же
                # статья возвращалась в ленту, а откат не оставлял памяти.
                # Снятый статус — повод прочитать, а не вернуть его молча.
                out.append(('status', status, 'расхождение',
                            'этот статус уже снимали как преждевременный — '
                            'переводить только после чтения источника'))
            else:
                out.append(('status', status, 'обновить', 'новость сообщает о новом этапе'))
                moved = True
    elif status == 'Не состоялась' and current_status != 'Закрыта' and current_status != 'Не состоялась':
        if status_retracted:
            out.append(('status', status, 'расхождение',
                        'этот статус уже снимали как преждевременный — '
                        'переводить только после чтения источника'))
        else:
            out.append(('status', status, 'обновить', 'новость сообщает, что сделка не состоялась'))
            moved = True
    # Заголовок карточки должен отражать последнюю подтвержденную стадию. Берем
    # только фактический заголовок источника и только если он все еще узнаваемо
    # говорит об этой сделке; ничего не переформулируем самостоятельно.
    if moved and informative_title_update(deal.get('title'), item.get('title')):
        # normalize_quotes() — иначе тот же баг четвертый раз: заголовок
        # источника набран прямыми кавычками, а `draft.build()` для НОВЫХ
        # карточек их уже красит в « », это же нужно и здесь, при смене
        # стадии на СУЩЕСТВУЮЩЕЙ карточке (найдено на g70c0a9ff, 3 сентября
        # 2026 — «НМГ купила контрольный пакет ИД "Комсомольская правда"»
        # ушло в базу с прямыми кавычками).
        out.append(('title', draft.normalize_quotes(str(item.get('title')).strip()),
                    'обновить', 'заголовок обновлен по источнику новой стадии'))

    event = draft.guess_event(item)
    if event:
        # `guess_event()` подписывает событие внутренним id ленты
        # (`item['source_name']` там никогда не заполнено — только
        # `source_id`, вида «web:kommersant.ru»), а не именем издания.
        # `promote.py`'s `to_card()` резолвит это для НОВЫХ карточек через
        # `edition_label()`, но обогащение уже существующих карточек шло в
        # обход этого шага — на экране появлялось «web:kommersant.ru»
        # вместо «Коммерсантъ» (тот же класс дефекта, что уже чинился для
        # `events[].source`, только для другого пути записи). Резолвим
        # здесь же, по URL источника, а не по internal-id.
        if event.get('source') and len(event['source']) > 1:
            event = dict(event, source=[editions.edition_label(event['source'][1]),
                                         event['source'][1]])
        existing_events = [e for e in (deal.get('events') or []) if isinstance(e, dict)]
        known_events = {(str(e.get('kind') or ''), str(e.get('date') or ''))
                        for e in existing_events}
        event_key = (str(event.get('kind') or ''), str(event.get('date') or ''))
        # Одна и та же ссылка на источник, найденная повторно (RSS отдает ее
        # заново из часа в час, пока новость не устарела в ленте — уже
        # записанный урок «память о сырье помнит прогон, а не новость»),
        # получает НОВЫЙ draft_id и, значит, дату СЕГОДНЯШНЕГО прогона, а не
        # дату самого события — (kind, date) тогда не совпадает с уже
        # внесенной (человеком или прошлым прогоном) записью с точной датой,
        # и без этой проверки одна и та же допокупка доли писалась в базу
        # заново каждый час («Магнит»/«Азбука вкуса», 3 сентября 2026, три
        # раза подряд). Сверяем еще и по (kind, адрес источника) — по ВСЕМ
        # источникам этапа (`sources`), а не только по первому (`source`):
        # агрегатор, подтверждающий уже известное закрытие на следующий день
        # своей ссылкой, прежде проходил дедуп по (kind, date) и по (kind,
        # url) мимо `source`, потому что его ссылка лежит во ВТОРОМ
        # источнике `sources` (добавленном предыдущим прогоном как
        # `event_source`), а не в первом, — и уходил не вторым источником
        # уже известного этапа, а отдельным новым этапом с датой публикации
        # агрегатора («Экспанта»/«Стаксель», `ga09376f6`, 20 октября 2026,
        # второй раз в тот же день). `format_post.milestone_sources` — тот
        # же список, что видит сайт и что сверяет `apply_props` для
        # `event_source`.
        known_event_urls = {(str(e.get('kind') or ''), url)
                             for e in existing_events
                             for _label, url in format_post.milestone_sources(e)}
        event_url = (event.get('source') or [None, None])[1] if event.get('source') else None
        event_url_key = (event_key[0], event_url) if event_url else None
        # Несколько публикаций об одном этапе в один день не создают дубли.
        # Этапы одного вида в разные даты допустимы, например два согласования,
        # но ЗАКРЫТИЕ И СРЫВ У СДЕЛКИ ОДНО: агрегатор, пересказавший закрытие
        # через два дня, дает событие с датой своей публикации — 29 октября
        # 2026 «Агропромкредит» (`g1f8414a3`) получил второе «Сделка
        # завершена» от Mergers.ru поверх закрытия 27 октября, сайт показал
        # два одинаковых этапа, а веха о закрытии повторила первый пост.
        # Такая новость — еще один источник уже известного этапа.
        # Карточка без единой записи `events` (собрана сразу в конечном
        # статусе, без истории переходов) выглядит для проверки выше
        # «первой», даже когда она целиком уже представляет этот самый
        # этап: «Концентрация»/«Шереметьево»/дом Спиридонова, 6 ноября
        # 2026 — три ложных «новых этапа» в одном прогоне (known_issues/
        # intake.md). Вторая защита: если своих `events` еще нет, но
        # (вид, дата) совпадают с ТЕКУЩИМ статусом+датой карточки, или
        # ссылка уже стоит в ее `src`/`discovery_src`, — это не первое
        # открытие этапа, а повторное чтение уже известного.
        own_stage_key = (STAGE_KIND.get(deal.get('status')) or '', str(deal.get('date') or ''))
        already_known_stage = not existing_events and (
            event_key == own_stage_key or (event_url and editions.has_source(deal, event_url)))
        terminal_twin = None
        if event_key[0] in ('closed', 'cancelled'):
            terminal_twin = next((e for e in existing_events
                                  if str(e.get('kind') or '') == event_key[0]), None)
        stepped_back, reached = later_stage_reached(deal, existing_events, event)
        # Переговоры — состояние, а не событие: карточка, которая их уже
        # прошла и держит запись «Переговоры», второй такой записи от вчерашней
        # статьи не получает («Черкизово»/«Останкино», `gb8e42aa0`, 11 декабря
        # 2026: после закрытия в ходе сделки встали «Переговоры» 9-го и 10-го).
        # Статья — еще один источник уже записанных переговоров.
        # То же у карточки, которая в переговорах еще стоит: пересказ
        # вчерашней новости другим изданием давал вторые «Переговоры» днем
        # позже (Finn Flare, `g11d3ff3a`, 14 декабря 2026: «Ведомости» 10-го
        # и New Retail 11-го об одном и том же заявлении владелицы).
        past_talks = None
        if event_key[0] == 'negotiations':
            talks = [e for e in existing_events if str(e.get('kind') or '') == 'negotiations']
            past_talks = max(talks, key=lambda e: str(e.get('date') or '')) if talks else None
        # Размещение закрывается в день размещения: карточка IPO уже стоит в
        # конечном статусе, и новость годом позже не «закрывает» ее второй
        # раз. IPO GloraX (`g6206d0f7`, 30 ноября 2026): исполнение оферты,
        # обещанной на размещении, предлагалось этапом «Сделка завершена» с
        # датой статьи (known_issues/intake.md). Только для IPO: закрытой
        # карточке M&A без `events` первая новость о закрытии этап дает.
        already_terminal = (terminal_twin is None and event_key[0] in ('closed', 'cancelled')
                            and (deal.get('kind') == 'ipo' or deal.get('type') == 'IPO')
                            and deal.get('status') == EVENT_STATUS.get(event_key[0]))
        if already_known_stage or already_terminal:
            pass
        elif stepped_back:
            if reached is not None and event_url and event_url not in {
                    u for _l, u in format_post.milestone_sources(reached)}:
                out.append(('event_source', {'kind': str(reached.get('kind') or ''),
                                             'date': str(reached.get('date') or ''),
                                             'source': list(event['source'][:2])},
                            'добавить', 'еще один источник этапа (карточка уже прошла этот вид этапа)'))
        elif past_talks is not None:
            if event_url and event_url not in {u for _l, u in format_post.milestone_sources(past_talks)}:
                out.append(('event_source', {'kind': 'negotiations', 'date': str(past_talks.get('date') or ''),
                                             'source': list(event['source'][:2])},
                            'добавить', 'еще один источник этапа (переговоры у карточки уже записаны)'))
        elif terminal_twin is not None:
            if event_url and event_url not in {u for _l, u in format_post.milestone_sources(terminal_twin)}:
                out.append(('event_source', {'kind': event_key[0], 'date': str(terminal_twin.get('date') or ''),
                                             'source': list(event['source'][:2])},
                            'добавить', 'еще один источник этапа (закрытие у сделки одно)'))
        elif event_key not in known_events and event_url_key not in known_event_urls:
            if EVENT_STATUS.get(event.get('kind')) and is_retracted(
                    deal, 'status', EVENT_STATUS[event['kind']]):
                out.append(('event', event, 'расхождение',
                            'этап «%s» уже снимали как преждевременный' % event.get('kind')))
            else:
                out.append(('event', event, 'добавить', 'новый подтвержденный этап сделки'))
                prior = None if existing_events else prior_stage_event(deal, event)
                if prior:
                    out.append(('event', prior, 'добавить',
                                'прежний этап карточки — чтобы не пропал из хода сделки'))
        elif event_url and event_key in known_events:
            # ТА ЖЕ СТАДИЯ — ВТОРАЯ ПУБЛИКАЦИЯ (7 октября 2026, Росатом/«Дело»):
            # закрытие первым дал ПРАЙМ, цену подтвердил «Коммерсантъ», а
            # ссылка легла только в `src` карточки — у этапа остался один
            # ПРАЙМ, и пост этапа вышел с ним одним. Источник подтверждения
            # дописывается и к самому этапу (`sources`, как читает сайт).
            stage = next(e for e in existing_events
                         if (str(e.get('kind') or ''), str(e.get('date') or '')) == event_key)
            if event_url not in {u for _l, u in format_post.milestone_sources(stage)}:
                out.append(('event_source', {'kind': event_key[0], 'date': event_key[1],
                                             'source': list(event['source'][:2])},
                            'добавить', 'еще один источник этапа'))
    return out


def apply_props(deal, props, source=None):
    """Применить к карточке то, что разрешено: «добавить» и «обновить».

    `source` = (цитата, адрес, кто): правка факта записывается в `fact_log`
    карточки — без нее `fact_edit_guard` отказывает записи (11 ноября 2026)."""
    if source:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import fact_edit_guard
        for field, value, kind, _why in props:
            if kind != 'расхождение' and field in fact_edit_guard.FACT_FIELDS:
                quote = _SUM_QUOTES.get((str(deal.get('id')), value)) if field == 'sum' else None
                fact_edit_guard.log(deal, field, value, quote or source[0], source[1], source[2])
    for field, value, kind, _why in props:
        if kind == 'расхождение':
            continue
        if field == 'src':
            deal.setdefault('src', []).append(value)
            editions.settle_sources(deal)
        elif field == 'event_source':
            for e in deal.get('events') or []:
                if isinstance(e, dict) and (str(e.get('kind') or ''), str(e.get('date') or '')) \
                        == (value['kind'], value['date']):
                    have = [list(x) for x in format_post.milestone_sources(e)]
                    if value['source'][1] not in {u for _l, u in have}:
                        e['sources'] = have + [value['source']]
                    break
        elif field == 'event':
            deal.setdefault('events', []).append(value)
            deal['events'].sort(key=lambda e: (str(e.get('date') or ''), str(e.get('kind') or '')))
        elif field == 'party_evidence':
            role = value.get('role')
            row = {k: v for k, v in value.items() if k != 'role'}
            bucket = deal.setdefault('party_evidence', {}).setdefault(role, [])
            if not any(x.get('url') == row.get('url') and x.get('value') == row.get('value') for x in bucket):
                bucket.append(row)
        else:
            deal[field] = value
            if field == 'seller':
                deal['seller_src'] = 'text'
            if field == 'sum':
                # «Обзор» (deal['sum']) и «Экономист» (eco.sum) — одна и та
                # же цена в двух лензах (CLAUDE.md), но заполняются разными
                # полями словаря. Без этой строки `apply_props` дописывал
                # только «Обзор»: карточка «Лента»/«Мария-Ра» получила
                # `sum` = «60 млрд ₽», а `eco.sum` осталась «—»
                # (test_audit_queue.py: test_the_sum_on_the_overview_is_the_sum_in_the_economist,
                # 28 сентября 2026).
                deal.setdefault('eco', {})['sum'] = value
    return deal


# --- замер на своей базе ---------------------------------------------------
def measure():
    """Три числа, ради которых правила и написаны такими осторожными."""
    data = json.load(open(DATA, encoding='utf-8'))
    deals, comps = data['deals'], data['companies']

    fill = {'сумма': 0, 'продавец': 0, 'покупатель': 0}
    same = {'сумма': 0, 'продавец': 0, 'покупатель': 0}
    clash = {'сумма': 0, 'продавец': 0, 'покупатель': 0}
    forward = wrong_forward = 0
    for deal in deals:
        title = str(deal.get('title') or '')
        buyer, _asset, seller, _hint = draft.guess_parties(title)
        truth = {
            'сумма': deal.get('sum') if has(deal.get('sum')) else None,
            'продавец': (comps.get(deal.get('seller_id')) or {}).get('name')
                        or (deal.get('seller') if has(deal.get('seller')) else None),
            'покупатель': (comps.get(deal.get('buyer')) or {}).get('name')
                          or (deal.get('buyer_name') if has(deal.get('buyer_name')) else None),
        }
        for key, guess in (('сумма', draft.guess_sum(title)), ('продавец', seller),
                           ('покупатель', buyer)):
            if not guess:
                continue
            if not truth[key]:
                fill[key] += 1
            elif agree(guess, truth[key]):
                same[key] += 1
            else:
                clash[key] += 1
        if deal.get('status') != 'Закрыта':
            forward += 1
            if draft.guess_status(title) == 'Закрыта':
                wrong_forward += 1

    print('Правила обогащения на 1333 выверенных карточках (новость = свой же заголовок):\n')
    print('%-12s %10s %13s %13s' % ('поле', 'дописал', 'подтвердил', 'разошелся'))
    for key in fill:
        print('%-12s %10d %13d %13d' % (key, fill[key], same[key], clash[key]))
    print('\nРасхождений всего: %d при %d подтверждениях. Именно поэтому заполненное'
          % (sum(clash.values()), sum(same.values())))
    print('поле не переписывается: правило заменило бы догадкой каждое %d-е значение.'
          % round((sum(clash.values()) + sum(same.values())) / max(sum(clash.values()), 1)))
    print('\nСтатус: правило назвало закрытой незакрытую сделку %d раз из %d.'
          % (wrong_forward, forward))
    print('Это и есть цена движения статуса вперед. Обратное движение запрещено:')
    print('все расхождения статуса в базе — вида «карточка закрыта, заголовок звучит')
    print('как намерение», и, двигая статус назад, мы бы их «чинили» в неверную сторону.')
    print('Сам переход этот замер показать не может: статус карточки выведен из ее же')
    print('заголовка, а вперед его двигает НОВЫЙ заголовок — это видно на фикстуре.')

    single = sum(1 for d in deals
                 if len([s for s in (d.get('src') or []) if len(s) > 1]) <= 1)
    print('\nГлавный вклад — ссылка на источник: у %d карточек из %d он ровно один.'
          % (single, len(deals)))


# --- прогон по разбору за день ---------------------------------------------
def main(argv):
    if '--measure' in argv:
        measure()
        return
    write = '--write' in argv
    data = json.load(open(DATA, encoding='utf-8'))
    by_id = {d['id']: d for d in data['deals']}
    names = source_names()

    day = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    path = os.path.join(TRIAGE, day + '.json')
    if not os.path.exists(path):
        print('Нет разбора за %s — сначала fetch.py и triage.py' % day)
        return
    items = [x for x in json.load(open(path, encoding='utf-8'))['items']
             if str(x.get('verdict') or '').startswith('enrich:')]
    if not items:
        print('Новостей о сделках из базы за %s нет.' % day)
        return

    # НОВОСТЬ, КОТОРУЮ ЭТОТ ШАГ САМ НЕ ДОПИСАЛ, — НЕ В ЯЩИК (6 ноября 2026).
    # Раньше слабое совпадение, пропавшая карточка и расхождение ложились в
    # hold/*-enrich.json, который никто не читал (юрист NSP у Selectel/M1Cloud
    # семь недель, сделка DDX/Vesper целиком). Теперь каждая получает исход в
    # card_news.py: снята с причиной, предложение владельцу, чтение агентом или
    # обычный путь новой сделки. И у дописанной новости проверяется то, чего
    # этот шаг не пишет сам: консультанты и доля — они идут предложением.
    import card_news
    import promote as _promote
    pending_cards = _promote.load_pending().get('cards') or []
    firms = card_news.firm_dictionary(data)
    applied, held, nothing, updates, news_entries = [], [], 0, [], []
    for item in items:
        deal_id = card_news.resolve_id(item['verdict'].split(':', 1)[1], data)
        deal = by_id.get(deal_id)
        if deal is None or not card_news.strong_now(item.get('why'), deal, item):
            entry = card_news.sort_news(item, deal_id, item.get('why'), data, pending_cards, 'enrich', firms=firms)
            news_entries.append(entry)
            held.append((item, entry))
            continue
        props = proposals(deal, item, names, data['companies'], data.get('match_keys'))
        good = [p for p in props if p[2] != 'расхождение']
        after = apply_props(json.loads(json.dumps(deal)), good) if good else json.loads(json.dumps(deal))
        # Сверка — с карточкой ПОСЛЕ автоматической дописки, но адрес этой
        # новости, если его дописали только что, не считается известным: иначе
        # сверка решила бы «карточку собирали по этому тексту» и не увидела бы
        # консультанта.
        probe = json.loads(json.dumps(after))
        if any(p[0] == 'src' for p in good):
            probe['src'] = [s for s in probe.get('src') or [] if not (len(s) > 1 and s[1] == item.get('url'))]
        entry = card_news.sort_news(item, deal_id, item.get('why'), data, pending_cards, 'enrich',
                                    card=probe, firms=firms)
        if entry['outcome'] != 'same':
            news_entries.append(entry)
            held.append((item, entry))
        if not good:
            nothing += 1
            continue
        before = json.loads(json.dumps(deal))
        change_list = format_post.changes(before, after)
        applied.append((item, deal_id, good, change_list))
        if write:
            apply_props(deal, good, (str(item.get('text') or item.get('summary') or item.get('title') or '')[:600],
                                     item.get('url'), 'enrich'))
        updates.append({'deal_id': deal_id, 'news': item.get('url'),
                        'changes': change_list,
                        'notify': format_post.should_notify(change_list),
                        'fields': [p[0] for p in good]})

    print('Новостей о сделках из базы: %d | дописать: %d | на разбор: %d | нечего добавить: %d'
          % (len(items), len(applied), len(held), nothing))
    for item, deal_id, good, change_list in applied:
        print('  ДОПИСАТЬ     %s -> %s' % (str(item.get('title'))[:60], deal_id))
        for field, value, _kind, why in good:
            shown = value[0] + ' — ' + value[1] if field == 'src' else str(value)
            print('               %-11s %s (%s)' % (field, str(shown)[:60], why))
        if change_list:
            print('               пост: %s | уведомлять: %s'
                  % (', '.join(change_list), 'да' if format_post.should_notify(change_list) else 'нет'))
    word = {'same': 'СНЯТА', 'offer': 'ПРЕДЛОЖЕНИЕ', 'read': 'ЧИТАТЬ', 'new_deal': 'НОВАЯ СДЕЛКА'}
    for item, entry in held:
        print('  %-12s %s -> %s' % (word.get(entry['outcome'], entry['outcome']),
                                     str(item.get('title'))[:60], entry['deal_id']))
        print('               %s' % entry.get('reason'))
        for f in entry.get('facts') or []:
            if f['field'] != 'src':
                print('               + %s' % f['label'])

    if held:
        # Тот же файл, но у каждой записи — исход и причина (что с ней стало,
        # видно без чтения кода): hold-файл больше не очередь, а журнал.
        os.makedirs(HOLD, exist_ok=True)
        out = os.path.join(HOLD, day + '-enrich.json')
        json.dump({'made': day, 'items': [
            {'news': i.get('url'), 'title': i.get('title'), 'verdict': i.get('verdict'),
             'why': i.get('why'), 'id': e['id'], 'deal_id': e['deal_id'], 'outcome': e['outcome'],
             'reasons': [e.get('reason')] + list(e.get('clashes') or [])}
            for i, e in held]}, open(out, 'w', encoding='utf-8'),
            indent=1, ensure_ascii=False)
        print('  (разбор записан: %s; предложения и чтение — card_news.py)' % os.path.relpath(out, ROOT))

    if write and news_entries:
        card_news.save_entries(news_entries)
        print('  Исходы записаны в moderation_state.json: %d.' % len(news_entries))

    if not write:
        print('\nСухой прогон. Запись — с ключом --write.')
        return
    if not applied:
        print('\nЗаписывать нечего.')
        # Уверенные новости о тех же сделках (card_news `apply`) — в карточку
        # сразу, после записи этого шага: apply_ready перечитывает базу сам.
        card_news.apply_ready(data_path=DATA)
        return
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    card_news.apply_ready(data_path=DATA)
    os.makedirs(UPDATES, exist_ok=True)
    json.dump({'made': day, 'updates': updates},
              open(os.path.join(UPDATES, day + '.json'), 'w', encoding='utf-8'),
              indent=1, ensure_ascii=False)
    # Подписка на конкретную сделку теперь работает не только внутри JSON-
    # задания для будущего Telegram-поста. После успешной записи создаем
    # уведомления в аккаунте и, если настроены каналы, отправляем их по почте
    # и в Telegram. Сбой внешней доставки не должен откатывать базу сделок.
    try:
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from db.session import SessionLocal
        from notification_service import notify_deal_watchers
        base_url = os.environ.get('APP_BASE_URL', 'https://projectcompass.ru').rstrip('/')
        sent, worth = 0, 0
        with SessionLocal() as db:
            for update in updates:
                if not update.get('notify'):
                    continue
                worth += 1
                deal = by_id.get(update['deal_id']) or {}
                sent += notify_deal_watchers(
                    db,
                    update['deal_id'],
                    'Обновлена сделка: %s' % (deal.get('title') or update['deal_id']),
                    ', '.join(update.get('changes') or []) or 'В карточке появились новые подтвержденные сведения.',
                    '%s/#/deal/%s' % (base_url, update['deal_id']),
                )
        # Ноль уведомлений на непустой список новостей значит одно из двух:
        # на эти сделки никто не подписан ЛИБО мы смотрели не в ту базу.
        # Второе — обычное состояние одноразового контейнера рутины, и
        # молчаливый ноль там неотличим от честного «подписчиков нет».
        print('Уведомлений наблюдателям: %d (карточек с новым фактом: %d)' % (sent, worth))
        if worth and not sent and not (os.environ.get('DATABASE_URL') or '').strip():
            print('ВНИМАНИЕ: DATABASE_URL не задан — работали с локальным файлом '
                  'kompas.db, а не с базой сайта. Ноль здесь не доказывает, что '
                  'подписчиков нет. Для прогона в одноразовом контейнере это '
                  'ожидаемо — чинить здесь нечего.')
    except Exception as exc:
        print('Предупреждение: уведомления не отправлены: %s' % exc)
    print('\nДополнено карточек: %d. Задание на правку постов: data/inbox/updates/%s.json'
          % (len(applied), day))


if __name__ == '__main__':
    main(sys.argv[1:])
