# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 10 декабря 2026 (рутина «качество», партия h04) — новые источники.

Уровень у всех — month: g660f4097, gd77af086, g1e61ec63, g605d8d30, g5019c6ae,
gfb282142, gd0af0377, g16540a36. Правки полей текста, дат и сумм — в
reading_2026_12_10_h04_text.py.

Поиск источников:
  g660f4097 — «Сибилла Рус»: «ВкусON» (New Retail — в src: бренд не вошел в сделку по
              условиям соглашения), AdIndex (пересказ пресс-релиза, нового нет), отчетность
              «Черкизово» за 2022 год — цены сделки нет.
  gd77af086 — Helly Hansen/«Редиг»: RTVI, Retail.ru, Инк., Москвич Mag, Афиша — все пересказ
              «Ведомостей» (уже в src); ЕГРЮЛ (API-ФНС) «Ритейл РЦ» — в src; запись о смене
              участника 29.08.2022, а не 13.09.2022 — правка даты в файле _text.
  g1e61ec63 — JLL/IBC Real Estate: пресс-релиз JLL от 10 марта 2022 года о выделении российского
              бизнеса — в src; ЕГРЮЛ (API-ФНС) «Айбиси Реал Эстейт» — в src.
  g605d8d30 — «Леста»: dev.by (передача 99% Lesta Hong Kong в 2022 году и возврат в 2024 году) — в src;
              ЕГРЮЛ (API-ФНС) ООО «Леста» — в src; иск Генпрокуратуры (dp.ru) — уже в карточке.
  g5019c6ae — Electrolux Professional: пресс-релиз 11 июля 2022 года (cision) — в src; юрлицо
              в России ни API-ФНС, ни поиск не нашли (как и 6 декабря).
  gfb282142 — Jotun/«Литум»: ЕГРЮЛ (API-ФНС) ООО «Литум» — в src; European Coatings/Coatings
              World — поздние покупки «Атомстройкомплекса» (Hempel, PPG), к этой сделке не относятся.
  gd0af0377 — Oerlikon: API-ФНС нашел ООО «Оерликон Рус» и ООО «Оерликон Бальцерс Рус» —
              покупатели Нижанковский (67,5%) и Васильев (32,5%); профилей с ИНН нет, в src
              не ставится — в отчете для владельца. Swissinfo (рус.), wallstreet-online — нового нет.
  g16540a36 — Boreo/YE Russia: годовой отчет Boreo за 2022 год (financialreports.eu) — в src,
              финансы проданного бизнеса; Castrén (второй адрес того же случая) — нового нет;
              API-ФНС «ЮЕ Тех» — АО, акционеров не показывает.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g660f4097', 'gd77af086', 'g1e61ec63', 'g605d8d30', 'g5019c6ae',
         'gfb282142', 'gd0af0377', 'g16540a36']

