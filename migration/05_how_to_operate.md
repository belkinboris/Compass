# Как работать с репозиторием: команды и порядок

Состояние на 14 декабря 2026 года. Все команды — из корня репозитория.
Источники: CLAUDE.md, `routines/README.md`, `docs/release.md`,
`docs/card_editing.md`, `docs/card_editing_scripts.md`,
`docs/publication_pitfalls.md`, докстроки скриптов. Ключи и токены здесь не
приводятся — только имена переменных.

## 1. Первое правило: в контейнерах рутин лежат боевые ключи

Контейнер агента несет настоящие `TELEGRAM_BOT_TOKEN`, `API_FNS_KEY`,
`MODERATION_TOKEN` и другие. Любой скрипт или локальный сервер, запущенный без
предосторожностей, может написать настоящим людям в Telegram и потратить
платную квоту API (оба случая уже происходили). Поэтому:

- Никогда не отправлять «пробное» сообщение с выдуманным текстом — его увидят люди.
- Скрипты рутин без ключа `--write` делают сухой прогон; сначала всегда сухой.

## 2. Локальный сервер — только так

```bash
DATA_REFRESH_ENABLED=0 TELEGRAM_BOT_TOKEN= API_FNS_KEY= uvicorn main:app
# адрес: http://127.0.0.1:8000
```

Три переменные обязательны: выключают подтягивание данных из GitHub, Telegram
и ФНС. Для приемочного сценария (`pipeline/acceptance_check.py`) и для проверки
экранов глазами — четвертая:

```bash
ACCESS_GATE=0 DATA_REFRESH_ENABLED=0 TELEGRAM_BOT_TOKEN= API_FNS_KEY= uvicorn main:app
```

(`ACCESS_GATE=0` — не про безопасность: иначе браузер может увидеть дверь
«Войти / Запросить доступ» вместо витрины.) `pytest` делает это сам через
`conftest.py`, ручной запуск сервера — нет.

Проверка боевого сайта: `curl -s https://projectcompass.ru/health` — статус,
отпечатки сборки (`main.py`, `static/index.html`, `app/`), состояние модели
ассистента (`llm`) и базы (`db`).

## 3. Тесты

```bash
python3 -m pytest -q                    # все, около 15 минут (интерфейс — самое долгое)
python3 -m pytest test_data.py -q       # только инварианты базы, секунды
python3 -m pytest -q -m "not slow"      # без долгих проверок ассистента
python3 pipeline/prepush_check.py       # тесты, читающие данные, около 2 минут; 0 — можно пушить
```

- Браузер для `test_ui.py` и Playwright предустановлен в
  `/opt/pw-browsers/chromium`; `playwright install` на этой машине не запускать
  (в CI ставится явно).
- **Полный pytest — в тишине**: не запускать второй параллельно и не править
  файлы данных, пока он идет. Фоновый запуск — только средством самого
  инструмента, не голым `&` в shell (так однажды затерли `pending.json`).
- Упало во время параллельной работы — сначала перезапуск в тишине. Красное до
  ваших правок — проверить на чистом `HEAD`, прежде чем считать поломку своей.
- Тест опирается на реальное время — подменять «сейчас».
- Новое правило сначала прогнать по всей базе, потом закреплять тестом; после
  написания теста вернуть баг и убедиться, что тест падает и называет карточку.

Проверка экрана (CLAUDE.md, «Обязательная проверка перед коммитом»):

```python
br = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
# 360, 390 и 1280 px: страницы открываются, в консоли нет ошибок (console и pageerror),
# нет горизонтального переполнения:
await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")  # должно быть 0
```

## 4. Порядок коммита и push

1. Перед первым коммитом сессии: `git pull --rebase origin main`.
2. Перед push: `python3 pipeline/publication_busy.py --wait 40` (пока публикация
   не выпустила решения владельца, ждать до 40 минут).
3. Еще раз `git pull --rebase origin main` (за время pytest рутина могла пройти).
   Подтянулись чужие правки данных — `python3 pipeline/facts_derive.py --write` и
   тесты заново.
4. Правили базу — `python3 pipeline/prepush_check.py`. Хук `.githooks/pre-push`
   запускает его сам (включается `.claude/hooks/session-start.sh`); `--no-verify`
   нельзя. В проверке: цитаты к правкам фактов (`fact_edit_guard.py`), массовая
   правка без одобренной пробы (`mass_edit_guard.py`, переменная `MASS_OK`) и
   тесты данных.
