# -*- coding: utf-8 -*-
"""Вычитка 30 декабря 2026, партия p1230b: точечные правки прозы и заметок приемки, которые таблица FIXES не
принимает (вырезать предложение из середины поля, перенести предложение в другое поле, accepted_notes). Было → стало
и доказательства — докстрока pipeline/ingest/fixes/reread_2026_12_30_p1230b.py; тексты статей —
data/inbox/triage/sources_2026-12-30_p1230b.json; реестр — pipeline/party_legal_names.py и pipeline/fns_owners.py
(API-ФНС, 30.12.2026, без --write).

Поля-факты (fact_edit_guard.FACT_FIELDS) партия не меняет: только eco.val, eco.target_fin, eco.context,
accepted_notes и порядок src (первоисточник первым), поэтому fact_edit_guard.log не нужен; fact_edit_guard.unbacked проверяется все равно.

    python3 pipeline/archive/2026-12/reread_p1230b.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_p1230b.py --write
"""

# ------------------------------------------------------------------ gb0c53f48 (Альфа-Банк / «Медси»)
# «Оценка и дисконт» несла наш собственный расчет («По расчету «Компаса», … пакет … стоил бы около 2,3 млрд ₽, а вся
# компания … около 103 млрд ₽»): ни один источник этих чисел не называет, а цену декабрьского пакета никто не раскрывал
# (docs/card_money.md, «Вычисленное нами… пока число не назовёт источник, это наш расчёт, а не факт»; WRITING_BRIEF.md:
# «Не округлять и не пересчитывать, если этого нет в источнике»). «Ориентир» тоже наша связка: источники не говорят,
# что банк купил пакет по цене закрытой подписки. Остается факт из сообщения «Медси» о решении совета директоров
# (протокол № 317 от 25.12.2026, заседание 22.12.2026): «определить цену размещения дополнительных обыкновенных акций …
# размещаемых по закрытой подписке … – 1 257 (Одна тысяча двести пятьдесят семь) рублей 02 копейки».
MEDSI_VAL_OLD = ('Цену пакета стороны не назвали. Ориентир — цена, которую совет директоров «Медси» 22 декабря 2026 '
                 'года установил для новых акций по закрытой подписке: 1 257,02 ₽ за акцию. По расчету «Компаса», при '
                 'такой цене пакет из 1,8 млн акций стоил бы около 2,3 млрд ₽, а вся компания до выпуска новых акций — '
                 'около 103 млрд ₽.')
MEDSI_VAL_NEW = ('Цену пакета стороны не назвали. Совет директоров «Медси» 22 декабря 2026 года установил цену новых '
                 'акций, которые компания размещает по закрытой подписке: 1 257,02 ₽ за акцию.')
MEDSI_VAL_Q = ('определить цену размещения дополнительных обыкновенных акций Акционерного общества «Группа компаний '
               '«Медси», размещаемых по закрытой подписке (регистрационный номер дополнительного выпуска '
               '1-01-62024-H-003D, дата государственной регистрации – 13.07.2026 г.) – 1 257 (Одна тысяча двести '
               'пятьдесят семь) рублей 02 копейки за одну обыкновенную акцию Акционерного общества «Группа компаний '
               '«Медси». 2.3. Дата проведения заседания совета директоров эмитента, на котором приняты решения: '
               '22.12.2026 г.')
# Цена в сообщении записана словами и цифрами («1 257 … рублей 02 копейки»), а проверка чисел prose_gate ищет
# в цитате «1257,02» одним числом, а день заседания записан датой «22.12.2026 г.», и «22 декабря» проверка в ней
# не узнает. Это те же цена и день другой записью, поэтому от проверки прозы ожидается ровно одна находка — об этих
# двух числах; любая другая находка останавливает скрипт.
MEDSI_VAL_NUMBER_FORMAT = 'в тексте числа, которых нет в цитатах: 1257.02, 22'
# Заметка приемки отстала от карточки: «2,2%» стоит в предмете и доле, law.terms пустое, в eco.val — не только оценка.
MEDSI_NOTE_OLD1 = 'в eco.val — оценка компании перед IPO, а не цена пакета.'
MEDSI_NOTE_NEW1 = ('в eco.val — цена новых акций по закрытой подписке и оценка компании перед IPO, а не цена пакета; '
                   'наш расчет стоимости пакета по цене подписки снят вычиткой p1230b (30.12.2026): источники его не '
                   'называют.')
MEDSI_NOTE_OLD2 = 'около 2,2% (расчет, в карточку числом не внесен).'
MEDSI_NOTE_NEW2 = 'около 2,2% — разница долей из сообщения банка (4,8544% и 7,0559%), так записаны предмет и доля.'
MEDSI_NOTE_OLD3 = ' Условия в law.terms относятся к октябрьскому входу и фонду для клиентов, в тексте это оговорено.'
MEDSI_NOTE_NEW3 = (' Условия октябрьского входа банка и фонда для клиентов к декабрьскому пакету источники не относят — '
                   'law.terms пустое (второе чтение 29.12.2026).')

