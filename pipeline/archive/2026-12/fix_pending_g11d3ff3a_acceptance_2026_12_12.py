# -*- coding: utf-8 -*-
"""Приемка 12 декабря 2026, приток 16:20 МСК: Finn Flare (g11d3ff3a), правки очереди вне таблицы FIXES.

  sum, eco.sum     «Не раскрыта»: цена не объявлена, оценка 0,5–1 млрд ₽ — стоимость всего бизнеса,
                   на половину источник ее не пересчитывает (docs/card_money.md) — она в eco.val.
  eco.fin_context  (proofread.py поле не вычитывает) о банкротстве по инициативе ФНС говорит один юрист,
                   а не «юристы»; претензия китайских поставщиков — по предварительным данным.
  src              первоисточник («Ведомости») — первым, New Retail — вторым.
  отпечатки        записи FIXES на поля, переписанные ответом приемки (eco.share и др.), — в
                   proofread_absorbed, иначе test_review_table_is_applied_and_not_pending красный.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g11d3ff3a'
FC = [('юристы считают вероятным банкротство по инициативе ФНС.',
       'один из опрошенных юристов считает более вероятным банкротство по инициативе ФНС, чем по заявлению арендодателя.'),
      ('китайские поставщики направили «Ньюфэшн» претензию более чем на 26 млн ₽ за поставки, не оплаченные с января 2025 года.',
       'китайские поставщики, по предварительным данным, направили «Ньюфэшн» претензию более чем на 26 млн ₽: '
       'они утверждают, что поставки не оплачиваются с января 2025 года.')]


def fix(cards):
    out = []
    c = next(x for x in cards if x['id'] == CID)
    if c.get('sum') != 'Не раскрыта':
        assert not c.get('sum') and c['eco'].get('sum') in (None, '', '—'), (c.get('sum'), c['eco'].get('sum'))
        c['sum'] = 'Не раскрыта'
        c['eco']['sum'] = 'Не раскрыта'
        out.append('sum, eco.sum: Не раскрыта')
    fc = c['eco']['fin_context']
    for old, new in FC:
        if new not in fc:
            assert fc.count(old) == 1, old
            fc = fc.replace(old, new)
            out.append('eco.fin_context: ' + new[:40])
    c['eco']['fin_context'] = fc
    src = c['src']
    if src[0][0] != 'Ведомости':
        assert src[0][0] == 'New Retail' and src[1][0] == 'Ведомости', src[:2]
        src[0], src[1] = src[1], src[0]
        out.append('src: «Ведомости» первым')
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for f in review.FIXES:
        if f.get('id') == CID and f.get('new') is not None and isinstance(f['new'], str) \
                and f['field'] in ('eco.share', 'eco.fin_context', 'eco.val', 'eco.context', 'eco.rationale', 'asset') \
                and not review.already_applied(f, c, {}):
            marks = c.setdefault('proofread_absorbed', {}).setdefault(f['field'], [])
            fp = review.fix_fingerprint(f['new'])
            if fp not in marks:
                marks.append(fp)
                out.append('%s: отпечаток прежней записи FIXES в proofread_absorbed' % f['field'])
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