5. Коммит по-русски; `git push origin HEAD:main` (не `git push origin main` —
   под именем `main` в рабочей копии может лежать отставшая ветка). Отклонен —
   один повтор `pull --rebase`.
6. Тронули код — выкладка (раздел 5).

Запрещено: ветки (кроме случая «ломающая смена схемы», живет часы),
pull request без просьбы, `push --force`, переписывание истории, массовое
удаление данных.

## 5. Выкладка кода

```bash
python3 pipeline/release.py            # показывает, что выложится
python3 pipeline/release.py --write    # сливает код из main в release и пушит
curl -s https://projectcompass.ru/health   # через несколько минут: отпечатки должны совпасть
python3 pipeline/check_deploy.py       # сверка отпечатков локально и на сайте
```

- Код — `static/index.html`, `main.py`, `app/*.py`, `pipeline/*.py` и другие
  модули; данные `release.py` не выкладывает (сайт тянет их сам из `main` раз в
  5 минут).
- Без нескольких пушей в `release` подряд: лишняя пересборка — это 502.
- В свежей сессии с неполной историей `release.py` сам дотягивает историю
  (`git fetch --unshallow`), иначе «refusing to merge unrelated histories».
- Сайт лег — сначала журнал приложения из панели хостинга (присылает владелец),
  потом гипотезы.

## 6. Как править данные

### 6.1. Общие правила

- **Базу правит только скрипт.** Без ключа — сухой прогон, запись — по `--write`,
  перед записью `assert` на старое значение поля. Ручная правка JSON
  запрещена (ее затрет следующий прогон, и она не проходит проверку цитат).
- **Перечитать файл прямо перед записью.** Скрипт, который держит в памяти старый
  снимок `deals_promoted.json` и пишет его целиком, молча стирает чужой пуш, а
  git видит чистый fast-forward.
- **Факт меняется только с цитатой источника**: запись таблицы FIXES с цитатой
  или строка `fact_log` (`fact_edit_guard.log(card, поле, значение, цитата,
  адрес, кто)`).
- **Больше 10 опубликованных карточек за раз** — сначала проба на 10, вопрос
  владельцу, его ответ в `pipeline/mass_edit_approvals.json`, затем запись с
  `MASS_OK=<ключ>`. Делить на части по 10 ради обхода — запрещено.
- **После любой правки карточек:** `python3 pipeline/facts_derive.py --write`
  (повторять, пока скрипт не скажет, что все уже актуально), проверки текста
  `python3 pipeline/text_rules.py --changed`, тесты.
- **Сняли неверное значение** — допишите его в `retracted.<поле>` карточки, иначе
  `enrich.py` вернет его из той же статьи.
- **Карточка уходит (слита, выкинута)** — ее записи FIXES уходят тем же коммитом:
  `python3 pipeline/remove_fixes_for_id.py <id> --write`.

### 6.2. Таблица правок FIXES и `review.py`

Партии лежат в `pipeline/ingest/fixes/*.py` (живые) и
`pipeline/ingest/fixes_archive/<ГГГГ-ММ>.json` (примененные и свернутые).
Запись:

```python
FIXES = [
    {'id': 'g984757b2', 'field': 'eco.rationale',
     'old': '<текущее значение поля>', 'new': '<новое значение>',
     'quote': '<дословная цитата из текста статьи на диске>',
     'why': '<почему>'},
]
```

```bash
python3 pipeline/ingest/review.py                      # сухой прогон всех партий
python3 pipeline/ingest/review.py --write              # записать
python3 pipeline/ingest/review.py <id> --mark-read --write   # отметка «прочитано»
python3 pipeline/ingest/review.py --milestone <id> <вид> "<заголовок новости>" --write
```

- `review.py` принимает правку, только если новое значение выводимо из одной
  дословной цитаты текста статьи на диске (`data/inbox/raw`, `data/inbox/triage`).
  Текста нет — сначала скачать: `python3 pipeline/ingest/fetch_article_texts.py
  <адрес или id> --write` или `save_source.py --url … --title … --file …`.
