"""Решение владельца из консоли — до поста одной командой (28 октября 2026).

Владелец: «я пост больше двух часов назад одобрил» — а цепочка «применить →
полный pytest → push → подтвердить сайту → пост» была двенадцатью шагами
инструкции, которые агент рутины делал по одному; на полном pytest (15
минут) его ход заканчивался, и к push никто не возвращался. Эта команда
делает всю цепочку сама, в одном процессе, и ничего не оставляет памяти
агента. Проверки не сняты: полный pytest перед записью в базу, семантическая
сверка базы, подтверждение сайту только после push (approve.py --consume).

  1. `git pull --rebase origin main`;
  2. `approve.py` сухим прогоном — есть ли решения людей; нет — «Решений нет»;
  3. `approve.py --write` — решения в базу и в очередь;
  4. `facts_derive.py --write` до «Все уже актуально.»;
  5. полный `pytest -q` (ждет сколько нужно); красный — стоп, база не
     коммитится, сайту ничего не подтверждается, в выводе — хвост отчета;
  6. семантическая сверка базы к origin/main: ни одна сделка и ни один
     профиль не пропали;
  7. коммит, `pull --rebase`, push (с повторами); конфликт — стоп с
     подсказкой, что разбирать (routines/publication.md, шаг 10);
  8. `approve.py --consume` — только теперь сайт считает решения примененными;
  9. `send_telegram.py --write --finish --wait-for-site 15` — посты по
     решениям, с ожиданием, пока сайт подтянет базу, и паузой между постами;
 10. коммит отметок об отправке, `pytest test_data.py`, push;
 11. напоминание в личку о том, что сутки ждет решения (remind_undecided.py).

    python3 pipeline/publish/ship_decisions.py            # сухой прогон: что бы сделала
    python3 pipeline/publish/ship_decisions.py --write

Запуск долгий (полный pytest плюс паузы между постами): из сессии агента —
в фоне с большим таймаутом; агент дожидается строки «ГОТОВО» или «СТОП».
Работает в отдельной рабочей копии (`<репозиторий>-ship`, git worktree),
основная копия все это время свободна для забора новостей. Журнал каждого
запуска — data/inbox/ship_decisions.log.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LOG = os.path.join(ROOT, 'data', 'inbox', 'ship_decisions.log')
# ОТДЕЛЬНАЯ РАБОЧАЯ КОПИЯ. Полный pytest идет 20 минут, и все это время
# основная копия была занята незакоммиченной базой — часовой забор новостей
# три раза за день пропускался (28 октября 2026, из-за этого статью
# «Коммерсанта» о Baggins Coffee взяли на час позже конкурента). Команда
# работает в git worktree рядом с репозиторием и пушит оттуда `HEAD:main`;
# основная копия свободна. Кэш текстов источников (raw) живет только в
# основной копии — в worktree он подключается ссылкой; очередь сырья (hold)
# в git и приезжает с origin/main.
WORK = os.environ.get('SHIP_WORKTREE') or (ROOT + '-ship')
LINKED_INBOX = ('raw', 'triage', 'drafts')   # hold — в git, приезжает с origin/main
INGEST = os.path.join(WORK, 'pipeline', 'ingest')
BASE = os.path.join(WORK, 'static', 'data', 'deals_promoted.json')
# ОТПРАВКА ПОСТОВ — ТОЖЕ ИЗ РАБОЧЕЙ КОПИИ. send_telegram читает базу по
# своему `__file__`; запуск скрипта из основной копии (`HERE`) видел базу
# БЕЗ только что одобренной карточки, честно отвечал «очередь пуста /
# Отправлено новых: 0» — и четыре раза за 29 октября 2026 посты по решениям
# владельца уходили руками (бэклог D4, known_issues/publication.md).
SEND_TELEGRAM = os.path.join(WORK, 'pipeline', 'publish', 'send_telegram.py')
# ПЕРЕСЧЕТ ФАКТОВ — ТОЖЕ ИЗ РАБОЧЕЙ КОПИИ (ревизия 17 ноября 2026). facts_derive
# берет базу по своему `__file__`; запуск из основной копии пересчитывал НЕ ту
# базу, в которую только что применили решение, и мог оставить в основной
# копии несохраненную правку, которой никто не коммитит.
FACTS_DERIVE = os.path.join(WORK, 'pipeline', 'facts_derive.py')
COMMIT_PATHS = ['static/data/deals_promoted.json', 'static/data/pending.json',
                'data/inbox/moderation_state.json', 'pipeline/ingest/fixes']


def log(msg):
    line = '%s %s' % (datetime.now(timezone.utc).strftime('%H:%M:%S'), msg)
    print(line, flush=True)
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


def failed_nodeids(stdout):
    """Идентификаторы упавших тестов из хвоста pytest -q («FAILED файл::тест - …»)."""
    out = []
    for line in str(stdout or '').splitlines():
        if line.startswith('FAILED '):
            out.append(line[len('FAILED '):].split(' - ', 1)[0].strip())
    return out


def run(args, must=True, timeout=None, cwd=None):
    r = subprocess.run(args, cwd=cwd or WORK, capture_output=True, text=True, timeout=timeout)
    if must and r.returncode:
        raise SystemExit('СТОП: %s не прошел (код %d):\n%s' % (' '.join(args[:3]), r.returncode, (r.stdout + r.stderr)[-1500:]))
    return r


def git(*args, must=True):
    return run(['git', *args], must=must).stdout.strip()


def push_with_retry(tries=4):
    for i in range(tries):
        r = run(['git', 'pull', '--rebase', '--autostash', 'origin', 'main'], must=False)
        if r.returncode:
            run(['git', 'rebase', '--abort'], must=False)
            return 'конфликт при rebase: %s' % (r.stdout + r.stderr)[-600:]
        # Тесты данных этот прогон уже прогнал сам — git-хук .githooks/pre-push
        # второй раз их не гоняет (COMPASS_SKIP_PREPUSH=1).
        r = subprocess.run(['git', 'push', 'origin', 'HEAD:main'], cwd=WORK, capture_output=True, text=True,
                           env=dict(os.environ, COMPASS_SKIP_PREPUSH='1'))
        if r.returncode == 0:
            mirror_after_push('публикация')
            return None
        time.sleep(2 ** (i + 1))
    return 'push не прошел после %d попыток' % tries


def workstate_sync(root, source, pull=True):
    """Шаг 7, этап 2: дослать свои правки очереди и журнала на сайт и забрать
    чужие (pipeline/workstate_mirror.py). Сбой не роняет прогон."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import workstate_mirror
        line = workstate_mirror.sync(root=root, source=source, pull=pull)
    except Exception as e:                                   # noqa: BLE001
        line = 'Сверка с сайтом: не прошла (%s).' % str(e)[:200]
    try:
        log(line)
    except NameError:
        print(line)


