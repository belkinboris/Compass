# -*- coding: utf-8 -*-
"""Вычитка 2 декабря 2026, партия r1202a: точечные правки шести карточек по статьям.

gb8717464 («Союзмультфильм»): фразу «Пресс-служба Минфина назвала покупателем Сбербанк, но потом
  отозвала комментарий» (extra) держал только текст, которого нет в источниках карточки, — добавлен
  источник Moskvich Mag, где это сказано. В профиле студии собственник «Сбербанк — 100%» со ссылкой
  на РБК: РБК долю не называет, МК (ТАСС со ссылкой на Минфин) пишет «контрольный пакет» — доля снята,
  источник заменен.
g84cc7a39 («Петербургтеплоэнерго»): тип «Реорганизация» (ст. 57–58 ГК — присоединение, слияние,
  выделение; сайт подписывает стороны «Правопреемник» и «Присоединяемое общество») не подходит:
  юрлица не реорганизовывались, 100% долей ООО перешли от АО «Газпром теплоэнерго» к ООО «Газпром
  энергохолдинг» (Деловой Петербург, СПАРК). Тип — M&A; цена и возмездность не раскрыты, поэтому
  заголовок — формула владельца «Z вышел из капитала Y» (26 ноября 2026), а не «купил».
gc7143483 («Фриголайн Евразия»): отчетность Frigo DebtCo plc за первое полугодие 2026 года называет
  цену — €11,0 млн (сумма была «—»); доля — по форме «100% доли в ООО»; весной 2026 года Frigoglass
  объявила о ЗАВЕРШЕНИИ продажи (в карточке — «объявлена заранее — весной»); корректировка цены —
  условие, объявленное при подписании, а не факт; согласования — с названием органов.
g221460e5 (база у «Масловского»): разговорное «прицепом взять… с этим довеском» переписано.
g90784f0a (лагерь в Усть-Качке): «приносит ежемесячную прибыль» — слова продавца из объявления, а не
  факт; в заголовке «₽» по стандарту.
gb4d5ef43 (Crowne Plaza): «Кавказский узел» — материал иноагента ООО «МЕМО» (пометка на самой
  странице), источником быть не может; кассация 24 марта 2026 года держалась только на нем и
  касалась дела о взыскании ущерба — снята. День решения первой инстанции в статьях не назван,
  карточка сама это признавала («взят день сообщения») — дата годом.

    python3 pipeline/archive/2026-12/reread_r1202a.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard  # noqa: E402
import mass_edit_guard  # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
BY, DAY = 'вычитка r1202a, 02.12.2026', '2026-12-02'

MK = 'https://tula.mk.ru/economics/2025/09/30/sberbank-kupil-soyuzmultfilm-kotoryy-suditsya-s-tulskimi-kommersantami.html'
MOSKVICH = 'https://moskvichmag.ru/gorod/kanikuly-v-prostokvashino-zakonchilis-soyuzmultfilm-privatizirovali-za-112-mlrd-rublej/'
DP = 'https://www.dp.ru/a/2026/10/23/gazprom-smenil-vladelca'
FRIGO = 'https://www.frigoglass.com/media/us0ninfg/1-frigo-debtco-plc-fs-june-2026.pdf'
REFIND = 'https://refindustry.com/news/market-news/frigoglass-group-agrees-to-sell-russian-subsidiary-pending-approvals/'
MILBANK = 'https://www.milbank.com/en/news/milbank-advises-frigoglass-in-connection-with-sale-of-its-russian-refrigeration-business.html'
ABIREG = 'https://abireg.ru/newsitem/118711-proizvodstvennuyu-bazu-u-industrialnogo-parka-maslovskiy-prodayut-pochti-za-400-mln-rubley/'
URA = 'https://ura.news/news/1053141355'
KAVKAZ = 'https://www.kavkaz-uzel.eu/articles/421886'
RAPSI = 'https://www.rapsinews.ru/judicial_news/20260130/311554957.html'

Q_DP = ('ООО "Петербургтеплоэнерго" сменило собственника 15 октября. По данным системы "СПАРК–Интерфакс", с этого '
        'момента компания целиком принадлежит ООО "Газпром энергохолдинг", единственный владелец которого — ПАО '
        '"Газпром". До того доли "Петербургтеплоэнерго" принадлежали АО "Газпром теплоэнерго".')
Q_FRIGO = ('Following the receipt of all applicable U.S., European, and Russian regulatory approvals, the Group completed '
           'the sale of its entire shareholding in Frigoglass Eurasia LLC (“Frigoglass Eurasia”) which conducts the '
           'Frigoglass Group’s operations in Russia, on 26 May 2026 for a consideration of €11.0 million '
           '(перевод: за 11 млн евро)')

# (карточка, поле, было, стало, цитата, адрес)
EDITS = [
    ('g84cc7a39', 'type', 'Реорганизация', 'M&A', Q_DP, DP),
    ('g84cc7a39', 'title', '«Газпром энергохолдинг» стал единственным владельцем «Петербургтеплоэнерго»',
     '«Газпром теплоэнерго» вышел из капитала «Петербургтеплоэнерго»', Q_DP, DP),
    ('g84cc7a39', 'eco.share', '100% ООО «Петербургтеплоэнерго»', '100% доли в ООО «Петербургтеплоэнерго»', Q_DP, DP),
    ('gc7143483', 'sum', None, '€11 млн', Q_FRIGO, FRIGO),
    ('gc7143483', 'eco.sum', '—', '€11 млн', Q_FRIGO, FRIGO),
    ('gc7143483', 'sum_basis', None, 'disclosed', Q_FRIGO, FRIGO),
    ('gc7143483', 'eco.share',
     '100% «Фриголайн Евразия» — прежние акционеры: нидерландское (99,96%) и кипрское (0,04%) подразделения Frigoglass',
     '100% доли в ООО «Фриголайн Евразия»', Q_FRIGO, FRIGO),
    ('gc7143483', 'eco.context',
     'Эта продажа была объявлена заранее — весной, с условием полного ухода Frigoglass с российского рынка в пользу '
     'стратегического инвестора. Завод работает с 2000 года: выпускает холодильное оборудование, под 250 тысяч штук '
     'в год, полный цикл — от покраски металла до финальных электротестов.',
     'Весной 2026 года Frigoglass объявила о завершении продажи российского бизнеса стратегическому инвестору; с этой '
     'сделкой группа полностью ушла с российского рынка. Завод работает с 2000 года: выпускает холодильное '
     'оборудование, под 250 тысяч штук в год, полный цикл — от покраски металла до финальных электротестов.',
     'The buyer is a strategic investor with significant experience in Frigoglass Eurasia’s sector and region. '
     'Upon completion of the transaction, the Group fully exited the Russian market and ceased its operations in Russia.',
     FRIGO),
    ('gc7143483', 'law.terms',
     'Цену сделки скорректировали по российским правилам для таких сделок: обязательная 60-процентная скидка от '
     'оценочной стоимости актива и заметный налог на выход, который платит покупатель. Вместе с продажей Frigoglass '
     'подписала с заводом лицензионные соглашения и соглашения о товарных знаках: за единовременную фиксированную плату '
     'завод получил исключительное право выпускать и продавать холодильные витрины по технологии группы — только в '
     'России и до конца 2030 года.',
     'По условиям, объявленным при подписании, цена корректируется по российским требованиям: обязательная скидка 60% '
     'от оценочной стоимости актива и значительный налог на выход, который платит покупатель. Вместе с продажей '
     'Frigoglass подписала с заводом лицензионные соглашения и соглашения о товарных знаках: за единовременную '
     'фиксированную плату завод получил исключительное право выпускать и продавать холодильные витрины по технологии '
     'группы — только в России и до конца 2030 года.',
     'The purchase price will be adjusted according to Russian regulatory requirements, including a mandatory 60% '
     'discount on the appraised value and significant exit taxes payable by the buyer.', REFIND),
    ('gc7143483', 'law.appr',
     'Международная сторона сделки шла медленно: соглашение подписали 2 сентября 2025 года, а закрыли только 26 мая '
     '2026-го — почти девять месяцев ушло на одобрения регуляторов четырех стран, включая США.',
     'Сделку одобрили власти России (правительственная комиссия по контролю за иностранными инвестициями), Нидерландов '
     '(МИД), Кипра (Минфин) и США (OFAC). Соглашение подписано 2 сентября 2025 года, сделка закрыта 26 мая 2026 года.',
     'These include the Russian Government Commission on the Control of Foreign Investments, the Ministry of Foreign '
     'Affairs of the Netherlands, the Ministry of Finance of Cyprus, and the U.S. Department of the Treasury’s Office of '
     'Foreign Assets Control. … The transaction was announced on September 2, 2025, and closed on May 26, 2026, following '
     'the receipt of governmental approvals from authorities in Russia, the Netherlands, Cyprus and the United States.',
     MILBANK),
    ('g90784f0a', 'title',
     'Детский лагерь у санатория «Усть-Качка» в Пермском крае выставлен на продажу за 90 млн рублей',
     'Детский лагерь у санатория «Усть-Качка» в Пермском крае выставлен на продажу за 90 млн ₽',
     'В Пермском крае продают действующий детский лагерь, расположенный рядом с популярным санаторием «Усть-Качка». '
     'Стоимость актива составляет 90 млн рублей.', URA),
    ('g90784f0a', 'eco.context',
     'Лагерь уже работает и приносит ежемесячную прибыль, запустить смены можно сразу после покупки без долгого ввода '
     'в эксплуатацию. В 500 метрах строят аквапарк — по словам продавца, это должно сделать место более привлекательным '
     'для туристов.',
     'По словам продавца, лагерь работает и приносит прибыль каждый месяц, а смены можно начать сразу после покупки, '
     'без долгого ввода в эксплуатацию. В 500 метрах от лагеря строят аквапарк — продавец считает, что это сделает '
     'место привлекательнее для туристов.',
     '«Прдается детский центр-лагерь в районе Усть-Качки. Приносит ежемесячную прибыль. Полностью готов к запуску смен '
     'сразу после покупки. Не требуется долгий ввод в эксплуатацию.» … Продавец уточняет, что в 500 метрах от лагеря '
     'строят аквапарк, что должно повысить туристическую привлекательность объекта.', URA),
    ('gb4d5ef43', 'date', '2026-01-30', '2026',
     'РОСТОВ-НА-ДОНУ, 30 янв — РАПСИ. Октябрьский районный суд Краснодара обратил в доход государства гостиницу '
     'Crownе Plaza… сообщили РАПСИ в Объединенной пресс-службе судов Краснодарского края. — день сообщения; дня '
     'решения суда ни один источник не называет', RAPSI),
    ('gb4d5ef43', 'law.appr',
     'Решение суда районного уровня обращено к немедленному исполнению. Ответчики обжаловали его: 24 марта 2026 года '
     'Четвертый кассационный суд общей юрисдикции отказал в пересмотре, взыскание признано законным и обоснованным. '
     'День решения суда первой инстанции в статьях не назван — взят день сообщения о нем, 30 января 2026 года.',
     'Решение Октябрьского районного суда Краснодара обращено к немедленному исполнению; объединенная пресс-служба '
     'судов Краснодарского края сообщила о нем 30 января 2026 года, день самого решения в источниках не назван.',
     '«Рассмотрев материалы дела, суд удовлетворил исковые требования <…> Решение суда обращено к немедленному '
     'исполнению», — уточнили в суде.', RAPSI),
]

CTX_OLD = ('К базе можно прицепом взять молочный бизнес — оптовую торговлю сырым молоком с парком в 22 грузовика КАМАЗ '
           '(цистерны на 10–22 тонны); с этим довеском цена вырастет до 415 млн ₽.')
CTX_NEW = ('Вместе с базой продавец предлагает молочный бизнес — оптовую торговлю сырым молоком, 22 грузовика КАМАЗ с '
           'цистернами на 10–22 тонны; с ним цена вырастет до 415 млн ₽.')
CTX_Q = ('Вместе с недвижимостью покупателю предлагают приобрести бизнес по оптовой продаже сырого молока с парком из '
         '22 молоковозов. … При покупке базы вместе с молочным бизнесом стоимость сделки увеличится на 20 млн рублей — '
         'до 415 млн рублей. В состав бизнеса входят 22 автомобиля КАМАЗ с цистернами вместимостью от 10 до 22 тонн.')
Q_MOSKVICH = ('После публикации РБК в Минфине сообщили, что покупателем пакета акций все-таки выступил Сбербанк, однако '
              'вскоре пресс-служба министерства отозвала свой комментарий.')
Q_MK = 'Контрольный пакет акций пр был приобретен ПАО «Сбербанк».'


def get(card, field):
    if '.' in field:
        head, tail = field.split('.', 1)
        return (card.get(head) or {}).get(tail)
    return card.get(field)


def put(card, field, value):
    if '.' in field:
        head, tail = field.split('.', 1)
        card.setdefault(head, {})[tail] = value
    else:
        card[field] = value


def apply(data):
    by = {d['id']: d for d in data['deals']}
    n = 0
    for cid, field, old, new, quote, url in EDITS:
        c = by[cid]
        if get(c, field) == new:
            continue
        assert get(c, field) == old, (cid, field, get(c, field))
        put(c, field, new)
        fact_edit_guard.log(c, field, new, quote, url, BY, DAY)
        n += 1
    # Масловский: одна фраза контекста
    c = by['g221460e5']
    if CTX_OLD in c['eco']['context']:
        c['eco']['context'] = c['eco']['context'].replace(CTX_OLD, CTX_NEW)
        fact_edit_guard.log(c, 'eco.context', CTX_NEW, CTX_Q, ABIREG, BY, DAY)
        n += 1
    else:
        assert CTX_NEW in c['eco']['context'], 'g221460e5: контекст изменился'
    # Союзмультфильм: источник для слов об отозванном комментарии Минфина
    c = by['gb8717464']
    if not any(len(s) > 1 and s[1] == MOSKVICH for s in c['src']):
        c['src'].append(['Moskvich Mag', MOSKVICH])
        fact_edit_guard.log(c, 'src', MOSKVICH, Q_MOSKVICH, MOSKVICH, BY, DAY)
        n += 1
    own = data['companies']['g5e535262']['ownership'][0]
    if own.get('share') is not None:
        assert own['id'] == 'g28ff15bb' and own['share'] == '100%', own
        own['share'] = None
        own['source'] = ['МК в Туле', MK]
        fact_edit_guard.log(c, 'target.ownership', 'Сбербанк, доля не раскрыта', Q_MK, MK, BY, DAY)
        n += 1
    # Crowne Plaza: материал иноагента — не источник (docs/sources_legal.md)
    c = by['gb4d5ef43']
    if any(len(s) > 1 and s[1] == KAVKAZ for s in c['src']):
        c['src'] = [s for s in c['src'] if not (len(s) > 1 and s[1] == KAVKAZ)]
        assert KAVKAZ not in json.dumps(c, ensure_ascii=False), 'gb4d5ef43: ссылка осталась вне src'
        n += 1
    return n


def main(write):
    raw = open(DATA, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(DATA, encoding='utf-8').read()
    fresh = json.loads(fresh_raw)
    apply(fresh)
    with open(DATA, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок.' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
