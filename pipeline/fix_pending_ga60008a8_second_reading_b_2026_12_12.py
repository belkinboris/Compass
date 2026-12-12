# -*- coding: utf-8 -*-
"""Второе чтение (повторное) 12 декабря 2026, ga60008a8 (гостиница в Кущевской): заседание 3 декабря было
назначено, а не «прошло» (источник — только анонс); в eco.fin_context доход сопоставлен с кадастровой
стоимостью, как в сообщении суда, иначе вывод о законности средств из чисел не следует.
Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается перед записью."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
A_OLD = 'предварительное заседание прошло 3 декабря.'
A_NEW = 'предварительное заседание было назначено на 3 декабря.'
F_OLD = ('По сообщению объединенной пресс-службы судов Краснодарского края, Игорь Коробков за время работы '
         'задекларировал доход около 39 млн ₽, а его расходы на недвижимость и транспорт за время работы судьей '
         'превысили 19 млн ₽. Законность средств, на которые покупалась недвижимость, по этим данным, не подтверждена.')
F_NEW = ('По сообщению объединенной пресс-службы судов Краснодарского края, за годы работы судьей Игорь Коробков '
         'задекларировал около 39 млн ₽ дохода и потратил на недвижимость и транспорт больше 19 млн ₽. Кадастровая '
         'стоимость объектов при этом превышает 95 млн ₽, и законность средств, на которые они куплены, по этим '
         'данным, не подтверждена.')
data = json.load(open(PENDING, encoding='utf-8'))
c = {x['id']: x for x in data['cards']}['ga60008a8']
n = 0
if A_NEW not in c['law']['appr']:
    assert c['law']['appr'].count(A_OLD) == 1; c['law']['appr'] = c['law']['appr'].replace(A_OLD, A_NEW); n += 1
if c['eco'].get('fin_context') != F_NEW:
    assert c['eco']['fin_context'] == F_OLD, c['eco']['fin_context']; c['eco']['fin_context'] = F_NEW; n += 1
print('правок:', n)
if n and '--write' in sys.argv:
    json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('записано')

# отпечатки прежних записей FIXES на эти поля — в proofread_absorbed (docs/card_editing.md)
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
import review
data = json.load(open(PENDING, encoding='utf-8'))
c = {x['id']: x for x in data['cards']}['ga60008a8']
m = 0
for field in ('eco.fin_context', 'law.appr'):
    marks = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
    for f in review.FIXES:
        if f.get('id') == 'ga60008a8' and f.get('field') == field and f.get('new') is not None \
                and not review.already_applied(f, c, {}):
            fp = review.fix_fingerprint(f['new'])
            if fp not in marks:
                marks.append(fp); m += 1
print('отпечатков:', m)
if m and '--write' in sys.argv:
    json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('записано')
