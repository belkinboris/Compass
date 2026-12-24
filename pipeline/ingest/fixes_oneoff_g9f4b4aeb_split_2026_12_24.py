# -*- coding: utf-8 -*-
"""Разделить карточку очереди g9f4b4aeb на две (решение владельца, 24 декабря 2026).

Фонд имени Виктора Еремеева одним сообщением объявил о двух вложениях в не
связанные компании: 3 млн ₽ в Looton и 5 млн ₽ в «Финансовый Терапевт». На
вопрос приемки владелец ответил: «Разделить на две». g9f4b4aeb остается
карточкой о Looton, для «Финансового Терапевта» заводится новая. Проза обеих
пишется заново через write_card.py (здесь поля текста обнуляются), штампы
чтения и приемки ставятся обычным порядком.

    python3 pipeline/ingest/fixes_oneoff_g9f4b4aeb_split_2026_12_24.py            # сухой прогон
    python3 pipeline/ingest/fixes_oneoff_g9f4b4aeb_split_2026_12_24.py --write
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'g9f4b4aeb'
NEW = 'g9f4b4ae5'
CNEWS = 'https://www.cnews.ru/news/line/2026-12-24_fond_imeni_viktora_eremeeva'
OLD_TITLE = 'Фонд имени Виктора Еремеева проинвестировал в Looton и «Финансовый Терапевт»'
EMPTY_ECO = {'context': '—', 'fin': '—', 'finadv': '—', 'rationale': '—', 'share': '—',
             'sum': '—', 'target_fin': '—', 'val': '—'}
EMPTY_LAW = {'adv': [], 'appr': '—', 'struct': '—', 'terms': '—'}


def narrow(card, title, asset, total, note, other, inn_line):
    card['title'] = title
    card['asset'] = asset
    card['sum'] = total
    card['eco'] = dict(EMPTY_ECO)
    card['law'] = copy.deepcopy(EMPTY_LAW)
    card['events'][0]['note'] = note
    card['party_evidence']['target'] = [{'field': 'asset', 'method': 'human_review', 'url': CNEWS, 'value': asset}]
    card['accepted_notes']['no_profile']['seller'] = (
        'продавца нет: деньги вложены в проект, о покупке долей у прежних участников источник не говорит; ' + inn_line)
    card['accepted_notes'].setdefault('checked', {})['duplicate_card'] = (
        'Не дубль %s: фонд одним сообщением объявил о двух вложениях в две не связанные компании; '
        'владелец 24 декабря 2026 решил вести их двумя карточками.' % other)
    for key in ('hold_reason', 'proofread_absorbed', 'accepted', 'accepted_hash', 'second_read', 'second_read_hash',
                'draft_sent', 'post_preview'):
        card.pop(key, None)


def main(write=False):
    pending = json.load(open(PENDING, encoding='utf-8'))    # читается прямо перед записью
    cards = pending['cards']
    base_ids = {d['id'] for d in json.load(open(DATA, encoding='utf-8'))['deals']}
    ids = {c['id'] for c in cards}
    if NEW in ids:
        print('Уже разделена: %s и %s в очереди.' % (OLD, NEW))
        return 0
    assert NEW not in base_ids
    old = next(c for c in cards if c['id'] == OLD)
    assert old['title'] == OLD_TITLE, old['title']
    assert old['sum'] == '8 млн ₽' and old.get('hold_reason')
    twin = copy.deepcopy(old)
    twin['id'] = NEW
    narrow(old, 'Фонд имени Виктора Еремеева проинвестировал в маркетплейс Looton 3 млн ₽',
           'маркетплейс Looton (ООО «Лутон Маркет»)', '3 млн ₽',
           'Фонд сообщил о вложении 3 млн ₽ в Looton.', NEW,
           'по ЕГРЮЛ фонда нет среди участников ООО «Лутон Маркет» (ИНН 6670528453)')
    narrow(twin, 'Фонд имени Виктора Еремеева проинвестировал в сервис «Финансовый Терапевт» 5 млн ₽',
           'сервис «Финансовый Терапевт» (ООО «ЦСКН1»)', '5 млн ₽',
           'Фонд сообщил о вложении 5 млн ₽ в «Финансовый Терапевт».', OLD,
           'по ЕГРЮЛ фонда нет среди участников ООО «ЦСКН1» (ИНН 1900013283)')
    twin['src'] = [s for s in twin['src'] if 'retail.ru' not in s[1]]
    twin['accepted_notes']['searched'] = [s for s in twin['accepted_notes']['searched'] if 'Retail.ru' not in s]
    cards.insert(cards.index(old) + 1, twin)
    for c in (old, twin):
        print('  %s | %s | %s | %s' % (c['id'], c['title'], c['asset'], c['sum']))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('Записано. В очереди карточек: %d.' % len(cards))
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
