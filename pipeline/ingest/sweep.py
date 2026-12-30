"""Частый забор новостей без агента (28 октября 2026).

Владелец: «почему нельзя по нахождении новости сразу отправить в консоль,
если сомнительная…». Раньше забор, фильтр, ворота и показ сырья жили внутри
часового прогона притока, который шел часами. Здесь — та же цепочка скриптов
и ничего, что требует чтения человеком или моделью:

  fetch.py → triage.py → draft.py → promote.py --write → signals.py --write
  → список несрешенного сырья (raw_screen.py) → [агент отсеивает мусор:
  raw_screen.py --drop] → send_drafts.py --write (сырье ⚠️ с кнопками;
  готовые карточки, если их еще не показал сервер) → напоминание в личку о
  том, что сутки ждет решения (remind_undecided.py) → коммит очереди,
  hold-файлов и памяти о сырье → push.

Две фазы, потому что между ними — единственный шаг по смыслу: отсев
очевидного мусора в сырье (routines/intake.md, шаг 14: свадьбы, курсы,
гайды, криминальная хроника). Первый забор 28 октября 2026 без этого шага
отправил в консоль «МВД пресекло работу криптообменников…» — владелец:
«как это оказалось в сомнительных?». Механические правила classify.py
дополнены, но правило притока «решение по смыслу, не механика» остается:
перед показом сырье читает агент, пусть и на полминуты.

Что остается агенту притока: чтение источников, написание карточки,
приемка, второе чтение, показ готовой карточки (`ship_card.py`), запись в
базу. Память «что уже показано» — на сайте (/api/moderation/shown), поэтому
два контейнера (этот и прогон притока) не показывают одно и то же дважды.

    python3 pipeline/ingest/sweep.py            # все сухо
    python3 pipeline/ingest/sweep.py --write    # фаза 1: забор, ворота, список сырья на отсев
    python3 pipeline/ingest/sweep.py --send     # фаза 2: показ в консоль, коммит, push
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TRACKED = ['static/data/pending.json', 'static/data/signals.json', 'data/inbox/hold', 'data/inbox/duplicates',
           'data/inbox/moderation_state.json', 'data/inbox/undecided_reminders.json', 'data/workstate']
REMINDERS = 'data/inbox/undecided_reminders.json'
WORK_FILES = ('static/data/pending.json', 'data/inbox/moderation_state.json')


def run(name, *args, must=True):
    r = subprocess.run([sys.executable, os.path.join(HERE, name), *args], cwd=ROOT, capture_output=True, text=True)
    tail = (r.stdout or '').strip().splitlines()[-3:]
    print('%s %s → %s' % (name, ' '.join(args), ' | '.join(tail)[:300]))
    if r.returncode and must:
        print((r.stderr or '').strip()[-600:])
        raise SystemExit('%s упал (код %d)' % (name, r.returncode))
    return r


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)


def commit_and_push(message):
    # Только существующие пути: `git add` с несуществующим путем отказывается
    # добавлять ВСЕ (13 ноября 2026: файла напоминаний еще не было, коммит не
    # создавался, а прогон писал «Запушено» — отсев терялся с 12 ноября).
    workstate_sync(ROOT, 'забор')
    workstate_snapshot()
    # Рабочие файлы — только пока git их хранит (этап 3 шага 7 их отпускает:
    # `git add` по пути из .gitignore роняет команду целиком).
    sys.path.insert(0, ROOT)
    import workstate
    paths = workstate.git_paths([p for p in TRACKED if os.path.exists(os.path.join(ROOT, p))], ROOT)
    added = git('add', *paths)
    if added.returncode:
        print('git add не прошел: %s' % added.stderr.strip()[:200])
        return 1
    if not git('diff', '--cached', '--name-only', '--', *paths).stdout.strip():
        print('Нового нет — коммитить нечего.')
        return 0
    made = git('commit', '-q', '-m', message)
    if made.returncode:
        print('КОММИТ НЕ СОЗДАН: %s' % (made.stderr or made.stdout).strip()[:200])
        return 1
    for i in range(4):
        if git('pull', '--rebase', '--autostash', 'origin', 'main').returncode and rebasing() \
                and not settle_rebase():
            print('git pull: конфликт не в служебных файлах сырья — ребейз отменен, '
                  'очередь останется локальной до следующего забора.')
            return 1
        if git('push', 'origin', 'HEAD:main').returncode == 0:
            print('Запушено.')
            mirror_after_push('забор')
            return 0
        time.sleep(2 ** (i + 1))
    print('push не прошел после четырех попыток — очередь останется локальной до следующего забора.')
    return 1




def workstate_sync(root, source, pull=True):
    """Шаг 7, этап 2: дослать свои правки очереди и журнала на сайт и забрать
    чужие (pipeline/workstate_mirror.py). Сбой не роняет прогон."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import workstate_mirror
        print(workstate_mirror.sync(root=root, source=source, pull=pull))
    except Exception as e:                                   # noqa: BLE001
        print('Сверка с сайтом: не прошла (%s).' % str(e)[:200])


