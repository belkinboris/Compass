# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026: Finn Flare (g11d3ff3a), правки, которые proofread.py не берет.

  eco.share        поле спорило само с собой: «до 50% долей в ООО „Ньюфэшн“ и ООО „ФФ Стайл“» и тут же
                   «в каком из обществ — не уточняла». Источники говорят о половине бизнеса, общества не называют.
  eco.fin_context  юрист назван: Владимир Хантимиров («Астериск»), а не «один из опрошенных юристов».
  extra            гендиректор «Ярренинвеста» назван полностью — Максим Чертановский.
  отпечатки записей FIXES на переписанные поля — в proofread_absorbed.

Дата карточки остается 10 декабря: событием считается сообщение Рясовой «Ведомостям» о продаже доли
стратегическому инвестору (разговор с The Blueprint 9 декабря — о том же намерении, без слов об инвесторе-стратеге).

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g11d3ff3a'
SHARE_OLD_HEAD = 'До 50% долей в ООО «Ньюфэшн» и ООО «ФФ Стайл» — двух основных'
SHARE_MID = 'До 50% долей в обществах Finn Flare. Основные из них'
SHARE_NEW = ('До 50% доли в ООО «Ньюфэшн» или в ООО «ФФ Стайл» — основных российских обществах Finn Flare; в обоих '
             'Ксении Рясовой принадлежит 100%. В каком из обществ инвестору достанется доля, не сообщалось.')
FC_OLD = 'один из опрошенных юристов считает более вероятным банкротство по инициативе ФНС, чем по заявлению арендодателя.'
FC_MID = ('управляющий партнер адвокатского бюро «Астериск» Владимир Хантимиров считает банкротство по инициативе '
          'ФНС более вероятным, чем по заявлению арендодателя.')
FC_NEW = ('Владимир Хантимиров, управляющий партнер бюро «Астериск», полагает, что банкротства общества скорее '
          'потребует налоговая служба, чем арендодатель.')
EX_OLD = 'гендиректора «Ярренинвеста» Чертановского'
EX_NEW = 'гендиректора «Ярренинвеста» Максима Чертановского'


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == CID)
    out = []
    if c['eco']['share'] != SHARE_NEW:
        assert c['eco']['share'].startswith((SHARE_OLD_HEAD, SHARE_MID)), c['eco']['share']
        c['eco']['share'] = SHARE_NEW
        out.append('eco.share: без утверждения о долях в обоих обществах')
    if FC_NEW not in c['eco']['fin_context']:
        old = FC_OLD if FC_OLD in c['eco']['fin_context'] else FC_MID
        assert c['eco']['fin_context'].count(old) == 1
        c['eco']['fin_context'] = c['eco']['fin_context'].replace(old, FC_NEW)
        out.append('eco.fin_context: юрист назван')
    if EX_NEW not in c['extra']:
        assert c['extra'].count(EX_OLD) == 1, c['extra']
        c['extra'] = c['extra'].replace(EX_OLD, EX_NEW)
        out.append('extra: имя гендиректора')
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for f in review.FIXES:
        if f.get('id') == CID and isinstance(f.get('new'), str) and f['field'] in ('eco.share', 'eco.fin_context', 'extra') \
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