FIXES = [
    {
        'id': 'g660f4097',
        'field': 'src',
        'old': None,
        'new': ['New Retail', 'https://new-retail.ru/novosti/retail/gruppa_cherkizovo_pereimenuet_biznes_bystrogo_pitaniya_sibylla_vo_vkuson3644/'],
        'quote': 'По условиям соглашения с Atria бренд Sibylla в сделку не вошел, поэтому Группа «Черкизово» искала для проекта другое название.',
        'url': 'https://new-retail.ru/novosti/retail/gruppa_cherkizovo_pereimenuet_biznes_bystrogo_pitaniya_sibylla_vo_vkuson3644/',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); подтверждает условие о бренде (law.terms)',
    },
    {
        'id': 'gd77af086',
        'field': 'src',
        'old': None,
        'new': ['ЕГРЮЛ: история участников ООО «Ритейл РЦ»', 'https://projectcompass.ru/api/companies/g69ccb585/fns'],
        'quote': '2022-08-29 | было: КОМПАНИЯ С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ХЕЛЛИ ХАНСЕН РОССИЯ АС" 100%; КОМПАНИЯ С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ХЕЛЛИ ХАНСЕН РОССИЯ АС" 100% | стало: ООО "РЕДИГ" (ИНН 9702044220) 100%',
        'url': 'https://projectcompass.ru/api/companies/g69ccb585/fns',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); переход 100% по нашему API-ФНС вместо datanewton',
    },
    {
        'id': 'g1e61ec63',
        'field': 'src',
        'old': None,
        'new': ['ЕГРЮЛ: история участников ООО «Айбиси Реал Эстейт»', 'https://projectcompass.ru/api/companies/g7e554284/fns'],
        'quote': '2022-05-17 | было: КОМПАНИЯ "ДЖОНС ЛЭНГ ЛАСАЛЬ ЮРОПИЕН ХОЛДИНГЗ ЛИМИТЕД" 100% | стало: Белова Екатерина Владимировна (ИНН 690309971153) 10%; Бумагин Евгений Валерьевич (ИНН 773127652817) 35%; Ефимов Алексей Сергеевич (ИНН 772772809805) 35%; Казарян Микаэл Нерсесович (ИНН 774320508002) 15%; Кротенков Игорь Андреевич (ИНН 773465111263) 5%',
        'url': 'https://projectcompass.ru/api/companies/g7e554284/fns',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); доли пяти покупателей по нашему API-ФНС',
    },
    {
        'id': 'g1e61ec63',
        'field': 'src',
        'old': None,
        'new': ['JLL — пресс-релиз', 'https://www.jll.com/en-us/newsroom/jll-to-separate-its-domestic-operations-in-Russia'],
        'quote': 'It is with great sadness that we have taken the difficult decision to separate our domestic operations in Russia.',
        'url': 'https://www.jll.com/en-us/newsroom/jll-to-separate-its-domestic-operations-in-Russia',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); первоисточник решения продавца (10 марта 2022 года), на котором стоит eco.context',
    },
    {
        'id': 'g605d8d30',
        'field': 'src',
        'old': None,
        'new': ['ЕГРЮЛ: история участников ООО «Леста»', 'https://projectcompass.ru/api/companies/geafdfc99/fns'],
        'quote': '2022-06-28 | было: ВАРГЕЙМИНГ ГРУП ЛИМИТЕД 100% | стало: Хатажаев Малик Атхамович (ИНН 780605511530) 100%',
        'url': 'https://projectcompass.ru/api/companies/geafdfc99/fns',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); переход 100% по нашему API-ФНС',
    },
    {
        'id': 'g605d8d30',
        'field': 'src',
        'old': None,
        'new': ['dev.by', 'https://devby.io/news/lesta-games-snova-stala-rossiiskoi-byla-kitaiskoi'],
        'quote': 'В сентябре того же года Хатажаев отдал 99% своей доли в российском бизнесе Lesta Hong Kong Limited, которая распоряжалась ими вплоть до текущих изменений.',
        'url': 'https://devby.io/news/lesta-games-snova-stala-rossiiskoi-byla-kitaiskoi',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); судьба доли после сделки: Lesta Hong Kong с сентября 2022 по сентябрь 2024 года',
    },
    {
        'id': 'g5019c6ae',
        'field': 'src',
        'old': None,
        'new': ['Electrolux Professional — пресс-релиз', 'https://news.cision.com/electrolux-professional/r/electrolux-professional-divests-its-operations-in-russia,c3599472'],
        'quote': 'Therefore, we have concluded that a controlled divestment of the Group´s subsidiary in Russia to the local management, is the best way to ensure our continued compliance with sanctions',
        'url': 'https://news.cision.com/electrolux-professional/r/electrolux-professional-divests-its-operations-in-russia,c3599472',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); первоисточник сообщения о продаже (11 июля 2022 года), на котором стоят eco.rationale и eco.val',
    },
    {
        'id': 'gfb282142',
        'field': 'src',
        'old': None,
        'new': ['ЕГРЮЛ: история участников ООО «Литум»', 'https://projectcompass.ru/api/companies/g_litum_tosno_7805360880/fns'],
        'quote': '2022-07-29 | было: КОМПАНИЯ С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ЙОТУН А/С" 100%; КОМПАНИЯ С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ЙОТУН А/С" 100% | стало: ООО "АТОМСТРОЙКОМПЛЕКС-ПРОМЫШЛЕННОСТЬ" (ИНН 6685028781) 100%',
        'url': 'https://projectcompass.ru/api/companies/g_litum_tosno_7805360880/fns',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); переход 100% по нашему API-ФНС',
    },
    {
        'id': 'g16540a36',
        'field': 'src',
        'old': None,
        'new': ['Boreo — годовой отчет за 2022 год', 'https://financialreports.eu/filings/2176019/content'],
        'quote': 'On August 9, 2022, Boreo announced that it had sold its 90% holding in the electronics component distribution business in Russia (YE Russia). The buyers were companies controlled by Mr. Yrjö Pönni, current General Director and 10% shareholder of YE Russia.',
        'url': 'https://financialreports.eu/filings/2176019/content',
        'why': 'месячная дельта 10 декабря 2026 (партия h04); годовой отчет продавца: покупатели и финансы проданного бизнеса',
    },
]
