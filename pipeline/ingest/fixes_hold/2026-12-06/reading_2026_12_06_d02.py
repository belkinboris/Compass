# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 6 декабря 2026 (рутина «качество», партия d02).

Уровень: month — g3e6171f4, g2224523e, g3bda868d, gdf5fb4fe, g889097b8, gbeafddf2, ged24607a, gc23d6f1a.

Поиск источников:
  g3e6171f4 — Stora Enso/«Новопак»: ДП 16.05.2022 (то же, что в src), Packaging Insights (объяснение
              продажи — eco.rationale, src), консультантов не нашлось.
  g2224523e — Imperial Brands: Сноб, New Retail (переименование — уже в карточке), сайт Imperial
              (не скачался), консультантов и решения регулятора нет — ничего нового.
  g3bda868d — Renault/НАМИ: пресс-релиз Renault Group (все одобрения получены — src), Autonews 2025
              (Соколов о цене возвращения Renault — src; дописка в eco.context не прошла проверку чисел
              старого текста — готовой фразой в отчете старшему); консультантов нет.
  gdf5fb4fe — Nissan/НАМИ: пресс-релиз Nissan о завершении (src), Autonews (то же), одобрение
              правительства в выдаче — о перепродаже «АвтоВАЗу», не к этой сделке; Moscow Times — 403.
  g889097b8 — Shell/«Лукойл»: пресс-релиз «Лукойла» о закрытии (src), Law360 (консультантов стороны
              не назвали), Интерфакс 842735 — ничего сверх карточки.
  gbeafddf2 — EDC/«Развитие»: решение ФАС не нашлось; Интерфакс (англ.) 19.05.2022 — состав
              владельцев «Развития» с 18 мая (src; дописка в law.struct — в отчете старшему, не прошла проверку чисел).
  ged24607a — PPF/«Венталл»: Forbes.cz, Seznam Zprávy (подтверждение PPF), New Retail 2025 — арест
              комплекса по иску Генпрокуратуры (src; дописка в extra — в отчете старшему, не прошла проверку чисел).
  gc23d6f1a — Halyk/Москоммерцбанк: пресс-релиз Halyk Bank 22.12.2022 (src), Kursiv; покупатель
              официально так и не раскрыт.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g3e6171f4', 'g2224523e', 'g3bda868d', 'gdf5fb4fe', 'g889097b8', 'gbeafddf2', 'ged24607a', 'gc23d6f1a']


FIXES = [
    {
        'id': 'g3e6171f4',
        'field': 'eco.rationale',
        'old': '—',
        'new': 'Stora Enso объяснила продажу неопределенностью на российском рынке: по ее словам, местные владельцы и местное управление дадут заводам и их работникам более устойчивое будущее.',
        'quote': 'The company says that local ownership and operation will provide a more sustainable long-term solution for these businesses and their respective employees due to uncertainties in the Russian market.',
        'url': 'https://www.packaginginsights.com/news/stora-enso-divests-russian-packaging-plants-to-local-ownership-amid-market-uncertainties.html',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); цель сделки по словам продавца — поле было пустым',
    },
    {
        'id': 'g3e6171f4',
        'field': 'src',
        'old': None,
        'new': ['Packaging Insights', 'https://www.packaginginsights.com/news/stora-enso-divests-russian-packaging-plants-to-local-ownership-amid-market-uncertainties.html'],
        'quote': 'Accordingly, its Lukhovitsy, Arzamas and Balabanovo packaging plants have been divested to local management.',
        'url': 'https://www.packaginginsights.com/news/stora-enso-divests-russian-packaging-plants-to-local-ownership-amid-market-uncertainties.html',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); статья о сделке, из нее — цель сделки',
    },
    {
        'id': 'g3bda868d',
        'field': 'src',
        'old': None,
        'new': ['Renault Group', 'https://media.renaultgroup.com/?p=106589'],
        'quote': 'The closing of these transactions is not subject to any conditions, and all required approvals have been obtained.',
        'url': 'https://media.renaultgroup.com/?p=106589',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); первоисточник: пресс-релиз продавца о сделке',
    },
    {
        'id': 'g3bda868d',
        'field': 'src',
        'old': None,
        'new': ['Autonews', 'https://www.autonews.ru/news/67bdd0549a7947028582bf55'],
        'quote': 'Если французская компания Renault решит обратно выкупить свою долю в АвтоВАЗе, то не сможет это сделать за 1 рубль',
        'url': 'https://www.autonews.ru/news/67bdd0549a7947028582bf55',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); позднее заявление об опционе',
    },
    {
        'id': 'gdf5fb4fe',
        'field': 'src',
        'old': None,
        'new': ['Nissan', 'https://global.nissannews.com/en/releases/221124-00-e'],
        'quote': 'Nissan has formally completed the sale of its Russian legal entity to NAMI, the Central Research and Development Automobile and Engine Institute.',
        'url': 'https://global.nissannews.com/en/releases/221124-00-e',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); первоисточник: сообщение продавца о завершении сделки',
    },
    {
        'id': 'g889097b8',
        'field': 'src',
        'old': None,
        'new': ['Лукойл', 'https://lukoil.com/PressCenter/Pressreleases/Pressrelease/lukoil-completes-acquisition-of-russian-retail'],
        'quote': "The final agreement on acquisition of Shell's Russian retail and lubricants assets was signed in Moscow.",
        'url': 'https://lukoil.com/PressCenter/Pressreleases/Pressrelease/lukoil-completes-acquisition-of-russian-retail',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); первоисточник: сообщение покупателя о закрытии',
    },
    {
        'id': 'gbeafddf2',
        'field': 'src',
        'old': None,
        'new': ['Интерфакс (англ.)', 'https://interfax.com/newsroom/top-stories/79305/'],
        'quote': 'A few days ago, BKE was transferred to the ownership of Razvitie Drilling Company LLC',
        'url': 'https://interfax.com/newsroom/top-stories/79305/',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); состав владельцев покупателя после сделки',
    },
    {
        'id': 'ged24607a',
        'field': 'src',
        'old': None,
        'new': ['New Retail', 'https://new-retail.ru/novosti/retail/byvshiy_sklad_cheshskoy_ppf_v_podmoskove_arestovan_po_resheniyu_suda/'],
        'quote': 'Формально арест наложен на компанию «Инстоун девелопмент», которая в конце 2022 года приобрела логистический парк у PPF.',
        'url': 'https://new-retail.ru/novosti/retail/byvshiy_sklad_cheshskoy_ppf_v_podmoskove_arestovan_po_resheniyu_suda/',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); судьба актива после сделки',
    },
    {
        'id': 'gc23d6f1a',
        'field': 'src',
        'old': None,
        'new': ['Halyk Bank', 'https://halykbank.kz/en/about/press_center/pressrelease/668'],
        'quote': 'announces the sale of 100% shares of JSC CB Moskommertsbank',
        'url': 'https://halykbank.kz/en/about/press_center/pressrelease/668',
        'why': 'месячная дельта 6 декабря 2026 (партия d02); первоисточник: сообщение продавца о продаже',
    },
]
