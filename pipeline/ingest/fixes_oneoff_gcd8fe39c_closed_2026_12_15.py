# -*- coding: utf-8 -*-
"""Разовая правка, 15 декабря 2026 (приток, шаг 3а/14): карточка gcd8fe39c
(Aspace / Multispace) стояла «Обсуждается» с 12 октября 2026 года. 15 декабря
«Ведомости» сообщили, что Aspace закрыла покупку сети (сырье d81041026;
открытая часть статьи — data/inbox/raw/2026-12-15-articles.jsonl, остальное
под подпиской). Тот же покупатель, те же четыре площадки — это закрытие той же
сделки, а не новая карточка.

Что меняется: статус, заголовок, дата (дня закрытия в статье нет — год),
оценка цены (2–2,5 млрд ₽ со слов двух консультантов сделки), предмет (одна из
четырех площадок — в Петербурге, а не в Москве), проза, этапы, источник.
Почему не FIXES: этапы в events[], проза дописывается к стоящей.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, HERE)
import fact_edit_guard   # noqa: E402
import mass_edit_guard   # noqa: E402
import enrich            # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'gcd8fe39c'
VED = ['Ведомости', 'https://www.vedomosti.ru/realty/articles/2026/12/15/1420780-aspace-vikupil-set-multispace']

Q_CLOSED = 'Сеть гибких офисов Aspace закрыла сделку по приобретению коворкингов Multispace.'
Q_SUM = 'Сумма сделки могла составить 2–2,5 млрд руб., знают два консультанта, работавших с ее участниками.'
Q_SITES = ('в портфель Aspace вошли четыре новые площадки общей площадью 18 200 кв. м, три из которых '
           '(«Multispace Динамо», «Multispace Тверская» и «Multispace Дубинин скай») расположены в Москве, '
           'еще одна («Multispace Правда») – в Санкт-Петербурге')

OLD_TITLE, TITLE = 'Aspace может купить Multispace', 'Aspace купила сеть коворкингов Multispace'
OLD_STATUS, STATUS = 'Обсуждается', 'Закрыта'
OLD_DATE, DATE = '2026-10-12', '2026'
OLD_SUM, SUM = '800–950 млн ₽ (по оценке)', '2–2,5 млрд ₽ (по оценке)'
OLD_ASSET, ASSET = 'сеть гибких офисов Multispace (4 коворкинга в Москве)', 'сеть гибких офисов Multispace (4 коворкинга)'

OLD_SHARE_HEAD = 'В лот могут войти сразу все четыре площадки сети'
SHARE = ('К Aspace перешли все четыре площадки сети общей площадью 18 200 кв. м. Три из них в Москве — '
         'Multispace «Динамо», «Тверская» и «Дубинин скай», четвертая, Multispace «Правда», — в Санкт-Петербурге.')

OLD_VAL_HEAD = 'Операционный бизнес четырех площадок, по оценке гендиректора'
VAL = ('Цену стороны не раскрывают. По словам двух консультантов, работавших с участниками сделки, она могла '
       'составить 2–2,5 млрд ₽.\n\nВ октябре 2026 года, когда о сделке только договаривались, гендиректор '
       '«Infoline-Аналитики» Михаил Бурмистров оценивал операционный бизнес четырех площадок в 800–950 млн ₽. '
       'Если арендаторы займут 90% площадей, владелец, по его словам, сможет получать до 1,4 млрд ₽ выручки в год.')

FIN = ('Часть цены Aspace заплатила деньгами, которые получила осенью 2026 года, когда в число ее совладельцев '
       'вошел фонд «Атолл капитал». По неофициальным данным, за 25% долей оператор мог тогда выручить около '
       '1,65 млрд ₽.')

EXTRA = ('Покупку подтвердили в самой Aspace и у консультантов сделки. Вместе с площадками Multispace оператор '
         'управляет 67 250 кв. м гибких офисов. Интерес Aspace к сети стал известен в октябре 2026 года.')
EXTRA_DRAFT_HEAD = 'О закрытии сделки в декабре 2026 года рассказал'    # первая запись этого же скрипта

CTX_SWAPS = [
    ('Aspace говорит прямо: доли в Multispace у компании сейчас нет никакой — ни прямой, ни через третьих лиц, '
     'но компания ищет способы вырасти, не исключая и покупку активов Multispace; Multispace на этот вопрос '
     'ответа не дала.',
     'В октябре 2026 года Aspace говорила, что доли в Multispace у нее нет — ни прямой, ни через третьих лиц, — '
     'но покупку активов сети не исключала; Multispace тогда на вопрос не ответила.'),
    ('У Aspace в управлении — 43,7 тыс. «квадратов» сервисных офисов;',
     'В октябре 2026 года у Aspace в управлении было 43,7 тыс. «квадратов» сервисных офисов;'),
    ('Рынок коворкингов сейчас непростой:', 'Рынок коворкингов в 2026 году непростой:'),
]

EVENT = {
    'kind': 'closed', 'date': DATE, 'title': 'Сделка завершена',
    'historicalTitle': TITLE,
    'note': ('Aspace закрыла покупку сети Multispace: к оператору перешли четыре площадки общей площадью '
             '18 200 кв. м — три в Москве и одна в Санкт-Петербурге. Цену стороны не раскрывают; по словам двух '
             'консультантов сделки, она могла составить 2–2,5 млрд ₽.'),
    'facts': [['Статус', 'Сделка закрыта'],
              ['Покупатель', 'Aspace'],
              ['Предмет', 'сеть гибких офисов Multispace, четыре площадки, 18 200 кв. м'],
              ['Цена', '2–2,5 млрд ₽ (по оценке)']],
    'sources': [list(VED)],
}


def edit(card):
    done = card['status'] == STATUS
    assert card['title'] in (OLD_TITLE, TITLE), card['title']
    assert card['status'] in (OLD_STATUS, STATUS), card['status']
    assert card['date'] in (OLD_DATE, DATE), card['date']
    assert card['sum'] in (OLD_SUM, SUM) and card['eco']['sum'] in (OLD_SUM, SUM), (card['sum'], card['eco']['sum'])
    assert card['asset'] in (OLD_ASSET, ASSET), card['asset']
    assert card['eco']['share'].startswith(OLD_SHARE_HEAD) or card['eco']['share'] == SHARE
    assert card['eco']['val'].startswith(OLD_VAL_HEAD) or card['eco']['val'] == VAL
    assert card['eco']['fin'] in ('—', FIN), card['eco']['fin']
    assert card.get('extra') in (None, EXTRA) or card['extra'].startswith(EXTRA_DRAFT_HEAD), card.get('extra')
    events = card.setdefault('events', [])
    assert done or not events, events
    if not any(e.get('kind') == 'closed' for e in events):
        new_event = json.loads(json.dumps(EVENT, ensure_ascii=False))
        prior = enrich.prior_stage_event(card, new_event)     # прежний этап — до смены статуса
        assert prior and prior['kind'] == 'negotiations', prior
        events.append(prior)
        events.append(new_event)
    if card['title'] != TITLE:
        card['title'] = TITLE
        fact_edit_guard.log(card, 'title', TITLE, Q_CLOSED, VED[1], 'intake_oneoff')
    if card['status'] != STATUS:
        card['status'] = STATUS
        fact_edit_guard.log(card, 'status', STATUS, Q_CLOSED, VED[1], 'intake_oneoff')
    if card['date'] != DATE:
        card['date'] = DATE
        fact_edit_guard.log(card, 'date', DATE, Q_CLOSED, VED[1], 'intake_oneoff')
    if card['sum'] != SUM:
        card['sum'] = SUM
        card['eco']['sum'] = SUM
        fact_edit_guard.log(card, 'sum', SUM, Q_SUM, VED[1], 'intake_oneoff')
        fact_edit_guard.log(card, 'eco.sum', SUM, Q_SUM, VED[1], 'intake_oneoff')
    if card['asset'] != ASSET:
        card['asset'] = ASSET
        fact_edit_guard.log(card, 'asset', ASSET, Q_SITES, VED[1], 'intake_oneoff')
    if card['eco']['share'] != SHARE:
        card['eco']['share'] = SHARE
        fact_edit_guard.log(card, 'eco.share', SHARE, Q_SITES, VED[1], 'intake_oneoff')
    card['eco']['val'] = VAL
    card['eco']['fin'] = FIN
    card['extra'] = EXTRA
    ctx = card['eco']['context']
    for old, new in CTX_SWAPS:
        assert old in ctx or new in ctx, old
        ctx = ctx.replace(old, new)
    card['eco']['context'] = ctx
    if VED[1] not in {s[1] for s in card['src']}:
        card['src'].insert(0, list(VED))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    import proofread
    proofread.absorb_fixes(card, {'title', 'status', 'date', 'sum', 'eco.sum', 'asset', 'eco.share', 'eco.val',
                                  'eco.fin', 'eco.context', 'extra'})
    print('%s: %s | %s | %s | %s | этапов: %d | источников: %d' % (
        CID, card['title'], card['status'], card['date'], card['sum'], len(card['events']), len(card['src'])))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
