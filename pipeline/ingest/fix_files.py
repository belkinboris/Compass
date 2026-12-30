# -*- coding: utf-8 -*-
"""Файлы правок `fixes/`, относящиеся к одной карточке.

ЗАЧЕМ. «Выкинуть» убирает карточку из очереди, но файлы правок, написанные
для нее (`written_<id>_*.py` приемки и чтения), оставались лежать в
`pipeline/ingest/fixes/`: каждый `import review` грузил их и дальше, а
`review.py --write` на каждом прогоне печатал по ним «карточки нет в базе»
(бэклог A25, 31 октября 2026). Модуль нарочно без тяжелых импортов —
его зовут `approve.py` и `drop_pending.py`, которым `review` не нужен.
"""
import json
import os
import pprint
import re

HERE = os.path.dirname(os.path.abspath(__file__))
FIXES_DIR = os.path.join(HERE, 'fixes')
ARCHIVE_DIR = os.path.join(HERE, 'fixes_archive')

_ID_RE = re.compile(r"""['"]id['"]\s*:\s*['"]([^'"]+)['"]""")


def _ids_in(path):
    """id карточек в файле правок. Сначала по записям FIXES: файл может писать
    `'id': ID` через переменную, и поиск по тексту такой файл не видит
    (5 декабря 2026: g81d0b5d1 выкинута, ее партия осталась и уронила
    test_review_table_is_applied_and_not_pending). Не исполнился — по тексту."""
    src = open(path, encoding='utf-8').read()
    try:
        ns = {}
        exec(src, ns)                                     # noqa: S102
        ids = {f.get('id') for f in (ns.get('FIXES') or []) if isinstance(f, dict)}
        ids.discard(None)
        if ids:
            return ids
    except Exception:                                     # noqa: BLE001
        pass
    return set(_ID_RE.findall(src))


def files_only_about(deal_id, folder=None):
    """Файлы правок, в которых ВСЕ записи — про эту карточку.

    Смешанный файл партии (несколько карточек) не трогаем: его записи для
    других карточек еще нужны; запись выкинутой карточки там безвредна —
    `review.py` ее пропускает как «нет в базе»."""
    folder = folder or FIXES_DIR
    out = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.py') or name == '__init__.py':
            continue
        path = os.path.join(folder, name)
        ids = _ids_in(path)
        if ids and ids == {deal_id}:
            out.append(path)
    return out


def daily_files_mentioning(deal_id, folder=None):
    """Дневные файлы `written_<день>_<сессия>.py` (write_card.save_batch с
    31 октября 2026), где записи этой карточки лежат рядом с чужими: такой
    файл не удаляется, а переписывается без них."""
    folder = folder or FIXES_DIR
    out = []
    for name in sorted(os.listdir(folder)):
        if not name.startswith('written_') or not name.endswith('.py'):
            continue
        path = os.path.join(folder, name)
        ids = _ids_in(path)
        if deal_id in ids and ids != {deal_id}:
            out.append(path)
    return out


def _rewrite_daily_without(path, deal_id):
    ns = {}
    exec(open(path, encoding='utf-8').read(), ns)          # noqa: S102
    fixes = [f for f in (ns.get('FIXES') or []) if f.get('id') != deal_id]
    ids = [i for i in (ns.get('CARDS') or sorted({f['id'] for f in ns.get('FIXES') or []})) if i != deal_id]
    src = open(path, encoding='utf-8').read()
    head = src.split('CARDS = ', 1)[0] if 'CARDS = ' in src else src.split('FIXES = ', 1)[0]
    open(path, 'w', encoding='utf-8').write(
        head + 'CARDS = %r\n\nFIXES = %s\n' % (ids, pprint.pformat(fixes, width=100, sort_dicts=False)))


def drop_archived_fixes_for(deal_ids, archive=None, write=True):
    """Снять записи карточек из JSON-архива партий (`fixes_compact.py`).
    Возвращает {файл архива: сколько записей снято}."""
    archive = archive or ARCHIVE_DIR
    wanted = set(deal_ids if isinstance(deal_ids, (set, list, tuple)) else [deal_ids])
    out = {}
    if not os.path.isdir(archive):
        return out
    for name in sorted(os.listdir(archive)):
        if not name.endswith('.json'):
            continue
        path = os.path.join(archive, name)
        store = json.load(open(path, encoding='utf-8'))
        n = 0
        for batch in store['files'].values():
            kept = [f for f in batch['fixes'] if f.get('id') not in wanted]
            n += len(batch['fixes']) - len(kept)
            batch['fixes'] = kept
        if n:
            out[path] = n
            if write:
                with open(path, 'w', encoding='utf-8') as fh:
                    json.dump(store, fh, ensure_ascii=False, indent=1)
                    fh.write('\n')
    return out


