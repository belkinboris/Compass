# -*- coding: utf-8 -*-
"""Приток 30 декабря 2026: две карточки об изъятии имущества в пользу государства.

  g61f1892a — здания Октябрьского коньячного завода, перечень Госсовета Крыма 29 декабря 2026;
  g16678d0e — активы Корчагина, Чернова, Зиринова, Ленинский районный суд Краснодара.

Не ложится в таблицу FIXES (образец — fix_pending_g034e6e72_seizure_2026_12_19.py):
  no_parties — покупателя и продавца нет; status «Обсуждается» -> «Закрыта» — словарь статусов
  review.py слов «национализировали» / «обратил в доход государства» не знает.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
NO_PARTIES = {
    'g61f1892a': 'Национализация по постановлению Госсовета Крыма: покупателя и продавца нет, '
                 'имущество перешло Республике Крым.',
    'g16678d0e': 'Изъятие по решению суда: покупателя и продавца нет, активы перешли государству.',
}


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith('--')] or list(NO_PARTIES)
    with open(PENDING, encoding='utf-8') as f:
        data = json.load(f)
    out = []
    for cid in ids:
        c = next(x for x in data['cards'] if x['id'] == cid)
        if c.get('no_parties') != NO_PARTIES[cid]:
            assert not c.get('no_parties') and not c.get('buyer') and not c.get('buyer_name') \
                and not c.get('seller') and not c.get('seller_id'), c
            c['no_parties'] = NO_PARTIES[cid]
            out.append('%s no_parties' % cid)
        if c.get('status') != 'Закрыта':
            assert c.get('status') == 'Обсуждается', c.get('status')
            c['status'] = 'Закрыта'
            out.append('%s status: Обсуждается -> Закрыта' % cid)
        # 167 млрд ₽ — оценка изъятого из ранней версии сообщения суда (Абирег, Интерфакс), не цена;
        # пресс-служба судов и «Ведомости» дают 124 млрд. У изъятий суммы нет, оценка — в eco.val.
        if cid == 'g16678d0e' and c.get('sum'):
            assert c['sum'] == '167 млрд ₽', c['sum']
            c.setdefault('retracted', {}).setdefault('sum', []).append(c.pop('sum'))
            c['eco']['sum'] = '—'
            out.append('%s sum снята (оценка, не цена)' % cid)
        # Пост берет первый источник: у g16678d0e это должен быть первоисточник — сообщение суда
        # (второе чтение: Абирег с «167 млрд» в заголовке спорил с оценкой в карточке).
        if cid == 'g16678d0e':
            src = c.get('src') or []
            first = [x for x in src if 'max.ru/' in x[1]]
            if first and src[0] != first[0]:
                c['src'] = first + [x for x in src if x not in first]
                out.append('%s src: сообщение суда — первым' % cid)
        # «Кавказский узел» — издание иностранного агента (плашка в самой статье): ссылка снята
        # вторым чтением, факт «истец — заместитель генпрокурора» из карточки убран.
        if cid == 'g16678d0e' and any('kavkaz-uzel.ru' in x[1] for x in c.get('src') or []):
            c['src'] = [x for x in c['src'] if 'kavkaz-uzel.ru' not in x[1]]
            out.append('%s src: kavkaz-uzel.ru снят' % cid)
    print('\n'.join(out) or 'нечего править')
    if '--write' in sys.argv and out:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
