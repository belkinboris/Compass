# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 11 декабря 2026 (рутина «качество», партия k06), новые источники.

Уровень: month — g06fbafb6, gf1e49a26, g320f3f3f, g31b151e6, g69b41d86, g50abb74d, g82725e96, gedb723c5.

Поиск источников:
  g320f3f3f — «Эксперт» (11 ноября 2026): структуры Чачавы утратили контроль над «О23» — в src;
              retail.ru 10 апреля 2026 — пересказ Интерфакса (уже в src), не взят.
  g50abb74d — Retail.ru (27 ноября 2026): «Лента» завершила интеграцию «О'кей» — в src (дописка в extra не прошла
              проверку чисел старого текста — в отчете); Financial One (итоги III квартала): аналитики о давлении интеграции на маржу — в src.
  Остальные карточки — нового нет (подробно в отчете партии).

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g320f3f3f', 'g50abb74d']

FIXES = [
    {
        'id': 'g320f3f3f',
        'field': 'src',
        'old': None,
        'new': ['Эксперт', 'https://expert.ru/news/struktury-aleksandra-chachavy-poteryali-kontrol-nad-krupneyshim-aktsionerom-ozon'],
        'quote': 'Структуры венчурного инвестора Александра Чачавы утратили контроль над АО «О23», которому принадлежат более 75,6 млн акций Ozon, или 34,95%, сообщила пресс-служба маркетплейса.',
        'url': 'https://expert.ru/news/struktury-aleksandra-chachavy-poteryali-kontrol-nad-krupneyshim-aktsionerom-ozon',
        'why': 'месячная дельта 11 декабря 2026 (партия k06); судьба пакета после сделки: структуры Чачавы утратили контроль над «О23»',
    },
    {
        'id': 'g50abb74d',
        'field': 'src',
        'old': None,
        'new': ['Retail.ru (27.11.2026)', 'https://www.retail.ru/news/gruppa-lenta-zavershila-integratsiyu-gipermarketov-o-key--27-noyabrya-2026-285015/'],
        'quote': 'Торговые точки были интегрированы в информационные системы компании, клиенты — в программу лояльности «Ленты».',
        'url': 'https://www.retail.ru/news/gruppa-lenta-zavershila-integratsiyu-gipermarketov-o-key--27-noyabrya-2026-285015/',
        'why': 'месячная дельта 11 декабря 2026 (партия k06); «Лента» объявила о завершении интеграции купленных гипермаркетов',
    },
    {
        'id': 'g50abb74d',
        'field': 'src',
        'old': None,
        'new': ['Financial One', 'https://fomag.ru/news/lenta-vyruchka-rastet-za-schet-priobreteniy-i-uvelicheniya-trafika-a-integratsiya-novykh-setey-davit/'],
        'quote': 'В «Т-Инвестициях» считают, что рентабельность группы в 2026 году окажется ниже целевого уровня менеджмента в 7%, а положительный эффект от интеграции «Дом Лента» и «О’КЕЙ» проявится не ранее 2027 года.',
        'url': 'https://fomag.ru/news/lenta-vyruchka-rastet-za-schet-priobreteniy-i-uvelicheniya-trafika-a-integratsiya-novykh-setey-davit/',
        'why': 'месячная дельта 11 декабря 2026 (партия k06); оценка аналитиков: интеграция «О’кей» давит на рентабельность «Ленты» в 2026 году',
    },
]
