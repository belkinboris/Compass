# -*- coding: utf-8 -*-
"""Сборка карточки gde506a90 (Freedom Holding / Teez), приток 8 декабря 2026.

Freedom Holding Corp. покупает казахстанский маркетплейс Teez. Сделка не закрыта:
8 декабря 2026 Тимур Турлов сказал, что сделку «наверное» завершили, а пресс-служба
Freedom в тот же день уточнила — «на этапе закрытия», идут завершающие процедуры.
Предварительное соглашение (term sheet) подписано в феврале 2026 года — статус
«Подписана» (docs/card_status_dates.md, прецедент ВТБ / «Лабинский» g97679d43:
подписанный term sheet — «Подписана», не «Обсуждается»). Дата карточки остается
8 декабря 2026: день подписания term sheet источники называют только словом
«накануне» (статья 13 февраля), договора купли-продажи — не называют вовсе;
8 декабря — день, когда покупатель назвал себя и этап сделки.
Продавцы прямо не названы (по реестру ТОО «Teez Logistics» принадлежит TEEZ KZ Ltd.,
МФЦА; какое общество и у кого покупает Freedom — не раскрыто), сумма и доля не
раскрыты — поля пустые. Заметка этапа events[0].note — разовым скриптом
pipeline/fix_gde506a90_event_note_2026_12_08.py (review.py список не адресует).
"""
ID = 'gde506a90'
BO = 'https://www.business-gazeta.ru/news/717689'
F_CLOSING = 'https://forbes.kz/articles/sdelka-mezhdu-freedom-i-teez-nahoditsya-na-etape-zakrytiya-0e3304'
F_TERM = 'https://forbes.kz/articles/marketpleys-teez-predvaritelno-dogovorilsya-o-prodazhe-krupnomu-fintehu-ca527c'
F_SALE = 'https://forbes.kz/articles/odin-iz-marketpleysov-kazahstana-prodayut-krupnomu-fintehu-ac77ae'
F_OWNERS = 'https://forbes.kz/articles/pered-sdelkoy-spisok-vladeltsev-marketpleysa-teez-izmenilsya-e1dd61'
F_LEFT = 'https://forbes.kz/articles/marketpleys-teez-pokinuli-dva-soosnovatelya-3e6c82'
F_KASPI = 'https://forbes.kz/articles/prodavtsov-kaspi-zovut-na-freedom-market-ranee-teez-cba910'
AIR = 'https://airpress.kz/technology/turlov-freedom-pokupka-marketplejs-teez/'
BES = 'https://bes.media/news/prodazha-teez-marketpleys-podpisal-predvaritelnoe-soglashenie-s-krupnim-finteh-igrokom/'
OBOROT = 'https://oborot.ru/news/bank-pokupaet-teez-osnovatel-kazanexpress-prodaet-uzhe-vtoroj-svoj-marketplejs-krupnomu-investoru-i264113.html'

Q_BO = 'Freedom Holding Corp. покупает казахстанский маркетплейс Teez, созданный татарстанским предпринимателем, основателем KazanExpress Линаром Хуснуллиным и его партнерами.'
Q_CLOSING = '«Сделка между Freedom и Teez находится на этапе закрытия. Сейчас проходят завершающие процедуры, до окончания которых мы не раскрываем деталей сделки. О ее завершении сообщим дополнительно».'
Q_TERM = 'Казахстанский маркетплейс Teez подписал предварительное соглашение (term sheet) о сделке с крупным финтехпартнером.'
Q_SALE = 'Площадка работает в Казахстане через ТОО «Teez Logistics», зарегистрированное в Караганде.'
Q_OWNERS = 'Исекешев владел компанией единолично, с 12 марта 2026-го учредителем значится Еламан Консультанов.'
Q_LEFT = '«С февраля у маркетплейса Teez появились инвесторы и новые будущие владельцы, которые вошли в управление проектом.'
Q_KASPI = 'К весне 2025-го площадка, по собственным данным, выполняла 11 тысяч заказов в день.'
Q_AIR = 'Сумму покупки стороны не называют.'
Q_BES = 'В компании отметили, что в течение ближайших двух-трёх недель планируют погасить накопленные задолженности перед продавцами и вернуться к стандартному сроку выплат – до 14 дней.'
Q_OBOROT = 'Вызывает некоторое недоумение то, что Линар Хуснуллин не присутствует среди ключевых акционеров маркетплейса.'

Q_DAY = 'Во вторник, 8 декабря, основатель и мажоритарий Freedom Holding Corp. Тимур Турлов подтвердил на пресс-завтраке с журналистами факт покупки его холдингом маркетплейса Teez.'

FIXES = [
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_CLOSING], 'quote': Q_CLOSING,
     'why': 'первоисточник статуса: ответ пресс-службы Freedom — сделка на этапе закрытия'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_TERM], 'quote': Q_TERM,
     'why': 'предварительное соглашение (term sheet) и проверка перед сделкой, февраль 2026'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_SALE], 'quote': Q_SALE,
     'why': 'юрлицо маркетплейса и его учредители по реестру'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_OWNERS], 'quote': Q_OWNERS,
     'why': 'смена владельцев перед сделкой'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_LEFT], 'quote': Q_LEFT,
     'why': 'выход сооснователей из управления, слова Хуснуллина о будущих владельцах'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Forbes Kazakhstan', F_KASPI], 'quote': Q_KASPI,
     'why': 'показатели маркетплейса и история сообщений о продаже'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Airpress.kz', AIR], 'quote': Q_AIR,
     'why': 'сумма не раскрыта, сделка официально не закрыта'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Bes.media', BES], 'quote': Q_BES,
     'why': 'долги перед продавцами маркетплейса на момент term sheet'},
    {'id': ID, 'field': 'src', 'old': None, 'new': ['Oborot.ru', OBOROT], 'quote': Q_OBOROT,
     'why': 'Хуснуллина нет среди акционеров — сооснователь не продавец'},
    {'id': ID, 'field': 'status', 'old': 'Обсуждается', 'new': 'Подписана', 'quote': Q_TERM,
     'why': 'term sheet подписан, покупатель говорит об этапе закрытия; сделка не завершена'},
    {'id': ID, 'field': 'asset', 'old': 'маркетплейс Teez, созданный Линаром Хуснуллиным',
     'new': 'маркетплейс Teez', 'quote': Q_BO,
     'why': 'предмет — именем, без описания; какое общество и какую долю покупают — не раскрыто'},
    {'id': ID, 'field': 'title',
     'old': 'Freedom Holding покупает маркетплейс Teez, созданный Линаром Хуснуллиным',
     'new': 'Freedom Holding покупает Teez', 'quote': Q_BO,
     'why': 'стандарт «X покупает Y» для подписанной сделки; без имени сооснователя — сторона не человек'},
    {'id': ID, 'field': 'date_basis', 'old': None, 'new': 'announcement', 'quote': Q_DAY,
     'why': 'приемка: 8 декабря 2026 — день, когда покупатель подтвердил сделку, а не день подписания; '
            'день term sheet источники не называют («накануне» в статье 13 февраля, «в середине февраля»), '
            'поэтому дата помечена как дата объявления'},
]
