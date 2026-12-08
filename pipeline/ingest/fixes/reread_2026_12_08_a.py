# -*- coding: utf-8 -*-
"""Вычитка 8 декабря 2026, партия a (тексты статей — data/inbox/triage/sources_2026-12-08_a.json;
выписки ЕГРЮЛ — вывод pipeline/fns_owners.py, сохраненный save_source.py под адресом реестра).

Десять карточек досье a, все «изменены после проверки». Отметку получают шесть: gd1130c05, g2d90c4d5,
g7bffe474, g4d7b2e19, g9b4c2e71, g7f1f9992. Без отметки:
  g1f402dc5 (Saber / Embracer) — ждет ответа владельца на вопрос g1f402dc5-is-deal-2026-12-03; источники
    открыты заново, нового нет, правок нет.
  g93df6a58 («К+» / «Комфорт») — ждет ответа владельца на вопрос g93df6a58-parties-2026-12-07 (кого ставить
    сторонами: ФСК и «К+» или общества из реестра); поля вычитаны вчера партией 2026_12_07_b, правок нет.
  g6e759772 («Пятый элемент», Тюмень) и g75283fd4 (помещения «Магнита» в ТРЦ «Премьер») — объявления о
    продаже без покупателя (находка open_lot, бэклог E24); URA.RU по-прежнему отдает роботу заглушку
    (urllib, WebFetch), AiF Тюмень открыт. Правок нет.

Было → стало:
gd1130c05 (Volkswagen → «Арт-Финанс»): источник Expert.ru — 404 (страница удалена) → заменен на Interfax (EN)
  от 27 июля 2023 года о той же сделке (цена €125 млн по отчету VW, закрытие 18 мая); заметка о реестре:
  по ЕГРЮЛ 22.05.2023 из участников ООО «Фольксваген Груп Рус» (сейчас ООО «АГР») вышла Volkswagen Finance
  Luxemburg S.A., 100% — у ООО «АГР Холдинг» (бывшее «Арт-Финанс»).
g7bffe474 (Hyundai → «Арт-Финанс»): заголовок «„Арт-Финанс“ купила…» → «„Арт-Финанс“ купил…» (род — мужской
  для названия без рода, docs/card_title.md); продавец «Hyundai Motor» → «Hyundai Motor и Kia» (ЕГРЮЛ: до
  30.01.2024 Hyundai Motor Company 69,9995%, Kia Corporation 30,0005%; с 31.01.2024 100% у покупателя);
  «Согласования» «Публично не сообщалось» → одобрение правительства и ФАС (Reuters: «received approvals from
  the Russian government and federal anti-monopoly service»), Reuters — в src; «Условия»: истечение опциона
  в январе 2026 года (событие после закрытия) → в «Контекст»; «Оценка»: «—» → вторая версия цены (в декабре
  2023 года Hyundai объявляла 10 тыс. ₽ и убыток 287 млрд вон).
g9b4c2e71 (Т-Технологии / «Циан»): «Согласования»: устаревшее «рекомендацию совет директоров должен
  направить…» → совет директоров рекомендовал принять предложение, цена «справедливой и обоснованной на
  текущий момент» (vc.ru, сообщение «Циана»); «Контекст»: доли акционеров — с оговоркой «по отчету за первое
  полугодие 2026 года» (в ноябре состав акционеров менялся: пакет Левана Назарова).
g7f1f9992 («СМАК»): «Показатели»: пропущенная точка и описание комбината (род занятий) → в «Контекст».
g2d90c4d5 (ИНГ Банк), g4d7b2e19 («Медси») — ок, правок нет (подробности — в ответе для отметки).

Запуск: REVIEW_ONLY=reread_2026_12_08_a python3 pipeline/ingest/review.py [--write]
        python3 pipeline/ingest/fixes/reread_2026_12_08_a.py [--write]          (разовая часть, ПОСЛЕ review.py)
"""

# --- адреса
U_PRIME_HY = 'https://1prime.ru/business/20240126/842897478.html'
U_REUTERS_HY = 'https://ca.finance.yahoo.com/news/hyundai-finalises-russia-exit-local-093622929.html'
U_FNS_HY = 'https://api-fns.ru/api/egr?req=7801463902'
U_IFX_VW = 'https://interfax.com/newsroom/top-stories/93021/'
U_EXPERT_VW = ('https://expert.ru/2023/07/27/volkswagen-raskryl-stoimost-sdelki-po-prodazhe-svoyego-'
               'rossiyskogo-biznesa/')
U_VC_CIAN = 'https://vc.ru/money/3304677-cian-rekomendoval-prinyat-predlozhenie-t-tehnologiy?from=rss'

