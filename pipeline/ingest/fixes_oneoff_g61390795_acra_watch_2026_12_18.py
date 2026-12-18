# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 14): карточка g61390795
(«Просвещение» покупает 71,6% объединенной компании IThub и Ultimate
Education). Сырье d93024804, Агентство Бизнес Новостей: АКРА присвоило
рейтингу ООО «Алтимейт Эдьюкейшн» статус «Под наблюдением» после сообщений о
слиянии с IThub. В карточке было только сентябрьское снижение рейтинга —
дописаны два предложения к eco.fin_context и источник. День решения АКРА
статья не называет, поэтому в тексте — месяц.

Почему не FIXES: предложения дописываются к стоящей прозе.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g61390795'
SRC = ['Агентство Бизнес Новостей',
       'https://abn.agency/2026/12/18/akra-postavilo-rejting-ultimate-education-pod-nablyudenie-na-fone-sliyaniya-s-ithub/']
# цитата источника (data/inbox/raw/2026-12-18-articles.jsonl):
# «АКРА присвоило кредитному рейтингу ООО «Алтимейт Эдьюкейшн» на уровне
# BB+(RU) статус «Под наблюдением» после появления информации о слиянии
# компании с группой IThub. Прогноз по рейтингу – «Негативный». «Статус „Под
# наблюдением“ отражает необходимость получения дополнительной информации о
# происходящих событиях и проведения анализа влияния данной информации на
# деятельность Компании, ее кредитоспособность и уровень кредитного
# рейтинга», – пояснили в АКРА. … Кредитный рейтинг АО «Просвещение» от АКРА
# находится на уровне AA+(RU) со стабильным прогнозом.»
ANCHOR = 'Рейтинг компании от АКРА в сентябре 2026 года снизился с BBB с позитивным прогнозом до BB+ с негативным.'
ADD = (' В декабре 2026 года, когда стало известно о слиянии с IThub, АКРА присвоило этому рейтингу статус '
       '«Под наблюдением»: агентству нужны дополнительные сведения, чтобы оценить, как сделка скажется на '
       'кредитоспособности компании. У АО «Просвещение» рейтинг АКРА — AA+ со стабильным прогнозом.')


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    text = card['eco']['fin_context']
    assert text.count(ANCHOR) == 1, text
    changed = False
    if ADD not in text:
        card['eco']['fin_context'] = text.replace(ANCHOR, ANCHOR + ADD)
        changed = True
    if SRC[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(SRC))
        changed = True
    # запись FIXES по дописанному полю считается примененной (docs/card_editing.md)
    import proofread
    proofread.absorb_fixes(card, {'eco.fin_context'})
    print('%s eco.fin_context: %s | источников: %d' % (CID, 'правим' if changed else 'уже актуально', len(card['src'])))
    mass_edit_guard.check(old, new)
    if changed and '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    elif changed:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
