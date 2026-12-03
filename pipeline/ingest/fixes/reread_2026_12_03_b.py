# -*- coding: utf-8 -*-
"""Вычитка 3 декабря 2026, партия b (тексты статей и выписки ЕГРЮЛ — data/inbox/triage/sources_2026_12_03_b.json).

Десять карточек — «изменена после проверки» (недельный поиск 26 ноября дописал прозу и источники). Все десять
дочитаны. История участников ЕГРЮЛ — через наш API-ФНС (pipeline/fns_owners.py), записана в checked.registry_owners.

Было → стало:
gdf5fb4fe (НАМИ / Nissan): поля верны по статьям и реестру (ЕГРЮЛ: ФГУП «НАМИ» 100% с 23.11.2022); записана история
  участников. Сумму «€1» (по данным Reuters у Kolesa.ru) в sum не ставили: fact_edit_guard не разбирает сумму без
  «млн/млрд» — цена остается в «Оценке и дисконте», как была.
g889097b8 («Лукойл» / Shell): «Предмет / доля» «99,9% долей в ООО «Шелл нефть».» → «99,99% доли в ООО «Шелл нефть»»
  (ЕГРЮЛ с 31.05.2022: ПАО «ЛУКОЙЛ» 99,99%, ООО «К.Н. Холдинг» 0,01% — его единственный участник тоже «Лукойл», то
  есть группа получила 100%, как и писал Интерфакс; 99,9% — цифра Фонтанки); заголовок «…купил у Shell 99,9% ООО
  «Шелл нефть»» → «…купил у Shell ООО «Шелл нефть»»; «Контекст»: «8 марта 2022 года» → «в начале марта 2022 года»
  (дня нет ни в одном источнике, Интерфакс: «в начале марта»), «перевел под Teboil в течение года» → «собирался в
  течение года перевести» (BFM 7 июня 2022: «в течение года должен завершить» — план, а не итог); «Согласования»
  пересказаны своими словами (приемка: near_copy с Фонтанкой, 72% основ подряд), смысл тот же; продавец Shell
  привязан к существующему профилю «Shell» (ge4b2812e).
gbeafddf2 («Развитие» / «Евразия»): дата «2022» → «2022-05-16», date_basis registry (ЕГРЮЛ ООО «БКЕ», ИНН 8608049090:
  16.05.2022 Cypress Oilfield Holdings 100% → ООО «БК Развитие» 100%; в тот же день компания объявила о продаже —
  Коммерсантъ 16.05.2022); сумма «Не раскрыта» → «20–30 млрд ₽ (по оценке)» (Карен Дашьян, Advance Capital, оценил
  возможную сделку — владелец, 18.11.2026); «Цель сделки» (версия анонимного источника Коммерсанта о санкциях) →
  «—», та же фраза перенесена в конец «Контекста» (цель — только со слов сторон или названного аналитика);
  «Контекст»: снято «По данным AK&M,»; заведены профили «Буровая компания «Евразия»» (предмет, ИНН 8608049090) и
  «Буровая компания «Развитие»» (покупатель, ИНН 8604072267) — текст стороны заменен ссылкой.
ged24607a («Венталл» / «Южные врата»): «Дополнительно»: «сделку одобрила правкомиссия» → «по неофициальным данным,
  сделку одобрила правкомиссия» (Ведомости: «по словам собеседников»), снято «пайщики которого неизвестны» (нет ни в
  одном источнике; Ведомости 2024: собственник — ЗПИФ «Азимут»); «Контекст»: «По данным Property Forum, PPF
  продавала 60%» → «PPF принадлежало до 60% логопарка» (owned up to 60 percent); «Оценка и дисконт» — оценщики с
  именами (Микаэл Казарян, IBC Real Estate; Станислав Бибик, Nikoliers) — это оценки стоимости комплекса, не цена;
  покупатель «Венталл-девелопмент» (ныне ООО «Инстоун Девелопмент», ИНН 4025459234) — профилем вместо текста.
gc23d6f1a (Halyk / Москоммерцбанк): «Контекст»: «По версии Kursiv» → «По неофициальным данным» (без названия
  издания в прозе); остальное верно.
g08c11c6b («Торговые галереи» / Ceetrus): заголовок «…купили у Ceetrus российскую структуру с 40 торговыми
  центрами» → «…купили у Ceetrus ООО «Ситрас»» (предмет — именем); «Предмет сделки» «Российские торговые центры и
  галереи группы Ceetrus (Auchan)» → «ООО «Ситрас»»; сумма «Не раскрыта» → «12–14 млрд ₽ (по оценке)» (Ирина
  Ушакова, CORE.XP, Право.ру), она же — в «Оценке и дисконте»; «Согласования»: «По данным ABNews… Sostav называет
  только ФАС» → «Правкомиссия и ФАС одобрили сделку в конце 2023 года» (обе — и в пояснениях к отчетности Ceetrus
  у Ведомостей, и у БИЗНЕС Online); «Дополнительно»: «В феврале 2025 года» → «В 2025 году» (Sostav 08.04.2025 месяца
  подачи иска не называет).
gb6d97747 (FLO / Reebok): первоисточник — «Коммерсантъ» (kommersant.ru/doc/5354619, его пересказывает Сноб) — первым
  в src; сумма «Не раскрыта» → «500 млн ₽ (по оценке)» (Ведомости: «Эксперты оценивают сделку в 500 млн руб.»);
  «Оценка и дисконт»: Бурмистров допускал не «примерно 500 млн», а «не более 500 млн» (Коммерсантъ) — исправлено;
  «Контекст»: «Зиылан» → «Зийлан» (как в «Дополнительно» и в источниках), «на запрос Just Style не ответили» →
  «комментариев не дали»; «Дополнительно»: снято «New Retail писал»; покупатель FLO Retailing привязан к существующему
  профилю (g60f33783).
g58ebb771 (Softline): поля верны по статьям. Сумма $1 названа сторонами (Интерфакс), но в sum не ставили по той же
  причине, что у gdf5fb4fe; цена — в «Оценке и дисконте» и «Условиях».
g9c218ea2 («Интер РАО» / Siemens Energy): «Предмет / доля» «65% доли в ООО «СТГТ»…» → «65% Modern Gas Turbine
  Technologies Holding B.V., единственном участнике ООО «СТГТ», и ООО «Воронежский трансформатор»» — «Интер РАО»:
  «control of a 65% stake in the company that wholly owns STGT LLC», ЕГРЮЛ СТГТ: единственный участник — эта
  нидерландская компания, в 2022 году участник не менялся.
g14acee12 («Палп Инвест» / Sylvamo): сумма «420 млн $» → «$420 млн» (форма); «Как устроена сделка»: «а ему самому
  принадлежит 99,99%» → «а этому обществу принадлежит 99,99%» (договор: the Company owns 99.99% of the Subsidiary);
  «Дополнительно»: «В октябре 2025 года комбинат подписал договор» → «По неофициальным данным, в октябре 2025 года…»
  (Коммерсантъ — со слов источников).

Прежние записи на те же поля (погасить reread_absorb.py после записи):
  g889097b8 title (reading_2026_11_26_day_03.py); gbeafddf2 eco.rationale (reading_2026_11_26_day_03.py);
  ged24607a extra (reading_2026_11_26_day_03.py); gc23d6f1a eco.context (reading_2026_11_26_day_04.py);
  g08c11c6b title, eco.val, extra (reading_2026_11_26_day_04.py); gb6d97747 eco.context, eco.val, extra
  (g46_2026_11_27_2.py, reading_2026_11_26_day_04.py); g14acee12 law.struct, extra (reading_2026_11_26_day_05.py,
  reading_2026_11_26_zz_fix_1.py).

Поиск источников:
  gdf5fb4fe — Retail.ru, Kolesa.ru (2), Деловой Петербург, BFM, Интерфакс открыты; ЕГРЮЛ ООО «Автозавод «Санкт-Петербург»».
  g889097b8 — Фонтанка, BFM, Интерфакс, Ведомости, New Retail открыты; ЕГРЮЛ ООО «Тебойл Рус» и ООО «К.Н. Холдинг».
  gbeafddf2 — Интерфакс, Сноб, AK&M, Коммерсантъ (3) открыты; ИНН БКЕ — RAEX, Ведомости (справочник), Finmarket,
    OpenSanctions, API-ФНС; ИНН «БК Развитие» — Cbonds, OpenSanctions, API-ФНС (ОГРН 1228600002894 от 07.04.2022,
    как в Коммерсанте «учреждена 7 апреля»).
  ged24607a — Ведомости (2), Property Forum открыты; ИНН «Инстоун Девелопмент» — API-ФНС (поиск по имени),
    OpenSanctions, Tapki (гендиректор Валерий Жуков — как в Ведомостях), Ведомости 2024 («сперва под брендом
    «Венталл девелопмент»», создана в 2021 году — регистрация 24.08.2021).
  gc23d6f1a — BES.media (3), Forbes Kazakhstan, Inbusiness.kz, 1000bankov открыты; Kursiv (en) отдает пустую страницу
    (WebFetch, amp-версия, ?p=4492231) — тот же факт в выдаче поиска; факт оставлен.
  g08c11c6b — Ведомости, Sostav (2), ABNews, БИЗНЕС Online, Право.ру, New Retail открыты; ЕГРЮЛ ООО «Акварель».
  gb6d97747 — Сноб, New Retail (3), Ведомости, Инк., ПРАЙМ, Retail.ru открыты; Коммерсантъ 5354619 найден по ссылке
    в тексте Сноба и открыт; Just Style — 403 роботу, открыт через WebFetch (пересказ: FLO и ABG не ответили).
  g58ebb771 — Интерфакс, ComNews (1), Хабр, Anti-Malware, Noventiq открыты; ComNews 225286 рвет соединение роботу,
    открыт через WebFetch (продажа 100% фонду под управлением «Тетис Кэпитал», апрель 2023).
  g9c218ea2 — Интерфакс (en), Ведомости, Деловой Петербург открыты; ЕГРЮЛ ООО «СТГТ».
  g14acee12 — Хабр, Retail.ru, Sylvamo, Интерфакс (en), Коммерсантъ открыты; договор на SEC — 403 роботу, открыт
    через WebFetch (стороны, цена, 18 месяцев на претензии, лимит — цена, солидарная гарантия Габидуллина и
    общества, английское право, HKIAC, 99,99% «Тихвинского КЛПХ»); ЕГРЮЛ ООО «Палп Инвест».

Запуск: REVIEW_ONLY=reread_2026_12_03_b python3 pipeline/ingest/review.py [--write]
        python3 pipeline/ingest/fixes/reread_2026_12_03_b.py [--write]          (разовая часть, ПОСЛЕ review.py)
"""

