# -*- coding: utf-8 -*-
"""Разовая правка, 4 декабря 2026 (приток, бэклог E31): карточка очереди gec4c9db6
(здание на Покровке, 10, стр. 2). Покупатель, продавец и сумма не названы нигде
(поиск 2 и 4 декабря, перечень — accepted_notes.searched). Поля, которые таблица
FIXES не берет: заголовок своей фразой, причина пустых сторон (no_parties), этап
своими словами (в note стояла фраза релиза дословно), места поиска 4 декабря.
Без ключа — сухой прогон, запись — --write.
"""
import json, sys, os
PENDING = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'pending.json')
OLD_TITLE = 'Здание на Покровке в Москве продано российской производственной компании'
TITLE_1 = 'Производственная компания купила здание на Покровке, 10 в Москве'
TITLE = 'Производственная компания купила здание на Покровке, 10, в Москве'
NO_PARTIES = ('Покупатель и продавец не названы: брокер «Магазин Магазинов» описывает покупателя как '
              'крупную российскую производственную компанию, о продавце не пишет; искали '
              'дополнительно 2 и 4 декабря 2026 года (см. accepted_notes.searched) и не нашли.')
OLD_NOTE = 'Покупателем объекта площадью 1 175 кв. м стала крупная российская производственная компания.'
NOTE = ('Брокер «Магазин Магазинов» сообщил, что здание продано. Покупателя он не назвал, '
        'сказал только, что это крупная производственная компания из России.')
SEARCHED = [
    'сайт брокера news.magazinmagazinov.ru и его Telegram (magmag_news), 4 декабря 2026 — релиз есть, покупатель, продавец и сумма не названы',
    'new-retail.ru и Telegram New Retail, 4 декабря 2026 — снятая заметка о «Велкоме» не вернулась (404), других публикаций нет',
    'РИА Недвижимость и Москвич Mag — пишут только о покупке особняка на Пятницкой, 15 компанией, связанной с «Велкомом»; о Покровке, 10 ничего',
    'mskagency.ru и mos.ru — только городские торги по другим адресам Покровки',
    'cian.ru и realty.yandex.ru — объявления о продаже этого здания и цены предложения нет',
    'prawdom.ru, zoon.ru — арендаторы и история дома, собственник не указан',
]


def main():
    pend = json.load(open(PENDING, encoding='utf-8'))        # перечитываем прямо перед записью
    c = next(x for x in pend['cards'] if x['id'] == 'gec4c9db6')
    assert c['title'] in (OLD_TITLE, TITLE_1, TITLE), c['title']
    c['title'] = TITLE
    c['no_parties'] = NO_PARTIES
    ev = c['events']
    assert len(ev) == 1 and ev[0]['note'] in (OLD_NOTE, NOTE), ev
    ev[0]['note'] = NOTE
    # второе чтение: «Как устроена сделка» говорило о брокере, а не о механике — поле пустое,
    # фраза о стороне брокера перенесена в extra (write_card.py)
    assert c['law']['struct'] == '—' or c['law']['struct'].startswith('Брокером сделки'), c['law']['struct']
    c['law']['struct'] = '—'
    got = c.setdefault('accepted_notes', {}).setdefault('searched', [])
    for s in SEARCHED:
        if s not in got:
            got.append(s)
    print('gec4c9db6: заголовок, no_parties, этап своими словами, мест поиска:', len(got))
    if '--write' in sys.argv:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(pend, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
