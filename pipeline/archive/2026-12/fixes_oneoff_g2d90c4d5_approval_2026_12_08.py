# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаг 3а/14): карточка g2d90c4d5
(ING / «Глобал Девелопмент» / ИНГ Банк (Евразия)) стояла «Не состоялась» с
апреля 2026 года — ING расторгла соглашение, не дождавшись разрешений.
7 декабря 2026 года президент распоряжением № 467-рп разрешил покупку 100%
банка (сырье d87442631, Коммерсантъ; источники дочитаны саб-агентом, тексты —
data/inbox/raw/2026-12-08-articles.jsonl). Тот же покупатель, тот же предмет:
это этап той же сделки, а не новая карточка (docs/card_status_dates.md,
«Обратный ход бывает»). Нового соглашения ING не объявляла — это сказано в
прозе и в этапе, статус — «Согласование получено».

Почему не FIXES: этап в events[], проза дописывается к стоящей, статус после
«Не состоялась» card_news сам не двигает.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard   # noqa: E402
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g2d90c4d5'
DAY = '2026-12-07'

KOMM = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9165685']
IFX = ['Интерфакс', 'https://www.interfax.ru/business/1133958']
FRANK = ['Frank Media', 'https://frankmedia.ru/320098']
VED = ['Ведомости', 'https://www.vedomosti.ru/business/news/2026/12/07/1418817-putin-razreshil']
PRAVO = ['Официальное опубликование правовых актов', 'http://publication.pravo.gov.ru/document/0001202612070064']
MAIL = ['Финансы Mail', 'https://finance.mail.ru/article/putin-odobril-sdelku-s-aktivami-banka-ing-v-rossii-69241220/']

Q_KOMM = ('Президент России Владимир Путин подписал распоряжение, разрешающее АО «Глобал девелопмент» '
          'совершить сделки по приобретению акций «ИНГ Банк (Евразия)».')
Q_KOMM_TITLE = 'Путин разрешил «Глобал девелопмент» купить акции ING Bank'
Q_PRAVO = ('Распоряжение Президента Российской Федерации от 07.12.2026 № 467-рп "О специальном решении о '
           'совершении сделок акционерным обществом "Глобал девелопмент"')

OLD_TITLE = 'ING отказался продать ИНГ Банк компании «Глобал Девелопмент»'
TITLE = 'Компания «Глобал Девелопмент» получила разрешение президента на покупку ИНГ Банка'
OLD_STATUS, STATUS = 'Не состоялась', 'Согласование получено'
OLD_DATE = '2026-04-07'

OLD_APPR = ('Сделку должны были одобрить российские власти. В апреле 2026 года ING расторгла соглашение: '
            'группа не видела реалистичных шансов, что покупатель получит нужные разрешения.')
APPR = ('7 декабря 2026 года президент распоряжением № 467-рп разрешил «Глобал Девелопмент» купить '
        '4 766 075 акций ИНГ Банка (Евразия) у ING Bank N.V. и еще 465 акций у Van Zwamen Holding B.V. — '
        'вместе это 100% банка. Решение принято по указу № 520 от 5 августа 2022 года; других российских '
        'разрешений и согласований, как сказано в документе, сделке не нужно. До этого разрешения не было: '
        'в апреле 2026 года ING расторгла соглашение, потому что не видела реалистичных шансов, что '
        'покупатель его получит.')

OLD_EXTRA = ('Соглашение было заключено в январе 2025 года, но сделку не закрыли. В апреле 2026 года ING '
             'расторгла соглашение из-за отсутствия необходимых разрешений у покупателя.')
EXTRA = ('ING и «Глобал Девелопмент» договорились о продаже банка в январе 2025 года, но закрыть сделку не '
         'смогли: в апреле 2026 года ING расторгла соглашение, не дождавшись разрешений для покупателя. '
         '7 декабря 2026 года разрешение президента вышло. О новом соглашении стороны не объявляли: в ING '
         'ответили Frank Media, что распоряжение изучат, а нового к прежним заявлениям пока нет.')

