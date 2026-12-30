# -*- coding: utf-8 -*-
"""Копия рабочих файлов модерации в базе сайта — шаг 7 переезда, этап 1.

Рутина после пуша досылает сюда изменившиеся записи `pending.json` и
`moderation_state.json` (`pipeline/workstate_mirror.py`). Здесь три адреса:

- `GET  /api/workstate/digest` — отпечатки записей копии (рутина по ним
  понимает, что дослать, не пересылая 2 МБ каждый раз);
- `POST /api/workstate/push`  — записать и удалить записи одной транзакцией;
- `GET  /api/workstate/check` — сверка копии со снимком main, который сайт
  сам забирает из git (`data_refresh.py`), и сборка файла обратно из копии.

Все три — по токену моста (`MODERATION_TOKEN`), чужому отвечают 404.
Выключатель записи — `WORKSTATE_WRITE=0` в окружении сайта: push отвечает
«выключено» и ничего не пишет (откат этапа 1). Слой: импортирует только
core (docs/server_layout.md).
"""
import json
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

import workstate
from app.core import BASE_DIR, get_db, logger, _moderation_token_ok
from db.models import AppSetting, WorkState

router = APIRouter()

MAX_ROWS = 40000


def _write_enabled() -> bool:
    return os.environ.get("WORKSTATE_WRITE", "1") != "0"


def _guard(token: str, store: str) -> None:
    if not _moderation_token_ok(token):
        raise HTTPException(status_code=404)
    if store not in workstate.STORES:
        raise HTTPException(status_code=400, detail="неизвестное хранилище")


def _meta(db, store: str) -> dict:
    row = db.get(AppSetting, "workstate:%s" % store)
    try:
        return json.loads(row.value) if row else {}
    except ValueError:
        return {}


def _rows(db, store: str):
    return db.query(WorkState).filter(WorkState.store == store).all()


@router.api_route("/api/workstate/digest", methods=["GET", "HEAD"])
def workstate_digest(token: str = "", store: str = "", db=Depends(get_db)):
    _guard(token, store)
    rows = db.query(WorkState.kid, WorkState.sha).filter(WorkState.store == store).all()
    return {"store": store, "digest": {k: s for k, s in rows}, "meta": _meta(db, store),
            "write_enabled": _write_enabled()}


class WorkStatePushIn(BaseModel):
    token: str = ""
    store: str = ""
    upsert: dict = {}        # kid -> [path, value_json]
    delete: list = []        # kid
    commit: str = ""         # коммит main, с которого снята копия
    source: str = ""         # какая рутина прислала
    # Этап 2: {kid: отпечаток, от которого рутина начала правку (None — записи
    # не было)}. Если с тех пор запись на сайте поменял кто-то другой, правка
    # не ложится поверх — запись остается как есть и уходит в `conflicts`.
    # Без `expect` — запись без проверки (этап 1: копия с main).
    expect: dict | None = None


@router.post("/api/workstate/push")
def workstate_push(req: WorkStatePushIn, db=Depends(get_db)):
    _guard(req.token, req.store)
    if not _write_enabled():
        return {"ok": False, "disabled": True}
    if len(req.upsert) + len(req.delete) > MAX_ROWS:
        raise HTTPException(status_code=413, detail="слишком много записей за раз")
    conflicts = []
    if req.expect is not None:
        keys = list(req.upsert) + list(req.delete)
        current = {}
        for i in range(0, len(keys), 500):
            current.update(dict(db.query(WorkState.kid, WorkState.sha).filter(
                WorkState.store == req.store, WorkState.kid.in_(keys[i:i + 500])).all()))
        for k in keys:
            want = workstate.sha(req.upsert[k][1]) if k in req.upsert else None
            have = current.get(k)
            if have != req.expect.get(k) and have != want:
                conflicts.append(k)
        if conflicts:
            skip = set(conflicts)
            req.upsert = {k: v for k, v in req.upsert.items() if k not in skip}
            req.delete = [k for k in req.delete if k not in skip]
    try:
        for k, pair in req.upsert.items():
            path, text = pair
            if not isinstance(path, list) or workstate.kid(path) != k or not isinstance(text, str):
                raise HTTPException(status_code=400, detail="запись не сходится со своим ключом")
            json.loads(text)
        keys = list(req.upsert) + list(req.delete)
        for i in range(0, len(keys), 500):
            db.query(WorkState).filter(WorkState.store == req.store,
                                       WorkState.kid.in_(keys[i:i + 500])).delete(synchronize_session=False)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        db.add_all([WorkState(store=req.store, kid=k, path=workstate.canon(path), value=text,
                              sha=workstate.sha(text), updated_at=now)
                    for k, (path, text) in req.upsert.items()])
        meta = {"commit": req.commit[:40], "source": req.source[:60],
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "upserted": len(req.upsert), "deleted": len(req.delete), "conflicts": len(conflicts)}
        row = db.get(AppSetting, "workstate:%s" % req.store)
        if row:
            row.value = json.dumps(meta, ensure_ascii=False)
        else:
            db.add(AppSetting(key="workstate:%s" % req.store, value=json.dumps(meta, ensure_ascii=False)))
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:                                   # noqa: BLE001
        db.rollback()
        logger.error("workstate push %s: %s", req.store, e)
        raise HTTPException(status_code=500, detail="запись не удалась, копия не тронута")
    count = db.query(WorkState).filter(WorkState.store == req.store).count()
    _materialize(db, req.store)
    return {"ok": True, "rows": count, "meta": meta, "conflicts": conflicts}


