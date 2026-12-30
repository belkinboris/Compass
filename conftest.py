# -*- coding: utf-8 -*-
"""Своя БД для тестов аккаунтов.

`main.py` и `db/session.py` читают `DATABASE_URL` один раз, при первом
импорте, — поэтому переменная должна быть выставлена ДО того, как pytest
соберет первый тестовый модуль. conftest.py гарантированно загружается раньше
любого test_*.py, независимо от порядка сбора. Без этого прогон тестов писал
бы в рабочий `kompas.db` и результат зависел бы от того, какой тестовый файл
импортировал `main` первым.
"""
import os

# Git-хук в рабочей копии (git worktree) передает детям GIT_DIR: тесты, которые
# создают себе пробный репозиторий, работали бы в НАСТОЯЩЕМ. 30 декабря 2026
# так ушли в main десять пробных коммитов, и он остался без файлов.
for _k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
           "GIT_OBJECT_DIRECTORY", "GIT_PREFIX"):
    os.environ.pop(_k, None)

if "DATABASE_URL" not in os.environ:
    # Тестовая база общая на все наборы и раньше переживала прогоны: запись,
    # выученная одним тестом (номер группы-консоли из вебхука), ломала
    # одиночный прогон другого (test_kompas, 16 октября 2026). Каждый
    # запуск pytest начинает с чистой базы.
    for _f in ("test_accounts.db", "test_accounts.db-journal"):
        if os.path.exists(_f):
            os.remove(_f)
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_accounts.db")
os.environ.setdefault("COOKIE_SECURE", "false")  # TestClient ходит по http
# Вход по заявке (ACCESS_GATE, main.py) по умолчанию ВКЛЮЧЕН — для тестов
# выключаем, иначе каждый экран и каждая регистрация оказались бы за дверью.
# Тесты самого гейта включают его явно: monkeypatch.setattr(main, "ACCESS_GATE",
# True) или отдельный сервер с ACCESS_GATE=1 (test_ui.py).
os.environ.setdefault("ACCESS_GATE", "0")
# Ключ API-ФНС в контейнере сессии — боевой: сервер тестов на старте запускал
# бы платную докачку реестра в тестовую SQLite и полминуты отвечал с задержкой
# (6 сентября 2026: таймауты Playwright и приемочного скрипта нашлись по логу
# сервера). Тестам ключ не нужен вовсе — гасим, а не setdefault.
os.environ["API_FNS_KEY"] = ""
os.environ.setdefault("FNS_DAILY_RESYNC", "0")
os.environ.setdefault("DATA_REFRESH_ENABLED", "0")
# Тот же класс, что и API_FNS_KEY выше: секреты консоли/бота в контейнере
# сессии — боевые. `send_telegram.channel_address()` и `approve.
# fetch_decisions()` делают живой сетевой запрос к projectcompass.ru всякий
# раз, когда `MODERATION_TOKEN`/`TELEGRAM_WEBHOOK_SECRET` заданы, — НЕЗАВИСИМО
# от того, есть ли `TELEGRAM_BOT_TOKEN` (найдено 6 сентября 2026: тест
# `test_main_without_token_never_touches_network_or_writes` завис на несколько
# минут в SSL-хендшейке через прокси, потому что unset был только у
# TELEGRAM_BOT_TOKEN/TELEGRAM_CHANNEL_ID). Тестам, которым нужен путь «с
# токеном», ставят его сами через monkeypatch.setenv — он подменяет это
# значение только на время теста.
# Страховка «пост не уходит раньше карточки» (send_telegram.
# deals_missing_on_site, 11 сентября 2026) спрашивает боевой сайт, какие
# карточки он уже отдает. В тестах карточки выдуманные — на сайте их нет по
# определению, и без выключателя страховка отсекала бы каждый тестовый пост.
# Тест самой страховки включает ее обратно через monkeypatch.setenv.
os.environ["PUBLISH_WAIT_FOR_SITE"] = "0"
# Замок отправки постов (send_telegram.take_send_lock) один на машину — так и
# задумано для боевых прогонов из разных копий репозитория. Но два pytest в
# соседних рабочих копиях (1 ноября 2026: агенты в .claude/worktrees)
# держали друг друга: тест «отправки» падал с «Другой прогон публикации уже
# отправляет посты». Тестам — свой замок на процесс.
os.environ["COMPASS_SEND_LOCK"] = os.path.join(
    __import__("tempfile").gettempdir(), "compass-send-telegram-test-%d.lock" % os.getpid())
os.environ["TELEGRAM_BOT_TOKEN"] = ""
os.environ["TELEGRAM_CHANNEL_ID"] = ""
os.environ["TELEGRAM_WEBHOOK_SECRET"] = ""
os.environ["MODERATION_TOKEN"] = ""

# Шаг 7, этап 3: очередь карточек и журнал модерации git может не хранить —
# главные они на сайте. В чистой копии (проверка на GitHub, новый контейнер)
# файлов нет, а тесты данных их читают: берется запасная копия data/workstate/.
# Она снимается раз в три часа и отстает от таблицы правок: метка
# COMPASS_QUEUE_FROM_SNAPSHOT велит тестам таблицы сверять только карточки базы.
def _workstate_from_snapshot():
    import shutil
    here = os.path.dirname(os.path.abspath(__file__))
    for live, snap in (("static/data/pending.json", "data/workstate/pending.json"),
                       ("data/inbox/moderation_state.json", "data/workstate/moderation_state.json")):
        live, snap = os.path.join(here, live), os.path.join(here, snap)
        if not os.path.exists(live) and os.path.exists(snap):
            os.makedirs(os.path.dirname(live), exist_ok=True)
            shutil.copyfile(snap, live)
            os.environ["COMPASS_QUEUE_FROM_SNAPSHOT"] = "1"



_workstate_from_snapshot()
# На GitHub pytest запускается дважды подряд: во втором запуске копия уже лежит на месте.
if os.environ.get("GITHUB_ACTIONS") == "true":
    os.environ["COMPASS_QUEUE_FROM_SNAPSHOT"] = "1"
