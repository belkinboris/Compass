# -*- coding: utf-8 -*-
"""Карточка очереди gde506a90 (Freedom Holding / Teez), приток 8 декабря 2026: единственный
этап родился из новости «Бизнес Online» — заметка списана с первого абзаца статьи и оборвана
многоточием (находки приемки truncated, verbatim, near_copy), а вид этапа «Переговоры»
спорит со статусом карточки «Подписана» (review.py, fixes/zzc_gde506a90_struct_2026_12_08.py).
Что произошло 8 декабря: Тимур Турлов подтвердил покупку, пресс-служба Freedom уточнила, что
сделка на этапе закрытия (Forbes Kazakhstan, уже стоит в src). Это объявление, а не подписание
в этот день — вид этапа `announced` со своим заголовком (как у g97679d43).
review.py элемент списка не адресует (known_issues/card.md, № 53а) — поэтому разовый скрипт
с assert на старое значение (docs/card_editing_scripts.md).

Запуск: python3 pipeline/fix_gde506a90_event_note_2026_12_08.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'pending.json')
CID = 'gde506a90'
OLD_NOTE_TAIL = 'подтвердил основатель и мажоритарный акционер холдинга Тимур Турлов…'
OLD_SOURCE = ['Business-gazeta.ru', 'https://www.business-gazeta.ru/news/717689']
NEW_KIND, NEW_TITLE = 'announced', 'Freedom Holding подтвердил покупку Teez'
NEW_NOTE = ('8 декабря 2026 года Тимур Турлов, основатель и главный акционер Freedom Holding Corp., '
            'подтвердил, что холдинг покупает маркетплейс Teez. Пресс-служба Freedom в тот же день '
            'уточнила, что сделка пока не завершена: идут последние процедуры перед закрытием.')
NEW_SOURCE = ['Forbes Kazakhstan',
              'https://forbes.kz/articles/sdelka-mezhdu-freedom-i-teez-nahoditsya-na-etape-zakrytiya-0e3304']


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    card = next(c for c in pending['cards'] if c['id'] == CID)
    events = card['events']
    assert len(events) == 1, events
    ev = events[0]
    if (ev['kind'], ev['title'], ev['note'], ev['source']) == (NEW_KIND, NEW_TITLE, NEW_NOTE, NEW_SOURCE):
        print('уже применено')
        return 0
    assert ev['kind'] == 'negotiations' and ev['title'] == 'Переговоры', ev
    assert ev['date'] == '2026-12-08' == card['date'], (ev['date'], card['date'])
    assert ev['note'].endswith(OLD_NOTE_TAIL), ev['note']
    assert ev['source'] == OLD_SOURCE, ev['source']
    assert card['status'] == 'Подписана' and NEW_SOURCE in card['src'], (card['status'], card['src'])
    ev['kind'], ev['title'], ev['note'], ev['source'] = NEW_KIND, NEW_TITLE, NEW_NOTE, list(NEW_SOURCE)
    print(CID, 'events[0]:', NEW_KIND, '|', NEW_TITLE, '|', NEW_NOTE, '|', NEW_SOURCE[1])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