DAY = '2026-12-03'
BY = 'вычитка reread_2026_12_03_b'

DASH_Q = ('Эксперт Advance Capital Карен Дашьян оценил возможную сделку в 20-30 млрд рублей, но также не исключил ее '
          '"дружественный" сценарий.')
DASH_URL = 'https://www.interfax.ru/business/840163'
USH_Q = ('Старший директор, руководитель отдела инвестиций и рынков капитала CORE.XP Ирина Ушакова оценила стоимость '
         'сделки в 12–14 млрд руб.')
USH_URL = 'https://pravo.ru/news/252585/'
RBK_Q = 'Эксперты оценивают сделку в 500 млн руб.'
RBK_URL = 'https://www.vedomosti.ru/business/articles/2022/05/23/923097-obuvnoi-riteiler-mozhet-kupit-rossiiskie-magazini-reebok'
SYL_Q = 'Сумма сделки составила 420 млн долларов.'
SYL_URL = 'https://www.retail.ru/news/proizvoditel-bumagi-svetocopy-ushel-iz-rossii-i-prodal-svoi-aktivy-7-oktyabrya-2022-221204/'
ABN_URL = 'https://abnews.ru/news/2024/4/15/franczuzskij-vladelecz-ashana-zakryl-sdelku-po-prodazhe-aktivov-v-rf'
ABN_SITRAS_Q = ('Согласно обновленным данным в Едином государственном реестре юридических лиц (ЕГРЮЛ), российская '
                'стурктура Ceetrus — ООО «Ситрас», на балансе которой находятся гипермаркеты сети «Ашан», сменила '
                'владельца.')
