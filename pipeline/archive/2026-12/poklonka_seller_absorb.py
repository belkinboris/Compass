"""gmru-vim-poklonka: «ЗПИФК» → «ЗПИФ» (poklonka_seller_zpif.py) переписал продавца и «Контекст»,
которые принесли правки из таблиц FIXES. Их отпечатки гасятся в proofread_absorbed, иначе
test_review_table_is_applied_and_not_pending считает их неприменёнными.
    python3 pipeline/archive/2026-12/poklonka_seller_absorb.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
import review  # noqa: E402
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
data = json.load(open(DATA, encoding='utf-8'))
card = next(d for d in data['deals'] if d['id'] == 'gmru-vim-poklonka')
assert card['seller'] == 'ЗПИФ «Бизнес – проспект»'
todo = []
for fix in review.load_fixes() if hasattr(review, 'load_fixes') else review.FIXES:
    if fix.get('id') == card['id'] and fix.get('field') in ('seller', 'eco.context') \
            and 'ЗПИФК' in json.dumps(fix.get('new'), ensure_ascii=False):
        fp = review.fix_fingerprint(fix['new'])
        got = card.setdefault('proofread_absorbed', {}).setdefault(fix['field'], [])
        if fp not in got:
            todo.append((fix['field'], fp))
print(todo)
if '--write' in sys.argv and todo:
    for f, fp in todo:
        card['proofread_absorbed'][f].append(fp)
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
