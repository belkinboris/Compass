# -*- coding: utf-8 -*-
"""Разовая правка, 15 декабря 2026 (приток, шаг 10): карточка gd5a7c34e
(«Статус капитал» / «Магнит Альянс»). Ворота пропустили повтор g1aca92fd по
заметке АБН (текст — data/inbox/raw/2026-12-15-articles.jsonl). Новое в ней
против карточки — обязательное предложение остальным акционерам: при такой
конструкции его, предположительно, делать не придется; у миноритариев 36,76%
акций, 65,9 млрд ₽ по цене вечера 14 декабря. Абзац дописывается к
law.struct, карточке добавляется источник, повтор снимается drop_pending.py.
Почему не FIXES: абзац дописывается к стоящему тексту.
Цитата: «Такая конфигурация позволит и группе, и самому «Магниту» не делать
оферту миноритариям. Совокупная стоимость пакета миноритариев вечером 14
декабря составила 65,9 млрд рублей. … Сейчас они контролируют 36,76% акций».
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'gd5a7c34e'
ABN = ['АБН', 'https://abn.agency/2026/12/15/magnit-alyans-mogut-prodat-strukture-svyazannoj-s-marathon-group/']
OLD_TAIL = 'поэтому «Магнит» называет сделку прекращением косвенного участия в уставном капитале.'
ADD = ('\n\nЕсли покупатель связан с «Марафоном», то, предположительно, ни группе, ни «Магниту» при такой '
       'конструкции не придется делать предложение о выкупе остальным акционерам. Миноритариям принадлежит '
       '36,76% акций «Магнита»; вечером 14 декабря этот пакет стоил на бирже 65,9 млрд ₽.')


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    struct = card['law']['struct']
    assert struct.endswith(OLD_TAIL) or struct.endswith(ADD), struct[-200:]
    if not struct.endswith(ADD):
        card['law']['struct'] = struct + ADD
    if ABN[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(ABN))
    sys.path.insert(0, HERE)
    import proofread
    proofread.absorb_fixes(card, {'law.struct'})
    print('%s: источников %d | хвост: …%s' % (CID, len(card['src']), card['law']['struct'][-260:]))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
