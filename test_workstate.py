# -*- coding: utf-8 -*-
"""Копия рабочих файлов модерации на сервере (шаг 7 переезда, этап 1):
разбиение на записи, адреса /api/workstate/*, досылка из рутины."""
import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

import main
import workstate

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pipeline'))
import site_bridge  # noqa: E402
import workstate_mirror  # noqa: E402

TOKEN = 'test-workstate-token'


@pytest.mark.parametrize('store', sorted(workstate.STORES))
def test_real_files_survive_split_and_join(store):
    data = workstate.read_file(store)
    rows = workstate.split(data)
    assert workstate.canon(workstate.join(rows.values())) == workstate.canon(data)


def test_split_keeps_list_order_empty_dicts_and_slashes_in_keys():
    data = {'cards': [{'id': 'b', 'x': 1}, {'id': 'a', 'x': 2}], 'empty': {}, 'plain': ['s', 't'],
            'urls': {'https://x.ru/a/b': {'r': 1}}, 'n': 5}
    rows = workstate.split(data)
    back = workstate.join(rows.values())
    assert back == data and [c['id'] for c in back['cards']] == ['b', 'a']
    # одна правка — одна изменившаяся запись
    data2 = json.loads(json.dumps(data))
    data2['urls']['https://x.ru/a/b']['r'] = 2
    changed, extra = workstate.diff(workstate.digest(workstate.split(data2)), workstate.digest(rows))
    assert len(changed) == 1 and not extra


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('MODERATION_TOKEN', TOKEN)
    with TestClient(main.app) as c:
        for store in workstate.STORES:
            c.post('/api/workstate/push', json={'token': TOKEN, 'store': store, 'upsert': {},
                                                'delete': list(c.get('/api/workstate/digest', params={
                                                    'token': TOKEN, 'store': store}).json()['digest'])})
        yield c


def test_endpoints_need_the_token(client):
    assert client.get('/api/workstate/digest', params={'token': 'bad', 'store': 'pending'}).status_code == 404
    assert client.post('/api/workstate/push', json={'token': '', 'store': 'pending'}).status_code == 404
    assert client.get('/api/workstate/digest', params={'token': TOKEN, 'store': 'other'}).status_code == 400


def test_push_rejects_a_row_whose_key_does_not_match_its_path(client):
    r = client.post('/api/workstate/push', json={'token': TOKEN, 'store': 'pending',
                                                 'upsert': {'0' * 40: [['cards'], '[]']}})
    assert r.status_code == 400
    assert client.get('/api/workstate/digest', params={'token': TOKEN, 'store': 'pending'}).json()['digest'] == {}


def test_write_switch_turns_off_server_writes(client, monkeypatch):
    monkeypatch.setenv('WORKSTATE_WRITE', '0')
    rows = workstate.split({'a': 1})
    r = client.post('/api/workstate/push', json={'token': TOKEN, 'store': 'pending',
                                                 'upsert': {k: list(v) for k, v in rows.items()}})
    assert r.json() == {'ok': False, 'disabled': True}
    assert client.get('/api/workstate/digest', params={'token': TOKEN, 'store': 'pending'}).json()['digest'] == {}


def _bridge_to(client, monkeypatch):
    def get_json(path, params=None, timeout=20):
        r = client.get(path, params=params or {})
        if r.status_code == 404:
            raise site_bridge.BridgeUnavailable('нет адреса')
        return r.json()

    def post_json(path, payload, timeout=20):
        r = client.post(path, json=payload)
        assert r.status_code == 200, r.text
        return r.json()
    monkeypatch.setattr(site_bridge, 'get_json', get_json)
    monkeypatch.setattr(site_bridge, 'post_json', post_json)


def test_mirror_sends_only_changes_and_the_check_sees_the_main_snapshot(client, monkeypatch):
    _bridge_to(client, monkeypatch)
    files = {s: workstate.read_file(s) for s in workstate.STORES}
    monkeypatch.setattr(workstate_mirror, 'snapshot', lambda store, ref='', root='': (files[store], 'c' * 40))

    first = workstate_mirror.run(write=True, source='тест')
    assert all(r['ok'] and r['written'] for r in first), first
    assert all(r['differ'] == r['rows'] for r in first)
    for store in workstate.STORES:
        check = client.get('/api/workstate/check', params={'token': TOKEN, 'store': store}).json()
        assert check['ok'] and check['same_file'], check

    # одна правка карточки и одна удаленная запись журнала — две записи, не весь файл
    files['pending']['cards'][0]['title'] = 'другой заголовок'
    gone = next(iter(files['moderation']['auto_drop_reasons']))
    del files['moderation']['auto_drop_reasons'][gone]
    second = {r['store']: r for r in workstate_mirror.run(write=True)}
    assert second['pending']['differ'] == 1 and second['pending']['ok']
    assert second['moderation']['extra'] == 1 and second['moderation']['ok']
    check = client.get('/api/workstate/check', params={'token': TOKEN, 'store': 'pending'}).json()
    assert check['differ'] == 1 and not check['ok']           # снимок main на диске еще старый
    assert 'расходилось 1, дослано' in workstate_mirror.line(second.values())


def test_after_push_never_raises(monkeypatch):
    assert 'в тестах' in workstate_mirror.after_push('тест')
    monkeypatch.setenv('WORKSTATE_MIRROR_IN_TESTS', '1')
    def boom(*a, **k):
        raise RuntimeError('сеть упала')
    monkeypatch.setattr(workstate_mirror, 'run', boom)
    assert workstate_mirror.after_push('тест').startswith('Копия на сервере: не сверена')
    monkeypatch.setenv('WORKSTATE_MIRROR', '0')
    assert 'выключена' in workstate_mirror.after_push('тест')
