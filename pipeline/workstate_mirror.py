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


def after_push(source, root=ROOT) -> str:
    """Для рутин: дослать после пуша. Никогда не бросает исключений."""
    if not enabled():
        return 'Копия на сервере: выключена (WORKSTATE_MIRROR=0).'
    if os.environ.get('PYTEST_CURRENT_TEST') and not os.environ.get('WORKSTATE_MIRROR_IN_TESTS'):
        return 'Копия на сервере: в тестах не сверяется.'        # тест пуша не должен ходить на боевой сайт
    try:
        return line(run(write=True, source=source, root=root))
    except Exception as e:                                   # noqa: BLE001
        return 'Копия на сервере: не сверена (%s).' % str(e)[:200]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--write', action='store_true', help='дослать расхождения')
    ap.add_argument('--ref', default='origin/main')
    ap.add_argument('--source', default='вручную')
    args = ap.parse_args(argv)
    if not enabled():
        print('Копия на сервере: выключена (WORKSTATE_MIRROR=0).')
        return 0
    results = run(write=args.write, source=args.source, ref=args.ref)
    print(line(results))
    for r in results:
        print('  ', json.dumps(r, ensure_ascii=False))
    return 0 if all(r.get('ok') or (not args.write and not r.get('error')) for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
