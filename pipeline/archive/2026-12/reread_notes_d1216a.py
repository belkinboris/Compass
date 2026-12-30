# -*- coding: utf-8 -*-
"""Вычитка 16 декабря 2026, партия d1216a: заметки приемки о юрлицах из текста источников, которые не стороны
сделки (находка entity_in_source после того, как тексты статей легли в data/inbox/triage/sources_2026-12-16_d1216a.json).
Фактов не меняет — только accepted_notes.not_parties. Остальное о партии — докстрока
pipeline/ingest/fixes/reread_2026_12_16_d1216a.py.

gb8e42aa0: «Ведомости» (2026/12/11/1420252): «Согласно данным «СПАРК», АО УК «ОМПК» принадлежит 13 компаний, в числе
  которых ООО «Останкино-Ступино», ООО «Гагарин-Останкино», московские АО «ОМПК» и ООО «Останкино-Новый стандарт»» —
  дочерние общества покупаемой АО УК «ОМПК», входят в предмет сделки, сторонами не являются. АБН — издание.
gd5a7c34e: АБН (2026/12/15): Анна Гарусова «руководила АО «Оникс-17», которое контролирует 50% ООО «Марафон ритейл»» —
  прежнее место работы гендиректора покупателя, сторона не этой сделки. «Агентство Бизнес Новостей» — издание.

    python3 pipeline/archive/2026-12/reread_notes_d1216a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_notes_d1216a.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))

NOTES = {
    'gb8e42aa0': {'not_parties': (
        'Юрлица из текста источников, не стороны сделки (вычитка d1216a, 16 декабря 2026): ООО «Останкино-Ступино», '
        'ООО «Гагарин-Останкино» и ООО «Останкино-Новый стандарт» — по СПАРК («Ведомости», 11.12.2026) дочерние '
        'общества покупаемой АО УК «ОМПК», входят в предмет сделки вместе с АО «ОМПК»; «Агентство Бизнес Новостей» — '
        'издание.')},
    'gd5a7c34e': {'not_parties': (
        'Юрлица из текста источников, не стороны сделки (вычитка d1216a, 16 декабря 2026): АО «Оникс-17» — прежнее '
        'место работы гендиректора покупателя Анны Гарусовой (по АБН, контролирует 50% ООО «Марафон ритейл»), в '
        'сделке не участвует; «Агентство Бизнес Новостей» — издание.')},
}


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def apply(data):
    n = 0
    for cid, notes in NOTES.items():
        card = next(d for d in data['deals'] if d['id'] == cid)
        n += _merge(card.setdefault('accepted_notes', {}), notes)
    return n


def main(write):
    import mass_edit_guard
    path = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    if not write:
        print('Сухой прогон: %d заметок. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d заметок.' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