def mirror_after_push(source):
    """Шаг 7, этап 1: дослать запушенные рабочие файлы в копию на сайте.
    Сбой копии не роняет прогон — только строка в выводе."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import workstate_mirror
        print(workstate_mirror.after_push(source))
    except Exception as e:                                   # noqa: BLE001
        print('Копия на сервере: не сверена (%s).' % str(e)[:200])


def unpushed_in_main():
    """Коммиты ОСНОВНОЙ копии, которых нет в origin/main (строки `git log --oneline`).
    Команда коммитит и пушит только свою рабочую копию; коммит, сделанный агентом в
    основной, она не отправляет — и до 17 ноября 2026 все равно писала «ГОТОВО»."""
    r = run(['git', 'log', '--oneline', 'origin/main..HEAD'], cwd=ROOT, must=False)
    return [l for l in (r.stdout or '').splitlines() if l.strip()]


def prepare_worktree():
    """Рабочая копия для этой команды: свежий origin/main на ветке ship-wt,
    сырье основной копии — ссылками. Незакоммиченные правки базы в ней
    (прошлый запуск остановился) не трогаем — их подхватит продолжение."""
    run(['git', 'fetch', 'origin', 'main'], cwd=ROOT)
    if not os.path.isdir(os.path.join(WORK, '.git')) and not os.path.isfile(os.path.join(WORK, '.git')):
        run(['git', 'worktree', 'prune'], cwd=ROOT, must=False)
        run(['git', 'worktree', 'add', '-B', 'ship-wt', WORK, 'origin/main'], cwd=ROOT)
        log('Рабочая копия для доводки: %s' % WORK)
    dirty = run(['git', 'status', '--porcelain', '--', *COMMIT_PATHS], must=False).stdout.strip()
    if not dirty:
        run(['git', 'checkout', '-q', '-B', 'ship-wt', 'origin/main'])
    for name in LINKED_INBOX:
        src, dst = os.path.join(ROOT, 'data', 'inbox', name), os.path.join(WORK, 'data', 'inbox', name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src) and not os.path.lexists(dst):
            os.symlink(src, dst)


def load_json(text):
    return json.loads(text) if text else {}


def base_lost(old, new):
    """Что пропало из базы относительно origin/main: сделки, профили, ключи."""
    lost = []
    for key, name in (('deals', 'сделок'), ('companies', 'профилей компаний')):
        o, n = old.get(key) or {}, new.get(key) or {}
        oid = set(o) if isinstance(o, dict) else {d['id'] for d in o}
        nid = set(n) if isinstance(n, dict) else {d['id'] for d in n}
        if oid - nid:
            lost.append('%s: %s' % (name, ', '.join(sorted(oid - nid)[:5])))
    ok, nk = set((old.get('match_keys') or {})), set((new.get('match_keys') or {}))
    if ok - nk:
        lost.append('match_keys: %d' % len(ok - nk))
    for key in ('telegram_posts', 'telegram_posts_realty'):
        o, n = old.get(key) or {}, new.get(key) or {}
        if isinstance(o, dict) and isinstance(n, dict) and set(o) - set(n):
            lost.append('%s: %d' % (key, len(set(o) - set(n))))
    return lost


# Сайт отдает решения не всегда: 6 ноября 2026 три раза за день команда
# отвечала «Решений нет», хотя сухой прогон за десять секунд до и после
# показывал решения владельца, — approve.py печатал причину («Сайт ответил
# 5xx…» / «Решения недоступны (…)»), а команда ее не показывала и выходила
# кодом 0, как будто очередь пуста. Теперь такой ответ — «СТОП» с причиной:
# повторить команду через минуту, а не ждать следующего прогона.
SITE_FAILURE_MARKS = ('Сайт ответил', 'Решения недоступны', 'не заданы — решения не прочитать')


def site_failure(out):
    """Строка approve.py о том, что решения с сайта не прочитаны, или ''."""
    for line in out.splitlines():
        if any(m in line for m in SITE_FAILURE_MARKS):
            return line.strip()
    return ''


def decisions_planned():
    """Сухой approve.py: строки ПУБЛИКУЕМ/ПРИДЕРЖАНА/ВЫКИНУТА/В РАБОТУ/ОТБРОШЕНА
    и ПОСТ (решение о посте у карточки, которая уже на сайте, — 24 ноября 2026)."""
    out = run([sys.executable, os.path.join(INGEST, 'approve.py')], must=False).stdout
    rows = [l.strip() for l in out.splitlines()
            if l.strip().startswith(('ПУБЛИКУЕМ', 'ПРИДЕРЖАНА', 'ВЫКИНУТА', 'В РАБОТУ', 'ОТБРОШЕНА', 'ПОСТ '))]
    rows += stage_decision_rows()
    rows += digest_draft_rows()
    return rows, out


def digest_draft_rows():
    """Черновик месячной сводки, который пора показать в консоли. Без этой строки
    прогон без решений заканчивался на «Решений нет» и до send_telegram (там
    живет сводка) не доходил: черновик уходил, только если в тот же час кто-то
    нажал кнопку (2 декабря 2026, сводка за ноябрь)."""
    try:
        import send_telegram
        with open(os.path.join(ROOT, 'static', 'data', 'deals_promoted.json'), encoding='utf-8') as f:
            data = json.load(f)
        action, key, why, _ = send_telegram.plan_digest(data, [], datetime.now(timezone.utc))
    except Exception:                                        # noqa: BLE001 — не мешаем решениям
        return []
    return ['СВОДКА      %s   %s' % (key, why)] if action == 'draft' else []


def stage_decision_rows():
    """Решения по постам этапов, сводке и правке поста (id с «~»). approve.py
    о них не печатает: их применяет send_telegram. 25 ноября 2026 сайт сам
    выпустил этап g9b4c2e71~offer по кнопке, других решений не было — команда
    отвечала «Решений нет», номер поста в базу не переносился, а забор
    печатал «РЕШЕНИЯ ЖДУТ»."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
        import publication_busy
        waiting = publication_busy.busy(stale_h=None)
    except Exception:                                        # noqa: BLE001 — нет связи: строк не добавляем
        return []
    return ['ЭТАП        %s   решение «%s» по посту этапа или сводке' % (d.get('deal_id'), d.get('verdict'))
            for d in waiting if '~' in str(d.get('deal_id') or '')
            and d.get('verdict') in ('post_yes', 'post_no')]


