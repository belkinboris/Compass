# -*- coding: utf-8 -*-
"""Месячная сводка рынка для канала: что произошло за месяц по данным «Компаса».

ЗАЧЕМ. Просьба владельца 2 сентября 2026: «ежемесячную сводку в тг канале
добавить, интересная аналитика должна выходить, чтобы люди пересылали друг
другу». Канал до этого умел только одно — пост про одну сделку; человеку,
который следит за рынком целиком, он не давал ни одной цифры.

ЧТО СЧИТАЕМ И ЧЕГО НЕ СЧИТАЕМ. Только то, что уже лежит в карточках: число
сделок месяца, сколько из них с названной ценой, сумма этих цен, отрасли,
крупнейшие сделки, самые активные покупатели. Ничего не досчитываем и не
экстраполируем: сводка честно говорит, что это сделки, о которых написали
открытые источники, а не весь рынок.

ЧЕГО В ТЕКСТЕ НЕТ И ПОЧЕМУ. Сравнения с прошлым месяцем и числа сделок с
названной ценой — владелец 2 сентября 2026 попросил убрать: «зачем это
читателю?». Оговорка о неполноте — одной фразой, без объяснений про «свежий
месяц еще подрастет». Темы месяца («Особенности месяца») показываются,
только когда хотя бы у двух тем набралось по две сделки (см. `stats()`):
раздел, пустой у каждого второго месяца, хуже отсутствующего.

Цены и допуск — из слоя фактов карточки (`facts.admitted`, `facts.price`),
то есть ровно те, что на «Аналитике»; своего разбора строки `sum` здесь нет
(1 ноября 2026, см. `admitted_price`).

Запуск:
    python3 pipeline/publish/monthly_digest.py               # сводка за прошлый месяц
    python3 pipeline/publish/monthly_digest.py --month 2026-08
"""
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import format_post  # noqa: E402  (esc, SITE)


def plural(n, one, few, many):
    """1 сделка / 2 сделки / 5 сделок. Своя копия, а не импорт из
    `ops_status.py`: тот модуль — про отчет рутины в консоль, а не про
    публикацию, и тянуть его сюда значило бы связать канал с внутренней
    механикой отчетов."""
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


assert (plural(1, 'сделка', 'сделки', 'сделок'), plural(3, 'сделка', 'сделки', 'сделок'),
        plural(11, 'сделка', 'сделки', 'сделок')) == ('сделка', 'сделки', 'сделок')

SITE = format_post.SITE
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')

# Месяц в предложном падеже — «Рынок M&A в августе».
MONTHS_IN = ('январе', 'феврале', 'марте', 'апреле', 'мае', 'июне',
             'июле', 'августе', 'сентябре', 'октябре', 'ноябре', 'декабре')
MONTHS_NOM = ('январь', 'февраль', 'март', 'апрель', 'май', 'июнь',
              'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь')
# Родительный — заголовок «Сделки ноября 2026» (владелец, 2 декабря 2026, образец
# его правки октябрьской сводки).
MONTHS_GEN = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
              'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')

TOP_DEALS = 3   # владелец, 2 ноября 2026: в его тексте сводки — три
TOP_INDUSTRIES = 3
TOP_THEMES = 3
# Тема попадает в сводку, только если ею помечено больше одной сделки: строка
# «продажа с торгов — 1» не наблюдение, а случайность. И весь раздел
# показывается, только когда таких тем хотя бы две, — одна тема с двумя
# сделками не «особенности месяца», а одна сделка с ярлыком.
MIN_THEME_DEALS = 2
MIN_THEMES_TO_SHOW = 2
# Сводка выходит, только если месяц не пустой: пост «за месяц 2 сделки» не
# аналитика, а признак того, что приток стоял.
MIN_DEALS = 8

def admitted_price(deal, metric='purchase_sums'):
    """Цена сделки в млрд ₽ — если сделка допущена к показателю «Аналитики»,
    иначе None. Одно правило с сайтом (аудит одинаковых понятий, 1 ноября
    2026): допуск `facts.admitted` и рублевая цена `facts.price.value_rub`
    уже посчитаны `facts_derive.py` и лежат в карточке. До этого сводка
    разбирала строку `sum` сама и складывала то, чего на сайте нет: раунды и
    допэмиссии, непрочитанные цены, середину диапазона без слова «оценка»,
    обсуждаемые оферты в «крупнейших» — и теряла валютные сделки.

    `metric`: 'purchase_sums' — сумма месяца, 'top_purchases' — крупнейшие
    (там еще нет «Обсуждается»)."""
    f = deal.get('facts') or {}
    if not (f.get('admitted') or {}).get(metric):
        return None
    rub = (f.get('price') or {}).get('value_rub')
    return rub / 1e9 if rub else None