ABN_APPR_Q = ('Правкомиссия и Федеральная антимонопольная служба дали свое согласие на проведение данной сделки в '
              'конце 2023 года, а 25 марта 2024 года она была официально оформлена.')
TEBOIL_URL = 'https://projectcompass.ru/api/companies/g9e96e9dd/fns'
TEBOIL_Q = 'стало: ООО "К.Н. ХОЛДИНГ" (ИНН 7706295292) 0,01%; ПАО "ЛУКОЙЛ" (ИНН 7708004767) 99,99%'

FIXES = [
 {'id': 'gbeafddf2', 'field': 'sum', 'old': None, 'new': '20–30 млрд ₽ (по оценке)', 'quote': DASH_Q, 'url': DASH_URL,
  'why': 'вычитка 03.12.2026: стороны цену не раскрыли, названный эксперт оценил эту сделку (владелец, 18.11.2026)'},
 {'id': 'gbeafddf2', 'field': 'eco.sum', 'old': '—', 'new': '20–30 млрд ₽ (по оценке)', 'quote': DASH_Q, 'url': DASH_URL,
  'why': 'sum и eco.sum — одно значение'},
 {'id': 'gbeafddf2', 'field': 'sum_basis', 'old': None, 'new': 'estimate', 'quote': DASH_Q, 'url': DASH_URL,
  'why': 'оценка эксперта, а не раскрытая цена'},
 {'id': 'g08c11c6b', 'field': 'sum', 'old': '—', 'new': '12–14 млрд ₽ (по оценке)', 'quote': USH_Q, 'url': USH_URL,
  'why': 'вычитка 03.12.2026: цену стороны не назвали, Ирина Ушакова (CORE.XP) оценила стоимость сделки'},
 {'id': 'g08c11c6b', 'field': 'eco.sum', 'old': '—', 'new': '12–14 млрд ₽ (по оценке)', 'quote': USH_Q, 'url': USH_URL,
  'why': 'sum и eco.sum — одно значение'},
 {'id': 'g08c11c6b', 'field': 'sum_basis', 'old': None, 'new': 'estimate', 'quote': USH_Q, 'url': USH_URL,
  'why': 'оценка консультанта, а не раскрытая цена'},
 {'id': 'g08c11c6b', 'field': 'asset', 'old': 'Российские торговые центры и галереи группы Ceetrus (Auchan)',
  'new': 'ООО «Ситрас»', 'quote': ABN_SITRAS_Q, 'url': ABN_URL,
  'why': 'предмет — имя юрлица (продана 100% доли ООО «Ситрас»), а не описание портфеля'},
 {'id': 'g08c11c6b', 'field': 'law.appr',
  'old': 'По данным ABNews, правительственная комиссия по контролю за иностранными инвестициями и ФАС России дали '
         'согласие в конце 2023 года; Sostav называет только ФАС.',
  'new': 'Правкомиссия и ФАС одобрили сделку в конце 2023 года.', 'quote': ABN_APPR_Q, 'url': ABN_URL,
  'why': 'без названий изданий в прозе; оба согласования подтверждают и Ведомости (пояснения к отчетности Ceetrus), '
         'и БИЗНЕС Online — расхождения нет'},
 {'id': 'gb6d97747', 'field': 'sum', 'old': '—', 'new': '500 млн ₽ (по оценке)', 'quote': RBK_Q, 'url': RBK_URL,
  'why': 'вычитка 03.12.2026: стороны цену не назвали, эксперты оценили сделку (владелец, 18.11.2026)'},
 {'id': 'gb6d97747', 'field': 'eco.sum', 'old': '—', 'new': '500 млн ₽ (по оценке)', 'quote': RBK_Q, 'url': RBK_URL,
  'why': 'sum и eco.sum — одно значение'},
 {'id': 'gb6d97747', 'field': 'sum_basis', 'old': None, 'new': 'estimate', 'quote': RBK_Q, 'url': RBK_URL,
  'why': 'оценка экспертов, а не раскрытая цена'},
 {'id': 'g14acee12', 'field': 'sum', 'old': '420 млн $', 'new': '$420 млн', 'quote': SYL_Q, 'url': SYL_URL,
  'why': 'форма: $ перед числом (docs/card_money.md)'},
 {'id': 'g14acee12', 'field': 'eco.sum', 'old': '420 млн $', 'new': '$420 млн', 'quote': SYL_Q, 'url': SYL_URL,
  'why': 'форма: $ перед числом; одно значение с sum'},
 {'id': 'g889097b8', 'field': 'eco.share', 'old': '99,9% долей в ООО «Шелл нефть».', 'new': '99,99% доли в ООО «Шелл нефть»',
  'quote': TEBOIL_Q, 'url': TEBOIL_URL,
  'why': 'доля по ЕГРЮЛ (запись 31.05.2022): ПАО «ЛУКОЙЛ» 99,99%; 0,01% — у ООО «К.Н. Холдинг», 100% которого у «Лукойла»'},
]

