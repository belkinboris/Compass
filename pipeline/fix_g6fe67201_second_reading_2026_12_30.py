# -*- coding: utf-8 -*-
"""«Магнит» / «Инвест-ресурс» (g6fe67201): четыре находки второго чтения 30 декабря 2026.

Цель сделки со слов компании (пересказ «Коммерсанта» у Sostav и Retail.ru), срок аренды годами,
«около 710» в предмете, из раздела об оценке снят повтор общей суммы взаимосвязанных сделок.
Дописка и правка внутри разделов со своей цепочкой правок — разовый скрипт
(docs/card_editing_scripts.md). Запуск: python3 pipeline/fix_g6fe67201_second_reading_2026_12_30.py [--write]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest'))
import fact_edit_guard as guard  # noqa: E402
import review  # noqa: E402

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'deals_promoted.json')
CID = 'g6fe67201'
SOSTAV = 'https://www.sostav.ru/publication/magnit-prodast-nedvizhimost-na-64-7-mlrd-rublej-89945.html'
DISCL = ('https://disclosure.1prime.ru/Portal/GetMessage.aspx?emId=2309085638'
         '&guid=%7B0DE480B5-B680-46C4-AEAF-4E3F72BA5D48%7D')
# (поле, старый кусок, новый кусок, цитата, адрес)
EDITS = [
    ('eco.rationale',
     'По неофициальным данным, вырученные деньги пойдут на погашение долга; «Магнит» в раскрытии цель сделки '
     'не называл.',
     '«Магнит» объясняет продажу тем, что хочет улучшить структуру капитала и получить деньги, не прерывая '
     'работу магазинов; в раскрытии цель сделки не названа. По неофициальным данным, вырученные деньги пойдут '
     'на погашение долга.',
     'В компании объясняют решение стремлением оптимизировать структуру капитала и высвободить средства без '
     'остановки работы торговой сети.', SOSTAV),
    ('law.terms', 'на срок от 90 до 180 календарных месяцев', 'на срок от 7,5 до 15 лет',
     'Срок аренды составит от 7,5 до 15 лет.', SOSTAV),
    ('eco.val',
     'Цена по договорам купли-продажи — не более 64,7 млрд ₽ без НДС. Вместе с долгосрочной арендой '
     'взаимосвязанные сделки оцениваются не более чем в 276 млрд ₽ без НДС.',
     'Цена по договорам купли-продажи названа без НДС и как верхняя граница: не более 64,7 млрд ₽.',
     'цену единовременно в размере не более 64 700 000 тысяч рублей, без НДС', DISCL),
    ('asset', '710 объектов недвижимости', 'около 710 объектов недвижимости',
     'порядка 710 объектов недвижимости, включая здания, сооружения и земельные участки', DISCL),
]


def get(card, field):
    if '.' in field:
        a, b = field.split('.')
        return card[a][b]
    return card[field]


def put(card, field, value):
    if '.' in field:
        a, b = field.split('.')
        card[a][b] = value
    else:
        card[field] = value


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))
    card = {d['id']: d for d in base['deals']}[CID]
    changed = 0
    for field, old, new, quote, url in EDITS:
        text = get(card, field)
        if new in text:
            print('уже применено:', field)
            continue
        assert text.count(old) == 1, field
        marks = card.setdefault('proofread_absorbed', {}).setdefault(field, [])
        for f in review.FIXES:
            if (f['id'], f['field']) == (CID, field):
                fp = review.fix_fingerprint(f['new'])
                if fp not in marks:
                    marks.append(fp)
        value = text.replace(old, new)
        put(card, field, value)
        guard.log(card, field, value, quote, url, 'fix_g6fe67201_second_reading', '2026-12-30')
        if field == 'asset':
            for ev in (card.get('party_evidence') or {}).get('target') or []:
                if ev.get('field') == 'asset' and ev.get('value') == old:
                    ev['value'] = new
        print('%s: %s' % (field, value[:110]))
        changed += 1
    if not write or not changed:
        print('Сухой прогон. Запись — с ключом --write.' if not write else 'Нечего писать.')
        return 0
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
