# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026 (приток 17:20 МСК): gb2be981d (Blackswan.finance) и g5253dc2a
(два здания в Екатеринбурге) — правки, которые proofread.py не принимает (новые имена и число,
снятие поля).

gb2be981d
  eco.context  связка продукта и общества (читатель не видел, что ООО из «Предмета сделки» и есть
               разработчик Blackswan.finance; полное название в кавычках приемка считает чужой
               цитатой, поэтому «компания, получившая эти деньги»); «И. Д. Касутин» →
               «Иван Касутин» (имя по ЕГРЮЛ, accepted_notes.checked.registry_owners); снят повтор
               «Как устроена сделка» про возмещение вложений.
  eco.val      снято: оценки в поле не было, фраза повторяла заголовок.
  extra        снято: повтор заголовка, суммы и «Как устроена сделка».
g5253dc2a
  eco.context  «продавал здания несколько лет» относилось к обоим зданиям, а «Дом с мезонином»
               попал в список на продажу в марте 2026 года; дом на Ильича, 2 выставлен в июле 2025
               (E1.ru, 03.07.2025). «Единственный владелец ООО … с 2011 года сдает» → как в статье
               ЕАН: «директор и владелец компании «Уралпромресурс», которая зарегистрирована в
               Екатеринбурге в июле 2011 года и специализируется на аренде и управлении
               недвижимостью».
Отпечатки записей FIXES на переписанные поля — в proofread_absorbed.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

# (карточка, поле, [(старый кусок, новый кусок)] или None — снять поле, начало старого значения)
EDITS = [
    ('gb2be981d', 'eco.context', [
        ('Ее разработчик зарегистрирован в Ярославской области и участвует в проекте «Сколково».',
         'Ее разрабатывает компания, получившая эти деньги: она зарегистрирована в Ярославской '
         'области и участвует в проекте «Сколково».'),
        ('компанию основали Антон Дорогов и И. Д. Касутин,', 'компанию основали Антон Дорогов и Иван Касутин,'),
        ('Фонд «Сколково» возмещает бизнес-ангелам часть вложений в компании-участники. Программа '
         'действует с 2019 года: за это время',
         'Программа, по которой фонд «Сколково» возмещает часть вложений, действует с 2019 года: '
         'за это время'),
    ], None),
    ('gb2be981d', 'eco.val', None, 'При вложении 210 млн ₽ оценку компании'),
    ('gb2be981d', 'extra', None, 'Пять частных инвесторов вложили 210 млн ₽'),
    ('g5253dc2a', 'eco.context', [
        ('ДОМ.РФ продавал здания несколько лет, и труднее всего было найти покупателя именно на этот дом.',
         'ДОМ.РФ продавал этот дом с июля 2025 года, и найти на него покупателя было труднее всего.'),
        ('директор и единственный владелец екатеринбургского ООО «Уралпромресурс», которое с 2011 '
         'года сдает недвижимость в аренду и управляет ею',
         'директор и владелец компании «Уралпромресурс», которая зарегистрирована в Екатеринбурге '
         'в 2011 году и занимается арендой недвижимости и управлением ею'),
    ], None),
]


def get(c, field):
    for k in field.split('.'):
        c = c[k]
    return c


def put(c, field, v):
    ks = field.split('.')
    for k in ks[:-1]:
        c = c[k]
    c[ks[-1]] = v


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    cards = {x['id']: x for x in data['cards']}
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    out = []
    for cid, field, subs, head in EDITS:
        c = cards[cid]
        old = get(c, field)
        if subs is None:
            if old in (None, '', '—'):
                continue
            assert old.startswith(head), old
            new = '—'
        else:
            if all(b in old for _, b in subs):
                continue
            new = old
            for a, b in subs:
                assert new.count(a) == 1, (cid, field, a)
                new = new.replace(a, b)
        put(c, field, new)
        out.append('%s %s: %s' % (cid, field, 'снято' if subs is None else 'переписано'))
        for f in review.FIXES:
            if f.get('id') == cid and f.get('field') == field and isinstance(f.get('new'), str) \
                    and not review.already_applied(f, c, {}):
                marks = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
                fp = review.fix_fingerprint(f['new'])
                if fp not in marks:
                    marks.append(fp)
                    out.append('%s %s: отпечаток прежней записи FIXES в proofread_absorbed' % (cid, field))
    for line in out:
        print(line)
    if not out:
        print('нечего менять')
    elif write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
