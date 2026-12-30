# -*- coding: utf-8 -*-
"""Приемка 12 декабря 2026: два здания в Екатеринбурге (g5253dc2a).

  extra  снято: оба предложения повторяли «Как устроена сделка» и «Оценку», а цифра была грубее
         (61,7 млн против 61,75 млн ₽ в eco.val). proofread.py поля не снимает.
  отпечатки записей FIXES на переписанные поля — в proofread_absorbed.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g5253dc2a'
HEAD = 'Оба здания проданы единственному участнику торгов по начальной цене.'


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == CID)
    out = []
    if c.get('extra') not in (None, '', '—'):
        assert c['extra'].startswith(HEAD), c['extra']
        c['extra'] = '—'
        out.append('extra: снято как повтор')
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for f in review.FIXES:
        if f.get('id') == CID and isinstance(f.get('new'), str) and f['field'] in ('extra', 'law.struct') \
                and not review.already_applied(f, c, {}):
            marks = c.setdefault('proofread_absorbed', {}).setdefault(f['field'], [])
            fp = review.fix_fingerprint(f['new'])
            if fp not in marks:
                marks.append(fp)
                out.append('%s: отпечаток прежней записи FIXES в proofread_absorbed' % f['field'])
    for line in out:
        print(CID, line)
    if not out:
        print('нечего менять')
    elif write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
