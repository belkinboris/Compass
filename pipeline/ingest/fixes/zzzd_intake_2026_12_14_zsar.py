# -*- coding: utf-8 -*-
"""Приток 14 декабря 2026, 18:20 МСК: структурные поля карточки g01ddb9cd.

Финская DatatriumNord Oy (через эстонскую Datatrium OÜ принадлежит петербургскому
инвестору Виктору Игнатьеву) 14 декабря 2026 года подписала договор о покупке
недвижимости обанкротившегося аутлета Zsar Outlet Village у границы с Россией.
Продает конкурсная масса Zsar Oy и ее дочерней East Gate Development. Цена не названа,
сделка не закрыта.

Запуск: python3 pipeline/ingest/review.py --write
"""
_ID = 'g01ddb9cd'
_U = 'https://www.dp.ru/a/2026/12/14/peterburgskij-investor-pokupaet'
_D30 = 'https://www.dp.ru/a/2025/12/30/v-finljandii-vnov-zastoporilas'
_YLE = 'https://yle.fi/a/74-20195074'
_MTV = 'https://www.mtvuutiset.fi/artikkeli/venalaisten-suosima-zsar-aavemaisen-autiona-kaupat-jumissa/9304318'
Q_SIGN = ('Инвестор из Петербурга заключил договор по приобретению обанкротившегося аутлет-комплекса Zsar Outlet Village '
          '("Царь") у российско-финляндской границы, рассказал "ДП" источник, знакомый с деталями сделки.')
Q_NEXT = 'Теперь сделка переходит в стадию закрытия.'
Q_BUYER = ('Покупателем Zsar Outlet Village выступает финская компания DatatriumNord Oy, принадлежащая эстонской '
           'Datatrium OÜ, владельцем которой является российский миллиардер Виктор Игнатьев')
Q_SELLER = 'Omistus on näin ollen yhä Zsar Oy:n ja East Gate Development Oy:n konkurssipesällä, jota hoitaa asianajaja Matti Manner .'
Q_YLE = 'Itärajan tuntumassa Vaalimaalla sijaitsevan ostoskylä Zsarin kiinteistöstä on hyväksytty tarjous.'
Q_ASSET = ('Аутлет-деревня люксовых брендов Zsar Outlet Village расположена в финской коммуне Виролахти примерно в 500 м '
           'от пограничного пункта пропуска Ваалимаа (с российской стороны — Торфяновка).')

CARDS = [_ID]

FIXES = [
    {'id': _ID, 'field': 'src', 'old': None, 'new': ['Деловой Петербург (30.12.2025)', _D30], 'quote': Q_BUYER, 'why': 'покупатель назван по имени юрлица'},
    {'id': _ID, 'field': 'src', 'old': None, 'new': ['Yle (19.11.2025)', _YLE], 'quote': Q_YLE, 'why': 'кредиторы одобрили предложение о покупке недвижимости'},
    {'id': _ID, 'field': 'src', 'old': None, 'new': ['MTV Uutiset (03.03.2026)', _MTV], 'quote': Q_SELLER, 'why': 'кто владеет объектом до сделки, причина задержки'},
    {'id': _ID, 'field': 'buyer_name', 'old': 'Петербургский инвестор', 'new': 'DatatriumNord', 'quote': Q_BUYER, 'url': _D30,
     'why': 'покупатель — финское юрлицо, а не родовое описание'},
    {'id': _ID, 'field': 'seller', 'old': None, 'new': 'East Gate Development', 'quote': Q_SELLER, 'url': _MTV,
     'why': 'собственник недвижимости — East Gate Development, дочерняя компания Zsar Oy; обе в конкурсном производстве'},
    {'id': _ID, 'field': 'status', 'old': 'Обсуждается', 'new': 'Подписана', 'quote': Q_SIGN + ' … ' + Q_NEXT, 'url': _U,
     'why': 'договор заключен, сделка не закрыта'},
    {'id': _ID, 'field': 'title', 'old': 'Петербургский инвестор покупает аутлет Zsar в Финляндии',
     'new': 'DatatriumNord Виктора Игнатьева покупает аутлет Zsar в Финляндии',
     'quote': Q_SIGN + ' … ' + Q_BUYER, 'url': _U, 'why': 'стандарт заголовка подписанной сделки: «X покупает Y»'},
    {'id': _ID, 'field': 'date_basis', 'old': None, 'new': 'signing', 'quote': 'Договор был заключён в понедельник, 14 декабря.', 'url': _U,
     'why': 'день подписания договора по статье'},
    {'id': _ID, 'field': 'asset', 'old': 'аутлет Zsar в Финляндии', 'new': 'Аутлет-деревня люксовых брендов Zsar Outlet Village', 'quote': Q_ASSET, 'url': _U,
     'why': 'приемка: предмет — объект недвижимости, а не компания; одно латинское имя читается как бренд компании'},
]