# --- цитаты (дословно из сохраненных текстов и выдачи API-ФНС)
Q_PRIME_HY = ('Российская "Арт-Финанс", владеющая бывшим заводом Volkswagen в России, закрыла сделку по '
              'приобретению завода Hyundai в Санкт-Петербурге')
Q_REUTERS_APPR = ('The Russian buyer, Art-Finance, said it had finalised the purchase of Hyundai\'s St. Petersburg '
                  'plants on Jan. 24, and received approvals from the Russian government and federal anti-monopoly '
                  'service.')
Q_REUTERS_PRICE = ('Hyundai Motor said in December it planned to sell its Russian assets for 10,000 roubles '
                   '($111.69), taking a 287 billion won ($214.7 million) loss.')
Q_FNS_HY = ('ЕГРЮЛ (API-ФНС), ООО "АВТОЗАВОД АГР" (бывшее ООО "Хендэ Мотор Мануфактуринг Рус"), ИНН 7801463902: '
            '2012-11-16 | было: — | стало: КИА МОТОРС КОРПОРЕЙШН 30,0005%; КОРПОРАЦИЯ "ХЕНДЭ МОТОР КОМПАНИ" '
            '69,9995% … 2024-01-31 | было: КИА КОРПОРЕЙШН 30,0005% | стало: ООО "АГР ХОЛДИНГ" (ИНН 9722040390) 100% '
            '(в выписке egr: доля КОРПОРАЦИИ "ХЕНДЭ МОТОР КОМПАНИ" 69,9995% и доля КИА КОРПОРЕЙШН 30,0005% — '
            'ДатаОконч 2024-01-30)')
Q_IFX_VW = ('German automaker Volkswagen has confirmed that the price of the deal in which it sold its Russian '
            'business to Art-Finance LLC, a company affiliated with auto dealer Avilon, was 125 million euros.')

FIXES = [
    # ---------------- g7bffe474 — род глагола: «Арт-Финанс» — название без рода
    {'id': 'g7bffe474', 'field': 'title',
     'old': '«Арт-Финанс» купила бывший завод Hyundai в Санкт-Петербурге',
     'new': '«Арт-Финанс» купил бывший завод Hyundai в Санкт-Петербурге',
     'quote': Q_PRIME_HY, 'url': U_PRIME_HY,
     'why': 'вычитка 8 декабря 2026: род глагола по docs/card_title.md — название без рода («Арт-Финанс») '
            'мужского рода, как в карточке той же компании о Volkswagen'},
    {'id': 'g7bffe474', 'field': 'src', 'old': None, 'new': ['Reuters', U_REUTERS_HY],
     'quote': Q_REUTERS_APPR, 'url': U_REUTERS_HY,
     'why': 'вычитка 8 декабря 2026: сообщение «Арт-Финанс» об одобрении сделки правительством и ФАС и '
            'объявленная Hyundai цена 10 тыс. ₽'},
    # ---------------- gd1130c05 — замена удаленной страницы Expert.ru
    {'id': 'gd1130c05', 'field': 'src', 'old': None, 'new': ['Interfax (EN) — цена', U_IFX_VW],
     'quote': Q_IFX_VW, 'url': U_IFX_VW,
     'why': 'вычитка 8 декабря 2026: Expert.ru о раскрытии цены отдает 404; та же новость (отчет VW за I '
            'полугодие 2023 года, €125 млн) — у Interfax'},
]


# Разовая часть: проза, продавец (с fact_log), источник 404, заметки о реестре.
#     python3 pipeline/ingest/fixes/reread_2026_12_08_a.py [--write]
ONEOFF_BY, ONEOFF_DAY = 'reread_2026_12_08_a_oneoff', '2026-12-08'

