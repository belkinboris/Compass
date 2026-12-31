# -*- coding: utf-8 -*-
"""Авторские посты канала: не о сделке и не сводка месяца (итоги года, новости
Компаса, опрос). Владелец 30 декабря 2026 прислал список постов на праздники.

Тексты — `pipeline/publish/owner_posts/posts.json` (`text` с разметкой Telegram,
`photo` — картинка рядом с файлом, `poll` — опрос, `buttons` — ссылки под постом, `at` — не раньше этого
времени, `approved` — слова владельца в чате «публикуй», заменяют кнопку). Черновик уходит в консоль с кнопками `digest~post-<ключ>`; без
«Пост в канал» ничего не публикуется. `preliminary: true` — цифры еще
обновятся: такой пост не выходит даже по кнопке, пока пометку не сняли.

    python3 pipeline/publish/owner_posts.py                      # что и когда
    python3 pipeline/publish/owner_posts.py --draft [ключ…]      # черновики в консоль
    python3 pipeline/publish/owner_posts.py --publish            # одобренные, чье время пришло
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'pipeline', 'ingest')):
    sys.path.insert(0, p)

DIR = os.path.join(HERE, 'owner_posts')
POSTS = os.path.join(DIR, 'posts.json')
CAPTION_MAX, TEXT_MAX = 1024, 4096


def visible(text):
    return re.sub(r'<[^>]+>', '', text or '')


def problems(post):
    """Что мешает посту выйти."""
    out, n = [], len(visible(post.get('text')))
    if n > (CAPTION_MAX if post.get('photo') else TEXT_MAX):
        out.append('текст длиннее предела Telegram (%d знаков)' % n)
    if re.search('[ёЁ]', post.get('text') or ''):
        out.append('буква «ё»')
    if post.get('photo') and not os.path.exists(os.path.join(DIR, post['photo'])):
        out.append('нет картинки')
    if post.get('poll') and not 2 <= len(post['poll']['options']) <= 10:
        out.append('вариантов опроса должно быть от 2 до 10')
    return out


def verdicts(decisions):
    """{ключ: последнее решение по черновику}."""
    out = {}
    for d in decisions:
        m = re.match(r'digest~post-(.+)$', str(d.get('deal_id') or ''))
        if m and d.get('verdict') in ('post_yes', 'post_no'):
            out[m.group(1)] = d['verdict']
    return out


def due(posts, decisions, now):
    """Одобренные, не вышедшие, окончательные, чье время настало."""
    said = verdicts(decisions)
    return [p for p in posts if not p.get('message_id') and not p.get('preliminary')
            and said.get(p['key'], 'post_yes' if p.get('approved') else None) == 'post_yes' and datetime.fromisoformat(p['at']) <= now]


def call(client, token, method, data, photo=None):
    files = None
    if photo:
        files = {'photo': (photo, open(os.path.join(DIR, photo), 'rb'), 'image/png')}
        data = {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in data.items()}
        r = client.post('https://api.telegram.org/bot%s/%s' % (token, method), data=data, files=files)
    else:
        r = client.post('https://api.telegram.org/bot%s/%s' % (token, method), json=data)
    body = r.json()
    if not body.get('ok'):
        raise RuntimeError(str(body.get('description')))
    return body['result']['message_id']


def send(client, token, chat, post, thread=None):
    base = {'chat_id': chat}
    if thread is not None:
        base['message_thread_id'] = thread
    if post.get('buttons') and not post.get('poll'):
        base['reply_markup'] = post['buttons']      # ссылки под постом, как у сводки месяца
    if post.get('photo'):
        mid = call(client, token, 'sendPhoto', dict(base, caption=post['text'], parse_mode='HTML'), post['photo'])
    elif post.get('text'):
        mid = call(client, token, 'sendMessage', dict(base, text=post['text'], parse_mode='HTML',
                                                      disable_web_page_preview=True))
    else:
        mid = None
    if post.get('poll'):
        poll = call(client, token, 'sendPoll', dict(
            base, question=post['poll']['question'], is_anonymous=True, allows_multiple_answers=True,
            options=[{'text': o} for o in post['poll']['options']]))
        mid = mid or poll
    return mid


def main(argv):
    posts = json.load(open(POSTS, encoding='utf-8'))
    now = datetime.now(timezone.utc)
    import approve
    decisions, handle = approve.fetch_decisions()
    said = verdicts(decisions)
    for p in posts:
        print('%-16s %s | %s | %s%s' % (p['key'], p['at'][:16], said.get(p['key'], 'решения нет'),
                                        'вышел' if p.get('message_id') else 'не выходил',
                                        ' | ПРЕДВАРИТЕЛЬНО' if p.get('preliminary') else ''))
        for x in problems(p):
            print('   мешает: ' + x)
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
    if '--draft' not in argv and '--publish' not in argv:
        return 0
    if not token:
        print('TELEGRAM_BOT_TOKEN не задан — не отправляю.')
        return 1
    import httpx
    with httpx.Client(timeout=40) as client:
        if '--draft' in argv:
            import console_topics
            import send_drafts
            keys = [a for a in argv if not a.startswith('--')]
            thread = console_topics.thread_id('decision')
            for p in posts:
                if (keys and p['key'] not in keys) or problems(p) or p.get('message_id'):
                    continue
                combo = 'mod:digest~post-%s' % p['key']
                board = {'inline_keyboard': [[
                    {'text': '📣 Пост в канал', 'callback_data': combo + ':post_ok'},
                    {'text': '🔕 Без поста', 'callback_data': combo + ':post_no'}]]}
                for chat in send_drafts.send_targets():
                    send(client, token, chat, p, thread)
                    time.sleep(1.5)
                    send_drafts.send_one(client, token, chat, '☝️ Проект поста: %s\nКогда: %s\nПравки — в чат с Клодом.'
                                         % (p['about'], p['when']), board, thread)
                    time.sleep(1.5)
                print('Черновик в консоли: ' + p['key'])
            return 0
        for p in due(posts, decisions, now):
            if problems(p):
                continue
            p['message_id'] = send(client, token, os.environ['TELEGRAM_CHANNEL_ID'], p)
            p['published_at'] = now.isoformat(timespec='seconds')
            with open(POSTS, 'w', encoding='utf-8') as f:
                json.dump(posts, f, ensure_ascii=False, indent=1)
                f.write('\n')
            print('Опубликован: %s, сообщение %s' % (p['key'], p['message_id']))
            approve.consume(handle, [d['id'] for d in decisions
                                     if d.get('deal_id') == 'digest~post-' + p['key'] and d.get('id')])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