- **Одна запись на пару «карточка + поле» во всех файлах.** Перед правкой поля —
  `grep -rl "<id>" pipeline/ingest/fixes/*.py pipeline/ingest/fixes_archive/*.json`;
  нашлась запись на это поле — новое значение вносится в нее, вторая не
  заводится (иначе `test_no_duplicate_fix_for_one_field`).
- Правка поля мимо таблицы (разовым скриптом) синхронизирует запись FIXES тем же
  коммитом: обновляет ее `new` или кладет отпечаток в `proofread_absorbed`.
- Заголовок — исключение: пишется своей фразой, сверяются только имена в нем.
- Год даты `review.py` не переносит — только разовым скриптом с доказательством.

### 6.3. Проза — по фактам

```bash
python3 pipeline/ingest/write_card.py --facts evidence.json            # список фактов для пишущего
python3 pipeline/ingest/write_card.py --check <id> evidence.json written.json
python3 pipeline/ingest/write_card.py --check <id> evidence.json written.json --write
python3 pipeline/proofread.py --queue      # языковая вычитка тронутого; затем --check, --write
```

`evidence.json` — список `{"field","fact","quote","source","url"}`, у прямой речи
еще `"speech"`. Пишущий видит только факты, без статьи и прежнего текста.

### 6.4. Разовый скрипт (когда `review.py` не подходит)

Шаблон (`docs/card_editing.md`, `docs/card_editing_scripts.md`):

```python
"""Что чиним, почему сломано, источник (адрес, цитата), как запускать.
Запуск: python3 pipeline/fix_<id>_<что>_<дата>.py [--write]"""
import json, sys
PATH = 'static/data/deals_promoted.json'
WRITE = '--write' in sys.argv
base = json.load(open(PATH, encoding='utf-8'))          # читать прямо перед записью
card = next(d for d in base['deals'] if d['id'] == 'g…')
assert card['sum'] == 'Не раскрыта', card['sum']          # старое значение
card['sum'] = card['eco']['sum'] = '2,5 млрд ₽'
# fact_edit_guard.log(card, 'sum', '2,5 млрд ₽', '<цитата>', '<адрес>', '<кто>')
if WRITE:
    json.dump(base, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('записано' if WRITE else 'сухой прогон')
```

Формат записи (`indent`, порядок ключей) смотреть в существующих скриптах
`pipeline/archive/2026-12/` и повторять: иначе diff в git раздуется.
Одноразовые скрипты не удаляются, через месяц переезжают в
`pipeline/archive/<месяц>/`.

## 7. Семантический diff (обязателен после любой правки данных и каждого rebase)

Построчный diff по файлу в 19 МБ бесполезен. Сравнивать по смыслу:

```python
import json, subprocess
old = json.loads(subprocess.run(['git', 'show', 'origin/main:static/data/deals_promoted.json'],
                                capture_output=True, text=True).stdout)
new = json.load(open('static/data/deals_promoted.json', encoding='utf-8'))
od = {d['id']: d for d in old['deals']}; nd = {d['id']: d for d in new['deals']}
print('пропали сделки:', set(od) - set(nd)); print('новые сделки:', set(nd) - set(od))
print('профили:', len(old['companies']), '->', len(new['companies']))
print('match_keys:', len(old['match_keys']), '->', len(new['match_keys']))
for i in sorted(set(od) & set(nd)):
    for k in sorted(set(od[i]) | set(nd[i])):
        if od[i].get(k) != nd[i].get(k):
            print(i, k)          # изменились только те поля, которые собирались менять?
```

Чистый rebase без конфликтов НЕ доказывает, что ваши правки уцелели (порядок
массива `deals` нестабилен): diff к `origin/main` — после каждого rebase.

## 8. Конфликты при `git pull --rebase` в JSON

**Сначала:** `git status` — идет rebase или merge. **При rebase стадии
перевернуты:** `:2` («ours») — это свежий `origin/main`, `:3` («theirs») — ваш
накатываемый коммит. `git checkout --theirs` при rebase берет ВАШУ версию, а не
чужую.

- **`deals_promoted.json`.** Не сводить по маркерам. Основа — свежая версия
  (`git show :2:static/data/deals_promoted.json`); свои карточки переносить по
  `id` (есть — заменить запись, нет — дописать в конец, порядок массивов
  сохранить), свои ключи `telegram_posts` / `telegram_posts_realty` перенести
  отдельно. Проще и надежнее: `git rebase --abort`,
  `git checkout origin/main -- static/data/deals_promoted.json`, повторить свои
  идемпотентные скрипты (`review.py --write`, `fix_*.py`), семантический diff.
