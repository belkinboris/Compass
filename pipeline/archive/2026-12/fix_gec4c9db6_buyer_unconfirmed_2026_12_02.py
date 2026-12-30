# -*- coding: utf-8 -*-
"""Карточка gec4c9db6 (здание на Покровке, 10, стр. 2; очередь pending.json) — снять имя
покупателя «Велком»: New Retail, единственный источник имени, снял статью (404), а брокер
«Магазин Магазинов» (Retail.ru) пишет «крупная российская производственная компания».
Бэклог E31, приток 2 декабря 2026. Снимает: ссылку на профиль gdea24f2e, источники New Retail
и два о другой сделке (Пятницкая), текст о «Велкоме»; дата — годом (дня сделки в релизе нет);
штампы приемки сбрасываются — приемка и второе чтение заново. Прежние записи FIXES карточки
снимаются (fix_files.drop_fixes_for), новый текст пишется write_card.py по релизу брокера.

Без ключа — сухой прогон, запись по --write.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
import fix_files
PATH = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'gec4c9db6'
RETAIL = 'https://www.retail.ru/rbc/pressreleases/magazin-magazinov-vystupil-brokerom-sdelki-po-prodazhe-istoricheskogo-zdaniya-na-pokrovke/'
TITLE = 'Здание на Покровке в Москве продано российской производственной компании'


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # перечитано прямо перед записью
    card = next(c for c in data['cards'] if c['id'] == CID)
    if card.get('title') == TITLE and 'buyer' not in card:
        print('уже применено'); return
    assert card['buyer'] == 'gdea24f2e', card.get('buyer')
    assert card['title'].startswith('«Велком» купил здание'), card['title']
    assert card['date'] == '2026-12-02', card['date']
    assert [s[0] for s in card['src']] == ['New Retail', 'Retail.ru', 'РИА Недвижимость', 'Москвич Mag']
    del card['buyer']
    card.pop('buyer_name', None)
    card.setdefault('retracted', {}).setdefault('buyer_name', []).append('«Велком»')
    card['title'] = TITLE
    card['date'] = '2026'
    card.pop('date_basis', None)
    card['src'] = [s for s in card['src'] if s[1] == RETAIL]
    card['asset'] = 'Здание площадью 1 175 кв. м на улице Покровке, 10, стр. 2 в Москве'
    for f in ('share', 'val', 'context'):
        card['eco'][f] = '—'
    card.pop('extra', None)
    card['events'] = [{'kind': 'closed', 'date': '2026', 'title': 'Сделка завершена',
                       'note': 'Покупателем объекта площадью 1 175 кв. м стала крупная российская производственная компания.',
                       'source': ['Retail.ru', RETAIL]}]
    for k in ('accepted', 'accepted_hash', 'second_read', 'proofread', 'proofread_absorbed',
              'deep_researched', 'reviewed'):
        card.pop(k, None)
    notes = card.get('accepted_notes') or {}
    notes.pop('no_inn', None)
    notes['notes'] = ('Покупатель не назван: брокер «Магазин Магазинов» описывает его как крупную российскую '
                      'производственную компанию. New Retail 2 декабря 2026 года называл покупателем «Велком», '
                      'но статью снял (404); другого источника имени нет — имя снято, профиль не привязан. '
                      'Дата — годом: дня сделки релиз не называет. «Магазин Магазинов» — брокер сделки, чью '
                      'сторону вел, не сказано.')
    notes.setdefault('no_profile', {})['buyer'] = (
        'покупатель по имени не назван; искали 2 декабря 2026 повторно: копии и перепечатки снятой статьи '
        'New Retail, Telegram New Retail и брокера, сайт брокера, cre.ru, malls.ru, Коммерсантъ, Ведомости, '
        'РБК Недвижимость, Москвич Mag — имени нет нигде')
    notes['searched'] = [s for s in notes.get('searched', []) if 'datanewton' not in s and 'new-retail.ru' not in s] + [
        'new-retail.ru — заметка от 2 декабря 2026 с именем «Велком» снята изданием (404), копий нет',
        'Telegram-каналы New Retail, «Магазина Магазинов», retailru, cre_ru, arendator_ru — о покупателе ничего']
    card['accepted_notes'] = notes
    touched = fix_files.drop_fixes_for(CID, write=write)
    print('правки сняты из:', touched)
    if write:
        json.dump(data, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('сухой прогон; запись — с ключом --write')


if __name__ == '__main__':
    main('--write' in sys.argv)
