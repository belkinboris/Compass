# -*- coding: utf-8 -*-
"""Строки «Продавец» и «Предмет» поста «Деметры» (ga5e0b137) — владелец, 16 декабря 2026:
«Мы обсуждали, что нельзя бренд писать. Непонятно, доставка морем — это что вообще».

Пост печатал «Продавец: Доставка морем» (имя профиля группы) при записанном продавце
ООО «Терминал ДМ» и «Предмет: Доля в МКООО …, которое владеет ЗТКТ» (сокращение без
расшифровки). Продавец — юрлицо с пояснением, чье оно; предмет — доля и общество с тем,
чем оно владеет; первое предложение записи доли — тем же языком.

    python3 pipeline/ingest/fixes_oneoff_demetra_post_lines_2026_12_16.py           # план
    python3 pipeline/ingest/fixes_oneoff_demetra_post_lines_2026_12_16.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, 'pipeline', 'publish'), os.path.join(ROOT, 'pipeline'),
                os.path.join(ROOT, 'pipeline', 'ingest')]
PATH = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'ga5e0b137'
OLD_SHARE_HEAD = 'Доля в МКООО «Тамань Грейн Терминал Холдингс», которое владеет ЗТКТ.'
NEW_SHARE_HEAD = ('1% в МКООО «Тамань Грейн Терминал Холдингс», головной компании зернового '
                  'терминала «Тамань» (ООО «ЗТКТ»).')
POST_SELLER = 'ООО «Терминал ДМ» (холдинг «Доставка морем», экспортер зерна)'
POST_SUBJECT = '1% в МКООО «Тамань Грейн Терминал Холдингс» — головной компании зернового терминала «Тамань»'


def main(write):
    import deal_lines
    import proofread
    base = json.load(open(PATH, encoding='utf-8'))          # перечитано прямо перед записью
    c = next(d for d in base['deals'] if d['id'] == CID)
    assert c.get('seller') == 'ООО «Терминал ДМ»', c.get('seller')
    assert not c.get('post_seller') and not c.get('post_subject')
    share = c['eco']['share']
    assert share.startswith(OLD_SHARE_HEAD), share
    trial = dict(c, post_seller=POST_SELLER, post_subject=POST_SUBJECT)
    bad = [t for _k, t in deal_lines.field_problems(trial)]
    blob = json.dumps(c, ensure_ascii=False)
    for text in (POST_SELLER, POST_SUBJECT, NEW_SHARE_HEAD):
        bad += ['числа %r нет в карточке' % n for n in proofread.numbers(text) - proofread.numbers(blob)]
    assert not bad, '\n'.join(bad)
    c['post_seller'] = POST_SELLER
    c['post_subject'] = POST_SUBJECT
    c['eco']['share'] = NEW_SHARE_HEAD + share[len(OLD_SHARE_HEAD):]
    print('post_seller :', POST_SELLER)
    print('post_subject:', POST_SUBJECT)
    print('eco.share   :', c['eco']['share'])
    if write:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Записать — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