- **`pending.json` и `moderation_state.json`.** Взять версию `origin/main` и
  повторить свое действие программно по `id`; записать тем же форматом
  (`indent=1`). Слияние «объединить карточки с обеих сторон по id» опасно: оно
  возвращает карточку, которую только что выкинули.
- **`PRODUCT_ROADMAP.md` после сдвига журнала в архив** — взять версию
  `origin/main` целиком; при обычном конфликте журнала — оставить обе записи.
- **Таблица FIXES** — обе партии, но на одно поле одной карточки не должно
  остаться двух записей.
- **Файлы `data/inbox/hold/*.json`** (регенерируемые снимки) — версия `origin/main`.
- Пока идет pytest, `pending.json` не трогать (ни `stash`, ни `checkout`).
  Увидели в нем тестовую карточку `gtest-preview` — вернуть файл к HEAD.

## 9. Частые команды рутин (для справки)

| что | команда |
|---|---|
| забор и ворота одной командой | `python3 pipeline/ingest/sweep.py --write`, затем `--send` |
| отсев сырья | `python3 pipeline/ingest/raw_screen.py` / `--drop <id> --reason "…" --write` / `--enrich <draft>=<id> --added --quote "…" --write` |
| очередь приемки | `python3 pipeline/ingest/accept_card.py --queue`, `--check <ответ>`, `--apply <ответ> --write` |
| второе чтение | `python3 pipeline/ingest/second_reading.py --queue`, `--apply <ответ> --write` |
| показать готовую карточку | `python3 pipeline/ingest/ship_card.py <id> --write` |
| показать все готовое | `python3 pipeline/ingest/send_drafts.py --write`; заново: `--resend <id> --write` |
| снять карточку из очереди | `python3 pipeline/ingest/drop_pending.py <id> --reason "…" --write` |
| решения владельца до поста | `python3 pipeline/publish/ship_decisions.py --write` (в фоне, ждать «ГОТОВО»/«СТОП») |
| посты | `python3 pipeline/publish/send_telegram.py` (сухой) / `--write --finish` |
| предложить правку вышедшего поста | `python3 pipeline/publish/propose_post_edit.py <id> --write` |
| вопрос владельцу | запись в `pipeline/open_questions.json`, `python3 pipeline/send_open_questions.py` |
| стороны против ЕГРЮЛ | `python3 pipeline/party_registry_audit.py --ids <id …>`; правовая форма и история участников — `python3 pipeline/party_legal_names.py <id>` |
| проверка карточки «как в вычитке» | `python3 pipeline/reread_queue.py --ids <id …> --auto` |
| поиск по базе знаний о багах | `python3 pipeline/docs_budget.py --find "<слова симптома>"` |
| открытые задачи блока | `python3 pipeline/roadmap_block.py G` (или A, D, E…), `--list` |
| запись в журнал | `python3 pipeline/journal_add.py --file <запись> --write` (последняя строка — «Знание: …») |
| отложенное обещание | `python3 pipeline/roadmap_block.py --add <блок> "<что и зачем>"` |
| отчет в консоль | `python3 pipeline/ops_status.py <рутина> …` |
| самопроверка сессии | `python3 pipeline/session_selftest.py` |

## 10. Куда записывать новое знание

- Правило владельца о тексте — сначала в реестр `pipeline/rules_registry.py`
  (правило — проверка — тест), потом в документ темы; без проверки и теста оно
  «не проверяется» (держит `test_docs.py`).
- Правило для всех прогонов — CLAUDE.md (жесткий потолок размера).
- Правило одной рутины — `routines/<рутина>.md`.
- Устройство подсистемы и решение владельца по теме — `docs/<тема>.md`.
- Баг — `known_issues/<тема>.md` сразу при первом обнаружении: симптом, причина
  одной фразой, чем исправлено.
- Вопрос владельцу — в консоль, не в документы.
- Обещание «сделаю потом» — в бэклог (`roadmap_block.py --add`).
- Документ разросся — делить по темам, а не вычищать; `test_docs.py` следит за
  потолками и ссылками.
