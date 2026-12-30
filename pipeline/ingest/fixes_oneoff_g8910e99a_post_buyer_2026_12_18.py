# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток): g8910e99a («Водоходъ» / «Порт Дубровка»).
Карточка ушла в консоль раньше, чем профиль покупателя g92cf6281 попал в main (push притока
трижды проиграл гонку забору и публикации), и в одобренном тексте поста строка покупателя
вышла «не раскрыт». Покупатель известен и стоит в карточке; строка заменяется той, что
format_post.render печатает теперь, остальной одобренный текст не трогается.
Без ключа — сухой прогон, запись — --write.
"""
import json, os, sys
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'deals_promoted.json')
OLD = '<b>Покупатель:</b> не раскрыт\n'
NEW = ('<b>Покупатель:</b> АО «Водоходъ. Пассажирский Порт» — дочерняя компания круизного '
       'оператора «Водоходъ»\n')


def main():
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    deal = next(d for d in base['deals'] if d['id'] == 'g8910e99a')
    assert deal.get('buyer') == 'g92cf6281', deal.get('buyer')
    text = deal.get('post_preview') or ''
    if NEW in text:
        print('уже исправлено'); return
    assert text.count(OLD) == 1, text
    deal['post_preview'] = text.replace(OLD, NEW)
    print('g8910e99a post_preview: строка покупателя исправлена')
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
