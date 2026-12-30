# -*- coding: utf-8 -*-
"""Досылает рабочие файлы модерации в копию на сервере — шаг 7, этап 1.

`static/data/pending.json` и `data/inbox/moderation_state.json` остаются
главными в git; у сайта есть их копия в базе (`app/workcopy.py`,
таблица `work_state`). Этот скрипт берет файлы из `origin/main` (то, что
уже запушено, а не незакоммиченное в рабочей копии), сравнивает отпечатки
записей с копией и досылает только изменившиеся.

    python3 pipeline/workstate_mirror.py            # сверка: сколько расходится, ничего не пишет
    python3 pipeline/workstate_mirror.py --write    # дослать расхождения и проверить еще раз

Зовется после пуша из забора (`sweep.py`), публикации (`ship_decisions.py`)
и отправки карточки (`ship_card.py`) через `after_push()` — тот никогда не
роняет рутину: любой сбой становится одной строкой в выводе. Забор идет раз
в час, и его строка «Копия на сервере: …» — часовая сверка: досланное после
чужого пуша, которого никто не дослал, видно там как «расходилось N».

Откат этапа 1: `WORKSTATE_MIRROR=0` в окружении рутин (скрипт молчит) или
`WORKSTATE_WRITE=0` в окружении сайта (сайт не пишет копию).

ЭТАП 2 (с 17 декабря 2026; `STAGE` ниже, откат — `WORKSTATE_STAGE=1`): главная —
копия на сайте. Рутина в начале прогона и перед коммитом зовет `sync()`:
1) досылает на сайт только СВОИ правки — записи, которые в рабочем файле
   отличаются от «базы» (того, что было на сайте при прошлой сверке этой
   рабочей копии), с отпечатком базы; если запись на сайте с тех пор поменял
   другой прогон, правка не ложится поверх (конфликт, строка в выводе, на
   сайте остается его значение);
2) забирает с сайта чужие правки в рабочий файл, не трогая свои.
Git по-прежнему хранит файлы: рутина коммитит то, что получилось после
сверки, — это копия. База сверки лежит в `.git/workstate_base/` своей
рабочей копии; ее нет — база берется из файла в HEAD.

    python3 pipeline/workstate_mirror.py --sync        # этап 2: дослать свое, забрать чужое
    python3 pipeline/workstate_mirror.py --push-only   # только дослать (prepush_check.py)
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))

import workstate  # noqa: E402
import site_bridge  # noqa: E402

TIMEOUT = 90
# Этап переезда для рутин: 1 — копия с origin/main (сайт только хранит),
# 2 — сайт главный, рутины сверяются с ним построчно (sync).
STAGE = int(os.environ.get('WORKSTATE_STAGE', '2'))


def enabled() -> bool:
    return os.environ.get('WORKSTATE_MIRROR', '1') != '0'


def snapshot(store, ref='origin/main', root=ROOT):
    """Файл, каким он лежит в `ref`, и коммит."""
    path = workstate.STORES[store]
    show = subprocess.run(['git', 'show', '%s:%s' % (ref, path)], cwd=root, capture_output=True, text=True)
    if show.returncode:
        raise RuntimeError('git не отдал %s из %s' % (path, ref))
    commit = subprocess.run(['git', 'rev-parse', ref], cwd=root, capture_output=True, text=True).stdout.strip()
    return json.loads(show.stdout), commit


def plan(store, data, remote_digest):
    rows = workstate.split(data)
    changed, extra = workstate.diff(workstate.digest(rows), remote_digest)
    return rows, changed, extra


def sync_store(store, write=False, ref='origin/main', source='', root=ROOT):
    token = site_bridge.token()
    if not token:
        raise site_bridge.BridgeUnavailable('нет токена моста (MODERATION_TOKEN)')
    data, commit = snapshot(store, ref, root)
    remote = site_bridge.get_json('/api/workstate/digest', {'token': token, 'store': store}, timeout=TIMEOUT)
    rows, changed, extra = plan(store, data, remote.get('digest') or {})
    result = {'store': store, 'rows': len(rows), 'differ': len(changed), 'extra': len(extra),
              'commit': commit[:12], 'written': False}
    if not write or not (changed or extra):
        result['ok'] = not changed and not extra
        return result
    if remote.get('write_enabled') is False:
        result['ok'] = False
        result['disabled'] = True
        return result
    payload = {'token': token, 'store': store, 'commit': commit, 'source': source,
               'upsert': {k: list(rows[k]) for k in changed}, 'delete': extra}
    site_bridge.post_json('/api/workstate/push', payload, timeout=TIMEOUT)
    again = site_bridge.get_json('/api/workstate/digest', {'token': token, 'store': store}, timeout=TIMEOUT)
    _rows, changed2, extra2 = plan(store, data, again.get('digest') or {})
    result.update(written=True, ok=not changed2 and not extra2, left=len(changed2) + len(extra2))
    return result


def line(results) -> str:
    """Одна строка для отчета рутины, без диалекта."""
    parts = []
    names = {'pending': 'очередь карточек', 'moderation': 'журнал модерации'}
    for r in results:
        name = names.get(r['store'], r['store'])
        if r.get('error'):
            parts.append('%s — не сверена (%s)' % (name, r['error']))
        elif r.get('disabled'):
            parts.append('%s — запись на сайте выключена' % name)
        elif r['differ'] + r['extra'] == 0:
            parts.append('%s совпадает' % name)
        elif r.get('written'):
            parts.append('%s: расходилось %d, дослано%s' % (
                name, r['differ'] + r['extra'], '' if r.get('ok') else ', но осталось %d' % r.get('left', 0)))
        else:
            parts.append('%s: расходится %d' % (name, r['differ'] + r['extra']))
    return 'Копия на сервере: ' + '; '.join(parts) + '.'


def run(write=False, source='', ref='origin/main', root=ROOT):
    results = []
    for store in workstate.STORES:
        try:
            results.append(sync_store(store, write=write, ref=ref, source=source, root=root))
        except site_bridge.BridgeUnavailable as e:
            results.append({'store': store, 'error': e.reason})
        except Exception as e:                               # noqa: BLE001
            results.append({'store': store, 'error': str(e)[:200]})
    return results


# --------------------------------------------------------------------------
# Этап 2: построчная сверка рабочего файла с сайтом
# --------------------------------------------------------------------------
def _git(root, *args):
    return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True)


def _base_path(root, store):
    r = _git(root, 'rev-parse', '--git-path', 'workstate_base/%s.json' % store)
    rel = r.stdout.strip() if not r.returncode else ''
    if not rel or not _git(root, 'rev-parse', '--show-toplevel').stdout.strip() == os.path.realpath(root):
        return os.path.join(root, '.workstate_base', '%s.json' % store)   # не корень git (тесты)
    return rel if os.path.isabs(rel) else os.path.join(root, rel)


def load_base(root, store):
    """{kid: sha} базы сверки. Первой сверки в этой копии еще не было — версия,
    от которой копия отошла от сервера git (merge-base HEAD и origin/main):
    свои коммиты могут быть еще не запушены, и их правки — свои, они уходят на
    сайт. HEAD для этого не годится: в крючке pre-push он уже содержит свою
    правку, и та считалась бы общей (найдено в песочнице 19 декабря 2026).
    Git файла не хранит — None (файл пришел с сайта, база = он сам)."""
    try:
        with open(_base_path(root, store), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        pass
    if not os.path.exists(os.path.join(root, '.git')):
        return None
    fork = _git(root, 'merge-base', 'HEAD', 'origin/main').stdout.strip() or 'HEAD'
    head = _git(root, 'show', '%s:%s' % (fork, workstate.STORES[store]))
    if head.returncode:
        return None
    try:
        return workstate.digest(workstate.split(json.loads(head.stdout)))
    except ValueError:
        return None


def save_base(root, store, base):
    path = _base_path(root, store)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(base, f)
    os.replace(path + '.tmp', path)


def _read_local(root, store):
    try:
        return workstate.read_file(store, root)
    except FileNotFoundError:
        return {}


def _write_local(root, store, data):
    path = os.path.join(root, workstate.STORES[store])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(workstate.dump(data))
    os.replace(path + '.tmp', path)


MAX_DELETES = 50


def _chunks(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def site_file(store, token=None):
    """(файл целиком с сайта, отпечатки). Бросает BridgeUnavailable."""
    token = token or site_bridge.token()
    if not token:
        raise site_bridge.BridgeUnavailable('нет токена моста (MODERATION_TOKEN)')
    server = site_bridge.get_json('/api/workstate/digest', {'token': token, 'store': store},
                                  timeout=TIMEOUT).get('digest') or {}
    if not server:
        raise site_bridge.BridgeUnavailable('копия на сайте пуста')
    rows = {}
    for part in _chunks(server, 3000):
        got = site_bridge.post_json('/api/workstate/rows', {'token': token, 'store': store, 'kids': part},
                                    timeout=TIMEOUT).get('rows') or {}
        rows.update({k: (v[0], v[1]) for k, v in got.items()})
    missing = set(server) - set(rows)
    if missing:
        raise site_bridge.BridgeUnavailable('сайт не отдал %d записей' % len(missing))
    return workstate.join(rows.values()), server


def fetch_full(store, root=ROOT, token=None) -> int:
    """Положить в рабочую копию файл с сайта целиком; база сверки = сайт."""
    data, server = site_file(store, token)
    _write_local(root, store, data)
    save_base(root, store, dict(server))
    return len(server)


def from_snapshot(store, root=ROOT) -> bool:
    """Сайт недоступен, а файла нет: взять запасную копию из git."""
    src = os.path.join(root, workstate.SNAPSHOTS[store])
    if not os.path.exists(src):
        return False
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    _write_local(root, store, data)
    save_base(root, store, workstate.digest(workstate.split(data)))
    return True


def ensure(root=ROOT) -> str:
    """Файла нет — забрать с сайта, а сайт молчит — из запасной копии. Не бросает."""
    names = {'pending': 'очередь карточек', 'moderation': 'журнал модерации'}
    parts = []
    for store, path in workstate.STORES.items():
        if os.path.exists(os.path.join(root, path)):
            continue
        try:
            parts.append('%s: забрана с сайта (%d записей)' % (names[store], fetch_full(store, root)))
        except Exception as e:                               # noqa: BLE001
            if from_snapshot(store, root):
                parts.append('%s: сайт недоступен (%s) — взята запасная копия из git' % (names[store], str(e)[:120]))
            else:
                parts.append('%s: НЕТ ФАЙЛА — сайт недоступен (%s), запасной копии нет' % (names[store], str(e)[:120]))
    return ('Рабочие файлы: ' + '; '.join(parts) + '.') if parts else ''


def write_snapshot(root=ROOT) -> str:
    """Запасная копия в git: файлы с сайта целиком — в data/workstate/."""
    if not enabled():
        return 'Запасная копия: выключена (WORKSTATE_MIRROR=0).'
    if os.environ.get('PYTEST_CURRENT_TEST') and not os.environ.get('WORKSTATE_MIRROR_IN_TESTS'):
        return 'Запасная копия: в тестах не пишется.'
    out = []
    for store, path in workstate.SNAPSHOTS.items():
        data, server = site_file(store)
        target = os.path.join(root, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        text = workstate.dump(data)
        try:
            with open(target, encoding='utf-8') as f:
                if f.read() == text:
                    continue
        except OSError:
            pass
        with open(target + '.tmp', 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(target + '.tmp', target)
        out.append(path)
    return 'Запасная копия: ' + (', '.join(out) + ' обновлены' if out else 'без изменений') + '.'


def _stage(root, stage, path):
    r = _git(root, 'show', ':%d:%s' % (stage, path))
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def resolve(root=ROOT) -> str:
    """Конфликт git в рабочих файлах (ребейз или слияние) — свести по записям.
    Сайт для этого не нужен: три версии файла (общий предок, наша, их) лежат
    в индексе git. Запись поменяла одна сторона — берется ее значение, обе —
    значение стороны, что уже на сервере git (на сайте свое и так есть: рутины
    сверяются до коммита, а сверку после ребейза делает крючок).
    Git файл больше не хранит (этап 3) — убрать из индекса, на диске оставить
    нашу версию. Отмечает файлы разрешенными; на сайт не ходит."""
    conflicted = set(_git(root, 'diff', '--name-only', '--diff-filter=U').stdout.split())
    work = [p for p in workstate.STORES.values() if p in conflicted]
    if not work:
        return 'Конфликта в рабочих файлах нет.'
    rebasing = any(os.path.isdir(os.path.join(root, _git(root, 'rev-parse', '--git-path', d).stdout.strip()))
                   for d in ('rebase-merge', 'rebase-apply'))
    # В ребейзе стадия 2 — то, что пришло с сервера git, 3 — наш коммит; в слиянии наоборот.
    up, me = (2, 3) if rebasing else (3, 2)
    notes = []
    for path in work:
        base, ours, theirs = _stage(root, 1, path), _stage(root, me, path), _stage(root, up, path)
        full = os.path.join(root, path)
        if theirs is None:
            # на сервере git файла больше нет: из индекса убрать, свою версию оставить на диске
            keep = ours if ours is not None else (json.load(open(full, encoding='utf-8')) if os.path.exists(full) else None)
            _git(root, 'rm', '-q', '--cached', '--', path)
            if keep is not None:
                with open(full + '.tmp', 'w', encoding='utf-8') as f:
                    f.write(workstate.dump(keep))
                os.replace(full + '.tmp', full)
            notes.append('%s: git его больше не хранит — убран из git, на диске оставлен' % path)
            continue
        if ours is None:
            merged, clashes = theirs, 0
        else:
            merged, clashes = workstate.merge3(base or {}, ours, theirs)
        with open(full + '.tmp', 'w', encoding='utf-8') as f:
            f.write(workstate.dump(merged))
        os.replace(full + '.tmp', full)
        _git(root, 'add', '--', path)
        notes.append('%s: сведен по записям%s' % (path, ', спорных %d (оставлены значения с сервера git)' % clashes
                                                  if clashes else ''))
    return 'Конфликт разобран: ' + '; '.join(notes) + '.'


def sync_store2(store, root=ROOT, source='', pull=True):
    """Дослать свои правки, забрать чужие. Возвращает счет для строки отчета."""
    token = site_bridge.token()
    if not token:
        raise site_bridge.BridgeUnavailable('нет токена моста (MODERATION_TOKEN)')
    if not os.path.exists(os.path.join(root, workstate.STORES[store])):
        # ФАЙЛА НЕТ — ЭТО НЕ «ВСЕ ЗАПИСИ УДАЛЕНЫ». Новый контейнер или git
        # только что убрал файл из рабочей копии (этап 3): забрать целиком.
        n = fetch_full(store, root=root, token=token)
        return {'store': store, 'sent': 0, 'conflicts': 0, 'taken': n, 'removed': 0}
    data = _read_local(root, store)
    rows = workstate.split(data)
    local = workstate.digest(rows)
    base = load_base(root, store)
    if base is None:
        base = dict(local)
    remote = site_bridge.get_json('/api/workstate/digest', {'token': token, 'store': store}, timeout=TIMEOUT)
    server = remote.get('digest') or {}
    if not server:
        raise site_bridge.BridgeUnavailable('копия на сайте пуста — сначала этап 1 (--write)')
    result = {'store': store, 'sent': 0, 'conflicts': 0, 'taken': 0, 'removed': 0}

    # Запись, которая на сайте уже такая же (пришла через git от другого
    # прогона), — не своя правка: только обновить базу, не слать.
    for k in [k for k in local if local[k] != base.get(k) and server.get(k) == local[k]]:
        base[k] = local[k]
    for k in [k for k in base if k not in local and k not in server]:
        base.pop(k)
    mine = [k for k in local if local[k] != base.get(k)]
    gone = [k for k in base if k not in local]
    if len(gone) > MAX_DELETES:
        # Предохранитель: столько удалений за раз не делает ни один скрипт —
        # это порченый или чужой файл. Не слать, файл поправит --ensure/--resolve.
        raise site_bridge.BridgeUnavailable(
            'в рабочем файле пропало %d записей разом — на сайт не отправлено; '
            'файл испорчен — удалите его, следующая сверка заберет его с сайта' % len(gone))
    if mine or gone:
        if remote.get('write_enabled') is False:
            raise site_bridge.BridgeUnavailable('запись на сайте выключена (WORKSTATE_WRITE=0)')
        payload = {'token': token, 'store': store, 'source': source,
                   'commit': _git(root, 'rev-parse', 'HEAD').stdout.strip(),
                   'upsert': {k: list(rows[k]) for k in mine}, 'delete': gone,
                   'expect': {k: base.get(k) for k in mine + gone}}
        answer = site_bridge.post_json('/api/workstate/push', payload, timeout=TIMEOUT)
        lost = set(answer.get('conflicts') or [])
        for k in mine:
            base[k] = local[k]           # свое отдано — или конфликт: тогда ниже берем значение сайта
        for k in gone:
            base.pop(k, None)
        result['sent'] = len(mine) + len(gone) - len(lost)
        result['conflicts'] = len(lost)
        result['conflict_paths'] = [rows[k][0] for k in lost if k in rows][:5]
        for k in lost & set(gone):
            base[k] = server.get(k)      # удаление не легло — запись вернется с сайта
        server = site_bridge.get_json('/api/workstate/digest', {'token': token, 'store': store},
                                      timeout=TIMEOUT).get('digest') or {}
    if pull:
        take = [k for k in server if server[k] != local.get(k)
                and local.get(k) == base.get(k)]
        take += [k for k, s in base.items() if k not in local and k in server and k not in take]
        drop = [k for k in local if k not in server and local[k] == base.get(k)]
        if take or drop:
            got = site_bridge.post_json('/api/workstate/rows', {'token': token, 'store': store, 'kids': take},
                                        timeout=TIMEOUT).get('rows') or {}
            fresh = {k: (v[0], v[1]) for k, v in got.items()}
            workstate.patch(data, fresh, [rows[k][0] for k in drop])
            _write_local(root, store, data)
            result['taken'], result['removed'] = len(fresh), len(drop)
        base = {k: (base.get(k) if local.get(k) != base.get(k) and k in local else s)
                for k, s in server.items()}
        for k in local:
            if k not in server and local[k] != base.get(k):
                pass                     # своя новая запись, не дошедшая до сайта: дошлется в следующий раз
    save_base(root, store, base)
    return result


def sync(root=ROOT, source='', pull=True) -> str:
    """Для рутин (этап 2): никогда не бросает, возвращает строку отчета."""
    if not enabled():
        return 'Сверка с сайтом: выключена (WORKSTATE_MIRROR=0).'
    if STAGE < 2:
        return 'Сверка с сайтом: этап 1 — файлы главные, копия досылается после пуша.'
    if os.environ.get('PYTEST_CURRENT_TEST') and not os.environ.get('WORKSTATE_MIRROR_IN_TESTS'):
        return 'Сверка с сайтом: в тестах не идет.'
    names = {'pending': 'очередь карточек', 'moderation': 'журнал модерации'}
    parts = []
    # Файла нет (новая копия после этапа 3) — забрать с сайта, а если сайт
    # молчит — из запасной копии: скрипт после сверки читает файл и без него упал бы.
    got = ensure(root)
    if got:
        parts.append(got.rstrip('.'))
    for store in workstate.STORES:
        name = names[store]
        try:
            r = sync_store2(store, root=root, source=source, pull=pull)
        except site_bridge.BridgeUnavailable as e:
            parts.append('%s — не сверена (%s)' % (name, e.reason))
            continue
        except Exception as e:                               # noqa: BLE001
            parts.append('%s — не сверена (%s)' % (name, str(e)[:200]))
            continue
        bits = []
        if r['sent']:
            bits.append('отправлено своих записей %d' % r['sent'])
        if r['taken'] or r['removed']:
            bits.append('получено с сайта %d' % (r['taken'] + r['removed']))
        if r['conflicts']:
            bits.append('ВНИМАНИЕ: %d записей за это время поменял другой прогон — оставлены его '
                        'значения (%s)' % (r['conflicts'], ', '.join('/'.join(map(str, p)) for p in r['conflict_paths'])))
        parts.append('%s: %s' % (name, '; '.join(bits) if bits else 'без изменений'))
    return 'Сверка с сайтом: ' + '; '.join(parts) + '.'


def after_push(source, root=ROOT) -> str:
    """Для рутин: дослать после пуша. Никогда не бросает исключений."""
    if not enabled():
        return 'Копия на сервере: выключена (WORKSTATE_MIRROR=0).'
    if os.environ.get('PYTEST_CURRENT_TEST') and not os.environ.get('WORKSTATE_MIRROR_IN_TESTS'):
        return 'Копия на сервере: в тестах не сверяется.'        # тест пуша не должен ходить на боевой сайт
    try:
        if not any(_git(root, 'cat-file', '-e', 'origin/main:' + p).returncode == 0
                   for p in workstate.STORES.values()):
            # Этап 3, часть 2: git файлы не хранит — сравнивать сайт не с чем,
            # сверка идет напрямую (крючки git и сверка в скриптах).
            return 'Копия на сервере: git рабочие файлы не хранит — сверка с сайтом идет напрямую.'
        if STAGE >= 2:
            # Сайт главный: копию с main поверх не кладем (затерла бы правки,
            # которые еще не доехали до git), только сравниваем.
            return line(run(write=False, source=source, root=root)).replace(
                'расходится', 'отличается от git')
        return line(run(write=True, source=source, root=root))
    except Exception as e:                                   # noqa: BLE001
        return 'Копия на сервере: не сверена (%s).' % str(e)[:200]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--write', action='store_true', help='этап 1: дослать расхождения с origin/main')
    ap.add_argument('--sync', action='store_true', help='этап 2: дослать свое, забрать чужое')
    ap.add_argument('--push-only', action='store_true', help='этап 2: только дослать свое')
    ap.add_argument('--ensure', action='store_true', help='нет рабочего файла — забрать с сайта (или из запасной копии)')
    ap.add_argument('--hook', action='store_true', help='из крючка git: сверка, никогда не роняет команду git')
    ap.add_argument('--snapshot', action='store_true', help='запасная копия с сайта в data/workstate/')
    ap.add_argument('--resolve', action='store_true', help='разобрать конфликт git в рабочих файлах')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--ref', default='origin/main')
    ap.add_argument('--source', default='вручную')
    args = ap.parse_args(argv)
    if not enabled():
        print('Копия на сервере: выключена (WORKSTATE_MIRROR=0).')
        return 0
    if args.hook:
        try:
            # Пока git хранит рабочие файлы (до части 2 этапа 3), крючок их на
            # диске не меняет: незакоммиченная правка tracked-файла остановила бы
            # следующий `git pull --rebase` у рутины, которая их не коммитит.
            in_git = any(workstate.tracked(p, args.root) for p in workstate.STORES.values())
            text = sync(root=args.root, source=args.source, pull=not (args.push_only or in_git))
            if any(w in text for w in ('отправлено', 'получено', 'забрана', 'запасная', 'НЕТ ФАЙЛА',
                                       'ВНИМАНИЕ', 'не сверена')):
                print(text)
        except Exception as e:                               # noqa: BLE001
            print('Сверка с сайтом: не прошла (%s)' % str(e)[:200])
        return 0
    if args.ensure:
        print(ensure(args.root) or 'Рабочие файлы на месте.')
        return 0
    if args.snapshot:
        print(write_snapshot(args.root))
        return 0
    if args.resolve:
        print(resolve(args.root))
        return 0
    if args.sync or args.push_only:
        text = sync(root=args.root, source=args.source, pull=not args.push_only)
        print(text)
        return 0 if 'не сверена' not in text else 1
    results = run(write=args.write, source=args.source, ref=args.ref)
    print(line(results))
    for r in results:
        print('  ', json.dumps(r, ensure_ascii=False))
    return 0 if all(r.get('ok') or (not args.write and not r.get('error')) for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