# ------------------------------------------------------------------ g919add92 (собственники РМК / ХРЭБ флота)
# Вопрос placement: «Показатели» — числа о покупаемой компании; мнение аналитика о том, что базе нужно внешнее
# финансирование, — не показатель. Переносится к абзацу о Бурмистрове в «Контексте». EastRussia 30.12.2026: «Выручка
# базы в 2025 году составила 264,5 млн рублей при чистой прибыли 13,3 млн рублей, поэтому Бурмистров указывает на
# необходимость внешнего финансирования для модернизации».
KHREB_FIN_CUT = ' По оценке Михаила Бурмистрова из Infoline-Аналитики, для модернизации базе нужно внешнее финансирование.'
KHREB_CTX_AFTER = 'а зимний ремонт совпадает с минтаевой путиной.'
KHREB_CTX_ADD = ' Он же считает, что для модернизации базе нужно внешнее финансирование.'
KHREB_Q = ('Выручка базы в 2025 году составила 264,5 млн рублей при чистой прибыли 13,3 млн рублей, поэтому Бурмистров '
           'указывает на необходимость внешнего финансирования для модернизации.')

# ------------------------------------------------------------------ g44155306 («Т-Технологии» / Selectel)
# Заметка приемки отстала от карточки в двух местах: (1) консультантов сторон с 29.12.2026 назвали сами фирмы в
# Telegram (ALUMNI Partners: «консультировала МКПАО «Т-Технологии» … в сделке по приобретению 58% акций АО «Селектел»»;
# White Square: «выступила юридическим консультантом акционеров … Selectel в сделке по продаже МКПАО «Т-Технологии» …
# более 58% акций»), а заметка говорит «не названы»; (2) «Солнечный ветер» стоит в поле продавца по Интерфаксу
# («Продавцами выступили … компания Servertech Holding Ltd., а также фонд «Солнечный ветер»»), а заметка говорит,
# что продавцом его источники не называют.
SEL_NOTE_OLD1 = ('АО «Солнечный ветер» и ООО «Яркость Света» — управляющий товарищ «Тир Пять Инвестиции» и общество '
                 'Геворка Вермишяна, названы как владельцы до сделки, продавцами их источники не называют.')
SEL_NOTE_NEW1 = ('АО «Солнечный ветер» — управляющий товарищ «Тир Пять Инвестиции»: продавцом его называет Интерфакс '
                 '(«фонд «Солнечный ветер»»), он в поле продавца; ООО «Яркость Света» — общество Геворка Вермишяна, '
                 'названо как владелец до сделки, продавцом его источники не называют.')
SEL_NOTE_OLD2 = ('Консультанты по сделке на 58% не названы ни в релизах, ни в газетах; ALUMNI Partners работала в '
                 'прошлогодней сделке.')
SEL_NOTE_NEW2 = ('Консультантов сторон 29.12.2026 назвали сами фирмы в своих Telegram-каналах: ALUMNI Partners — '
                 'покупателя, White Square — акционеров-продавцов (в «Команде сделки»); в релизах и газетах их нет.')
# Находки entity_in_source по текстам, сохраненным в этой вычитке: ООО «Озон банк» (лента «Ведомостей»: «Эксперт РА»
# повысил рейтинг) и АО «АБЗ-Дорстрой» (лента «Фонтанки») — чужие новости на страницах, не стороны.
SEL_NOTE_ADD = (' ООО «Озон банк» и АО «АБЗ-Дорстрой» — из лент чужих новостей на страницах «Ведомостей» и «Фонтанки», '
                'к сделке отношения не имеют (вычитка p1230b).')
# Находка disclosure_unchecked: сообщения прочитаны (disclosure.py --card g44155306 и сообщения на e-disclosure в src).
SEL_DISCLOSURE = ('сообщения о существенных фактах с 2026-12-11 по 2027-01-01, disclosure.1prime.ru: Selectel (ИНН '
                  '7810962785) — 18, прочитано 9; Группа Т-Технологии (ИНН 2540283195) — 23, прочитано 12; о сделке в '
                  'них: сообщения от 29.12.2026 на e-disclosure (в источниках карточки: 4625216, 4625214, 4625213, '
                  '4625222) — МКПАО «Т-Технологии» 25 декабря 2026 года получило право прямо распоряжаться 303 250 360 '
                  'голосами АО «Селектел» (58,045%), вместе с косвенным через МКООО «Каталитик Пипл» — 82,928%; '
                  'Servertech Holding Ltd — с 38,594% до 6,504%, инвестиционное товарищество «Тир Пять Инвестиций» — с '
                  '28,8643% до 4,8643%; цены в сообщениях нет (вычитка p1230b)')