# ---------------------------------------------------------------- разовая часть (после review.py)
TITLE_EDITS = [
 ('g889097b8', '«Лукойл» купил у Shell 99,9% ООО «Шелл нефть»', '«Лукойл» купил у Shell ООО «Шелл нефть»',
  'ПАО "ЛУКОЙЛ" подписало соглашение с дочерними обществами Shell plc о приобретении 100%-ной доли в ООО "Шелл нефть"',
  'https://www.interfax.ru/business/840419'),
 ('g08c11c6b', '«Торговые галереи» купили у Ceetrus российскую структуру с 40 торговыми центрами',
  '«Торговые галереи» купили у Ceetrus ООО «Ситрас»',
  'Владельцем ООО «Ситрас» стала компания «Торговые галереи».', 'https://www.sostav.ru/publication/ceetrus-67222.html'),
]

GB_RAT = ('По неофициальным данным, к переходу «Евразии» к российскому владельцу привели санкции: введенные Западом в мае '
          '2022 года ограничения не давали европейским компаниям финансировать ее и поставлять ей оборудование, и без '
          'сделки у компании начались бы проблемы.')
GB_CTX_TAIL = 'Юристы объясняли сделку тем, что работать через зарубежные юрисдикции стало нецелесообразно.'

G8_APPR_OLD = ('ФАС России одобрила сделку 19 мая 2022 года с предписанием: «Лукойл» должен регулярно продавать на '
               'бирже определенные объемы нефтепродуктов и не заключать биржевые сделки в основную торговую сессию.')
G8_APPR_NEW = ('ФАС России согласовала покупку 19 мая 2022 года и обязала «Лукойл» регулярно выставлять часть '
               'нефтепродуктов на биржу, а в основную торговую сессию там не торговать.')

