"""g9b4c2e71: дописка о спецкомитете (g9b4c2e71_committee_appr.py) переписала «Согласования»,
которые принесла правка из таблицы tsian_committee_advisers_2026_11_30.py. Ее отпечаток гасится в
proofread_absorbed, иначе test_review_table_is_applied_and_not_pending считает ее неприменённой.
    python3 pipeline/archive/2026-12/g9b4c2e71_committee_absorb.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
FP = 'bfaaee59f366'
data = json.load(open(DATA, encoding='utf-8'))
card = next(d for d in data['deals'] if d['id'] == 'g9b4c2e71')
assert 'создал из независимых директоров специальный комитет' in card['law']['appr'], 'дописка не применена'
got = card.setdefault('proofread_absorbed', {}).setdefault('law.appr', [])
print('уже погашен' if FP in got else 'гашу %s' % FP)
if FP not in got and '--write' in sys.argv:
    got.append(FP)
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
