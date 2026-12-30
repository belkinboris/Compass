# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026, карточка очереди ga60008a8 (гостиница в Кущевской): правки, которые
proofread.py не принимает (сокращение больше чем вдвое и снятие поля).

  law.terms  снят второй абзац: требования иска (комплекс «вместе с землей, оборудованием и мебелью»,
             «солидарно 14,6 млн ₽», арест имущества) дословно есть только в статье «Кавказского узла»
             (kavkaz-uzel.ru/articles/428798), которой нет и не будет в src; перепечатка «Коммерсанта»
             от 1 декабря на prospect.com.ru — два абзаца вводки, этих фактов в ней нет.
  extra      снято («—»): обе фразы повторяли eco.val (200 млн ₽ — оценка всего изъятого) и
             law.terms/law.appr (немедленное исполнение, первая инстанция).
  отпечатки  записи таблицы FIXES на эти два поля кладутся в proofread_absorbed, как это делает
             proofread.py, иначе test_review_table_is_applied_and_not_pending красный.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью,
каждое старое значение сверяется assert.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'ga60008a8'
TERMS_NEW = ('Решение суда обращено к немедленному исполнению. С ответчиков взыскано около 15 млн ₽ — прибыль '
             'от использования объектов.')
TERMS_CUT = ('\n\nГенеральная прокуратура просила передать государству комплекс вместе с землей, оборудованием и '
             'мебелью и взыскать с ответчиков солидарно 14,6 млн ₽. Имущество было арестовано.')
EXTRA_OLD = ('Оценка около 200 млн ₽ относится ко всей обращенной недвижимости, а не только к гостиничному '
             'комплексу. Решение исполняется немедленно, хотя вынесено первой инстанцией.')


def fix(cards):
    out = []
    c = {x['id']: x for x in cards}[CID]
    if c['law']['terms'] != TERMS_NEW:
        assert c['law']['terms'] == TERMS_NEW + TERMS_CUT, c['law']['terms']
        c['law']['terms'] = TERMS_NEW
        out.append('law.terms: снят абзац о требованиях иска')
    if c.get('extra') != '—':
        assert c.get('extra') == EXTRA_OLD, c.get('extra')
        c['extra'] = '—'
        out.append('extra: снято как повтор')
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for field in ('law.terms', 'extra'):
        marks = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
        for f in review.FIXES:
            if f.get('id') == CID and f.get('field') == field and f.get('new') is not None \
                    and not review.already_applied(f, c, {}):
                fp = review.fix_fingerprint(f['new'])
                if fp not in marks:
                    marks.append(fp)
                    out.append('%s: отпечаток прежней записи FIXES в proofread_absorbed' % field)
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
