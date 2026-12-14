# -*- coding: utf-8 -*-
"""Документы, которые читает КАЖДЫЙ прогон, не должны расти сами.

PRODUCT_ROADMAP.md и CLAUDE.md — постоянная стоимость любой работы: их
читают все три рутины каждый час. Поэтому у них есть потолок, а у бэклога —
правило «здесь только открытая работа». Тесты ниже не про красоту файла, а
про счет: без них файл отрастает обратно, и налог на каждый следующий
прогон растет сам собой (это уже случалось с журналом работ).
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
ROADMAP = io.open(os.path.join(ROOT, "PRODUCT_ROADMAP.md"), encoding="utf-8").read()
CLAUDE = io.open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
BACKLOG = ROADMAP[ROADMAP.index("## 4. Бэклог"):ROADMAP.index("## 5. Журнал работ")]
JOURNAL = ROADMAP[ROADMAP.index("## 5. Журнал работ"):]

# Замер 20 сентября 2026 — 168 798 знаков после переноса закрытого в архив.
# Запас взят небольшой намеренно: как только он выбран, это сигнал сдвинуть
# журнал (`roadmap_archive.py --journal --write`), а не поднять потолок.
# 28 октября 2026: журнал держится за 1 день (roadmap_archive --journal), пишется
# через journal_add.py без чтения файла; потолок опущен с 200 до 120 тыс.
ROADMAP_LIMIT = 120_000
# 24 сентября 2026 CLAUDE.md разнесен по месту чтения: 97 → 17 тыс. знаков.
# Правило одной рутины живет в routines/, устройство подсистемы — в docs/.
# Потолок взят с запасом под правила, нужные КАЖДОМУ прогону, — и только им.
CLAUDE_LIMIT = 30_000
VERDICT = re.compile(r"\b(ЗАКРЫТ|СДЕЛАН|ПРОВЕРЕН|СНЯТ|ИСЧЕРПАН)[А-ЯЁ]*\b")
# Вердикт о готовности пишут жирным («**СДЕЛАНО 30 августа**»). Те же слова
# в обычном тексте — про подвопрос внутри еще открытой задачи («вопрос закрыт
# чтением источника»), и это не повод считать задачу сделанной.
BOLD_VERDICT = re.compile(r"\*\*\s*(ЗАКРЫТ|СДЕЛАН|ПРОВЕРЕН|ГОТОВ)[А-ЯЁ]*\b")


def _items(text):
    """Пункты бэклога. Пункт кончается на следующем пункте ИЛИ на заголовке
    блока: последний пункт блока иначе «съедает» заголовок соседнего вместе
    с его вступлением — ровно так 20 сентября 2026 пропал блок «E. Живая
    база», и тот же промах сначала был в этой проверке."""
    starts = [m.start() for m in re.finditer(r"^- ", text, re.M)]
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        body = text[s:e]
        head = re.search(r"^#{2,3} ", body[1:], re.M)
        if head:
            body = body[:1 + head.start()]
        out.append(body)
    return out


def test_roadmap_stays_within_its_budget():
    assert len(ROADMAP) <= ROADMAP_LIMIT, (
        "PRODUCT_ROADMAP.md вырос до %d знаков при потолке %d — сдвиньте журнал "
        "и закрытые пункты в архив: python3 pipeline/roadmap_archive.py "
        "--journal --write" % (len(ROADMAP), ROADMAP_LIMIT))


def test_claude_md_stays_within_its_budget():
    assert len(CLAUDE) <= CLAUDE_LIMIT, (
        "CLAUDE.md вырос до %d знаков при потолке %d — здесь живут правила, "
        "а не очереди и не журнал" % (len(CLAUDE), CLAUDE_LIMIT))


def test_a_searched_document_keeps_its_answer_the_size_of_one_entry():
    """У known_issues/ (бывший KNOWN_ISSUES.md) и архива потолка НЕТ намеренно — вместо него этот тест.

    21 сентября 2026 потолок на KNOWN_ISSUES.md простоял полдня и был снят по
    возражению владельца, и возражение точное: «просто не будет хватать места
    к примеру в known issues на запись новых проблем и решений, а в таком
    случае они каждый раз будут вырабатываться заново». То есть потолок на
    ЭТОМ файле экономит ровно те токены, ради которых он и ставился, — и
    тратит их заново при каждом переоткрытии забытого бага.

    Разница между двумя видами документов не в важности, а в способе чтения.
    CLAUDE.md читают ЦЕЛИКОМ каждый прогон: там каждый знак умножается на
    число прогонов, и потолок — единственное, что держит его коротким.
    KNOWN_ISSUES.md и архив ИЩУТ по запросу (`docs_budget.py --find`): цена
    вопроса равна размеру ОДНОЙ записи, а не файла, и файл может расти вечно,
    пока это так. Поэтому проверяется не длина файла, а то, от чего зависит
    цена ответа: каждая запись живет под своим заголовком (иначе поиск
    вернет соседнюю) и ни одна не разрослась до размера, при котором ее
    дешевле не открывать.
    """
    import pipeline.docs_budget as db

    for name, (level, _what) in db.SEARCHED.items():
        text = io.open(os.path.join(ROOT, name), encoding="utf-8").read()
        entries = db._entries(name, text)
        assert entries, "%s: ни одной записи уровня «%s» — поиск вернет весь файл" % (name, level)
        # Текст ВНЕ записей — то, что поиск не найдет никогда. Шапка файла
        # (объяснение, зачем он) — законное исключение, поэтому меряем хвост
        # после первого заголовка, а не весь остаток.
        first = text.index("\n" + level + " ") if ("\n" + level + " ") in text else 0
        covered = sum(len(e[2]) for e in entries)
        tail = len(text) - first
        assert covered >= tail * 0.8, (
            "%s: под заголовками лежит %d знаков из %d — остальное поиск не "
            "найдет, потому что оно не принадлежит ни одной записи" % (name, covered, tail))
        if not name.startswith("known_issues/"):
            # Размер записи архива решается НЕ здесь: архив только принимает
            # записи журнала, которые до этого лежали в PRODUCT_ROADMAP.md под
            # жестким потолком в 200 тыс. знаков. Запись на 55 тыс. съела бы
            # там четверть потолка и была бы видна задолго до переезда, так
            # что второй забор на выходе ничего не добавляет. Две такие
            # записи в архиве есть (июль–август 2026, до разделения журнала) —
            # переписывать историю ради косметики незачем.
            continue
        # Замер 21 сентября 2026: 356 записей, медиана 579 знаков, самая
        # длинная 9 798. Потолок взят чуть выше сегодняшнего максимума — он
        # ловит не рост файла (файл пусть растет), а запись, которая
        # перестала быть ответом на один вопрос и стала главой.
        big = [(e[0], e[1][:60], len(e[2])) for e in entries if len(e[2]) > 12_000]
        assert not big, (
            "%s: запись выросла до размера главы — открыть ее будет почти так же "
            "дорого, как весь файл: %s. Разбейте по симптомам: одна запись — "
            "один ответ." % (name, big))


def test_a_finished_item_does_not_pretend_to_be_open():
    """Хуже зачеркнутого пункта только незачеркнутый, который уже сделан.

    20 сентября 2026 в бэклоге стояли открытыми G12 и G13, а внутри у обоих
    было написано «СДЕЛАНО 30 августа». Читатель бэклога видел работу,
    которой нет."""
    liars = []
    for item in _items(BACKLOG):
        if item.startswith("- ~~"):
            continue
        head = item.split("\n")[0]
        if BOLD_VERDICT.search(item) and not VERDICT.search(head):
            liars.append(re.sub(r"\s+", " ", head)[:80])
    assert not liars, "пункт не зачеркнут, но внутри вердикт о готовности: %s" % liars


def test_a_closed_item_leaves_only_a_line():
    """Закрытый пункт остается строкой-напоминанием, а разбор уезжает в архив."""
    long = []
    for item in _items(BACKLOG):
        if item.startswith("- ~~") and len(item) > 700:
            long.append(re.sub(r"\s+", " ", item)[:80])
    assert not long, ("закрытый пункт все еще несет разбор (>700 знаков): %s — "
                      "перенесите: python3 pipeline/roadmap_archive.py --archive "
                      "--write" % long)


def test_every_backlog_block_keeps_its_heading():
    """Заголовок блока — не украшение: по нему видно, какое направление еще
    открыто, а какое пройдено целиком.

    20 сентября 2026 моя разовая правка заглушки последнего пункта блока A
    забрала с собой заголовок «E. Живая база» и абзац о том, как устроен
    приток: регулярка `.*?(?=^- |\Z)` дотянулась до следующего ПУНКТА, а
    между ними стоял заголовок соседнего блока. Четыре открытых пункта E
    после этого читались как пункты A. Список ниже меняется только
    осознанно — когда направление закрыто целиком и блок убран руками."""
    blocks = re.findall(r"^### ([A-ZА-Я])\.", BACKLOG, re.M)
    assert blocks == ["A", "E", "B", "C", "D", "F", "G"], blocks


def test_the_journal_in_the_main_file_is_short():
    days = sorted({m.group(1) for m in
                   re.finditer(r"^### (\d{4}-\d{2}-\d{2})", JOURNAL, re.M)})
    assert len(days) <= 2, (
        "в основном файле журнал за %d дней (%s…%s) — сдвиньте старые записи: "
        "python3 pipeline/roadmap_archive.py --journal --write; запись без строки "
        "«Знание: …» не уедет — сначала разнесите ее правило по документам"
        % (len(days), days[0], days[-1]))


_KNOW = re.compile(r"^Знание:\s*(\S.*)$", re.M)
_KNOW_TARGET = re.compile(r"((?:docs|routines|pipeline|known_issues)/[\w./-]+\.(?:md|py)|[A-Z_]+\.md|test_\w+\.py)"
                          r"(?:#([^;]+?)|::(\w+))?\s*(?:;|$)")


def test_a_journal_entry_says_where_its_knowledge_went():
    """Владелец 7 октября 2026: «важно, чтобы релевантная информация не
    просто так тупо отправлялась в архив и терялась там». Журнал уезжает в
    архив по дате, а архив только ищут — правило, оставшееся в одной записи
    журнала, до агента, который делает похожую работу, не доходит. Поэтому
    запись кончается строкой «Знание: <документ>#<раздел>» (куда перенесено
    правило; можно несколько через «;») или «Знание: нет — <почему>», и
    `roadmap_archive.py --journal` без нее запись не сдвигает. Здесь
    проверяется, что адрес настоящий: файл есть, раздел в нем есть, тест
    с таким именем есть."""
    bad = []
    for m in _KNOW.finditer(JOURNAL):
        value = m.group(1).strip()
        if value.lower().startswith("нет"):
            continue
        targets = list(_KNOW_TARGET.finditer(value))
        if not targets:
            bad.append("не понял адрес: %s" % value[:90])
            continue
        for t in targets:
            path, section, test = t.group(1), t.group(2), t.group(3)
            full = os.path.join(ROOT, path)
            if not os.path.exists(full):
                bad.append("нет файла %s" % path)
                continue
            text = io.open(full, encoding="utf-8").read()
            if path == "KNOWN_ISSUES.md":
                # 28 октября 2026: записи разъехались по known_issues/<тема>.md,
                # KNOWN_ISSUES.md — оглавление; старые адреса журнала остаются
                # верными, раздел ищется по всей папке.
                ki = os.path.join(ROOT, "known_issues")
                text = "\n".join(io.open(os.path.join(ki, n), encoding="utf-8").read()
                                 for n in sorted(os.listdir(ki)) if n.endswith(".md"))
            if section:
                heads = [_norm(h) for h in re.findall(r"(?m)^#{1,6}\s+(.+)$", text)]
                if not any(_norm(section) in h for h in heads):
                    bad.append("в %s нет раздела «%s»" % (path, section.strip()))
            if test and not re.search(r"def %s\(" % re.escape(test), text):
                bad.append("в %s нет теста %s" % (path, test))
    assert not bad, "строка «Знание:» ведет в никуда:\n  " + "\n  ".join(bad)


def test_the_release_step_is_written_down_where_it_is_read():
    """Шаг «выложить код в release» записан в правилах, а не в голове.

    22 сентября 2026 ветка задачи была сведена в `main`, полный pytest
    прошел, все выложено — и на сайте не появилось ничего. Прод собирается
    из ветки `release`, а не из `main`: туда идет только код, данные сайт
    тянет сам. Шаг держался в pull request'ах, то есть нигде, и владелец в
    это время не находил кнопку, которую мы «уже сделали».

    Тест держит связку из трех частей: правило названо в CLAUDE.md, у него
    есть исполнитель (`pipeline/release.py`), и оба говорят про одну ветку.
    """
    claude = io.open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    assert "release" in claude, "в правилах не сказано, что код выкладывается в release"
    assert "pipeline/release.py" in claude, "правило есть, а чем его выполнить — не сказано"

    script = os.path.join(ROOT, "pipeline", "release.py")
    assert os.path.exists(script), "правило ссылается на скрипт, которого нет"
    text = io.open(script, encoding="utf-8").read()
    assert "data_refresh" in text, "скрипт не объясняет, почему данные не требуют пересборки"


def test_a_document_with_a_cyrillic_name_is_not_deployed_as_code():
    """git экранирует кириллические имена — и проверка суффикса на них молчит.

    `git diff --name-only` отдает «finance/ЗАПИСКА.md» как
    "finance/\\320\\227..." в кавычках, поэтому path.endswith(".md") не
    срабатывает и документ уезжает в `release` как код, вызывая пересборку
    сайта. Пересборка на каждый коммит однажды уложила сайт на девять минут,
    ради чего release.py и сравнивает ветки по коду.
    """
    from pipeline import release
    assert release.is_code("main.py")
    # Роутеры сайта (H7, 1 ноября 2026): правка app/*.py — это код, и без
    # пересборки на сайт она не попадет.
    assert release.is_code("app/console.py") and release.is_code("app/__init__.py")
    assert release.is_code("pipeline/ingest/draft.py")
    assert not release.is_code("CLAUDE.md")
    assert not release.is_code("finance/ЗАПИСКА_финмодель.md")
    assert not release.is_code("finance/Компас_финмодель_24м.xlsx")
    assert not release.is_code("finance/build_model.py")
    assert not release.is_code("static/data/deals_promoted.json")


# ---------------------------------------------------------------------------
# Документы, которые читаются на шаге (24 сентября 2026)
# ---------------------------------------------------------------------------

def _governed():
    """CLAUDE.md, файлы рутин и документы подсистем — то, что прогон читает
    сам, а не находит поиском. Тексты запуска до переноса — архив, в них
    ссылки на старые места законны."""
    out = {"CLAUDE.md": CLAUDE}
    for folder in ("routines", "docs"):
        base = os.path.join(ROOT, folder)
        for name in sorted(os.listdir(base)):
            if name.endswith(".md"):
                out["%s/%s" % (folder, name)] = io.open(
                    os.path.join(base, name), encoding="utf-8").read()
    return out


def test_every_routine_has_its_file_and_every_file_its_routine():
    """Порядок работы рутины лежит в ее файле, а текст запуска только
    ссылается на него. Таблица в routines/README.md — единственный список:
    файл без строки в таблице никто не запустит, строка без файла —
    рутина, которой некуда смотреть."""
    readme = io.open(os.path.join(ROOT, "routines", "README.md"), encoding="utf-8").read()
    listed = set(re.findall(r"`(routines/[a-z_]+\.md)`", readme))
    on_disk = {"routines/%s" % n for n in os.listdir(os.path.join(ROOT, "routines"))
               if n.endswith(".md") and n != "README.md"}
    assert listed == on_disk, "таблица рутин и файлы разошлись: %s" % (listed ^ on_disk)
    assert "routines/" in CLAUDE, "CLAUDE.md не говорит рутине, где ее порядок работы"


def test_a_document_read_on_a_step_is_split_not_trimmed():
    """У файла рутины и документа подсистемы потолок есть, но он значит
    «разделите по темам», а не «вычистите»: владелец 24 сентября 2026 —
    «мы не можем сказать: начинаем выборочно удалять проблемы, потому что
    знаков слишком много»."""
    import pipeline.docs_budget as db
    big = [(name, len(io.open(os.path.join(ROOT, name), encoding="utf-8").read()), limit)
           for name, limit, _how in db.step_docs()
           if len(io.open(os.path.join(ROOT, name), encoding="utf-8").read()) > limit]
    assert not big, ("документ перерос свой потолок — разделите его по темам на два "
                     "и поправьте карту в CLAUDE.md, ничего не вычищая: %s" % big)


_REF_FILE = re.compile(r"`?((?:docs|routines|pipeline)/[\w./-]+\.md)`?")
# Путь к скрипту: `pipeline/x.py`, в том числе внутри вызова
# `python3 pipeline/x.py --write` — проверяется только существование файла.
# Шаблоны вида `pipeline/<имя>.py` и `pipeline/ingest/fixes/*.py` под
# регулярное выражение не попадают: «<» и «*» не входят в путь.
_REF_SCRIPT = re.compile(r"(?<![\w/])((?:docs|routines|pipeline)/[\w./-]+\.py)\b")
_REF_SECTION = re.compile(r"(?:раздел[а-я]*|см\.)\s+((?:«(?:[^«»]|«[^«»]*»)+»(?:,\s*|\s+и\s+)?)+)")


def _headings(include_archive=False):
    heads = []
    for dirpath, _dirs, files in os.walk(ROOT):
        # Путь считается от корня репозитория: рабочая копия в `.claude/worktrees/`
        # иначе пропускала все папки разом (31 октября 2026).
        rel = "/" + os.path.relpath(dirpath, ROOT).replace(os.sep, "/").lstrip(".") + "/"
        if "/." in rel or "node_modules" in rel or "/data/" in rel:
            continue
        for f in files:
            if not f.endswith(".md") or (not include_archive and "ARCHIVE" in f):
                continue
            text = io.open(os.path.join(dirpath, f), encoding="utf-8").read()
            heads += re.findall(r"(?m)^#{1,6}\s+(.+)$", text)
    return heads


def _norm(x):
    return re.sub(r"[«»\"„“”`\s]+", " ", x).strip().lower()


def test_every_reference_in_the_read_documents_leads_somewhere():
    """Ссылка на документ или раздел, которого нет, — знание без адреса.

    24 сентября 2026 при переносе CLAUDE.md нашлось: таблица рутин
    отсылала к разделу «Конкурент раньше и богаче», стертому чисткой
    18 сентября, — вместе с ним пропали правило «новая сделка — первой» и
    нерешенный вопрос владельцу о частоте притока; текст запуска притока
    велел читать раздел, которого давно не было. Проверяются документы,
    которые прогон читает сам; ссылка может вести и в архив — он ищется,
    — но тогда раздел должен там найтись."""
    heads = [_norm(h) for h in _headings(include_archive=True)]
    missing = []
    for name, text in _governed().items():
        for path in _REF_FILE.findall(text):
            if not os.path.exists(os.path.join(ROOT, path.rstrip("."))):
                missing.append("%s → файл %s" % (name, path))
        for group in _REF_SECTION.findall(text):
            for ref in re.findall(r"«((?:[^«»]|«[^«»]*»)+)»", group):
                r = _norm(ref)
                if len(r) < 6 or any(r in h for h in heads):
                    continue
                missing.append("%s → раздел «%s»" % (name, ref))
    assert not missing, "ссылки ведут в никуда:\n  " + "\n  ".join(missing)


def test_every_script_named_in_a_read_document_exists():
    """Путь к скрипту в документе — адрес, по которому пойдет следующий
    агент. 1 ноября 2026 (бэклог H9) 2025 одноразовых скриптов переехали
    из корня `pipeline/` в `pipeline/archive/<месяц>/`: 130 ссылок
    переписаны, и заодно нашлись 7 путей, которые не вели никуда уже до
    переноса (партии `pipeline/ingest/fixes/*.py`, свернутые в JSON-архив,
    и два снятых скрипта). Проверяются CLAUDE.md, routines/, docs/ и
    known_issues/ (его файл темы открывают целиком, когда чинят ее);
    PRODUCT_ROADMAP_ARCHIVE.md не проверяется — он ищется, а не читается,
    и старые пути в нем законны. Снятый скрипт называют без пути с
    пометкой «снят, в истории git», а не ссылкой."""
    texts = dict(_governed())
    base = os.path.join(ROOT, "known_issues")
    for name in sorted(os.listdir(base)):
        if name.endswith(".md"):
            texts["known_issues/" + name] = io.open(
                os.path.join(base, name), encoding="utf-8").read()
    missing = []
    for name, text in texts.items():
        for path in sorted(set(_REF_SCRIPT.findall(text))):
            if not os.path.isfile(os.path.join(ROOT, path)):
                missing.append("%s → %s" % (name, path))
    assert not missing, (
        "ссылки на скрипты ведут в никуда (перенесен в pipeline/archive/<месяц>/? "
        "снят — назовите без пути с пометкой «снят, в истории git»):\n  "
        + "\n  ".join(missing))


def test_a_promise_from_the_chat_lands_in_the_backlog_by_script(tmp_path):
    """«Сделаю потом» из ответа в чате следующая сессия не видит (29 октября
    2026: ужатие known_issues/ висело в чате сутки, пока владелец не спросил
    сам). `roadmap_block.py --add` пишет пункт в конец блока с очередным
    номером, не трогая остальной файл."""
    import pipeline.roadmap_block as rb
    src = io.open(os.path.join(ROOT, "PRODUCT_ROADMAP.md"), encoding="utf-8").read()
    path = tmp_path / "roadmap.md"
    path.write_text(src, encoding="utf-8")
    assert rb.add_item("D", "проверить, что пункт дописался.", str(path)) == 0
    out = path.read_text(encoding="utf-8")
    block = out[out.index("### D. "):out.index("### F. ")]
    last = [l for l in block.splitlines() if l.strip()][-1]
    assert re.match(r"- \*\*D\d+\. проверить, что пункт дописался\*\*$", last), last
    assert out.replace(last + "\n", "") == src, "скрипт тронул что-то кроме нового пункта"
    assert rb.add_item("Z", "нет такого блока", str(path)) == 1


def test_journal_refuses_a_question_to_the_owner_that_is_not_in_the_console():
    """1 ноября 2026: вопросы владельцу по карточкам остались только в чате и в
    журнале — журнал ответа не возвращает. Запись с вопросом по карточке
    принимается, только если вопрос уже стоит в open_questions.json."""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('journal_add', pathlib.Path('pipeline/journal_add.py'))
    ja = importlib.util.module_from_spec(spec); spec.loader.exec_module(ja)
    head = '### 2026-11-01 (разработка, 10:00 МСК) — проверка\n\n'
    tail = '\n\nЗнание: нет — проверка'
    assert ja.check(head + 'Что нужно от вас: решить по gffffffff, какой пост оставить.' + tail)
    assert ja.check(head + 'Что нужно от вас: какой пост оставить по g73dba9d6.' + tail) is None
    assert ja.check(head + 'Что нужно от вас: ничего.' + tail) is None


def test_question_to_the_owner_goes_out_only_after_own_search():
    """Владелец, 1 ноября 2026: «надо чтобы ты сам решал все такие вопросы,
    спрашивай у меня, только если не можешь сам найти ответ». Вопрос без
    `searched` (где искали и почему не хватило) в консоль не уходит, а с ним
    — показывает владельцу, где уже искали."""
    import sys as _sys
    _sys.path.insert(0, os.path.join(ROOT, "pipeline"))
    import send_open_questions as soq
    q = {"id": "g00000000", "title": "т", "now": "н", "found": "ф", "ask": "а"}
    assert soq.not_searched(q)
    assert soq.not_searched(dict(q, searched="интернет"))
    full = dict(q, searched="Коммерсантъ, Ведомости, Интерфакс, ЕГРЮЛ, e-disclosure: сумма не названа нигде")
    assert soq.not_searched(full) is None
    assert "Где искали сами: Коммерсантъ" in soq.render(full, 1, 1)


def test_no_tracked_file_is_listed_in_gitignore():
    """Файл из .gitignore не лежит в git (6 ноября 2026: `git add -f data/inbox/triage`
    закоммитил 17 служебных файлов, и ship_decisions не смог переключить свою рабочую
    копию на origin/main — там те же файлы лежали неотслеживаемыми)."""
    import shutil
    import subprocess
    import pytest
    root = os.path.dirname(os.path.abspath(__file__))
    if not shutil.which("git") or not os.path.exists(os.path.join(root, ".git")):
        pytest.skip("нет git-репозитория")
    out = subprocess.run(["git", "ls-files", "-ci", "--exclude-standard"], capture_output=True, text=True,
                         cwd=root).stdout.split()
    assert not out, f"в git лежат файлы из .gitignore (git rm --cached): {out[:10]}"


def test_ui_tests_do_not_rewrite_the_live_queue_file():
    """Тест интерфейса не переписывает static/data/pending.json (6 ноября 2026).
    Три теста предпросмотра на время клали в настоящую очередь свою карточку:
    параллельный прогон, приемка или рутина в эти секунды видели очередь из
    одной тестовой карточки. Тестовая карточка подается браузеру подменой
    ответа (`serve_pending` в test_ui.py), файл на диске не трогается."""
    import glob
    bad = []
    for path in glob.glob(os.path.join(ROOT, "test_*.py")):
        src = io.open(path, encoding="utf-8").read()
        if re.search(r'Path\(\s*["\']static/data/pending\.json["\']\s*\)', src):
            bad.append(os.path.basename(path))
    assert not bad, f"тест открывает настоящую очередь как файл: {bad} — используйте serve_pending"


def test_rules_registry_matches_the_code():
    """Реестр правил владельца (pipeline/rules_registry.py) сходится с кодом: правило со статусом
    «действует» ссылается на существующую находку приемки, вопрос второго читателя или функцию и
    на существующий тест; каждая находка приемки и проверки готового поста записана в реестре.

    Зачем (ревизия 14 декабря 2026): 20 из 70 правил о заголовке и посте жили только словами, и
    ошибки, на которые жаловался владелец, были ровно ими. Правило без проверки теперь видно
    (`python3 pipeline/rules_registry.py`), а назвать его действующим без проверки нельзя."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "pipeline"))
    import rules_registry
    bad = rules_registry.problems()
    assert not bad, "\n".join(bad)



