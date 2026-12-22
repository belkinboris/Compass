# -*- coding: utf-8 -*-
"""Приток 22 декабря 2026, 08:20: новая карточка g42d68b56 (Citibank продает акции из-под расписок ЛУКОЙЛа, ММК, «Ростелекома», АФК «Система»).

Структурные поля и источники. Запуск: python3 pipeline/ingest/review.py --write
"""

CARDS = ['g42d68b56']

FIXES = [{'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['Citibank (уведомление держателям расписок)',
          'https://depositaryreceipts.citi.com/adr/common/file.aspx?idf=8236'],
  'quote': 'Citibank, N.A. (the "Depositary"), as depositary for certain terminated Depositary Receipt '
           '("DR") programs of Russian-incorporated issuers, has entered into definitive agreement to sell '
           'the shares underlying these terminated DR programs',
  'url': 'https://depositaryreceipts.citi.com/adr/common/file.aspx?idf=8236',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['Reuters (AOL)', 'https://www.aol.com/articles/citi-confirms-sale-frozen-russian-205919000.html'],
  'quote': 'Citigroup has agreed to sell Russian shares underlying terminated depositary receipt programmes, '
           'including those of sanctioned oil producer Lukoil, to an unidentified buyer, according to a '
           'notice published on Monday.',
  'url': 'https://www.aol.com/articles/citi-confirms-sale-frozen-russian-205919000.html',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['Коммерсантъ', 'https://www.kommersant.ru/doc/9205319'],
  'quote': '«Citibank заключил окончательное соглашение о продаже акций, лежащих в основе этих прекращенных '
           'программ, покупателю, в отношении которого не действуют санкции»,— указано в сообщении.',
  'url': 'https://www.kommersant.ru/doc/9205319',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['РБК', 'https://www.rbc.ru/business/22/12/2026/6b29a477cd3695fde019d8f3'],
  'quote': 'Согласно уведомлению, сделка также предусматривает продажу акций Магнитогорского '
           'металлургического комбината (ММК), «Ростелекома» и АФК «Система».',
  'url': 'https://www.rbc.ru/business/22/12/2026/6b29a477cd3695fde019d8f3',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['ТАСС (Новости Mail)', 'https://news.mail.ru/economics/73564456/'],
  'quote': 'В банке указали, что сделка была проведена с разрешения Минфина и других ведомств США . '
           'Покупатель и сумма не раскрываются.',
  'url': 'https://news.mail.ru/economics/73564456/',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['БИЗНЕС Online', 'https://www.business-gazeta.ru/news/718709'],
  'quote': 'Покупатель не находится под санкциями, а сделка получила необходимые разрешения госорганов, '
           'включая управление по контролю за иностранными активами минфина США (OFAC). Имя приобретателя '
           'Citibank не раскрывает.',
  'url': 'https://www.business-gazeta.ru/news/718709',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['ЛУКОЙЛ (держателям расписок)',
          'https://lukoil.ru/InvestorAndShareholderCenter/Securities/InformationForDRHolders'],
  'quote': '5 мая 2022 года ПАО «ЛУКОЙЛ» уведомило банк-депозитарий Citibank N.A. (далее – Citibank) о '
           'намерении прекратить с 30 декабря 2022 года депозитарные соглашения по программам американских '
           'депозитарных расписок «Уровень 1» и «правило 144А» (далее - АДР).',
  'url': 'https://lukoil.ru/InvestorAndShareholderCenter/Securities/InformationForDRHolders',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['Citibank (уведомление 1 августа 2025)',
          'https://depositaryreceipts.citi.com/adr/common/file.aspx?idf=7248'],
  'quote': 'some shares backing outstanding DRs in the terminated Russian DR Programs listed above have been '
           'released according to the renewed Automatic Conversion process.',
  'url': 'https://depositaryreceipts.citi.com/adr/common/file.aspx?idf=7248',
  'why': 'источник о сделке или ее предыстории, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'date',
  'old': '2026-12-22',
  'new': '2026-12-21',
  'quote': 'Citibank Depositary Receipts December 21, 2026 SPECIAL NOTICE - RUSSIA',
  'url': 'https://depositaryreceipts.citi.com/adr/common/file.aspx?idf=8236',
  'why': 'день уведомления Citibank; день подписания не назван'},
 {'id': 'g42d68b56',
  'field': 'sum',
  'old': None,
  'new': 'Не раскрыта',
  'quote': 'При этом банк не раскрыл ни имя покупателя, ни финансовые условия соглашения.',
  'url': 'https://frankmedia.ru/322832',
  'why': 'финансовые условия банк не раскрыл'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['ПРАЙМ', 'https://1prime.ru/20261222/citibank-876223762.html'],
  'quote': 'Сделка включает акции "Лукойла", Магнитогорского металлургического комбината, "Ростелекома" и '
           'АФК "Система", говорится в уведомлении.',
  'url': 'https://1prime.ru/20261222/citibank-876223762.html',
  'why': 'источник о сделке, прочитан на шаге поиска'},
 {'id': 'g42d68b56',
  'field': 'status',
  'old': 'Обсуждается',
  'new': 'Подписана',
  'quote': '«Citibank заключил окончательное соглашение о продаже акций, лежащих в основе этих прекращенных '
           'программ, покупателю, в отношении которого не действуют санкции»,— указано в сообщении.',
  'url': 'https://www.kommersant.ru/doc/9205319',
  'why': 'окончательное соглашение заключено; о расчетах и закрытии уведомление прямо не говорит'},
 {'id': 'g42d68b56',
  'field': 'ind',
  'old': 'Не определена',
  'new': 'Рынок ценных бумаг',
  'quote': '«Citibank, выступающий в качестве депозитария по ряду прекращенных программ депозитарных '
           'расписок зарегистрированных в России эмитентов, заключил окончательное соглашение о продаже '
           'лежащих в основе этих программ акций покупателю, не находящемуся под санкциями», — отмечается в '
           'документе.',
  'url': 'https://news.mail.ru/economics/73564456/',
  'why': 'продаются пакеты акций из-под депозитарных расписок, эмитенты из разных отраслей'},
 {'id': 'g42d68b56',
  'field': 'asset',
  'old': 'акции «Лукойла», Магнитогорского металлургического комбината, «Ростелекома» и АФК «Система»',
  'new': 'акции четырех российских компаний',
  'quote': 'Citibank продаст акции четырех российских компаний Среди них ЛУКОЙЛ, «Ростелеком» и АФК '
           '«Система»',
  'url': 'https://frankmedia.ru/322832',
  'why': 'предмет — пакеты четырех эмитентов; поименный список — в заголовке и в поле доли (приемка не '
         'принимает в предмете имя одного профиля из списка)'},
 {'id': 'g42d68b56',
  'field': 'src',
  'old': None,
  'new': ['Sostav',
          'https://www.sostav.ru/publication/citibank-dogovorilsya-o-prodazhe-aktsij-chetyrekh-rossijskikh-kompanij-89684.html'],
  'quote': 'JPMorgan продал бумаги Сбербанка, МТС и НМТП, а BNY объявил о продаже акций 15 российских '
           'эмитентов.',
  'url': 'https://www.sostav.ru/publication/citibank-dogovorilsya-o-prodazhe-aktsij-chetyrekh-rossijskikh-kompanij-89684.html',
  'why': 'единственный источник факта о проданных JPMorgan бумагах Сбербанка, МТС и НМТП'}]