OLD_CTX_HEAD = 'Другого покупателя ING пока не назвала и оценивает дальнейшие шаги. '
CTX_HEAD = ('После расторжения соглашения в апреле 2026 года ING другого покупателя не называла; в декабре, '
            'после распоряжения президента, новых планов группа не объявила. «Глобал Девелопмент» учреждена '
            'в Москве в конце 2024 года, ее единственный владелец и гендиректор — Андрей Муравьев; по словам '
            'ING, компания представляет инвесторов с опытом в факторинге. У ИНГ Банка активы 80,2 млрд ₽ — '
            '71-е место в рэнкинге «Интерфакс-100» по итогам девяти месяцев 2026 года. ')

EVENT = {
    'kind': 'approval', 'date': DAY, 'title': 'Согласование получено',
    'historicalTitle': TITLE,
    'note': ('Президент распоряжением № 467-рп разрешил «Глобал Девелопмент» купить 100% акций ИНГ Банка '
             '(Евразия) у ING Bank N.V. и Van Zwamen Holding B.V. Других российских разрешений сделке не '
             'нужно. О новом соглашении с покупателем ING не сообщала.'),
    'facts': [['Статус', 'Разрешение президента получено'],
              ['Документ', 'Распоряжение № 467-рп от 7 декабря 2026 года'],
              ['Предмет', '100% АО «ИНГ Банк (Евразия)»']],
    'sources': [list(KOMM), list(IFX), list(PRAVO)],
}
NEW_SRC = [KOMM, IFX, FRANK, VED, PRAVO, MAIL]


def edit(card):
    assert card['title'] in (OLD_TITLE, TITLE), card['title']
    assert card['status'] in (OLD_STATUS, STATUS), card['status']
    assert card['date'] in (OLD_DATE, DAY), card['date']
    assert card['law']['appr'] in (OLD_APPR, APPR), card['law']['appr']
    assert card['extra'] in (OLD_EXTRA, EXTRA), card['extra']
    ctx = card['eco']['context']
    assert ctx.startswith(OLD_CTX_HEAD) or ctx.startswith(CTX_HEAD), ctx
    if card['title'] != TITLE:
        card['title'] = TITLE
        fact_edit_guard.log(card, 'title', TITLE, Q_KOMM, KOMM[1], 'intake_oneoff')
    if card['status'] != STATUS:
        card['status'] = STATUS
        fact_edit_guard.log(card, 'status', STATUS, Q_KOMM_TITLE, KOMM[1], 'intake_oneoff')
    if card['date'] != DAY:
        card['date'] = DAY
        fact_edit_guard.log(card, 'date', DAY, Q_PRAVO, PRAVO[1], 'intake_oneoff')
    card['date_basis'] = 'announcement'
    card['law']['appr'] = APPR
    card['extra'] = EXTRA
    if ctx.startswith(OLD_CTX_HEAD):
        card['eco']['context'] = CTX_HEAD + ctx[len(OLD_CTX_HEAD):]
    ev = card['events']
    assert [e['kind'] for e in ev][:2] == ['signed', 'cancelled'], ev
    if not any(e.get('kind') == 'approval' for e in ev):
        ev.append(json.loads(json.dumps(EVENT, ensure_ascii=False)))
    have = {s[1] for s in card['src']}
    for s in NEW_SRC:
        if s[1] not in have:
            card['src'].append(list(s))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    # записи FIXES по переписанным полям считаются примененными (docs/card_editing.md)
    import proofread
    proofread.absorb_fixes(card, {'title', 'status', 'date', 'law.appr', 'eco.context', 'extra'})
    print('%s: %s | %s | %s | этапов: %d | источников: %d' % (
        CID, card['title'], card['status'], card['date'], len(card['events']), len(card['src'])))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
