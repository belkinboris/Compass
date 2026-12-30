# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026, карточка ge5894f78 (ЕКГФ): три правки прозы, которые proofread.py
не принимает, потому что они меняют факты, а не слова.

  eco.share    «Акции АО «Новая столица»» — источники пишут о продаже «активов» и «бизнеса» фабрики,
               об акциях этого АО никто не сообщал: предмет — активы (бизнес) ЕКГФ, пакет и состав не раскрыты.
  eco.context  снята чужая сделка («Черкизово» — «Останкино», 40–50 млрд ₽); «основной владелец — Вадим
               Дымов» -> «основным владельцем считается» (осторожность газеты).
  law.struct   участники ООО «ТД ЕКГФ»: по ЕГРЮЛ их четверо (выписка data/inbox/fns_cache/5005077045.json),
               газета по СПАРК называет еще Анастасию Расщупкину — расхождение сказано прямо.
  отпечатки    прежние записи FIXES на эти поля — в proofread_absorbed (docs/card_editing.md).

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью,
каждое старое значение сверяется assert.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'ge5894f78'

SHARE_OLD = ('Акции АО «Новая столица» — основного юридического лица Егорьевской колбасно-гастрономической фабрики '
             '(ЕКГФ). Размер пакета и состав продаваемых активов не раскрыты; продукцию фабрики сбывает ООО «ТД ЕКГФ».')
SHARE_NEW = ('Активы (бизнес) Егорьевской колбасно-гастрономической фабрики (ЕКГФ). Размер пакета и состав '
             'продаваемого не раскрыты. Основное юридическое лицо фабрики — АО «Новая столица», продукцию сбывает '
             'ООО «ТД ЕКГФ».')
CTX_CUT = (' 9 декабря 2026 года стало известно, что «Черкизово» завершает переговоры о покупке всех активов '
           'ГК «Останкино» за 40–50 млрд ₽.')
CTX_DYM_OLD = 'Крылатского мясокомбината; основной владелец — Вадим Дымов.'
CTX_DYM_NEW = 'Крылатского мясокомбината; основным владельцем считается Вадим Дымов.'
ST_OLD = ('В ООО «ТД ЕКГФ», по данным ЕГРЮЛ, 94% принадлежит Юлии Расщупкиной, по 2% — Александру Расщупкину, '
          'Андрею Орлову и Ольге Орловой.')
ST_NEW = ('По ЕГРЮЛ, в ООО «ТД ЕКГФ» четыре участника: 94% принадлежит Юлии Расщупкиной, по 2% — Александру '
          'Расщупкину, Андрею Орлову и Ольге Орловой. По данным СПАРК, общество контролирует также Анастасия '
          'Расщупкина, но среди участников в ЕГРЮЛ ее нет.')


def fix(cards):
    out = []
    c = {x['id']: x for x in cards}[CID]
    eco, law = c['eco'], c['law']
    if eco['share'] != SHARE_NEW:
        assert eco['share'] == SHARE_OLD, eco['share']
        eco['share'] = SHARE_NEW
        out.append('eco.share: активы (бизнес) вместо акций АО')
    ctx = eco['context']
    if CTX_CUT in ctx or CTX_DYM_OLD in ctx:
        assert ctx.count(CTX_CUT) == 1 and ctx.count(CTX_DYM_OLD) == 1, ctx
        eco['context'] = ctx.replace(CTX_CUT, '').replace(CTX_DYM_OLD, CTX_DYM_NEW)
        out.append('eco.context: снята чужая сделка, «считается» у Дымова')
    assert 'Черкизово' not in eco['context'] and CTX_DYM_NEW in eco['context']
    st = law['struct']
    if ST_NEW not in st:
        assert st.count(ST_OLD) == 1, st
        law['struct'] = st.replace(ST_OLD, ST_NEW)
        out.append('law.struct: участники по ЕГРЮЛ, расхождение со СПАРК названо')
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for field in ('eco.share', 'eco.context', 'law.struct'):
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