def test_no_stale_one_off_scripts_in_working_folders():
    """Разовый скрипт (дата в имени) после работы уезжает в
    `pipeline/archive/<месяц>/`. 1 ноября 2026 перенос сделали руками один
    раз, и к 14 декабря в рабочих папках снова лежало 185 таких скриптов.
    Теперь это шаг рутины качества (`scripts_archive.py --days 14 --write`),
    а здесь потолок с запасом: старше 30 дней в рабочих папках остается
    только то, от чего зависит живой код."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "pipeline"))
    import scripts_archive as sa
    move, _ = sa.plan(30)
    assert not move, (
        "в рабочих папках лежат отработавшие разовые скрипты — "
        "python3 pipeline/scripts_archive.py --days 14 --write:\n  "
        + "\n  ".join(old for old, _ in move))


def test_scripts_archive_keeps_what_live_code_needs_and_rewrites_doc_links(tmp_path):
    """Инструмент переноса: живая зависимость держит скрипт на месте, а
    цепочка разовых скриптов (один импортирует другой) — нет; ссылка в
    документе переписывается на новый путь, архивные тексты не трогаются."""
    import sys
    from datetime import date
    sys.path.insert(0, os.path.join(ROOT, "pipeline"))
    import scripts_archive as sa
    root = tmp_path
    for d in ("pipeline/ingest/fixes", "pipeline/archive", "docs/archive", "routines", "app"):
        (root / d).mkdir(parents=True)
    w = lambda p, t: (root / p).write_text(t, encoding="utf-8")
    w("pipeline/old_a_2026_10_01.py", "x = 1\n")
    w("pipeline/old_b_2026_10_02.py", "import old_a_2026_10_01\n")   # цепочка
    w("pipeline/needed_2026_10_03.py", "y = 2\n")
    w("pipeline/live_tool.py", "from needed_2026_10_03 import y\n")  # живой код
    w("pipeline/fresh_2026_12_10.py", "z = 3\n")
    w("pipeline/ingest/fixes_oneoff_gx_2026_10_05.py", "\n")
    w("pipeline/ingest/fixes/zzz_batch_2026_10_06.py",
      '"""см. fixes_oneoff_gx_2026_10_05.py"""\nFIXES = []\n')     # партия — не живой код
    w("pipeline/ingest/enrich.py", "\n")
    w("docs/topic.md", "Образец — `pipeline/old_a_2026_10_01.py`.\n")
    w("docs/archive/old.md", "`pipeline/old_a_2026_10_01.py`\n")
    move, keep = sa.plan(14, today=date(2026, 12, 14), root=str(root))
    moved = dict(move)
    assert moved == {
        "pipeline/old_a_2026_10_01.py": "pipeline/archive/2026-10/old_a_2026_10_01.py",
        "pipeline/old_b_2026_10_02.py": "pipeline/archive/2026-10/old_b_2026_10_02.py",
        "pipeline/ingest/fixes_oneoff_gx_2026_10_05.py":
            "pipeline/archive/2026-10/fixes_oneoff_gx_2026_10_05.py",
    }
    kept = dict(keep)
    assert kept["pipeline/needed_2026_10_03.py"].startswith("нужен живому коду: pipeline/live_tool.py")
    assert kept["pipeline/fresh_2026_12_10.py"].startswith("моложе")
    assert sa.rewrite_docs(move, root=str(root), write=True) == [("docs/topic.md", 1)]
    assert "`pipeline/archive/2026-10/old_a_2026_10_01.py`" in (root / "docs/topic.md").read_text(encoding="utf-8")
    assert (root / "docs/archive/old.md").read_text(encoding="utf-8") == "`pipeline/old_a_2026_10_01.py`\n"
    # повторный проход по уже переписанной ссылке ничего не меняет
    assert sa.rewrite_docs(move, root=str(root), write=True) == []
