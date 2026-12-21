# -*- coding: utf-8 -*-
"""Второе чтение g5ca943ae (НИКО-БАНК), 4 декабря 2026. Карточка в очереди (pending.json).

1. «Дополнительно» снято: повтор «Согласований» и «Контекста» плюс вывод, которого нет в
   источниках («выкуп зависит от исполнения предписания»). Запись таблицы на это поле убрана.
2. Записи таблицы на поля, переписанные дважды за день (eco.context, law.struct,
   eco.target_fin), сведены в одну на поле (docs/card_editing.md: одна запись на пару
   «карточка + поле»).
3. Описание профиля покупателя gff4e8464 — по обновленной статье ЕАН (4 декабря 2026), которая
   сама называет Олега Карчева владельцем покупателя со ссылкой на ЕГРЮЛ.

Запуск: python3 pipeline/fix_g5ca943ae_second_reading_2026_12_04.py [--write]
"""
import json
import os
import pprint
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'ingest'))
ROOT = os.path.dirname(HERE)
ID = 'g5ca943ae'
BATCH = os.path.join(HERE, 'ingest', 'fixes', 'written_2026_12_04_vm.py')
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD_EXTRA_START = 'Банк России признал обязательное предложение покупателя не соответствующим закону'
OLD_DESC_STARTS = ('Самарская компания Олега Карчева, совладельца Merlion и холдинга «Бюрократ».',
                   'Самарская компания, которую связывают с совладельцами холдинга «Бюрократ».',
                   'Компания, которую связывают с одним из совладельцев холдинга «Бюрократ».')
NEW_DESC = ('Компания Олега Карчева, одного из совладельцев холдинга «Бюрократ». По ЕГРЮЛ с августа 2026 года '
            'у него 99,9% общества; до этого владельцем было ООО «Глобал Трак Сервис Регион». '
            'Юрлицо — ООО «ЕвроАвтоЦентр».')


def squash(fixes):
    out, first_old, last = [], {}, {}
    for f in fixes:
        if f['id'] != ID or f['field'] == 'src':
            continue
        first_old.setdefault(f['field'], f.get('old'))
        last[f['field']] = f
    seen = set()
    for f in fixes:
        if f['id'] != ID or f['field'] == 'src':
            out.append(f)
            continue
        if f['field'] == 'extra' or f['field'] in seen:
            continue
        seen.add(f['field'])
        g = dict(last[f['field']])
        g['old'] = first_old[f['field']]
        out.append(g)
    return out


def main(write):
    import promote
    ns = {}
    exec(open(BATCH, encoding='utf-8').read(), ns)
    fixes = squash(ns['FIXES'])
    pending = promote.load_pending()          # перечитывается прямо перед записью
    card = next(c for c in pending['cards'] if c['id'] == ID)
    n = 0
    if card.get('extra'):
        assert card['extra'].startswith(OLD_EXTRA_START), card['extra']
        card.pop('extra')
        n += 1
    fm = 'https://frankmedia.ru/128673'      # статья 2023 года о другой сделке холдинга: все нужное есть в ЕАН
    if any(u == fm for _l, u in card.get('src') or []):
        card['src'] = [x for x in card['src'] if x[1] != fm]
        n += 1
    base = json.load(open(BASE, encoding='utf-8'))
    prof = base['companies']['gff4e8464']
    if prof['desc'] != NEW_DESC:
        assert prof['desc'].startswith(OLD_DESC_STARTS), prof['desc']
        prof['desc'] = NEW_DESC
        n += 1
    print('правок данных: %d; записей таблицы было %d, стало %d' % (n, len(ns['FIXES']), len(fixes)))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return
    promote.save_pending(pending)
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    head = open(BATCH, encoding='utf-8').read().split('FIXES = [', 1)[0]
    open(BATCH, 'w', encoding='utf-8').write(
        head + 'FIXES = %s\n' % pprint.pformat(fixes, width=100, sort_dicts=False))


if __name__ == '__main__':
    main('--write' in sys.argv)