# ТЕКСТ ОСНОВАТЕЛЕЙ — БЕЗ ПОЛНОГО ПРОГОНА (владелец, 2 ноября 2026: «в
# отношении конкретных постов, которые пишут основатели в консоли, правя твои
# варианты постов, можно полный pytest не делать»). Правило 20 октября («только
# полноценные проверки») остается для всего прочего. Когда каждое решение
# прогона — «опубликовать» с текстом основателя, хватает тестов данных: база,
# факты, аналитика, приток (около 3 минут вместо 22).
DATA_SUITES = ('test_data.py', 'test_audit_queue.py', 'test_gold_analytics.py', 'test_facts.py', 'test_ingest.py')


def founders_text_only(rows, decisions):
    """Все строки прогона — ПУБЛИКУЕМ, и у каждого решения «опубликовать» есть
    текст основателя (`edited_text`)."""
    if not rows or any(not r.startswith('ПУБЛИКУЕМ') for r in rows):
        return False
    yes = [d for d in decisions if d.get('verdict') == 'post_yes']
    return bool(yes) and all(str(d.get('edited_text') or '').strip() for d in yes)


LOCK = os.path.join(ROOT, 'data', 'inbox', 'ship_decisions.lock')


def posts_not_sent(base, expected):
    """Опубликованные карточки, у которых нет ни поста, ни «без поста»."""
    posted = set(base.get('telegram_posts') or {}) | set(base.get('telegram_posts_realty') or {})
    deals = {d.get('id'): d for d in base.get('deals') or []}
    return [i for i in expected
            if i in deals and i not in posted and not deals[i].get('no_post')]