# (карточка, поле, старый кусок, новый кусок): кусок встречается в поле ровно один раз.
TEXT_EDITS = [
 ('g889097b8', 'eco.context', 'производства масел 8 марта 2022 года.', 'производства масел в начале марта 2022 года.'),
 ('g889097b8', 'eco.context', 'и перевел под финский бренд Teboil в течение года.',
  'и собирался в течение года перевести под финский бренд Teboil.'),
 ('g889097b8', 'law.appr', G8_APPR_OLD, G8_APPR_NEW),
 ('gbeafddf2', 'eco.context', 'По данным AK&M, в мае 2022 года', 'В мае 2022 года'),
 ('gbeafddf2', 'eco.context', GB_CTX_TAIL, GB_CTX_TAIL + ' ' + GB_RAT),
 ('gbeafddf2', 'eco.rationale', GB_RAT, '—'),
 ('ged24607a', 'eco.context', 'По данным Property Forum, PPF продавала 60%, остальное принадлежало наследникам Криса ван Ритте.',
  'PPF принадлежало до 60% логопарка, остальное — наследникам Криса ван Ритте.'),
 ('ged24607a', 'extra', '; сделку одобрила правкомиссия.', '; по неофициальным данным, сделку одобрила правкомиссия.'),
 ('ged24607a', 'extra', '; сейчас компанией владеет закрытый паевой фонд «Азимут» под управлением «Меркури кэпитал траст», '
  'пайщики которого неизвестны.', '; в 2024 году ее собственником был закрытый паевой фонд «Азимут» под управлением '
  '«Меркури кэпитал траст».'),
 ('ged24607a', 'eco.val', 'Оценки рынка: 18–20 млрд ₽ (IBC Real Estate) и 20–23 млрд ₽ (Nikoliers).',
  'Рыночную стоимость комплекса Микаэл Казарян из IBC Real Estate оценивал в 18–20 млрд ₽, партнер Nikoliers '
  'Станислав Бибик — в 20–23 млрд ₽.'),
 ('gc23d6f1a', 'eco.context', 'По версии Kursiv, Москоммерцбанк купила', 'По неофициальным данным, Москоммерцбанк купила'),
 ('g08c11c6b', 'eco.val', 'Цену стороны не назвали. До сделки',
  'Цену стороны не назвали. Старший директор CORE.XP Ирина Ушакова оценивала стоимость сделки в 12–14 млрд ₽. До сделки'),
 ('g08c11c6b', 'extra', 'В феврале 2025 года покупатель обратился', 'В 2025 году покупатель обратился'),
 ('gb6d97747', 'eco.val', 'что сделка могла пройти примерно за 500 млн ₽', 'что сделка обошлась не дороже 500 млн ₽'),
 ('gb6d97747', 'eco.context', 'Мехмет Зиылан', 'Мехмет Зийлан'),
 ('gb6d97747', 'eco.context', 'на запрос Just Style не ответили', 'комментариев не дали'),
 ('gb6d97747', 'extra', 'В декабре 2023 года New Retail писал, что турецкий холдинг сделал',
  'К декабрю 2023 года турецкий холдинг сделал'),
 ('g14acee12', 'law.struct', 'а ему самому принадлежит 99,99%', 'а этому обществу принадлежит 99,99%'),
 ('g14acee12', 'extra', 'В октябре 2025 года комбинат подписал договор',
  'По неофициальным данным, в октябре 2025 года комбинат подписал договор'),
]

# Поля-факты разовой части: значение целиком, цитата, адрес.
STGT_OLD = '65% доли в ООО «СТГТ» и доля в ООО «Воронежский трансформатор»'
STGT_NEW = ('65% доли в Modern Gas Turbine Technologies Holding B.V., единственном участнике ООО «СТГТ», и ООО '
            '«Воронежский трансформатор»')
STGT_Q = '"the group has acquired control of a 65% stake in the company that wholly owns STGT LLC.'
STGT_URL = 'https://interfax.com/newsroom/top-stories/83910/'
BKE_URL = 'https://api-fns.ru/api/egr?req=8608049090'
BKE_Q = ('2022-05-16 | было: КОМПАНИЯ С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ САЙПРЕСС ОЙЛФИЛД ХОЛДИНГЗ ЛИМИТЕД (ИНН 9909535472) '
         '100% | стало: ООО "БК РАЗВИТИЕ" (ИНН 8604072267) 100%')
INSTONE_Q = ('Instone Development выкупила у чешской PPF Real Estate и ее партнеров один из крупнейших в России логопарков '
             '– «Южные врата» в Домодедове.')
INSTONE_URL = 'https://www.vedomosti.ru/realty/articles/2024/05/24/1039166-vladelets-logoparka-yuzhnie-vrata-postroit-esche-odin-krupnii-obekt'
KOM_REEBOK = 'https://www.kommersant.ru/doc/5354619'

