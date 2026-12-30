# -*- coding: utf-8 -*-
"""Разовая правка, 23 декабря 2026 (приток, шаг 14): сырье d24773933
(«Коммерсантъ», «Песков назвал чувствительной тему продажи активов Raiffeisen
Bank») ворота не пропустили и скрыли от консоли как иностранный контур, хотя
речь о российском Райффайзенбанке. Сделка в базе — c61052e8d («Обсуждается»).
Новое из статьи: возможный покупатель по данным Reuters (Lavrentyev Group,
Казахстан), лицензия OFAC юрфирме группы и ответ Кремля. Покупатель в поле
`buyer` не пишется: он назван агентством как возможный, сторонами не подтвержден.

Почему не FIXES: дописывается абзац к прозе eco.context. Без ключа — сухой
прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'c61052e8d'
KOMM = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9207100']
# Цитаты источника:
# «Агентство Reuters называло Lavrentyev Group из Казахстана возможным покупателем российской «дочки» австрийского банка.»
# «Юрфирма, сотрудничающая с казахстанской компанией, получила лицензию Управления по контролю за иностранными
#  активами Минфина США. Документ позволит Lavrentyev Group участвовать в переговорах и не нарушать антироссийские санкции.»
# «Lavrentyev Group принадлежит предпринимателю Андрею Лаврентьеву.»
# «Кремль не имеет права публично обсуждать сообщения о возможной продаже российских активов Raiffeisen Bank
#  International, поскольку этот вопрос относится к категории очень чувствительных деловых тем.» (23.12.2026)

TAIL = 'есть вероятность, что сделка не состоялась.'
ADD = ('\n\nReuters называл возможным покупателем российского Райффайзенбанка казахстанскую Lavrentyev Group '
       'предпринимателя Андрея Лаврентьева. Юридическая фирма, которая работает с этой группой, получила '
       'лицензию американского Минфина: с ней Lavrentyev Group может вести переговоры, не нарушая санкций. '
       '23 декабря 2026 года пресс-секретарь президента России Дмитрий Песков отказался обсуждать возможную '
       'продажу и назвал тему очень чувствительной.')


def edit(card):
    ctx = card['eco']['context']
    if ADD not in ctx:
        assert ctx.endswith(TAIL), ctx[-200:]
        ctx = ctx + ADD
    card['eco']['context'] = ctx
    if KOMM[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(KOMM))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    import proofread
    proofread.absorb_fixes(card, {'eco.context'})
    print(card['eco']['context'])
    print('источников: %d' % len(card['src']))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