SNAPSHOT_EVERY_H = 3


def workstate_snapshot(now=None):
    """Запасная копия очереди и журнала модерации в git (data/workstate/):
    по ней работают проверка на GitHub, тесты и рутина, у которой сайт не
    ответил, когда файла еще нет. Пишет только забор (один писатель — нет
    конфликтов), раз в SNAPSHOT_EVERY_H часа. Сбой не роняет прогон."""
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    if now.hour % SNAPSHOT_EVERY_H and os.path.exists(os.path.join(ROOT, 'data/workstate/pending.json')):
        return
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import workstate_mirror
        print(workstate_mirror.write_snapshot(ROOT))
    except Exception as e:                                   # noqa: BLE001
        print('Запасная копия: не обновлена (%s).' % str(e)[:200])


def mirror_after_push(source):
    """Шаг 7, этап 1: дослать запушенные рабочие файлы в копию на сайте.
    Сбой копии не роняет прогон — только строка в выводе."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import workstate_mirror
        print(workstate_mirror.after_push(source))
    except Exception as e:                                   # noqa: BLE001
        print('Копия на сервере: не сверена (%s).' % str(e)[:200])


def rebasing():
    """Ребейз еще идет (REBASE_HEAD для этого не годится: он остается и после конца)."""
    return any(os.path.exists(os.path.join(ROOT, git('rev-parse', '--git-path', d).stdout.strip()))
               for d in ('rebase-merge', 'rebase-apply'))


def settle_rebase():
    """Ребейз остановился на конфликте. 9 ноября 2026: приток и забор в одну
    минуту записали `data/inbox/hold/<день>.json`, ребейз встал посреди файла
    с маркерами конфликта, и следующий забор упал на чтении JSON. Файлы
    сырья (`hold/`) каждый прогон собирает заново — берем версию из main и
    продолжаем. Конфликт в чем-то другом — ребейз отменяется, ничего не
    теряется. Возвращает True, если ребейз довели до конца."""
    while True:
        files = [f for f in git('diff', '--name-only', '--diff-filter=U').stdout.split() if f]
        if not files:
            if rebasing():
                git('rebase', '--abort')
                return False
            return True
        # Очередь карточек и журнал модерации (18–19 декабря 2026: пять раз за
        # утро сводились вручную) — сводятся по записям, без участия человека.
        work = [f for f in files if f in WORK_FILES]
        if work:
            sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
            import workstate_mirror
            print(workstate_mirror.resolve(ROOT))
            files = [f for f in files if f not in WORK_FILES]
            if [f for f in git('diff', '--name-only', '--diff-filter=U').stdout.split() if f in WORK_FILES]:
                git('rebase', '--abort')
                return False
        if not all(f.startswith('data/inbox/hold/') or f == REMINDERS for f in files):
            git('rebase', '--abort')
            return False
        # Отметки напоминаний — свежее наша версия (в ребейзе это --theirs):
        # иначе через час напомнили бы еще раз о том же.
        if REMINDERS in files:
            git('checkout', '--theirs', '--', REMINDERS)
        hold = [f for f in files if f != REMINDERS]
        if hold:
            git('checkout', '--ours', '--', *hold)
        if files:
            git('add', '--', *files)
        r = subprocess.run(['git', 'rebase', '--continue'], cwd=ROOT, capture_output=True, text=True,
                           env=dict(os.environ, GIT_EDITOR='true'))
        if r.returncode and not git('diff', '--name-only', '--diff-filter=U').stdout.strip():
            # пустой коммит после разрешения — пропускаем его
            git('rebase', '--skip')
        if not rebasing():
            return True


STALE_DECISION_MIN = 30


def stale_decisions_warning(now=None):
    """Решения людей из консоли ждут публикацию дольше STALE_DECISION_MIN минут —
    сказать вслух: их доведет до поста `ship_decisions.py --write` (28 октября
    2026, «пост больше двух часов назад одобрил»).

    БЕЗ ВЕРХНЕЙ ОТСЕЧКИ ПО ВОЗРАСТУ (ревизия 17 ноября 2026). `publication_busy`
    по умолчанию отбрасывает решения старше трех часов — для ожидания перед push
    это верно, для предупреждения нет: решение, нажатое в 21:55, к первому
    утреннему забору (08:50) старше трех часов, и забор о нем молчал до
    публикации в 10:05."""
    try:
        from datetime import datetime, timedelta, timezone
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import publication_busy
        now = now or datetime.now(timezone.utc)
        old = [d for d in publication_busy.busy(stale_h=None)
               if now - datetime.fromisoformat(str(d.get('created_at'))).replace(
                   tzinfo=datetime.fromisoformat(str(d.get('created_at'))).tzinfo or timezone.utc)
               > timedelta(minutes=STALE_DECISION_MIN)]
    except Exception as e:  # noqa: BLE001 — страховка не должна ронять забор
        print('Проверка решений не удалась: %s' % e)
        return []
    if old:
        print('\nРЕШЕНИЯ ЖДУТ ДОЛЬШЕ %d МИНУТ (%s) — публикация их не применила: '
              'python3 pipeline/publish/ship_decisions.py --write' % (STALE_DECISION_MIN, ', '.join(str(d.get('deal_id')) for d in old[:5])))
    return old


LOST_TAKE_MIN = 120


def lost_takes(state, cards, merged=None, now=None):
    """Сырье, которое владелец признал сделкой («в работу»), а карточки по нему
    нет ни в очереди, ни в базе. 23 ноября 2026 («Юрент»): прогон снял
    карточку такого сырья как «дополнение» к старой и ничего не внес —
    владелец узнал об этом сам через девять часов. Карточку ищем по
    `from_raw.draft_id`, по id из журнала и по цепочке слияний; выкинутое
    владельцем (`discarded_urls`) пропажей не считается."""
    from datetime import datetime, timedelta, timezone
    now = now or datetime.now(timezone.utc)
    merged = merged or {}
    ids = {c.get('id') for c in cards}
    by_raw = {str((c.get('from_raw') or {}).get('draft_id')) for c in cards if c.get('from_raw')}
    discarded = set(state.get('discarded_urls') or {})
    # Выкинутая карточка запоминается адресами СВОИХ источников; если при
    # сборке источник сменили (9 декабря 2026, здание на Покровке: заметку
    # New Retail сняли с сайта, карточку написали по релизу брокера), адреса
    # сырья среди них нет — узнаем выкинутую еще и по id карточки.
    discarded_ids = {v.get('id') for v in (state.get('discarded_urls') or {}).values() if isinstance(v, dict)}
    out = []
    for did, rec in (state.get('take_log') or {}).items():
        try:
            at = datetime.fromisoformat(str(rec.get('at')))
            at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if now - at < timedelta(minutes=LOST_TAKE_MIN):
            continue
        card = rec.get('card')
        if card and card in discarded_ids:
            continue
        seen = set()
        while card in merged and card not in seen:
            seen.add(card)
            card = merged[card]
        if did in by_raw or card in ids or (rec.get('url') and rec['url'] in discarded):
            continue
        if rec.get('resolved'):
            continue
        out.append((did, rec))
    return out


def lost_takes_warning():
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
        import promote
        data = json.load(open(os.path.join(ROOT, 'static', 'data', 'deals_promoted.json'), encoding='utf-8'))
        lost = lost_takes(promote.load_state(), data['deals'] + promote.load_pending()['cards'], data.get('merged'))
    except Exception as e:  # noqa: BLE001 — страховка не должна ронять забор
        print('Проверка «признано сделкой, а карточки нет» не удалась: %s' % e)
        return []
    if lost:
        print('\nВЛАДЕЛЕЦ ПРИЗНАЛ СДЕЛКОЙ, А КАРТОЧКИ НЕТ (%d) — собрать карточку или объяснить владельцу, '
              'куда делась (routines/sweep.md):' % len(lost))
        for did, rec in lost[:8]:
            print('   %s | %s | %s' % (did, str(rec.get('title'))[:90], rec.get('url')))
    return lost


def remind_undecided():
    """Напоминание в личку о том, что сутки ждет решения в консоли
    (pipeline/publish/remind_undecided.py, 12 ноября 2026: молчание больше не
    публикует). Отметки «напомнили» коммитятся вместе с очередью. Сбой
    напоминания забор не роняет."""
    try:
        path = os.path.join(ROOT, 'pipeline', 'publish', 'remind_undecided.py')
        r = subprocess.run([sys.executable, path, '--write'], cwd=ROOT, capture_output=True,
                           text=True, timeout=120)
        tail = (r.stdout or '').strip().splitlines()[-2:]
        print('remind_undecided.py --write → %s' % ' | '.join(tail)[:300])
        if r.returncode:
            print('Напоминание не сработало (код %d): %s' % (r.returncode, (r.stderr or '').strip()[-400:]))
    except Exception as e:  # noqa: BLE001 — напоминание не должно ронять забор
        print('Напоминание не сработало: %s' % e)


def _enable_prepush_hook():
    """Включить git-хук .githooks/pre-push в этой копии (20 ноября 2026): рутины в давно
    запущенных сессиях не проходят session-start.sh, а этот шаг делают перед каждым push."""
    import subprocess
    try:
        subprocess.run(['git', 'config', 'core.hooksPath', '.githooks'], cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                       capture_output=True, timeout=10)
    except Exception:  # noqa: BLE001 — страховка не должна ронять шаг
        pass


def main(argv):
    _enable_prepush_hook()
    write, send = '--write' in argv, '--send' in argv
    g = git('pull', '--rebase', '--autostash', 'origin', 'main')
    if g.returncode and rebasing() and settle_rebase():
        g = g.__class__(g.args, 0, g.stdout, g.stderr)
    if g.returncode:
        raise SystemExit('git pull: %s' % (g.stderr or g.stdout).strip()[-300:])
    workstate_sync(ROOT, 'забор')
    if send:
        # Фаза 2: мусор уже отсеян (raw_screen.py --drop) — показать и записать.
        run('purge_open_lots.py', '--write', must=False)
        run('send_drafts.py', '--write', must=False)
        remind_undecided()
        rc = commit_and_push('Забор новостей: сырье показано, очередь (sweep.py --send)')
        stale_decisions_warning()
        lost_takes_warning()
        return rc
    run('fetch.py')
    run('triage.py')
    run('draft.py')
    run('promote.py', *(['--write'] if write else []))
    # лот без результата, ставший лотом после ворот (чтение сменило тип)
    run('purge_open_lots.py', *(['--write'] if write else []), must=False)
    if write:
        run('signals.py', '--write', must=False)
    if not write:
        run('send_drafts.py', must=False)
        print('Сухой прогон: ворота и показ не записаны. Запись — с ключом --write.')
        return 0
    rc = commit_and_push('Забор новостей: очередь и сырье (sweep.py)')
    print('\nНЕСРЕШЕННОЕ СЫРЬЕ — отсеять мусор (raw_screen.py --drop <id…> --reason "…" --write), затем sweep.py --send:')
    # Список печатается ЦЕЛИКОМ, а не тремя последними строками через run():
    # 30 ноября и 5–7 декабря 2026 рутина видела в выводе одну новость, отсеивала
    # ее, а остальные уходили владельцу в консоль несмотренными.
    listing = subprocess.run([sys.executable, os.path.join(HERE, 'raw_screen.py')], cwd=ROOT,
                             capture_output=True, text=True)
    print((listing.stdout or '').strip() or (listing.stderr or '').strip()[-600:])
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
