# -*- coding: utf-8 -*-
"""Приток 11 декабря 2026: g758cbc3f (Grupo Carso / Fieldwood Mexico, ЛУКОЙЛ) — стороны,
предмет, дата, сумма, источники.

Карточка пришла из заголовка РБК («Богатейший бизнесмен Мексики купил долю ЛУКОЙЛа в проекте
в стране»): покупатель и предмет — обрывки заголовка. Первоисточник — сообщения Grupo Carso
на Мексиканской бирже от 10 декабря и 19 января 2026 (тексты — в sources_2026-12-11.json).
"""
RBC = 'https://www.rbc.ru/business/11/12/2026/6b1b8ae22128becbb0cd16dc'
BMV_CLOSE = 'https://www.bmv.com.mx/docs-pub/eventemi/eventemi_1610869_1.zip'
BMV_SIGN = 'https://www.bmv.com.mx/docs-pub/eventemi/eventemi_1524683_1.zip'
Q_RBC = 'Мексиканская Grupo Carso миллиардера Карлоса Слима завершила покупку у ЛУКОЙЛа компании Fieldwood Mexico'
Q_KOM = 'завершил сделку по приобретению 100% акций Fieldwood Mexico у LUKOIL International. Сумма составила $600 млн: $525 млн выплачены при закрытии, еще $75 млн будут перечислены через год.'
FIXES = [
 {'id': 'g758cbc3f', 'field': 'buyer_name', 'old': 'Богатейший бизнесмен Мексики', 'new': 'Grupo Carso',
  'quote': Q_RBC, 'why': 'покупатель — группа, а не описание из заголовка; покупала через Zamajal — в структуре'},
 {'id': 'g758cbc3f', 'field': 'asset', 'old': 'ЛУКОЙЛа в проекте в стране', 'new': 'Fieldwood Mexico B.V.',
  'quote': 'Grupo Carso informa el cierre de la adquisición del 100% de Fieldwood Mexico B.V. y, en consecuencia, de Fieldwood Energy E&P México, S. de R.L. de C.V.',
  'why': 'предмет — 100% холдинговой компании, название по сообщению покупателя бирже'},
 {'id': 'g758cbc3f', 'field': 'seller', 'old': None, 'new': 'ЛУКОЙЛ',
  'quote': Q_RBC, 'why': 'продавец — группа ЛУКОЙЛ (два зарубежных юрлица — в структуре)'},
 {'id': 'g758cbc3f', 'field': 'date', 'old': '2026-12-11', 'new': '2026-12-10',
  'quote': 'В уведомлении от 10 декабря компания подтвердила выполнение всех отлагательных условий и таким образом консолидировала полный пакет участия в разработке месторождений Ичалкиль и Покоч.',
  'why': 'закрытие — 10 декабря (сообщение бирже), 11 декабря — дата пересказа'},
 {'id': 'g758cbc3f', 'field': 'eco.sum', 'old': '—', 'new': '$600 млн',
  'quote': Q_KOM, 'why': 'цена сделки по сообщению покупателя'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None,
  'new': ['Grupo Carso, сообщение на Мексиканской бирже о закрытии сделки (10.12.2026)', BMV_CLOSE],
  'quote': 'El monto de la Transacción asciende a US$600 Millones de Dólares, de los cuales US$525 Millones se pagaron al cierre, y U$75 millones son pagaderos en 12 meses.',
  'why': 'первоисточник: сообщение покупателя о закрытии'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None,
  'new': ['Grupo Carso, сообщение на Мексиканской бирже о подписании соглашения (19.01.2026)', BMV_SIGN],
  'quote': 'un acuerdo vinculante con Lukoil International Upstream Holding B.V. y Lukoil International Holding GMBH (en su conjunto “ Lukoil ”)',
  'why': 'первоисточник: подписание, продавцы, условия января'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None, 'new': ['Коммерсантъ', 'https://www.kommersant.ru/doc/9168617'],
  'quote': Q_KOM, 'why': 'закрытие, сумма, запасы'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None, 'new': ['Интерфакс', 'https://www.interfax.ru/world/1134901'],
  'quote': 'купил у LUKOIL International 100% акций Fieldwood Mexico, сообщила Grupo Carso. Сумма сделки составила $600 млн, из них $525 млн выплачены при закрытии сделки, а $75 млн подлежат выплате через год.',
  'why': 'закрытие, санкционный контекст продажи зарубежных активов'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None, 'new': ['ПРАЙМ', 'https://1prime.ru/20261211/lukojl-875947155.html'],
  'quote': 'Соглашение о приобретении было подписано в январе с компаниями Lukoil International Upstream Holding B.V. и Lukoil International Holding GmbH.',
  'why': 'продавцы и условия января'},
]
FIXES += [
 {'id': 'g758cbc3f', 'field': 'title',
  'old': 'Богатейший бизнесмен Мексики купил долю ЛУКОЙЛа в проекте в стране',
  'new': 'Grupo Carso купила у ЛУКОЙЛа оператора нефтяных месторождений Ichalkil и Pokoch в Мексике',
  'quote': Q_RBC + ' … полный контроль над нефтяными месторождениями Ichalkil и Pokoch у побережья мексиканского штата Кампече',
  'why': 'заголовок по сторонам и предмету, без описаний вместо имен'},
]
