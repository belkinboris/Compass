# -*- coding: utf-8 -*-
"""Убрать отработавшие разовые скрипты из рабочих папок в `pipeline/archive/<ГГГГ-ММ>/`.

ЗАЧЕМ. 1 ноября 2026 (бэклог H9) 2025 разовых скриптов переехали из корня
`pipeline/` в архив — руками, один раз. К 14 декабря их снова скопилось 185
(141 в `pipeline/`, 44 `fixes_oneoff_*` в `pipeline/ingest/`): перенос был
событием, а не правилом. Теперь это шаг рутины качества, а потолок держит
`test_docs.py::test_no_stale_one_off_scripts_in_working_folders`.

ЧТО СЧИТАЕТСЯ РАЗОВЫМ. Только скрипт с датой в конце имени
(`..._ГГГГ_ММ_ДД.py` или `..._ГГГГ_ММ.py`) в `pipeline/` и
`pipeline/ingest/fixes_oneoff*.py`: дату в имя ставят тому, что запускают
однажды. Живые инструменты дат в имени не носят. Партии `fixes/*.py`
сворачивает свой инструмент (`ingest/fixes_compact.py`), их здесь нет.

ЧТО ОСТАЕТСЯ НА МЕСТЕ:
- скрипт моложе `--days` (дата — из имени);
- скрипт, от которого зависит живой код: его импортирует или называет
  по имени файла модуль вне архива (`main.py`, `app/`, `pipeline/` кроме
  `archive/` и партий `fixes/`, тесты) или текст рутины `routines/*.md` —
  рутину запускают по этому тексту.

ССЫЛКИ В ДОКУМЕНТАХ переписываются на новый путь в том же шаге
(`pipeline/x_2026_11_02.py` → `pipeline/archive/2026-11/x_2026_11_02.py`) —
иначе `test_every_script_named_in_a_read_document_exists` упадет.

    python3 pipeline/scripts_archive.py --days 14            # план
    python3 pipeline/scripts_archive.py --days 14 --write    # перенести (git mv)
"""
import argparse
import os
import re
import subprocess
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join("pipeline", "archive")

DATED = re.compile(r"_(20\d\d)_(\d\d)(?:_(\d\d))?\.py$")
# Документы, по которым идет следующий агент: CLAUDE.md, routines/, docs/,
# known_issues/ (тот же набор, что проверяет test_docs).
DOC_DIRS = ("routines", "docs", "known_issues")
DOC_FILES = ("CLAUDE.md", "KNOWN_ISSUES.md")


def name_date(name):
    m = DATED.search(name)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def candidates(root=ROOT):
    """Пути (относительно root) разовых скриптов в рабочих папках."""
    out = []
    for folder, keep in (("pipeline", lambda n: True),
                         (os.path.join("pipeline", "ingest"),
                          lambda n: n.startswith("fixes_oneoff"))):
        base = os.path.join(root, folder)
        for name in sorted(os.listdir(base)):
            if name.endswith(".py") and keep(name) and name_date(name):
                out.append(os.path.join(folder, name))
    return out


def _live_code_files(root=ROOT):
    """Код, который работает: все .py вне архива и вне партий правок, плюс
    тексты рутин (рутину запускают по ним)."""
    out = []
    for top in ("main.py",):
        if os.path.isfile(os.path.join(root, top)):
            out.append(top)
    for name in os.listdir(root):
        if name.startswith("test_") and name.endswith(".py") or name in ("conftest.py",):
            out.append(name)
        elif name.endswith(".py") and name != "main.py":
            out.append(name)
    skip = {os.path.join("pipeline", "archive"),
            os.path.join("pipeline", "ingest", "fixes"),
            os.path.join("pipeline", "ingest", "fixes_archive")}
    for top in ("app", "pipeline"):
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, top)):
            rel = os.path.relpath(dirpath, root)
            dirnames[:] = [d for d in dirnames
                           if os.path.join(rel, d) not in skip and d != "__pycache__"]
            for f in filenames:
                if f.endswith(".py"):
                    out.append(os.path.join(rel, f))
    rdir = os.path.join(root, "routines")
    if os.path.isdir(rdir):
        out += [os.path.join("routines", f) for f in os.listdir(rdir) if f.endswith(".md")]
    return sorted(set(out))


