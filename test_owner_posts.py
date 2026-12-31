"""Авторские посты канала (pipeline/publish/owner_posts.py), 30 декабря 2026."""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
for p in ('pipeline', 'pipeline/publish', 'pipeline/ingest'):
    sys.path.insert(0, os.path.join(ROOT, p))

import owner_posts as op            # noqa: E402

POSTS = json.load(open(op.POSTS, encoding='utf-8'))
NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


def _yes(key, verdict='post_yes'):
    return {'deal_id': 'digest~post-' + key, 'verdict': verdict}


def test_every_stored_post_can_be_sent():
    assert POSTS and all(op.problems(p) == [] for p in POSTS)
    assert len({p['key'] for p in POSTS}) == len(POSTS)
    # ключ помещается в кнопку: сайт принимает до 60 знаков, Telegram — 64 байта
    assert all(len(('mod:digest~post-%s:post_ok' % p['key']).encode()) <= 64 for p in POSTS)


def test_nothing_goes_out_without_the_button_before_its_time_or_twice():
    p = {'key': 'a', 'at': (NOW - timedelta(hours=1)).isoformat(), 'text': 'т'}
    assert op.due([p], [], NOW) == []
    assert op.due([p], [_yes('a')], NOW) == [p]
    assert op.due([p], [_yes('a'), _yes('a', 'post_no')], NOW) == []
    assert op.due([dict(p, message_id=5)], [_yes('a')], NOW) == []
    assert op.due([dict(p, preliminary=True)], [_yes('a')], NOW) == []
    assert op.due([dict(p, at=(NOW + timedelta(hours=1)).isoformat())], [_yes('a')], NOW) == []


def test_an_approved_owner_post_does_not_hold_other_pushes():
    import publication_busy
    assert publication_busy.holding([_yes('a')], {'deals': []}, set(), lambda rows, base: rows) == []


def test_a_skipped_month_gets_no_digest():
    import send_telegram
    base = json.load(open(os.path.join(ROOT, 'static/data/deals_promoted.json'), encoding='utf-8'))
    assert send_telegram.digest_due(base, date(2027, 1, 4)) is None
    base['telegram_digests'].pop('2026-12')
    assert send_telegram.digest_due(base, date(2027, 1, 4)) == (2026, 12)


def test_link_buttons_go_under_the_post(monkeypatch):
    """Сводка за декабрь 2026 вышла авторским постом: кнопка «Сделки в Компасе» — как у обычной."""
    sent = []
    monkeypatch.setattr(op, 'call', lambda c, t, m, data, photo=None: sent.append((m, data)) or 1)
    board = {'inline_keyboard': [[{'text': 'Сделки', 'url': 'https://projectcompass.ru/'}]]}
    op.send(None, 't', 'c', {'text': 'текст', 'buttons': board})
    op.send(None, 't', 'c', {'text': 'текст'})
    assert sent[0][1]['reply_markup'] == board and 'reply_markup' not in sent[1][1]


def test_owner_word_in_chat_replaces_the_button_but_not_a_refusal():
    from datetime import datetime, timezone
    post = {'key': 'x', 'at': '2026-12-31T16:00:00+03:00', 'approved': 'владелец в чате'}
    now = datetime(2026, 12, 31, 13, 1, tzinfo=timezone.utc)
    assert op.due([post], [], now) == [post]
    assert op.due([dict(post, approved=None)], [], now) == []
    assert op.due([post], [], datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)) == []
    assert op.due([post], [{'deal_id': 'digest~post-x', 'verdict': 'post_no'}], now) == []
