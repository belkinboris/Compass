# -*- coding: utf-8 -*-
"""Разовая правка, 31 декабря 2026 (приток, шаг 10), очередь pending.json и профили базы.

gee5db8cb (ЕМС купил оставшиеся 25% «Семейного доктора»):
1) первым источником стоял ТАСС, текст которого роботам не отдается и не прочитан;
   первоисточник — сообщение ЮМГ в канале для инвесторов — переставлен на первое место
   (первый источник идет в пост) и подписан «ЮМГ (Telegram)», ТАСС — последним;
2) профиль покупателя g7b8acf13 «Холдинг ЮМГ»: описание пересказывало сделку со
   «Скандинавией», а не компанию (уходит в строку «Покупатель» поста);
3) профиль предмета g7e5ae30b: владение 75% у ЕМС (октябрь 2025) дополнено записью о 100%.

Почему не FIXES: порядок списка src и поля профилей таблицей не правятся.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
TG = 'https://t.me/emcinvestor/121'
TASS = 'https://tass.ru/ekonomika/28468631'
OLD_DESC = ('Холдинг медицинских клиник (ЕМС, «Семейный доктор»); в 2026 году провел допэмиссию в пользу '
            '«Севергрупп» Алексея Мордашова в обмен на клиники «Скандинавия», сделка одобрена ФАС.')
NEW_DESC = ('Головная компания группы клиник «Европейский медицинский центр» (ЕМС). Зарегистрирована '
            'в Калининградской области, акции торгуются на Московской бирже.')
OWN = {"name": "Холдинг ЮМГ", "id": "g7b8acf13", "share": "100%", "as_of": "2026-12",
       "source": ["ЮМГ (Telegram)", TG]}


def main(write):
    pend = json.load(open(PENDING, encoding='utf-8'))    # перечитано прямо перед записью
    card = {c['id']: c for c in pend['cards']}['gee5db8cb']
    src = card['src']
    urls = [s[1] for s in src]
    change_p = False
    if urls[0] != TG:
        assert urls[0] == TASS and TG in urls, urls
        print('gee5db8cb src: сообщение ЮМГ -> первым, ТАСС -> последним')
        tg = src.pop(urls.index(TG))
        assert tg[0] == 'EMC', tg
        tg[0] = 'ЮМГ (Telegram)'
        tass = src.pop(0)
        src.insert(0, tg)
        src.append(tass)
        change_p = True
    else:
        print('gee5db8cb src: уже актуально')

    data = json.load(open(DATA, encoding='utf-8'))       # перечитано прямо перед записью
    comp = data['companies']
    change_d = False
    b = comp['g7b8acf13']
    if b['desc'] != NEW_DESC:
        assert b['desc'] == OLD_DESC, b['desc']
        print('g7b8acf13 desc: о компании, а не о сделке')
        b['desc'] = NEW_DESC
        change_d = True
    t = comp['g7e5ae30b']
    own = t['ownership']
    if not any(o.get('share') == '100%' for o in own):
        assert len(own) == 1 and own[0]['share'] == '75%', own
        print('g7e5ae30b ownership: + 100% у Холдинга ЮМГ, 2026-12')
        own.insert(0, OWN)
        change_d = True
    if write:
        if change_p:
            json.dump(pend, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if change_d:
            json.dump(data, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
