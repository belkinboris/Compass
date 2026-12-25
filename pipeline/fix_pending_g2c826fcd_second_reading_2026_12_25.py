# -*- coding: utf-8 -*-
"""Второе чтение 25 декабря 2026, карточка g2c826fcd (Neiry, 400 млн ₽), второй круг. Итоговое
значение eco.val записано в таблице FIXES (fixes/zzzzzzzzzzk_second_reading_2026_12_25_g2c826fcd.py);
цепочку из двух правок одного поля таблица не держит, поэтому итог второго круга кладется сюда.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g2c826fcd'


def main():
    ns = {}
    exec(open(os.path.join(ROOT, 'pipeline', 'ingest', 'fixes',
                           'zzzzzzzzzzk_second_reading_2026_12_25_g2c826fcd.py'), encoding='utf-8').read(), ns)
    final = next(f['new'] for f in ns['FIXES'] if f['field'] == 'eco.val')
    with open(PENDING, encoding='utf-8') as f:
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == ID)
    if c['eco']['val'] == final:
        print('нечего править')
        return
    assert 'Прежний раунд на 500 млн ₽ группа Neiry начала собирать' in c['eco']['val'], c['eco']['val'][:80]
    c['eco']['val'] = final
    print('eco.val')
    if '--write' in sys.argv:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