class WorkStateRowsIn(BaseModel):
    token: str = ""
    store: str = ""
    kids: list = []


@router.post("/api/workstate/rows")
def workstate_rows(req: WorkStateRowsIn, db=Depends(get_db)):
    """Значения записей по их ключам — рутина забирает только то, что поменялось."""
    _guard(req.token, req.store)
    out = {}
    for i in range(0, len(req.kids), 500):
        for r in db.query(WorkState).filter(WorkState.store == req.store,
                                            WorkState.kid.in_(req.kids[i:i + 500])).all():
            out[r.kid] = [json.loads(r.path), r.value]
    return {"store": req.store, "rows": out}


# --------------------------------------------------------------------------
# Этап 3: файл на диске сайта собирается из базы, а не тянется из git.
# С 18 декабря 2026 по умолчанию; WORKSTATE_SOURCE=git возвращает чтение снимка main.
# --------------------------------------------------------------------------
def server_is_source() -> bool:
    # Под pytest — только явно: иначе тестовые записи собрались бы в файл репозитория.
    default = "git" if os.environ.get("PYTEST_CURRENT_TEST") else "server"
    return os.environ.get("WORKSTATE_SOURCE", default) == "server"


def _materialize(db, store: str) -> bool:
    """Собрать файл из копии и положить на диск сайта (атомарно). Только в этапе 3."""
    if not server_is_source():
        return False
    rows = _rows(db, store)
    if not rows:
        return False
    data = workstate.join((json.loads(r.path), r.value) for r in rows)
    target = os.path.join(BASE_DIR, workstate.STORES[store])
    try:
        with open(target, encoding="utf-8") as f:
            if workstate.canon(json.load(f)) == workstate.canon(data):
                return False
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(workstate.dump(data))
    os.replace(tmp, target)
    try:
        import data_refresh
        data_refresh._after_change([workstate.STORES[store]])
    except Exception as e:                                   # noqa: BLE001
        logger.error("workstate: после сборки %s не сработали обработчики: %s", store, e)
    return True


def materialize_all() -> None:
    """Шаг старта сайта: в этапе 3 файлы на диске собираются из базы."""
    if not server_is_source():
        return
    from db.session import get_session
    db = get_session()
    try:
        for store in workstate.STORES:
            try:
                _materialize(db, store)
            except Exception as e:                           # noqa: BLE001
                logger.error("workstate: файл %s не собран: %s", store, e)
    finally:
        db.close()


@router.api_route("/api/workstate/check", methods=["GET", "HEAD"])
def workstate_check(token: str = "", store: str = "", db=Depends(get_db)):
    """Копия против снимка main на диске сайта: сколько записей расходится и
    собирается ли из копии тот же файл. Снимок main сайт обновляет сам раз в
    несколько минут, поэтому сразу после пуша расхождение бывает временным."""
    _guard(token, store)
    rows = _rows(db, store)
    try:
        disk = workstate.split(workstate.read_file(store, BASE_DIR))
    except (OSError, ValueError) as e:
        return {"store": store, "ok": False, "error": "снимок main не прочитан: %s" % e}
    copy = {r.kid: (json.loads(r.path), r.value) for r in rows}
    changed, extra = workstate.diff(workstate.digest(disk), {r.kid: r.sha for r in rows})
    joined_equal = workstate.canon(workstate.join(copy.values())) == \
        workstate.canon(workstate.join(disk.values()))
    sample = [disk[k][0] for k in changed[:5]] + [copy[k][0] for k in extra[:5]]
    return {"store": store, "ok": not changed and not extra and joined_equal,
            "rows": len(rows), "disk_rows": len(disk), "differ": len(changed), "extra": len(extra),
            "same_file": joined_equal, "sample": sample, "meta": _meta(db, store)}
