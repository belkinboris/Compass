# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (решение владельца в чате: «Конечно!»).
Посты про «ПО «ТОК»» (g471d1702, канал недвижимости) и LBL (g560d113d, основной
канал) вышли с «Покупатель: не раскрыт»: снимок поста сняли до того, как профиль
покупателя попал в базу. Строка покупателя заменяется той, что печатает свежая
сборка (send_telegram.fill_unknown_parties), остальной одобренный текст не
трогается. Правится и сам пост в канале, и снимок post_preview в базе.
Без ключа — сухой прогон, запись — --write.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import send_telegram as st          # noqa: E402
import format_post                  # noqa: E402
import channels                     # noqa: E402

BASE = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
TARGETS = {'g471d1702': ('telegram_posts_realty', channels.REALTY, 97, 'g2be02057'),
           'g560d113d': ('telegram_posts', channels.MAIN, 326, 'gb8c9f847')}
OLD = '<b>Покупатель:</b> не раскрыт'


def main():
    write = '--write' in sys.argv
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    comps = base['companies']
    site = st.site_channels()
    addr = {channels.MAIN: st.channel_address(site)}
    addr[channels.REALTY] = st.realty_channel_address(site, addr[channels.MAIN])
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
    client = st._client() if write else None
    for did, (store, ch, mid, buyer) in TARGETS.items():
        deal = next(d for d in base['deals'] if d['id'] == did)
        assert deal.get('buyer') == buyer, deal.get('buyer')
        assert base[store].get(did) == mid, base[store].get(did)
        old = deal.get('post_preview') or ''
        if OLD not in old:
            print(did, 'уже исправлено'); continue
        assert old.count(OLD) == 1
        new = st.fill_unknown_parties(old, deal, comps)
        # Уточнение «(Москва, 2026)» отличает профиль от управляющей компании
        # «Альфа Капитал» на сайте; в посте оно читается как опечатка.
        new = new.replace('АО «Альфа Капитал» (Москва, 2026)', 'АО «Альфа Капитал»')
        line = next(l for l in new.split('\n') if l.startswith('<b>Покупатель:</b>'))
        assert line != OLD, line
        print('%s (%s, сообщение %s): %s' % (did, ch, mid, line))
        if write:
            deal['post_preview'] = new
            text = st.initial_post_text(deal, comps)
            st.edit_message(client, token, addr[ch], mid, text, format_post.render_buttons(deal))
            print('  пост в канале исправлен')
    if write:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main()
