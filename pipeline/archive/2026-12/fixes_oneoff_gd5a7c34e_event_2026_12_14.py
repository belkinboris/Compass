# -*- coding: utf-8 -*-
"""gd5a7c34e («Магнит Альянс»): соглашения подписаны 14 декабря 2026, а черновик записал этап
«Переговоры» с обрезанным анонсом. Этап — «Документы подписаны», заметка своими словами,
источник этапа — Интерфакс (сообщение компании). Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTE = ('«Магнит» и его дочерние общества заключили с АО «Статус капитал» соглашения о продаже 100% долей '
        'ООО «Магнит Альянс» и об уступке долга этой компании перед «Магнитом». Совет директоров '
        'соглашения одобрил; впереди разрешения государственных органов.')
SRC = ['Интерфакс', 'https://www.interfax.ru/business/1135564']
p = os.path.join(ROOT, 'static', 'data', 'pending.json')
data = json.load(open(p, encoding='utf-8'))   # читается прямо перед записью
for c in data['cards']:
    if c.get('id') == 'gd5a7c34e':
        ev = c['events'][0]
        if ev['kind'] == 'signed' and ev['note'] == NOTE:
            print('уже применено'); sys.exit(0)
        assert len(c['events']) == 1 and ev['kind'] == 'negotiations' and ev['date'] == '2026-12-14', ev
        assert any(s[1] == SRC[1] for s in c['src']), c['src']
        ev.update(kind='signed', title='Документы подписаны', note=NOTE, source=SRC)
        print('events[0]: negotiations -> signed, заметка переписана')
        if '--write' in sys.argv:
            json.dump(data, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            print('ЗАПИСАНО')
        sys.exit(0)
print('карточка не найдена'); sys.exit(1)
