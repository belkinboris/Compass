"""Разовый: «Группа Астра» (g9d9e7ab6), Денис Фролов продал 18,7% — раскрытие 30 декабря 2026.

Покупатель в сообщении не назван, прежний пакет (5,2%) сказан. В «Предмете» — кто такая
«Группа Астра»: владелец, 30 декабря, «в предмете добавь (владелец Astra Linux) ну или
создатель или посмотри как правильно» — разработчик операционной системы.
Без ключа — сухой прогон, запись по --write. Повторный запуск ничего не меняет.
"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID, DAY = 'g9d9e7ab6', '2026-12-30'
BY = 'fixes_oneoff_g9d9e7ab6_closed_2026_12_30'
URL = 'https://smart-lab.ru/blog/news/1394285.php'
FRANK = 'https://frankmedia.ru/324968'
Q = 'профильный стратегический инвестор приобрел 18,7% акций компании. По итогам сделки его доля выросла с 5,2% до 23,9%.'
Q_SELLER = ('Профильный стратегический инвестор купил 18,7% акций «Группы Астра» у одного из мажоритарных владельцев '
            'и увеличил свою долю с 5,2% до 23,9%')
Q_SHARES = ('Инвестор приобрел 39 257 322 обыкновенных акций компании. Компания не выпускала новые акции – доли '
            'акционеров не размылись. После сделки Денису Фролову принадлежит 37,8% акций компании (ранее 56,53%), '
            'Илье Сивцеву – 18%.')
Q_TERMS = 'Детали сделки стороны не раскрывают. Стратегия компании и команда менеджмента остаются неизменными.'
CTX_MAY = 'часть его акций в залоге у ВТБ, а деньги нужны, чтобы расплатиться по личным долгам.'
CTX_MAY_NEW = 'часть его акций была в залоге у ВТБ, а деньги требовались, чтобы расплатиться по личным долгам.'
NEW = [
    ('title', 'Стратегический инвестор может купить долю в ПАО «Группа Астра»',
     'Денис Фролов продал 18,7% «Группы Астра» стратегическому инвестору', Q_SELLER, FRANK),
    ('date', '2026-01-19', DAY, Q, URL),
    ('status', 'Обсуждается', 'Закрыта', Q, URL),
    ('seller', None, 'Денис Фролов', Q_SHARES, URL),
    ('asset', None, '18,7% акций ПАО «Группа Астра» (разработчик операционной системы Astra Linux)', Q, URL),
    ('eco.share', 'До 20% акций ПАО «Группа Астра» из доли одного из совладельцев.',
     '18,7% акций ПАО «Группа Астра» — 39 257 322 обыкновенные акции. У покупателя уже было 5,2%, теперь стало '
     '23,9%. Доля Дениса Фролова снизилась с 56,53% до 37,8%, у Ильи Сивцева осталось 18%.', Q_SHARES, URL),
    ('law.struct', '—',
     'Покупка акций у действующего акционера: новых бумаг компания не выпускала, доли остальных акционеров не '
     'изменились. Вместе Денис Фролов и Илья Сивцев сохранили контроль над группой.', Q_SHARES, URL),
    ('law.terms', '—', 'Не раскрываются. Группа сообщила, что ее стратегия и руководство не меняются.', Q_TERMS, URL),
]
NOTE = ('Покупателя группа не назвала, сообщив, что это профильный стратегический инвестор. До сделки у него было 5,2% '
        'акций, после нее — 23,9%.')
NO_BUYER = (' 30.12.2026: в раскрытии «Группы Астра» о закрытии покупатель не назван («профильный стратегический '
            'инвестор»), Frank Media и «Ведомости» имени тоже не приводят; версия 1С в блоге smart-lab — догадка '
            'автора, в карточку не взята.')


def edit(card):
    import fact_edit_guard, proofread
    n = 0
    for path, old, new, quote, url in NEW:
        box, key = (card[path.split('.')[0]], path.split('.')[1]) if '.' in path else (card, path)
        if box.get(key) == new:
            continue
        assert box.get(key) == old, (path, box.get(key))
        box[key] = new; n += 1
        fact_edit_guard.log(card, path, new, quote, url, BY)
    if CTX_MAY in card['eco']['context']:
        card['eco']['context'] = card['eco']['context'].replace(CTX_MAY, CTX_MAY_NEW); n += 1
    for s in (['Frank Media', FRANK], ['Группа Астра', URL]):
        if s[1] not in [x[1] for x in card['src']]:
            card['src'].insert(0, s); n += 1
    ev = card.setdefault('events', [])
    if not any(e.get('kind') == 'closed' for e in ev):
        if not ev:
            ev.append({'kind': 'negotiations', 'date': '2026-01-19', 'title': 'Переговоры',
                       'source': ['РБК Pro', 'https://pro.rbc.ru/demo/696b9bad9a794713f85d7afd']})
        ev.append({'kind': 'closed', 'date': DAY, 'title': 'Сделка завершена', 'note': NOTE,
                   'source': ['Frank Media', FRANK]}); n += 1
    # Снимок этапа (review.py --milestone) берет долю из eco.share; владелец попросил пояснение в «Предмете».
    snap = next(e for e in ev if e.get('kind') == 'closed').get('snapshot')
    if snap and snap.get('asset') != card['asset']:
        snap['asset'] = card['asset']; n += 1
    np = card['accepted_notes']['no_profile']
    if NO_BUYER not in np['buyer']:
        np['buyer'] += NO_BUYER; n += 1
    n += proofread.absorb_fixes(card, {p for p, *_ in NEW} | {'eco.context'})
    return n


def main():
    import mass_edit_guard
    new = json.load(open(DATA, encoding='utf-8'))   # перечитываем прямо перед записью
    old = copy.deepcopy(new)
    card = next(d for d in new['deals'] if d['id'] == CID)
    n = edit(card)
    print('%s: %s | %s | %s | изменений: %d' % (CID, card['title'], card['status'], card['date'], n))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv and n:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон или нечего менять.')


if __name__ == '__main__':
    main()
