# -*- coding: utf-8 -*-
"""Разовая правка, 13 декабря 2026 (замечание второго чтения), очередь pending.json.

g11d3ff3a (Finn Flare): дата 2026-12-10 -> 2026-12-09. 10 декабря — день публикации «Ведомостей»;
о готовности уступить половину компании обратившемуся инвестору Рясова сказала The Blueprint днем
раньше (https://theblueprint.ru/news/43524, article:published_time 2026-12-09T13:27:00+03:00):
«после видеообращения к ней обратился потенциальный инвестор. Его имя она пока не раскрывает, но
говорит, что открыта к сотрудничеству и будет готова уступить половину компании».

eco.share: было «До 50% доли в ООО «Ньюфэшн» или в ООО «ФФ Стайл»…» — выбора «одно из двух обществ»
источники не называют («Ведомости» — «половину компании», New Retail — «до 50% бизнеса»). Форма «Доля в
ООО…» сохранена (prose_gate.share_regressed), «и (или)» — потому что оформление не объявлено.

Почему не FIXES: текста The Blueprint, Retail.ru и выписок ЕГРЮЛ нет в сырье на диске, review.py цитату
не найдет. Записи таблицы (fixes/zzz4_intake_2026_12_12_finnflare.py, fixes/written_2026_12_12_vm.py)
синхронизированы тем же коммитом.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

SHARE_OLD = 'До 50% доли в ООО «Ньюфэшн» или в ООО «ФФ Стайл» — основных российских обществах Finn Flare; в обоих Ксении Рясовой принадлежит 100%. В каком из обществ инвестору достанется доля, не сообщалось.'
SHARE_NEW = 'Доля в ООО «Ньюфэшн» и (или) ООО «ФФ Стайл»: до 50% бизнеса Finn Flare, который ведут эти общества; в обоих Ксении Рясовой принадлежит 100%. Как будет оформлена доля инвестора — в одном обществе или в обоих, — не сообщалось.'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g11d3ff3a']
    if card['date'] == '2026-12-09' and card['eco']['share'] == SHARE_NEW:
        print('g11d3ff3a date, eco.share: уже актуально')
        return
    assert card['date'] in ('2026-12-10', '2026-12-09'), card['date']
    assert card['eco']['share'] in (SHARE_OLD, SHARE_NEW), card['eco']['share']
    print('g11d3ff3a date: %s -> 2026-12-09; eco.share -> %r' % (card['date'], SHARE_NEW[:50]))
    if write:
        card['date'] = '2026-12-09'
        card['eco']['share'] = SHARE_NEW
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