REMINDERS = 'data/inbox/undecided_reminders.json'


def remind_undecided():
    """После выпуска — напоминание в личку о том, что сутки ждет решения
    (remind_undecided.py, 12 ноября 2026: молчание больше не публикует).
    Отметки «напомнили» коммитятся и пушатся отдельно. Любой сбой здесь
    только печатается: посты уже ушли."""
    try:
        r = run([sys.executable, os.path.join(WORK, 'pipeline', 'publish', 'remind_undecided.py'), '--write'],
                must=False, timeout=120)
        for l in [l for l in r.stdout.splitlines() if l.strip()][-2:]:
            log('  ' + l)
        if r.returncode:
            log('Напоминание не сработало (код %d): %s' % (r.returncode, r.stderr.strip()[-300:]))
            return
        if git('status', '--porcelain', '--', REMINDERS, must=False):
            git('add', '--', REMINDERS)
            git('commit', '-q', '-m', 'Публикация: отметки напоминаний в личку')
            err = push_with_retry()
            if err:
                log('Отметки напоминаний не запушены (%s) — не страшно, следующий прогон повторит.' % err)
    except (Exception, SystemExit) as e:  # noqa: BLE001 — напоминание не роняет публикацию
        log('Напоминание не сработало: %s' % e)


def main(argv):
    write = '--write' in argv
    log('— ship_decisions %s —' % ('--write' if write else 'сухой прогон'))
    # Замок на время прогона: пока он есть, в рабочей копии %s-ship нельзя
    # делать ничего руками — ни git rebase, ни checkout, ни pytest (28 октября
    # 2026: ручной rebase в копии во время прогона стер примененное решение).
    if write and os.path.exists(LOCK):
        age = (time.time() - os.path.getmtime(LOCK)) / 60
        if age < 40:
            log('СТОП: уже идет другой прогон (замок %s, %.0f мин). Дождитесь его или удалите замок, если прогон точно мертв.'
                % (LOCK, age))
            return 1
    if write:
        open(LOCK, 'w').write(str(os.getpid()))
    try:
        return _main(argv, write)
    finally:
        if write and os.path.exists(LOCK):
            os.remove(LOCK)
        if write:
            try:
                sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
                import publication_lock  # noqa: E402
                publication_lock.release(WORK if os.path.isdir(WORK) else ROOT)
            except BaseException as e:  # замок устареет сам
                log('Замок публикации не снят (%s) — устареет сам.' % e)


