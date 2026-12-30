# -*- coding: utf-8 -*-
"""gff8d6ce7 (очередь): первоисточник «Коммерсантъ» — первым в src; Retailer.ru его пересказывает.
Имя продавца-фонда дословно стоит в «Коммерсанте» — туда же ведет party_evidence.seller.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
KOMM = 'https://www.kommersant.ru/doc/9145350'
RET = 'https://retailer.ru/parus-prodast-pjat-torgovyh-centrov/'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # читается прямо перед записью
    card = [c for c in data['cards'] if c.get('id') == 'gff8d6ce7'][0]
    urls = [s[1] for s in card['src']]
    if urls[0] == KOMM:
        print('уже применено')
        return 0
    assert urls[0] == RET and KOMM in urls, urls
    card['src'].sort(key=lambda s: s[1] != KOMM)
    ev = card['party_evidence']['seller'][0]
    assert ev['url'] == RET, ev
    ev.update(value=card['seller'], method='explicit_article_text', url=KOMM)
    print('src:', [s[0] for s in card['src']])
    if write:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('ЗАПИСАНО')
    else:
        print('Сухой прогон. Запись — с ключом --write.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
