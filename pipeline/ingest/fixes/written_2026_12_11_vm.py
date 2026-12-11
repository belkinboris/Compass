# -*- coding: utf-8 -*-
"""Тексты карточек за 2026-12-11, написанные по фактам (write_card.py, WRITING_BRIEF.md).

Карточки: gb8e42aa0, g758cbc3f, g5a625326, gcce4a133, g9f87ccde, g348802f3. Запуск: python3 pipeline/ingest/review.py --write
"""

CARDS = ['gb8e42aa0', 'g758cbc3f', 'g5a625326', 'gcce4a133', 'g9f87ccde', 'g348802f3']

FIXES = [{'id': 'gb8e42aa0',
  'field': 'eco.share',
  'old': '—',
  'new': 'Активы АО «Останкинский мясоперерабатывающий комбинат»: завод в Москве и два '
         'животноводческих комплекса.',
  'quote': 'претендентов на активы АО «Останкинский мясоперерабатывающий комбинат» (ОМПК; ГК '
           '«Останкино») … Компания занимается мясопереработкой и полуфабрикатами. У нее есть '
           'завод в Москве на 365 тыс. тонн в год, два животноводческих комплекса в Московской и '
           'Смоленской областях. … В портфеле примерно 100 брендов, в том числе «Останкино» и '
           '«Папа может».',
  'why': 'текст написан по фактам 5, 6 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.val',
  'old': '—',
  'new': 'Цену стороны не называли. По одним неофициальным данным, бизнес стоит 50–60 млрд ₽, по '
         'другим — 40–50 млрд ₽. Раньше заявленная стоимость комбината тоже составляла 50–60 млрд '
         '₽; Иван Пешков из BGP Capital тогда называл ее завышенной и оценивал рыночную цену в '
         '35–40 млрд ₽. Ярослав Кабаков из «Финама» считает справедливой оценку 35–45 млрд ₽.',
  'quote': 'переговоры о покупке бизнеса ГК «Останкино» (бренд «Папа может») стоимостью 50–60 млрд '
           'руб. … Источник “Ъ” оценивает ГК «Останкино» в 40–50 млрд руб. … Двое собеседников “Ъ” '
           'также указывают, что заявленная стоимость ОМПК составляет 50–60 млрд руб. Руководитель '
           'департамента M&A BGP инвесткомпании Capital Иван Пешков называет показатель завышенным '
           'и оценивает текущую рыночную цену актива в 35–40 млрд руб. … Директор по стратегии ФГ '
           '« Финам » Ярослав Кабаков говорит, что считает более справедливой оценку «Останкино» в '
           'диапазоне 35-45 млрд руб.',
  'why': 'текст написан по фактам 12, 13, 14, 15 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.target_fin',
  'old': '—',
  'new': 'Выручка АО «ОМПК» в 2024 году, по данным СПАРК, выросла на 25,39%, до 79,66 млрд ₽, '
         'чистая прибыль — на 10,81%, до 4,03 млрд ₽. В 2025 году выручка увеличилась на 13,9%, до '
         '90,76 млрд ₽, а чистая прибыль снизилась на треть, до 2,98 млрд ₽.\n'
         '\n'
         'Комбинат в 2025 году произвел 81 тыс. т свинины на убой и занял 16-е место среди '
         'производителей, по данным Национального союза свиноводов.',
  'quote': 'Выручка АО ОМПК в 2025 году увеличилась на 13,9% год к году, до 90,76 млрд руб. Чистая '
           'прибыль сократилась на треть, до 2,98 млрд руб. … Согласно СПАРК, выручка комбината в '
           '2024 году увеличилась на 25,39% год к году, до 79,66 млрд руб., чистая прибыль — на '
           '10,81%, до 4,03 млрд руб. … Согласно подсчетам Национального союза свиноводов, в 2025 '
           'году ОМПК занял 16-е место среди российских производителей свинины на убой, выпустив '
           '81 тыс. тонн.',
  'why': 'текст написан по фактам 20, 21, 22 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.fin_context',
  'old': None,
  'new': 'Чистый долг «Черкизово», по оценке Ярослава Кабакова из «Финама», превышает 130 млрд ₽. '
         'Финансирование покупки увеличит долговую нагрузку группы.',
  'quote': 'чистый долг « Черкизово » уже превышает 130 млрд руб., поэтому финансирование сделки '
           'увеличит долговую нагрузку и стоимость капитала',
  'why': 'текст написан по фактам 23 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.rationale',
  'old': '—',
  'new': 'Константин Корнеев из «Ринкон менеджмент» видит у «Черкизово» две задачи: расширить сбыт '
         'своего мясного сырья внутри группы и усилить влияние на рыночные цены. По словам '
         'консультанта по M&A Ивана Пешкова, комбинат загружает собственным мясом половину '
         'мощностей и поэтому интересен покупателям с большим объемом сырья, а «Черкизово» к ним '
         'относится.\n'
         '\n'
         'Ярослав Кабаков из «Финама» связывает ценность сделки с объединением сырья, логистики и '
         'закупок и с брендами в федеральных сетях; дополнительно он ожидает роста загрузки '
         'мощностей и снижения операционных расходов. По неофициальным данным, объединенная '
         'компания получит долю на полке федеральной розницы, недостижимую для конкурентов, а '
         'портфель брендов «Останкино» — один из сильнейших.',
  'quote': 'У компании один из сильнейших портфелей брендов в стране, и теоретическое его '
           'объединение с «Черкизово» или другим подобным игроком приведет к созданию бизнеса, чья '
           'доля на полке федеральной розницы будет недосягаемой для конкурентов. … Консультант по '
           'M&A Иван Пешков называет ОМПК сильным игроком с ограниченной сырьевой базой: своим '
           'мясом компания загружает только половину мощностей. Актив, по его словам, может быть '
           'интересен как раз игрокам с большим объемом сырья. «Черкизово» теоретически подходит, '
           'выступая в том числе заметным поставщиком на рынок мяса. … «Поэтому интеграция '
           '“Останкино” в агрохолдинг позволяет “ Черкизово ” решить две задачи. Во-первых, '
           'расширить сбыт мясосырья внутри своей вертикальной интеграции. Во-вторых, повысить '
           'свою значимость как игрока, влияющего на рыночные цены», — прокомментировал Корнеев « '
           'Агроинвестору ». … Главная ценность сделки для « Черкизово » заключается в синергии: '
           'доступ к сырьевой базе позволит снизить себестоимость и зависимость от внешних '
           'поставщиков, объединение логистики и закупок даст экономию на масштабе, а портфель '
           'брендов «Останкино» и «Папа может» усилит позиции в федеральных торговых сетях, уверен '
           'Кабаков. … «Дополнительный эффект возможен за счет повышения загрузки производственных '
           'мощностей и оптимизации операционных расходов», — прокомментировал Кабаков « '
           'Агроинвестору ».',
  'why': 'текст написан по фактам 24, 25, 26, 27, 28 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.context',
  'old': '—',
  'new': 'ОМПК выпускает мясные продукты и полуфабрикаты примерно под 100 брендами, среди которых '
         '«Останкино» и «Папа может». Мощность московского завода — 365 тыс. т в год, '
         'животноводческие комплексы находятся в Московской и Смоленской областях.\n'
         '\n'
         'Комбинат продается с 2017 года. Первым претендентом была CP Group: сделку с CP Foods '
         'оценивали в $150 млн, и стороны не договорились из-за оценки. Позже претендентами были '
         '«Таврос», структуры Искандара Махмудова, «Марафон», ГАП «Ресурс», «Мираторг» и '
         'Агрокомплекс имени Ткачева. По неофициальным данным, продажа затянулась из-за '
         'разногласий внутри компании и завышенной стоимости.\n'
         '\n'
         'Переговоры, по неофициальным данным, шли весь 2026 год, и актив изучили почти все '
         'крупные компании. Менеджменту комбината запрещено обсуждать продажу. По другим '
         'неофициальным данным, о сделке объявят в ближайшие дни.\n'
         '\n'
         'Группа «Черкизово» создана в 2005 году, ее выручка за 2025 год выросла на 11,4%, до 289 '
         'млрд ₽. Основные владельцы, по раскрытию 2024 года, — Сергей и Евгений Михайловы. У '
         'группы 15 птицеводческих и 20 свиноводческих комплексов, 13 комбикормовых заводов, 14 '
         'элеваторов, 13 предприятий переработки, 41 склад и 367 тыс. га. Экспорт курятины '
         '«Черкизово» в январе–июне 2026 года снизился на 10% из-за ограничений Китая.\n'
         '\n'
         'Розничные продажи колбас и копченостей в январе–сентябре 2026 года, по данным NTech, '
         'выросли на 0,8% в натуральном выражении и на 6,2% в деньгах. Продажи нарезки колбасы '
         'увеличились на 13,9%. Потребление колбасы в России в 2025 году, по данным Росстата, '
         'составило 10,5 кг на человека. По словам Константина Корнеева из «Ринкон менеджмент», '
         'ниша колбас не растет, на нее давят готовые блюда.\n'
         '\n'
         'В «Infoline-Аналитике» называют условия для сделок непростыми: финансирование дорогое, у '
         'собственников «Русагро» и «Эфко» проблемы, потребление снижается, конкуренция растет. '
         'Сделки в отрасли проходят с дисконтом, но у «Останкино» дисконта, вероятно, нет.',
  'quote': 'Группа «Черкизово» создана в 2005 году после объединения АПК «Черкизовский» и АПК '
           '«Михайловский». Она занимает шестую позицию в рейтинге российских производителей '
           'продуктов питания и напитков Infoline. Выручка группы в 2025 году выросла на 11,4%, до '
           '289 млрд руб. Основными владельцами бизнеса, согласно раскрытию 2024 года, считаются '
           'Сергей и Евгений Михайловы. … В портфеле «Черкизово» 15 птицеводческих комплексов, 13 '
           'комбикормовых заводов, 20 свиноводческих комплексов, 14 элеваторов, 13 предприятий '
           'переработки, предприятие по производству индейки и 41 склад. Земельный банк — 367 тыс. '
           'га. … Компания занимается мясопереработкой и полуфабрикатами. У нее есть завод в '
           'Москве на 365 тыс. тонн в год, два животноводческих комплекса в Московской и '
           'Смоленской областях. … В портфеле примерно 100 брендов, в том числе «Останкино» и '
           '«Папа может». … Один из собеседников “Ъ” на инвестрынке говорит, что переговоры между '
           'сторонами шли весь год. Другой источник “Ъ” также отмечает, что покупку актива '
           'рассматривали практически все крупные игроки. … Telegram-канал «Беспощадный пиарщик» с '
           'формулировкой «нам прислали инсайд» сообщил, что о сделке будет объявлено в ближайшие '
           'дни. … Собеседник “Ъ” на инвестиционном рынке отмечает, что менеджменту компании '
           'запрещено обсуждать перспективы ее продажи. Он не исключает, что это связано с '
           'опасениями относительно ужесточения политики торговых сетей. … Переговоры о продаже '
           'ОМПК идут с 2017 года. Тогда претендентом считались структуры тайской CP Group. Затем '
           'в числе потенциальных покупателей фигурировали агрохолдинг «Таврос», структуры '
           'экс-президента УГМК Искандара Махмудова, инвестгруппа «Марафон», ГАП «Ресурс», '
           '«Мираторг» и Агрокомплекс им. Н. И. Ткачева. … Один из источников “Ъ” связывает '
           'длительный срок продажи бизнеса «Останкино» с разногласиями внутри самой компании, '
           'другой — с завышенной стоимостью. … Тогда сумма возможной сделки оценивали в $150 млн, '
           'по сообщению источника “Ъ”, знакомого с ходом переговоров, именно из-за такой оценки '
           'стороны не смогли договориться. … В «Infoline-Аналитике» отмечают, что общая '
           'конъюнктура рынка остается непростой для сделок. Сказываются сложность привлечения '
           'финансирования и его высокая стоимость, общая неопределенность в контексте проблем '
           'собственников «Русагро» и ГК «Эфко», снижение потребления и высокая конкуренция в '
           'сегменте, перечисляют в компании. Сделки заключаются, но, по мнению экспертов '
           '«Infoline-Аналитики», в основном с активами, предполагающими дисконт. В случае с '
           '«Останкино», вероятно, об этом речи нет. … Согласно NTech, в январе—сентябре 2026 года '
           'совокупные продажи копченостей, колбас, сосисок, сарделек и нарезки в рознице в '
           'натуральном выражении выросли на 0,8% год к году, в деньгах — на 6,2%. Хотя внутри '
           'категории спрос перераспределяется: например, натуральные продажи только нарезки '
           'колбасы за первые девять месяцев прибавили 13,9% год к году. … 10,5 килограмма в год '
           'составило среднее потребление колбасы в России в 2025 году, по данным Росстата. … В '
           'январе—июне 2026 года компания столкнулась с падением экспорта курятины на 10% из-за '
           'ограничений со стороны китайских властей. … сама ниша — производство колбас — не '
           'демонстрирует активного роста. Предприятие работает на «статичном» рынке, к тому же '
           'испытывает серьезную конкуренцию со стороны сегмента готовых блюд',
  'why': 'текст написан по фактам 3, 4, 6, 16, 18, 19, 29, 30, 31, 32, 33, 34, 35, 36 '
         '(WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'law.struct',
  'old': '—',
  'new': 'Сделка не заключена: «Черкизово», по неофициальным данным, ведет переговоры о покупке '
         'бизнеса группы «Останкино» и входит в число основных претендентов. Стороны переговоры не '
         'подтверждали: «Черкизово» отказалось комментировать сделки M&A, ОМПК на запрос не '
         'ответил.\n'
         '\n'
         'Единственный акционер АО «ОМПК», по ЕГРЮЛ, — АО УК «ОМПК». Акционеры управляющей '
         'компании в реестре не видны; при ее создании в 2017 году акционером было ЗАО '
         '«Абсолют-Инвест». Собственником комбината считается его основатель Михаил Попов.',
  'quote': 'переговоры о покупке бизнеса ГК «Останкино» (бренд «Папа может») стоимостью 50–60 млрд '
           'руб. ведет группа «Черкизово» … Группа «Черкизово», похоже, стала одним из ключевых '
           'претендентов на активы АО «Останкинский мясоперерабатывающий комбинат» (ОМПК; ГК '
           '«Останкино»). … Собственником бизнеса считается Михаил Попов. … Бенефициаром компании '
           'считается ее основатель Михаил Попов. … Участники сейчас: АО УК "ОМПК" (ИНН '
           '9715309040) … 2017-11-22 | было: — | стало: ЗАО "АБСОЛЮТ-ИНВЕСТ" (ИНН 7709050780) … В '
           'пресс-службе «Черкизово» отказались комментировать возможные сделки M&A. В ОМПК “Ъ” '
           'оперативно не ответили.',
  'why': 'текст написан по фактам 1, 2, 8, 9, 10, 11, 17 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'extra',
  'old': None,
  'new': 'Сделка не заключена, стороны переговоры не подтверждали. При выручке комбината 90,76 '
         'млрд ₽ за 2025 год и неофициальной оценке 40–50 млрд ₽ покупателем может стать группа с '
         'чистым долгом выше 130 млрд ₽.',
  'quote': 'Источник “Ъ” оценивает ГК «Останкино» в 40–50 млрд руб. … В пресс-службе «Черкизово» '
           'отказались комментировать возможные сделки M&A. В ОМПК “Ъ” оперативно не ответили. … '
           'Выручка АО ОМПК в 2025 году увеличилась на 13,9% год к году, до 90,76 млрд руб. Чистая '
           'прибыль сократилась на треть, до 2,98 млрд руб. … чистый долг « Черкизово » уже '
           'превышает 130 млрд руб., поэтому финансирование сделки увеличит долговую нагрузку и '
           'стоимость капитала',
  'why': 'текст написан по фактам 13, 17, 20, 23 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'eco.share',
  'old': '—',
  'new': '100% капитала Fieldwood Mexico B.V.',
  'quote': 'Grupo Carso informa el cierre de la adquisición del 100% de Fieldwood Mexico B.V. y, '
           'en consecuencia, de Fieldwood Energy E&P México, S. de R.L. de C.V. … adquiera el 100% '
           'del capital social de su subsidiaria Fieldwood Mexico B.V., quien a su vez es titular '
           'de manera directa e indirecta del 100% del capital social de, (i) Fieldwood Energy de '
           'México, S. de R.L. de C.V., y (ii) Fieldwood Energy E&P México, S. de R.L. de C.V. (“ '
           'Fieldwood México ”) (la “ Transacción ”).',
  'why': 'текст написан по фактам 5, 11 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'eco.val',
  'old': '—',
  'new': 'Цена сделки — $600 млн. Январское соглашение 2026 года предусматривало $270 млн за 100% '
         'капитала и обязательство покупателя погасить долг компании перед ЛУКОЙЛом на $330 млн; '
         'суммы и порядок оплаты подлежали корректировке при закрытии.\n'
         '\n'
         'ЛУКОЙЛ заплатил за этот актив больше, чем получил при продаже. В феврале 2022 года он '
         'купил 50% проекта за $685 млн: $435 млн и около $250 млн расходов продавца с 1 января '
         '2021 года. По другим данным, покупка обошлась ЛУКОЙЛу в $700 млн.',
  'quote': 'El monto de la Transacción asciende a US$600 Millones de Dólares, de los cuales US$525 '
           'Millones se pagaron al cierre, y U$75 millones son pagaderos en 12 meses. … Ciudad de '
           'México, a 19 de enero de 2026. - Grupo Carso, S.A.B. de C.V. (“ Grupo Carso ”) (BMV: '
           'GCARSO), informa al público inversionista que el día de hoy suscribió, a través de su '
           'subsidiaria Zamajal, S.A. de C.V., un acuerdo vinculante con Lukoil International '
           'Upstream Holding B.V. y Lukoil International Holding GMBH (en su conjunto “ Lukoil ”) '
           '… El precio de compra por el 100% del capital social de la Sociedad es de EUA$270 '
           'millones además de asumir la obligación de pagar una deuda de la sociedad de EUA$330 '
           'millones con el propio Lukoil como vendedor. Dichas cifras y condiciones de pago están '
           'sujetas a ajustes de cierre de acuerdo a las condiciones del contrato. … Согласно '
           'соглашению, Grupo Carso приобретет 100% акций Fieldwood Mexico за $270 млн, а также '
           'погасит долг Fieldwood с материнской компанией на сумму $330 млн, говорится в '
           'заявлении группы, которое приводит издание. … «ЛУКОЙЛ» приобрел свою долю в феврале '
           '2022 года за $700 млн. … Общая сумма покупки составила 600 миллионов долларов. Из них '
           '525 миллионов уже выплачены, оставшиеся 75 миллионов подлежат выплате в течение года. '
           '… The Mexico purchase price, including debt, falls below the $685mn Lukoil paid US '
           'independent Fieldwood Energy for the 50% Contract Area 4 stake in July 2021. … MOSCOW. '
           'Feb 25 (Interfax) - PJSC Lukoil has closed a deal to acquire a 50% operator stake in '
           'the Block 4 project in Mexico by purchasing a holding that owns the operator company, '
           'Lukoil said in a statement. Lukoil received approval for the agreement from the '
           'Mexican authorities on February 3. The deal totaled $435 million plus actual expenses '
           'of around $250 million incurred from January 1, 2021, to the closing date. … Lukoil '
           'has acquired a 50% stake in the asset from US independent Fieldwood Energy, which '
           'filed for US bankruptcy protection in August 2020, for $685 million. The original deal '
           'was priced at $435 million; the additional $250 million is related to expenditures '
           'Fieldwood incurred since 1 January 2021.',
  'why': 'текст написан по фактам 3, 9, 13, 22, 27, 32, 55, 62, 64 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'eco.target_fin',
  'old': '—',
  'new': 'Добыча по контракту составляла в среднем 20 тыс. барр. в сутки в 2022 году, 12,2 тыс. в '
         '2023 году и 9,8 тыс. в 2024 году. По отчету Grupo Carso за III квартал 2026 года, добыча '
         'Ichalkil и Pokoch — около 15 тыс. барр. в сутки. На дату закрытия сделки работали 7 '
         'добывающих скважин, к III кварталу 2027 года планируется девять. Прогноз добычи к 2033 '
         'году — 110 тыс. барр. н. э. в сутки.\n'
         '\n'
         'Доказанные запасы, по данным Fieldwood Energy, составляют 670,7 млн барр. н. э.; '
         'извлекаемые запасы Ichalkil и Pokoch оценивались в 564 млн барр. н. э., более 80% из них '
         '— нефть. Накопленная добыча на конец 2025 года — более 26,8 млн барр. н. э., частные '
         'инвестиции в проект на конец 2025 года — более $2,383 млрд. План разработки рассчитан до '
         '2041 года.',
  'quote': 'Los campos Ichalkil & Pokoch son campos de petróleo y gas ubicados en aguas someras, a '
           'aproximadamente 80 km de la costa de Campeche, con tirantes de agua de 30 a 45 metros '
           'y pozos de alrededor de 6,000 metros de profundidad. A la fecha se cuenta con 7 pozos '
           'productores, de los cuales 3 fueron incorporados en el último trimestre a través de la '
           'infraestructura instalada. … на месторождениях сейчас работает семь добывающих '
           'скважин, а к третьему кварталу 2027 года их число планируется увеличить до девяти. '
           'Согласно прогнозам разработки, к 2033 году добыча на Ichalkil и Pokoch может достичь '
           '110 тыс. барр. нефтяного эквивалента в сутки. Согласно данным FieldWood Energy, '
           'доказанные запасы месторождений оцениваются в 670,7 млн барр. нефтяного эквивалента. '
           'План разработки рассчитан до 2041 года. … Fieldwood Mexico владеет 50% в '
           'месторождениях Ichalkil и Pokoch на шельфе Мексиканского залива с извлекаемыми '
           'запасами 564 млн барр. н.э., более 80% — нефть. … En su reporte financiero del tercer '
           'trimestre de 2026, Grupo Carso informó que Ichalkil y Pokoch alcanzaron una producción '
           'aproximada de 15 mil barriles diarios tras la reincorporación de pozos y la '
           'reanudación de trabajos de reparación y perforación. … Las estimaciones para ambos '
           'campos apuntan a alcanzar un máximo de 110,000 barriles diarios de petróleo crudo '
           'equivalente hacia 2033. Asimismo, se espera contar con un total de nueve pozos '
           'operativos para el tercer trimestre de 2027. Las reservas probadas para estos campos '
           'ascienden a 670.7 millones de barriles de petróleo crudo equivalente , de acuerdo con '
           'Fieldwood Energy. … Al cierre de 2025 la producción acumulada superaba los 26.8 '
           'millones de barriles de petróleo crudo equivalente, dentro de un plan de recuperación '
           'de largo plazo hasta 2041 estimado en alrededor de 406.9 millones de barriles de crudo '
           'y 404.9 mil millones de pies cúbicos de gas . La inversión privada desde que se puso '
           'en marcha el proyecto y hasta el cierre de 2025 ascendía a más de 2,383 millones de '
           'dólares . … en 2022, el contrato petrolero correspondiente a esta área produjo un '
           'promedio de 20 mil barriles diarios, sin embargo, disminuyó su productividad en 2023 '
           '(12.2 mil barriles diarios) y en 2024 (9.8 mil barriles diarios).',
  'why': 'текст написан по фактам 8, 21, 26, 36, 38, 39, 59 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'eco.rationale',
  'old': '—',
  'new': 'Grupo Carso объясняет покупку намерением закрепить за собой мажоритарное и операторское '
         'участие в месторождении.',
  'quote': 'Con esta transacción Grupo Carso, a través de su subsidiaria Zamajal consolida su '
           'participación mayoritaria y operativa en dicho campo, reafirmando su compromiso en el '
           'sector de extracción de hidrocarburos en México.',
  'why': 'текст написан по фактам 17 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'eco.context',
  'old': '—',
  'new': 'Fieldwood Mexico — оператор и владелец 50% участия в месторождениях нефти и газа '
         'Ichalkil и Pokoch на мелководье у побережья штата Кампече: площадь около 58 кв. км, '
         'глубина моря 30–45 м. Контракт о разделе продукции CNH-R01-L02-A4/2015 подписан с '
         'Национальной комиссией по углеводородам 7 января 2016 года на 25 лет с продлением до '
         'десяти лет. Вторые 50% принадлежат Mx Dlta NRG 1 (прежнее название — Petrobal Upstream '
         'Delta 1), покупку которой Grupo Carso через Zamajal оформила 20 июня 2024 года.\n'
         '\n'
         'ЛУКОЙЛ договорился о покупке своей доли 5 июля 2021 года и закрыл сделку 25 февраля 2022 '
         'года; продавцом была американская Fieldwood Energy, с августа 2020 года находившаяся в '
         'банкротстве. В октябре 2025 года США и Великобритания ввели санкции против ЛУКОЙЛа, '
         'после чего он объявил, что намерен продать зарубежные активы. По словам финансового '
         'директора Grupo Carso Артуро Спиндолы, санкции мешали работе месторождений: часть '
         'американских и британских подрядчиков не могла оказывать услуги компаниям с российским '
         'капиталом. По квартальному отчету Grupo Carso, в I квартале 2026 года добыча снизилась '
         'из-за блокировок OFAC.',
  'quote': 'Fieldwood México es la entidad “operadora” y titular del 50% de participación en los '
           'campos Ichalkil & Pokoch ubicados en aguas someras con una superficie aproximada de 58 '
           'km2 frente a la costa de Campeche, al amparo del contrato CNH-R01-L02-A4/2015 para la '
           'exploración y extracción de hidrocarburos bajo la modalidad de producción compartida. '
           '… Los campos Ichalkil & Pokoch son campos de petróleo y gas ubicados en aguas someras, '
           'a aproximadamente 80 km de la costa de Campeche, con tirantes de agua de 30 a 45 '
           'metros y pozos de alrededor de 6,000 metros de profundidad. A la fecha se cuenta con 7 '
           'pozos productores, de los cuales 3 fueron incorporados en el último trimestre a través '
           'de la infraestructura instalada. … El 7 de enero de 2016, el gobierno de México a '
           'través de la Comisión Nacional de Hidrocarburos, suscribió el contrato '
           'CNH-R01-L02-A4/2015 con el consorcio integrado por Fieldwood Energy E&P México, S. de '
           'R.L. de C.V., como socio operador, y Petrobal Upstream Delta 1, S.A. de C.V. (ahora Mx '
           'Dlta NRG 1, S.A. de C.V.), como socio financiero … formalizó la adquisición de '
           'Petrobal Upstream Delta 1, S.A. de C.V. (ahora Mx Dlta NRG 1, S.A. de C.V.), titular '
           'del otro 50% de participación en el Área Contractual 4. … США и Великобритания ввели '
           'санкции в отношении "ЛУКОЙЛа" в октябре 2025 года. После этого НК объявила о намерении '
           'продать свои зарубежные активы, которыми владела Lukoil International GmbH (LIG). … '
           '"ЛУКОЙЛ" купил 50% Fieldwood в феврале 2022 года за $700 млн. Соглашение о разделе '
           'продукции по проекту, подписанное в 2016 году, рассчитано на 25 лет и предполагает '
           'возможность его продления на срок до десяти лет. … Arturo Spíndola , director de '
           'Finanzas de Grupo Carso, explicó que la única condición pendiente para cerrar la '
           'operación es la autorización de la Oficina de Control de Activos Extranjeros (OFAC) … '
           '“Solo estamos en espera de ciertas autorizaciones, en particular de la autoridad '
           'americana, que es la que más preocupa por las condiciones de ser una empresa rusa con '
           'todas las restricciones que esto tiene”, señaló el directivo. … Spíndola explicó que '
           'las sanciones internacionales han complicado la operación de los campos, ya que '
           'algunos contratistas estadounidenses y británicos no pueden prestar servicios a '
           'empresas vinculadas con capital ruso. … Carso informó que el nivel de producción en '
           'los yacimientos marinos Ichalkil y Pokoch disminuyó en el primer trimestre del año, '
           '“dados algunos bloqueos de la OFAC por la sanción a la compañía operadora dueña en 50% '
           'de Fieldwood, subsidiaria de Lukoil”. … MOSCOW. Feb 25 (Interfax) - PJSC Lukoil has '
           'closed a deal to acquire a 50% operator stake in the Block 4 project in Mexico by '
           'purchasing a holding that owns the operator company, Lukoil said in a statement. '
           'Lukoil received approval for the agreement from the Mexican authorities on February 3. '
           'The deal totaled $435 million plus actual expenses of around $250 million incurred '
           'from January 1, 2021, to the closing date. … Lukoil has acquired a 50% stake in the '
           'asset from US independent Fieldwood Energy, which filed for US bankruptcy protection '
           'in August 2020, for $685 million. The original deal was priced at $435 million; the '
           'additional $250 million is related to expenditures Fieldwood incurred since 1 January '
           '2021. … Москва. 5 июля. INTERFAX.RU - "ЛУКОЙЛ" заключил соглашение о приобретении '
           '50%-ной операторской доли участия в проекте Блок 4 в Мексике путем покупки холдинговой '
           'компании, владеющей компанией-оператором. Сумма сделки составляет $435 млн плюс '
           'фактически понесенные в 2021 году расходы по состоянию на дату закрытия сделки, '
           'сообщает "ЛУКОЙЛ". … El 50% restante de participación corresponde a Mx Dlta NRG 1, '
           'S.A. de C.V., cuya adquisición formalizó Grupo Carso, a través de Zamajal, el 20 de '
           'junio de 2024. … espera la autorización de OFAC para la compra total de la subsidiaria '
           'de Lukoil, Fieldwood Energy, con el fin de que Zamajal sea la dueña del 100% del '
           'bloque 4 donde se ubican los yacimientos, misma que se encuentra en trámite desde '
           'enero de 2026. La Secretaría de Energía y la Comisión Nacional Antinonopolio de México '
           'ya emitieron las autorizaciones correspondientes.',
  'why': 'текст написан по фактам 6, 8, 15, 16, 41, 43, 44, 46, 50, 62, 64, 66, 7, 47 '
         '(WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'law.struct',
  'old': '—',
  'new': 'Zamajal, в которой Grupo Carso принадлежит 79%, купила 100% капитала Fieldwood Mexico '
         'B.V. у двух компаний ЛУКОЙЛа — Lukoil International Upstream Holding B.V. и Lukoil '
         'International Holding GMBH. Fieldwood Mexico B.V. прямо и косвенно владеет 100% двух '
         'мексиканских компаний: Fieldwood Energy de México, S. de R.L. de C.V. и оператора '
         'проекта Fieldwood Energy E&P México, S. de R.L. de C.V. Обязывающее соглашение было '
         'подписано 19 января 2026 года, сделка закрыта 10 декабря 2026 года после выполнения всех '
         'отлагательных условий.\n'
         '\n'
         'Проект работает по соглашению о разделе продукции: государство сохраняет в ней долю, '
         'поэтому 100% Fieldwood не означают 100% добытых углеводородов.',
  'quote': 'Ciudad de México, a 10 de diciembre de 2026. - Grupo Carso, S.A.B. de C.V. (“ Grupo '
           'Carso ”) (BMV: GCARSO), en seguimiento al evento relevante publicado el 19 de enero '
           'del presente año, informa al público inversionista que, habiéndose cumplido la '
           'totalidad de las condiciones suspensivas a las que se sujetó el cierre de la '
           'transacción, su subsidiaria Zamajal, S.A. de C.V., (“ Zamajal ”) consumó la '
           'adquisición del 100% de Fieldwood México, a través de la compra a Lukoil International '
           '(la “ Transacción ”). … Ciudad de México, a 10 de diciembre de 2026. … En virtud de lo '
           'anterior, a partir de esta fecha Zamajal consolida el 100% del proyecto … Ciudad de '
           'México, a 19 de enero de 2026. - Grupo Carso, S.A.B. de C.V. (“ Grupo Carso ”) (BMV: '
           'GCARSO), informa al público inversionista que el día de hoy suscribió, a través de su '
           'subsidiaria Zamajal, S.A. de C.V., un acuerdo vinculante con Lukoil International '
           'Upstream Holding B.V. y Lukoil International Holding GMBH (en su conjunto “ Lukoil ”) '
           '… un acuerdo vinculante con Lukoil International Upstream Holding B.V. y Lukoil '
           'International Holding GMBH (en su conjunto “ Lukoil ”) … adquiera el 100% del capital '
           'social de su subsidiaria Fieldwood Mexico B.V., quien a su vez es titular de manera '
           'directa e indirecta del 100% del capital social de, (i) Fieldwood Energy de México, S. '
           'de R.L. de C.V., y (ii) Fieldwood Energy E&P México, S. de R.L. de C.V. (“ Fieldwood '
           'México ”) (la “ Transacción ”). … Grupo Carso a través de su filial Zamajal, de la '
           'cual es titular del 79% de su participación accionaria … El proyecto opera bajo un '
           'contrato de producción compartida, en el que el Estado conserva una participación en '
           'los beneficios económicos de la extracción. Por ello, la adquisición del 100 por '
           'ciento de Fieldwood no significa que Grupo Carso reciba la totalidad de los '
           'hidrocarburos extraídos.',
  'why': 'текст написан по фактам 1, 2, 9, 10, 11, 12, 37 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'law.appr',
  'old': '—',
  'new': 'Сделку разрешили Национальная антимонопольная комиссия Мексики (CNA), Минэнерго Мексики '
         'и OFAC Минфина США, который выдал прямое специальное разрешение. Мексиканские разрешения '
         'были получены к концу октября 2026 года, заявка в OFAC рассматривалась с января 2026 '
         'года. До закрытия сделки месторождения работали по генеральной лицензии OFAC.',
  'quote': 'Entre las condiciones suspensivas cumplidas se encuentra la obtención de la totalidad '
           'de las autorizaciones gubernamentales y corporativas requeridas, incluyendo, (i) las '
           'autorizaciones de México (de la Comisión Nacional Antimonopolio (CNA) y de la '
           'Secretaría de Energía) y, (ii) la autorización expresa y específica por parte de la '
           'Oficina de Control de Activos Extranjeros (OFAC) del Departamento del Tesoro de los '
           'Estados Unidos de América. … La consumación de la Transacción está sujeta al '
           'cumplimiento de ciertas condiciones, entre ellas, la obtención de, (i) las '
           'autorizaciones regulatorias correspondientes en México (incluyendo sin limitar de la '
           'Comisión Nacional Antimonopolio (CNA) y de la Secretaría de Energía) y, (ii) en '
           'especial de la autorización expresa y específica de la Transacción por parte de la '
           'Oficina de Control de Activos Extranjeros (OFAC) de los Estados Unidos de América … '
           'espera la autorización de OFAC para la compra total de la subsidiaria de Lukoil, '
           'Fieldwood Energy, con el fin de que Zamajal sea la dueña del 100% del bloque 4 donde '
           'se ubican los yacimientos, misma que se encuentra en trámite desde enero de 2026. La '
           'Secretaría de Energía y la Comisión Nacional Antinonopolio de México ya emitieron las '
           'autorizaciones correspondientes. … aún requiere la autorización definitiva de la OFAC, '
           'la oficina del Tesoro estadounidense que sancionó a la petrolera rusa en octubre de '
           '2025. De acuerdo con el reporte trimestral, emitido el lunes 26 de octubre, en México, '
           'la Secretaría de Energía y la Comisión Nacional Antimonopolio ya dieron su aval . '
           'Mientras tanto, los campos operan con una licencia general de OFAC .',
  'why': 'текст написан по фактам 4, 14, 47, 49 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'law.terms',
  'old': '—',
  'new': 'Zamajal уплатила $525 млн при закрытии сделки, оставшиеся $75 млн должна уплатить через '
         '12 месяцев.',
  'quote': 'El monto de la Transacción asciende a US$600 Millones de Dólares, de los cuales US$525 '
           'Millones se pagaron al cierre, y U$75 millones son pagaderos en 12 meses.',
  'why': 'текст написан по фактам 3 (WRITING_BRIEF.md)'},
 {'id': 'g758cbc3f',
  'field': 'extra',
  'old': None,
  'new': 'По сообщению Grupo Carso, она получила полный контроль над Ichalkil и Pokoch: вторые 50% '
         'проекта компания купила в июне 2024 года. Минфин США согласует каждую сделку с '
         'зарубежными активами ЛУКОЙЛа отдельно; Gunvor и Carlyle Group разрешения OFAC не '
         'получили.',
  'quote': 'Мексиканская Grupo Carso миллиардера Карлоса Слима завершила покупку у ЛУКОЙЛа '
           'компании Fieldwood Mexico, сообщила группа Carso, передает Industry & Energy Magazine. '
           '… Остальные 50% Grupo Carso приобрела в июне 2024 года через компанию MX DLTA NRG 1. … '
           'Минфин США ежемесячно выпускает лицензию, разрешающую потенциальным покупателям вести '
           'переговоры о покупке зарубежных активов российской компании, однако все сделки должны '
           'быть согласованы им. Так, OFAC не выдал разрешения трейдеру Gunvor, а также '
           'американскому фонду Carlyle Group.',
  'why': 'текст написан по фактам 18, 23, 42 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.share',
  'old': '—',
  'new': '100% долей в ООО «Кириши Леспром»',
  'quote': 'ООО "КИРИШИ ЛЕСПРОМ", ИНН 4708008438, ОГРН 1024701482145, Действующее … 2026-12-04 | '
           'было: Беленький Юрий Иванович (ИНН 781300024244) 100% | стало: ООО "СЕТНОВО" (ИНН '
           '5306006224) 100%',
  'why': 'текст написан по фактам 13, 19 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.val',
  'old': '—',
  'new': 'Цена не раскрывалась, стороны сделку не комментировали. По неофициальным оценкам, она '
         'могла составить 15–30 млн ₽ или быть символической: компания в тяжелом финансовом '
         'состоянии и несет обязательства.',
  'quote': 'Учитывая тяжелое финансовое состояние компании и ее совокупные обязательства на конец '
           'года, эксперты не исключают, что стоимость приобретения долей могла быть весьма '
           'невысокой (15–30 млн рублей), вплоть до символической суммы. … В ООО «Сетново» на '
           'вопросы «Ъ Северо-Запад» не ответили. В ООО «Кириши Леспром» комментарий на момент '
           'публикации не предоставили.',
  'why': 'текст написан по фактам 24, 25 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.target_fin',
  'old': '—',
  'new': 'Выручка «Кириши Леспром» за 2025 год — 51,3 млн ₽, чистый убыток — 11 млн ₽. По данным '
         'СПАРК, компания не получает прибыли с 2022 года.',
  'quote': 'Согласно «СПАРК-Интерфакс» , фирма не приносит прибыли с 2022 года. Прошлогодняя '
           'выручка компании составила 51,3 млн рублей при чистом убытке 11 млн. … Выручка '
           'компании в 2025 году составила 51,3 млн рублей при чистом убытке 11 млн рублей.',
  'why': 'текст написан по фактам 26, 27 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.fin_context',
  'old': None,
  'new': 'Покупатель по отчетности за 2025 год убыточен: у ООО «Сетново» выручка 3,59 млрд ₽ и '
         'чистый убыток 138 млн ₽. У второго завода группы, ООО «Сетлес», выручка за 2025 год — '
         '3,61 млрд ₽, чистый убыток — 65 млн ₽.',
  'quote': 'Выручка ООО «Сетново» за 2025 год составила 3,59 млрд рублей, чистый убыток — 138 млн '
           'рублей. ООО «Сетлес» за тот же период получило чистый убыток 65 млн рублей при выручке '
           '3,61 млрд. … Ранее ГК «Сентово» входила в финско-шведский холдинг Stora Enso. В 2022 '
           'году лесопильные заводы ООО «Сетново» (Новгородская область) и ООО «Сетлес» (Карелия) '
           'перешли под контроль местного менеджмента.',
  'why': 'текст написан по фактам 28, 37 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.rationale',
  'old': '—',
  'new': 'Группа «Сетново» расширяет свою лесосырьевую базу на Северо-Западе и усиливает '
         'вертикальную интеграцию — так объясняет покупку Бурмистров («Infoline-Аналитика»). '
         'Главной ценностью компании он называет права долгосрочной аренды лесных участков. Вместе '
         'с купленным ранее «Кириши лес» покупка, по его оценке, даст эффект в Ленинградской '
         'области: общая техника, транспортные плечи, централизация закупок, ремонта и управления. '
         'Деревообработка группы получит стабильную загрузку и будет меньше зависеть от рынка '
         'круглого леса.\n'
         '\n'
         'Косарева («ВМТ Консалт») считает такую покупку самым дешевым способом получить новую '
         'лесосеку для покупателя, у которого есть лесопилки.',
  'quote': 'Приобретение «Кириши Леспром» — вполне логичное продолжение стратегии «Сетново Групп» '
           'по расширению собственной лесосырьевой базы на Северо-Западе и повышению степени '
           'вертикальной интеграции бизнеса, говорит гендиректор «Infoline-Аналитики» Михаил '
           'Бурмистров. … Основную ценность при приобретении ООО «Кириши Леспром» для '
           'стратегического инвестора, на взгляд эксперта, представляют права долгосрочной аренды '
           'лесных участков. … С учетом ранее купленного актива «Кириши лес» у группы есть хорошие '
           'возможности для повышения экономической эффективности лесозаготовки в Ленобласти за '
           'счет более интенсивного использования техники, оптимизации транспортных плеч, '
           'централизации закупок, ремонтных и управленческих функций. Кроме того, расширение '
           'собственной ресурсной базы позволяет повысить стабильность загрузки '
           'деревообрабатывающих мощностей и снизить зависимость от конъюнктуры рынка круглых '
           'лесоматериалов. … Для покупателя с лесопилками это самый дешевый способ '
           'масштабироваться и получить новую лесосеку в актив.',
  'why': 'текст написан по фактам 29, 31, 32, 33 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'eco.context',
  'old': '—',
  'new': '«Кириши Леспром» заготавливает и продает круглый лес в Киришском лесничестве '
         'Ленинградской области: в долгосрочной аренде 35 тыс. га, заготовка, по данным компании, '
         'около 100 тыс. куб. м в год, базы в поселках Пчевжа и Будогощь. Лес у нее покупают '
         '«Сильвамо Корпорейшн Рус», Выборгская лесопромышленная корпорация и «Невский ламинат», '
         'на экспорт он идет в Индию, Израиль, Пакистан, Кувейт и ОАЭ. Компания основана в 1998 '
         'году на базе Киришского леспромхоза и раньше называлась ООО «Шарья».\n'
         '\n'
         'Юрий Беленький, ректор Санкт-Петербургского лесотехнического университета в 2015–2020 '
         'годах, владел компанией с 2022 года; в разные годы она переходила от него к гендиректору '
         'Дмитрию Баранцу и обратно.\n'
         '\n'
         'Местный менеджмент получил группу «Сетново» в 2022 году, когда из нее вышла Stora Enso: '
         'это два завода, ООО «Сетново» в Новгородской области и ООО «Сетлес» в Карелии. ООО '
         '«Сетново» принадлежит ООО «Сетново Групп», которым в равных долях владеют Андрей Плохов '
         'и Михаил Полин. Группа также стала собственником ООО «Рунко Групп» из Runko Group, а в '
         'декабре 2026 года «Рунко Групп» и его дочернее ООО «Кириши лес» были присоединены к ООО '
         '«Сетново»; в остальных компаниях Runko собственники прежние.',
  'quote': 'ООО "СЕТНОВО", ИНН 5306006224, ОГРН 1025301987039, Действующее || Участники сейчас: '
           'ООО "СЕТНОВО ГРУПП" (ИНН 1000000436) 100% || 2022-07-06 | было: ПАО "СТОРА ЭНСО ОЮЙ" '
           '100% | стало: ООО "СЕТНОВО ГРУПП" (ИНН 1000000436) 100% … владельцами компаний в '
           'равных долях являются Андрей Плохов и Михаил Полин … 2022-08-08 | было: Гомон Денис '
           'Юрьевич (ИНН 235209755945) 100% | стало: Беленький Юрий Иванович (ИНН 781300024244) '
           '100% … зарегистрировано в марте 1998 года предпринимателем Юрием Беленьким (в '
           '2015-2020 годах - ректор Санкт-Петербургского лесотехнического университета, также '
           'известен как Лесотехническая академия). В разные годы предприятие переходило от '
           'Беленького генеральному директору Дмитрию Баранцу и обратно. … по покупке фирмы '
           '«Кириши Леспром», занимающейся лесозаготовкой и реализацией круглых лесоматериалов в '
           'Киришском лесничестве (Ленобласть), где долгосрочно арендует 35 тыс. га … Годовой '
           'объем лесозаготовки, по собственным данным компании, составляет около 100 тыс. куб. м '
           'древесины в год. Производственные базы предприятия расположены в поселках Пчевжа и '
           'Будогощь. … основными покупателями продукции компании «Кириши Леспром» на внутреннем '
           'рынке являются «Сильвамо Корпорейшн Рус», «Выборгская лесопромышленная корпорация», '
           '«Невский ламинат» и др., на внешнем — Индия, Израиль, Пакистан, Кувейт и ОАЭ … ООО '
           '«Кириши Леспром» (ранее ООО «Шарья») основано в 1998 году на базе Киришского '
           'леспромхоза. … В прошлом году холдинг вошел в капитал крупного игрока ГК Runko Group, '
           'став собственником его головной компании — ООО «Рунко Групп». В декабре 2026 года в '
           'процессе реорганизации ООО «Рунко Групп» и ее дочерняя компания ООО «Кириши лес» были '
           'присоединены к ООО «Сетново». В других предприятиях Runko Group — ООО «ЛесЭкспо», ООО '
           '«Траст лес», ООО «Прогресс», ООО «ТЛЗ» — собственники остались прежние. … 2026-12-03 | '
           'Завершение реорганизации юридического лица в форме присоединения к нему другого '
           'юридического лица (других юридических лиц) … Ранее ГК «Сентово» входила в '
           'финско-шведский холдинг Stora Enso. В 2022 году лесопильные заводы ООО «Сетново» '
           '(Новгородская область) и ООО «Сетлес» (Карелия) перешли под контроль местного '
           'менеджмента. … 2016-09-01 | было: Гомон Алина Юрьевна (ИНН 781301699521) 100% | стало: '
           'Баранец Дмитрий Васильевич (ИНН 471702069917) 100% || 2020-09-25 | было: Баранец '
           'Дмитрий Васильевич (ИНН 471702069917) 100% | стало: Гомон Денис Юрьевич (ИНН '
           '235209755945) 100%',
  'why': 'текст написан по фактам 4, 7, 11, 12, 14, 15, 16, 17, 35, 36, 37, 39 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'law.struct',
  'old': '—',
  'new': 'ООО «Сетново» купило 100% долей общества у Юрия Беленького. По пояснению Косаревой («ВМТ '
         'Консалт»), при покупке долей лесные участки остаются в аренде у компании, поэтому '
         'выигрывать их на торгах новому владельцу не приходится.',
  'quote': '2026-12-04 | было: Беленький Юрий Иванович (ИНН 781300024244) 100% | стало: ООО '
           '"СЕТНОВО" (ИНН 5306006224) 100% … До продажи компании ГК «Сентово» 100% долей '
           'принадлежало Юрию Беленькому. … С ним соглашается управляющий партнер агентства «ВМТ '
           'Консалт» Екатерина Косарева, отмечая, что по законодательству право заготовки '
           'арендатора переходит к новому собственнику компании автоматически и покупать участок '
           'через аукцион не нужно.',
  'why': 'текст написан по фактам 2, 9, 19, 34 (WRITING_BRIEF.md)'},
 {'id': 'g5a625326',
  'field': 'extra',
  'old': None,
  'new': 'Вместе с долями убыточного лесозаготовителя группа «Сетново» получила 35 тыс. га '
         'арендованного леса в Ленинградской области; по пояснению Косаревой («ВМТ Консалт»), '
         'торги за участки при такой покупке не нужны. В декабре 2026 года к ООО «Сетново» '
         'присоединено и ООО «Кириши лес».',
  'quote': 'по покупке фирмы «Кириши Леспром», занимающейся лесозаготовкой и реализацией круглых '
           'лесоматериалов в Киришском лесничестве (Ленобласть), где долгосрочно арендует 35 тыс. '
           'га … Согласно «СПАРК-Интерфакс» , фирма не приносит прибыли с 2022 года. Прошлогодняя '
           'выручка компании составила 51,3 млн рублей при чистом убытке 11 млн. … С ним '
           'соглашается управляющий партнер агентства «ВМТ Консалт» Екатерина Косарева, отмечая, '
           'что по законодательству право заготовки арендатора переходит к новому собственнику '
           'компании автоматически и покупать участок через аукцион не нужно. … В прошлом году '
           'холдинг вошел в капитал крупного игрока ГК Runko Group, став собственником его '
           'головной компании — ООО «Рунко Групп». В декабре 2026 года в процессе реорганизации '
           'ООО «Рунко Групп» и ее дочерняя компания ООО «Кириши лес» были присоединены к ООО '
           '«Сетново». В других предприятиях Runko Group — ООО «ЛесЭкспо», ООО «Траст лес», ООО '
           '«Прогресс», ООО «ТЛЗ» — собственники остались прежние.',
  'why': 'текст написан по фактам 14, 26, 34, 35 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'eco.share',
  'old': '—',
  'new': 'Акции российских эмитентов, лежащие в основе 30 прекращенных программ депозитарных '
         'расписок BNY. В перечне: «Газпром», «Газпром нефть», «Норникель», «Полюс», '
         '«Сургутнефтегаз», ВТБ, «Интер РАО», «Россети», ФСК, «Русгидро», «Мосэнерго», «Энел '
         'Россия», «Черкизово», ПИК и Приморское морское пароходство.',
  'quote': 'The Bank of New York Mellon (“BNY”), as depositary for the following terminated '
           'Depositary Receipt (“DR”) programs of Russian-incorporated issuers, recently entered '
           'into definitive agreements to sell the shares underlying each of these terminated DR '
           'programs in accordance with the terms of each of the relevant Deposit Agreement(s) and '
           'pursuant to OFAC authorization: DR Name - CUSIP - Underlying ISIN - PJSC Cherkizovo '
           'Group – Rule 144A 164145104 RU000A0JL4R1 - PJSC Cherkizovo Group – Reg S 164145203 '
           'RU000A0JL4R1 - Enel Russia – Reg S 29268L109 RU000A0F5UN3 - Federal Grid Company – '
           'Rule 144A 313354102 RU000A0JPNN9 - Federal Grid Company – Reg S 313354201 RU000A0JPNN9 '
           '- PJSC Gazprom 368287207 RU0007661625 - PJSC Gazprom – Rule 144A 368287108 '
           'RU0007661625 - Gazprom Neft PJSC 36829G107 RU0009062467 PJSC - Inter RAO UES – Rule '
           '144A 48335N105 RU000A0JPNM1 PJSC - Inter RAO UES – Reg S 45835N204 RU000A0JPNM1 - '
           'Mosenergo 037376308 RU0008958863 Mosenergo – Rule 144A 61954Q100 RU0008958863 - '
           'Mosenergo – Reg S 61954Q209 RU0008958863 - PJSC MMC Norilsk Nickel 55315J102 '
           'RU0007288411 - PJSC PIK Group – Rule 144A 69338N107 RU000A0JP7J7 - PJSC PIK Group – '
           'Reg S 69338N206 RU000A0JP7J7 - PJSC Polyus 73181P102 RU000A0JNAA8 - PJSC Polyus – Rule '
           '144A 73181M109 RU000A0JNAA8 - PJSC Polyus – Reg S 73181M117 RU000A0JNAA8 - Primorsk '
           'Shipping Corporation 741625107 RU0009084487 - PJSC Rosseti – Rule 144A - Ordinary '
           '69343X108 RU000A0JPNN9 - PJSC Rosseti – Reg S - Ordinary 69343X207 RU000A0JPNN9 - PJSC '
           'Rosseti – Rule 144A - Preferred 69343X306 RU000A0JPNN9 - PJSC Rosseti – Reg S - '
           'Preferred 69343X405 RU000A0JPNN9 - RusHydro 782183404 RU000A0JPKH7 - RusHydro – Rule '
           '144A 782183503 RU000A0JPKH7 - Surgutneftegas PJSC - Common 868861204 RU0008926258 - '
           'Surgutneftegas PJSC – Preferred 868861105 RU0009029524 - JSC VTB Bank – Rule 144A '
           '46630Q103 RU000A0JP5V6 JSC - VTB Bank – Reg S 46630Q202 RU000A0JP5V6 … Всего в '
           'уведомлении перечислены 30 выпусков, включая расписки на акции «Газпрома», «Газпром '
           'нефти», «Норникеля», «Полюса», «Сургутнефтегаза», ВТБ, «Интер РАО», «Черкизово», '
           '«Россетей», «РусГидро». … to sell the shares underlying each of these terminated DR '
           'programs',
  'why': 'текст написан по фактам 8, 9, 14 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'eco.val',
  'old': '—',
  'new': 'Цена сделок и выплата на одну расписку не раскрывались. Заместитель гендиректора '
         '«Финама» Дмитрий Леснов оценивает стоимость пакета в несколько сотен миллиардов рублей; '
         'это оценка эксперта, а не цена сделки. Юрист АБ NSP Глеб Бойко ожидает дисконт до 70% к '
         'цене на Мосбирже.',
  'quote': 'Цена сделки, размер выплаты на одну расписку и имя покупателя пока не раскрываются. … '
           'Заместитель гендиректора «Финама» Дмитрий Леснов уверен, что внебиржевая сделка на '
           'котировки не повлияет, поскольку права переходят напрямую, минуя биржевой стакан. '
           'Стоимость пакета, по его оценке, может составлять несколько сотен миллиардов рублей. … '
           'Юрист адвокатского бюро NSP Глеб Бойко также оценивает возможный дисконт в 70% … '
           'Эксперты ждут повторения сценария летней продажи акций «Сбера» и «Роснефти» от '
           'JPMorgan с дисконтом до 70% к цене на Мосбирже',
  'why': 'текст написан по фактам 13, 15, 16, 18 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'eco.rationale',
  'old': '—',
  'new': 'BNY закрывает историю с российскими расписками. Держатели, которые не успели '
         'конвертировать расписки, вернут часть вложений.',
  'quote': 'Американский The Bank of New York Mellon (BNY) закрывает многолетнюю историю с '
           'российскими депозитарными расписками || Для инвесторов, которые не успели '
           'конвертировать расписки, это шанс вернуть часть вложений, но, скорее всего, в заметно '
           'меньшем объеме.',
  'why': 'текст написан по фактам 34 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'eco.context',
  'old': '—',
  'new': 'Закон № 114-ФЗ в апреле 2022 года обязал российские компании прекратить обращение '
         'расписок за рубежом. BNY запустил программу конвертации в 2022 году примерно для 20 '
         'компаний, возобновил ее в 2024 году и проводил операции до 20 сентября 2024 года; часть '
         'инвесторов не смогла конвертировать расписки из-за санкционных и инфраструктурных '
         'ограничений, и базовые акции остались у депозитария.\n'
         '\n'
         'Летом 2026 года JPMorgan продал акции «Сбера» с дисконтом 70% и акции «Роснефти» с '
         'дисконтом, по одним данным, более 56%, по другим — почти 60%; BNY до декабря 2026 года '
         'не продавал ни одной российской программы.\n'
         '\n'
         'Если новому владельцу позволят продать акции на российском рынке, на котировки отдельных '
         'компаний позднее может начать давить избыток предложения, считает Олег Абелев из '
         '«Риком-Траста».',
  'quote': 'из-за санкционных и инфраструктурных ограничений часть инвесторов не смогла провести '
           'конвертацию. В таких случаях базовые акции оставались у банков-депозитариев, которые '
           'теперь могут продавать их и распределять выручку между держателями расписок. … '
           'Опрошенные эксперты полагают, что схема повторит операции депозитария JPMorgan летом '
           '2026 года. В июне акции «Сбера» продали с дисконтом 70% к реальной стоимости, позднее '
           'бумаги «Роснефти» ушли со скидкой более 56%. … JPMorgan — летом 2026 года с акциями '
           '«Сбера », которые были проданы с дисконтом 70%, и акциями «Роснефти» , дисконт по '
           'которым составил почти 60% … The Bank of New York Mellon в 2022 году запускал '
           'программу конвертации российских депозитарных расписок на акции, которые торговались '
           'на биржах РФ. Всего было включено около 20 компаний. В 2024 году программа была '
           'возобновлена, и транзакции можно было совершать до 20 сентября 2024 года. … Начальник '
           'аналитического отдела «Риком-Траст» Олег Абелев считает продажу отложенным фактором '
           'давления, итог которого зависит от того, разрешат ли покупателю перепродавать бумаги в '
           'России. … эксперты допустили, что на российском рынке может возникнуть навес '
           'предложения, из-за чего котировки отдельных компаний могут оказаться под давлением … В '
           'апреле 2022 года вступил в силу закон № 114-ФЗ, который обязал российские компании '
           'прекратить обращение депозитарных расписок на свои ценные бумаги на иностранных '
           'площадках. … But as of today, BNYM did not sell any of its Russian programs, in '
           'contrast to JPM.',
  'why': 'текст написан по фактам 35, 36, 37, 38, 39, 40, 42, 43 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'law.struct',
  'old': '—',
  'new': 'BNY подписал окончательные соглашения отдельно по каждой из 30 прекращенных программ и '
         'сообщил об этом клиентам 3 декабря 2026 года; продажа идет по условиям депозитарных '
         'соглашений каждой программы. Сделки не закрыты, покупатель не назван. По словам '
         'заместителя гендиректора «Финама» Дмитрия Леснова, сделка внебиржевая: права на акции '
         'переходят напрямую, минуя биржевой стакан.',
  'quote': 'Такое сообщение для клиентов появилось на сайте депозитария банка 3 декабря, обратили '
           'внимание «РБК Инвестиции». … Об этом пишут «РБК инвестиции» со ссылкой на сообщение '
           'депозитария от 3 декабря 2026 года. Он заключил соглашения о продаже акций, лежащих в '
           'основе 30 прекращенных программ расписок. … recently entered into definitive '
           'agreements to sell the shares underlying each of these terminated DR programs … Пока '
           'речь идет лишь о заключении договоров, а не о завершении сделок. … Информация о '
           'покупателе также не раскрывается. … in accordance with the terms of each of the '
           'relevant Deposit Agreement(s) and pursuant to OFAC authorization … внебиржевая сделка '
           'на котировки не повлияет, поскольку права переходят напрямую, минуя биржевой стакан',
  'why': 'текст написан по фактам 3, 4, 5, 6, 12, 21, 22 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'law.appr',
  'old': '—',
  'new': 'BNY продает акции по разрешению OFAC. Чтобы закрыть сделки, BNY еще нужно оформить '
         'документы, получить разрешения регуляторов и выполнить обычные для таких продаж условия. '
         'Юрист NSP Глеб Бойко считает, что нужны разрешения и российских регуляторов; получены ли '
         'они, не сказано. Ирина Ротачкова из BGP Litigation полагает, что без отдельного согласия '
         'Банка России покупатель не сможет свободно продавать эти акции на российских торгах: '
         'такое согласие ему понадобится.',
  'quote': 'pursuant to OFAC authorization … Закрытие сделок зависит от выполнения стандартных '
           'условий, оформления документов и получения необходимых регуляторных разрешений, '
           'включая согласование OFAC. … напоминает, что для продажи потребуются разрешения не '
           'только американских, но и российских регуляторов … Ротачкова добавляет, что вывод '
           'акций на российские торги ограничен и потребует отдельного одобрения Банка России.',
  'why': 'текст написан по фактам 24, 26, 28, 30 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'law.terms',
  'old': '—',
  'new': 'Деньги получат те, у кого остались неконвертированные расписки: BNY планирует после '
         'закрытия сделок выплатить им вырученное от продажи акций, удержав свои комиссии и '
         'расходы. На выплаты повлияют законы, которые применяются к программам, и то, как прошла '
         'принудительная и автоматическая конвертация расписок.',
  'quote': 'После закрытия расчетов BNY распределит выручку между держателями расписок за вычетом '
           'комиссий и иных расходов. … После закрытия сделок BNY планирует распределить между '
           'держателями оставшихся расписок выручку от продажи акций за вычетом комиссий и иных '
           'расходов, отмечается в сообщении. … Распределение средств также будет зависеть от '
           'применимого законодательства и последствий принудительной и автоматической конвертации '
           'расписок. … После завершения сделок BNY планирует распределить чистую выручку между '
           'держателями расписок за вычетом предусмотренных комиссий и расходов.',
  'why': 'текст написан по фактам 19, 20, 32, 33 (WRITING_BRIEF.md)'},
 {'id': 'gcce4a133',
  'field': 'extra',
  'old': None,
  'new': 'Для перепродажи акций на российском рынке покупателю могут понадобиться отдельные '
         'разрешения российских регуляторов, и они вправе ограничить продажу. Citibank параллельно '
         'ликвидировал акции под расписками «Лукойла» и получил разрешения в России; ожидается '
         'выплата около 30% цены акций на Мосбирже, по оценке EAHCISS.',
  'quote': 'для их последующей реализации на российском рынке могут потребоваться отдельные '
           'разрешения российских регуляторов, которые вправе установить ограничения на продажу '
           'бумаг … Lukoil also confirmed this transaction was allowed under the depositary '
           'receipts agreement for the Lukoil ADR program and that relevant permissions were '
           'obtained in Russia. This confirms that Citibank has liquidated the shares underlying '
           'Lukoil depositary receipts. || EAHCISS expects the cash distribution to amount to '
           'approximately 30% of the value of Lukoil shares on the MOEX (Moscow stock exchange).',
  'why': 'текст написан по фактам 31, 44 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.share',
  'old': '—',
  'new': '75% в проекте «Западная Курна — 2» в Ираке. ЛУКОЙЛ — оператор проекта, остальные 25% '
         'принадлежат иракской North Oil Company.',
  'quote': 'продал долю в проекте «Западная Курна — 2» в Ираке американской … имел статус '
           'оператора в проекте, у компании была доля в 75%. … Проект разрабатывается на основе '
           'сервисного контракта, подписанного российским "ЛУКОЙЛом" в январе 2010 года. … '
           'Иракской госкомпании North Oil Company в проекте принадлежит 25%. … Также "ЛУКОЙЛ" '
           'получает вознаграждение в размере своей доли (75%) от причитающихся участникам проекта '
           '$1,15 за каждый добытый баррель нефти и платит налог на прибыль. … Lukoil holds a 75% '
           'stake, while Iraq’s state-owned North Oil Company owns 25%.',
  'why': 'текст написан по фактам 2, 4, 17, 28 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.rationale',
  'old': '—',
  'new': 'ЛУКОЙЛ выходит из проекта после санкций США: они были введены в октябре 2025 года, и '
         'компания объявила форс-мажор по контракту.',
  'quote': 'В октябре 2025 года «ЛУКОЙЛ» попал под санкции США. Через несколько месяцев иракская '
           'госкомпания Basra Oil Company подписала с Chevron предварительное соглашение о '
           'принципах передачи управления проектом «Западная Курна — 2». … После введения в '
           'октябре 2025 года британских и американских санкций НК "ЛУКОЙЛ" объявила форс-мажор по '
           'контракту на Западной Курне-2.',
  'why': 'текст написан по фактам 6, 18 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.context',
  'old': '—',
  'new': 'На «Западной Курне — 2» добывается 460 тыс. баррелей нефти в сутки, а всего из '
         'месторождения можно было извлечь около 14 млрд баррелей. ЛУКОЙЛ работает на нем по '
         'сервисному контракту с января 2010 года и получает вознаграждение $1,15 за баррель в '
         'размере своей доли 75%.\n'
         '\n'
         'Остальные зарубежные активы ЛУКОЙЛ продает иначе. LUKOIL International GmbH покупает '
         'консорциум Боэли, и эта сделка тоже требует одобрения OFAC. В декабре Grupo Carso с '
         'разрешением OFAC купила Fieldwood Mexico за $600 млн.',
  'quote': 'Его начальные извлекаемые запасы — 14 млрд баррелей нефти. Добыча — 460 тыс. баррелей '
           'в сутки. … Проект разрабатывается на основе сервисного контракта, подписанного '
           'российским "ЛУКОЙЛом" в январе 2010 года. … Иракской госкомпании North Oil Company в '
           'проекте принадлежит 25%. … Также "ЛУКОЙЛ" получает вознаграждение в размере своей доли '
           '(75%) от причитающихся участникам проекта $1,15 за каждый добытый баррель нефти и '
           'платит налог на прибыль. … West Qurna-2 has initial recoverable reserves of about 14 '
           'billion barrels. … Консорциум во главе с Eldridge Тодда Боэли заключил соглашение о '
           'приобретении LUKOIL International GmbH (LIG), объединяющую зарубежные активы ЛУКОЙЛа, '
           'сообщила Eldridge. … Сделка подлежит одобрению Управлением по контролю за иностранными '
           'активами (OFAC) Минфина США, ее завершение зависит от нескольких условий, в том числе '
           'due diligence. … вне периметра сделки с американским консорциумом Тодда Боэли идут на '
           'заблокированные счета, сообщил журналистам основатель российской компании Вагит '
           'Алекперов. … Сумма сделки составила $600 млн.',
  'why': 'текст написан по фактам 5, 17, 19, 29, 11 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.struct',
  'old': '—',
  'new': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом Боэли '
         'по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.',
  'quote': 'В соглашение включены казахстанские активы, в том числе Карачаганак и Тенгиз, но '
           'исключены КТК и Западная Курна-2 в Ираке. … Ранее Basra Oil и российский "ЛУКОЙЛ" '
           'заключили договор об урегулировании, предусматривающий временную передачу контракта '
           'иракской компании и нормализацию всех финансовых обязательств между сторонами. … Кроме '
           'того, было подписано рамочное соглашение между Basra Oil, "ЛУКОЙЛом" и Chevron, '
           'которое позволяет временно передать контракт иракской стороне. … Basra Oil после '
           'завершения переговоров и согласования условий нового контракта впоследствии передаст '
           'его американской компании. Это соглашение гарантирует Chevron исключительные права на '
           'ведение переговоров в течение одного года на основе критериев, согласованных обеими '
           'сторонами. … Iraq has reached agreements with US energy company Chevron to sign a '
           'contract for the West Qurna-2 oilfield before the end of 2026, Oil Minister Bassem '
           'Mohammed Khudair Al-Abadi said on Tuesday. … State-run Basra Oil Company subsequently '
           'took over the field on an interim basis while Baghdad negotiated a long-term '
           'arrangement with Chevron.',
  'why': 'текст написан по фактам 9, 16, 15, 24 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.appr',
  'old': '—',
  'new': 'OFAC разрешил Chevron приобрести «Западную Курну — 2», сказал журналистам в декабре '
         'основатель ЛУКОЙЛа Вагит Алекперов. Все сделки с зарубежными активами ЛУКОЙЛа должны '
         'быть согласованы Минфином США, лицензия на переговоры выпускается ежемесячно. Chevron в '
         'феврале заявляла, что дальнейшие шаги требуют разрешений, в том числе OFAC.\n'
         '\n'
         'Правительство Ирака в марте утвердило окончательные условия рамочного соглашения '
         'Министерства нефти (Basra Oil Company и North Oil Company) с Chevron. До этого кабинет '
         'утвердил мировое урегулирование с ЛУКОЙЛом.',
  'quote': '«По отдельным проектам сделки идут — вы знаете про мексиканские активы. OFAC разрешил '
           'Chevron (приобрести) "Западную Курну — 2". Все деньги поступают на заблокированные '
           'счета», — сказал Вагит Алекперов (цитата по «Интерфаксу»). … "По отдельным проектам '
           'сделки идут - вы знаете про мексиканские активы. OFAC разрешил Chevron (приобрести - '
           'ИФ) Западную Курну-2. Все деньги поступают на заблокированные счета", - уточнил он. … '
           'Минфин США ежемесячно выпускает лицензию, разрешающую потенциальным покупателям вести '
           'переговоры о покупке зарубежных активов российской компании, однако все сделки должны '
           'быть согласованы им. … Further steps are also subject to additional clearances, '
           'including from the US Treasury’s Office of Foreign Assets Control, Chevron said. … '
           '"The Iraqi government has approved the final terms of the framework agreement signed '
           'between the Ministry of Oil, namely Basra Oil Company and North Oil Company (NOC), and '
           'the American company Chevron, on the management and operation of the West Qurna-2 '
           'field," the statement reads.',
  'why': 'текст написан по фактам 1, 8, 10, 21, 20 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.terms',
  'old': '—',
  'new': 'Chevron ставила условием покупки повышение доходности месторождения, по неофициальным '
         'данным. Министр нефти Ирака Аль-Абади в начале ноября заявил, что условия контракта с '
         'Chevron согласованы, а подписание намечено до конца года. Вице-премьер Ирака '
         'аль-Мандалави поручил завершить работу над контрактом не позднее конца ноября.',
  'quote': 'Chevron настаивает на повышении рентабельности нефтяного месторождения Западная '
           'Курна-2 в качестве условия для его покупки у российской компании «Лукойл». … Under the '
           'agreement, the West Qurna-2 contract is to be signed before the end of the year, the '
           'minister said. … Iraq has reached agreements with US energy company Chevron to sign a '
           'contract for the West Qurna-2 oilfield before the end of 2026, Oil Minister Bassem '
           'Mohammed Khudair Al-Abadi said on Tuesday. … State-run Basra Oil Company subsequently '
           'took over the field on an interim basis while Baghdad negotiated a long-term '
           'arrangement with Chevron. … directed Abadi to hold a joint meeting to finalize the '
           'contract no later than the end of November, according to a statement from his office.',
  'why': 'текст написан по фактам 22, 23, 24, 25 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'extra',
  'old': None,
  'new': 'Подтверждено только разрешение OFAC: о подписании или закрытии сделки Алекперов прямо не '
         'сказал. Его слова расшифрованы по-разному: по одним данным, OFAC разрешил Chevron '
         'приобрести «Западную Курну — 2», по другим — проект продан.',
  'quote': '«По отдельным проектам сделки идут — вы знаете про мексиканские активы. OFAC разрешил '
           'Chevron (приобрести) "Западную Курну — 2". Все деньги поступают на заблокированные '
           'счета», — сказал Вагит Алекперов (цитата по «Интерфаксу»). … "По отдельным проектам '
           'сделки идут - вы знаете про мексиканские активы. OFAC разрешил Chevron (приобрести - '
           'ИФ) Западную Курну-2. Все деньги поступают на заблокированные счета", - уточнил он. … '
           '« По отдельным проектам сделки идут, вы знаете, мексиканские активы продали. OFAC '
           'разрешил. Chevron Западная Курна-2 продали, все деньги поступают на заблокированные '
           'счета », — сказал он.',
  'why': 'текст написан по фактам 1, 8, 13 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.share',
  'old': '75% в проекте «Западная Курна — 2» в Ираке. ЛУКОЙЛ — оператор проекта, остальные 25% '
         'принадлежат иракской North Oil Company.',
  'new': '75% в проекте «Западная Курна — 2» в Ираке. ЛУКОЙЛ был оператором проекта, остальные 25% '
         'принадлежат иракской North Oil Company.',
  'quote': 'продал долю в проекте «Западная Курна — 2» в Ираке американской … имел статус '
           'оператора в проекте, у компании была доля в 75%. … Проект разрабатывается на основе '
           'сервисного контракта, подписанного российским "ЛУКОЙЛом" в январе 2010 года. … '
           'Иракской госкомпании North Oil Company в проекте принадлежит 25%. … Также "ЛУКОЙЛ" '
           'получает вознаграждение в размере своей доли (75%) от причитающихся участникам проекта '
           '$1,15 за каждый добытый баррель нефти и платит налог на прибыль. … Lukoil holds a 75% '
           'stake, while Iraq’s state-owned North Oil Company owns 25%.',
  'why': 'текст написан по фактам 2, 4, 17, 28 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.context',
  'old': 'На «Западной Курне — 2» добывается 460 тыс. баррелей нефти в сутки, а всего из '
         'месторождения можно было извлечь около 14 млрд баррелей. ЛУКОЙЛ работает на нем по '
         'сервисному контракту с января 2010 года и получает вознаграждение $1,15 за баррель в '
         'размере своей доли 75%.\n'
         '\n'
         'Остальные зарубежные активы ЛУКОЙЛ продает иначе. LUKOIL International GmbH покупает '
         'консорциум Боэли, и эта сделка тоже требует одобрения OFAC. В декабре Grupo Carso с '
         'разрешением OFAC купила Fieldwood Mexico за $600 млн.',
  'new': 'На «Западной Курне — 2» добывается 460 тыс. баррелей нефти в сутки, а всего из '
         'месторождения можно было извлечь около 14 млрд баррелей. ЛУКОЙЛ работал на нем по '
         'сервисному контракту с января 2010 года. Участникам проекта причиталось $1,15 за '
         'баррель, из них ЛУКОЙЛу — 75%.\n'
         '\n'
         'Так же, отдельно от сделки с консорциумом Боэли, ЛУКОЙЛ продал мексиканскую Fieldwood '
         'Mexico: в декабре ее с разрешением OFAC купила Grupo Carso.',
  'quote': 'Его начальные извлекаемые запасы — 14 млрд баррелей нефти. Добыча — 460 тыс. баррелей '
           'в сутки. … Проект разрабатывается на основе сервисного контракта, подписанного '
           'российским "ЛУКОЙЛом" в январе 2010 года. … Иракской госкомпании North Oil Company в '
           'проекте принадлежит 25%. … Также "ЛУКОЙЛ" получает вознаграждение в размере своей доли '
           '(75%) от причитающихся участникам проекта $1,15 за каждый добытый баррель нефти и '
           'платит налог на прибыль. … West Qurna-2 has initial recoverable reserves of about 14 '
           'billion barrels. … Консорциум во главе с Eldridge Тодда Боэли заключил соглашение о '
           'приобретении LUKOIL International GmbH (LIG), объединяющую зарубежные активы ЛУКОЙЛа, '
           'сообщила Eldridge. … Сделка подлежит одобрению Управлением по контролю за иностранными '
           'активами (OFAC) Минфина США, ее завершение зависит от нескольких условий, в том числе '
           'due diligence. … вне периметра сделки с американским консорциумом Тодда Боэли идут на '
           'заблокированные счета, сообщил журналистам основатель российской компании Вагит '
           'Алекперов. … Сумма сделки составила $600 млн.',
  'why': 'текст написан по фактам 5, 17, 19, 29, 11 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.struct',
  'old': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом Боэли '
         'по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.',
  'new': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом Боэли '
         'по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.\n'
         '\n'
         'Министр нефти Ирака Аль-Абади в начале ноября заявил, что условия контракта с Chevron '
         'согласованы, а подписание намечено до конца года. О подписании контракта с тех пор не '
         'сообщалось.',
  'quote': 'В соглашение включены казахстанские активы, в том числе Карачаганак и Тенгиз, но '
           'исключены КТК и Западная Курна-2 в Ираке. … Кроме того, было подписано рамочное '
           'соглашение между Basra Oil, "ЛУКОЙЛом" и Chevron, которое позволяет временно передать '
           'контракт иракской стороне. … Basra Oil после завершения переговоров и согласования '
           'условий нового контракта впоследствии передаст его американской компании. Это '
           'соглашение гарантирует Chevron исключительные права на ведение переговоров в течение '
           'одного года на основе критериев, согласованных обеими сторонами. … Ранее Basra Oil и '
           'российский "ЛУКОЙЛ" заключили договор об урегулировании, предусматривающий временную '
           'передачу контракта иракской компании и нормализацию всех финансовых обязательств между '
           'сторонами. … Under the agreement, the West Qurna-2 contract is to be signed before the '
           'end of the year, the minister said. … Iraq has reached agreements with US energy '
           'company Chevron to sign a contract for the West Qurna-2 oilfield before the end of '
           '2026, Oil Minister Bassem Mohammed Khudair Al-Abadi said on Tuesday. … State-run Basra '
           'Oil Company subsequently took over the field on an interim basis while Baghdad '
           'negotiated a long-term arrangement with Chevron.',
  'why': 'текст написан по фактам 9, 15, 16, 23, 24 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.terms',
  'old': 'Chevron ставила условием покупки повышение доходности месторождения, по неофициальным '
         'данным. Министр нефти Ирака Аль-Абади в начале ноября заявил, что условия контракта с '
         'Chevron согласованы, а подписание намечено до конца года. Вице-премьер Ирака '
         'аль-Мандалави поручил завершить работу над контрактом не позднее конца ноября.',
  'new': 'Chevron ставила условием покупки повышение доходности месторождения, по неофициальным '
         'данным.',
  'quote': 'Chevron настаивает на повышении рентабельности нефтяного месторождения Западная '
           'Курна-2 в качестве условия для его покупки у российской компании «Лукойл».',
  'why': 'текст написан по фактам 22 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'extra',
  'old': 'Подтверждено только разрешение OFAC: о подписании или закрытии сделки Алекперов прямо не '
         'сказал. Его слова расшифрованы по-разному: по одним данным, OFAC разрешил Chevron '
         'приобрести «Западную Курну — 2», по другим — проект продан.',
  'new': 'О разрешении OFAC известно только со слов Алекперова. О подписании или закрытии сделки '
         'он прямо не сказал, а его слова пересказывают по-разному: в одних пересказах OFAC '
         'разрешил Chevron приобрести проект, в других ЛУКОЙЛ долю уже продал.',
  'quote': '«По отдельным проектам сделки идут — вы знаете про мексиканские активы. OFAC разрешил '
           'Chevron (приобрести) "Западную Курну — 2". Все деньги поступают на заблокированные '
           'счета», — сказал Вагит Алекперов (цитата по «Интерфаксу»). … "По отдельным проектам '
           'сделки идут - вы знаете про мексиканские активы. OFAC разрешил Chevron (приобрести - '
           'ИФ) Западную Курну-2. Все деньги поступают на заблокированные счета", - уточнил он. … '
           '« По отдельным проектам сделки идут, вы знаете, мексиканские активы продали. OFAC '
           'разрешил. Chevron Западная Курна-2 продали, все деньги поступают на заблокированные '
           'счета », — сказал он.',
  'why': 'текст написан по фактам 1, 8, 13 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.struct',
  'old': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом Боэли '
         'по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.\n'
         '\n'
         'Министр нефти Ирака Аль-Абади в начале ноября заявил, что условия контракта с Chevron '
         'согласованы, а подписание намечено до конца года. О подписании контракта с тех пор не '
         'сообщалось.',
  'new': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом '
         'американского бизнесмена Тодда Боэли по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.\n'
         '\n'
         'Министр нефти Ирака Басим Мохаммед Худайр аль-Абади в начале ноября заявил, что условия '
         'контракта с Chevron согласованы, а подписание намечено до конца года. О подписании '
         'контракта с тех пор не сообщалось.',
  'quote': 'В соглашение включены казахстанские активы, в том числе Карачаганак и Тенгиз, но '
           'исключены КТК и Западная Курна-2 в Ираке. … Кроме того, было подписано рамочное '
           'соглашение между Basra Oil, "ЛУКОЙЛом" и Chevron, которое позволяет временно передать '
           'контракт иракской стороне. … Basra Oil после завершения переговоров и согласования '
           'условий нового контракта впоследствии передаст его американской компании. Это '
           'соглашение гарантирует Chevron исключительные права на ведение переговоров в течение '
           'одного года на основе критериев, согласованных обеими сторонами. … Ранее Basra Oil и '
           'российский "ЛУКОЙЛ" заключили договор об урегулировании, предусматривающий временную '
           'передачу контракта иракской компании и нормализацию всех финансовых обязательств между '
           'сторонами. … Under the agreement, the West Qurna-2 contract is to be signed before the '
           'end of the year, the minister said. … Iraq has reached agreements with US energy '
           'company Chevron to sign a contract for the West Qurna-2 oilfield before the end of '
           '2026, Oil Minister Bassem Mohammed Khudair Al-Abadi said on Tuesday. … State-run Basra '
           'Oil Company subsequently took over the field on an interim basis while Baghdad '
           'negotiated a long-term arrangement with Chevron.',
  'why': 'текст написан по фактам 9, 15, 16, 23, 24 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.fin',
  'old': '—',
  'new': 'Деньги от продажи активов, не вошедших в сделку с консорциумом американского бизнесмена '
         'Тодда Боэли, поступают на заблокированные счета, говорит основатель ЛУКОЙЛа Вагит '
         'Алекперов. Это эскроу-счет в ОАЭ: Минфин США требует, чтобы ЛУКОЙЛ не получал никакой '
         'выгоды от продажи зарубежных активов.',
  'quote': 'Говоря про заблокированные счета, господин Алекперов имел в виду эскроу-счет в ОАЭ — '
           'это требование Минфина США, запретившего любую выгоду для российской компании по '
           'продаже зарубежных активов. … вне периметра сделки с американским консорциумом Тодда '
           'Боэли идут на заблокированные счета, сообщил журналистам основатель российской '
           'компании Вагит Алекперов. … Сумма сделки составила $600 млн.',
  'why': 'текст написан по фактам 7, 11 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'eco.fin',
  'old': 'Деньги от продажи активов, не вошедших в сделку с консорциумом американского бизнесмена '
         'Тодда Боэли, поступают на заблокированные счета, говорит основатель ЛУКОЙЛа Вагит '
         'Алекперов. Это эскроу-счет в ОАЭ: Минфин США требует, чтобы ЛУКОЙЛ не получал никакой '
         'выгоды от продажи зарубежных активов.',
  'new': 'Деньги за активы, которые ЛУКОЙЛ продает отдельно от сделки с консорциумом Тодда Боэли, '
         'зачисляются на заблокированные счета, говорит основатель ЛУКОЙЛа Вагит Алекперов. Это '
         'эскроу-счет в ОАЭ: Минфин США требует, чтобы ЛУКОЙЛ не получал никакой выгоды от продажи '
         'зарубежных активов.',
  'quote': 'Говоря про заблокированные счета, господин Алекперов имел в виду эскроу-счет в ОАЭ — '
           'это требование Минфина США, запретившего любую выгоду для российской компании по '
           'продаже зарубежных активов. … вне периметра сделки с американским консорциумом Тодда '
           'Боэли идут на заблокированные счета, сообщил журналистам основатель российской '
           'компании Вагит Алекперов. … Сумма сделки составила $600 млн.',
  'why': 'текст написан по фактам 7, 11 (WRITING_BRIEF.md)'},
 {'id': 'g9f87ccde',
  'field': 'law.struct',
  'old': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом '
         'американского бизнесмена Тодда Боэли по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Basra Oil Company временно управляет месторождением, пока правительство Ирака '
         'договаривается с Chevron.\n'
         '\n'
         'Министр нефти Ирака Басим Мохаммед Худайр аль-Абади в начале ноября заявил, что условия '
         'контракта с Chevron согласованы, а подписание намечено до конца года. О подписании '
         'контракта с тех пор не сообщалось.',
  'new': 'Доля в «Западной Курне — 2» продается отдельно: из сделки ЛУКОЙЛа с консорциумом '
         'американского бизнесмена Тодда Боэли по LUKOIL International GmbH проект исключен.\n'
         '\n'
         'Контракт переходит к Chevron в два шага. Первый шаг — уход ЛУКОЙЛа: на время контракт '
         'забирает иракская Basra Oil Company, а расчеты между ней и ЛУКОЙЛом приводятся в '
         'порядок. Об этом стороны договорились в отдельном договоре об урегулировании. В феврале '
         'Basra Oil Company и Chevron подписали предварительное соглашение, а Basra Oil Company, '
         'ЛУКОЙЛ и Chevron — трехстороннее рамочное соглашение: после согласования нового '
         'контракта он переходит от Basra Oil Company к Chevron, срок эксклюзивных переговоров — '
         'один год.\n'
         '\n'
         'Министр нефти Ирака Басим Мохаммед Худайр аль-Абади в начале ноября заявил, что условия '
         'контракта с Chevron согласованы, а подписание намечено до конца года. О подписании '
         'контракта с тех пор не сообщалось.',
  'quote': 'В соглашение включены казахстанские активы, в том числе Карачаганак и Тенгиз, но '
           'исключены КТК и Западная Курна-2 в Ираке. … Кроме того, было подписано рамочное '
           'соглашение между Basra Oil, "ЛУКОЙЛом" и Chevron, которое позволяет временно передать '
           'контракт иракской стороне. … Basra Oil после завершения переговоров и согласования '
           'условий нового контракта впоследствии передаст его американской компании. Это '
           'соглашение гарантирует Chevron исключительные права на ведение переговоров в течение '
           'одного года на основе критериев, согласованных обеими сторонами. … Ранее Basra Oil и '
           'российский "ЛУКОЙЛ" заключили договор об урегулировании, предусматривающий временную '
           'передачу контракта иракской компании и нормализацию всех финансовых обязательств между '
           'сторонами. … Under the agreement, the West Qurna-2 contract is to be signed before the '
           'end of the year, the minister said. … Iraq has reached agreements with US energy '
           'company Chevron to sign a contract for the West Qurna-2 oilfield before the end of '
           '2026, Oil Minister Bassem Mohammed Khudair Al-Abadi said on Tuesday. … State-run Basra '
           'Oil Company subsequently took over the field on an interim basis while Baghdad '
           'negotiated a long-term arrangement with Chevron.',
  'why': 'текст написан по фактам 9, 15, 16, 23, 24 (WRITING_BRIEF.md)'},
 {'id': 'g348802f3',
  'field': 'eco.share',
  'old': '—',
  'new': 'В лоте 20 зданий и сооружений усадьбы Гончаровых общей площадью 4666,5 кв. м по адресу: '
         'улица Пушкинская, 19. В лот вошла Ярополецкая ГЭС. Часть зданий — объекты культурного '
         'наследия федерального и регионального значения.',
  'quote': '" Дом.РФ " выставлял на торги 20 зданий и сооружений, часть из которых признана '
           'объектами культурного наследия федерального и регионального значения (улица '
           'Пушкинская, 19). … Помимо усадебных построек, в состав лота вошла Ярополецкая '
           'гидроэлектростанция. … В состав лота вошли 20 объектов недвижимости общей площадью '
           '4666,5 кв. м, в том числе исторические постройки усадьбы и объекты Ярополецкой '
           'гидроэлектростанции. … Комплекс имеет статус объекта культурного наследия федерального '
           'значения.',
  'why': 'текст написан по фактам 4, 5, 18, 21 (WRITING_BRIEF.md)'},
 {'id': 'g348802f3',
  'field': 'eco.val',
  'old': '—',
  'new': 'Победитель аукциона предложил за усадьбу 168,1 млн ₽ при начальной цене 101,91 млн ₽.',
  'quote': 'Павлов предложил за лот 168,1 миллиона рублей. … Усадьба выставлялась на торги за '
           '101,9 миллиона рублей. … Начальная цена усадьбы Гончаровых составляет 101,91 млн '
           'рублей, а усадьбы Чернышевых - 41,93 млн рублей.',
  'why': 'текст написан по фактам 2, 3, 11 (WRITING_BRIEF.md)'},
 {'id': 'g348802f3',
  'field': 'eco.rationale',
  'old': '—',
  'new': '«ДОМ.РФ» как продавец предлагает развивать территорию как гостиницу премиум-класса, '
         'музей или площадку для мероприятий.',
  'quote': 'Данные территории предлагается развивать как премиальный гостиничный проект, музейное '
           'пространство или площадку для культурно-массовых мероприятий.',
  'why': 'текст написан по фактам 17 (WRITING_BRIEF.md)'},
 {'id': 'g348802f3',
  'field': 'eco.context',
  'old': '—',
  'new': 'Усадьба до 1917 года принадлежала семье Гончаровых, в том числе теще Пушкина; поэт бывал '
         'там дважды. Кроме главного дома, в ансамбле сохранились скотный двор, дом управляющего и '
         'служебные постройки. Ансамбль был отреставрирован к 1970 году, раньше в усадьбе '
         'размещался санаторий МАИ.\n'
         '\n'
         'Ярополецкая ГЭС была запущена в 1919 году, с нее начался план ГОЭЛРО. От станции '
         'сохранились административное здание, паровая турбина и плотина.\n'
         '\n'
         'О планах продажи стало известно в ноябре 2025 года от Минимущества Московской области: '
         'усадьбу предполагалось превратить в гостиничный комплекс. К торгам инвесторов допустили '
         'в сентябре 2026 года, об этом объявило подмосковное управление культурного наследия. '
         '«ДОМ.РФ» выступает оператором президентской программы сохранения объектов культурного '
         'наследия, и усадьба в эту программу входит. Соседняя усадьба Чернышевых выставлена '
         'отдельным лотом с начальной ценой 41,9 млн ₽.',
  'quote': 'До недавнего времени там размещался санаторий Московского авиационного института. … '
           'Усадьба принадлежала семье Гончаровых, в том числе Наталье Гончаровой (Загряжской), '
           'матери жены Александра Пушкина , который бывал в Яропольце дважды. … Начальная цена '
           'усадьбы Гончаровых - 101,9 миллиона рублей, усадьбы Чернышевых - 41,9 миллиона рублей. '
           '… Помимо усадебных построек, в состав лота входит Ярополецкая гидроэлектростанция, с '
           'запуска которой в 1919 году началась реализация плана ГОЭЛРО … Здесь сохранились '
           'административное здание электростанции, паровая турбина, а также полукруглый водопад '
           'плотины. … Ансамбль усадьбы был отреставрирован к 1970 году, до недавнего времени там '
           'размещался санаторий Московского авиационного института. … Вплоть до 1917 года усадьба '
           'принадлежала семье Гончаровых, в том числе Наталье Ивановне Гончаровой (урожденной '
           'Загряжской) - матери жены Александра Пушкина … В состав исторического ансамбля входят '
           'главный дом, служебные постройки, дом управляющего и скотный двор. … О планах '
           'выставить усадьбу на торги стало известно ещё в ноябре 2025 года. Тогда Министерство '
           'имущественных отношений Московской области сообщало, что комплекс вместе с прилегающей '
           'территорией планируют реализовать для создания гостиничного комплекса. … В сентябре '
           '2026 года Главное управление культурного наследия Московской области сообщило, что '
           'инвесторам открыли доступ к торгам по приобретению усадьбы. … Все здания включены в '
           'президентскую программу сохранения объектов культурного наследия (ОКН), оператором '
           'которой с 2024 года является ДОМ.РФ.',
  'why': 'текст написан по фактам 6, 7, 10, 13, 14, 15, 16, 20, 22, 23, 26 (WRITING_BRIEF.md)'},
 {'id': 'g348802f3',
  'field': 'law.struct',
  'old': '—',
  'new': 'Усадьба продана на аукционе, который «ДОМ.РФ» провел 11 декабря на своей площадке. '
         'Победителем по протоколу торгов признан индивидуальный предприниматель Борис Павлов. О '
         'торгах «ДОМ.РФ» объявил 1 декабря, заявки принимались до 7 декабря.\n'
         '\n'
         'Собственником объектов «ДОМ.РФ» не был: они переданы компании в управление, говорит ее '
         'управляющий директор.',
  'quote': '"Дом.РФ" продал на торгах усадьбу Гончаровых в селе Ярополец в Волоколамском округе '
           'Подмосковья, победителем признан индивидуальный предприниматель Борис Павлов, '
           'сообщается в протоколе торгов, опубликованном на сайте компании. … МОСКВА, 1 дек - РИА '
           'Недвижимость. "Дом.РФ" выставил на торги усадьбу Гончаровых в селе Ярополец в '
           'Волоколамском округе Подмосковья, говорится в сообщении компании. … Торги, как '
           'указывается в сообщении, состоятся 11 декабря, заявки на участие в них принимаются до '
           '7 декабря. … Заявки на участие в торгах по обоим лотам принимаются до 7 декабря, '
           'аукцион запланирован на 11 декабря. … Информация размещена на площадке «ДОМ.РФ». … '
           '«Дом.РФ» проведет аукцион по продаже ансамбля усадьбы Ярополец в Волоколамском районе '
           'Московской области. … По словам управляющего директора ДОМ.РФ Анатолия Азизова, за '
           'последние полтора года компания выявила и получила в управление огромное число '
           'объектов, которые постоянно выводятся на торги. … Победителя определят 11 декабря.',
  'why': 'текст написан по фактам 1, 8, 9, 12, 24, 25, 27, 31 (WRITING_BRIEF.md)'},
 
 {'id': 'gb8e42aa0',
  'field': 'eco.share',
  'old': 'Акции АО «Останкинский мясоперерабатывающий комбинат». Размер пакета не назван.',
  'new': '100% акций АО УК «ОМПК», которому принадлежат активы «Останкино». В периметре четыре '
         'мясоперерабатывающих завода (два в Москве, по одному в Ступино Московской области и в '
         'Гагарине Смоленской области) и торговые дома со складами и логистикой. Заводы выпускают '
         'более 350 тыс. т готовой продукции в год.',
  'quote': 'Согласно условиям подписанного соглашения, ООО «ТД Черкизово» (входит в Группу '
           '«Черкизово») стало владельцем 100% АО УК «ОМПК», которому принадлежат активы '
           '«Останкино». … Они включают четыре мясоперерабатывающих завода по производству колбас, '
           'сосисок и мясных полуфабрикатов: два в Москве, один в Ступино (Московская область) и '
           'один в городе Гагарин (Смоленская область). Предприятия выпускают более 350 тысяч тонн '
           'готовой продукции в год. Помимо них в сделку также вошли торговые дома со складской и '
           'логистической инфраструктурой.',
  'why': 'текст написан по фактам 6, 8 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.val',
  'old': 'Цену стороны не называли. По одним неофициальным данным, бизнес стоит 50–60 млрд ₽, по '
         'другим — 40–50 млрд ₽. Раньше заявленная стоимость комбината тоже составляла 50–60 млрд '
         '₽; Иван Пешков из BGP Capital тогда называл ее завышенной и оценивал рыночную цену в '
         '35–40 млрд ₽. Ярослав Кабаков из «Финама» считает справедливой оценку 35–45 млрд ₽.',
  'new': 'Цена не раскрыта. «Черкизово» назвала только мультипликатор: менее 5 EV/EBITDA за '
         'последние 12 месяцев.\n'
         '\n'
         'До закрытия директор по стратегии «Финама» Ярослав Кабаков оценивал справедливую '
         'стоимость «Останкино» в 35–45 млрд ₽. По неофициальным данным, стоимость соглашения '
         'могла составить 40–50 млрд ₽.',
  'quote': 'Стоимость приобретения в абсолютном выражении не раскрывается. Известно, что сделка '
           'заключена на условиях, соответствующих мультипликатору EV/EBITDA менее 5 по '
           'результатам последних 12 месяцев. … Актив приобретен на условиях, соответствующих '
           'мультипликатору менее 5х EV/EBITDA по результатам последних 12 месяцев. На дату '
           'закрытия сделки "Останкино" не имело долговой нагрузки. Источниками финансирования '
           'стали собственные средства группы и действующие кредитные линии … Директор по '
           'стратегии ФГ « Финам » Ярослав Кабаков говорит, что считает более справедливой оценку '
           '«Останкино» в диапазоне 35-45 млрд руб. … Источник “Ъ” оценивает ГК «Останкино» в '
           '40–50 млрд руб. … 9 декабря стало известно о завершающей стадии переговоров по продаже '
           'группе «Черкизово» всех активов ГК «Останкино». В этом случае стоимость соглашения '
           'может составить 40–50 млрд руб.',
  'why': 'текст написан по фактам 10, 11, 29, 33, 34 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.fin',
  'old': '—',
  'new': '«Черкизово» оплатила покупку собственными средствами и действующими кредитными линиями.',
  'quote': 'На момент ее закрытия «Останкино» не имело долговой нагрузки. Покупку профинансировали '
           'за счет собственных средств «Черкизово» и действующих кредитных линий.',
  'why': 'текст написан по фактам 13 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'law.struct',
  'old': 'Сделка не заключена: «Черкизово», по неофициальным данным, ведет переговоры о покупке '
         'бизнеса группы «Останкино» и входит в число основных претендентов. Стороны переговоры не '
         'подтверждали: «Черкизово» отказалось комментировать сделки M&A, ОМПК на запрос не '
         'ответил.\n'
         '\n'
         'Единственный акционер АО «ОМПК», по ЕГРЮЛ, — АО УК «ОМПК». Акционеры управляющей '
         'компании в реестре не видны; при ее создании в 2017 году акционером было ЗАО '
         '«Абсолют-Инвест». Собственником комбината считается его основатель Михаил Попов.',
  'new': 'Покупатель — ООО «ТД Черкизово», 100% которого принадлежит ПАО «Группа Черкизово». Оно '
         'получило 100% акций АО УК «ОМПК»; по данным ЕГРЮЛ, эта управляющая компания — '
         'единственный акционер АО «ОМПК».\n'
         '\n'
         'Продавец в сообщениях о закрытии не назван, собственником ОМПК считался основатель '
         'Михаил Попов. Нынешних акционеров АО УК «ОМПК» ЕГРЮЛ не показывает; учредило его в 2017 '
         'году ЗАО «Абсолют-Инвест».\n'
         '\n'
         'Долга у «Останкино» на дату закрытия нет.',
  'quote': 'В рамках сделки входящее в группу ООО «ТД Черкизово» стало владельцем 100% АО УК '
           '«ОМПК», которому принадлежат производственные и другие активы компании. … Участники '
           'сейчас: ПАО "ГРУППА ЧЕРКИЗОВО" (ИНН 7718560636) 100% … 2026-06-16 | было: — | стало: '
           'АО УК "ОМПК" (ИНН 9715309040) … Собственником бизнеса считается Михаил Попов. … '
           'Бенефициаром компании считается ее основатель Михаил Попов. … 2017-11-22 | было: — | '
           'стало: ЗАО "АБСОЛЮТ-ИНВЕСТ" (ИНН 7709050780) … На момент ее закрытия «Останкино» не '
           'имело долговой нагрузки. Покупку профинансировали за счет собственных средств '
           '«Черкизово» и действующих кредитных линий.',
  'why': 'текст написан по фактам 5, 41, 39, 30, 31, 38, 13 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'law.appr',
  'old': '—',
  'new': 'ФАС согласовала покупку активов АО «ОМПК» группой «Черкизово» и выдала предписание на 5 '
         'лет; его исполнение служба контролирует. «Черкизово» не должна сокращать поставки мяса '
         'птицы переработчикам и обязана обеспечить независимым производителям недискриминационный '
         'доступ к этому сырью. Торгово-сбытовая политика по мясу птицы у группы уже есть, и '
         'продавать его она обязана по этой политике. По колбасным изделиям такой документ '
         'предстоит принять: в нем должны быть недискриминационные условия заключения и исполнения '
         'договоров поставки, подходы к ценообразованию и порядок определения цены.',
  'quote': 'Федеральная антимонопольная служба (ФАС России) согласовала сделку по покупке активов '
           'АО «Останкинский мясоперерабатывающий комбинат» группой «Черкизово». Об этом говорится '
           'в сообщении службы. … ФАС предписала «Черкизово» не допускать сокращения объемов '
           'поставки мяса птицы переработчикам. «Служба обязала компанию обеспечить '
           'недискриминационный доступ к данному сырью независимым производителям», — говорится в '
           'сообщении. … Компании следует руководствоваться ранее принятой торгово-сбытовой '
           'политикой при продажах мяса птицы. … Также группа обязана принять торгово-сбытовую '
           'политику реализации колбасных изделий, в которой будут предусмотрены '
           'недискриминационные условия заключения и исполнения договоров поставки. Документ '
           'должен содержать подходы к ценообразованию колбасных изделий и порядок определения '
           'цены на товары. … Предписание будет действовать в течение 5 лет. Антимонопольная '
           'служба проконтролирует его исполнение.',
  'why': 'текст написан по фактам 20, 21, 22, 23, 24 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'law.terms',
  'old': '—',
  'new': 'Бренды «Папа может», «Останкино» и «Коровино» сохраняются: «Останкино» входит в группу '
         '«Черкизово» отдельной бизнес-единицей. Цели по выручке и прибыли у нее будут свои.',
  'quote': '«Останкино» будет существовать в составе Группы «Черкизово» как отдельная '
           'бизнес-единица с самостоятельным портфелем брендов («Папа может», «Останкино», '
           '«Коровино») и своими целями по выручке и прибыли.',
  'why': 'текст написан по фактам 14 (WRITING_BRIEF.md)'},
 {'id': 'gb8e42aa0',
  'field': 'eco.fin_context',
  'old': 'Чистый долг «Черкизово», по оценке Ярослава Кабакова из «Финама», превышает 130 млрд ₽. '
         'Финансирование покупки увеличит долговую нагрузку группы.',
  'new': '«Черкизово» за 2025 год получила 288,7 млрд ₽ выручки (+11,4%), 56,47 млрд ₽ '
         'скорректированной EBITDA (+21,8%) и 19,49 млрд ₽ скорректированной чистой прибыли '
         '(−4,4%). Показатели за 9 месяцев 2026 года: 224,2 млрд ₽ выручки (+6,4%), 51,2 млрд ₽ '
         'скорректированной EBITDA (+28,5%) и 24,2 млрд ₽ скорректированной чистой прибыли, почти '
         'в 2,4 раза больше, чем годом ранее.\n'
         '\n'
         'Чистый долг «Черкизово», по оценке директора по стратегии «Финама» Ярослава Кабакова, '
         'сделанной до закрытия, превышает 130 млрд ₽; сделка, по его словам, увеличит долговую '
         'нагрузку.',
  'quote': 'В 2025 году выручка компании увеличилась на 11,4% до 288,7 млрд рублей, '
           'скорректированная EBITDA - на 21,8%, до 56,47 млрд рублей, скорректированная чистая '
           'прибыль снизилась на 4,4% до 19,49 млрд рублей. … За 9 месяцев 2026 года выручка '
           'компании выросла на 6,4% до 224,2 млрд рублей, скорректированная чистая прибыль - '
           'почти в 2,4 раза до 24,2 млрд рублей, скорректированный показатель EBITDA - на 28,5% '
           'до 51,2 млрд рублей. … Кроме того, чистый долг « Черкизово » уже превышает 130 млрд '
           'руб., поэтому финансирование сделки увеличит долговую нагрузку и стоимость капитала.',
  'why': 'текст написан по фактам 26, 27, 28 (WRITING_BRIEF.md)'}]
