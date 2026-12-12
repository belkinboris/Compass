# -*- coding: utf-8 -*-
"""Приток 12 декабря 2026, правка после второго чтения: IXcellerate (g9ee462fd).
Запись британского реестра о контролирующем акционере IXcellerate Limited стояла в тексте карточки
без источника в `src` — добавлен сам реестр (страница лежит в сырье за день)."""
FIXES = [
 {'id': 'g9ee462fd', 'field': 'src', 'old': None,
  'new': ['Companies House (британский реестр компаний)',
          'https://find-and-update.company-information.service.gov.uk/company/07265372/persons-with-significant-control'],
  'quote': 'The Goldman Sachs Group Inc. Active Correspondence address 200 West Steet, New York, United States, 10282 '
           'Notified on 20 November 2021',
  'why': 'лицо со значительным контролем у IXcellerate Limited: более 25%, но не более 50% акций и голосов'},
]
