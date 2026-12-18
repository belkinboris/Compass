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


# --------------------------------------------------------------------------
# Этап 2: две рабочие копии правят параллельно, сайт сводит построчно
# --------------------------------------------------------------------------
def _copy(tmp_path, name, files):
    root = tmp_path / name
    for store, rel in workstate.STORES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(workstate.dump(files[store]), encoding='utf-8')
        workstate_mirror.save_base(str(root), store, workstate.digest(workstate.split(files[store])))
    return str(root)


def _read(root, store):
    return workstate.read_file(store, root)


def test_two_copies_merge_by_record_and_the_first_writer_wins_a_conflict(client, monkeypatch, tmp_path):
    _bridge_to(client, monkeypatch)
    monkeypatch.setenv('WORKSTATE_MIRROR_IN_TESTS', '1')
    monkeypatch.setattr(workstate_mirror, 'STAGE', 2)
    start = {'pending': {'cards': [{'id': 'c1', 't': 'a'}, {'id': 'c2', 't': 'b'}, {'id': 'c3', 't': 'c'}]},
             'moderation': {'decided_raw': {'r1': 'x', 'r2': 'y'}, 'sent_raw': ['r1']}}
    for store, data in start.items():
        rows = workstate.split(data)
        client.post('/api/workstate/push', json={'token': TOKEN, 'store': store,
                                                 'upsert': {k: list(v) for k, v in rows.items()}})
    a, b = _copy(tmp_path, 'a', start), _copy(tmp_path, 'b', start)

    pa = _read(a, 'pending'); pa['cards'][0]['t'] = 'A1'; pa['cards'][2]['t'] = 'A3'
    workstate_mirror._write_local(a, 'pending', pa)
    mb = _read(b, 'moderation'); mb['decided_raw']['r3'] = 'new'; del mb['decided_raw']['r2']
    workstate_mirror._write_local(b, 'moderation', mb)
    pb = _read(b, 'pending'); pb['cards'][2]['t'] = 'B3'; pb['cards'].pop(1)
    workstate_mirror._write_local(b, 'pending', pb)

    line_a = workstate_mirror.sync(root=a, source='A')
    assert 'не сверена' not in line_a, line_a
    line_b = workstate_mirror.sync(root=b, source='B')
    assert 'ВНИМАНИЕ: 1 записей' in line_b and 'cards/c3' in line_b, line_b
    workstate_mirror.sync(root=a, source='A')

    want_p = {'cards': [{'id': 'c1', 't': 'A1'}, {'id': 'c3', 't': 'A3'}]}
    want_m = {'decided_raw': {'r1': 'x', 'r3': 'new'}, 'sent_raw': ['r1']}
    for root in (a, b):
        assert _read(root, 'pending') == want_p
        assert _read(root, 'moderation') == want_m
    # повторная сверка ничего не шлет и не берет
    assert workstate_mirror.sync(root=a) == ('Сверка с сайтом: очередь карточек: без изменений; '
                                             'журнал модерации: без изменений.')


def test_server_source_switch_builds_the_file_from_the_copy(client, monkeypatch, tmp_path):
    from app import workcopy
    monkeypatch.setenv('WORKSTATE_SOURCE', 'server')
    monkeypatch.setattr(workcopy, 'BASE_DIR', str(tmp_path))
    rows = workstate.split({'cards': [{'id': 'c9', 't': 'z'}]})
    r = client.post('/api/workstate/push', json={'token': TOKEN, 'store': 'pending',
                                                 'upsert': {k: list(v) for k, v in rows.items()}})
    assert r.status_code == 200
    on_disk = json.loads((tmp_path / 'static/data/pending.json').read_text(encoding='utf-8'))
    assert on_disk == {'cards': [{'id': 'c9', 't': 'z'}]}


def test_the_site_owns_the_work_files_by_default(monkeypatch):
    """Этап 3 включен 18 декабря 2026: без переменной источник — база сайта,
    WORKSTATE_SOURCE=git возвращает чтение снимка main. Под pytest — только явно."""
    from app import workcopy
    import data_refresh
    monkeypatch.delenv('WORKSTATE_SOURCE', raising=False)
    assert workcopy.server_is_source() is False          # под pytest
    monkeypatch.delenv('PYTEST_CURRENT_TEST', raising=False)
    assert workcopy.server_is_source() is True
    assert data_refresh._workstate_server_owned() is True
    monkeypatch.setenv('WORKSTATE_SOURCE', 'git')
    assert workcopy.server_is_source() is False