NEW_PROFILES = [
 {'card': 'gbeafddf2', 'role': 'target', 'name': 'Буровая компания «Евразия»', 'ind': 'Нефть и газ',
  'legal_short': 'ООО «БКЕ»', 'inn': '8608049090',
  'desc': 'Одна из крупнейших независимых буровых компаний России; до мая 2022 года — основной российский актив '
          'Eurasia Drilling Company.',
  'reason': 'ООО «Буровая компания «Евразия»» (ныне ООО «БКЕ»), ИНН 8608049090, ОГРН 1028601443034, Москва, ул. '
            'Народного Ополчения, 40, к. 2. Совпадает в независимых источниках: RAEX (raexpert.ru), справочник '
            'Ведомостей, Finmarket (ОГРН от 25.11.2002), OpenSanctions (КПП 773401001); ЕГРЮЛ (API-ФНС): 16.05.2022 '
            'единственный участник Cypress Oilfield Holdings сменился на ООО «БК Развитие» — как в Коммерсанте '
            '(вычитка reread_2026_12_03_b).'},
 {'card': 'gbeafddf2', 'role': 'buyer', 'name': 'Буровая компания «Развитие»', 'ind': 'Нефть и газ',
  'legal_short': 'ООО «БК Развитие»', 'inn': '8604072267',
  'desc': 'Буровой холдинг, созданный в апреле 2022 года; в мае 2022 года купил у Eurasia Drilling Company «Буровую '
          'компанию «Евразия»».',
  'reason': 'ООО «БК Развитие», ИНН 8604072267, ОГРН 1228600002894 от 07.04.2022, Москва, ул. Народного Ополчения, '
            '40, к. 2. Совпадает в независимых источниках: Cbonds (ИНН и ОГРН), OpenSanctions (100% в ООО «Буровая '
            'компания «Евразия»»), ЕГРЮЛ (API-ФНС: учредитель Дмитрий Тимонин 07.04.2022, с 22.04.2022 Салих Гаджиев '
            '49% и Зубаир Салимханов 51% — как в Коммерсанте) (вычитка reread_2026_12_03_b).'},
 {'card': 'ged24607a', 'role': 'buyer', 'name': 'Instone Development', 'ind': 'Недвижимость',
  'legal_short': 'ООО «Инстоун Девелопмент»', 'inn': '4025459234',
  'desc': 'Складской девелопер, до переименования — «Венталл-девелопмент»; владелец логопарка «Южные врата» в '
          'Домодедове.',
  'reason': 'ООО «Инстоун Девелопмент», ИНН 4025459234, ОГРН 1214000006989, зарегистрировано 24.08.2021, гендиректор '
            'Валерий Жуков — как в Ведомостях («Венталл-девелопмент», создана в 2021 году). Совпадает в независимых '
            'источниках: API-ФНС (поиск по названию), OpenSanctions (ru-inn-4025459234), Tapki (адрес и руководитель) '
            '(вычитка reread_2026_12_03_b).'},
]

LINKS = [  # (карточка, роль, профиль, поле текста, цитата, адрес)
 ('g889097b8', 'seller_id', 'ge4b2812e', None, 'Соглашение с "ЛУКОЙЛом" последовало за объявлением Shell в начале марта',
  'https://www.interfax.ru/business/840419'),
 ('gb6d97747', 'buyer', 'g60f33783', 'buyer_name', 'Собеседник “Ъ”, близкий к FLO, подтвердил, что сделка уже закрылась',
  KOM_REEBOK),
]

