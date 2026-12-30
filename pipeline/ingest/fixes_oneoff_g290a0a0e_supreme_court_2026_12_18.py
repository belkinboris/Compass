# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 14): карточка g290a0a0e
(акции банка «Агропромкредит» обращены в доход государства по второму иску
Генпрокуратуры к Бикову и Боброву). Сырье d82752714, «Право.ру»: Верховный суд
отказался передать жалобу Артема Бикова на решение по второму иску на
рассмотрение коллегии по гражданским делам. В карточке об обжаловании не было
ничего — дописано одно предложение к law.appr и источник. День отказа статья
не называет, поэтому в тексте — месяц, когда о нем сообщили.

Почему не FIXES: предложение дописывается к стоящей прозе.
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
CID = 'g290a0a0e'
SRC = ['Право.ру', 'https://pravo.ru/news/267283/']
# цитата источника (data/inbox/raw/2026-12-18-articles.jsonl):
# «Верховный суд отказал в передаче жалобы бывшего совладельца уральского
# энергетического и коммунального холдинга «Корпорация СТС» Артема Бикова на
# рассмотрение коллегии по гражданским делам. Бизнесмен пытался оспорить
# решение об изъятии имущества по второму иску Генпрокуратуры.»
OLD_APPR = 'Ленинский районный суд Екатеринбурга огласил решение 25 ноября 2025 года.'
APPR = (OLD_APPR + ' Артем Биков пытался оспорить его в Верховном суде, но суд отказался передавать '
        'жалобу на рассмотрение коллегии по гражданским делам — об этом стало известно в декабре 2026 года.')


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    assert card['law']['appr'] in (OLD_APPR, APPR), card['law']['appr']
    changed = card['law']['appr'] != APPR
    card['law']['appr'] = APPR
    if SRC[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(SRC))
        changed = True
    # запись FIXES по дописанному полю считается примененной (docs/card_editing.md)
    import proofread
    proofread.absorb_fixes(card, {'law.appr'})
    print('%s law.appr: %s | источников: %d' % (CID, 'правим' if changed else 'уже актуально', len(card['src'])))
    mass_edit_guard.check(old, new)
    if changed and '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    elif changed:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
