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
    if not files['pending'].get('cards'):
        # очередь бывает пустой (28 декабря 2026: все карточки разобраны) — тесту нужна хотя бы одна
        files['pending']['cards'] = [{'id': 'gtest00001', 'title': 'заголовок'}]
        seeded, real_read = json.loads(json.dumps(files['pending'])), workstate.read_file
        monkeypatch.setattr(workstate, 'read_file', lambda store, *a, **k: (
            json.loads(json.dumps(seeded)) if store == 'pending' else real_read(store, *a, **k)))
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


def test_after_push_never_raises(monkeypatch, tmp_path):
    assert 'в тестах' in workstate_mirror.after_push('тест')
    monkeypatch.setenv('WORKSTATE_MIRROR_IN_TESTS', '1')
    def boom(*a, **k):
        raise RuntimeError('сеть упала')
    monkeypatch.setattr(workstate_mirror, 'run', boom)
    root = _repo(tmp_path, START)                 # копия, где git еще хранит файлы
    _git(root, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
    assert workstate_mirror.after_push('тест', root=root).startswith('Копия на сервере: не сверена')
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


# --------------------------------------------------------------------------
# Этап 3, часть 2: git отпускает рабочие файлы (песочница 19 декабря 2026)
# --------------------------------------------------------------------------
def _git(root, *args):
    import subprocess
    r = subprocess.run(['git', *args], cwd=root, capture_output=True, text=True,
                       env=dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t',
                                GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t', GIT_EDITOR='true'))
    return r


def _repo(tmp_path, files):
    root = str(tmp_path / 'repo')
    for store, rel in workstate.STORES.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(workstate.dump(files[store]))
    _git(root, 'init', '-q', '-b', 'main')
    _git(root, 'add', '-A')
    _git(root, 'commit', '-qm', 'start')
    return root


START = {'pending': {'cards': [{'id': 'c%d' % i, 't': str(i)} for i in range(1, 6)]},
         'moderation': {'decided_raw': {'r1': 'x', 'r2': 'y'}, 'sent_raw': ['r1']}}


def test_merge3_keeps_both_sides_and_leaves_their_value_in_a_clash():
    base = START['pending']
    ours = json.loads(json.dumps(base)); ours['cards'][0]['t'] = 'наша'; ours['cards'][2]['t'] = 'спор-наша'
    ours['cards'].append({'id': 'c9', 't': 'новая наша'})
    theirs = json.loads(json.dumps(base)); theirs['cards'][4]['t'] = 'их'; theirs['cards'][2]['t'] = 'спор-их'
    theirs['cards'].pop(1)
    merged, clashes = workstate.merge3(base, ours, theirs)
    assert clashes == 1
    assert [(c['id'], c['t']) for c in merged['cards']] == [
        ('c1', 'наша'), ('c3', 'спор-их'), ('c4', '4'), ('c5', 'их'), ('c9', 'новая наша')]


def test_git_paths_skips_work_files_git_no_longer_keeps(tmp_path):
    root = _repo(tmp_path, START)
    paths = ['static/data/pending.json', 'data/inbox/moderation_state.json', 'data/inbox/hold']
    assert workstate.git_paths(paths, root) == paths
    _git(root, 'rm', '-q', '--cached', 'static/data/pending.json')
    assert workstate.git_paths(paths, root) == ['data/inbox/moderation_state.json', 'data/inbox/hold']


def test_resolve_merges_a_rebase_conflict_by_record(tmp_path):
    """Забор и другой прогон поправили соседние карточки — ребейз сводится без человека."""
    root = _repo(tmp_path, START)
    _git(root, 'checkout', '-qb', 'mine')
    m = workstate.read_file('moderation', root); m['decided_raw']['r1'] = 'мое'
    workstate_mirror._write_local(root, 'moderation', m)
    _git(root, 'commit', '-qam', 'mine')
    _git(root, 'checkout', '-q', 'main')
    m = workstate.read_file('moderation', root); m['decided_raw']['r2'] = 'чужое'
    workstate_mirror._write_local(root, 'moderation', m)
    _git(root, 'commit', '-qam', 'theirs')
    _git(root, 'checkout', '-q', 'mine')
    assert _git(root, 'rebase', 'main').returncode               # соседние строки — конфликт текстом
    note = workstate_mirror.resolve(root)
    assert 'сведен по записям' in note and 'спорных' not in note, note
    assert _git(root, 'rebase', '--continue').returncode == 0
    assert workstate.read_file('moderation', root)['decided_raw'] == {'r1': 'мое', 'r2': 'чужое'}


def test_resolve_keeps_my_unpushed_edit_when_git_stops_keeping_the_file(tmp_path):
    """Свой незапушенный коммит против коммита, который убрал файл из git:
    файл остается на диске со своей правкой и в git больше не попадает."""
    root = _repo(tmp_path, START)
    _git(root, 'checkout', '-qb', 'mine')
    p = workstate.read_file('pending', root); p['cards'][0]['t'] = 'мое'
    workstate_mirror._write_local(root, 'pending', p)
    _git(root, 'commit', '-qam', 'mine')
    _git(root, 'checkout', '-q', 'main')
    _git(root, 'rm', '-q', '--cached', 'static/data/pending.json')
    _git(root, 'commit', '-qm', 'untrack')
    os.remove(os.path.join(root, 'static/data/pending.json'))
    _git(root, 'checkout', '-q', 'mine')
    assert _git(root, 'rebase', 'main').returncode               # изменено у нас, удалено у них
    note = workstate_mirror.resolve(root)
    assert 'больше не хранит' in note, note
    if _git(root, 'rebase', '--continue').returncode:
        assert _git(root, 'rebase', '--skip').returncode == 0
    assert not workstate.tracked('static/data/pending.json', root)
    assert workstate.read_file('pending', root)['cards'][0]['t'] == 'мое'


def test_first_sync_counts_my_unpushed_commit_as_mine(tmp_path):
    """Базы сверки еще нет (новая копия): точка отсчета — расхождение с
    origin/main, а не HEAD, иначе свой коммит в крючке pre-push не дослался бы."""
    root = _repo(tmp_path, START)
    _git(root, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
    p = workstate.read_file('pending', root); p['cards'][0]['t'] = 'мое'
    workstate_mirror._write_local(root, 'pending', p)
    _git(root, 'commit', '-qam', 'mine')
    base = workstate_mirror.load_base(root, 'pending')
    assert base == workstate.digest(workstate.split(START['pending']))


def test_a_missing_file_is_fetched_and_mass_deletes_never_reach_the_site(client, monkeypatch, tmp_path):
    _bridge_to(client, monkeypatch)
    monkeypatch.setenv('WORKSTATE_MIRROR_IN_TESTS', '1')
    monkeypatch.setattr(workstate_mirror, 'STAGE', 2)
    monkeypatch.setattr(site_bridge, 'token', lambda: TOKEN)
    start = {'pending': START['pending'],
             'moderation': {'decided_raw': {'r%d' % i: 'x' for i in range(200)}}}
    for store, data in start.items():
        rows = workstate.split(data)
        client.post('/api/workstate/push', json={'token': TOKEN, 'store': store,
                                                 'upsert': {k: list(v) for k, v in rows.items()}})
    a = _copy(tmp_path, 'a', start)
    m = _read(a, 'moderation')
    for i in range(120):
        del m['decided_raw']['r%d' % i]
    workstate_mirror._write_local(a, 'moderation', m)
    line = workstate_mirror.sync(root=a, source='A')
    assert 'пропало 120 записей' in line, line
    digest = client.get('/api/workstate/digest', params={'token': TOKEN, 'store': 'moderation'}).json()['digest']
    assert len(digest) == len(workstate.split(start['moderation']))
    # файла нет совсем — это не «удалить все», а «забрать с сайта»
    os.remove(os.path.join(a, workstate.STORES['moderation']))
    line = workstate_mirror.sync(root=a, source='A')
    assert 'забрана с сайта' in line, line
    assert _read(a, 'moderation') == start['moderation']


def test_without_the_site_a_missing_file_comes_from_the_snapshot(monkeypatch, tmp_path):
    def down(*a, **k):
        raise site_bridge.BridgeUnavailable('сайт недоступен')
    monkeypatch.setattr(site_bridge, 'get_json', down)
    monkeypatch.setattr(site_bridge, 'token', lambda: TOKEN)
    root = str(tmp_path)
    snap = os.path.join(root, workstate.SNAPSHOTS['pending'])
    os.makedirs(os.path.dirname(snap))
    with open(snap, 'w', encoding='utf-8') as f:
        f.write(workstate.dump(START['pending']))
    note = workstate_mirror.ensure(root)
    assert 'запасная копия' in note and 'журнал модерации: НЕТ ФАЙЛА' in note, note
    assert workstate.read_file('pending', root) == START['pending']


def test_the_hook_never_writes_work_files_while_git_keeps_them(monkeypatch, tmp_path, capsys):
    """Пока git хранит файлы, крючок только досылает: незакоммиченная правка
    остановила бы следующий `git pull --rebase` у рутины, которая их не коммитит."""
    root = _repo(tmp_path, START)
    seen = {}
    monkeypatch.setattr(workstate_mirror, 'sync', lambda root, source='', pull=True: seen.update(pull=pull) or 'x')
    monkeypatch.setattr(workstate_mirror, 'ensure', lambda root: pytest.fail('ensure while tracked'))
    assert workstate_mirror.main(['--hook', '--root', root]) == 0
    assert seen == {'pull': False}
    _git(root, 'rm', '-q', '--cached', *workstate.STORES.values())
    monkeypatch.setattr(workstate_mirror, 'ensure', lambda root: '')
    assert workstate_mirror.main(['--hook', '--root', root]) == 0
    assert seen == {'pull': True}


def test_after_push_stays_quiet_when_git_no_longer_keeps_the_files(monkeypatch, tmp_path):
    """19 декабря 2026, первый забор после отключения: строка после push
    писала «не сверена (git не отдал … из origin/main)» — ложная тревога."""
    root = _repo(tmp_path, START)
    _git(root, 'rm', '-q', '--cached', *workstate.STORES.values())
    _git(root, 'commit', '-qm', 'untrack')
    _git(root, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
    monkeypatch.setenv('WORKSTATE_MIRROR_IN_TESTS', '1')
    note = workstate_mirror.after_push('тест', root=root)
    assert 'не хранит' in note and 'не сверена' not in note, note


def test_hook_git_variables_do_not_reach_tests(tmp_path):
    """30 декабря 2026: хук pre-push в git worktree передал тестам GIT_DIR, и
    пробные коммиты тестов ушли в настоящий main, оставив его без файлов."""
    import subprocess
    env = dict(os.environ, GIT_DIR='/nonexistent', GIT_WORK_TREE='/nonexistent', GIT_INDEX_FILE='/x',
               PYTHONPATH=os.path.dirname(os.path.abspath(__file__)), DATABASE_URL='sqlite://')
    r = subprocess.run([sys.executable, '-c', 'import conftest, os; print([k for k in os.environ if k in '
                        '("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")])'],
                       cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.stdout.strip() == '[]', r.stdout + r.stderr


def test_guard_compares_with_last_version_when_base_is_gone(tmp_path):
    """Базы в ветке нет — сверка идет с версией до удаления, а не падает и не
    считает, что менять нечего."""
    import fact_edit_guard
    root = str(tmp_path)
    _git(root, 'init', '-q', '-b', 'main')
    (tmp_path / 'b.json').write_text('{"deals": [1]}')
    _git(root, 'add', '-A'); _git(root, 'commit', '-qm', 'base')
    _git(root, 'rm', '-q', 'b.json'); _git(root, 'commit', '-qm', 'gone')
    assert fact_edit_guard.base_text('main', 'b.json', root) == '{"deals": [1]}'
    with pytest.raises(SystemExit):
        fact_edit_guard.base_text('main', 'never.json', root)