REG = 'ЕГРЮЛ (API-ФНС, pipeline/fns_owners.py) проверен 3 декабря 2026 года: '
NOTES = {
 'gdf5fb4fe': {'checked': {'registry_owners': REG + (
     'ООО «Автозавод «Санкт-Петербург»» (бывшее ООО «Ниссан Мэнуфэкчуринг Рус», ИНН 7842337791) — 23.11.2022 Nissan '
     'Automotive Europe вышел, ФГУП «НАМИ» 100%; 15.02.2023 АО «АвтоВАЗ» 99% и НАМИ 1% (поздняя перепродажа — в '
     '«Дополнительно»). Продавец — группа Nissan, дата — день записи.')}},
 'g889097b8': {'checked': {'registry_owners': REG + (
     'ООО «Тебойл Рус» (бывшее ООО «Шелл нефть», ИНН 7743792870) — 31.05.2022 вышли Shell Overseas Investments B.V. '
     'и B.V. Dordtsche Petroleum Maatschappij (по 50%), вошли ПАО «ЛУКОЙЛ» 99,99% и ООО «К.Н. Холдинг» 0,01% '
     '(единственный участник — «Лукойл»). Дата карточки — 25 мая, день, когда «Лукойл» объявил о закрытии; запись '
     'в реестре — 31 мая.')}},
 'gbeafddf2': {'checked': {'registry_owners': REG + (
     'ООО «БКЕ» (ИНН 8608049090) — 16.05.2022 единственный участник Cypress Oilfield Holdings Ltd (кипрская '
     'материнская компания внутри группы EDC) сменился на ООО «БК Развитие» 100%. У покупателя на день сделки — '
     'Салих Гаджиев 49% и Зубаир Салимханов 51%; с 18.05.2022 вошли Холдинг стратегического развития, Равиль Маганов, '
     'Джеван Челоянц и другие.')}},
 'g08c11c6b': {'checked': {'registry_owners': REG + (
     'ООО «Акварель» (бывшее ООО «Ситрас», ИНН 7708238412) — 12.04.2024 вышли Тессельджик Б.В. 70,1235% и АК '
     '«Софинанс» 29,8765% (структуры группы Auchan/Ceetrus), вошло ООО «Торговые галереи» 100%. У покупателя на день '
     'сделки — АО «Кама капитал» 99,99% и ООО «УК «Кама капитал» 0,01%.')}},
 'g9c218ea2': {'checked': {'registry_owners': REG + (
     'ООО «СТГТ» (ИНН 7804027534) — единственный участник Modern Gas Turbine Technologies Holding B.V. (прежде Siemens '
     'Gas Turbine Technologies Holding B.V.), в 2022 году не менялся: «Интер РАО» купила 65% этой нидерландской '
     'компании, переход в ЕГРЮЛ СТГТ не отражается.'),
  'share_form': ('Пакет куплен не в российском обществе, а в нидерландской компании — единственном участнике ООО «СТГТ» '
                 '(«Интер РАО» Интерфаксу: control of a 65% stake in the company that wholly owns STGT LLC); формы '
                 '«N% доли в ООО «X»» у такого пакета нет. Проверено 3 декабря 2026 года.')}},
 'g14acee12': {'checked': {'registry_owners': REG + (
     'предмет — акционерное общество (АО «Сильвамо Корпорейшн Рус», ныне НПАО «Светогорский ЦБК»): акционеров реестр '
     'не показывает, продавец и пакет — по договору на SEC. Покупатель ООО «Палп Инвест» (ИНН 7842205435) на день '
     'сделки — Тимур Габидуллин 100%, с 13.10.2022 — 94% и Александр Амосов 6%.')}},
 'gb6d97747': {'checked': {'registry_owners': (
     'Российское юрлицо, которое передано, источники не называют: Reebok в России контролировало ООО «Адидас», '
     'FLO получила магазины, а не доли общества (Коммерсантъ, Ведомости). Истории участников для сверки нет. '
     'Проверено 3 декабря 2026 года.')}},
}
NOTE_DROP = [('g889097b8', 'no_profile', 'seller'), ('gb6d97747', 'no_profile', 'buyer'),
             ('gbeafddf2', 'no_profile', 'target'), ('gbeafddf2', 'no_profile', 'buyer'),
             ('ged24607a', 'no_profile', 'buyer')]


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _get(c, field):
    head, _, tail = field.partition('.')
    return (c.get(head) or {}).get(tail) if tail else c.get(field)


def _set(c, field, value):
    head, _, tail = field.partition('.')
    if tail:
        c.setdefault(head, {})[tail] = value
    elif value is None:
        c.pop(field, None)
    else:
        c[field] = value


def _new_id(comps, name):
    import hashlib
    for n in range(1000):
        cid = 'g' + hashlib.sha1(('%s|%d' % (name, n)).encode('utf-8')).hexdigest()[:8]
        if cid not in comps:
            return cid
    raise RuntimeError(name)