def fmt_b(v):
    """«89,7 млрд ₽» / «1,4 трлн ₽» — так же, как подписаны столбцы на «Аналитике»."""
    if v >= 1000:
        s = ('%.1f' % (v / 1000)).rstrip('0').rstrip('.')
        return '%s трлн ₽' % s.replace('.', ',')
    if v >= 10:
        return '%d млрд ₽' % round(v)
    s = ('%.1f' % v).rstrip('0').rstrip('.')
    return '%s млрд ₽' % s.replace('.', ',')


def month_key(year, month):
    return '%04d-%02d' % (year, month)


def previous_month(today=None):
    today = today or date.today()
    return (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)


def month_deals(deals, year, month):
    key = month_key(year, month)
    return [d for d in deals if str(d.get('date') or '').startswith(key)]


def stats(base, year, month):
    """Все, что сводка рассказывает, — одной чистой функцией, чтобы цифры
    можно было проверить без Telegram и без сети."""
    deals = base.get('deals', [])
    companies = base.get('companies', {})
    # Только закрытые сделки (владелец, 2 ноября 2026, сводка за октябрь:
    # «вместо 115 укажи цифру именно закрытых сделок; в каких отраслях больше
    # всего — тоже только закрытых»). Все сделки месяца — `all_total`.
    all_cur = month_deals(deals, year, month)
    cur = [d for d in all_cur if str(d.get('status') or '') == 'Закрыта']
    priced = [(admitted_price(d), d) for d in cur]
    priced = [(v, d) for v, d in priced if v]
    tops = [(admitted_price(d, 'top_purchases'), d) for d in cur]
    tops = sorted(((v, d) for v, d in tops if v), key=lambda t: -t[0])[:TOP_DEALS]
    # Выбор владельца (2 декабря 2026, сводка за ноябрь): ни одна сделка месяца не
    # прошла строгий допуск к «крупнейшим», и сводка молча не вышла. Владелец сам
    # назвал сделки для «Самых дорогих» — они записаны в состоянии сводки
    # (`telegram_digests[месяц].owner_top`), а допуск «Аналитики» не тронут.
    own = (base.get('telegram_digests') or {}).get(month_key(year, month)) or {}
    chosen = own.get('owner_top')
    if chosen:
        # Из всей базы, не только из сделок месяца: у «Циана» (ноябрь 2026) в
        # карточке год без месяца, а владелец назвал сделку месяца он.
        by_id = {d.get('id'): d for d in deals}
        tops = [((((by_id[i].get('facts') or {}).get('price') or {}).get('value_rub') or 0) / 1e9, by_id[i])
                for i in chosen if i in by_id]
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    before = month_deals(deals, prev_year, prev_month)

    industries = {}
    for d in cur:
        for ind in (d.get('industries') or [d.get('ind')]):
            if ind and ind != 'Не определена':
                industries[ind] = industries.get(ind, 0) + 1

    buyers = {}
    for d in cur:
        bid = d.get('buyer')
        if bid and companies.get(bid):
            buyers[bid] = buyers.get(bid, 0) + 1

    themes = {}
    for d in all_cur:
        for t in (d.get('themes') or []):
            themes[t] = themes.get(t, 0) + 1
    # Тема с названием отрасли («Недвижимость») в «Особенностях месяца» не
    # показывается: у отрасли свой счет («Где сделок больше всего: Недвижимость —
    # 44»), а тег-тема стоит лишь у части этих сделок (13 из 44), и читатель видел
    # одно слово с двумя числами (владелец, 2 ноября 2026, сводка за октябрь).
    industry_names = {i for d in deals for i in (d.get('industries') or [d.get('ind')]) if i}
    themes = [(t, n) for t, n in sorted(themes.items(), key=lambda kv: (-kv[1], kv[0]))
              if n >= MIN_THEME_DEALS and t not in industry_names][:TOP_THEMES]

    closed = len(cur)
    talks = sum(1 for d in all_cur if str(d.get('status') or '') in ('Обсуждается', 'Подписана'))
    return {
        'year': year, 'month': month, 'key': month_key(year, month),
        'total': len(cur), 'all_total': len(all_cur),
        'prev_total': len(before), 'prev_key': month_key(prev_year, prev_month),
        'priced': len(priced),
        'priced_sum': sum(v for v, _ in priced),
        'top': [d for _, d in tops],
        'top_sums': [v for v, _ in tops],
        'industries': sorted(industries.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_INDUSTRIES],
        'serial_buyers': sorted(((companies[b]['name'], n) for b, n in buyers.items() if n >= 2),
                                key=lambda kv: -kv[1])[:3],
        'themes': themes if len(themes) >= MIN_THEMES_TO_SHOW else [],
        'closed': closed, 'talks': talks,
        # Заголовок раздела и суммы — тоже выбор владельца (2 декабря 2026, ноябрь:
        # «не самые дорогие, а самые знаковые, без суммы»).
        'top_heading': own.get('owner_top_heading') or 'Самые дорогие сделки (с раскрытой суммой)',
        'top_sums': own.get('owner_top_sums', True),
    }


