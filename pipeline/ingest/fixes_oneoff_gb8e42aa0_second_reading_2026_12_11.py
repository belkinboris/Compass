# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 10а), очередь pending.json.

gb8e42aa0 («Черкизово» / «Останкино») — замечания второго чтения к прозе:
  * eco.context: убрано «Мощность московского завода — 365 тыс. т в год» — спорило с «Долей»
    («четыре завода, свыше 350 тыс. т», пресс-релиз покупателя новее статьи от 9 декабря);
    убрана выручка «Черкизово» 289 млрд ₽ — точнее (288,7) она стоит в «Финансах сторон»;
  * eco.val: «стоимость соглашения могла составить 40–50 млрд ₽» → оценка бизнеса 40–50 млрд ₽
    и названная стоимость 50–60 млрд ₽. Цитаты («Коммерсантъ», 9 декабря 2026,
    https://www.kommersant.ru/doc/9167503): «Источник “Ъ” оценивает ГК «Останкино» в 40–50 млрд
    руб.»; «переговоры о покупке бизнеса ГК «Останкино» (бренд «Папа может») стоимостью 50–60
    млрд руб.»;
  * eco.rationale: первой фразой — цель со слов покупателя. Цитата («Коммерсантъ», 11 декабря
    2026, https://www.kommersant.ru/doc/9182819): «Приобретение ОМПК, одного из ведущих
    российских производителей колбасных изделий, позволяет «Черкизово» значительно укрепить
    свои позиции на этом рынке, заявили в группе.»

Почему не FIXES: дописать фразу к стоящей прозе и убрать одно число таблица не умеет
(docs/card_editing_scripts.md, «Когда review.py не подходит»); proofread.py не дает ни
добавить, ни потерять число. Отпечатки прежних записей таблицы кладутся в proofread_absorbed.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'gb8e42aa0'

SWAPS = {
 'context': [
  ('Мощность московского завода — 365 тыс. т в год, животноводческие комплексы находятся в Московской и Смоленской областях.',
   'Животноводческие комплексы компании находятся в Московской и Смоленской областях.'),
  ('Группа «Черкизово» создана в 2005 году, ее выручка за 2025 год выросла на 11,4%, до 289 млрд ₽. Основные',
   'Группа «Черкизово» создана в 2005 году. Основные'),
 ],
 'val': [
  ('По неофициальным данным, стоимость соглашения могла составить 40–50 млрд ₽.',
   'По неофициальным данным, весь бизнес «Останкино» оценивали в 40–50 млрд ₽; звучала и стоимость 50–60 млрд ₽.'),
 ],
 'rationale': [
  ('Константин Корнеев из «Ринкон менеджмент» еще до закрытия сделки видел',
   '«Черкизово» ждет от покупки заметного усиления на российском рынке колбасных изделий.\n\n'
   'Константин Корнеев из «Ринкон менеджмент» еще до закрытия сделки видел'),
 ],
}


def main(write):
    import review
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    changed = False
    for key, swaps in SWAPS.items():
        text = card['eco'][key]
        for old, new in swaps:
            if new in text:
                continue
            assert text.count(old) == 1, (key, old[:40])
            text = text.replace(old, new)
        if text != card['eco'][key]:
            print('eco.%s: правим' % key)
            card['eco'][key] = text
            changed = True
            absorbed = card.setdefault('proofread_absorbed', {}).setdefault('eco.' + key, [])
            for f in review.FIXES:
                if f['id'] == ID and f['field'] == 'eco.' + key:
                    fp = review.fix_fingerprint(f['new'])
                    if fp not in absorbed:
                        absorbed.append(fp)
        else:
            print('eco.%s: уже актуально' % key)
    if changed and write:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
