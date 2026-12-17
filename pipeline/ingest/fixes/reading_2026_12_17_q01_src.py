# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 17 декабря 2026 (рутина «качество», партия q01), новые источники.

Карточки: week — g35a99cfa (ЛСР / здание на Большой Садовой), g58971980 (Sinopec / НИПИГАЗ);
month — gbb89fc13, gbb23f0bb, gcdfb645f, g4290fc7a, g42fbeaf2, g9b48b9ac.

Новые источники:
  g58971980 — АК&М 9 декабря (4,355% капитала, смена юрисдикции без смены владельца) и Russia's Pivot
              to Asia (санкции США с июля 2023 года). О заключении сделки после распоряжения не сообщалось.
  gcdfb645f — ЕГРЮЛ через наш API-ФНС (ИНН 6726007776): 17.11.2026 100% от Попова к «Группе Логика Молока».
  g4290fc7a — Профиль 7 декабря и Коммерсантъ 25 ноября: пакеты Крюкова, Демина, Мельникова 27 ноября
              проданы «Технологиям недвижимости» и «Атону»; итогов переговоров Альфа-банка нет.
Без новых источников: g35a99cfa (Москвич Mag и Новострой-М — пересказы Ведомостей), gbb89fc13,
  gbb23f0bb, g42fbeaf2, g9b48b9ac.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g58971980', 'gcdfb645f', 'g4290fc7a']

FIXES = [{'id': 'g58971980',
  'field': 'src',
  'old': None,
  'new': ['АК&М',
          'https://www.akm.ru/news/v_putin_razreshil_gonkongskoy_strukture_sinopec_vykupit_5_golosuyushchikh_aktsiy_nipigazpererabotki/'],
  'quote': 'Таким образом, Sinopec переводит принадлежащий ей пакет российского актива из европейской '
           'юрисдикции (Кипр) в дружественную азиатскую юрисдикцию (Гонконг) без изменения конечного '
           'бенефициара.',
  'url': 'https://www.akm.ru/news/v_putin_razreshil_gonkongskoy_strukture_sinopec_vykupit_5_golosuyushchikh_aktsiy_nipigazpererabotki/',
  'why': 'недельная дельта 17 декабря 2026 (партия q01): AK&M 9 декабря 2026 — пакет 4,355% уставного '
         'капитала, смена юрисдикции без смены конечного владельца'},
 {'id': 'g58971980',
  'field': 'src',
  'old': None,
  'new': ["Russia's Pivot to Asia",
          'https://russiaspivottoasia.com/russian/sinopec-pereoformila-44-nipigaza-s-kipra-na-gonkong/'],
  'quote': 'Великобритания внесла в санкционный список «СИБУР Холдинг» и принадлежащую его акционерам '
           '«НИПИгазпереработку» (с июля 2023 года компания находится и под санкциями США).',
  'url': 'https://russiaspivottoasia.com/russian/sinopec-pereoformila-44-nipigaza-s-kipra-na-gonkong/',
  'why': 'недельная дельта 17 декабря 2026 (партия q01): НИПИГАЗ под санкциями США с июля 2023 года (в прозу '
         'не записано: дописка к eco.context с числами через FIXES не проходит)'},
 {'id': 'gcdfb645f',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «Роял Кейк»',
          'https://projectcompass.ru/api/companies/g867fbb6d/fns'],
  'quote': '2026-11-17 | было: Попов Андрей Николаевич (ИНН 772125976363) 100% | стало: ООО "ГРУППА ЛОГИКА '
           'МОЛОКА" (ИНН 1655498011) 100%',
  'url': 'https://projectcompass.ru/api/companies/g867fbb6d/fns',
  'why': 'месячная дельта 17 декабря 2026 (партия q01): переход 100% по нашему API-ФНС вместо datanewton'},
 {'id': 'g4290fc7a',
  'field': 'src',
  'old': None,
  'new': ['Профиль',
          'https://profile.ru/news/economy/sovet-direktorov-ciana-rekomendoval-akcioneram-prinyat-ofertu-t-tehnologij-1932300/'],
  'quote': 'Интересно, что 27 ноября "Циан" объявил об изменении состава основных акционеров. Структуры '
           'Дмитрия Крюкова (32,99%), LBVF Investments Ltd (7,16%) и MM Asia Invest Limited (6,24%) '
           'полностью вышли из капитала компании. ООО "Технологии недвижимости" Левана Назарова и '
           'инвестгруппа "АТОН Холдинг" купили 21,97% и 21,41% акций соответственно.',
  'url': 'https://profile.ru/news/economy/sovet-direktorov-ciana-rekomendoval-akcioneram-prinyat-ofertu-t-tehnologij-1932300/',
  'why': 'месячная дельта 17 декабря 2026 (партия q01): пакеты Крюкова, Демина и Мельникова, на которые '
         'рассчитывал банк, 27 ноября ушли «Технологиям недвижимости» и «Атону» (факт — в extra, файл '
         '_text)'},
 {'id': 'g4290fc7a',
  'field': 'src',
  'old': None,
  'new': ['Коммерсантъ', 'https://kommersant.ru/doc/9130653'],
  'quote': 'Ранее “Ъ” писал об интересе к покупке доли в ЦИАН от Альфа-банка.',
  'url': 'https://kommersant.ru/doc/9130653',
  'why': 'месячная дельта 17 декабря 2026 (партия q01): Коммерсантъ 25 ноября 2026 о покупке пакета Леваном '
         'Назаровым связывает ее с интересом Альфа-банка'}]
