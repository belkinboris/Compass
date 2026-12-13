# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026, круг 16:20 МСК: IXcellerate (g9ee462fd).

  eco.context  сняты сроки очередей кампуса в Вешках (MOS11 — лето 2026 года, MOS12 — 2027–2030 годы):
               к возможному временному управлению они не относятся, а «собирались запустить летом
               2026 года» устарело. proofread.py такую правку не берет (из текста уходят числа).

Остальные правки этого круга — data/inbox/proofread/2026-12-12-g9ee462fd-second-b.json (proofread.py).
Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g9ee462fd'
OLD = (' Первую очередь MOS11 собирались запустить летом 2026 года, MOS12 — начать строить в 2027 году и '
       'вводить по частям к 2029–2030 годам.')


def fix(cards):
    out = []
    c = next(x for x in cards if x['id'] == CID)
    ctx = c['eco']['context']
    if OLD in ctx:
        assert ctx.count(OLD) == 1, ctx[:300]
        c['eco']['context'] = ctx.replace(OLD, '')
        out.append('eco.context: сняты сроки очередей кампуса в Вешках')
    assert 'MOS11 и MOS12.' in c['eco']['context']
    return out


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    lines = fix(data['cards'])
    for line in lines:
        print(CID, line)
    if not lines:
        print('нечего менять')
    elif write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
