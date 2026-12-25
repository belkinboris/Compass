# -*- coding: utf-8 -*-
"""Второе чтение 25 декабря 2026, карточка g5a92ec0e (национализация имущества винодельческих
компаний в Крыму), второй круг. Значения полей eco.context и law.struct записаны в таблице FIXES
(fixes/zzzzzzzzzzj_second_reading_2026_12_25_g5a92ec0e.py) итоговыми; цепочку из двух правок одного
поля таблица не держит, поэтому итог второго круга кладется сюда. Заодно снят источник «Интерфакс»
(interfax.ru/russia/1135990): он о решении 16 декабря по другим объектам.

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest', 'fixes'))
ID = 'g5a92ec0e'
IF = 'https://www.interfax.ru/russia/1135990'


def main():
    ns = {}
    exec(open(os.path.join(ROOT, 'pipeline', 'ingest', 'fixes',
                           'zzzzzzzzzzj_second_reading_2026_12_25_g5a92ec0e.py'), encoding='utf-8').read(), ns)
    final = {f['field']: f['new'] for f in ns['FIXES'] if f['field'] in ('eco.context', 'law.struct')}
    with open(PENDING, encoding='utf-8') as f:
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == ID)
    out = []
    if c['eco']['context'] != final['eco.context']:
        assert c['eco']['context'].startswith(('Национализация в Крыму идет с 2014 года', 'Всего в собственность республики')), c['eco']['context'][:60]
        c['eco']['context'] = final['eco.context']
        out.append('eco.context')
    if c['law']['struct'] != final['law.struct']:
        assert 'подсчитаны по данным Госсовета Крыма' in c['law']['struct'], c['law']['struct'][:80]
        c['law']['struct'] = final['law.struct']
        out.append('law.struct')
    src = [s for s in c['src'] if s[1] != IF]
    if len(src) != len(c['src']):
        c['src'] = src
        out.append('src: снят Интерфакс')
    print('\n'.join(out) or 'нечего править')
    if '--write' in sys.argv and out:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main()
