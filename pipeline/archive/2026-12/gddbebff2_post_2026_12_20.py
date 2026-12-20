"""Akzo Nobel (gddbebff2): пост в канал с новым заголовком — решение владельца и партнера
в чате 20 декабря 2026 («Публикуем? — Давай»; «Давай поменяем заголовок. Вместо 3 заводов
просто скажем свои активы в России»). Раньше у карточки было «без поста» (no_post,
telegram_posts = null) — снимается, пост уходит текстом владельца (post_override).
Заголовок карточки на сайте меняется так же.

    python3 pipeline/archive/2026-12/gddbebff2_post_2026_12_20.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fact_edit_guard  # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
ID = 'gddbebff2'
OLD = 'Akzo Nobel продала три лакокрасочные компании в России'
NEW = 'Akzo Nobel продала свои активы в России'


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))      # читается прямо перед записью
    deal = next(d for d in data['deals'] if d['id'] == ID)
    posts = data.setdefault('telegram_posts', {})
    assert deal['title'] == OLD, deal['title']
    assert posts.get(ID, 'нет') is None, 'пост уже выходил: %r' % posts.get(ID)
    assert not deal.get('post_override'), 'текст поста уже задан'
    preview = deal['post_preview']
    assert preview.count('<b>%s</b>' % OLD) == 1
    deal['title'] = NEW
    fact_edit_guard.log(deal, 'title', NEW,
                        'AkzoNobel has exited the Russian market after selling its subsidiaries in the country.',
                        'https://www.akzonobel.com/en/media/media-releases/akzonobel-exits-from-russia',
                        'владелец и партнер в чате 20.12.2026: «скажем свои активы в России»')
    deal['post_override'] = preview.replace('<b>%s</b>' % OLD, '<b>%s</b>' % NEW)
    deal['post_preview'] = deal['post_override']
    deal.pop('no_post', None)
    deal.pop('post_held', None)
    posts.pop(ID)
    print(deal['post_override'])
    if not write:
        print('сухой прогон')
        return
    json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')


if __name__ == '__main__':
    main('--write' in sys.argv)
