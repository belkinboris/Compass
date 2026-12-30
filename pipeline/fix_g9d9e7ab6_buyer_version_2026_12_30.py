# -*- coding: utf-8 -*-
"""Приток 30 декабря 2026: «Группа Астра» (g9d9e7ab6) — 1С как покупатель снят заранее.

TAdviser («„1С“ стал совладельцем „Группы Астра“ – источники») называет покупателя по
неофициальным данным; «Группа Астра» инвестора не раскрыла, в 1С не ответили. Версия уже
записана в eco.context и accepted_notes.no_profile.buyer, но `enrich.py` по заголовку каждый час
предлагает поставить 1С покупателем (и уведомить подписчиков). Запись в `retracted.buyer_name`
превращает догадку в расхождение для человека (`enrich.is_retracted`).

Без ключа — сухой прогон; запись — `--write`. База перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')


def main():
    with open(BASE, encoding='utf-8') as f:
        raw = f.read()
    data = json.loads(raw)
    assert json.dumps(data, ensure_ascii=False, indent=1) + '\n' == raw, 'формат файла другой'
    deal = next(d for d in data['deals'] if d['id'] == 'g9d9e7ab6')
    assert not deal.get('buyer') and not deal.get('buyer_name'), 'покупатель уже записан'
    old = (deal.get('retracted') or {}).get('buyer_name') or []
    if '1С' in old:
        print('нечего править')
        return
    deal.setdefault('retracted', {}).setdefault('buyer_name', []).append('1С')
    print('g9d9e7ab6 retracted.buyer_name += «1С» (версия источников, не подтверждена)')
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
        print('Записано.')


if __name__ == '__main__':
    main()