# (карточка, поле, было, стало) — замена куска прозы
REPLACE = (
    ('g7bffe474', 'law.terms',
     ' Срок истек в январе 2026 года: компания им не воспользовалась — по неофициальным данным, из-за санкций и '
     'продолжающегося конфликта.',
     ''),
    ('g7bffe474', 'eco.context',
     'в Сестрорецке запущен выпуск машин Omoda.',
     'в Сестрорецке запущен выпуск машин Omoda.\n\nСрок опциона на обратный выкуп истек в январе 2026 года: '
     'Hyundai Motor им не воспользовалась — по неофициальным данным, из-за санкций и продолжающегося конфликта. '
     'По ЕГРЮЛ, до сделки 69,9995% долей завода принадлежали Hyundai Motor Company, а 30,0005% — Kia Corporation; '
     '31 января 2024 года все 100% перешли к покупателю.'),
    ('g7bffe474', 'law.appr',
     'Публично не сообщалось',
     'По словам «Арт-Финанс», сделку одобрили правительство России и ФАС.'),
    ('g7bffe474', 'eco.val',
     '—',
     'Цену источники называют по-разному: в декабре 2023 года Hyundai Motor объявила, что продает российские '
     'активы за 10 тыс. ₽ и потеряет на этом 287 млрд вон; позже сумму сделки называли как 140 тыс. вон '
     '(около $97).'),
    ('g9b4c2e71', 'law.appr',
     ' Рекомендацию акционерам совет директоров должен направить в первые 15 дней после получения предложения.',
     ' В декабре 2026 года совет директоров рекомендовал акционерам принять предложение и назвал цену '
     '«справедливой и обоснованной на текущий момент».'),
    ('g9b4c2e71', 'eco.context',
     'Крупнейший акционер «Циана» — основатель фонда Elbrus Capital',
     'По отчету за первое полугодие 2026 года крупнейший акционер «Циана» — основатель фонда Elbrus Capital'),
    ('g7f1f9992', 'eco.target_fin',
     '207,3 млн ₽ Это старейший хлебозавод Свердловской области: комбинат работает с 1927 года, в группе '
     '«Макфа» — с 2000 года.',
     '207,3 млн ₽.'),
    ('g7f1f9992', 'eco.context',
     'АО «СМАК» — екатеринбургский производитель хлеба и кондитерских изделий, входил в группу «Макфа».',
     'АО «СМАК» — екатеринбургский производитель хлеба и кондитерских изделий, старейший хлебозавод '
     'Свердловской области: комбинат работает с 1927 года, в группе «Макфа» — с 2000 года.'),
)

# Факты: (карточка, поле, было, стало, цитата, адрес).
FACTS = (
    ('g7bffe474', 'seller', 'Hyundai Motor', 'Hyundai Motor и Kia', Q_FNS_HY, U_FNS_HY),
)
LOGGED = ('seller',)

# Источник, отдающий 404 (замена — запись FIXES выше): (карточка, адрес)
SRC_DROP = (('gd1130c05', U_EXPERT_VW),)

NOTES = {
    'gd1130c05': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «АГР» (ИНН 5042059767, ранее ООО «Фольксваген Груп Рус») по API-ФНС, '
        '8 декабря 2026 года: с 2014 года Volkswagen Finance Luxemburg S.A. (группа Volkswagen); 22.05.2023 → '
        'ООО «АГР Холдинг» (ИНН 9722040390, прежнее имя ООО «Арт-Финанс») 100%; 19.06.2023 — 0,0001% у Андрея '
        'Павловича. Продажа доли.')}},
    'g7bffe474': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «Автозавод АГР» (ИНН 7801463902, ранее ООО «Хендэ Мотор Мануфактуринг '
        'Рус») по API-ФНС, 8 декабря 2026 года: с 2012 года Hyundai Motor Company 69,9995% и Kia (Kia Motors, '
        'с 2022 года Kia Corporation) 30,0005%; обе доли — по 30.01.2024; 31.01.2024 → ООО «АГР Холдинг» '
        '(ИНН 9722040390, прежнее имя ООО «Арт-Финанс») 100%. Продажа доли, продавцов двое.')}},
}


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _get(c, field):
    if '.' in field:
        part, key = field.split('.')
        return (c.get(part) or {}).get(key)
    return c.get(field)


def _set(c, field, value):
    if '.' in field:
        part, key = field.split('.')
        c[part][key] = value
    elif value is None:
        c.pop(field, None)
    else:
        c[field] = value


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _absorb(c, field):
    """Запись таблицы правок на это поле остается «примененной»: ее отпечаток — в proofread_absorbed."""
    import review
    for f in review.FIXES:
        if f.get('id') == c['id'] and f.get('field') == field and f.get('new') is not None:
            fp = review.fix_fingerprint(f['new'])
            lst = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
            if fp not in lst:
                lst.append(fp)


def _oneoff_apply(data):
    import fact_edit_guard
    n = 0
    for cid, field, old, new in REPLACE:
        c = _card(data, cid)
        text = _get(c, field)
        if old == text and new == text:
            continue
        if new and (text == new or (old != text and new in text)):     # уже применено
            continue
        if not new and old not in text:                                   # удаление уже применено
            continue
        assert text.count(old) == 1, (cid, field, old[:60])
        _absorb(c, field)
        _set(c, field, text.replace(old, new))
        n += 1
    for cid, field, old, new, quote, url in FACTS:
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _absorb(c, field)
            _set(c, field, new)
            if field in LOGGED:
                fact_edit_guard.log(c, field, new, quote, url, ONEOFF_BY, ONEOFF_DAY)
            n += 1
    for cid, url in SRC_DROP:
        c = _card(data, cid)
        keep = [s for s in c.get('src') or [] if not (isinstance(s, list) and len(s) > 1 and s[1] == url)]
        if len(keep) != len(c.get('src') or []):
            c['src'] = keep
            n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    return n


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
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _oneoff_apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()
    fresh = json.loads(fresh_raw)
    _oneoff_apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