def _oneoff_apply(data):
    import fact_edit_guard
    n = 0
    comps = data['companies']
    # заголовки
    for cid, old, new, quote, url in TITLE_EDITS:
        c = _card(data, cid)
        if c.get('title') == new:
            continue
        assert c.get('title') == old, (cid, c.get('title'))
        c['title'] = new
        fact_edit_guard.log(c, 'title', new, quote, url, BY, DAY)
        n += 1
    # проза: точечные замены
    for cid, field, old, new in TEXT_EDITS:
        c = _card(data, cid)
        cur = _get(c, field) or ''
        if new in cur and (old not in cur or old in new):
            continue
        assert cur.count(old) == 1, (cid, field, cur[:200])
        _set(c, field, cur.replace(old, new))
        n += 1
    # g9c218ea2: доля — 65% нидерландской компании, владеющей СТГТ
    c = _card(data, 'g9c218ea2')
    if c['eco'].get('share') != STGT_NEW:
        assert c['eco'].get('share') == STGT_OLD, c['eco'].get('share')
        c['eco']['share'] = STGT_NEW
        fact_edit_guard.log(c, 'eco.share', STGT_NEW, STGT_Q, STGT_URL, BY, DAY)
        n += 1
    # gbeafddf2: день перехода по ЕГРЮЛ
    c = _card(data, 'gbeafddf2')
    if c.get('date') != '2022-05-16':
        assert c.get('date') == '2022' and not c.get('date_basis'), (c.get('date'), c.get('date_basis'))
        c['date'] = '2022-05-16'
        c['date_basis'] = 'registry'
        fact_edit_guard.log(c, 'date', '2022-05-16', BKE_Q, BKE_URL, BY, DAY)
        n += 1
    # gb6d97747: первоисточник — Коммерсантъ, первым в src
    c = _card(data, 'gb6d97747')
    src = c.get('src') or []
    if not src or src[0][1] != KOM_REEBOK:
        src = [s for s in src if s[1] != KOM_REEBOK]
        c['src'] = [['Коммерсантъ', KOM_REEBOK]] + src
        n += 1
    # привязка текста стороны к существующему профилю того же имени
    for cid, role, pid, text_field, quote, url in LINKS:
        c = _card(data, cid)
        if c.get(role) == pid:
            continue
        assert not c.get(role) and pid in comps, (cid, role, c.get(role))
        c[role] = pid
        fact_edit_guard.log(c, role, pid, quote, url, BY, DAY)
        if text_field:
            assert c.get(text_field) == comps[pid]['name'], (cid, c.get(text_field))
            c.pop(text_field)
            fact_edit_guard.log(c, text_field, None, quote, url, BY, DAY)
        n += 1
    # новые профили сторон и предмета
    ids = {}
    for p in NEW_PROFILES:
        c = _card(data, p['card'])
        have = [k for k, v in comps.items() if v.get('name') == p['name'] and v.get('legal_short') == p['legal_short']]
        pid = have[0] if have else _new_id(comps, p['name'])
        ids[p['name']] = pid
        if not have:
            comps[pid] = {'name': p['name'], 'ind': p['ind'], 'desc': p['desc'], 'kpi': [],
                          'legal_short': p['legal_short']}
            n += 1
        if p['role'] == 'target' and c.get('target') != pid:
            assert not c.get('target'), (p['card'], c.get('target'))
            c['target'] = pid
            fact_edit_guard.log(c, 'target', pid, BKE_Q, BKE_URL, BY, DAY)
            n += 1
        if p['role'] == 'buyer' and c.get('buyer') != pid:
            assert not c.get('buyer') and c.get('buyer_name'), (p['card'], c.get('buyer'))
            quote, url = (BKE_Q, BKE_URL) if p['card'] == 'gbeafddf2' else (INSTONE_Q, INSTONE_URL)
            c.pop('buyer_name')
            c['buyer'] = pid
            fact_edit_guard.log(c, 'buyer', pid, quote, url, BY, DAY)
            fact_edit_guard.log(c, 'buyer_name', None, quote, url, BY, DAY)
            n += 1
    # заметки приемки
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    for cid, key, role in NOTE_DROP:
        an = _card(data, cid).get('accepted_notes') or {}
        if role in (an.get(key) or {}):
            an[key].pop(role)
            if not an[key]:
                an.pop(key)
            n += 1
    return n, ids


def _registry_rows(ids, reg_raw):
    import json
    import fns_registry
    rows = json.loads(reg_raw)
    m = 0
    for p in NEW_PROFILES:
        row = {'company_id': ids[p['name']], 'decision': 'confirmed', 'inn': p['inn'], 'reason': p['reason'], 'date': DAY}
        have = [r for r in fns_registry.REGISTRY if r.get('company_id') == row['company_id']]
        if have:
            assert have[0].get('inn') == row['inn'], (row['company_id'], have)
            continue
        assert fns_registry.inn_is_valid(row['inn']), row['inn']
        assert not [r for r in fns_registry.REGISTRY if r.get('inn') == row['inn']], ('ИНН уже у другого профиля', row)
        rows.append(row)
        m += 1
    return m, rows


def _oneoff_main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    reg_path = os.path.join(root, 'pipeline', 'fns_registry.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n, ids = _oneoff_apply(data)
    reg_raw = open(reg_path, encoding='utf-8').read()
    m, rows = _registry_rows(ids, reg_raw)
    if not n and not m:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок базы, %d строк реестра ИНН (профили: %s). Запись — с ключом --write.' % (n, m, ids))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        _n, ids2 = _oneoff_apply(fresh)
        assert ids2 == ids, (ids, ids2)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    if m:
        with open(reg_path, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(rows, ensure_ascii=False, indent=1) + ('\n' if reg_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок базы, %d строк реестра ИНН.' % (n, m))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
