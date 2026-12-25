# -*- coding: utf-8 -*-
"""Приток 25 декабря 2026: «Донуголь» (ga7cabf20).

1. Заметка этапа «Сделка завершена» была обрывком заметки «Коммерсанта» (20 слов подряд,
   оборвана многоточием) — пересказана своими словами.
2. `eco.sum` держал «15 млрд ₽» — это планируемые вложения покупателя в шахты, а не цена
   (`sum` снят через review.py, там же цитата «Условия сделки не раскрываются»).
Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'ga7cabf20'
OLD_TAIL = 'которая ранее получила контроль над «Донским антрацитом». Условия…'
NEW = ('О покупке АО «Донуголь» у Ахмета Паланкоева сообщила сама РПК. Цена и размер пакета не раскрыты; '
       'день сделки не назван.')


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == CID)
    ev = c['events']
    assert len(ev) == 1 and ev[0]['kind'] == 'closed', ev
    changed = False
    if ev[0]['note'] != NEW:
        assert ev[0]['note'].endswith(OLD_TAIL), ev[0]['note']
        ev[0]['note'] = NEW
        changed = True
        print(CID, 'events[0].note: пересказ')
    if c['eco'].get('sum') != '—':
        assert c['eco'].get('sum') == '15 млрд ₽' and not c.get('sum'), (c['eco'].get('sum'), c.get('sum'))
        c['eco']['sum'] = '—'
        changed = True
        print(CID, 'eco.sum: 15 млрд ₽ -> —')
    if not changed:
        print('нечего менять')
        return
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
