# -*- coding: utf-8 -*-
"""Профиль gdea24f2e (заведен как «Velcom» по исследованию KSE, ни в одной карточке не стоял):
приемка карточки gec4c9db6 («Велком» купил здание на Покровке, 2 декабря 2026) привязывает его
покупателем. Имя — как пишут компанию по-русски, описание — чем она занимается (прежнее
пересказывало сделку и было неточным: бизнес Valio купило связанное ООО «Дэнир», g55f1c662).
Источники: New Retail («российский производитель мясных деликатесов, работающий с 1992 года»,
«мясокомбинат в селе Павловская Слобода»), Москвич Mag («связанная с Раисой Деминой —
бенефициаром группы компаний «Велком»»). ИНН в реестре не трогаем: решение no_match от
28 августа 2026 остается (какое юрлицо группы — сторона сделок, источники не говорят).

Запуск: python3 pipeline/fix_velkom_profile_2026_12_02.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'deals_promoted.json')
CID = 'gdea24f2e'
OLD_NAME, NEW_NAME = 'Velcom', 'Велком'
OLD_DESC = 'Покупатель российского молочного бизнеса Valio (бренд Viola) в 2022 году.'
NEW_DESC = ('Производитель мясных деликатесов из Подмосковья, работает с 1992 года; мясокомбинат '
            'в Павловской Слободе. Бенефициар группы — Раиса Демина.')
OLD_KEYS, NEW_KEYS = ['velcom'], ['velcom', 'велком']


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))  # читаем прямо перед записью
    prof = base['companies'][CID]
    if prof['name'] == NEW_NAME:
        print('уже применено')
        return 0
    assert prof['name'] == OLD_NAME, prof['name']
    assert prof['desc'] == OLD_DESC, prof['desc']
    assert base['match_keys'][CID] == OLD_KEYS, base['match_keys'][CID]
    prof['name'], prof['desc'] = NEW_NAME, NEW_DESC
    base['match_keys'][CID] = NEW_KEYS
    print(CID, '->', NEW_NAME, '|', NEW_DESC)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