# ------------------------------------------------------------------ первоисточник первым в src (вопрос primary_source)
# gb0c53f48: РБК и Коммерсантъ пересказывают сообщение банка («Это следует из сообщения банка на сайте Центра
#   раскрытия корпоративной информации»); само сообщение АО «Альфа-Банк» открыто через ленту ПРАЙМ и стоит в src
#   четвертым — ставится первым.
# g44155306: РБК пересказывает пресс-релиз («Об этом говорится в сообщении компании, поступившем в РБК»); релиз
#   МКПАО «Т-Технологии» (PDF на cdn.t-static.ru) открыт и стоит в src вторым — ставится первым.
# Состав src не меняется, только порядок; пост в канале порядок источников не помнит (send_telegram.post_snapshot).
SRC_FIRST = {
    'gb0c53f48': 'https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=7728168971&guid=%7B55D4DDC7-48CD-413C-9623-1197C388990A%7D',
    'g44155306': 'https://cdn.t-static.ru/static/documents/ac058538-38f7-4144-a984-899bb0b88719.pdf',
}


def _src_first(c, url):
    src = c['src']
    hit = [s for s in src if len(s) > 1 and s[1] == url]
    assert len(hit) == 1, (c['id'], url)
    if src[0][1] == url:
        return 0
    before = sorted(map(tuple, src))
    c['src'] = hit + [s for s in src if s is not hit[0]]
    assert sorted(map(tuple, c['src'])) == before, c['id']
    return 1


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _box(c, path):
    head, tail = path.split('.') if '.' in path else (None, path)
    return (c[head] if head else c), tail


def _replace(c, path, old, new, absorb=True):
    import proofread
    box, tail = _box(c, path)
    if new in box[tail]:
        return 0
    assert box[tail].count(old) == 1, (c['id'], path, box[tail])
    box[tail] = box[tail].replace(old, new)
    if absorb:
        proofread.absorb_fixes(c, {path})
    return 1


def _cut(c, path, cut):
    import proofread
    box, tail = _box(c, path)
    if cut not in box[tail]:
        return 0
    assert box[tail].count(cut) == 1 and box[tail].endswith(cut), (c['id'], path, box[tail])
    box[tail] = box[tail][:-len(cut)]
    proofread.absorb_fixes(c, {path})
    return 1


def _note_replace(c, old, new):
    notes = c['accepted_notes']
    if new in notes['notes']:
        return 0
    assert notes['notes'].count(old) == 1, (c['id'], old)
    notes['notes'] = notes['notes'].replace(old, new)
    return 1


def _note_append(c, add):
    notes = c['accepted_notes']
    if add.strip() in notes['notes']:
        return 0
    notes['notes'] = notes['notes'].rstrip() + add
    return 1


def _checked(c, key, text):
    box = c.setdefault('accepted_notes', {}).setdefault('checked', {})
    if box.get(key) == text:
        return 0
    assert key not in box, (c['id'], key, box.get(key))
    box[key] = text
    return 1


def _check_prose(field, new, quote, allowed=()):
    import prose_gate
    bad = [b for b in prose_gate.prose_problems(new, quote, field) if b not in allowed]
    assert not bad, (field, bad)


def _apply(data):
    n = 0
    c = _card(data, 'gb0c53f48')
    n += _replace(c, 'eco.val', MEDSI_VAL_OLD, MEDSI_VAL_NEW)
    n += _note_replace(c, MEDSI_NOTE_OLD1, MEDSI_NOTE_NEW1)
    n += _note_replace(c, MEDSI_NOTE_OLD2, MEDSI_NOTE_NEW2)
    n += _note_replace(c, MEDSI_NOTE_OLD3, MEDSI_NOTE_NEW3)
    c = _card(data, 'g919add92')
    n += _cut(c, 'eco.target_fin', KHREB_FIN_CUT)
    n += _replace(c, 'eco.context', KHREB_CTX_AFTER, KHREB_CTX_AFTER + KHREB_CTX_ADD)
    c = _card(data, 'g44155306')
    n += _note_replace(c, SEL_NOTE_OLD1, SEL_NOTE_NEW1)
    n += _note_replace(c, SEL_NOTE_OLD2, SEL_NOTE_NEW2)
    n += _note_append(c, SEL_NOTE_ADD)
    n += _checked(c, 'disclosure', SEL_DISCLOSURE)
    for cid, url in SRC_FIRST.items():
        n += _src_first(_card(data, cid), url)
    return n


def _prose_checks():
    _check_prose('eco.val', MEDSI_VAL_NEW, MEDSI_VAL_Q, (MEDSI_VAL_NUMBER_FORMAT,))
    _check_prose('eco.context', KHREB_CTX_ADD.strip(), KHREB_Q)


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    _prose_checks()
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок карточек. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок карточек.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