def enough(st):
    """Стоит ли вообще выпускать сводку за этот месяц.

    Мало сделок — не единственная причина промолчать: `render()` пишет
    «Самые дорогие сделки месяца» и ссылки на них ТОЛЬКО когда `top` не
    пуст, а без единой ссылки на сделку `check_post.check_digest()` верно
    бракует пост («в сводке нет ни одной сделки»). У свежего месяца, где
    сумму еще не назвали ни у одной сделки (все «Обсуждается»/сумма не
    раскрыта), `total` может перевалить порог раньше, чем появится первая
    закрытая сделка с ценой, — сводка ждет, пока будет что показать.
    """
    return st['total'] >= MIN_DEALS and bool(st['top'])


def _lower_first(name):
    """«Недвижимость» → «недвижимость», аббревиатуры (ГМК, ИТ) — как есть."""
    w = name.split(' ')[0]
    return name if (len(w) > 1 and w[1:2].isupper()) else name[:1].lower() + name[1:]


def render(base, year, month):
    """Текст поста. Пусто, если месяц слишком пустой для сводки."""
    st = stats(base, year, month)
    if not enough(st):
        return ''
    esc = format_post.esc
    mon_nom = MONTHS_NOM[month - 1]
    n = st['total']
    # Заголовок — по правке владельца (2 декабря 2026): «📊 Сделки октября 2026».
    lines = ['📊 <b>Сделки %s %d</b>' % (MONTHS_GEN[month - 1], year), '']

    # Владелец о первой живой сводке (2 сентября 2026): сравнение с прошлым
    # месяцем и «цену назвали в 9 из них — вместе 80 млрд» читателю не нужны
    # («зачем это читателю?»). Первая строка называет только то, о чем пост.
    # Сумма месяца не пропала: она стоит у каждой сделки в разделе «Самые
    # дорогие», где у цифры есть адрес. prev_total/priced в stats() остаются
    # для аналитики и тестов, в текст не идут.
    # Образец — текст владельца 2 ноября 2026 (сводка за октябрь): число
    # закрытых сделок, «самые дорогие» по раскрытой сумме — пункты через пустую
    # строку, отрасли со строчной буквы; без «Особенностей месяца», без строки
    # «Из N сделок…» и без оговорки о публичных данных — владелец их снял.
    lines.append('За %s мы рассказали о %d %s.'
                 % (mon_nom, n, plural(n, 'закрытой сделке', 'закрытых сделках', 'закрытых сделках')))
    lines.append('')

    if st['top']:
        lines.append('<b>%s</b>' % esc(st['top_heading']))
        lines.append('')
        for i, d in enumerate(st['top'], 1):
            # Сумма стоит после тире — «за 1,2 млрд ₽» в конце заголовка ее повторял бы
            # («…за 1,2 млрд ₽ — 1,2 млрд ₽», сводка за ноябрь 2026).
            title = re.sub(r'\s+за\s+[\d\s,.]+\s*(?:тыс\.|млн|млрд|трлн)?\s*(?:₽|руб\w*)$', '',
                           d.get('title') or '')
            if st['top_sums']:
                lines.append('%d. <a href="%s/#/deal/%s">%s</a> — %s'
                             % (i, SITE, d['id'], esc(title), esc(d.get('sum') or '')))
            else:
                lines.append('%d. <a href="%s/#/deal/%s">%s</a>' % (i, SITE, d['id'], esc(d.get('title') or '')))
            lines.append('')

    if st['industries']:
        parts = ['%s — %d' % (_lower_first(name), cnt) for name, cnt in st['industries']]
        lines.append('<b>В каких отраслях больше всего сделок:</b> %s.' % esc(', '.join(parts)))
        lines.append('')

    # «#итогимесяца» партнер (7 сентября 2026) предложила заменить на
    # «#статистика»: по этому слову сводку ищут, а «итоги месяца» — наш
    # внутренний ярлык рубрики.
    lines.append('#статистика #MA')
    return '\n'.join(lines)


def render_buttons(year, month):
    return {'inline_keyboard': [
        [{'text': 'Сделки в Компасе', 'url': '%s/#/deals?year=%d' % (SITE, year)}],
        # Кнопку «Аналитика рынка» владелец снял 2 ноября 2026.
    ]}


def load_base():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


def main(argv):
    month_arg = None
    for i, a in enumerate(argv):
        if a == '--month' and i + 1 < len(argv):
            month_arg = argv[i + 1]
    if month_arg:
        year, month = int(month_arg[:4]), int(month_arg[5:7])
    else:
        year, month = previous_month()
    base = load_base()
    st = stats(base, year, month)
    text = render(base, year, month)
    print('Месяц: %s | сделок: %d | с ценой: %d | сумма: %s'
          % (st['key'], st['total'], st['priced'], fmt_b(st['priced_sum']) if st['priced'] else '—'))
    if not text:
        print('Сводка не выпускается: сделок меньше %d.' % MIN_DEALS)
        return
    print('-' * 60)
    print(text)
    print('-' * 60)
    print(format_post.buttons_preview(render_buttons(year, month)))


if __name__ == '__main__':
    main(sys.argv[1:])
