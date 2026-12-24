"""Выкуп собственных акций: ga900e320, ПАО «Глоракс» (docs/card_deal_kinds.md,
«Казначейский выкуп общество собственной доли»). Ворота поставили профиль
«Глоракс» покупателем; предмет — он же. Профиль переносится в target, роль
покупателя остается пустой, флаг buyer_is_target говорит посту и сайту, что
покупатель — сама компания. Образец — pipeline/archive/2026-11/
fix_gc816c617_buyer_is_target_2026_11_22.py.

Запуск: python3 pipeline/ingest/fixes_oneoff_ga900e320_buyer_is_target_2026_12_24.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID, PROFILE = 'ga900e320', 'g545a6a28'


def main():
    write = '--write' in sys.argv
    data = json.load(open(PENDING, encoding='utf-8'))
    for card in data['cards']:
        if card.get('id') != CID:
            continue
        if card.get('buyer_is_target') and card.get('target') == PROFILE:
            print('%s: уже сделано, ничего не меняю.' % CID)
            return
        assert card.get('buyer') == PROFILE and not card.get('target'), (card.get('buyer'), card.get('target'))
        print('%s: buyer %s -> target, buyer_is_target=True%s' % (CID, PROFILE, '' if write else ' (сухой прогон)'))
        if not write:
            return
        card['target'] = PROFILE
        card['buyer'] = None
        card['buyer_name'] = None
        card['buyer_is_target'] = True
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write('\n')
        return
    print('%s не найдена в pending.json.' % CID)


if __name__ == '__main__':
    main()
