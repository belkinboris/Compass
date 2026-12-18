# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, приемка), очередь pending.json.

g1a18f52d (ООО «МЭЩ» купило 100% ООО «Спецэнерго»):
1) post_seller — «личный фонд «Балтика»»: в посте строка «Продавец: ЛФ…» подписчику непонятна;
   поле seller («ЛФ «Балтика»», как в реестре) не трогаем. Запись ЕГРЮЛ: «2026-12-11 | было: ЛФ "БАЛТИКА" (ИНН 7801752189) 100% | стало: ООО "МЭЩ"
   (ИНН 7731286291) 100%» — реестр пишет форму сокращением, таблица правок требует дословности.
2) events[0].date 2026-12-16 (день статьи) -> 2026-12-11 (та же запись ЕГРЮЛ; дата карточки уже
   исправлена партией fixes/zzzt_intake_2026_12_18_g1a18f52d_structural.py).
3) proofread_absorbed.buyer_name: приемка привязала покупателя к профилю g59d84fd1 («ООО
   «Мосэлектрощит»», legal_short ООО «МЭЩ») и сняла buyer_name; запись таблицы на «ООО «МЭЩ»»
   осталась бы непримененной (имя профиля — бренд). Отпечаток записи — как делает
   accept_card._absorb_direct_write для своих прямых правок.

Почему не FIXES: review.py не правит элементы events[] и не раскрывает сокращение формы.
Карточка ищется и в очереди, и в базе: публикация могла ее перенести. Без ключа — сухой прогон.
"""
import json
import os
import sys

FP = '5b12f9f73143'  # review.fix_fingerprint('ООО «МЭЩ»')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ID = 'g1a18f52d'
SELLER, POST_SELLER = 'ЛФ «Балтика»', 'личный фонд «Балтика»'


def main(write):
    for name in ('pending.json', 'deals_promoted.json'):
        path = os.path.join(ROOT, 'static', 'data', name)
        data = json.load(open(path, encoding='utf-8'))   # перечитано прямо перед записью
        for card in data.get('cards') or data.get('deals') or []:
            if card.get('id') != ID:
                continue
            ev = card['events'][0]
            marks = card.setdefault('proofread_absorbed', {}).setdefault('buyer_name', [])
            if card.get('post_seller') == POST_SELLER and ev['date'] == '2026-12-11' and FP in marks:
                print('%s: уже актуально' % ID)
                return 0
            assert card.get('seller') == SELLER and card.get('post_seller') in (None, POST_SELLER), card.get('seller')
            assert len(card['events']) == 1 and ev['kind'] == 'closed' and ev['date'] in ('2026-12-16', '2026-12-11'), ev
            assert card['date'] == '2026-12-11' and card.get('date_basis') == 'registry', card['date']
            print('%s %s: post_seller -> %r; events[0].date -> 2026-12-11' % (name, ID, POST_SELLER))
            if write:
                card['post_seller'] = POST_SELLER
                assert card.get('buyer') == 'g59d84fd1' and card.get('buyer_name') is None
                if FP not in marks:
                    marks.append(FP)
                ev['date'] = '2026-12-11'
                json.dump(data, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                print('Записано.')
            return 0
    print('карточка не найдена')
    return 1


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
