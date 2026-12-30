# -*- coding: utf-8 -*-
"""Приемка 12 декабря 2026 (шаг 10 притока): правки очереди, которые не ложатся в таблицу FIXES.

  ge5894f78 (ЕКГФ)        events[0].note — дословный кусок «Коммерсанта» (22 слова подряд): пересказ.
  g9ee462fd (IXcellerate) events[0] — этап «Президент разрешил сделку» с обрывком заметки Frank Media:
                          президент ничего не разрешал, указа о компании нет — этап снят целиком.
  ga60008a8 (Кущевская)   no_parties — изъятие по суду, сторон нет (образец gf2b576fb);
                          eco.sum «200 млн ₽» -> «—»: 200 млн — рыночная оценка всего изъятого (она в eco.val),
                          а не цена; sum уже пуст.
  g9ee462fd (IXcellerate) eco.fin_context — первая фраза повторяла порядок слов «Коммерсанта» (поле
                          proofread.py не вычитывает): пересказ, числа те же.
  отпечатки             eco.fin_context (g9ee462fd) и eco.share (ge5894f78, поле переписал ответ приемки `share`)
                          разошлись с записями write_card.py в таблице FIXES: отпечаток прежнего `new` кладется
                          в proofread_absorbed, как это делает proofread.py (docs/card_editing.md), иначе
                          test_review_table_is_applied_and_not_pending красный.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью,
каждое старое значение сверяется assert.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

EK_OLD = ('Активы Егорьевской колбасно-гастрономической фабрики (ЕКГФ) готовятся к продаже, рассказали два '
          'источника “Ъ” на инвестиционном рынке. Один из них говорит, что о покупке бизнеса уже договорилась '
          'ГК «Дамате».')
EK_NEW = ('О том, что фабрику готовят к продаже, известно по неофициальным данным от двух участников '
          'инвестиционного рынка. По словам одного, «Дамате» уже договорилась о покупке; второй считает группу '
          'основным претендентом, условия еще согласуют.')
IX_FC_OLD = 'Сбербанк — кредитор IXcellerate: в 2021 году стороны заключили три кредитных соглашения почти на 2 млрд ₽.'
IX_FC_NEW = ('IXcellerate кредитуется в Сбербанке: в 2021 году компания подписала с банком три кредитных договора, '
             'вместе почти на 2 млрд ₽.')
IX_OLD_TITLE = 'Президент разрешил сделку'
H_NO_PARTIES = 'Изъятие по решению суда: покупателя и продавца нет, имущество перешло государству.'


def fix(cards):
    out = []
    by = {c['id']: c for c in cards}
    c = by['ge5894f78']
    ev = c['events']
    if ev[0]['note'] != EK_NEW:
        assert len(ev) == 1 and ev[0]['note'] == EK_OLD, ev
        ev[0]['note'] = EK_NEW
        out.append('ge5894f78 events[0].note: пересказ')
    c = by['g9ee462fd']
    if c.get('events'):
        assert len(c['events']) == 1 and c['events'][0]['title'] == IX_OLD_TITLE \
            and c['events'][0]['kind'] == 'approval', c['events']
        del c['events']
        out.append('g9ee462fd events: снят этап «%s»' % IX_OLD_TITLE)
    assert c.get('no_parties'), 'g9ee462fd: no_parties пропала'
    fc = c['eco'].get('fin_context') or ''
    if IX_FC_NEW not in fc:
        assert fc.count(IX_FC_OLD) == 1, fc[:200]
        c['eco']['fin_context'] = fc.replace(IX_FC_OLD, IX_FC_NEW)
        out.append('g9ee462fd eco.fin_context: первая фраза пересказана')
    c = by['ga60008a8']
    if c.get('no_parties') != H_NO_PARTIES:
        assert not c.get('no_parties') and not c.get('buyer') and not c.get('seller_id') \
            and not c.get('buyer_name') and not c.get('seller'), c.get('no_parties')
        c['no_parties'] = H_NO_PARTIES
        out.append('ga60008a8 no_parties: изъятие по суду')
    if c['eco'].get('sum') != '—':
        assert c['eco'].get('sum') == '200 млн ₽' and not c.get('sum'), (c['eco'].get('sum'), c.get('sum'))
        c['eco']['sum'] = '—'
        out.append('ga60008a8 eco.sum: 200 млн ₽ -> —')
    # записи таблицы FIXES на поля, которые после них переписаны пересказом или ответом приемки
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for cid, field in (('g9ee462fd', 'eco.fin_context'), ('ge5894f78', 'eco.share')):
        marks = by[cid].setdefault('proofread_absorbed', {}).setdefault(field, [])
        for f in review.FIXES:
            if f.get('id') == cid and f.get('field') == field and f.get('new') is not None \
                    and not review.already_applied(f, by[cid], {}):
                fp = review.fix_fingerprint(f['new'])
                if fp not in marks:
                    marks.append(fp)
                    out.append('%s %s: отпечаток прежней записи FIXES в proofread_absorbed' % (cid, field))
    return out


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    lines = fix(data['cards'])
    for line in lines:
        print(line)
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
