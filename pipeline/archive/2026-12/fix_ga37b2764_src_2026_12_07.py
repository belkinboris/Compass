# -*- coding: utf-8 -*-
"""Карточка очереди ga37b2764 («Западнодвинская ЛК»), второе чтение 7 декабря 2026: из
источников снимается заметка АБН 24 о продаже «Транслеса» «Атланту».

Почему. Приемка добавила ее ради одной фразы контекста — «51% за 5,75 млрд ₽ в конце 2024
года, 49% в июне 2025 года». Второй читатель вернул карточку: это чужая сделка, и в карточке
с нераскрытой ценой единственное крупное число в рублях оказалось не про нее; заметка АБН 24
целиком о сделке «Деметра-Холдинга» с «Атлантом», о «Западнодвинской ЛК» в ней ни слова.
Фраза из `eco.context` убрана (pipeline/ingest/fixes/written_2026_12_07_vm.py), и источник,
на который больше ничто в карточке не опирается, уходит вместе с ней. В ответе приемки
адрес назван в `no_source` — иначе он вернулся бы через `src_add`.

`review.py` источники только добавляет (поле `src` аддитивное), снять элемент списка он не
умеет — поэтому разовый скрипт с assert на старое значение (docs/card_editing_scripts.md).
pending.json читается прямо перед записью: в тот же час соседнюю карточку правит другой прогон.

Запуск: python3 pipeline/fix_ga37b2764_src_2026_12_07.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'pending.json')
CID = 'ga37b2764'
DROP = ['АБН 24',
        'https://abnews.ru/news/2025/6/26/demetra-holding-prodala-atlantu-vse-zh-d-aktivy-vklyuchaya-49-translesa']
KEEP = 'https://www.kommersant.ru/doc/9164676'


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    card = next(c for c in pending['cards'] if c['id'] == CID)
    urls = [s[1] for s in card['src']]
    if DROP[1] not in urls:
        print('уже применено')
        return 0
    assert DROP in card['src'], card['src']
    assert KEEP in urls, card['src']                      # первоисточник остается
    # Снятая сумма не должна остаться в тексте без источника.
    assert '5,75' not in card['eco']['context'], 'сначала уберите фразу о «Транслесе» из eco.context'
    card['src'] = [s for s in card['src'] if s != DROP]
    print(CID, 'src:', [s[0] for s in card['src']])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