def dependents(rel, live, texts):
    """Живые файлы, которые импортируют скрипт или называют его файл."""
    stem = os.path.splitext(os.path.basename(rel))[0]
    pat = re.compile(r"(?:\bimport\s+[\w.]*\b%s\b|\bfrom\s+[\w.]*\b%s\b\s+import|"
                     r"\b%s\.py\b|import_module\(\s*['\"][\w.]*%s['\"])"
                     % ((re.escape(stem),) * 4))
    return [f for f in live if f != rel and pat.search(texts[f])]


def _doc_files(root=ROOT):
    out = [f for f in DOC_FILES if os.path.isfile(os.path.join(root, f))]
    for d in DOC_DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        # Только верхний уровень, как в test_docs: docs/archive/ хранит
        # старые тексты, старые пути в них законны.
        for f in sorted(os.listdir(base)):
            if f.endswith(".md"):
                out.append(os.path.join(d, f))
    return sorted(out)


def target(rel):
    d = name_date(os.path.basename(rel))
    return os.path.join(ARCHIVE, "%04d-%02d" % (d.year, d.month), os.path.basename(rel))


def plan(days, today=None, root=ROOT):
    """(переносим [(старый, новый)], оставляем [(путь, причина)])."""
    today = today or date.today()
    live = _live_code_files(root)
    texts = {}
    for f in live:
        try:
            with open(os.path.join(root, f), encoding="utf-8") as fh:
                texts[f] = fh.read()
        except (OSError, UnicodeDecodeError):
            texts[f] = ""
    cands = candidates(root)
    reason = {}
    for rel in cands:
        age = (today - name_date(os.path.basename(rel))).days
        if age < days:
            reason[rel] = "моложе %d дн." % days
        elif os.path.exists(os.path.join(root, target(rel))):
            reason[rel] = "в архиве уже есть файл с этим именем: " + target(rel)
    # Разовый скрипт, который импортирует другой разовый (цепочки «как в
    # прошлый раз»), не держит его на месте: держит только то, что остается
    # само. Поэтому считаем до неподвижной точки.
    cand_set = set(cands)
    while True:
        staying = [f for f in live if f not in cand_set or f in reason]
        added = False
        for rel in cands:
            if rel in reason:
                continue
            deps = dependents(rel, staying, texts)
            if deps:
                reason[rel] = "нужен живому коду: " + ", ".join(deps[:3])
                added = True
        if not added:
            break
    move = [(rel, target(rel)) for rel in cands if rel not in reason]
    keep = [(rel, reason[rel]) for rel in cands if rel in reason]
    return move, keep


def rewrite_docs(moves, root=ROOT, write=False):
    """Переписать ссылки документов на новые пути. Вернуть [(документ, число)]."""
    changed = []
    for doc in _doc_files(root):
        path = os.path.join(root, doc)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new_text, n = text, 0
        for old, new in moves:
            # Ссылка — путь целиком; в архивном пути то же имя уже стоит
            # после `archive/<месяц>/`, его не трогаем (lookbehind на «/»).
            pat = re.compile(r"(?<![\w/])" + re.escape(old) + r"\b")
            new_text, k = pat.subn(new, new_text)
            n += k
        if n:
            changed.append((doc, n))
            if write:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new_text)
    return changed


def apply(moves, root=ROOT):
    for old, new in moves:
        os.makedirs(os.path.join(root, os.path.dirname(new)), exist_ok=True)
        subprocess.run(["git", "mv", old, new], cwd=root, check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    move, keep = plan(a.days)
    docs = rewrite_docs(move, write=False)
    print("Разовых скриптов к переносу в архив: %d, остаются: %d." % (len(move), len(keep)))
    for old, new in move:
        print("  %s → %s" % (old, new))
    for rel, why in keep:
        if not why.startswith("моложе"):
            print("  остается %s — %s" % (rel, why))
    for doc, n in docs:
        print("  ссылки в %s: %d" % (doc, n))
    if not a.write:
        print("Сухой прогон. Перенести — с ключом --write.")
        return 0
    if move:
        rewrite_docs(move, write=True)
        apply(move)
        print("Перенесено: %d. Дальше — pytest test_docs.py -q и коммит." % len(move))
    return 0


if __name__ == "__main__":
    sys.exit(main())
