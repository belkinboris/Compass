# -*- coding: utf-8 -*-
"""Приток 8 декабря 2026: статья АБН о переходе «Ланты» к АО «Плаза Групп» пришла
в очередь второй карточкой (g9d24e5d4) той же сделки — привязана источником к
gb276639b, повтор снят drop_pending.py."""

FIXES = [{'id': 'gb276639b',
  'field': 'src',
  'old': None,
  'new': ['АБН', 'https://abn.agency/2026/12/07/kompaniya-iz-lenoblasti-stala-oficzialnym-vladelczem-naczionalizirovannoj-tambovskoj-lanty/'],
  'quote': 'Смена собственника зарегистрирована в ЕГРЮЛ 4 декабря 2026 года',
  'why': 'еще один источник закрытия: запись в ЕГРЮЛ 4 декабря, владелец покупателя'}]
