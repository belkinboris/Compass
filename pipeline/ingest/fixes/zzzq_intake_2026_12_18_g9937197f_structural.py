# -*- coding: utf-8 -*-
"""Карточка g9937197f («Коммерсантъ», 16 декабря 2026: RMP Avia Group из Дубая
купила 100% нидерландской Volga-Dnepr Logistics B.V.) — структурные поля.

Черновик собрал стороны по заголовку новости и перепутал их: покупателем стояли
«Зарубежные активы «Волга-Днепра»», предметом — «экс-футболист сборной ОАЭ».
Покупатель — RMP Avia Group L.L.C-FZ, предмет — Volga-Dnepr Logistics B.V.,
продавцы (по источникам «Ъ») — Алексей Исайкин и Сергей Шкляник. День перехода
доли — 10 ноября 2026 года, выписка Торговой палаты Нидерландов (date_basis
registry); 16 декабря — день публикации. Цена не раскрыта, sum не трогаем.
Профиль g83feabb2 «Волга-Днепр» — российская авиакомпания (с 2025 года у «ЕАС
Групп»), в этой сделке не сторона: ни предмет, ни продавец к нему не привязаны.

Запуск: python3 pipeline/ingest/review.py --write
"""

ID = 'g9937197f'
Q_DEAL = ('RMP Avia Group L.L.C-FZ, зарегистрированная в Дубае в феврале 2026 года, приобрела 100% '
          'нидерландской Volga-Dnepr Logistics B.V. 10 ноября, следует из имеющейся у “Ъ” выписки из '
          'реестра Торговой палаты Нидерландов.')
Q_SELLERS = ('Продавцами, по данным источников “Ъ”, выступили основатель группы «Волга-Днепр» Алексей Исайкин '
             'и его деловой партнер Сергей Шкляник, вице-президент Volga-Dnepr Logistics.')
Q_ASSETS = ('В периметр сделки вошли заблокированные в РФ десять Boeing, три оставшихся в Лейпциге грузовых '
            '«Руслана», а также предприятие по их техобслуживанию.')
Q_CARGO = ('«Волга-Днепр» до 2022 года была одной из крупнейших на мировом рынке авиаперевозок сверхтяжелых '
           'и негабаритных грузов.')
Q_PR = ('has acquired a 100% stake in the Dutch company Volga-Dnepr Logistics B.V. from the former owners of '
        'Russia’s Volga-Dnepr Group')
Q_PR2 = ('has acquired three Antonov An-124 Ruslan heavy-lift aircraft from the Netherlands-based unit of the '
         'Volga-Dnepr Group')
Q_DE = 'Einen Kaufpreis nannte RMP Avia nicht.'
Q_FR = 'Die drei russischen Antonows in Leipzig werden seit 2022 als eingefrorene Vermögenswerte geführt.'
Q_AEX = ('В феврале 2025 года Канада внесла в санкционный список Volga-Dnepr Airlines (Ireland) Limited и '
         'Volga-Dnepr Logistics B.V., которые входят в группу грузовых авиакомпаний «Волга-Днепр».')
Q_ACN = 'Air Cargo News has asked RMP Avia Group to confirm whether the aircraft have been leased or purchased.'

FIXES = [
    {'id': ID, 'field': 'title',
     'old': 'Зарубежные активы «Волга-Днепра» выкупила компания экс-футболиста сборной ОАЭ',
     'new': 'Компания RMP Avia Group из Дубая купила 100% нидерландской Volga-Dnepr Logistics',
     'quote': Q_DEAL,
     'why': 'своя конструкция по стандарту закрытой покупки: покупатель, доля, предмет; '
            'продавцы — частные лица, в заголовок не идут'},
    {'id': ID, 'field': 'buyer_name', 'old': 'Зарубежные активы «Волга-Днепра»', 'new': 'RMP Avia Group',
     'quote': Q_DEAL, 'why': 'черновик принял подлежащее заголовка за покупателя; покупатель — RMP Avia Group L.L.C-FZ'},
    {'id': ID, 'field': 'asset', 'old': 'экс-футболист сборной ОАЭ', 'new': 'Volga-Dnepr Logistics B.V.',
     'quote': Q_DEAL, 'why': 'предмет — нидерландская компания, а не владелец покупателя'},
    {'id': ID, 'field': 'seller', 'old': None, 'new': 'Алексей Исайкин и Сергей Шкляник',
     'quote': Q_SELLERS, 'why': 'продавцы названы источниками «Ъ»; покупатель говорит о «бывших владельцах группы»'},
    {'id': ID, 'field': 'stake_acquired', 'old': None, 'new': 100, 'quote': Q_DEAL, 'why': 'куплено 100%'},
    {'id': ID, 'field': 'date', 'old': '2026-12-16', 'new': '2026-11-10', 'quote': Q_DEAL,
     'why': 'день перехода доли по выписке Торговой палаты Нидерландов; 16 декабря — день публикации'},
    {'id': ID, 'field': 'date_basis', 'old': None, 'new': 'registry', 'quote': Q_DEAL,
     'why': 'дата — запись торгового реестра Нидерландов'},
    {'id': ID, 'field': 'ind', 'old': 'Не определена', 'new': 'Транспорт и логистика', 'quote': Q_CARGO,
     'why': 'грузовые авиаперевозки'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Коммерсантъ', 'https://www.kommersant.ru/doc/9186857'],
     'quote': Q_SELLERS, 'why': 'полная статья «Ъ»: продавцы, периметр, долг, юристы-комментаторы'},
    {'id': ID, 'field': 'src', 'old': None,
     'new': ['TechBullion', 'https://techbullion.com/rmp-avia-group-acquires-air-cargo-business-with-an-124-aircraft/'],
     'quote': Q_PR, 'why': 'сообщение покупателя: 100%, продавцы вышли из капитала'},
    {'id': ID, 'field': 'src', 'old': None,
     'new': ['ACCESS Newswire', 'https://www.accessnewswire.com/newsroom/en/travel/rmp-avia-group-acquires-antonov-an-124-heavy-lift-aircraft-previously-held-by-volga-dneprs-n-1553840'],
     'quote': Q_PR2, 'why': 'первое сообщение покупателя: три Ан-124, условия возврата в эксплуатацию'},
    {'id': ID, 'field': 'src', 'old': None,
     'new': ['airliners.de', 'https://www.airliners.de/rmp-avia-uebernimmt-volga-dnepr-gesellschaft-an-124-leipzig/92265'],
     'quote': Q_DE, 'why': 'цена не названа; запрет на вылет из Лейпцига'},
    {'id': ID, 'field': 'src', 'old': None,
     'new': ['Flug Revue', 'https://www.flugrevue.de/zivil/gestrandete-russische-an-124-koennten-leipzig-verlassen-aber-die-gruende-sind-dubios/'],
     'quote': Q_FR, 'why': 'самолеты в Лейпциге — замороженные активы, бортовые номера, оценка'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['AEX.RU', 'https://www.aex.ru/news/2026/12/17/302324/'],
     'quote': Q_AEX, 'why': 'санкции Канады против купленных компаний'},
    {'id': ID, 'field': 'src', 'old': None,
     'new': ['Air Cargo News', 'https://www.aircargonews.net/freighter-operator/2026/12/rmp-avia-targets-heavylift-cargo-with-three-antonov-an-124s/'],
     'quote': Q_ACN, 'why': 'отраслевое издание о сделке'},
]