def mixed_files_mentioning(deal_id, folder=None):
    """Прочие файлы партии (не `written_*`), где записи карточки лежат рядом с
    чужими: `zzz0_intake_<день>_four_cards.py` и подобные.

    ЗАЧЕМ (14 декабря 2026). До этого дня такие файлы не трогали — запись
    выкинутой карточки считалась «безвредной». Но `test_review_table_is_applied_
    and_not_pending` требует, чтобы у каждой записи была карточка, и выкинутая
    IXcellerate (g9ee462fd) из смешанного файла партии на час уронила main:
    шесть красных прогонов CI, письмо владельцу на каждый."""
    folder = folder or FIXES_DIR
    out = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.py') or name == '__init__.py' or name.startswith('written_'):
            continue
        path = os.path.join(folder, name)
        ids = _ids_in(path)
        if deal_id in ids and ids != {deal_id}:
            out.append(path)
    return out


def _cut_entries(path, deal_id):
    """Вырезать записи карточки из списка `FIXES = [...]` файла, остальное не трогать.

    Запись ищется не по тексту, а по смыслу: каждый элемент списка вычисляется в
    пространстве имен самого файла. Так находятся и `{'id': _ID, ...}`, и вызовы
    помощников вроде `src('g9ee462fd', ...)` — именно такие записи IXcellerate
    текстовый поиск `remove_fixes_for_id.py` не видел. Возвращает новый текст; после
    правки файл обязан исполняться и не содержать записей карточки — иначе
    исключение, а не тихий пропуск."""
    import ast
    text = open(path, encoding='utf-8').read()
    ns = {}
    exec(compile(text, path, 'exec'), ns)                  # noqa: S102
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))

    def off(lineno, col):
        # col_offset у ast — в байтах UTF-8; переводим в символы строки
        line = lines[lineno - 1]
        return starts[lineno - 1] + len(line.encode('utf-8')[:col].decode('utf-8', 'ignore'))

    cuts = []
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.List)
                and any(isinstance(t, ast.Name) and t.id == 'FIXES' for t in node.targets)):
            continue
        for elt in node.value.elts:
            try:
                val = eval(compile(ast.Expression(elt), path, 'eval'), dict(ns))   # noqa: S307
            except Exception:                                                   # noqa: BLE001
                continue
            if isinstance(val, dict) and val.get('id') == deal_id:
                cuts.append((off(elt.lineno, elt.col_offset), off(elt.end_lineno, elt.end_col_offset)))
    import sys
    sys.path.insert(0, os.path.dirname(HERE))
    import remove_fixes_for_id as rf
    for a, b in sorted(cuts, reverse=True):
        text = rf.strip_entry(text, a, b)
    ast.parse(text)
    ns2 = {}
    exec(compile(text, path, 'exec'), ns2)                 # noqa: S102
    left = [f for f in (ns2.get('FIXES') or []) if isinstance(f, dict) and f.get('id') == deal_id]
    if left:
        raise RuntimeError('%s: осталось %d записей %s, которые не удалось найти в списке FIXES — '
                           'снимите их руками' % (os.path.basename(path), len(left), deal_id))
    return text


def drop_fixes_for(deal_id, folder=None, write=True):
    """Снять правки выкинутой карточки: файлы только о ней — удалить, дневные
    файлы write_card — переписать без нее, смешанные файлы партии — вырезать
    ее записи, JSON-архив — тоже без нее. Возвращает список путей тронутых файлов."""
    paths = files_only_about(deal_id, folder)
    daily = daily_files_mentioning(deal_id, folder)
    mixed = mixed_files_mentioning(deal_id, folder)
    new_texts = {p: _cut_entries(p, deal_id) for p in mixed}   # сначала все проверить, потом писать
    archived = drop_archived_fixes_for(deal_id, None if folder is None else os.path.join(folder, '..', 'fixes_archive'), write)
    if write:
        for p in paths:
            os.remove(p)
        for p in daily:
            _rewrite_daily_without(p, deal_id)
        for p, text in new_texts.items():
            open(p, 'w', encoding='utf-8').write(text)
    return paths + daily + mixed + sorted(archived)
