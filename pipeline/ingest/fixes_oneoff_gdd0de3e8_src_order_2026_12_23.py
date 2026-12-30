# -*- coding: utf-8 -*-
"""Разовая правка, 23 декабря 2026 (приток, шаг 10, приемка), очередь pending.json.

gdd0de3e8 (Руслан Шарипов / ООО «ЦРП», владелец «Горьковской пивоварни»): первым источником стояла
заметка New Retail — адрес, с которого приток узнал о сделке. Она отдает 401 (текста на диске нет)
и коротко пересказывает сообщение РБК. В пост идет первый источник, поэтому первым ставятся
«Известия» (стороны, предмет, слова «Балтики» — текст на диске), а New Retail уходит в
discovery_src (docs/card_reading.md, «Агрегатор пересказал чужую статью — источник карточки та
статья»). Подпись первого источника — имя издания («Известия»): с заголовком статьи в подписи
пост печатал двойные кавычки (docs/card_editing.md, «Подпись — имя издания по домену ссылки»).

Почему не FIXES: порядок списка src таблицей не правится (поле аддитивное).
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'gdd0de3e8'
NR = 'https://new-retail.ru/novosti/retail/gorkovskie_pivovarni_smenili_vladeltsa_posle_vykhoda_iz_biznesa_baltiki/'
IZ = 'https://iz.ru/2224200/2026-12-23/baltika-vyshla-iz-aktcionerov-gorkovskoi-pivovarni'


LABEL_OLD = 'Известия, «„Балтика“ вышла из акционеров „Горьковской пивоварни“» (23.12.2026)'
LABEL = 'Известия'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    src = card['src']
    urls = [s[1] for s in src]
    moved = urls[0] == IZ and NR not in urls
    assert moved or (urls[0] == NR and urls[1] == IZ and not card.get('discovery_src')), urls
    iz = src[0] if moved else src[1]
    assert iz[0] in (LABEL_OLD, LABEL), iz[0]
    if moved and iz[0] == LABEL:
        print(ID, 'src: уже актуально')
        return
    if not moved:
        print(ID, 'src: «Известия» -> первым, New Retail -> discovery_src')
    if iz[0] != LABEL:
        print(ID, 'src: подпись %r -> %r' % (iz[0], LABEL))
    if write:
        if not moved:
            card['discovery_src'] = [src.pop(0)]
        iz[0] = LABEL
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
