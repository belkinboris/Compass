# -*- coding: utf-8 -*-
"""Приток 11 декабря 2026: g9f87ccde (Chevron / доля ЛУКОЙЛа в «Западной Курне — 2») —
статус, заголовок, предмет, продавец, источники.

Карточка пришла из заголовка «Коммерсанта» «Chevron купил долю…» со статусом «Закрыта».
В первоисточнике («Интерфакс», слова Вагита Алекперова 11 декабря) сказано другое: OFAC
разрешил Chevron приобрести «Западную Курну — 2», «сделки идут». Иракская сторона 3 ноября
говорила о подписании контракта до конца года; сообщений о подписании или закрытии нет.
Статус — «Согласование получено», этап — отдельным скриптом
(fixes_oneoff_g9f87ccde_event_2026_12_11.py).
"""
_K = 'https://www.kommersant.ru/doc/9182545'
_IF = 'https://www.interfax.ru/business/1134979'
_V = 'https://www.vedomosti.ru/business/news/2026/12/11/1420072-prodazhi-aktivov'
_IF2 = 'https://www.interfax.ru/world/1074254'
Q_OFAC = ('Кроме того, американское управление по контролю за иностранными активами (OFAC) разрешило Chevron '
          'приобрести долю «Лукойла» в иракском проекте «Западная Курна – 2».')
Q_IF = ('"По отдельным проектам сделки идут - вы знаете про мексиканские активы. OFAC разрешил Chevron '
        '(приобрести - ИФ) Западную Курну-2. Все деньги поступают на заблокированные счета", - уточнил он.')
Q_SELL = 'Российская компания «ЛУКОЙЛ» продал долю в проекте «Западная Курна — 2» в Ираке американской'
FIXES = [
 {'id': 'g9f87ccde', 'field': 'status', 'old': 'Закрыта', 'new': 'Согласование получено', 'quote': Q_OFAC, 'url': _V,
  'why': 'в словах Алекперова — разрешение OFAC и «сделки идут», о закрытии не сказано; Ирак подписания не подтверждал'},
 {'id': 'g9f87ccde', 'field': 'title', 'old': 'Chevron купил долю «ЛУКОЙЛа» в проекте «Западная Курна — 2»',
  'new': 'США разрешили Chevron купить долю ЛУКОЙЛа в «Западной Курне — 2»', 'quote': Q_OFAC, 'url': _V,
  'why': 'заголовок о подтвержденном событии — разрешении, а не о закрытии'},
 {'id': 'g9f87ccde', 'field': 'asset', 'old': '«ЛУКОЙЛа» в проекте «Западная Курна — 2»',
  'new': '«Западная Курна — 2»', 'quote': Q_SELL, 'url': _K,
  'why': 'предмет — доля в иракском проекте, название проекта; размер доли — в «Предмет / доля»'},
 {'id': 'g9f87ccde', 'field': 'seller', 'old': None, 'new': 'ЛУКОЙЛ', 'quote': Q_SELL, 'url': _K,
  'why': 'продавец — ЛУКОЙЛ (юрлицо группы источники не называют)'},
 {'id': 'g9f87ccde', 'field': 'src', 'old': None, 'new': ['Интерфакс', _IF], 'quote': Q_IF, 'url': _IF,
  'why': 'первоисточник слов Алекперова'},
 {'id': 'g9f87ccde', 'field': 'src', 'old': None, 'new': ['Ведомости', _V], 'quote': Q_OFAC, 'url': _V,
  'why': 'разрешение OFAC; проект вне сделки с консорциумом Боэли'},
 {'id': 'g9f87ccde', 'field': 'src', 'old': None, 'new': ['Интерфакс (23.02.2026)', _IF2],
  'quote': 'Кроме того, было подписано рамочное соглашение между Basra Oil, "ЛУКОЙЛом" и Chevron, которое позволяет временно передать контракт иракской стороне.',
  'url': _IF2, 'why': 'как устроена передача проекта: рамочное соглашение трех сторон'},
 {'id': 'g9f87ccde', 'field': 'src', 'old': None,
  'new': ['World Oil (03.11.2026)', 'https://worldoil.com/news/2026/11/3/iraq-says-terms-agreed-with-chevron-on-west-qurna-2-contract-signing-targeted-before-year-end/'],
  'quote': 'Under the agreement, the West Qurna-2 contract is to be signed before the end of the year, the minister said.',
  'url': 'https://worldoil.com/news/2026/11/3/iraq-says-terms-agreed-with-chevron-on-west-qurna-2-contract-signing-targeted-before-year-end/',
  'why': 'иракская сторона: контракт с Chevron намечено подписать до конца 2026 года'},
 {'id': 'g9f87ccde', 'field': 'src', 'old': None, 'new': ['TASS (10.03.2026)', 'https://tass.com/economy/2099461'],
  'quote': 'The Iraqi government has approved the final terms of the framework agreement signed between the Ministry of Oil, namely Basra Oil Company and North Oil Company (NOC), and the American company Chevron, on the management and operation of the West Qurna-2 field',
  'url': 'https://tass.com/economy/2099461', 'why': 'согласование правительства Ирака'},
]
