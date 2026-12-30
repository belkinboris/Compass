# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026: карточка gb18393e5 («Четыре лапы») возвращена в очередь, предмет —
наследственная масса. Владелец в чате: «В предмете поста по Цыпину напиши, что наследственная масса
была передана в управление наследнику». Доли погибших основателей (100% ООО «Четыре лапы» и доли
ООО «Петэксперт») до оформления наследства переданы в доверительное управление сыну, Дмитрию Цыпину
(Коммерсантъ, Инк, Эксперт; ст. 1173 ГК РФ). `target_label` — чтобы строка «Предмет» в посте и
консоли брала этот текст, а не имя профиля компании.
Без ключа — сухой прогон, запись — --write; потом приемка, второе чтение и send_drafts.py --resend.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review  # noqa: E402
PENDING = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'pending.json')
OLD = '100% долей ООО «Четыре лапы»'
NEW = ('наследственная масса — доли ООО «Четыре лапы» (100%) и ООО «Петэксперт», '
       'переданные в доверительное управление наследнику')

pend = json.load(open(PENDING, encoding='utf-8'))        # перечитываем прямо перед записью
c = next(x for x in pend['cards'] if x['id'] == 'gb18393e5')
assert c['asset'] in (OLD, NEW), c['asset']
print(c['asset'], '->', NEW)
if '--write' in sys.argv:
    c['asset'] = NEW
    c['target_label'] = NEW
    for f in review.FIXES:
        if f['id'] == c['id'] and f['field'] == 'asset' and f.get('new') != NEW:
            ab = c.setdefault('proofread_absorbed', {}).setdefault('asset', [])
            fp = review.fix_fingerprint(f['new'])
            if fp not in ab:
                ab.append(fp)
    # Второе чтение 8 декабря: «100% Петэксперта» и «по 50% у каждого родителя» источники не
    # подтверждают (у сына раньше было 33,3%) — доли основателей без процента.
    SHARE_OLD = '100% долей в ООО «Четыре лапы» и 100% долей в ООО «Петэксперт» — в доверительное управление.'
    SHARE_NEW = '100% долей ООО «Четыре лапы» и доли основателей в ООО «Петэксперт» — в доверительное управление.'
    ST_OLD = 'В ООО «Петэксперт» в управление перешли доли обоих родителей, по 50% у каждого.'
    ST_NEW = 'В ООО «Петэксперт» в управление перешли доли обоих родителей, поделенные между ними поровну.'
    assert c['eco']['share'] in (SHARE_OLD, SHARE_NEW), c['eco']['share']
    assert c['law']['struct'].count(ST_OLD) + c['law']['struct'].count(ST_NEW) == 1
    c['eco']['share'] = SHARE_NEW
    c['law']['struct'] = c['law']['struct'].replace(ST_OLD, ST_NEW)
    for f in review.FIXES:
        if f['id'] == c['id'] and f['field'] in ('eco.share', 'law.struct'):
            ab = c.setdefault('proofread_absorbed', {}).setdefault(f['field'], [])
            fp = review.fix_fingerprint(f['new'])
            if fp not in ab:
                ab.append(fp)
    json.dump(pend, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
