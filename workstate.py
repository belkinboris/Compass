# -*- coding: utf-8 -*-
"""Рабочие файлы модерации как набор записей — общий для сервера и рутин.

Шаг 7 переезда (migration/06_open_work.md, «План шага 7»; бэклог D16):
`static/data/pending.json` (очередь карточек к консоли) и
`data/inbox/moderation_state.json` (что показано, решено, отброшено) живут в
git, и каждая рутина правит их коммитом. На этапе 1 у них появляется копия в
базе сайта: рутина после пуша досылает изменившиеся записи
(`pipeline/workstate_mirror.py`), сервер раз в час сверяет копию со своим
снимком main. Файлы остаются главными; копия ничего не решает.

Почему записи, а не файл целиком: `moderation_state.json` — 2 МБ, а за прогон
меняется десяток строк. Файл режется по верхнему уровню:

- словарь → по записи на каждый ключ: путь `["auto_drop_reasons", "<id>"]`;
- список словарей с уникальным `id` (карточки pending) → по записи на элемент
  и порядок id в записи-маркере;
- остальное (строки, короткие списки) → одна запись на ключ целиком.

Путь записи — JSON-массив (в ключах бывают адреса со слешами), в таблице он
адресуется хешем `kid`, чтобы длинный адрес не упирался в длину ключа.
Порядок ключей внутри словаря не хранится: сравнение смысловое.
"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

STORES = {
    'pending': 'static/data/pending.json',
    'moderation': 'data/inbox/moderation_state.json',
}

# Запасная копия в git (шаг 7, этап 3, часть 2): когда рабочие файлы выведены
# из git, сюда раз в несколько часов кладет снимок с сайта один скрипт
# (`workstate_mirror.py --snapshot`, зовет забор). Нужна, если сайт недоступен
# в новом контейнере, и тестам/CI, у которых живого файла нет.
SNAPSHOTS = {
    'pending': 'data/workstate/pending.json',
    'moderation': 'data/workstate/moderation_state.json',
}

_MARK = '__workstate'


def canon(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def kid(path: list) -> str:
    return hashlib.sha1(canon(path).encode('utf-8')).hexdigest()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _by_id(value):
    if not isinstance(value, list) or not value:
        return None
    if not all(isinstance(x, dict) and isinstance(x.get('id'), str) for x in value):
        return None
    ids = [x['id'] for x in value]
    return ids if len(set(ids)) == len(ids) else None


def split(data: dict) -> dict:
    """{kid: (path, value_json)} — файл как набор записей."""
    if not isinstance(data, dict):
        raise ValueError('рабочий файл должен быть словарем верхнего уровня')
    rows = {}

    def put(path, value):
        rows[kid(path)] = (path, canon(value))

    for key, value in data.items():
        ids = _by_id(value)
        if isinstance(value, dict):
            put([key], {_MARK: 'dict'})
            for sub, item in value.items():
                put([key, sub], item)
        elif ids is not None:
            put([key], {_MARK: 'list', 'ids': ids})
            for item in value:
                put([key, item['id']], item)
        else:
            put([key], value)
    return rows


def join(rows) -> dict:
    """Обратно в файл. `rows` — итерируемое из (path, value_json)."""
    top, subs = {}, {}
    for path, text in rows:
        value = json.loads(text)
        if len(path) == 1:
            top[path[0]] = value
        else:
            subs.setdefault(path[0], {})[path[1]] = value
    out = {}
    for key, value in top.items():
        mark = value.get(_MARK) if isinstance(value, dict) else None
        if mark == 'dict':
            out[key] = subs.get(key, {})
        elif mark == 'list':
            items = subs.get(key, {})
            out[key] = [items[i] for i in value.get('ids') or [] if i in items]
        else:
            out[key] = value
    return out


def digest(rows: dict) -> dict:
    """{kid: sha} — по нему сравнивают копии, не пересылая значения."""
    return {k: sha(text) for k, (_path, text) in rows.items()}


def read_file(store: str, root: str = ROOT) -> dict:
    with open(os.path.join(root, STORES[store]), encoding='utf-8') as f:
        return json.load(f)


def diff(local: dict, remote: dict) -> tuple:
    """(changed, missing_locally): kid-ы, которые надо дослать, и лишние на той стороне."""
    changed = [k for k, s in local.items() if remote.get(k) != s]
    extra = [k for k in remote if k not in local]
    return changed, extra


def patch(data: dict, rows: dict, deletes: list) -> dict:
    """Влить записи в файл, не перестраивая его: `rows` — {kid: (path, value_json)}
    для записи, `deletes` — пути для удаления. Порядок ключей у нетронутого
    сохраняется, новое дописывается в конец, порядок карточек берется из маркера."""
    def find(lst, ident):
        return next((i for i, x in enumerate(lst) if isinstance(x, dict) and x.get('id') == ident), None)

    markers = []
    for path, text in rows.values():
        value = json.loads(text)
        if len(path) == 1:
            mark = value.get(_MARK) if isinstance(value, dict) else None
            if mark == 'dict':
                if not isinstance(data.get(path[0]), dict):
                    data[path[0]] = {}
            elif mark == 'list':
                if not isinstance(data.get(path[0]), list):
                    data[path[0]] = []
                markers.append((path[0], value.get('ids') or []))
            else:
                data[path[0]] = value
    for path, text in rows.values():
        if len(path) != 2:
            continue
        value = json.loads(text)
        holder = data.get(path[0])
        if isinstance(holder, list):
            i = find(holder, path[1])
            if i is None:
                holder.append(value)
            else:
                holder[i] = value
        else:
            if not isinstance(holder, dict):
                holder = data[path[0]] = {}
            holder[path[1]] = value
    for path in deletes:
        if len(path) == 1:
            data.pop(path[0], None)
            continue
        holder = data.get(path[0])
        if isinstance(holder, dict):
            holder.pop(path[1], None)
        elif isinstance(holder, list):
            i = find(holder, path[1])
            if i is not None:
                holder.pop(i)
    for key, ids in markers:
        items = {x.get('id'): x for x in data.get(key) or [] if isinstance(x, dict)}
        data[key] = [items[i] for i in ids if i in items] + \
            [x for x in data.get(key) or [] if isinstance(x, dict) and x.get('id') not in ids]
    return data


def dump(data: dict) -> str:
    """Тот же вид файла, что пишут скрипты притока (indent=1, кириллица как есть)."""
    return json.dumps(data, indent=1, ensure_ascii=False)


def tracked(path: str, root: str = ROOT) -> bool:
    """Хранит ли git этот путь (в индексе). Рабочие файлы после этапа 3 —
    нет: скрипты, которые коммитят список путей, берут их через `git_paths`,
    иначе `git add` по пути из .gitignore роняет команду целиком."""
    import subprocess
    r = subprocess.run(['git', 'ls-files', '--error-unmatch', '--', path], cwd=root,
                       capture_output=True, text=True)
    return r.returncode == 0


def git_paths(paths, root: str = ROOT) -> list:
    """Пути для `git add`: рабочие файлы — только пока git их хранит."""
    work = set(STORES.values())
    return [p for p in paths if p not in work or tracked(p, root)]


def _is_marker(row) -> bool:
    return bool(row) and len(row[0]) == 1 and '"%s"' % _MARK in row[1]


def merge3(base: dict, ours: dict, theirs: dict) -> tuple:
    """Слить две правки одного рабочего файла по записям (конфликт git).
    Запись поменяла одна сторона — берется ее значение; обе по-разному —
    значение `theirs` (той стороны, что уже на сервере git), счет таких
    записей возвращается. Результат строится поверх `theirs`, чтобы не
    перестраивать порядок файла. Возвращает (файл, число спорных записей)."""
    b, o, t = split(base or {}), split(ours or {}), split(theirs or {})
    rows, deletes, clashes = {}, [], 0
    for k in set(o) | set(b):
        if o.get(k) == b.get(k):
            continue                      # наша сторона запись не трогала
        if t.get(k) == b.get(k):          # тронули только мы
            if k in o:
                rows[k] = o[k]
            elif k in t:
                deletes.append(t[k][0])
        elif t.get(k) != o.get(k) and not _is_marker(t.get(k) or o.get(k)):
            # обе стороны по-разному: остается их. Порядок карточек (маркер
            # списка) спором не считается: их порядок, свои новые — в конец.
            clashes += 1
    merged = json.loads(json.dumps(theirs or {}))
    patch(merged, rows, deletes)
    return merged, clashes
