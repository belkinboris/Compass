# -*- coding: utf-8 -*-
"""Приток 12 декабря 2026: два здания в Екатеринбурге (g5253dc2a), этап «Сделка завершена».

Заметка этапа была списана с ЕАН (15 слов подряд). Пересказана своими словами.
Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g5253dc2a'
OLD = ('Два исторических здания в Екатеринбурге, которые продавала корпорация «Дом.рф», приобрела компания '
       'бизнесмена Сергея Флеганова. Об этом говорится в тендерной документации.')
NEW = ('По документации торгов, оба здания ДОМ.РФ достались компании Сергея Флеганова: на каждый аукцион '
       'пришла одна заявка.')


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    c = next(x for x in data['cards'] if x['id'] == CID)
    ev = c['events']
    assert len(ev) == 1 and ev[0]['kind'] == 'closed', ev
    if ev[0]['note'] == NEW:
        print('нечего менять')
        return
    assert ev[0]['note'] == OLD, ev[0]['note']
    ev[0]['note'] = NEW
    print(CID, 'events[0].note: пересказ')
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
