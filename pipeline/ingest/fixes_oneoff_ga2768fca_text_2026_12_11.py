# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026: карточка ga2768fca («Юграпромбезопасность» — «Ямальская
противофонтанная часть») остановила публикацию: test_card_text_follows_the_house_rules.
1) eco.target_fin — полное имя АО «АСФ «ЯПФЧ»» без закрывающей внешней кавычки;
2) eco.rationale и eco.context — «собеседник URA.RU» (голос газеты, правило владельца 22.10.2026):
   пишем «по данным URA.RU».
Без ключа — сухой прогон, запись — --write.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review  # noqa: E402
PENDING = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'pending.json')

EDITS = {
    'target_fin': ('выручка АО «АСФ «ЯПФЧ» за 2025 год', 'выручка АО «АСФ «ЯПФЧ»» за 2025 год'),
    'rationale': ('По словам собеседников URA.RU из сферы пожарной безопасности, главная причина',
                  'По данным URA.RU со ссылкой на участников рынка пожарной безопасности, главная причина'),
    'context': ('По словам собеседника URA.RU, покупатель', 'По данным URA.RU, покупатель'),
}

pend = json.load(open(PENDING, encoding='utf-8'))        # перечитываем прямо перед записью
c = next(x for x in pend['cards'] if x['id'] == 'ga2768fca')
for field, (old, new) in EDITS.items():
    text = c['eco'][field]
    assert text.count(old) == 1 or (text.count(new) == 1 and old not in text), (field, text)
    print('eco.%s: %s -> %s' % (field, old, new))
if '--write' in sys.argv:
    for field, (old, new) in EDITS.items():
        c['eco'][field] = c['eco'][field].replace(old, new) if old in c['eco'][field] else c['eco'][field]
        key = 'eco.' + field
        for f in review.FIXES:
            if f['id'] == c['id'] and f['field'] == key and f.get('new') != c['eco'][field]:
                ab = c.setdefault('proofread_absorbed', {}).setdefault(key, [])
                fp = review.fix_fingerprint(f['new'])
                if fp not in ab:
                    ab.append(fp)
    json.dump(pend, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
