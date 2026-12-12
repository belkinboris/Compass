# -*- coding: utf-8 -*-
"""gb8e42aa0 («Черкизово» / «Останкино»): источник цены и снятие устаревшей пометки об оценке.

12 декабря 2026 Sostav назвал цену закрытой сделки — 37,44 млрд руб. («Стоимость сделки
составила 37,44 млрд рублей»); ту же цифру раскрыла сама компания (Smart-Lab со ссылкой на
e-disclosure, smart-lab.ru/blog/news/1386583.php — сайт роботу не отдается, в сырье не лег).
Сумма и «Оценка» уже поправлены таблицей правок (fixes/batch_duplicate_resolve_2026_12_12.py);
resolve_duplicates.py источник в `src` не дописывает, а пометка приемки
`accepted_notes.checked.sum_is_estimate` объясняла, почему в сумме стояла оценка 40–50 млрд, —
теперь она неверна. Скрипт дописывает источник в конец `src` и убирает пометку.

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
SRC = ['Sostav', 'https://www.sostav.ru/publication/cherkizovo-kupila-proizvoditelya-kolbas-papa-mozhet-i-ostankino-89417.html']


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))   # читается прямо перед записью
    card = next(c for c in data['deals'] if c['id'] == 'gb8e42aa0')
    assert card['sum'] == '37,44 млрд ₽', card['sum']
    done = True
    if not any(s[1] == SRC[1] for s in card['src']):
        done = False
        print('src: + %s' % SRC[0])
        card['src'].append(SRC)
    checked = (card.get('accepted_notes') or {}).get('checked') or {}
    if 'sum_is_estimate' in checked:
        done = False
        assert checked['sum_is_estimate'].startswith('40–50 млрд ₽ — оценка'), checked['sum_is_estimate'][:60]
        print('accepted_notes.checked.sum_is_estimate: снята (в сумме теперь цена, а не оценка)')
        del checked['sum_is_estimate']
    if done:
        print('уже применено')
        return 0
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