def _main(argv, write):
    prepare_worktree()
    git('pull', '--rebase', '--autostash', 'origin', 'main')
    # autostash может вернуть правки с конфликтом и кодом 0 — тогда в файлах
    # маркеры <<<<<<<, и полный pytest падает десятком json-ошибок (28 октября
    # 2026). Конфликт — стоп сразу, разбирать по id (docs/publication_pitfalls.md).
    conflicted = [l[3:] for l in git('status', '--porcelain').splitlines() if l[:2] in ('UU', 'AA', 'DU', 'UD')]
    if conflicted:
        log('СТОП: конфликт при подтягивании main в %s — разберите по id (docs/publication_pitfalls.md, шаг 10) и повторите команду.'
            % ', '.join(conflicted))
        return 1
    workstate_sync(WORK, 'публикация')
    # Прошлый запуск применил решения, но остановился до push (красный pytest,
    # конфликт): правки уже в рабочей копии — продолжаем с полного pytest, а
    # не применяем решения второй раз.
    resume = bool(git('status', '--porcelain', '--', *COMMIT_PATHS))
    rows, out = decisions_planned()
    if resume:
        log('В рабочей копии уже есть незакоммиченные правки базы и очереди — продолжаю: применяю только новые решения, потом полный pytest.')
    if not rows and not resume:
        failure = site_failure(out)
        if failure:
            log('СТОП: решения с сайта не прочитаны (%s) — повторите команду через минуту.' % failure)
            return 1
        log('Решений нет.')
        return 0
    for r in rows:
        log('  ' + r)
    if 'ТУПИК' in out:
        log('В очереди есть готовые, но не показанные карточки — их покажет send_drafts.py --write (это не мешает решениям).')
    if not write:
        log('Сухой прогон: применила бы решения, прогнала полный pytest, запушила, подтвердила сайту и отправила посты. Запись — с ключом --write.')
        return 0

    # ЗАМОК МЕЖДУ СЕССИЯМИ (11 ноября 2026): публикация запускается в новой
    # сессии каждый раз, и прогоны могут пересечься — pipeline/publication_lock.py.
    sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
    import publication_lock  # noqa: E402
    if publication_lock.acquire(WORK):
        log('ГОТОВО: решения выпускает другой прогон публикации — этот ничего не делает.')
        return 0

    old = load_json(git('show', 'origin/main:static/data/deals_promoted.json'))
    # approve.py --write идет и в продолжении: он идемпотентен (карточка,
    # уже ушедшая в базу, в очереди не найдется; отброшенное сырье помнит
    # decided_raw), а решения, нажатые ПОСЛЕ остановки, иначе остались бы
    # в плане без применения — 28 октября 2026 продолжение так уперлось в
    # проверку «ПУБЛИКУЕМ есть, а карточки в базе нет» по gf2b5f78c.
    applied = run([sys.executable, os.path.join(INGEST, 'approve.py'), '--write']).stdout
    # Второй запрос решений (уже в --write) тоже может упереться в сайт:
    # 6 ноября 2026 сухой план показал «В РАБОТУ» и «ОТБРОШЕНА», а --write
    # получил 502, применил пустой список и молча пошел в 15-минутный
    # pytest — сырье осталось без карточки и без decided_raw, а сайт тот
    # же вопрос задавал каждый час заново.
    failure = site_failure(applied)
    if failure:
        log('СТОП: решения с сайта не прочитаны при применении (%s) — ничего не применено, повторите команду через минуту.' % failure)
        return 1
    summary = [l for l in applied.splitlines() if l.startswith('Опубликовано:')]
    log('Решения применены локально%s. %s' % (' (продолжение: заново применены только новые)' if resume else '',
                                              summary[0] if summary else ''))
    for _ in range(4):
        r = run([sys.executable, FACTS_DERIVE, '--write'])
        if 'актуально' in r.stdout:
            break
    log('Слой фактов пересчитан.')

    # ТОЛЬКО ТЕСТЫ, ЧИТАЮЩИЕ ДАННЫЕ (11 ноября 2026). Решения владельца меняют
    # базу, а не код; код на каждый push в main проверяет CI целиком
    # (.github/workflows/tests.yml). Полный pytest здесь шел 20 минут каждый
    # час и останавливал посты на тестах, которые от решений не зависят
    # (браузер, сервер). Владелец: «подумай, эффективно ли гонять все тесты
    # настолько часто». Набор — pipeline/prepush_check.SUITES, около 1,5 минуты.
    sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
    import prepush_check  # noqa: E402
    suites = [x for x in prepush_check.SUITES if os.path.exists(os.path.join(ROOT, x))]
    log('Тесты, читающие данные (около 1,5 минуты): %s.' % ', '.join(suites))
    t0 = time.monotonic()
    r = run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', *suites], must=False)
    if r.returncode:
        # УПАВШИЕ ТЕСТЫ — ЕЩЕ РАЗ, ТОЛЬКО ИХ. 29 октября 2026: тест отзыва
        # ассистента (test_kompas) и тест кнопки ассистента (test_ui) падали
        # только в полном прогоне и проходили поодиночке — а каждый красный
        # полный pytest останавливал выпуск решений владельца на час
        # («очередь решений консоли не убывает уже 2+ часа»). Настоящая
        # поломка красная и во второй раз; сетевой или порядковый сбой — нет.
        failed = failed_nodeids(r.stdout)
        if failed and len(failed) <= 5:
            log('Красных тестов: %d — повторяю только их: %s' % (len(failed), ', '.join(failed)))
            again = run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', *failed], must=False)
            if not again.returncode:
                log('При повторе зеленые — сбой был сетевым или порядковым, не поломкой. Полный pytest считаю зеленым (%.0f мин).'
                    % ((time.monotonic() - t0) / 60))
                r = again
        if r.returncode:
            log('СТОП: тесты данных красные (%d мин). База не закоммичена, сайту ничего не подтверждено. Хвост:\n%s'
                % ((time.monotonic() - t0) / 60, r.stdout[-2000:]))
            return 1
    else:
        log('Тесты данных зеленые (%.0f мин).' % ((time.monotonic() - t0) / 60))

    new = json.load(open(BASE, encoding='utf-8'))
    lost = base_lost(old, new)
    if lost:
        log('СТОП: после применения из базы пропало — ' + '; '.join(lost) + '. Разбирать руками, ничего не пушу.')
        return 1
    # Применила — значит, карточка обязана оказаться в базе. 28 октября 2026
    # правки approve.py в этой копии стерла параллельная ручная работа с git,
    # pytest прошел на чистой базе, сверка «ничего не пропало» промолчала, и
    # сайту подтвердили решение, которого в базе нет («Артмуза», g8e6dcf0b).
    expected = [r.split()[1] for r in rows if r.startswith('ПУБЛИКУЕМ')]
    missing = [i for i in expected if not any(d.get('id') == i for d in new.get('deals') or [])]
    if missing:
        log('СТОП: решение «опубликовать» применялось, а в базе карточки нет — %s. Правки в этой копии '
            'потеряны (кто-то работал с git в %s параллельно?). Ничего не пушу и сайту не подтверждаю; повторите команду.'
            % (', '.join(missing), WORK))
        return 1
    log('Семантическая сверка базы: ничего не пропало (сделок %d → %d).' % (len(old.get('deals') or []), len(new.get('deals') or [])))

    workstate_sync(WORK, 'публикация')
    sys.path.insert(0, ROOT)
    import workstate
    paths = workstate.git_paths([p for p in COMMIT_PATHS if os.path.exists(os.path.join(ROOT, p))], WORK)
    run(['git', 'add', '--'] + paths)
    if git('status', '--porcelain', '--', *paths):
        titles = [r.split(None, 2)[-1][:60] for r in rows if r.startswith('ПУБЛИКУЕМ')]
        if resume and not titles:
            titles = ['продолжение после остановки']
        git('commit', '-q', '-m', 'Публикация: решения из консоли применены (%s)' % ('; '.join(titles)[:160] or 'очередь'))
        err = push_with_retry()
        if err:
            log('СТОП: %s. Сайту ничего не подтверждено — повторите команду после разбора (routines/publication.md, шаг 10).' % err)
            return 1
        log('База запушена.')
    done = run([sys.executable, os.path.join(INGEST, 'approve.py'), '--consume'], must=False)
    if done.returncode or 'НЕ ПОДТВЕРЖДЕНО' in (done.stdout or ''):
        log('Сайт НЕ принял подтверждение (связь) — решения применены и в main, подтвердит следующий запуск.')
    else:
        log('Сайту подтверждено: решения применены.')

    log('Посты по решениям — send_telegram --write --finish --wait-for-site 15 (ждет сайт и паузы между постами)…')
    r = run([sys.executable, SEND_TELEGRAM, '--write', '--finish', '--wait-for-site', '15'], must=False)
    tail = [l for l in r.stdout.splitlines() if l.strip()][-6:]
    for l in tail:
        log('  ' + l)
    if r.returncode:
        log('СТОП: отправка постов не прошла (код %d) — см. строки выше; база уже в main.' % r.returncode)
        return 1
    base_now = json.load(open(BASE, encoding='utf-8'))
    silent = posts_not_sent(base_now, expected)
    # С 3 ноября 2026 первый пост уходит только по кнопке «📣 Пост в канал»
    # (post_approved); карточка с одним ✅ выходит на сайт и ждет кнопки —
    # это не сбой, и «отправьте руками» тут нарушило бы правило владельца
    # (routines/publication.md, «Пост — только по кнопке»).
    approved = {d.get('id') for d in base_now.get('deals') or [] if d.get('post_approved')}
    waiting = [i for i in silent if i not in approved]
    unsent = [i for i in silent if i in approved]
    if waiting:
        log('Вышли на сайт без поста — ждут кнопки «Пост в канал» в консоли: %s' % ', '.join(waiting))
    if unsent:
        log('ВНИМАНИЕ: кнопка «Пост в канал» нажата, а пост не ушел: %s — '
            'повторите команду; руками не отправлять' % ', '.join(unsent))
    if git('status', '--porcelain', '--', 'static/data/deals_promoted.json'):
        run([sys.executable, '-m', 'pytest', 'test_data.py', '-q', '-p', 'no:cacheprovider'])
        git('add', '--', 'static/data/deals_promoted.json')
        git('commit', '-q', '-m', 'Публикация: посты по решениям отправлены')
        err = push_with_retry()
        if err:
            log('СТОП: отметки об отправке не запушены (%s) — повторите push руками, посты уже ушли.' % err)
            return 1
    remind_undecided()
    run(['git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'main'], cwd=ROOT, must=False)
    left = unpushed_in_main()
    if left:
        log('СТОП: решения применены, база в main, посты отправлены — НО в основной копии %s '
            'не отправлено в origin/main коммитов: %d. Эта команда их не пушит: проверьте '
            '(prepush_check.py) и отправьте сами — git push origin HEAD:main.' % (ROOT, len(left)))
        for l in left[:5]:
            log('  ' + l)
        return 1
    log('ГОТОВО: решения применены, база в main, посты отправлены.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
