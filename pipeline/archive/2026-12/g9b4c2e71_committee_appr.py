"""g9b4c2e71: в «Согласованиях» — что специальный комитет совета директоров «Циана» создан из
независимых директоров и предварительно оценивает предложение (ABN, 30 ноября 2026, со ссылкой
на пресс-службу «Циана»). Дописка к прозе — разовым скриптом с записью в журнал фактов.
    python3 pipeline/archive/2026-12/g9b4c2e71_committee_appr.py [--write]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard  # noqa: E402
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'Совет директоров «Циана» создал специальный комитет, который оценит предложение, и нанял консультантов:'
NEW = ('Совет директоров «Циана» создал из независимых директоров специальный комитет, который '
       'предварительно оценит предложение, и нанял для него консультантов:')
URL = 'https://abn.agency/2026/11/30/czian-sozdal-speczkomitet-dlya-oczenki-oferty-t-tehnologij/'
QUOTE = 'В комитет вошли независимые директора «Циана».'
data = json.load(open(DATA, encoding='utf-8'))       # перечитывается прямо перед записью
card = next(d for d in data['deals'] if d['id'] == 'g9b4c2e71')
appr = card['law']['appr']
assert appr.count(OLD) == 1, 'фраза изменилась'
new = appr.replace(OLD, NEW)
print(new)
if '--write' in sys.argv:
    card['law']['appr'] = new
    fact_edit_guard.log(card, 'law.appr', new, QUOTE, URL, 'owner_chat')
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')

