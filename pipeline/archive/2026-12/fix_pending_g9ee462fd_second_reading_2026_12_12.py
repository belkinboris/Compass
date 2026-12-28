# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026: IXcellerate (g9ee462fd), правки прозы, которые proofread.py не берет
(снимают и добавляют числа, снимают поле целиком, поле eco.fin_context он не вычитывает).

  eco.target_fin   снят абзац о 9,1 млрд ₽ за 2024 год: числа нет ни в одном источнике из `src`.
  eco.fin_context  сняты залоги (нет в `src`); «кредитуется» -> три договора 2021 года со Сбербанком и его
                   структурами; доля 4,6% — сторонняя оценка на конец 2021 года, «могла составить».
  eco.context      снято «крупнее только структура „Ростелекома“» и доли Goldman Sachs / PIMCO / IFC на конец
                   2021 года (нет в `src`); запись британского реестра оставлена по самому реестру (он добавлен
                   в `src` таблицей FIXES); кампус в Вешках — участок куплен, стройка начата, 7500 стоек и
                   130 МВт — проектная мощность, первая очередь — лето 2026 года; привлечение $190 млн —
                   январь 2022 года; «вроде бы была достигнута»; Греф назван полностью.
  extra            снято: повторяло «Предмет / доля», «Согласования» и «Условия сделки».
  отпечатки        прежние записи FIXES на переписанные поля — в proofread_absorbed.
  accepted_notes.notes  фраза о долях и залогах «в пересказе издания» снята вместе с самими фактами.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью,
каждое старое значение сверяется assert.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g9ee462fd'

TF_OLD_TAIL = ('\n\nЕсть и другая оценка: 9,1 млрд ₽ выручки IXcellerate от услуг дата-центров за 2024 год. '
               'Она посчитана по другой базе и с отчетностью ООО не сопоставляется.')
FC_OLD_HEAD = 'IXcellerate кредитуется в Сбербанке: в 2021 году компания подписала с банком три кредитных договора'
FC_NEW = ('В 2021 году IXcellerate подписала со Сбербанком и его структурами три кредитных договора, вместе почти '
          'на 2 млрд ₽.\n\nВ декабре 2021 года часть кредита ($6,3 млн) была конвертирована в акции. Доля Сбербанка '
          'официально не раскрывалась. По сторонней оценке, которая исходит из стоимости компании на конец '
          '2021 года, она могла составить около 4,6%.')
CTX_OLD_HEAD = 'Крупнее IXcellerate на российском рынке коммерческих дата-центров только структура «Ростелекома».'
CTX_NEW = (
    'IXcellerate — вторая в России по числу стойко-мест в дата-центрах, считает iKS-Consulting: 10,3 тыс. стоек '
    'к концу 2025 года и почти 12,5 тыс. по итогам 2026 года. В декабре 2025 года компания купила участок в 5,5 га '
    'рядом с поселком Вешки в Мытищах и начала строить там третий кампус. Его проектная мощность — 7500 стойко-мест '
    'и более 130 МВт в двух дата-центрах, MOS11 и MOS12. Первую очередь MOS11 собирались запустить летом 2026 года, '
    'MOS12 — начать строить в 2027 году и вводить по частям к 2029–2030 годам.\n\n'
    'ООО «Икселерейт» учреждено в феврале 2012 года Дмитрием Фокиным и в том же году полностью продано британской '
    'IXcellerate Limited. В британском реестре компаний у IXcellerate Limited записано одно лицо со значительным '
    'контролем — The Goldman Sachs Group Inc.: с 20 ноября 2021 года у нее более 25%, но не более 50% акций и '
    'голосов. В январе 2022 года IXcellerate сообщила, что привлекла около $190 млн от прежних акционеров и новых '
    'инвесторов, среди которых Mubadala, «СберИнвест» и РФПИ.\n\n'
    'По неофициальным данным, Сбербанк вел переговоры о покупке IXcellerate. По словам одного из источников, '
    'договоренность вроде бы была достигнута, но сделка сорвалась: собственники не соглашаются продавать. Другой '
    'источник допускает, что дата-центры интересны Сбербанку как стратегическое вложение, поскольку банк — '
    'крупнейший инвестор в искусственный интеллект. На Дне инвестора в ноябре 2026 года глава Сбербанка Герман Греф '
    'не исключил, что банк купит компании рынка дата-центров, но главным назвал строительство собственных; '
    'IXcellerate он не называл.\n\n'
    'По одному из неофициальных предположений, структура Сбербанка могла бы стать временным управляющим, а банк — '
    'финансово поучаствовать в покупке активов IXcellerate другим инвестором.')
EXTRA_OLD_HEAD = 'Передача IXcellerate во временное управление — возможность, о которой известно только'
NOTE_OLD = (' Доли Goldman Sachs, PIMCO и IFC на конец 2021 года и залоги по кредитам Сбербанка взяты из отчетности '
            'IXcellerate Limited в пересказе издания, на которое мы не ссылаемся; контролирующий акционер проверен '
            'по британскому реестру (Companies House, компания № 07265372).')
NOTE_NEW = (' Контролирующий акционер IXcellerate Limited взят из британского реестра (Companies House, компания '
            '№ 07265372), реестр стоит в src. Доли акционеров на конец 2021 года, залоги по кредитам Сбербанка и '
            'выручка за 2024 год сняты после второго чтения: в источниках карточки их нет.')


def fix(cards):
    out = []
    c = next(x for x in cards if x['id'] == CID)
    eco = c['eco']
    tf = eco['target_fin']
    if TF_OLD_TAIL in tf:
        assert tf.count(TF_OLD_TAIL) == 1 and tf.endswith(TF_OLD_TAIL), tf
        eco['target_fin'] = tf[:-len(TF_OLD_TAIL)]
        out.append('eco.target_fin: снят абзац о 9,1 млрд ₽')
    assert '9,1' not in eco['target_fin'] and eco['target_fin'].startswith('Выручка ООО «Икселерейт» за 2025 год')
    if eco['fin_context'] != FC_NEW:
        assert eco['fin_context'].startswith(FC_OLD_HEAD) and 'заложены' in eco['fin_context'], eco['fin_context']
        eco['fin_context'] = FC_NEW
        out.append('eco.fin_context: сняты залоги, оценка доли — «могла составить»')
    if eco['context'] != CTX_NEW:
        assert eco['context'].startswith(CTX_OLD_HEAD) and '55,8%' in eco['context'], eco['context'][:200]
        eco['context'] = CTX_NEW
        out.append('eco.context: переписан по источникам из src')
    if c.get('extra') not in (None, '', '—'):
        assert c['extra'].startswith(EXTRA_OLD_HEAD), c['extra']
        c['extra'] = '—'
        out.append('extra: снято как повтор')
    notes = c['accepted_notes']['notes']
    if NOTE_NEW not in notes:
        assert notes.count(NOTE_OLD) == 1, notes
        c['accepted_notes']['notes'] = notes.replace(NOTE_OLD, NOTE_NEW)
        out.append('accepted_notes.notes: про снятые факты')
    # записи таблицы FIXES (write_card.py) на поля, переписанные здесь: отпечаток прежнего `new` кладется в
    # proofread_absorbed, как это делает proofread.py, иначе test_review_table_is_applied_and_not_pending красный
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for field in ('eco.target_fin', 'eco.context', 'eco.fin_context', 'extra'):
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
