# -*- coding: utf-8 -*-
"""Новые функции запуска: ФНС, алерты, экспорт, вебинары и mobile UI."""
import json
import os
import sys
import tempfile
import uuid
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main
from app import assistant, console, core, fns, site
from db.models import (
    AppSetting, Company, DealSeen, FinancialReport, FnsSyncRun, LegalEntity, LegalEntityMatchStatus,
    Notification, OwnershipSnapshot, OwnershipStake, RegistryEvent, SavedFilter, User,
    UserTier, Webinar, ModerationDecision,
)
from db.session import get_session
from notification_service import create_notification

_TEST_PASSWORD = "надежный-тестовый-пароль"


@pytest.fixture
def client():
    with TestClient(main.app) as c:
        yield c


def _login(client: TestClient, email: str) -> User:
    response = client.post("/api/auth/register",
                            json={"email": email, "password": _TEST_PASSWORD, "full_name": "Тест Тестов"})
    assert response.status_code == 200
    db = get_session()
    try:
        user = db.query(User).filter_by(email=email.lower()).one()
        db.expunge(user)
        return user
    finally:
        db.close()


def _seed_fns_company(company_id: str = "launch-fns-company") -> int:
    db = get_session()
    try:
        company = db.get(Company, company_id)
        if not company:
            company = Company(id=company_id, name="Тестовая компания", legal_name='ООО "Тестовая компания"')
            db.add(company)
            db.flush()
        entity = db.query(LegalEntity).filter_by(inn="7700000099").first()
        if not entity:
            entity = LegalEntity(
                company_id=company_id,
                legal_name='Общество с ограниченной ответственностью "Тестовая компания"',
                short_name='ООО "Тестовая компания"',
                inn="7700000099", ogrn="1027700000099", kpp="770001001",
                status="Действующая", registration_date=date(2018, 3, 12),
                address="г. Москва", okved_code="62.01", okved_name="Разработка ПО",
                director_name="Иванов Иван Иванович",
                match_status=LegalEntityMatchStatus.confirmed,
                manually_verified=True, is_primary=True,
                fetched_at=datetime.utcnow(), source_updated_at=datetime.utcnow(),
            )
            db.add(entity)
            db.flush()
        else:
            entity.company_id = company_id
            entity.match_status = LegalEntityMatchStatus.confirmed
        for year, revenue, profit in ((2025, 1_500_000_000, 210_000_000), (2024, 1_200_000_000, 160_000_000)):
            row = db.query(FinancialReport).filter_by(legal_entity_id=entity.id, year=year).first()
            if not row:
                db.add(FinancialReport(
                    legal_entity_id=entity.id, year=year,
                    revenue_rub=revenue, net_profit_rub=profit,
                    assets_rub=2_300_000_000, equity_rub=900_000_000,
                ))
        if not db.query(RegistryEvent).filter_by(legal_entity_id=entity.id).first():
            for idx in range(4):
                db.add(RegistryEvent(
                    legal_entity_id=entity.id,
                    event_date=date(2026, 7, 20 - idx),
                    event_type="Изменение сведений",
                    text=f"Тестовое изменение {idx + 1}",
                ))
        if not db.query(OwnershipSnapshot).filter_by(legal_entity_id=entity.id).first():
            old_snapshot = OwnershipSnapshot(
                legal_entity_id=entity.id, snapshot_date=date(2024, 1, 1),
                source_kind="changes", is_complete=True,
                source_text="Изменение состава участников",
            )
            db.add(old_snapshot); db.flush()
            db.add(OwnershipStake(
                snapshot_id=old_snapshot.id, owner_key="7700000011",
                owner_name='ООО "Первый участник"', owner_type="Российское юридическое лицо",
                inn="7700000011", share_percent=100,
            ))
            current_snapshot = OwnershipSnapshot(
                legal_entity_id=entity.id, snapshot_date=date(2026, 2, 18),
                source_kind="current", is_complete=True,
                source_text="Текущий состав участников по ЕГРЮЛ",
            )
            db.add(current_snapshot); db.flush()
            db.add(OwnershipStake(
                snapshot_id=current_snapshot.id, owner_key="7700000022",
                owner_name='ООО "Новый участник"', owner_type="Российское юридическое лицо",
                inn="7700000022", share_percent=100,
            ))
        db.commit()
        return entity.id
    finally:
        db.close()


@pytest.fixture
def fns_clock_2026(monkeypatch):
    """Годы в этих тестах записаны числами (отчеты 2024 и 2025), а порог
    свежести отчета считается от текущего года — 1 января 2027 четыре теста
    упали без единой правки кода. Часы модуля ФНС здесь стоят на 2026 годе."""
    real = datetime

    class _Clock(real):
        @classmethod
        def now(cls, tz=None):
            n = real.now(tz)
            return n.replace(year=2026, day=min(n.day, 28))

    monkeypatch.setattr(fns, "datetime", _Clock)


@pytest.mark.usefixtures("fns_clock_2026")
def test_fns_company_dossier_free_and_paid_access(client, monkeypatch):
    """Проверяет РЕАЛЬНУЮ границу платности — с выключенным FNS_ALL_FREE,
    как она устроена в коде на случай, когда владелец включит ее обратно
    (pipeline/COMPANY_FINANCE_BRIEF.md, раздел П6). Сейчас флаг стоит True
    (см. test_fns_all_free_shows_full_history_to_anonymous_visitors ниже) —
    это не отменяет саму границу, она просто временно не применяется."""
    monkeypatch.setattr(fns, "FNS_ALL_FREE", False)
    _seed_fns_company()
    anonymous = client.get("/api/companies/launch-fns-company/fns")
    assert anonymous.status_code == 200
    body = anonymous.json()
    assert body["available"] is True
    assert body["access"]["paid"] is False
    assert len(body["entities"][0]["reports"]) == 1
    assert body["entities"][0]["has_more_reports"] is True
    assert len(body["entities"][0]["events"]) == 3
    ownership = body["entities"][0]["ownership"]
    assert ownership["available"] is True
    assert ownership["current"][0]["name"] == 'ООО "Новый участник"'
    assert {row["kind"] for row in ownership["history"]} >= {"joined", "left"}
    historical = client.get("/api/companies/launch-fns-company/fns?as_of_year=2025").json()
    assert historical["entities"][0]["reports"][0]["year"] == 2024

    _login(client, "paid-fns@firm.ru")
    db = get_session()
    try:
        user = db.query(User).filter_by(email="paid-fns@firm.ru").one()
        user.tier = UserTier.paid
        db.commit()
    finally:
        db.close()
    paid = client.get("/api/companies/launch-fns-company/fns").json()
    assert paid["access"]["full_history"] is True
    assert len(paid["entities"][0]["reports"]) >= 2
    assert len(paid["entities"][0]["events"]) >= 4


@pytest.mark.usefixtures("fns_clock_2026")
def test_fns_all_free_shows_full_history_to_anonymous_visitors(client):
    """Текущее временное состояние (FNS_ALL_FREE=True, по просьбе владельца
    22 августа 2026: «давай сначала все сделаем бесплатно, чтобы я видел как
    работает»). Анонимный посетитель видит ровно то же, что платный —
    полную историю отчетов и событий, без урезания."""
    assert main.FNS_ALL_FREE is True
    _seed_fns_company()
    anonymous = client.get("/api/companies/launch-fns-company/fns").json()
    assert anonymous["access"]["paid"] is True
    assert anonymous["access"]["full_history"] is True
    assert len(anonymous["entities"][0]["reports"]) >= 2
    assert anonymous["entities"][0]["has_more_reports"] is False
    assert len(anonymous["entities"][0]["events"]) >= 4


def _seed_multiples_entity(company_id, inn, year, revenue_rub, operating_profit_rub=None):
    db = get_session()
    try:
        company = db.get(Company, company_id)
        if not company:
            db.add(Company(id=company_id, name=company_id, legal_name=company_id))
            db.flush()
        entity = db.query(LegalEntity).filter_by(inn=inn).first()
        if not entity:
            entity = LegalEntity(
                company_id=company_id, legal_name='ООО "%s"' % company_id,
                inn=inn, status="Действующая",
                match_status=LegalEntityMatchStatus.confirmed, is_primary=True,
                fetched_at=datetime.utcnow(),
            )
            db.add(entity)
            db.flush()
        if not db.query(FinancialReport).filter_by(legal_entity_id=entity.id, year=year).first():
            db.add(FinancialReport(legal_entity_id=entity.id, year=year, revenue_rub=revenue_rub,
                                    operating_profit_rub=operating_profit_rub))
        db.commit()
    finally:
        db.close()


def _with_verified_facts(deal, registry):
    """facts для синтетической сделки: как в конвейере (facts.derive), но с
    основанием verified у доли и цены и подтвержденным периметром — так, как
    их записал бы facts_confirm.py после двух согласных чтений. Без этого
    эндпоинт честно не показывает мультипликатор (правило 6 сентября 2026:
    в расчет идут только подтвержденные факты)."""
    import facts
    ctx = {'registry': registry, 'lot_ids': set()}
    f = facts.derive(deal, ctx)
    for key in ('stake', 'price'):
        f[key]['basis'] = 'verified'
        f[key]['verified_by'] = 'model×2'
    f['price']['scope'] = 'equity'
    f['price']['attribution'] = 'parties'
    f['target']['perimeter'] = 'verified'
    f['target']['perimeter_report'] = {'inn': registry[deal['target']]['inn'], 'year': 2023, 'revenue_rub': 500_000_000}
    f['nature']['control_change_basis'] = 'verified'
    return dict(deal, facts=facts.derive(dict(deal, facts=f), ctx))

def test_analytics_multiples_endpoint_applies_the_full_filter_chain(client, monkeypatch):
    """Интеграционный тест на /api/analytics/multiples: реальный HTTP-запрос,
    реальная БД, но свои сделки и свой реестр — чтобы тест не зависел от
    содержимого живой базы, которое меняется каждый час. Одна чистая сделка,
    одна не-M&A (отсекается текстовым фильтром), одна с целью-банком
    (отсекается реестром) — проверяет всю цепочку, а не отдельные функции
    (те уже покрыты test_deal_multiples.py на уровне чистых функций)."""
    _seed_multiples_entity("mult-clean-target", "7710000301", 2023, 500_000_000)
    _seed_multiples_entity("mult-bank-target", "7710000302", 2023, 500_000_000)

    deals = {
        "mult-clean-deal": dict(
            id="mult-clean-deal", title="Чистая сделка для теста", type="M&A",
            date="2024-03-01", sum="1 000 млн ₽", target="mult-clean-target",
            buyer="mult-buyer", seller="Тестовый Продавец",
            eco={"share": "Куплено 100% долей"}, asset=None,
        ),
        "mult-not-ma-deal": dict(
            id="mult-not-ma-deal", title="Инвестиция, не в счет", type="Инвестиция",
            date="2024-03-01", sum="1 000 млн ₽", target="mult-clean-target",
            buyer="mult-buyer", seller="Тестовый Продавец",
            eco={"share": "Куплено 100% долей"}, asset=None,
        ),
        "mult-bank-deal": dict(
            id="mult-bank-deal", title="Сделка с банком, не в счет", type="M&A",
            date="2024-03-01", sum="1 000 млн ₽", target="mult-bank-target",
            buyer="mult-buyer", seller="Тестовый Продавец",
            eco={"share": "Куплено 100% долей"}, asset=None,
        ),
    }
    registry = {
        "mult-clean-target": {"company_id": "mult-clean-target", "decision": "confirmed", "inn": "7710000301"},
        "mult-bank-target": {"company_id": "mult-bank-target", "decision": "bank", "inn": "7710000302"},
    }
    deals = {k: _with_verified_facts(v, registry) for k, v in deals.items()}
    monkeypatch.setattr(main.deal_catalog, "load_deals", lambda: deals)
    monkeypatch.setattr(fns, "fns_registry_by_company_id", lambda: registry)
    monkeypatch.setattr(fns, "get_company_profile",
                         lambda cid: {"ind": "Тестовая отрасль"} if cid == "mult-clean-target" else None)

    body = client.get("/api/analytics/multiples").json()
    # Не-M&A и сделка с целью-банком отсеиваются уже текстовым фильтром
    # (find_candidates) — до всякого обращения к БФО.
    assert body["candidates_total"] == 1
    assert body["verified_total"] == 1 and body["awaiting_reading"] == 0
    assert body["clean_total"] == 1
    assert [d["id"] for d in body["deals"]] == ["mult-clean-deal"]
    assert body["deals"][0]["multiple"] == 2.0
    assert body["deals"][0]["verified_by"] == "model×2" and body["deals"][0]["checks"] == []
    assert body["median"] == 2.0
    assert body["show_medians"] is False  # скрыты до утверждения методики (SHOW_MULTIPLE_MEDIANS)
    assert "methodology" in body and body["methodology"]
    # У сида этого теста нет operating_profit_rub (не передан) — второй
    # мультипликатор обязан честно остаться пустым, а не упасть или
    # выдумать число из выручки.
    assert body["operating_profit"]["clean_total"] == 0
    assert body["operating_profit"]["median"] is None
    assert body["operating_profit"]["deals"] == []
    assert "methodology" in body["operating_profit"] and body["operating_profit"]["methodology"]


def test_analytics_multiples_endpoint_flags_unverified_deals_as_computed(client, monkeypatch):
    """Сделка, проходящая все правила ПО ТЕКСТУ (100%, цена в рублях, ИНН
    подтвержден), но без двух согласных чтений источника, с 8 сентября 2026
    показывается ВТОРЫМ сигналом — «рассчитано по тексту карточки»: помечена
    `confidence: computed`, в проверенные (`clean_total`) и в отраслевые
    ориентиры не входит, а эндпоинт по-прежнему говорит, что она ждет чтения
    и почему не подтверждена. До этого дня такие сделки не показывались
    вовсе — владелец: «мультипликаторов стало слишком мало», рецензент:
    три сигнала вместо одного."""
    import facts
    _seed_multiples_entity("mult-unread-target", "7710000601", 2023, 500_000_000)
    deal = dict(
        id="mult-unread-deal", title="Непрочитанная сделка", type="M&A",
        date="2024-03-01", sum="1 000 млн ₽", target="mult-unread-target",
        buyer="mult-buyer", seller="Тестовый Продавец",
        eco={"share": "Куплено 100% долей"}, asset=None,
    )
    registry = {"mult-unread-target": {"company_id": "mult-unread-target", "decision": "confirmed", "inn": "7710000601"}}
    deal["facts"] = facts.derive(deal, {"registry": registry, "lot_ids": set()})
    monkeypatch.setattr(main.deal_catalog, "load_deals", lambda: {"mult-unread-deal": deal})
    monkeypatch.setattr(fns, "fns_registry_by_company_id", lambda: registry)
    monkeypatch.setattr(fns, "get_company_profile", lambda cid: None)

    body = client.get("/api/analytics/multiples").json()
    assert body["candidates_total"] == 1 and body["awaiting_reading"] == 1
    assert body["verified_total"] == 0 and body["clean_total"] == 0
    assert body["computed_total"] == 1 and body["computed_candidates_total"] == 1
    assert [d["id"] for d in body["deals"]] == ["mult-unread-deal"]
    row = body["deals"][0]
    assert row["confidence"] == "computed" and row["reason_not_verified"] == "price_not_verified"
    assert "по тексту" in row["formula"] or "текст" in row["formula"]
    assert body["industries"] == [], "строка по тексту карточки не должна давать отраслевой ориентир"
    assert any(e["reason"] == "price_not_verified" for e in body["excluded"]), body["excluded"]


def test_analytics_multiples_endpoint_names_every_verified_deal_it_hides(client, monkeypatch):
    """Четвертый разбор рецензента, пункт 6: «Убик» (прибыль 2 млн ₽ при цене
    1,8 млрд ₽ — ×902) и «Бизнес-Недвижимость» (×16) исчезали из выдачи по
    прибыли без единого слова, и читатель мог решить, что остальные убыточны
    или без данных. Проверенная, но не показанная сделка обязана быть названа
    с причиной — и с самим числом, если оно есть."""
    _seed_multiples_entity("mult-out-target", "7710000701", 2023, 500_000_000,
                            operating_profit_rub=1_000_000)  # 1000 / 1 = ×1000 — выброс
    deals = {"mult-out-deal": dict(
        id="mult-out-deal", title="Сделка с крошечной прибылью", type="M&A",
        date="2024-03-01", sum="1 000 млн ₽", target="mult-out-target",
        buyer="mult-buyer", seller="Тестовый Продавец",
        eco={"share": "Куплено 100% долей"}, asset=None)}
    registry = {"mult-out-target": {"company_id": "mult-out-target", "decision": "confirmed", "inn": "7710000701"}}
    deals = {k: _with_verified_facts(v, registry) for k, v in deals.items()}
    monkeypatch.setattr(main.deal_catalog, "load_deals", lambda: deals)
    monkeypatch.setattr(fns, "fns_registry_by_company_id", lambda: registry)
    monkeypatch.setattr(fns, "get_company_profile", lambda cid: None)

    body = client.get("/api/analytics/multiples").json()
    assert [d["id"] for d in body["deals"]] == ["mult-out-deal"] and body["not_shown"] == []
    op = body["operating_profit"]
    assert op["deals"] == []
    assert len(op["not_shown"]) == 1
    hidden = op["not_shown"][0]
    assert hidden["id"] == "mult-out-deal" and hidden["reason"] == "outlier" and hidden["value"] == 1000.0
    assert "вне границ" in hidden["label"]
    # и у каждой показанной строки виден состав цены и событие (пусть и пустые)
    assert "price_terms" in body["deals"][0] and "price_event" in body["deals"][0]


def test_analytics_multiples_endpoint_computes_operating_profit_multiple_too(client, monkeypatch):
    """Та же цепочка, но с operating_profit_rub в отчетности — второй
    мультипликатор обязан посчитаться НЕЗАВИСИМО от первого, по той же
    строке отчета (без второго похода к БД, см. deal_multiples.py)."""
    _seed_multiples_entity("mult-op-target", "7710000501", 2023, 500_000_000,
                            operating_profit_rub=100_000_000)

    deals = {
        "mult-op-deal": dict(
            id="mult-op-deal", title="Сделка с операционной прибылью", type="M&A",
            date="2024-03-01", sum="1 000 млн ₽", target="mult-op-target",
            buyer="mult-buyer", seller="Тестовый Продавец",
            eco={"share": "Куплено 100% долей"}, asset=None,
        ),
    }
    registry = {
        "mult-op-target": {"company_id": "mult-op-target", "decision": "confirmed", "inn": "7710000501"},
    }
    deals = {k: _with_verified_facts(v, registry) for k, v in deals.items()}
    monkeypatch.setattr(main.deal_catalog, "load_deals", lambda: deals)
    monkeypatch.setattr(fns, "fns_registry_by_company_id", lambda: registry)
    monkeypatch.setattr(fns, "get_company_profile",
                         lambda cid: {"ind": "Тестовая отрасль"} if cid == "mult-op-target" else None)

    body = client.get("/api/analytics/multiples").json()
    assert body["deals"][0]["multiple"] == 2.0  # 1000/500 — выручка, как и раньше
    op = body["operating_profit"]
    assert op["clean_total"] == 1
    assert [d["id"] for d in op["deals"]] == ["mult-op-deal"]
    assert op["deals"][0]["multiple"] == 10.0  # 1000/100 — операционная прибыль
    assert op["deals"][0]["operating_profit_rub"] == 100_000_000
    assert op["median"] == 10.0


@pytest.mark.usefixtures("fns_clock_2026")
def test_finance_screening_endpoint_returns_latest_non_stale_revenue_per_company(client):
    """Этап 16, П2: /api/finance/screening — массовый company_id -> выручка
    для финансового фильтра ленты. Проверяет три вещи разом: берется ПОСЛЕДНИЙ
    год (не первый попавшийся), устаревшая (за порогом FNS_REPORT_MAX_AGE_YEARS)
    отчетность не участвует, а банк (revenue_rub всегда NULL в его отчете)
    структурно не может попасть в ответ — не нужен отдельный список исключений."""
    _seed_multiples_entity("screen-target-fresh", "7710000401", 2024, 900_000_000)
    _seed_multiples_entity("screen-target-fresh", "7710000401", 2022, 100_000_000)  # старее — не должен победить
    _seed_multiples_entity("screen-target-bank", "7710000402", 2024, None)  # банк: revenue_rub всегда NULL

    body = client.get("/api/finance/screening").json()
    companies = body["companies"]
    assert companies["screen-target-fresh"] == {"year": 2024, "revenue_rub": 900_000_000.0}
    assert "screen-target-bank" not in companies


def test_is_ao_entity_matches_joint_stock_forms_not_ooo():
    """Этап 5, П1''''': критерий, от которого зависит вся честность подписи —
    должен ловить ПАО/АО/ОАО/ЗАО и НЕ ловить ООО/АНО и подобные."""
    from db.models import LegalEntity

    def make(legal_form="", short_name=""):
        return LegalEntity(legal_name="х", legal_form=legal_form, short_name=short_name)

    assert main._is_ao_entity(make(legal_form="Публичное акционерное общество")) is True
    assert main._is_ao_entity(make(short_name='ПАО "Система"')) is True
    assert main._is_ao_entity(make(short_name='АО "Ромашка"')) is True
    assert main._is_ao_entity(make(short_name='ЗАО "Старое"')) is True
    assert main._is_ao_entity(make(legal_form="Общество с ограниченной ответственностью")) is False
    assert main._is_ao_entity(make(short_name='ООО "Тест"')) is False
    assert main._is_ao_entity(make(short_name='АНО "Развитие"')) is False


def test_dedupe_owners_prefers_the_entry_with_inn():
    """Этап 5, П1''''': одно лицо, встреченное дважды в снапшоте (запись с
    ИНН и без — разные блоки исходной выписки ЕГРЮЛ), схлопывается в одну,
    предпочитая запись с ИНН. Порядок первого появления сохраняется."""
    owners = [
        {"name": "Горбатовский Александр Иванович", "inn": None, "share_percent": None},
        {"name": "Евтушенков Владимир Петрович", "inn": None, "share_percent": None},
        {"name": "Горбатовский Александр Иванович", "inn": "772106433971", "share_percent": None},
    ]
    result = main._dedupe_owners(owners)
    assert [o["name"] for o in result] == ["Горбатовский Александр Иванович", "Евтушенков Владимир Петрович"]
    assert result[0]["inn"] == "772106433971"


def _seed_ao_company(company_id: str = "launch-fns-ao"):
    """АО с ОДНИМ снапшотом «current» — учредители при регистрации, ровно
    та форма данных, что реально приходит из ЕГРЮЛ для акционерных обществ
    (реестр акционеров ведет не ФНС — см. _is_ao_entity). Дубль в списке
    (одно лицо, две записи) — воспроизводит находку владельца 23 августа."""
    db = get_session()
    try:
        company = db.get(Company, company_id)
        if not company:
            company = Company(id=company_id, name="Тестовое ПАО", legal_name='ПАО "Тестовое"')
            db.add(company)
            db.flush()
        entity = db.query(LegalEntity).filter_by(inn="7700000199").first()
        if not entity:
            entity = LegalEntity(
                company_id=company_id, legal_name='Публичное акционерное общество "Тестовое"',
                short_name='ПАО "Тестовое"', legal_form="Публичное акционерное общество",
                inn="7700000199", ogrn="1027700000199", status="Действующая",
                match_status=LegalEntityMatchStatus.confirmed, manually_verified=True, is_primary=True,
                fetched_at=datetime.utcnow(), source_updated_at=datetime.utcnow(),
            )
            db.add(entity)
            db.flush()
        else:
            entity.company_id = company_id
            entity.match_status = LegalEntityMatchStatus.confirmed
        if not db.query(OwnershipSnapshot).filter_by(legal_entity_id=entity.id).first():
            snap = OwnershipSnapshot(
                legal_entity_id=entity.id, snapshot_date=date(2002, 11, 11),
                source_kind="current", is_complete=True,
                source_text="Сведения об учредителях",
            )
            db.add(snap); db.flush()
            db.add(OwnershipStake(
                snapshot_id=snap.id, owner_key="founder-no-inn",
                owner_name="Горбатовский Александр Иванович", owner_type="Физическое лицо",
                inn=None, nominal_value_rub=27562,
            ))
            db.add(OwnershipStake(
                snapshot_id=snap.id, owner_key="772106433971",
                owner_name="Горбатовский Александр Иванович", owner_type="Физическое лицо",
                inn="772106433971", nominal_value_rub=27562,
            ))
        db.commit()
        return entity.id
    finally:
        db.close()


def test_ao_ownership_gets_founders_heading_not_current_composition(client):
    """Этап 5, П1''''': для АО снапшот — это не «текущий состав», а
    учредители на момент регистрации. Заголовок и notice обязаны сказать
    это прямо, а дубль (Горбатовский ×2) — схлопнуться в одну запись."""
    _seed_ao_company()
    body = client.get("/api/companies/launch-fns-ao/fns").json()
    ownership = body["entities"][0]["ownership"]
    assert ownership["is_ao"] is True
    assert ownership["heading"] == "Учредители при регистрации"
    assert "не отслеживает акционеров" in ownership["notice"]
    assert len(ownership["current"]) == 1
    assert ownership["current"][0]["inn"] == "772106433971"


def test_ooo_ownership_keeps_current_composition_heading(client):
    """Контрольная проверка того же изменения: ООО не задевается — у него
    ЕГРЮЛ действительно отражает текущий состав, заголовок прежний."""
    _seed_fns_company()
    body = client.get("/api/companies/launch-fns-company/fns").json()
    ownership = body["entities"][0]["ownership"]
    assert ownership.get("is_ao") is False
    assert ownership["heading"] == "Текущий состав"


def test_fns_category_gives_an_honest_reason_instead_of_generic_placeholder(client, monkeypatch):
    """П5 (COMPANY_FINANCE_BRIEF.md): «нашли/не нашли» — не одно состояние.
    Профиль без сопоставленного юрлица, но с решением bank/foreign/state_org
    в реестре, получает СВОЮ причину, а не «еще не сопоставлено» — та фраза
    подразумевает, что сопоставление еще случится, а для банка/иностранца
    оно не случится никогда."""
    import main as main_module

    for decision, expected_snippet in (
        ("bank", "Это банк"),
        ("foreign", "Это иностранная компания"),
        ("state_org", "Это госорган"),
    ):
        monkeypatch.setattr(fns, "fns_registry_by_company_id",
                            lambda d=decision: {"launch-fns-category-test": {"decision": d}})
        body = client.get("/api/companies/launch-fns-category-test/fns").json()
        assert body["available"] is False
        assert body["hidden"] is False
        assert body["category"] == decision
        assert expected_snippet in body["reason"], (decision, body["reason"])


def test_fns_person_and_lot_categories_are_hidden_not_empty(client, monkeypatch):
    """person/lot не бывают финансового блока вовсе — hidden=True, а не
    честное пустое состояние с текстом (родня правилу «вкладка без данных
    не рендерится», не «рендерится приглушенной»)."""
    import main as main_module

    for decision in ("person", "lot"):
        monkeypatch.setattr(fns, "fns_registry_by_company_id",
                            lambda d=decision: {"launch-fns-hidden-test": {"decision": d}})
        body = client.get("/api/companies/launch-fns-hidden-test/fns").json()
        assert body["available"] is False
        assert body["hidden"] is True
        assert body["category"] == decision


def test_fns_profile_without_registry_entry_keeps_the_old_generic_reason(client):
    """Профиль, которого вообще нет в pipeline/fns_registry.py (подавляющее
    большинство базы), не должен внезапно получить category/hidden-эффект —
    старое честное «еще не сопоставлено» остается как было."""
    body = client.get("/api/companies/launch-fns-no-registry-entry-at-all/fns").json()
    assert body["available"] is False
    assert body["hidden"] is False
    assert body["category"] is None
    assert body["reason"] == "Юридическое лицо еще не сопоставлено с ЕГРЮЛ"


def test_fns_category_is_carried_even_when_a_legal_entity_is_already_matched(client, monkeypatch):
    """Этап 6: несколько банков были сопоставлены с ИНН ЕЩЕ ДО того, как для
    них завели решение "bank" в реестре — у них есть LegalEntity(confirmed),
    и ответ идет через ветку `available: True`, которая раньше `category`
    не несла вовсе (только ветка «юрлицо не сопоставлено» ее отдавала).
    Фронтенд не мог отличить банк с пустой отчетностью от обычной компании
    с пустой отчетностью и не мог решить, показывать ли вместо сетки ФНС
    блок Банка России."""
    import main as main_module

    company_id = _seed_fns_company("launch-fns-bank-with-matched-entity")
    monkeypatch.setattr(fns, "fns_registry_by_company_id",
                        lambda: {"launch-fns-bank-with-matched-entity": {"decision": "bank", "cbr_regnum": 1481}})
    body = client.get("/api/companies/launch-fns-bank-with-matched-entity/fns").json()
    assert body["available"] is True
    assert body["category"] == "bank"
    del company_id  # используется только для сида, id профиля не нужен


def test_fns_category_is_none_for_ordinary_company_with_a_matched_entity(client):
    """Санити-проверка на себе: обычная (не банк) компания с сопоставленным
    юрлицом не должна внезапно получить category — иначе тест выше ловил бы
    ложное срабатывание на любом профиле."""
    _seed_fns_company("launch-fns-ordinary-with-matched-entity")
    body = client.get("/api/companies/launch-fns-ordinary-with-matched-entity/fns").json()
    assert body["available"] is True
    assert body.get("category") is None


@pytest.mark.usefixtures("fns_clock_2026")
def test_fns_report_exposes_full_lines_from_raw_lines_json(client):
    """Этап 8, П3-8: `raw_lines_json` УЖЕ хранит полный набор строк с самого
    начала (sync_fns.py сохраняет его как есть) — на экран шла только
    выжимка из 15 полей `BO_LINES`. `_report_payload()` обязан отдавать
    секции `full_lines`, построенные из `raw_lines_json`, а не только их."""
    import json as json_module

    db = get_session()
    try:
        company = db.get(Company, "launch-fns-full-lines")
        if not company:
            company = Company(id="launch-fns-full-lines", name="Компания с полной БФО",
                               legal_name='ООО "Компания с полной БФО"')
            db.add(company)
            db.flush()
        entity = db.query(LegalEntity).filter_by(inn="7700000299").first()
        if not entity:
            entity = LegalEntity(
                company_id="launch-fns-full-lines",
                legal_name='Общество с ограниченной ответственностью "Компания с полной БФО"',
                short_name='ООО "Компания с полной БФО"',
                inn="7700000299", ogrn="1027700000299", kpp="770001299",
                status="Действующая", registration_date=date(2018, 3, 12),
                match_status=LegalEntityMatchStatus.confirmed,
                manually_verified=True, is_primary=True,
                fetched_at=datetime.utcnow(), source_updated_at=datetime.utcnow(),
            )
            db.add(entity)
            db.flush()
        else:
            entity.company_id = "launch-fns-full-lines"
        raw_lines = {"1110": "5000", "1150": "70000", "1100": "75000",
                     "2110": "544580000", "2400": "-11680000"}
        if not db.query(FinancialReport).filter_by(legal_entity_id=entity.id, year=2024).first():
            db.add(FinancialReport(
                legal_entity_id=entity.id, year=2024,
                revenue_rub=544_580_000_000, net_profit_rub=-11_680_000_000,
                raw_lines_json=json_module.dumps(raw_lines, ensure_ascii=False),
            ))
        db.commit()
    finally:
        db.close()

    body = client.get("/api/companies/launch-fns-full-lines/fns").json()
    report = body["entities"][0]["reports"][0]
    assert report["year"] == 2024
    full_lines = report["full_lines"]
    titles = [s["title"] for s in full_lines]
    assert "I. Внеоборотные активы" in titles
    assert "Отчет о финансовых результатах" in titles

    assets = next(s for s in full_lines if s["title"] == "I. Внеоборотные активы")
    rows = {r["code"]: r["value_rub"] for r in assets["rows"]}
    assert rows["1110"] == 5_000_000
    assert rows["1150"] == 70_000_000

    pnl = next(s for s in full_lines if s["title"] == "Отчет о финансовых результатах")
    pnl_rows = {r["code"]: r["value_rub"] for r in pnl["rows"]}
    assert pnl_rows["2110"] == 544_580_000_000
    assert pnl_rows["2400"] == -11_680_000_000, "отрицательная чистая прибыль (убыток) не должна теряться"

    # Коды денежных потоков не задавались вовсе — секции ОДДС отсутствуют,
    # а не рисуются пустыми (родня правилу у банковского баланса).
    assert not any("Денежные потоки" in t for t in titles)


def test_fns_report_full_lines_is_empty_list_without_raw_lines_json(client):
    """Старые записи FinancialReport без raw_lines_json (или пустой JSON) —
    честный пустой список, а не падение эндпоинта."""
    _seed_fns_company("launch-fns-no-raw-lines")
    body = client.get("/api/companies/launch-fns-no-raw-lines/fns").json()
    report = body["entities"][0]["reports"][0]
    assert report["full_lines"] == []


def test_fns_hides_reports_older_than_two_years_on_company_page(client):
    """«Компания сегодня» не должна выглядеть моложе своей отчетности на много
    лет — правило владельца от 18 августа 2026 после жалобы на устаревшие
    2020-2021 годы у банков/АФК «Система». as_of_year (карточка сделки) от
    этого правила не зависит: там нужен именно старый год того периода."""
    company_id = "launch-fns-stale-company"
    this_year = datetime.utcnow().year
    stale_year = this_year - 3  # заведомо старше порога в 2 года
    db = get_session()
    try:
        company = Company(id=company_id, name="Старая отчетность", legal_name='ООО "Старая отчетность"')
        db.add(company); db.flush()
        entity = LegalEntity(
            company_id=company_id, legal_name='ООО "Старая отчетность"', short_name='ООО "Старая отчетность"',
            inn="7700000098", ogrn="1027700000098", status="Действующая",
            match_status=LegalEntityMatchStatus.confirmed, manually_verified=True, is_primary=True,
            fetched_at=datetime.utcnow(), source_updated_at=datetime.utcnow(),
        )
        db.add(entity); db.flush()
        db.add(FinancialReport(legal_entity_id=entity.id, year=stale_year,
                                revenue_rub=500_000_000, net_profit_rub=40_000_000))
        db.commit()
        entity_id = entity.id
    finally:
        db.close()

    body = client.get(f"/api/companies/{company_id}/fns").json()
    entry = body["entities"][0]
    assert entry["reports"] == []
    assert entry["report_years"] == []
    assert entry["stale_latest_year"] == stale_year

    # as_of_year — контекст карточки сделки того же периода: старый год обязан
    # быть виден, правило свежести на историю не распространяется.
    historical = client.get(f"/api/companies/{company_id}/fns?as_of_year={stale_year + 1}").json()
    assert historical["entities"][0]["report_years"] == [stale_year]
    assert historical["entities"][0]["stale_latest_year"] is None

    # Смешанный случай: старый год скрыт, свежий остается и не помечен stale.
    db = get_session()
    try:
        db.add(FinancialReport(legal_entity_id=entity_id, year=this_year - 1,
                                revenue_rub=700_000_000, net_profit_rub=60_000_000))
        db.commit()
    finally:
        db.close()
    mixed = client.get(f"/api/companies/{company_id}/fns").json()
    mixed_entry = mixed["entities"][0]
    assert mixed_entry["report_years"] == [this_year - 1]
    assert mixed_entry["stale_latest_year"] is None


def test_deal_watch_round_trip_and_default_preferences(client):
    assert client.post("/api/deals/g1d36d186/watch").status_code == 401
    _login(client, "watch-launch@firm.ru")
    assert client.get("/api/deals/g1d36d186/watch").json()["watching"] is False
    assert client.post("/api/deals/g1d36d186/watch").json() == {"watching": True}
    assert client.get("/api/deals/g1d36d186/watch").json()["watching"] is True
    listed = client.get("/api/deal-watches").json()
    assert any(row["deal_id"] == "g1d36d186" for row in listed)
    prefs = client.get("/api/notification-preferences").json()
    assert prefs["in_app_enabled"] is True and prefs["weekly_digest"] is True
    assert client.delete("/api/deals/g1d36d186/watch").json() == {"watching": False}


def test_notification_preference_hides_in_app_feed(client):
    user = _login(client, "notify-launch@firm.ru")
    assert client.patch("/api/notification-preferences", json={"in_app_enabled": True}).status_code == 200
    db = get_session()
    try:
        user_db = db.get(User, user.id)
        create_notification(db, user_db, title="Сделка обновлена", body="Получено согласование")
    finally:
        db.close()
    assert any(x["title"] == "Сделка обновлена" for x in client.get("/api/notifications").json())
    assert client.patch("/api/notification-preferences", json={"in_app_enabled": False}).status_code == 200
    assert client.get("/api/notifications").json() == []


def test_email_notifications_unavailable_without_smtp(client, monkeypatch):
    """Без SMTP_HOST на сервере переключатели «почта»/«недельная сводка» не
    должны выглядеть включаемыми — иначе пользователь ставит галочку, а
    письмо никогда не уйдет, и никто об этом не узнает (см. CLAUDE.md про
    честную деградацию вместо тихой имитации успеха)."""
    monkeypatch.delenv("SMTP_HOST", raising=False)
    _login(client, "no-smtp-launch-%s@firm.ru" % uuid.uuid4().hex[:8])
    prefs = client.get("/api/notification-preferences").json()
    assert prefs["email_available"] is False
    r = client.patch("/api/notification-preferences", json={"email_enabled": True})
    assert r.status_code == 400
    # Сводка за неделю с 4 октября 2026 приходит на сайт и в Telegram — почта
    # ей не обязательна, и переключатель больше не заперт.
    r = client.patch("/api/notification-preferences", json={"weekly_digest": False})
    assert r.status_code == 200
    assert client.get("/api/notification-preferences").json()["weekly_digest"] is False


def test_saved_assistant_thread(client, monkeypatch):
    _login(client, "assistant-launch@firm.ru")
    monkeypatch.setenv("YANDEX_API_KEY", "key")
    monkeypatch.setenv("YANDEX_FOLDER_ID", "folder")
    monkeypatch.setattr(assistant, "call_llm", lambda system, user, max_tokens, deadline=None: "Ответ по карточке")
    response = client.post("/api/ask", json={
        "question": "Что важно в этой сделке?", "context": "{}", "mode": "base",
        "context_type": "deal", "context_id": "g1d36d186", "save_thread": True,
    })
    assert response.status_code == 200
    thread_id = response.json()["thread_id"]
    thread = client.get(f"/api/assistant/threads/{thread_id}").json()
    assert thread["context_type"] == "deal" and thread["context_id"] == "g1d36d186"
    assert [m["role"] for m in thread["messages"]] == ["user", "assistant"]


def test_pdf_export_is_open_to_every_signed_in_user_until_the_subscription_exists(client, monkeypatch):
    """Владелец, 3 сентября 2026: «разрешить авторизованным пользователям
    скачивать PDF без платной подписки, пока ее нет»; 5 сентября — «разрешим
    пдф скачивать всем, даже тем, кто не платил»: гостю вход больше не нужен.
    Обе границы из кода не удалены, а выключены флагами: DEAL_EXPORT_GUESTS
    False возвращает гостю 401, DEAL_EXPORT_ALL_FREE False — бесплатному
    тарифу 403, платный получает PDF в любом случае."""
    # Адреса уникальны на прогон: тестовая база (`test_accounts.db`) чистится
    # только модулем test_accounts.py, и одиночный запуск этого файла после
    # него оставлял бы в базе уже зарегистрированный адрес — 400 на входе.
    stamp = uuid.uuid4().hex[:8]
    free_email, paid_email = f"export-free-{stamp}@firm.ru", f"export-paid-{stamp}@firm.ru"
    guest = TestClient(main.app).post("/api/deals/g1d36d186/export", json={})
    assert guest.status_code == 200 and guest.content.startswith(b"%PDF"), "гость скачивает PDF без входа"
    monkeypatch.setattr(site, "DEAL_EXPORT_GUESTS", False)
    assert TestClient(main.app).post("/api/deals/g1d36d186/export", json={}).status_code == 401
    monkeypatch.setattr(site, "DEAL_EXPORT_GUESTS", True)
    _login(client, free_email)
    response = client.post("/api/deals/g1d36d186/export", json={})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content.startswith(b"%PDF")

    monkeypatch.setattr(site, "DEAL_EXPORT_ALL_FREE", False)
    assert client.post("/api/deals/g1d36d186/export", json={}).status_code == 403

    paid_client = TestClient(main.app)
    _login(paid_client, paid_email)
    db = get_session()
    try:
        user = db.query(User).filter_by(email=paid_email).one()
        user.tier = UserTier.paid
        db.commit()
    finally:
        db.close()
    response = paid_client.post("/api/deals/g1d36d186/export", json={})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content.startswith(b"%PDF")


def test_webinars_endpoint_only_returns_published(client):
    db = get_session()
    try:
        if not db.query(Webinar).filter_by(title="Разбор M&A").first():
            db.add(Webinar(title="Разбор M&A", summary="Практический вебинар", published=True))
            db.add(Webinar(title="Черновик", published=False))
            db.commit()
    finally:
        db.close()
    rows = client.get("/api/webinars").json()
    assert any(x["title"] == "Разбор M&A" for x in rows)
    assert all(x["title"] != "Черновик" for x in rows)


def test_launch_ui_contains_requested_changes():
    html = Path("static/index.html").read_text(encoding="utf-8")
    # 19 сентября 2026 текст формы «Написать нам» переписан целиком (владелец:
    # «надо этот ужасный вординг поправить»), и прежняя пара «если возможно» /
    # не «если уместно» отпала вместе с самой фразой. Смысл проверки тот же:
    # просьба приложить ссылку сформулирована по-человечески, а не канцелярски.
    assert "Если знаете источник" in html
    assert "если уместно" not in html.lower()
    assert "при необходимости приложите" not in html.lower()
    # И главное, что было не так в подвале: приглашение сообщить об ошибке не
    # должно начинаться с вопроса «вы юридическая фирма или инвестбанк?» —
    # обычный читатель понимал его как «это не для меня».
    assert "Нашли ошибку?" in html
    assert "юридическая фирма, инвестбанк" not in html
    assert "у 180 сделок известно" not in html
    assert "#/materials" in html and "Материалы" in html
    assert 'page==="materials"||page==="webinars"' in html  # старая ссылка #/webinars не должна биться
    # Фильтр по категории консультанта СНЯТ 4 августа вместе с самими
    # категориями: «С-hi», «К-hi», «mid» — внутренняя разметка, ничем не
    # подтвержденная, и фильтровать по признаку, которого нигде не видно,
    # нельзя. Проверяем обратное тому, что проверялось раньше, — иначе тест
    # держал бы вернувшийся селект.
    assert 'id="selagroup"' not in html, "селект категорий вернулся в разметку"
    assert "advisor-card" in html and "@media(max-width:760px)" in html
    assert "Подписаться на обновления" in html
    assert "Скачать PDF" in html and "Скопировать ссылку" in html
    assert "navigator.share" in html
    assert "fnsChart" in html and "as_of_year" in html
    # Вкладки блока ФНС с 3 сентября 2026 собираются из списка, а не написаны
    # разметкой поштучно: у банка их три (ЕГРЮЛ/Участники/Изменения), у обычной
    # компании пять. Проверяем сам список, а не исчезнувший литерал в HTML.
    assert '["ownership","Участники"]' in html and "ownershipHtml" in html
    assert 'data-fnstab="${k}"' in html
    assert "Связи по сделкам" not in html and "companyRelationshipHtml" not in html
    assert "<h2>Другие сделки" in html and "openCompanyDealsDialog" in html
    assert "Подробные карточки" not in html and "Также упомина" not in html
    assert "Сравнение компаний" in html and "Добавить к сравнению" in html
    assert "#/compare" in html and "compare-grid" in html and "data-co-compare" in html
    assert 'id="savefeed"' in html and "Подборка сохранена" in html
    assert "Сделки на российском рынке" in html
    assert "Российский рынок сделок" not in html
    assert "Инвестиции и рынок ЦБ" not in html
    assert "Искусственный интеллект" in html
    assert "Этапы по публичным источникам." in html
    assert '<span class="chev">⌄</span>' not in html and '<svg class="chev"' in html
    assert "https://300.pravo.ru/" not in html
    # Рейтингов на сайте нет; одно исключение — страница White Square по согласованному
    # с фирмой макету (владелец, 16 ноября 2026; docs/site_firm_pages.md).
    assert html.count("Право-300") == 1 and 'ratings:[["Право-300"' in html
    assert "saveThread:true" in html
    assert "КОМПАС.</span>" not in html
    assert html.count('data-r="advisors"') == 2  # шапка и нижняя панель на телефоне (27 октября 2026)


def test_fns_normalizers_convert_source_units_and_fields():
    from fns_client import normalize_bo, normalize_egr, normalize_search_results

    search = normalize_search_results({"items": [{"ЮЛ": {
        "ИНН": "7700000001", "ОГРН": "1027700000001",
        "НаимСокрЮЛ": 'ООО "Альфа"', "НаимПолнЮЛ": 'Общество с ограниченной ответственностью "Альфа"',
        "Статус": "Действующая", "АдресПолн": "Москва",
    }}]})
    assert search[0]["inn"] == "7700000001" and search[0]["legal_name"].startswith("Общество")

    egr = normalize_egr({"items": [{"ЮЛ": {
        "ИНН": "7700000001", "ОГРН": "1027700000001", "КПП": "770001001",
        "НаимСокрЮЛ": 'ООО "Альфа"', "Статус": "Действующая",
        "ОснВидДеят": {"Код": "62.01", "Текст": "Разработка программного обеспечения"},
    }}]})
    assert egr["kpp"] == "770001001" and egr["okved_code"] == "62.01"

    reports = normalize_bo({"7700000001": {"2025": {
        "2110": "1500000", "2400": "210000", "1600": "2300000",
        "1300": "900000", "1410": "100000", "1510": "50000",
    }}}, "7700000001")
    assert reports[0]["revenue_rub"] == 1_500_000_000
    assert reports[0]["borrowings_rub"] == 150_000_000


def test_fns_stat_summary_shows_only_purchased_methods_with_remaining_and_period():
    """23 августа 2026: /api/stat открыл, что лимиты тарифа ПО-МЕТОДНЫЕ, не
    общие «3000 на все» — и что для bo/egr/changes/vyp тип лимита «по
    организациям» (повторный запрос той же организации в течение года
    бесплатен). Сводка должна называть каждый реально используемый метод
    (не весь список из ответа — там есть неиспользуемые check/fl_status и
    т.п.) и не показывать метод, которого нет в тарифе (Лимит=0, как
    bo_file — он и стал причиной сломанной кнопки на карточке компании)."""
    from fns_client import format_stat_summary

    stat = {
        "ДатаНач": "2026-08-17 00:00:00", "ДатаОконч": "2027-08-17 00:00:00",
        "Методы": {
            "search": {"Лимит": "3000", "ТипЛимита": "по запросам", "Истрачено": "482"},
            "bo": {"Лимит": "3000", "ТипЛимита": "по организациям", "Истрачено": "164"},
            "bo_file": {"Лимит": "0", "ТипЛимита": "по запросам", "Истрачено": "0"},
            "fl_status": {"Лимит": "0", "ТипЛимита": "по запросам", "Истрачено": "0"},
        },
    }
    line = format_stat_summary(stat)
    assert "search 482/3000" in line
    assert "bo 164/3000" in line
    assert "bo_file" not in line          # не куплен в тарифе — не показываем как остаток
    assert "fl_status" not in line        # не используется проектом — не шумим им
    assert "2027-08-17" in line


def test_company_finance_tab_never_links_to_the_unpurchased_bo_file_download():
    """23 августа 2026: кнопка «Скачать полную отчетность» вела на метод
    bo_file, которого нет в тарифе (Лимит=0 по /api/stat) — живой клик на
    любом из 150 подтвержденных профилей получал 403 и сырой JSON вместо
    файла. Кнопку сняли; выписка ЕГРЮЛ (метод vyp, он куплен и проверен
    живым запросом) остается."""
    src = Path("static/index.html").read_text(encoding="utf-8")
    assert "fns/bo/${" not in src, "ссылка на bo_file-скачивание не должна вернуться на карточку"
    assert "fns/extract?" in src, "рабочая выписка ЕГРЮЛ должна остаться"


def test_fns_seed_dry_run_does_not_write():
    from pipeline.sync_fns import seed_companies
    db = get_session()
    try:
        before = db.query(Company).count()
        expected = seed_companies(db, dry_run=True)
        after = db.query(Company).count()
        assert expected > 1800
        assert before == after
    finally:
        db.close()


def test_fns_catalog_exposes_lot_flag_and_deal_count_for_quota_priority():
    """Годовая квота ФНС — 3000 запросов на метод, профилей — почти 1900:
    `--limit` при первом прогоне обязан брать самые важные компании, а не
    первые по порядку файла, и не тратить запрос на `lot` (несколько юрлиц
    под одним именем сделки, ЕГРЮЛ по нему не найти)."""
    from company_catalog import load_company_catalog
    catalog = load_company_catalog()
    assert sum(1 for c in catalog.values() if c.get("lot")) > 10
    by_deals = sorted(catalog.values(), key=lambda c: c.get("deal_count", 0), reverse=True)
    assert by_deals[0]["deal_count"] >= by_deals[-1]["deal_count"]
    assert by_deals[0]["deal_count"] > 5, "самая частая сторона базы обязана иметь много сделок"


def test_fns_match_priority_skips_lots_and_orders_by_deal_count(monkeypatch):
    from pipeline import sync_fns

    fake_catalog = {
        "quiet": {"id": "quiet", "name": "Тихая компания", "lot": False, "deal_count": 1},
        "loud": {"id": "loud", "name": "Громкая компания", "lot": False, "deal_count": 9},
        "bundle": {"id": "bundle", "name": "Компания А и Компания Б", "lot": True, "deal_count": 4},
    }
    monkeypatch.setattr(sync_fns, "load_company_catalog", lambda: fake_catalog)

    seen_order = []

    class FakeClient:
        def search(self, name, **kw):
            seen_order.append(name)
            return {"items": []}

    db = get_session()
    try:
        sync_fns.match_companies(db, FakeClient(), auto_confirm=False, dry_run=True)
    finally:
        db.close()
    assert seen_order == ["Громкая компания", "Тихая компания"], (
        "громкая (deal_count выше) идет первой, тихий лот вообще не запрашивается")


def test_fns_confirm_by_inn_never_calls_search(monkeypatch):
    """Ручной посев по уже проверенному ИНН (fns_seed_top_companies.py) не
    должен тратить `search` вовсе — только `egr`, иначе экономия смысла не
    имеет: узнавать компанию, которую мы и так знаем по номеру, поиском по
    имени — тот же лишний запрос, которого этот путь и призван избежать."""
    from pipeline.sync_fns import confirm_by_inn

    calls = {"search": 0, "egr": 0}

    class FakeClient:
        def search(self, *a, **kw):
            calls["search"] += 1
            return {"items": []}

        def egr(self, inn):
            calls["egr"] += 1
            return {"items": [{"ЮЛ": {
                "ИНН": inn, "ОГРН": "1027700000001",
                "НаимСокрЮЛ": 'ООО "Тест"', "Статус": "Действующая",
            }}]}

    db = get_session()
    try:
        if not db.get(Company, "confirm-by-inn-test"):
            db.add(Company(id="confirm-by-inn-test", name="Компания для теста ИНН"))
            db.flush(); db.commit()
        confirm_by_inn(db, FakeClient(), "confirm-by-inn-test", "7700000001", dry_run=True)
    finally:
        db.close()
    assert calls == {"search": 0, "egr": 1}


def test_fns_registry_inn_change_makes_the_new_entity_primary(monkeypatch):
    """Смена ИНН в реестре (Яндекс: ООО → МКПАО, 8 октября 2026): новое юрлицо
    становится основным, старое остается вторым подтвержденным, а следующий
    прогон не подтверждает его заново (ищет юрлицо по ИНН реестра)."""
    from pipeline import sync_fns

    cid = "registry-inn-change-test"
    registry = [{"company_id": cid, "decision": "confirmed", "inn": "7700000066",
                 "reason": "тест", "date": "2026-08-22"}]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", registry)

    class FakeClient:
        def egr(self, inn):
            return {"items": [{"ЮЛ": {"ИНН": inn, "ОГРН": "10277" + inn[-5:] + "00",
                                      "НаимСокрЮЛ": 'ЮЛ %s' % inn, "Статус": "Действующая"}}]}

        def bo(self, inn):
            return {inn: {"2025": {"2110": "1000000"}}}

        def changes(self, inn):
            return {"items": []}

    db = get_session()
    try:
        if not db.get(Company, cid):
            db.add(Company(id=cid, name="Смена ИНН")); db.commit()
        for row in db.query(LegalEntity).filter_by(company_id=cid).all():
            db.delete(row)
        db.commit()
        sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
        registry[0]["inn"] = "7700000077"
        sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
        rows = {e.inn: e for e in db.query(LegalEntity).filter_by(company_id=cid).all()}
        assert set(rows) == {"7700000066", "7700000077"}, rows
        assert rows["7700000077"].is_primary and not rows["7700000066"].is_primary
        assert rows["7700000066"].match_status == LegalEntityMatchStatus.confirmed
        stats = sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
        assert stats.get("confirmed_now", 0) == 0 and stats.get("skipped_fresh") == 1, stats
        assert sync_fns.registry_backlog(db) == 0
    finally:
        db.close()


def test_fns_sync_from_registry_confirms_syncs_and_skips_when_fresh(monkeypatch):
    """pipeline/COMPANY_FINANCE_BRIEF.md, П2: --from-registry применяет
    суждение из pipeline/fns_registry.py (кто есть кто) без единого search —
    только egr/bo/changes по уже известному ИНН, и не тратит их повторно,
    пока данные не устарели (REGISTRY_SYNC_STALE_DAYS)."""
    from pipeline import sync_fns

    fake_registry = [
        {"company_id": "registry-sync-test", "decision": "confirmed", "inn": "7700000055",
         "reason": "тест", "date": "2026-08-22"},
        {"company_id": "registry-sync-bank-test", "decision": "bank", "inn": None,
         "reason": "тест — банк, из ФНС не берем", "date": "2026-08-22"},
    ]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", fake_registry)

    calls = {"egr": 0, "bo": 0, "changes": 0}

    class FakeClient:
        def egr(self, inn):
            calls["egr"] += 1
            return {"items": [{"ЮЛ": {
                "ИНН": inn, "ОГРН": "1027700000055",
                "НаимСокрЮЛ": 'ООО "Реестр-Тест"', "Статус": "Действующая",
            }}]}

        def bo(self, inn):
            calls["bo"] += 1
            return {inn: {"2025": {"2110": "1000000"}}}

        def changes(self, inn):
            calls["changes"] += 1
            return {"items": []}

    db = get_session()
    try:
        if not db.get(Company, "registry-sync-test"):
            db.add(Company(id="registry-sync-test", name="Реестр-Тест"))
            db.flush(); db.commit()
        # Идемпотентная подготовка: тесты этого файла делят одну dev-базу
        # между прогонами (тот же прием, что у соседнего теста про limit) —
        # если сделка уже подтверждена и свежа с прошлого прогона, первый
        # вызов ниже увидел бы skipped_fresh вместо confirmed_now/synced.
        leftover = db.query(LegalEntity).filter_by(company_id="registry-sync-test").one_or_none()
        if leftover is not None:
            db.delete(leftover)
            db.commit()

        stats = sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
        assert stats == {"confirmed_now": 1, "synced": 1, "skipped_fresh": 0, "errors": 0, "requests": 3,
                          "revoked": 0}
        assert calls == {"egr": 2, "bo": 1, "changes": 1}  # confirm_by_inn + sync_entity оба читают egr

        entity = db.query(LegalEntity).filter_by(company_id="registry-sync-test").one()
        assert entity.inn == "7700000055"
        assert entity.match_status == LegalEntityMatchStatus.confirmed
        report = db.query(FinancialReport).filter_by(legal_entity_id=entity.id).one()
        assert report.revenue_rub == 1_000_000_000

        # Второй прогон — данные свежие, ни одного запроса.
        calls_before = dict(calls)
        stats2 = sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
        assert stats2 == {"confirmed_now": 0, "synced": 0, "skipped_fresh": 1, "errors": 0, "requests": 0,
                           "revoked": 0}
        assert calls == calls_before

        # --force игнорирует свежесть.
        stats3 = sync_fns.sync_from_registry(db, FakeClient(), dry_run=False, force=True)
        assert stats3["synced"] == 1
        assert calls["bo"] == 2
    finally:
        db.close()


def test_fns_sync_from_registry_revokes_entities_whose_decision_changed(monkeypatch):
    """28 августа 2026: gf0a760bf/gcbf833da — реестр по ошибке подтвердил ИНН
    предмета сделки профилю покупателя; правка decision (confirmed -> no_match)
    в git-файле сама по себе не убирает уже синхронизированную строку БД —
    sync_from_registry читает только ТЕКУЩИЙ confirmed-список и молча не
    замечает, что company_id из него исчез. `revoke_stale_confirmations()`
    обязана снять именно такую строку — и ТОЛЬКО такую: запись, о которой
    текущий реестр молчит вовсе (ее нет в фиктивном реестре ниже совсем),
    трогать нельзя — иначе прогон на общей dev-базе стирал бы confirmed-
    строки ДРУГИХ тестов, для которых этот фиктивный реестр их не упоминает."""
    from pipeline import sync_fns

    fake_registry = [
        {"company_id": "revoke-still-confirmed", "decision": "confirmed", "inn": "7700000301",
         "reason": "т", "date": "2026-08-28"},
        {"company_id": "revoke-now-no-match", "decision": "no_match", "inn": None,
         "reason": "решение сменилось: confirmed -> no_match", "date": "2026-08-28"},
    ]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", fake_registry)

    db = get_session()
    try:
        ids = ("revoke-still-confirmed", "revoke-now-no-match", "revoke-unmentioned-by-this-registry")
        for cid in ids:
            if not db.get(Company, cid):
                db.add(Company(id=cid, name=cid))
        db.flush()

        entity_id = {}
        for i, cid in enumerate(ids):
            existing = db.query(LegalEntity).filter_by(company_id=cid).one_or_none()
            if existing is not None:
                db.delete(existing)
                db.flush()
            entity = LegalEntity(company_id=cid, inn="77000003%02d" % (i + 1), legal_name="Тест",
                                  match_status=LegalEntityMatchStatus.confirmed,
                                  fetched_at=datetime.utcnow())
            db.add(entity)
            db.flush()
            db.add(FinancialReport(legal_entity_id=entity.id, year=2025, revenue_rub=1))
            entity_id[cid] = entity.id
        db.commit()

        removed = sync_fns.revoke_stale_confirmations(db)
        assert removed == 1, "снять обязана ровно ту строку, чье решение явно сменилось"

        assert db.get(LegalEntity, entity_id["revoke-still-confirmed"]) is not None
        assert db.get(LegalEntity, entity_id["revoke-now-no-match"]) is None
        assert db.get(LegalEntity, entity_id["revoke-unmentioned-by-this-registry"]) is not None, (
            "запись, которой в ТЕКУЩЕМ реестре просто нет, — не то же самое, что "
            "«решение сменилось», и удаляться не должна")

        # Каскад: отчет удаленной строки не осиротел, а исчез вместе с ней.
        assert db.query(FinancialReport).filter_by(
            legal_entity_id=entity_id["revoke-now-no-match"]).count() == 0
    finally:
        db.close()


def test_fns_sync_from_registry_limit_counts_real_work_not_list_position(monkeypatch):
    """23 августа 2026: `limit` считался срезом списка ДО проверки
    свежести (`confirmed[:limit]`) — стартовый скан прода с limit=30
    навсегда перерабатывал первые 30 строк реестра, которые почти всегда
    уже свежие (skipped_fresh), а партии 2 и дальше не доезжали до прода
    НИ ОДНИМ следующим деплоем. `limit` обязан быть потолком РЕАЛЬНОЙ
    работы: уже свежие записи впереди списка не должны отбирать бюджет у
    новых записей позади него."""
    from pipeline import sync_fns

    # Свежие строки датированы ПОЗЖЕ нуждающихся в работе: с 5 сентября 2026
    # реестр обходится от новых строк к старым, и именно новые-но-свежие
    # строки должны стоять впереди, чтобы проверка осталась про то же самое.
    fake_registry = [
        {"company_id": "already-fresh-1", "decision": "confirmed", "inn": "7700000101",
         "reason": "т", "date": "2026-08-24"},
        {"company_id": "already-fresh-2", "decision": "confirmed", "inn": "7700000102",
         "reason": "т", "date": "2026-08-24"},
        {"company_id": "already-fresh-3", "decision": "confirmed", "inn": "7700000103",
         "reason": "т", "date": "2026-08-24"},
        {"company_id": "needs-work-1", "decision": "confirmed", "inn": "7700000201",
         "reason": "т", "date": "2026-08-23"},
        {"company_id": "needs-work-2", "decision": "confirmed", "inn": "7700000202",
         "reason": "т", "date": "2026-08-23"},
    ]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", fake_registry)

    class FakeClient:
        def egr(self, inn):
            return {"items": [{"ЮЛ": {
                "ИНН": inn, "ОГРН": "10277" + inn[-8:],
                "НаимСокрЮЛ": 'ООО "Тест"', "Статус": "Действующая",
            }}]}

        def bo(self, inn):
            return {inn: {"2025": {"2110": "1000000"}}}

        def changes(self, inn):
            return {"items": []}

    db = get_session()
    try:
        # Идемпотентная подготовка (тесты этого файла делят одну dev-базу
        # между прогонами — тот же прием, что уже используется соседним
        # тестом sync_from_registry чуть выше).
        for row in fake_registry[:3]:
            cid, inn = row["company_id"], row["inn"]
            if not db.get(Company, cid):
                db.add(Company(id=cid, name=cid))
                db.flush()
            entity = db.query(LegalEntity).filter_by(company_id=cid).one_or_none()
            if entity is None:
                db.add(LegalEntity(company_id=cid, inn=inn, legal_name="Тест",
                                   match_status=LegalEntityMatchStatus.confirmed,
                                   fetched_at=datetime.utcnow()))
            else:
                entity.inn = inn
                entity.match_status = LegalEntityMatchStatus.confirmed
                entity.fetched_at = datetime.utcnow()
        db.commit()
        for row in fake_registry[3:]:
            if not db.get(Company, row["company_id"]):
                db.add(Company(id=row["company_id"], name=row["company_id"]))
        db.commit()
        # Записи «нужна работа» должны реально нуждаться в ней — снять
        # подтверждение, если тест уже когда-то прошел на этой же базе.
        for row in fake_registry[3:]:
            leftover = db.query(LegalEntity).filter_by(company_id=row["company_id"]).one_or_none()
            if leftover is not None:
                db.delete(leftover)
        db.commit()

        stats = sync_fns.sync_from_registry(db, FakeClient(), limit=2, dry_run=False)
        assert stats["skipped_fresh"] == 3, "три уже свежие записи впереди списка должны быть пропущены"
        assert stats["confirmed_now"] == 2, "limit=2 обязан достаться НОВЫМ записям, а не быть исчерпан свежими"
        for cid in ("needs-work-1", "needs-work-2"):
            entity = db.query(LegalEntity).filter_by(company_id=cid).one()
            assert entity.match_status == LegalEntityMatchStatus.confirmed
    finally:
        db.close()


def test_fns_requests_today_sums_only_todays_runs():
    """Этап 3, П5''': `_fns_requests_today()` — сумма `requests` из
    FnsSyncRun за текущие сутки UTC. Вчерашний прогон не должен считаться —
    иначе потолок никогда бы не сбрасывался. Тестовая dev-база общая между
    прогонами этого файла (тот же прием, что у соседних тестов), поэтому
    сравниваем ДО/ПОСЛЕ вставки, а не абсолютное число."""
    import json as _json
    from datetime import timedelta as _timedelta
    db = get_session()
    try:
        before = main._fns_requests_today(db)
        today = datetime.utcnow()
        yesterday = today - _timedelta(days=1)
        db.add(FnsSyncRun(started_at=today, mode="startup",
                          details_json=_json.dumps({"requests": 40})))
        db.add(FnsSyncRun(started_at=yesterday, mode="startup",
                          details_json=_json.dumps({"requests": 999})))
        db.commit()
        after = main._fns_requests_today(db)
        assert after == before + 40, "только сегодняшняя запись (40) обязана войти в сумму, не вчерашняя (999)"
    finally:
        db.close()


def test_fns_sync_once_skips_when_daily_cap_already_reached(monkeypatch):
    """Не от нехватки квоты, а от петли/бага (докстрока FNS_DAILY_REQUEST_CAP
    в main.py): достигнутый дневной потолок останавливает докачку целиком —
    ни один живой запрос к api-fns.ru в этом старте не уходит. Бэклог реестра
    зафиксирован маленьким (`registry_backlog` замокан на 0), чтобы сработал
    ИМЕННО обычный потолок, а не самонастраивающийся повышенный (Этап 13,
    П1) — тот проверяется отдельным тестом ниже."""
    import json as _json
    from pipeline import sync_fns
    monkeypatch.setattr(fns, "FNS_DAILY_REQUEST_CAP", 50)
    monkeypatch.setattr(sync_fns, "registry_backlog", lambda db: 0)
    db = get_session()
    try:
        db.add(FnsSyncRun(started_at=datetime.utcnow(), mode="startup",
                          details_json=_json.dumps({"requests": 50})))
        db.commit()

        def _boom(*a, **kw):
            raise AssertionError("sync_from_registry не должен вызываться при достигнутом потолке")
        monkeypatch.setattr(sync_fns, "sync_from_registry", _boom)

        result = main._fns_sync_once(db)
        assert result is None, "при достигнутом потолке функция обязана вернуть None, не пытаться синковать"
    finally:
        db.close()


def test_fns_sync_once_uses_high_cap_when_registry_backlog_is_large(monkeypatch):
    # conftest гасит боевой API_FNS_KEY; клиенту нужен хоть какой-то ключ, сеть здесь подменена
    monkeypatch.setenv("API_FNS_KEY", "test-key")
    """Этап 13, П1: большой бэклог реестра (кампания самопроверки ИНН
    подтвердила разом сотни новых строк) обязан временно поднять дневной
    потолок — иначе догон витрины растягивается на недели деплоев.

    `_fns_requests_today` замокана на фиксированное число, а не измерена
    через реальные строки FnsSyncRun: тестовая dev-база общая между
    прогонами (см. соседние тесты), и за день десятков прогонов этого же
    файла реальная сумма «сегодня» непредсказуема — абсолютная вставка
    могла бы случайно перевалить и через повышенный потолок тоже,
    сделав тест то зеленым, то красным в зависимости от того, сколько
    раз файл уже прогоняли сегодня."""
    from pipeline import sync_fns
    monkeypatch.setattr(fns, "FNS_DAILY_REQUEST_CAP", 50)
    monkeypatch.setattr(fns, "FNS_DAILY_REQUEST_CAP_HIGH", 300)
    monkeypatch.setattr(fns, "FNS_BACKLOG_THRESHOLD_FOR_HIGH_CAP", 120)
    monkeypatch.setattr(fns, "_fns_requests_today", lambda db: 100)
    monkeypatch.setattr(sync_fns, "registry_backlog", lambda db: 500)
    fake_stats = {"confirmed_now": 1, "synced": 0, "skipped_fresh": 0, "errors": 0, "requests": 1}
    monkeypatch.setattr(sync_fns, "sync_from_registry", lambda db, client, limit=None: fake_stats)
    db = get_session()
    try:
        # used_today=100 — между обычным (50) и повышенным (300) потолками:
        # синк обязан пойти именно потому, что сработал повышенный потолок.
        result = main._fns_sync_once(db)
        assert result == fake_stats, "при большом бэклоге обязан сработать повышенный потолок, а не обычный"
    finally:
        db.close()


def test_fns_sync_once_records_a_run_that_counts_toward_the_cap(monkeypatch):
    # conftest гасит боевой API_FNS_KEY; клиенту нужен хоть какой-то ключ, сеть здесь подменена
    monkeypatch.setenv("API_FNS_KEY", "test-key")
    """Успешная попытка обязана оставить след в FnsSyncRun — иначе следующий
    рестарт того же дня не увидит уже потраченные запросы и потолок не
    сработает вовсе."""
    monkeypatch.setattr(fns, "FNS_DAILY_REQUEST_CAP", 200)
    fake_stats = {"confirmed_now": 1, "synced": 2, "skipped_fresh": 3, "errors": 0, "requests": 7}
    from pipeline import sync_fns
    monkeypatch.setattr(sync_fns, "sync_from_registry", lambda db, client, limit=None: fake_stats)

    db = get_session()
    try:
        before = main._fns_requests_today(db)
        result = main._fns_sync_once(db)
        assert result == fake_stats
        after = main._fns_requests_today(db)
        assert after == before + 7, "новый прогон обязан прибавиться к дневной сумме"
        run = db.query(FnsSyncRun).filter_by(mode="startup").order_by(FnsSyncRun.id.desc()).first()
        assert run is not None and run.matched == 3 and run.errors == 0
    finally:
        db.close()


def test_fns_sync_from_registry_ignores_non_confirmed_decisions(monkeypatch):
    """bank/foreign/state_org/person/lot/no_match/brand_needs_inn не несут
    подтвержденного ИНН для ФНС — --from-registry обязан их пропускать, а не
    падать на отсутствующем inn."""
    from pipeline import sync_fns

    fake_registry = [
        {"company_id": "x", "decision": "bank", "inn": None, "reason": "т", "date": "2026-08-22"},
        {"company_id": "y", "decision": "foreign", "inn": None, "reason": "т", "date": "2026-08-22"},
        {"company_id": "z", "decision": "no_match", "inn": None, "reason": "т", "date": "2026-08-22"},
    ]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", fake_registry)

    class FakeClient:
        def egr(self, inn):
            raise AssertionError("не должно вызываться для не-confirmed решений")

    db = get_session()
    try:
        stats = sync_fns.sync_from_registry(db, FakeClient(), dry_run=False)
    finally:
        db.close()
    assert stats == {"confirmed_now": 0, "synced": 0, "skipped_fresh": 0, "errors": 0, "requests": 0,
                      "revoked": 0}


def test_fns_queue_clean_query_name_strips_only_our_own_trailing_disambiguator():
    """23 августа 2026: профиль «Кама» (Атом) заведен под этим именем именно
    чтобы не совпасть по транслитерационному ключу с профилем ЦБК «Кама»
    (см. CLAUDE.md) — но «(Атом)» это НАША пометка, не часть юрлица, и с ней
    поиск ФНС не найдет ничего. Скобки внутри самого названия (редкость, но
    бывает) не должны обрезаться — паттерн якорен строго на конец строки."""
    from pipeline.fns_unresolved_queue import clean_query_name

    assert clean_query_name("«Кама» (Атом)") == "«Кама»"
    assert clean_query_name("Ильинская больница") == "Ильинская больница"
    assert clean_query_name("ООО «Ромашка (Юг)» (актив)") == 'ООО «Ромашка (Юг)»'


def test_fns_queue_unresolved_companies_sorted_by_freshest_deal_and_skips_covered():
    """П2''/П3'' брифа: очередь — свежие сделки первыми, не по числу сделок.
    Профиль уже в реестре, профиль-лот и подозреваемый профиль-близнец в
    очередь не попадают — им нечего делать среди кандидатов на поиск."""
    from pipeline.fns_unresolved_queue import unresolved_companies

    base = {
        "companies": {
            "cid-old": {"name": "Старая компания"},
            "cid-new": {"name": "Новая компания"},
            "cid-covered": {"name": "Уже в реестре"},
            "cid-lot": {"name": "Лот из двух юрлиц", "lot": True},
            "cid-twin": {"name": "Подозреваемый близнец"},
        },
        "deals": [
            {"buyer": "cid-old", "date": "2020-01-01"},
            {"target": "cid-new", "date": "2026-08-01"},
            {"seller_id": "cid-covered", "date": "2026-08-10"},
            {"buyer": "cid-lot", "date": "2026-08-10"},
            {"target": "cid-twin", "date": "2026-08-10"},
        ],
    }
    registry_idx = {"cid-covered": {"decision": "confirmed"}}
    rows = unresolved_companies(base, registry_idx, exclude={"cid-twin"})
    ids = [r[0] for r in rows]
    assert ids == ["cid-new", "cid-old"]  # свежая сделка (2026) раньше старой (2020)
    assert "cid-covered" not in ids and "cid-lot" not in ids and "cid-twin" not in ids


def test_fns_queue_attempt_single_exact_match_requires_uniqueness_and_active_status(monkeypatch):
    """Механика этого шага НАРОЧНО у́же, чем match_companies(auto_confirm=True)
    (0.965 похожести имени без ОКВЭД/региона — на «Арнест» вернул 10
    кандидатов без сигнала, какой из них главный, см. докстринг скрипта):
    подтверждает только когда после поиска остается РОВНО один действующий
    результат с точным (не похожим) именем. Два действующих тезки или один
    ликвидированный результат — не подтверждение.

    Бесплатный ЕГРЮЛ (первый шаг, см. `attempt_public_egrul_match`) здесь
    отключен монкипатчем — этот тест проверяет ВТОРОЙ, платный шаг, а не
    делает живой запрос к egrul.nalog.ru."""
    import pipeline.fns_unresolved_queue as uq_mod
    from pipeline.fns_unresolved_queue import attempt_single_exact_match

    monkeypatch.setattr(uq_mod, "attempt_public_egrul_match", lambda name, http_client=None: None)

    class OneExactMatch:
        def search(self, q):
            return {"items": [{"ЮЛ": {
                "ИНН": "7700000010", "НаимСокрЮЛ": 'ООО "Тестовая Компания"',
                "Статус": "Действующее",
            }}]}

    hit = attempt_single_exact_match(OneExactMatch(), "Тестовая компания")
    assert hit == ("7700000010", 'ООО "Тестовая Компания"')

    class TwoHomonyms:
        def search(self, q):
            return {"items": [
                {"ЮЛ": {"ИНН": "7700000011", "НаимСокрЮЛ": 'ООО "Тестовая Компания"', "Статус": "Действующее"}},
                {"ЮЛ": {"ИНН": "7700000012", "НаимСокрЮЛ": 'ООО "Тестовая Компания"', "Статус": "Действующее"}},
            ]}

    assert attempt_single_exact_match(TwoHomonyms(), "Тестовая компания") is None

    class OnlyLiquidated:
        def search(self, q):
            return {"items": [{"ЮЛ": {
                "ИНН": "7700000013", "НаимСокрЮЛ": 'ООО "Тестовая Компания"',
                "Статус": "Находится в стадии ликвидации",
            }}]}

    assert attempt_single_exact_match(OnlyLiquidated(), "Тестовая компания") is None


def test_fns_queue_attempt_single_exact_match_propagates_api_errors(monkeypatch):
    """Этап 13, П4: ошибка `search` (сеть, ключ, исчерпанная годовая квота)
    больше НЕ проглатывается внутри функции и не превращается в None —
    иначе она неотличима от честного «совпадений не найдено», и весь
    прогон при отказавшем API выглядел бы как «спросили, ничего не
    нашли», а не как «вопрос вообще не дошел до ФНС». Ошибку теперь
    считает и решает, что с ней делать, вызывающий (`main()`).

    Бесплатный ЕГРЮЛ отключен монкипатчем — тест проверяет платный шаг."""
    import pipeline.fns_unresolved_queue as uq_mod
    from fns_client import ApiFnsError
    from pipeline.fns_unresolved_queue import attempt_single_exact_match

    monkeypatch.setattr(uq_mod, "attempt_public_egrul_match", lambda name, http_client=None: None)

    class AlwaysFails:
        def search(self, q):
            raise ApiFnsError("квота исчерпана (тест)")

    with pytest.raises(ApiFnsError):
        attempt_single_exact_match(AlwaysFails(), "Тестовая компания")


class _FakeEgrulResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("тестовая ошибка HTTP %d" % self.status_code)

    def json(self):
        return self._body


class _FakeEgrulClient:
    """Подменяет httpx.Client целиком: `post` кладет заявку, `get` отдает
    результат сразу (без реального асинхронного ожидания egrul.nalog.ru)."""

    def __init__(self, rows):
        self._rows = rows

    def post(self, url, data=None):
        return _FakeEgrulResponse(200, {"t": "id-теста"})

    def get(self, url):
        return _FakeEgrulResponse(200, {"rows": self._rows})


def test_attempt_public_egrul_match_confirms_a_single_exact_hit():
    """Найдено 8 сентября 2026 на карточке «Базис»/«Протосервисез»: годовая
    платная квота `search` (api-fns.ru) обнулилась (3000 из 3000, по
    `/api/stat`), а владелец сам нашел ИНН за минуту через бесплатный
    официальный ЕГРЮЛ — в нем на это имя ровно одно действующее юрлицо.
    Проверено вживую перед тем, как писать этот тест: реальный запрос к
    egrul.nalog.ru на «Протосервисез» дал ИНН 7725829920 — то же число,
    что владелец получил кликом по ссылке в статье Ведомостей."""
    from pipeline.fns_unresolved_queue import attempt_public_egrul_match

    rows = [{
        "k": "ul", "i": "7725829920",
        "n": 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ПРОТОСЕРВИСЕЗ"',
        "c": 'ООО "ПРОТОСЕРВИСЕЗ"',
    }]
    hit = attempt_public_egrul_match("ООО «Протосервисез»", http_client=_FakeEgrulClient(rows))
    assert hit == ("7725829920", 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ПРОТОСЕРВИСЕЗ"')


def test_attempt_public_egrul_match_refuses_homonyms_and_fuzzy_hits():
    """Родня платного пути: два ТОЧНЫХ тезки — не подтверждение. И строка,
    похожая по подстроке, но не совпадающая по нормализованному имени
    («Протосервис» вместо «Протосервисез» — реальная находка того же живого
    прогона, нечеткий движок поиска ЕГРЮЛ подтягивает такие соседями),
    не должна засчитываться за совпадение."""
    from pipeline.fns_unresolved_queue import attempt_public_egrul_match

    fuzzy_neighbor = [
        {"k": "ul", "i": "7725829920", "n": 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ПРОТОСЕРВИСЕЗ"'},
        {"k": "ul", "i": "2310021340", "n": 'МНОГОПРОФИЛЬНАЯ ПРОИЗВОДСТВЕННО-ТОРГОВАЯ КОММЕРЧЕСКАЯ ФИРМА "ПРОТОСЕРВИС "'},
    ]
    assert attempt_public_egrul_match("ООО «Протосервисез»", http_client=_FakeEgrulClient(fuzzy_neighbor)) == \
        ("7725829920", 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ПРОТОСЕРВИСЕЗ"')

    two_exact_homonyms = [
        {"k": "ul", "i": "7700000001", "n": 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "КАМА"'},
        {"k": "ul", "i": "7700000002", "n": 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "КАМА"'},
    ]
    assert attempt_public_egrul_match("«Кама»", http_client=_FakeEgrulClient(two_exact_homonyms)) is None

    not_a_legal_entity = [{"k": "ip", "i": "770000000003", "n": "ИП КАМА"}]
    assert attempt_public_egrul_match("«Кама»", http_client=_FakeEgrulClient(not_a_legal_entity)) is None


def test_attempt_single_exact_match_tries_free_egrul_first(monkeypatch):
    """Бесплатный ЕГРЮЛ — первый шаг: если он уже дал точный ответ, платный
    `search` (годовая квота 3000/год, ограниченный ресурс) не трогается
    вовсе — клиент не должен получить ни одного вызова `search`."""
    import pipeline.fns_unresolved_queue as uq_mod
    from pipeline.fns_unresolved_queue import attempt_single_exact_match

    monkeypatch.setattr(uq_mod, "attempt_public_egrul_match",
                        lambda name, http_client=None: ("7725829920", "ОБЩЕСТВО С ОГРАНИЧЕННОЙ...ПРОТОСЕРВИСЕЗ"))

    class ClientThatMustNotBeCalled:
        def search(self, q):
            raise AssertionError("платный search вызван, хотя бесплатный ЕГРЮЛ уже подтвердил")

    hit = attempt_single_exact_match(ClientThatMustNotBeCalled(), "ООО «Протосервисез»")
    assert hit == ("7725829920", "ОБЩЕСТВО С ОГРАНИЧЕННОЙ...ПРОТОСЕРВИСЕЗ")


def test_fns_queue_main_stops_early_after_repeated_api_errors_and_reports_honestly(
        monkeypatch, tmp_path, capsys):
    """Этап 13, П4: систематический отказ API (3 ошибки подряд) обязан
    остановить прогон раньше лимита и сказать об этом прямо — а не
    молча дописать все оставшиеся карточки в очередь так, будто их
    честно проверили и не нашли совпадения. Родня уже записанного теста
    про fns_seed_top_companies.py («скрипт не должен молчать о том, что
    ни один запрос не удался»)."""
    import json as _json
    import sys as _sys
    import pipeline.fns_unresolved_queue as uq_mod
    from fns_client import ApiFnsError

    base = {
        "companies": {("c%d" % i): {"name": "Компания %d" % i} for i in range(5)},
        "deals": [
            {"id": "d%d" % i, "buyer": "c%d" % i, "date": "2026-01-0%d" % (i + 1)}
            for i in range(5)
        ],
    }
    data_path = tmp_path / "deals_promoted.json"
    data_path.write_text(_json.dumps(base), encoding="utf-8")
    monkeypatch.setattr(uq_mod, "DATA", str(data_path))
    monkeypatch.setattr(uq_mod, "by_company_id", lambda: {})

    class AlwaysFailsClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def search(self, q):
            raise ApiFnsError("квота исчерпана (тест)")

    free_calls = []

    def _free_always_none(name, http_client=None):
        free_calls.append(name)
        return None

    monkeypatch.setattr("fns_client.ApiFnsClient", AlwaysFailsClient)
    monkeypatch.setattr(uq_mod, "attempt_public_egrul_match", _free_always_none)
    monkeypatch.setattr(uq_mod.time, "sleep", lambda s: None)
    monkeypatch.setattr(_sys, "argv", ["fns_unresolved_queue.py", "--attempt", "--limit", "5"])

    uq_mod.main()
    out = capsys.readouterr().out

    assert "Платный поиск ФНС недоступен" in out, "систематический отказ платного API обязан быть назван прямо"
    assert "ошибок API" in out, "итоговая строка обязана отличать ошибки API от честного «не нашли»"
    assert "Автоподтверждено" not in out, "при отказавшем API и бесплатном «не нашли» подтверждать было нечего"
    # 19 сентября 2026: обрыватель должен останавливать только ПЛАТНЫЕ
    # попытки — бесплатный ЕГРЮЛ-поиск обязан быть вызван для ВСЕХ 5
    # кандидатов, а не только для тех трех, что были до срабатывания
    # обрывателя (см. докстринг attempt_paid_exact_match).
    assert len(free_calls) == 5, "бесплатный поиск не должен обрываться вместе с платным"


def test_fns_queue_append_registry_writes_valid_python_without_touching_existing_records(tmp_path):
    """Дописанный блок обязан остаться синтаксически верным Python (файл —
    рабочий код, не только данные) и не задеть уже существующие записи."""
    from pipeline.fns_unresolved_queue import _append_registry

    fixture = tmp_path / "fake_registry.py"
    fixture.write_text(
        'REGISTRY = [\n'
        '    {"company_id": "existing", "decision": "confirmed", "inn": "1234567890",\n'
        '     "reason": "уже было", "date": "2026-08-01"},\n'
        ']\n\n\n'
        'def by_company_id() -> dict[str, dict]:\n'
        '    return {row["company_id"]: row for row in REGISTRY}\n',
        encoding="utf-8",
    )
    _append_registry([("newco", 'ООО «Новая» (тест)', "7700000099", 'ООО "Новая"')], path=str(fixture))

    src = fixture.read_text(encoding="utf-8")
    compile(src, str(fixture), "exec")  # синтаксическая проверка без выполнения
    namespace = {}
    exec(compile(src, str(fixture), "exec"), namespace)
    idx = namespace["by_company_id"]()
    assert idx["existing"]["inn"] == "1234567890"          # старая запись не тронута
    assert idx["newco"]["decision"] == "confirmed"
    assert idx["newco"]["inn"] == "7700000099"


def test_fns_queue_console_message_carries_marker_name_and_link():
    """Маркер `[инн <id>]` в первой строке — за него держится разбор
    ответа в main.py::telegram_webhook (см. докстринг модуля)."""
    from pipeline.fns_unresolved_queue import console_message

    text = console_message("gc2792a44", "АФК «Система»", "2026-06-01")
    assert text.startswith("⚠️ [инн gc2792a44]")
    assert "АФК «Система»" in text
    assert "/#/companies/gc2792a44" in text
    assert "2026-06-01" in text


def test_fns_queue_send_to_console_dry_run_sends_nothing(monkeypatch):
    """Без --write — план печатается, ни один HTTP-запрос не уходит."""
    from pipeline.fns_unresolved_queue import send_queue_to_console
    import sys as _sys
    _sys.path.insert(0, "pipeline/ingest")
    import send_drafts

    monkeypatch.setattr(send_drafts, "send_targets", lambda: ["123"])
    sent = send_queue_to_console([("gtest", "Тест", "2026-08-20")], write=False)
    assert sent == []


def test_fns_queue_send_to_console_without_targets_sends_nothing(monkeypatch):
    """Ни TELEGRAM_REVIEW_GROUP_ID, ни TELEGRAM_REVIEW_CHAT_IDS — консоли
    нет, и это честный отказ, а не попытка отправить в никуда."""
    from pipeline.fns_unresolved_queue import send_queue_to_console
    import sys as _sys
    _sys.path.insert(0, "pipeline/ingest")
    import send_drafts

    monkeypatch.setattr(send_drafts, "send_targets", lambda: [])
    sent = send_queue_to_console([("gtest", "Тест", "2026-08-20")], write=True)
    assert sent == []


def test_fns_queue_stamp_asked_writes_date_on_the_profile(tmp_path, monkeypatch):
    """Штамп `fns_asked` — тот же прием, что `reviewed` на карточке сделки:
    переживает контейнер, потому что пишется прямо в git-файл базы."""
    from pipeline.fns_unresolved_queue import stamp_asked
    import json as _json

    monkeypatch.setenv("FNS_QUEUE_DATE", "2026-08-23")
    fixture = tmp_path / "deals_promoted.json"
    base = {"companies": {"cid-a": {"name": "А"}, "cid-b": {"name": "Б"}}}
    stamp_asked(base, ["cid-a"], path=str(fixture))

    written = _json.loads(fixture.read_text(encoding="utf-8"))
    assert written["companies"]["cid-a"]["fns_asked"] == "2026-08-23"
    assert "fns_asked" not in written["companies"]["cid-b"]


def test_fns_queue_unresolved_companies_skips_already_asked_profiles():
    """Этап 3, П3''': компания со штампом `fns_asked` уже была спрошена в
    консоли — не повторять молчащий вопрос каждый день."""
    from pipeline.fns_unresolved_queue import unresolved_companies

    base = {
        "companies": {
            "cid-new": {"name": "Новая компания"},
            "cid-asked": {"name": "Уже спрошенная", "fns_asked": "2026-08-20"},
        },
        "deals": [
            {"target": "cid-new", "date": "2026-08-20"},
            {"buyer": "cid-asked", "date": "2026-08-21"},
        ],
    }
    ids = [r[0] for r in unresolved_companies(base, registry_idx={}, exclude=set())]
    assert ids == ["cid-new"]


def test_fns_homonym_queue_eligible_requires_no_match_and_skips_asked():
    """Этап 9, П8-9: кандидат из курированного списка учитывается, только
    пока запись в реестре реально no_match (кто-то мог решить ее другим
    путем) и ее еще не спрашивали (`fns_asked`) — тот же прием, что у
    основной очереди «нужен ИНН», только своя проверка, потому что
    condition на реестр здесь ПРОТИВОПОЛОЖНАЯ (запись обязана уже быть)."""
    from pipeline.fns_homonym_queue import eligible, CANDIDATES

    cid_a, cid_b, cid_c = CANDIDATES[0][0], CANDIDATES[1][0], CANDIDATES[2][0]
    registry_idx = {
        cid_a: {"decision": "no_match"},
        cid_b: {"decision": "confirmed"},   # решили другим путем — больше не спрашиваем
    }
    companies = {
        cid_a: {"name": "А"},
        cid_b: {"name": "Б"},
        cid_c: {"name": "В", "fns_asked": "2026-08-24"},  # уже спросили
    }
    rows = eligible(registry_idx, companies)
    ids = [cid for cid, _name, _note in rows]
    assert cid_a in ids
    assert cid_b not in ids and cid_c not in ids


def test_fns_homonym_queue_console_message_uses_its_own_marker():
    """Маркер `[инн-омоним <id>]` — отдельный от `[инн <id>]`, за него
    держится разбор в main.py::telegram_webhook (deal_id="инн-омоним~<id>")."""
    from pipeline.fns_homonym_queue import console_message

    text = console_message("g354705fa", "Аскона", "27 омонимов по стране")
    assert text.startswith("🔁 [инн-омоним g354705fa]")
    assert "Аскона" in text and "27 омонимов" in text
    assert "/#/companies/g354705fa" in text


def test_fns_queue_send_one_omits_reply_markup_when_no_keyboard():
    """Сообщение очереди «нужен ИНН» не несет кнопок (решение — ответ
    текстом, не нажатие) — `reply_markup` не должен уйти в теле запроса
    вовсе (null), как и у обычных уведомлений notification_service."""
    import sys as _sys
    _sys.path.insert(0, "pipeline/ingest")
    import send_drafts

    calls = []

    class _Resp:
        status_code = 200
        def json(self):
            return {"ok": True}

    class _FakeClient:
        def post(self, url, json=None):
            calls.append(json)
            return _Resp()

    ok = send_drafts.send_one(_FakeClient(), "tok", "111", "текст", None)
    assert ok is True
    assert "reply_markup" not in calls[0]

    calls.clear()
    ok = send_drafts.send_one(_FakeClient(), "tok", "111", "текст", {"inline_keyboard": [[]]})
    assert ok is True
    assert calls[0]["reply_markup"] == {"inline_keyboard": [[]]}


def test_fns_notes_parse_inn_requires_exactly_one_bare_number():
    from pipeline.fns_notes_to_registry import parse_inn

    assert parse_inn("ИНН 7736207543") == "7736207543"
    assert parse_inn("7736207543") == "7736207543"
    assert parse_inn("770708389012") == "770708389012"       # 12 знаков — ИП/физлицо
    assert parse_inn("два номера: 7736207543 и 7700000010") is None
    assert parse_inn("телефон +7 999 773 62 07") is None      # не 10-12 цифр подряд
    assert parse_inn("не знаю") is None
    assert parse_inn("") is None


def test_fns_notes_collect_confirms_valid_inn_and_rejects_the_rest():
    """Четыре класса отказа проверены отдельно: профиля нет, уже в реестре,
    в ответе не одно число, контрольная сумма не сходится. Пятый случай —
    честное подтверждение, когда ИНН реальный (Яндекс, известно верный)."""
    from pipeline.fns_notes_to_registry import collect

    companies = {"yandex": {"name": "Яндекс"}, "gknown": {"name": "Уже решено"}}
    registry_idx = {"gknown": {"decision": "no_match"}}
    notes = [
        {"id": 1, "deal_id": "инн~yandex", "edited_text": "7736207543"},
        {"id": 2, "deal_id": "инн~ghost", "edited_text": "7736207543"},
        {"id": 3, "deal_id": "инн~gknown", "edited_text": "7736207543"},
        {"id": 4, "deal_id": "инн~yandex", "edited_text": "не нашел, не отвечает телефон"},
        {"id": 5, "deal_id": "инн~yandex", "edited_text": "7736207544"},   # искажена цифра
        {"id": 6, "deal_id": "gnote-unrelated", "edited_text": "правка карточки, не ИНН"},
    ]
    ready, rejected = collect(notes, registry_idx, companies)
    assert [(n["id"], cid, inn) for n, cid, inn in ready] == [(1, "yandex", "7736207543")]
    rejected_ids = [n["id"] for n, _cid, _why in rejected]
    assert rejected_ids == [2, 3, 4, 5]           # заметка 6 — не наш префикс, не участвует вовсе


def test_fns_notes_append_registry_writes_valid_python(tmp_path):
    from pipeline.fns_notes_to_registry import append_registry

    fixture = tmp_path / "fake_registry.py"
    fixture.write_text(
        'REGISTRY = [\n'
        '    {"company_id": "existing", "decision": "confirmed", "inn": "1234567890",\n'
        '     "reason": "уже было", "date": "2026-08-01"},\n'
        ']\n\n\n'
        'def by_company_id() -> dict[str, dict]:\n'
        '    return {row["company_id"]: row for row in REGISTRY}\n',
        encoding="utf-8",
    )
    note = {"id": 42, "deal_id": "инн~newco", "edited_text": "7700000099"}
    append_registry([(note, "newco", "7700000099")], path=str(fixture))

    src = fixture.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(src, str(fixture), "exec"), namespace)
    idx = namespace["by_company_id"]()
    assert idx["existing"]["inn"] == "1234567890"
    assert idx["newco"]["decision"] == "confirmed" and idx["newco"]["inn"] == "7700000099"
    assert "42" in idx["newco"]["reason"]


def test_fns_notes_main_write_applies_replies_and_consumes(tmp_path, monkeypatch):
    """Сквозной прогон --write: main() пишет реестр, отвечает реплаем на
    исходное сообщение и помечает заметку примененной — та же цепочка,
    которую read_notes.py уже требует от обычных заметок. `append_registry`
    подменена шпионом, чтобы не трогать боевой pipeline/fns_registry.py —
    ее собственная запись уже проверена отдельным тестом на файловом
    фикстуре (test_fns_notes_append_registry_writes_valid_python)."""
    import json as _json
    import sys as _sys
    import pipeline.fns_notes_to_registry as fns_notes
    import read_notes

    data_file = tmp_path / "deals_promoted.json"
    data_file.write_text(_json.dumps({"companies": {"yandex": {"name": "Яндекс"}}}), encoding="utf-8")
    monkeypatch.setattr(fns_notes, "DATA", str(data_file))
    monkeypatch.setattr(fns_notes, "by_company_id", lambda: {})

    monkeypatch.setattr(read_notes, "fetch_notes", lambda: [
        {"id": 9, "deal_id": "инн~yandex", "edited_text": "7736207543",
         "chat_id": "111", "reply_message_id": 777},
    ])
    appended, replied, consumed = [], [], []
    monkeypatch.setattr(fns_notes, "append_registry", lambda ready, path=None: appended.append(ready))
    monkeypatch.setattr(read_notes, "send_reply", lambda nid, text: replied.append((nid, text)) or True)
    monkeypatch.setattr(read_notes, "consume", lambda ids: consumed.extend(ids))
    monkeypatch.setattr(_sys, "argv", ["fns_notes_to_registry.py", "--write"])

    fns_notes.main()

    assert appended and [(cid, inn) for _n, cid, inn in appended[0]] == [("yandex", "7736207543")]
    assert replied and replied[0][0] == 9 and "7736207543" in replied[0][1]
    assert consumed == [9]


def test_fns_notes_main_dry_run_writes_nothing(tmp_path, monkeypatch):
    """Без --write — план виден, ни реестр, ни ответ, ни consume не трогаются
    (тот же принцип «сухой прогон без аргументов», что у остальных скриптов
    pipeline/)."""
    import json as _json
    import sys as _sys
    import pipeline.fns_notes_to_registry as fns_notes
    import read_notes

    data_file = tmp_path / "deals_promoted.json"
    data_file.write_text(_json.dumps({"companies": {"yandex": {"name": "Яндекс"}}}), encoding="utf-8")
    monkeypatch.setattr(fns_notes, "DATA", str(data_file))
    monkeypatch.setattr(fns_notes, "by_company_id", lambda: {})
    monkeypatch.setattr(read_notes, "fetch_notes", lambda: [
        {"id": 9, "deal_id": "инн~yandex", "edited_text": "7736207543",
         "chat_id": "111", "reply_message_id": 777},
    ])
    touched = []
    monkeypatch.setattr(fns_notes, "append_registry", lambda *a, **kw: touched.append("append"))
    monkeypatch.setattr(read_notes, "send_reply", lambda *a, **kw: touched.append("reply"))
    monkeypatch.setattr(read_notes, "consume", lambda *a, **kw: touched.append("consume"))
    monkeypatch.setattr(_sys, "argv", ["fns_notes_to_registry.py"])

    fns_notes.main()
    assert not touched


def test_fns_notes_collect_homonym_requires_an_existing_no_match_row():
    """Этап 9, П8-9: сценарий «инн-омоним» — зеркало collect(), но с
    противоположным условием на реестр: запись ОБЯЗАНА уже быть no_match,
    иначе это не наш сценарий (решена другим путем — не трогаем)."""
    from pipeline.fns_notes_to_registry import collect_homonym

    companies = {"askona": {"name": "Аскона"}, "already_confirmed": {"name": "Уже подтверждено"}}
    registry_idx = {
        "askona": {"decision": "no_match", "reason": "27 омонимов", "date": "2026-08-23"},
        "already_confirmed": {"decision": "confirmed", "inn": "1"},
    }
    notes = [
        {"id": 1, "deal_id": "инн-омоним~askona", "edited_text": "7736207543"},
        {"id": 2, "deal_id": "инн-омоним~ghost", "edited_text": "7736207543"},           # нет профиля
        {"id": 3, "deal_id": "инн-омоним~unlisted", "edited_text": "7736207543"},        # нет в реестре вовсе
        {"id": 4, "deal_id": "инн-омоним~already_confirmed", "edited_text": "7736207543"},  # уже не no_match
        {"id": 5, "deal_id": "инн-омоним~askona", "edited_text": "не знаю"},
        {"id": 6, "deal_id": "инн~askona", "edited_text": "7736207543"},                 # чужой префикс
    ]
    companies["unlisted"] = {"name": "Без записи в реестре"}
    ready, rejected = collect_homonym(notes, registry_idx, companies)
    assert [(n["id"], cid, inn) for n, cid, inn, _row in ready] == [(1, "askona", "7736207543")]
    assert [n["id"] for n, _cid, _why in rejected] == [2, 3, 4, 5]  # заметка 6 — чужой префикс, не участвует вовсе


def test_fns_notes_edit_registry_entry_rewrites_only_the_named_row(tmp_path):
    """AST-адресация, а не регэксп по фигурным скобкам: `reason` — свободный
    текст, и правило должно найти РОВНО словарь с нужным company_id, не
    задев соседние записи (в т.ч. с многострочными reason)."""
    from pipeline.fns_notes_to_registry import edit_registry_entry

    fixture = tmp_path / "fake_registry.py"
    fixture.write_text(
        'REGISTRY = [\n'
        '    {"company_id": "keep_me", "decision": "no_match", "inn": None,\n'
        '     "reason": "текст с фигурной скобкой } внутри — не должен сбить разбор",\n'
        '     "date": "2026-08-01"},\n'
        '    {"company_id": "askona", "decision": "no_match", "inn": None,\n'
        '     "reason": "27 омонимов по стране",\n'
        '     "date": "2026-08-23"},\n'
        ']\n\n\n'
        'def by_company_id() -> dict[str, dict]:\n'
        '    return {row["company_id"]: row for row in REGISTRY}\n',
        encoding="utf-8",
    )
    ok = edit_registry_entry("askona", {
        "company_id": "askona", "decision": "confirmed", "inn": "7736207543",
        "reason": "ИНН от владельца. Было (no_match, 2026-08-23): 27 омонимов по стране",
        "date": "2026-08-25",
    }, path=str(fixture))
    assert ok

    src = fixture.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(src, str(fixture), "exec"), namespace)
    idx = namespace["by_company_id"]()
    assert len(namespace["REGISTRY"]) == 2, "правка не должна ни добавлять, ни удалять записи"
    assert idx["keep_me"]["decision"] == "no_match", "соседняя запись не должна быть тронута"
    assert idx["askona"]["decision"] == "confirmed"
    assert idx["askona"]["inn"] == "7736207543"
    assert "27 омонимов" in idx["askona"]["reason"], "старая причина остается историей внутри новой"

    missing = edit_registry_entry("no-such-id", {
        "company_id": "no-such-id", "decision": "confirmed", "inn": "1",
        "reason": "x", "date": "2026-08-25",
    }, path=str(fixture))
    assert missing is False


def _fake_registry(tmp_path, tail=""):
    """Реестр в новом виде (31 октября 2026): записи в JSON, в .py — загрузчик
    и хвост из блоков `REGISTRY += [...]`, которые дописывают скрипты."""
    import json
    (tmp_path / "fake_registry.json").write_text(json.dumps([
        {"company_id": "keep_me", "decision": "no_match", "inn": None,
         "reason": "27 омонимов", "date": "2026-08-01"},
    ], ensure_ascii=False), encoding="utf-8")
    py = tmp_path / "fake_registry.py"
    py.write_text(
        'import json, os\n'
        'REGISTRY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '
        '"fake_registry.json"), encoding="utf-8"))\n'
        + tail +
        '\n\ndef by_company_id() -> dict[str, dict]:\n'
        '    return {row["company_id"]: row for row in REGISTRY}\n',
        encoding="utf-8",
    )
    return py


def _registry_rows(py):
    namespace = {"__file__": str(py)}
    exec(compile(py.read_text(encoding="utf-8"), str(py), "exec"), namespace)
    return namespace["REGISTRY"]


def test_fns_registry_compact_moves_the_tail_into_json_keeping_order(tmp_path):
    """Скрипты дописывают `REGISTRY += [...]` в .py, как и до переезда в JSON;
    `fns_registry_compact.py --write` переносит хвост в JSON в том же порядке
    и оставляет .py без блоков, а `REGISTRY` — тем же списком."""
    from pipeline.fns_registry_compact import compact
    from pipeline.fns_unresolved_queue import _append_registry

    py = _fake_registry(tmp_path)
    _append_registry([("newco", 'ООО «Новая»', "7700000099", 'ООО "Новая"')], path=str(py))
    py.write_text(py.read_text(encoding="utf-8").replace(
        "\n\ndef by_company_id()",
        '\n\n# разовый скрипт\nREGISTRY += [\n    {"company_id": "third", "decision": "person", '
        '"inn": None, "reason": "физлицо", "date": "2026-10-31"},\n]\n\ndef by_company_id()', 1),
        encoding="utf-8")
    before = _registry_rows(py)
    assert [r["company_id"] for r in before] == ["keep_me", "newco", "third"]

    assert compact(py_path=str(py), json_path=str(tmp_path / "fake_registry.json"), write=False) == 2
    assert "REGISTRY += [" in py.read_text(encoding="utf-8"), "сухой прогон не меняет .py"
    assert compact(py_path=str(py), json_path=str(tmp_path / "fake_registry.json"), write=True) == 2
    src = py.read_text(encoding="utf-8")
    assert "REGISTRY += [" not in src and "# разовый скрипт" not in src
    assert _registry_rows(py) == before, "после сворачивания реестр тот же и в том же порядке"
    assert compact(py_path=str(py), json_path=str(tmp_path / "fake_registry.json"), write=True) == 0


def test_fns_notes_edit_registry_entry_rewrites_a_row_that_lives_in_json(tmp_path):
    """Запись, уже свернутая в JSON, правится там; запись из хвоста .py — в .py."""
    from pipeline.fns_notes_to_registry import edit_registry_entry

    py = _fake_registry(tmp_path, tail=(
        'REGISTRY += [\n    {"company_id": "tail_one", "decision": "no_match", "inn": None,\n'
        '     "reason": "пока не нашли", "date": "2026-10-30"},\n]\n'))
    assert edit_registry_entry("keep_me", {
        "company_id": "keep_me", "decision": "confirmed", "inn": "7736207543",
        "reason": "ИНН от владельца. Было (no_match): 27 омонимов", "date": "2026-10-31",
    }, path=str(py))
    assert edit_registry_entry("tail_one", {
        "company_id": "tail_one", "decision": "confirmed", "inn": "7700000099",
        "reason": "ИНН от владельца. Было (no_match): пока не нашли", "date": "2026-10-31",
    }, path=str(py))
    rows = {r["company_id"]: r for r in _registry_rows(py)}
    assert rows["keep_me"]["inn"] == "7736207543" and "27 омонимов" in rows["keep_me"]["reason"]
    assert rows["tail_one"]["inn"] == "7700000099" and len(rows) == 2
    assert not edit_registry_entry("nobody", {
        "company_id": "nobody", "decision": "confirmed", "inn": "1", "reason": "x", "date": "2026-10-31",
    }, path=str(py))


def test_fns_notes_main_write_applies_the_homonym_edit_too(tmp_path, monkeypatch):
    """Сквозной прогон --write с обеими очередями сразу: обычная запись
    ДОПИСЫВАЕТСЯ (append_registry), запись-омоним ПРАВИТСЯ на месте
    (edit_registry_entry) — main() обязан гнать оба потока в одном
    прогоне, не выбирая один вместо другого."""
    import json as _json
    import sys as _sys
    import pipeline.fns_notes_to_registry as fns_notes
    import read_notes

    data_file = tmp_path / "deals_promoted.json"
    data_file.write_text(_json.dumps({"companies": {
        "yandex": {"name": "Яндекс"}, "askona": {"name": "Аскона"},
    }}), encoding="utf-8")
    monkeypatch.setattr(fns_notes, "DATA", str(data_file))
    monkeypatch.setattr(fns_notes, "by_company_id", lambda: {
        "askona": {"decision": "no_match", "reason": "27 омонимов", "date": "2026-08-23"},
    })
    monkeypatch.setattr(read_notes, "fetch_notes", lambda: [
        {"id": 9, "deal_id": "инн~yandex", "edited_text": "7736207543"},
        {"id": 10, "deal_id": "инн-омоним~askona", "edited_text": "7740000076"},
    ])
    appended, edited, replied, consumed = [], [], [], []
    monkeypatch.setattr(fns_notes, "append_registry", lambda ready, path=None: appended.append(ready))
    monkeypatch.setattr(fns_notes, "edit_registry_entry",
                        lambda cid, fields, path=None: edited.append((cid, fields)) or True)
    monkeypatch.setattr(read_notes, "send_reply", lambda nid, text: replied.append((nid, text)) or True)
    monkeypatch.setattr(read_notes, "consume", lambda ids: consumed.extend(ids))
    monkeypatch.setattr(_sys, "argv", ["fns_notes_to_registry.py", "--write"])

    fns_notes.main()

    assert appended and [(cid, inn) for _n, cid, inn in appended[0]] == [("yandex", "7736207543")]
    assert len(edited) == 1
    cid, fields = edited[0]
    assert cid == "askona" and fields["decision"] == "confirmed" and fields["inn"] == "7740000076"
    assert "27 омонимов" in fields["reason"], "старый reason no_match остается историей внутри нового"
    assert {nid for nid, _text in replied} == {9, 10}
    assert set(consumed) == {9, 10}


def test_fns_seed_script_writes_company_row_before_legal_entity(tmp_path):
    """18 августа 2026 первый боевой прогон fns_seed_top_companies.py упал
    на PostgreSQL: `ForeignKeyViolation` — company_id еще не было строки в
    companies, когда скрипт уже пробовал вставить legal_entities. На
    локальном SQLite это не ловится: там внешние ключи по умолчанию не
    проверяются вовсе, тот же класс дефекта, что уже описан в CLAUDE.md про
    `ALTER TABLE ... IF NOT EXISTS`. Здесь — отдельная SQLite-база с явно
    включенными внешними ключами (`PRAGMA foreign_keys=ON`), чтобы тест
    воспроизводил именно то ограничение, которое реально сломало прогон."""
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker
    from db.models import Base
    import pipeline.fns_seed_top_companies as seed_mod

    db_path = tmp_path / "fk_check.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def egr(self, inn):
            return {"items": [{"ЮЛ": {
                "ИНН": inn, "ОГРН": "1027700000001",
                "НаимСокрЮЛ": 'ООО "Тест"', "Статус": "Действующая",
            }}]}

    monkeypatch = __import__("pytest").MonkeyPatch()
    try:
        monkeypatch.setattr(seed_mod, "SessionLocal", Session)
        monkeypatch.setattr(seed_mod, "engine", engine)
        monkeypatch.setattr(seed_mod, "ApiFnsClient", FakeClient)
        monkeypatch.setattr(seed_mod, "SEED", {"yandex": ("7736207543", "тест")})
        code = seed_mod.main(["--write"])
    finally:
        monkeypatch.undo()
    assert code == 0, "внешний ключ не должен упасть — company-строка обязана появиться первой"

    from db.models import Company, LegalEntity
    with Session() as db:
        assert db.get(Company, "yandex") is not None
        assert db.query(LegalEntity).filter_by(company_id="yandex").count() == 1


def test_fns_seed_script_never_claims_success_when_every_request_fails(monkeypatch, capsys):
    """18 августа 2026 сам провайдер (api-fns.ru) вернул 403 на все 7 запросов
    первого посевного прогона, а скрипт все равно напечатал «Записано» —
    выглядело так, будто что-то записалось, хотя не записалось ничего.
    Итоговая строка обязана отличать «0 из N успешно» от настоящей записи,
    и возвращать код завершения, по которому видно, что прогон не удался."""
    import pipeline.fns_seed_top_companies as seed_mod
    from fns_client import ApiFnsError

    class AlwaysFailsClient:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def egr(self, inn):
            raise ApiFnsError("403 Forbidden (тест)")

    monkeypatch.setattr(seed_mod, "ApiFnsClient", AlwaysFailsClient)
    code = seed_mod.main(["--write"])
    out = capsys.readouterr().out
    assert code != 0
    assert "Успешно: 0 из" in out
    assert "Записано." not in out


def test_fns_candidate_csv_review_round_trip(tmp_path):
    import csv
    from db.models import LegalEntityCandidate
    from pipeline.review_fns_candidates import export_queue, import_approvals

    db = get_session()
    try:
        company_id = "review-fns-company"
        if not db.get(Company, company_id):
            db.add(Company(id=company_id, name="Компания для проверки"))
            db.flush()
        row = db.query(LegalEntityCandidate).filter_by(company_id=company_id, inn="7700000088").first()
        if not row:
            row = LegalEntityCandidate(
                company_id=company_id, inn="7700000088", ogrn="1027700000088",
                legal_name='ООО "Компания для проверки"', score=0.94,
            )
            db.add(row)
        else:
            row.review_status = "new"
        db.commit()
    finally:
        db.close()

    path = tmp_path / "review.csv"
    assert export_queue(path) >= 1
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for item in rows:
        if item["company_id"] == "review-fns-company" and item["inn"] == "7700000088":
            item["approved"] = "yes"
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    assert import_approvals(path) >= 1
    db = get_session()
    try:
        entity = db.query(LegalEntity).filter_by(company_id="review-fns-company", inn="7700000088").one()
        assert entity.match_status == LegalEntityMatchStatus.confirmed
        assert entity.manually_verified is True
    finally:
        db.close()


def test_fns_ownership_normalizer_builds_current_and_historical_snapshots():
    from fns_client import normalize_ownership

    current = {"items": [{"ЮЛ": {
        "ДатаВып": "2026-02-18",
        "Учредители": [{
            "УчрЮЛ": {"НаимСокрЮЛ": 'ООО "Новый участник"', "ИНН": "7700000022"},
            "Доля": {"Процент": "100", "НоминСтоим": "10000"},
        }, {
            "УчрФЛ": {"ФИОПолн": "Бывший Участник", "ИННФЛ": "7700000099"},
            "Доля": {"Процент": "10", "НоминСтоим": "1000"},
            "ДатаОконч": "2023-12-31",
        }],
    }}]}
    changes = {"items": [{"ЮЛ": {"Изменения": {
        "2024-01-01": {"СПВЗ": "Изменение состава участников", "Учредители": [{
            "УчрЮЛ": {"НаимСокрЮЛ": 'ООО "Первый участник"', "ИНН": "7700000011"},
            "Доля": {"Процент": "100", "НоминСтоим": "10000"},
        }]}
    }}}]}
    rows = normalize_ownership(current, changes)
    assert [row["source_kind"] for row in rows] == ["changes", "current"]
    assert rows[0]["owners"][0]["owner_name"] == 'ООО "Первый участник"'
    assert rows[1]["owners"][0]["share_percent"] == 100
    assert len(rows[1]["owners"]) == 1
    assert rows[1]["owners"][0]["owner_name"] != "Бывший Участник"
    assert rows[1]["is_complete"] is True


def test_taxonomy_is_consistent_in_generation_pipeline():
    sources = [
        Path("pipeline/enrich_deals.py"),
        Path("pipeline/collect_deals.py"),
        Path("pipeline/promote_2026.py"),
        Path("pipeline/promote_all.py"),
        Path("pipeline/to_minideals.py"),
        # curated_companies.json удален 3 августа 2026: профили переехали в
        # deals_promoted.json — единый источник данных. Проверяем теперь его.
        Path("static/data/deals_promoted.json"),
    ]
    for path in sources:
        text = path.read_text(encoding="utf-8")
        assert "Инвестиции и рынок ЦБ" not in text, path
        assert "Фарма и медицина" not in text, path
    assert "Искусственный интеллект" in Path("pipeline/enrich_deals.py").read_text(encoding="utf-8")
    assert "Не определена" in Path("pipeline/promote_2026.py").read_text(encoding="utf-8")


def test_fns_ownership_normalizer_accepts_direct_api_fns_shape():
    """API-ФНС documents УчрЮЛ/УчрФЛ directly inside egr/changes records."""
    from fns_client import normalize_ownership

    current = {"items": [{"ЮЛ": {
        "ДатаВып": "2026-07-29",
        "УчрЮЛ": [{
            "НаимСокрЮЛ": 'ООО "Текущий участник"',
            "ИНН": "7700000033",
            "Процент": "75",
            "СуммаУК": "7500",
        }],
        "УчрФЛ": [{
            "ФИОПолн": "Иванов Иван Иванович",
            "ИННФЛ": "7700000044",
            "Доля": {"Процент": "25", "НоминСтоим": "2500"},
        }],
    }}]}
    changes = {"items": [{"ЮЛ": {"Изменения": {
        "2024-03-01": {
            "УчрЮЛ": {"НаимСокрЮЛ": 'ООО "Исторический участник"', "ИНН": "7700000055"},
            "Процент": "100",
            "СуммаУК": "10000",
            "СПВЗ": "Изменение состава участников",
        }
    }}}]}

    rows = normalize_ownership(current, changes)
    assert len(rows) == 2
    assert rows[0]["owners"][0]["owner_name"] == 'ООО "Исторический участник"'
    assert rows[0]["owners"][0]["share_percent"] == 100
    assert rows[0]["is_complete"] is False
    assert {owner["owner_name"] for owner in rows[1]["owners"]} == {
        'ООО "Текущий участник"', "Иванов Иван Иванович",
    }
    assert sorted(owner["share_percent"] for owner in rows[1]["owners"]) == [25, 75]


def test_company_page_uses_one_compact_deal_section():
    """Карточка компании не возвращается к трем дублирующим огромным блокам."""
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert "companyDealsCompactHtml" in html
    assert "openCompanyDealsDialog" in html
    assert "<h2>Другие сделки${c?`: ${esc(c.name)}`:\"\"}</h2>" in html
    assert "Упоминания в источниках" in html
    assert "Связи по сделкам" not in html
    assert "Подробные карточки" not in html
    assert "Также упоминается" not in html


def test_subscription_actually_reaches_the_subscriber(client):
    """Сквозной путь подписки: оформил — появилась сделка — пришло уведомление.

    Проверяется именно то, что было сломано: подписки сохранялись и
    показывались, но никто никогда не сверял их с новыми сделками, и
    обещание интерфейса «Новые совпадения появятся в уведомлениях» не
    выполнялось ни разу. Тест написан так, чтобы падать на коде до правки:
    без шага рассылки уведомление не появится.
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline" / "publish"))
    import notify_subscribers

    user = _login(client, "subscriber@example.com")
    assert client.post("/api/subscriptions",
                       json={"industry": "ИТ и интернет",
                             "min_amount_mln_rub": 1000}).status_code == 200

    fresh = {"id": "test-subscription-deal", "title": "Крупная сделка в ИТ",
             "ind": "ИТ и интернет", "sum": "8,7 млрд ₽"}
    quiet = {"id": "test-subscription-small", "title": "Мелкая сделка в ИТ",
             "ind": "ИТ и интернет", "sum": "200 млн ₽"}
    other = {"id": "test-subscription-other", "title": "Крупная сделка в финансах",
             "ind": "Финансы", "sum": "8,7 млрд ₽"}

    db = get_session()
    try:
        stats = notify_subscribers.notify_new_deals(db, [fresh, quiet, other], {})
        assert stats["created"] == 1, f"ушло {stats['created']} уведомлений вместо одного: {stats}"
        rows = db.query(Notification).filter_by(user_id=user.id).all()
        assert [r.deal_id for r in rows] == ["test-subscription-deal"], \
            "уведомление пришло не о той сделке"
        assert "отрасль" in (rows[0].body or ""), "в уведомлении не сказано, почему оно пришло"
        # Второй прогон по тем же карточкам не должен слать то же самое еще раз:
        # «уже сообщали» — это существующая строка Notification, а не отдельный
        # файл состояния, который на боевом хосте потерялся бы при деплое.
        again = notify_subscribers.notify_new_deals(db, [fresh, quiet, other], {})
        assert again["created"] == 0 and again["repeat"] == 1, f"повтор не отсечен: {again}"
    finally:
        db.close()


def test_company_subscription_matches_by_profile_not_by_name(client):
    """Подписка на компанию (просьба Дани, 19 сентября 2026).

    Сопоставление идет по id ПРОФИЛЯ, а не по названию, и это не
    придирчивость: подписка по слову у нас уже есть (`keyword`), и на
    «Магните» она ловит «Магнитогорский металлургический комбинат» —
    человек получает письма про чужую сделку и перестает верить остальным.
    Роль в карточке проставлена ссылкой на профиль, промахнуться нечем.
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline" / "publish"))
    import notify_subscribers

    user = _login(client, f"company-subscriber-{uuid.uuid4().hex[:8]}@example.com")
    companies = {"co-magnit": {"name": "Магнит"},
                 "co-mmk": {"name": "Магнитогорский металлургический комбинат"}}
    # Профиля нет в базе — подписку не создаем: она молча никогда не
    # сработает, а человек будет ждать писем, которых не бывает.
    assert client.post("/api/subscriptions", json={"company_id": "co-no-such"}).status_code == 400
    import base_data
    real_id = next(iter((base_data.promoted().get("companies") or {})))
    assert client.post("/api/subscriptions", json={"company_id": real_id}).status_code == 200
    # Повторное нажатие сердечка — не вторая подписка на то же самое.
    again = client.post("/api/subscriptions", json={"company_id": real_id})
    assert again.status_code == 200 and again.json().get("existing") is True
    rows = client.get("/api/subscriptions").json()
    assert len([r for r in rows if r["company_id"] == real_id]) == 1
    # Имя компании отдается рядом с id: на экране подписка называется именем.
    assert rows[0]["company_name"], rows[0]

    import subscription_feed
    flt = SavedFilter(user_id=user.id, company_id="co-magnit", active=True)
    mine = {"id": "sub-co-mine", "title": "Сделка", "buyer": "co-magnit", "ind": "Ритейл"}
    namesake = {"id": "sub-co-namesake", "title": "ММК купил актив",
                "buyer": "co-mmk", "ind": "Металлургия"}
    assert "Магнит" in (subscription_feed.match_reason(flt, mine, companies) or "")
    assert subscription_feed.match_reason(flt, namesake, companies) is None
    # А подписка по слову — ловит обоих, и это ровно та разница, ради которой
    # у подписки на компанию отдельное поле.
    by_word = SavedFilter(user_id=user.id, keyword="Магнит", active=True)
    assert subscription_feed.match_reason(by_word, namesake, companies)

    db = get_session()
    try:
        db.add(SavedFilter(user_id=user.id, company_id="co-magnit", active=True))
        db.commit()
        stats = notify_subscribers.notify_new_deals(db, [mine, namesake], companies)
        assert stats["created"] == 1, stats
        got = db.query(Notification).filter_by(user_id=user.id, deal_id="sub-co-mine").all()
        assert got and "Магнит" in (got[0].body or ""), "в уведомлении не сказано, почему оно пришло"
    finally:
        db.close()


def test_saved_filters_table_made_before_company_subscriptions_gets_the_column():
    """Миграция на «старой» таблице: колонка `company_id` появилась 19 сентября
    2026, а таблица на проде создана раньше — `create_all` добавляет только
    недостающие ТАБЛИЦЫ, но не колонки (тот же урок, что с `approved` у users).
    """
    from sqlalchemy import create_engine, inspect, text

    with tempfile.TemporaryDirectory() as tmp:
        engine = create_engine("sqlite:///" + os.path.join(tmp, "old.db"))
        with engine.begin() as conn:
            conn.execute(text(
                "CREATE TABLE saved_filters (id INTEGER PRIMARY KEY, user_id INTEGER, "
                "industry VARCHAR(120), keyword VARCHAR(200), min_amount_mln_rub NUMERIC, "
                "active BOOLEAN, created_at DATETIME)"))
            conn.execute(text("INSERT INTO saved_filters (id, user_id, industry, active) "
                              "VALUES (1, 1, 'Ритейл', 1)"))
        with engine.begin() as conn:
            cols = {c["name"] for c in inspect(conn).get_columns("saved_filters")}
            assert "company_id" not in cols
            if "company_id" not in cols:
                conn.execute(text("ALTER TABLE saved_filters ADD COLUMN company_id VARCHAR(40)"))
        with engine.begin() as conn:
            cols = {c["name"] for c in inspect(conn).get_columns("saved_filters")}
            assert "company_id" in cols
            # У старых подписок компании не было — они остаются работать как есть.
            assert conn.execute(text("SELECT company_id FROM saved_filters WHERE id = 1")).scalar() is None


def test_first_deploy_seeds_quietly_and_the_next_one_notifies(client):
    """Сверка подписок на старте сайта: первый прогон молчит, второй сообщает.

    Приток работает в другом облаке и до базы пользователей не достает (она во
    внутренней сети хостинга), поэтому сверять подписки может только сам сайт.
    Единственный момент, когда на сайте появляются новые карточки, — деплой
    нового deals_promoted.json, то есть старт процесса.

    Первый прогон обязан МОЛЧАТЬ: пока таблица `deals_seen` пуста, «новыми»
    формально являются все полторы тысячи карточек, и честный ответ «все»
    означал бы залп уведомлений по всей истории рынка.
    """
    import subscription_feed

    user = _login(client, "deploy-subscriber@example.com")
    # Ключевое слово нарочно уникальное: база тестов общая на весь файл, и
    # подписка «отрасль ИТ» ловила бы заодно подписчика из соседнего теста —
    # счетчик стал бы зависеть от порядка запуска.
    assert client.post("/api/subscriptions",
                       json={"keyword": "Компасдеплойтест"}).status_code == 200

    # Отрасль и сумма подобраны так, чтобы под подписку соседнего теста
    # («ИТ и интернет» от 1000 млн ₽) эти карточки НЕ попадали.
    old = {"id": "test-deploy-old", "title": "Старая сделка Компасдеплойтест",
           "ind": "Логистика", "sum": "Не раскрыта"}
    new = {"id": "test-deploy-new", "title": "Новая сделка Компасдеплойтест",
           "ind": "Логистика", "sum": "Не раскрыта"}

    db = get_session()
    try:
        db.query(DealSeen).delete()
        db.commit()

        first = subscription_feed.scan_new_deals(db, [old], {})
        assert first["seeded"] == 1 and first["created"] == 0, \
            f"первый прогон разбудил подписчика: {first}"

        second = subscription_feed.scan_new_deals(db, [old, new], {})
        assert second["fresh"] == 1, f"новой карточки не заметили: {second}"
        rows = db.query(Notification).filter_by(user_id=user.id).all()
        assert [r.deal_id for r in rows] == ["test-deploy-new"], \
            "уведомление пришло не о той карточке"

        # Перезапуск процесса без новых карточек не шлет ничего повторно:
        # состояние живет в базе, а не в файле рядом с кодом, который на
        # хостинге переписывается при каждом деплое.
        third = subscription_feed.scan_new_deals(db, [old, new], {})
        assert third["fresh"] == 0 and third["created"] == 0, \
            f"перезапуск повторил уведомления: {third}"
    finally:
        db.close()


def test_deal_followers_are_told_about_a_new_stage_once(client):
    """Владелец, 25 ноября 2026: «людям, которые подписаны на сделку, если
    появляется веха, надо чтобы в тг отправлялись уведомления». Первый прогон
    только запоминает показанные этапы, новый этап — одно уведомление следящему,
    перезапуск не повторяет; тот, кто за сделкой не следит, ничего не получает."""
    import subscription_feed
    from db.models import AppSetting

    user = _login(client, "stage-follower@example.com")
    assert client.post("/api/deals/test-stage-deal/watch").json() == {"watching": True}
    old = {"id": "test-stage-deal-old-approval", "kind": "approval", "newsworthy": True, "headline": "ФАС одобрила"}
    offer = {"id": "test-stage-deal-offer", "kind": "offer", "newsworthy": True,
             "headline": "А направил акционерам «Б» оферту"}
    plain = {"kind": "negotiations", "title": "Переговоры"}
    deal = {"id": "test-stage-deal", "title": "А собирается купить Б", "events": [old, plain]}
    other = {"id": "test-stage-other", "title": "В купил Г",
             "events": [{"id": "test-stage-other-closed", "kind": "closed", "newsworthy": True, "headline": "В закрыл сделку"}]}
    db = get_session()
    try:
        row = db.get(AppSetting, subscription_feed.STAGE_SEEN_KEY)
        if row:
            db.delete(row)
            db.commit()
        first = subscription_feed.notify_stage_watchers(db, [deal])
        assert first["seeded"] == 1 and first["sent"] == 0, first
        deal["events"].append(offer)
        second = subscription_feed.notify_stage_watchers(db, [deal, other])
        assert second["fresh"] == 2 and second["sent"] == 1, second
        rows = db.query(Notification).filter_by(user_id=user.id, deal_id="test-stage-deal").all()
        assert len(rows) == 1 and "оферту" in rows[0].title and "оферта направлена" in rows[0].body
        assert rows[0].link.endswith("/#/deal/test-stage-deal")
        third = subscription_feed.notify_stage_watchers(db, [deal, other])
        assert third["fresh"] == 0 and third["sent"] == 0, third
    finally:
        db.close()
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent / "pipeline" / "ingest"))
    import milestones
    assert subscription_feed.STAGE_KINDS == milestones.POSTWORTHY_MILESTONE_KINDS


# ==================== Модерация черновиков через Telegram ====================

def _mod_env(monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "тайна")
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "111, 222")


def test_server_shows_ready_cards_itself_and_remembers_them(client, monkeypatch, tmp_path):
    """28 октября 2026 («Ломбард 888» ждал показа сутки): сайт показывает
    принятую карточку сам, как только увидел ее в pending.json, помнит показ
    и отдает память рутинам по /api/moderation/shown."""
    _mod_env(monkeypatch)
    # Дата сделки — сегодняшняя: проект поста положен только свежей сделке (30 дней,
    # format_post.is_fresh); с жестким «2026-10-27» тест покраснел 27 ноября 2026.
    import datetime as _dt
    card = {"id": "gshow1", "title": "«Ромашка» купила «Одуванчик»", "status": "Закрыта", "date": _dt.date.today().isoformat(),
            "type": "M&A", "ind": "Ритейл", "buyer_name": "ООО «Ромашка»", "asset": "сеть «Одуванчик»",
            "src": [["Ъ", "https://www.kommersant.ru/doc/1"]], "reviewed": "2026-10-27",
            "accepted": "2026-10-27", "second_read": "2026-10-27", "eco": {}, "law": {},
            "pending_since": "2026-10-27T17:00:00+00:00"}
    unread = dict(card, id="gshow2", second_read=None)
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": [card, unread]} if "pending" in path else default)
    monkeypatch.setattr(main.base_data, "promoted", lambda: {"deals": [], "companies": {}})
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: (sent.append((method, payload)) or {"ok": True, "result": {"message_id": len(sent)}}))
    out = main.console_show_ready_cards()
    assert out == {"shown": 1}, out
    texts = [p["text"] for _m, p in sent]
    assert any("gshow1" in t for t in texts) and not any("gshow2" in t for t in texts), texts
    assert any("Покупатель" in t for t in texts), "карточка без строк сторон"
    assert any(p.get("parse_mode") == "HTML" for _m, p in sent), "проект поста без разметки"
    # Второй раз та же карточка не уходит — сервер помнит показ.
    assert main.console_show_ready_cards() == {"shown": 0}
    # Показ занимается ДО отправки (13 ноября 2026, g16da1d05 пришла дважды):
    # второй поток с тем же списком готовых карточек получает отказ по ключу.
    db = console.get_session()
    try:
        assert not console._claim_show(db, "gshow1"), "показ занят повторно"
    finally:
        db.close()
    r = client.get("/api/moderation/shown", params={"token": "тайна"})
    assert r.status_code == 200 and "gshow1" in r.json()["cards"]
    assert r.json()["cards"]["gshow1"].get("post_preview"), "снимок поста не сохранен"
    # Рутина занимает показ ДО отправки (13 ноября 2026, «Библио-Глобус» пришел
    # дважды): уже показанная карточка ей не достается, новая — достается раз.
    r = client.post("/api/moderation/shown", json={"token": "тайна", "claim": True, "cards": [{"id": "gshow1"}, {"id": "gnew9"}]})
    assert r.json() == {"claimed": ["gnew9"]}, r.json()
    r = client.post("/api/moderation/shown", json={"token": "тайна", "claim": True, "cards": [{"id": "gnew9"}]})
    assert r.json() == {"claimed": []}
    # Рутина тоже может записать показ: карточки и ключи сырья.
    r = client.post("/api/moderation/shown", json={"token": "тайна", "cards": [{"id": "gother"}], "raw": ["новостьпрозавод"]})
    assert r.json()["recorded"] == 2
    r = client.get("/api/moderation/shown", params={"token": "тайна"}).json()
    assert "gother" in r["cards"] and "новостьпрозавод" in r["raw"]
    assert client.get("/api/moderation/shown", params={"token": "чужой"}).status_code == 404


class _BrokenDb:
    """Сессия базы, у которой запись не проходит: как 17 ноября 2026, когда база
    сайта отвечала ошибкой на все подряд. `found` — что вернет чтение ключа."""

    def __init__(self, found=None):
        self.found, self.rolled_back = found, 0

    def add(self, row):
        pass

    def commit(self):
        from sqlalchemy.exc import OperationalError
        raise OperationalError("INSERT", {}, Exception("база не отвечает"))

    def rollback(self):
        self.rolled_back += 1

    def get(self, model, key):
        return self.found

    def close(self):
        pass


def test_show_claim_says_busy_only_when_the_key_exists(client, monkeypatch):
    """17 ноября 2026 (gcdfb645f): любая ошибка базы при захвате показа читалась как
    «уже показал другой» — ручка отвечала 200 с пустым списком, и рутина ставила
    карточке отметки показа. «Занято» — только когда ключ показа есть; иначе ошибка
    с кодом, а сервер карточку не показывает и не помечает."""
    from sqlalchemy.exc import SQLAlchemyError
    _mod_env(monkeypatch)
    assert console._claim_show(_BrokenDb(found=object()), "gbusy") is False
    with pytest.raises(SQLAlchemyError):
        console._claim_show(_BrokenDb(), "gfree")

    def broken(db, card_id):
        raise SQLAlchemyError("база не отвечает")
    monkeypatch.setattr(console, "_claim_show", broken)
    r = client.post("/api/moderation/shown", json={"token": "тайна", "claim": True, "cards": [{"id": "gfree"}]})
    assert r.status_code == 503 and "claimed" not in r.json(), r.text
    # Сервер сам при сбое базы карточку не шлет.
    card = {"id": "gdown1", "title": "А купил Б", "status": "Закрыта", "date": "2026-11-16", "type": "M&A",
            "ind": "Ритейл", "buyer_name": "ООО «А»", "asset": "сеть «Б»", "reviewed": "2026-11-16",
            "accepted": "2026-11-16", "second_read": "2026-11-16", "eco": {}, "law": {},
            "src": [["Ъ", "https://www.kommersant.ru/doc/7"]]}
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": [card]} if "pending" in path else default)
    monkeypatch.setattr(main.base_data, "promoted", lambda: {"deals": [], "companies": {}})
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: sent.append(payload) or {"ok": True, "result": {"message_id": 1}})
    assert main.console_show_ready_cards() == {"shown": 0} and sent == []


def test_routine_can_release_its_show_claim_when_the_send_failed(client, monkeypatch):
    """Ревизия 17 ноября 2026: рутина заняла показ, а карточка в Telegram не ушла —
    захват снимается ручкой, и показ снова свободен. Карточку, показанную целиком
    (есть снимок поста), ручка не трогает."""
    _mod_env(monkeypatch)
    post = lambda path, **body: client.post(path, json=dict(body, token="тайна"))
    assert post("/api/moderation/shown", claim=True, cards=[{"id": "grel1"}]).json() == {"claimed": ["grel1"]}
    assert post("/api/moderation/shown", claim=True, cards=[{"id": "grel1"}]).json() == {"claimed": []}
    r = post("/api/moderation/shown/release", cards=[{"id": "grel1"}])
    assert r.status_code == 200 and r.json() == {"released": ["grel1"]}, r.text
    assert "grel1" not in client.get("/api/moderation/shown", params={"token": "тайна"}).json()["cards"]
    assert post("/api/moderation/shown", claim=True, cards=[{"id": "grel1"}]).json() == {"claimed": ["grel1"]}
    post("/api/moderation/shown", cards=[{"id": "grel2", "post_preview": "<b>Пост</b>"}])
    assert post("/api/moderation/shown/release", cards=[{"id": "grel2"}]).json() == {"released": []}
    assert "grel2" in client.get("/api/moderation/shown", params={"token": "тайна"}).json()["cards"]
    assert client.post("/api/moderation/shown/release", json={"token": "чужой", "cards": []}).status_code == 404


def test_server_waits_for_an_approved_card_that_left_the_queue_but_is_not_in_the_base(client, monkeypatch):
    """29 декабря 2026 (Selectel, g44155306 / gbea9d910): одобренная карточка ушла из очереди, прогон
    публикации встал на красном тесте, и двойник ушел владельцу на второе одобрение. Пока одобренная
    не доехала до базы, новых карточек не показываем; доехала — двойника ловит card_twin."""
    _mod_env(monkeypatch)
    url = "https://abireg.ru/newsitem/120702/"
    twin = {"id": "gbea9d910", "title": "«Т-Технологии» купили 58% Selectel", "status": "Закрыта", "date": "2026-12-25",
            "type": "M&A", "ind": "ИТ и интернет", "sum": "46,4 млрд ₽", "buyer_name": "«Т-Технологии»",
            "asset": "Selectel", "src": [["Абирег", url]], "reviewed": "2026-12-29", "accepted": "2026-12-29",
            "second_read": "2026-12-29", "eco": {}, "law": {}, "pending_since": "2026-12-29T07:42:50+00:00"}
    base = {"deals": [], "companies": {}}
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": [twin]} if "pending" in path else default)
    monkeypatch.setattr(main.base_data, "promoted", lambda: base)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: (sent.append((method, payload)) or {"ok": True, "result": {"message_id": len(sent)}}))
    db = get_session()
    try:
        row = ModerationDecision(deal_id="g44155306", verdict="approve", decided_by="111", consumed=True)
        db.add(row)
        db.commit()
        out = main.console_show_ready_cards()
        assert out["shown"] == 0 and "g44155306" in out["waiting_for"] and not sent, out
        base["deals"].append(dict(twin, id="g44155306", date="2026-12-29"))
        assert main.console_show_ready_cards() == {"shown": 0} and not sent, "двойник опубликованной карточки показан"
    finally:
        db.delete(row)
        db.commit()
        db.close()


def test_server_does_not_show_card_twin_of_a_base_deal(client, monkeypatch):
    """13 ноября 2026 («К+» / «Комфорт»): принятая карточка о сделке, которая уже
    есть в базе (та же статья, сумма и дата), сама в консоль не уходит; с причиной
    читателя «это другая сделка» — уходит."""
    _mod_env(monkeypatch)
    url = "https://www.vedomosti.ru/realty/articles/2026/11/10/1243876-fsk-vishla-iz-kapitala"
    card = {"id": "gtwin1", "title": "Группа «К+» купила у ФСК 50% управляющей компании «Комфорт»",
            "status": "Закрыта", "date": "2026-09-14", "type": "M&A", "ind": "Недвижимость", "sum": "700 млн ₽",
            "buyer_name": "Группа «К+»", "seller": "ГК ФСК", "asset": "50% УК «Комфорт»", "src": [["Ведомости", url]],
            "reviewed": "2026-11-13", "accepted": "2026-11-13", "second_read": "2026-11-13", "eco": {}, "law": {},
            "pending_since": "2026-11-13T15:05:00+00:00"}
    base = {"deals": [{"id": "gbase1", "title": "Группа «К+» купила 50% группы «Комфорт» у ГК ФСК", "status": "Закрыта",
                       "date": "2026-09-14", "sum": "700 млн ₽", "seller": "ГК ФСК",
                       "asset": "50% долей в группе «Комфорт»", "src": [["Ведомости", url]]}], "companies": {}}
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": [card]} if "pending" in path else default)
    monkeypatch.setattr(main.base_data, "promoted", lambda: base)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: (sent.append((method, payload)) or {"ok": True, "result": {"message_id": len(sent)}}))
    assert main.console_show_ready_cards() == {"shown": 0} and not sent, sent
    card["accepted_notes"] = {"checked": {"duplicate_card": "другой пакет: вторые 50%"}}
    assert main.console_show_ready_cards() == {"shown": 1}


def test_moderation_button_decision_is_stored_and_served(client, monkeypatch):
    """Кнопка под черновиком -> таблица -> API для рутины публикации.

    Решение принимает человек в Telegram, вебхук приходит на сайт, а применяет
    решение рутина в одноразовом контейнере, которой база сайта недоступна
    (приватная сеть хостинга). Таблица + API — единственный мост между ними.
    """
    _mod_env(monkeypatch)
    r = client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"data": "mod:gtest123:ok", "from": {"id": 111}}})
    assert r.status_code == 200
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gtest123"]
    assert rows and rows[0]["verdict"] == "approve" and rows[0]["decided_by"] == "111"
    # Примененное решение выдаваться больше не должно.
    r = client.post("/api/moderation/decisions/consume",
                    json={"token": "тайна", "ids": [rows[0]["id"]]})
    assert r.json()["consumed"] == 1
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    assert not [d for d in r.json()["decisions"] if d["deal_id"] == "gtest123"]


def test_milestone_button_decision_carries_the_tilde_separated_id(client, monkeypatch):
    """Раздел A (22 августа): кнопка «пост в канал»/«без поста» под вехой
    несет `deal_id~kind` в callback_data — регэксп в main.py обязан принять
    `~` (расширен вместе с `[\\w-]`), а решение в таблице обязано сохранить
    ИМЕННО эту составную строку — send_telegram.py режет ее сам, main.py ее
    не разбирает."""
    _mod_env(monkeypatch)
    r = client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"data": "mod:gmru-nspk-privatization~approval:post_ok",
                            "from": {"id": 111}}})
    assert r.status_code == 200
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gmru-nspk-privatization~approval"]
    assert rows and rows[0]["verdict"] == "post_yes"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def _wait_for(cond, seconds=5.0):
    import time as _time
    end = _time.time() + seconds
    while _time.time() < end:
        if cond():
            return True
        _time.sleep(0.05)
    return cond()


def test_milestone_goes_to_the_channel_on_the_button_without_waiting_for_the_routine(client, monkeypatch):
    """UniCredit, 5 октября 2026: конкурент написал о разрешении президента в
    19:30, мы — в 20:07. Кнопка «пост в канал» только записывала решение, а
    публиковала рутина раз в час. Теперь приток кладет готовый пост на сайт,
    и по кнопке сайт публикует его в основной канал сразу — один раз, даже
    если нажмут двое, — и пишет номер поста в решение для рутины."""
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-100777")
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append((method, p))
                        or {"ok": True, "result": {"message_id": 9001}})
    monkeypatch.setattr(console, "_milestone_already_out", lambda event_id: False)
    combo = "g%s~approval" % uuid.uuid4().hex[:8]
    draft = {"token": "тайна", "combo": combo, "event_id": combo.replace("~", "-"),
             "text": "📌 <b>Президент разрешил сделку</b>",
             "buttons": {"inline_keyboard": [[{"text": "Открыть карточку сделки", "url": "https://x"}]]},
             "route": ["main"]}
    assert client.post("/api/ops/milestone-draft", json=dict(draft, token="нет")).status_code == 404
    assert client.post("/api/ops/milestone-draft", json=dict(draft, combo="без тильды")).status_code == 400
    assert client.post("/api/ops/milestone-draft", json=draft).status_code == 200

    def channel_posts():
        return [p for m, p in sent if m == "sendMessage" and p.get("chat_id") == "-100777"]

    for who in (111, 222):
        client.post("/api/telegram/webhook/тайна", json={
            "callback_query": {"data": "mod:%s:post_ok" % combo, "from": {"id": who}}})
    assert _wait_for(lambda: len(channel_posts()) == 1)
    post = channel_posts()[0]
    assert post["text"] == draft["text"] and post["parse_mode"] == "HTML"
    assert post["reply_markup"] == draft["buttons"]

    def marks():
        rows = client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
        return [d for d in rows if d["deal_id"] == combo]
    assert _wait_for(lambda: any("9001" in (d["edited_text"] or "") for d in marks()))
    import time as _time
    _time.sleep(0.3)
    assert len(channel_posts()) == 1, "второе нажатие не должно выпустить пост еще раз"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [d["id"] for d in marks()]})


def test_site_leaves_realty_failed_and_already_posted_milestones_to_the_routine(monkeypatch):
    """Сайт публикует сам только в основной канал и только то, чего там еще
    нет. Пост в канал недвижимости (с перекрестной ссылкой), этап, уже
    вышедший по суткам молчания, и сбой Telegram остаются рутине."""
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-100777")
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "111")
    replies = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **p: replies.append(p) or {"ok": False, "description": "Too Many Requests"})
    db = get_session()
    try:
        def store(combo, route):
            db.add(AppSetting(key=main.MILESTONE_DRAFT_PREFIX + combo, value=json.dumps(
                {"event_id": combo.replace("~", "-"), "text": "этап", "buttons": None, "route": route})))
            decision = ModerationDecision(deal_id=combo, verdict="post_yes", decided_by="111")
            db.add(decision)
            db.commit()
            return decision.id
        tag = uuid.uuid4().hex[:8]
        realty = "r%s~closed" % tag
        assert main._instant_milestone_post(realty, store(realty, ["main", "realty"]), db) is None
        assert replies == []
        out = "o%s~closed" % tag
        monkeypatch.setattr(console, "_milestone_already_out", lambda event_id: True)
        assert main._instant_milestone_post(out, store(out, ["main"]), db) is None
        assert replies == []
        monkeypatch.setattr(console, "_milestone_already_out", lambda event_id: False)
        failed = "f%s~closed" % tag
        failed_id = store(failed, ["main"])
        assert main._instant_milestone_post(failed, failed_id, db) is None
        assert len(replies) == 1
        # Сбой не оставляет ни замка, ни отметки «публикую»: рутина выпустит этап.
        db.expire_all()
        assert db.get(AppSetting, main.MILESTONE_POSTED_PREFIX + failed) is None
        assert db.get(ModerationDecision, failed_id).edited_text is None
    finally:
        db.close()


def test_repeated_delivery_of_one_button_press_makes_one_decision(client, monkeypatch):
    """Одно нажатие — одно решение, даже если Telegram доставит его несколько раз.

    Telegram шлет апдейт заново, если вебхук не ответил вовремя, а человек,
    видя неотзывчивую кнопку, жмет еще. 7 сентября 2026 партнер так нажал
    «не сделка» шесть раз за две секунды, и в очередь легли шесть одинаковых
    решений. Для `drop` это просто шум, а для `take` — шесть карточек, для
    `post_yes` — шесть постов в канал: рутина применяет решения по одному.
    """
    _mod_env(monkeypatch)
    press = {"callback_query": {"id": "cb-1", "from": {"id": 222},
                                 "data": "mod:gtwice:take",
                                 "message": {"message_id": 7, "chat": {"id": 222},
                                              "text": "[сырье gtwice]"}}}
    for _ in range(3):
        client.post("/api/telegram/webhook/тайна", json=press)
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "gtwice"]
    assert len(rows) == 1, rows
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_a_card_in_the_base_whose_post_is_not_out_yet_still_takes_the_owner_text(monkeypatch):
    """29 октября 2026, Velle: карточка уже применена в базу, пост ждет pytest —
    ответ владельца своим текстом должен записаться, а не отбиться как
    «уже на сайте»; «уже на сайте» — только когда и пост вышел."""
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": []})
    monkeypatch.setattr(main.base_data, "promoted", lambda: {
        "deals": [{"id": "gV1"}, {"id": "gV2"}], "telegram_posts": {"gV2": 238}})
    assert not main._already_on_site("gV1")
    assert main._already_on_site("gV2")
    assert not main._already_on_site("gV3")


def test_old_draft_of_a_published_card_does_not_record_a_decision(client, monkeypatch):
    """13 октября 2026, «Медси»: карточка уже на сайте и в канале, а над ней в
    консоли висят старые черновики с кнопками. Нажатие и ответ текстом на
    проект поста не записывают решение и прямо говорят, что карточка вышла."""
    _mod_env(monkeypatch)
    calls = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: calls.append((method, payload)) or {"ok": True})
    monkeypatch.setattr(console, "_already_on_site", lambda did: did == "gpublished")
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"id": "cb-pub", "from": {"id": 222}, "data": "mod:gpublished:ok",
                            "message": {"message_id": 9, "chat": {"id": 222}, "text": "[карточка gpublished]"}}})
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": "Новый текст поста целиком, длинный, чтобы не сойти за вопрос или реплику.\n\nПокупатель: А",
        "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 10, "text": "📣 [пост gpublished] — В КАНАЛ, на проверку"}}})
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "gpublished"]
    assert rows == [], rows
    said = " ".join(str(p.get("text")) for _m, p in calls)
    assert "уже на сайте" in said, calls


def test_button_press_is_answered_before_the_message_is_edited(client, monkeypatch):
    """Ответ на нажатие идет ПЕРВЫМ, до правки сообщения.

    Пока бот не ответил, у человека на кнопке крутится индикатор — и это
    ровно то, что он описывает словами «кнопка не нажимается». Если правка
    сообщения подвисает или падает (сайт перезапускается, сообщение старше
    суток), нажатие не должно выглядеть потерянным: решение уже записано.
    """
    _mod_env(monkeypatch)
    calls = []

    def fake(method, **payload):
        calls.append(method)
        if method == "editMessageText":
            return None  # так ведет себя настоящий tg_api при сбое: тихий None
        return {"ok": True}

    monkeypatch.setattr(main.notification_service, "tg_api", fake)
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"id": "cb-2", "from": {"id": 222}, "data": "mod:gorder:ok",
                            "message": {"message_id": 8, "chat": {"id": 222},
                                         "text": "[карточка gorder]"}}})
    assert calls and calls[0] == "answerCallbackQuery", calls
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "gorder"]
    assert len(rows) == 1 and rows[0]["verdict"] == "approve"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_button_press_keeps_bold_and_links_in_the_stamped_message(client, monkeypatch):
    """Строка «— решение (кто)» дописывается к сообщению без потери разметки.

    Telegram отдает жирный и ссылки отдельно от текста (`entities`); правка
    одним текстом их стирала, и проект поста после нажатия становился
    серым (8 октября 2026, «Дом.РФ»/ЦНТИ)."""
    _mod_env(monkeypatch)
    edits = []

    def fake(method, **payload):
        if method == "editMessageText":
            edits.append(payload)
        return {"ok": True}

    monkeypatch.setattr(main.notification_service, "tg_api", fake)
    entities = [{"type": "bold", "offset": 18, "length": 9},
                {"type": "text_link", "offset": 28, "length": 5, "url": "https://74.ru/x"}]
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"id": "cb-3", "from": {"id": 222, "first_name": "Борис"},
                            "data": "mod:gbold:post_ok",
                            "message": {"message_id": 9, "chat": {"id": 222},
                                         "text": "[пост gbold] проект Заголовок 74.ru",
                                         "entities": entities}}})
    for _ in range(50):
        if edits:
            break
        time.sleep(0.05)
    assert edits and edits[0]["entities"] == entities, edits
    assert edits[0]["text"].startswith("[пост gbold] проект Заголовок 74.ru\n\n— ")
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "gbold"]
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [r["id"] for r in rows]})


def test_moderation_reply_with_text_overrides_the_post(client, monkeypatch):
    """Ответ на сообщение-черновик с текстом = «опубликовать вот с этим текстом».

    Личный чат с ботом: chat.id и from.id у Telegram совпадают, но проверка
    обязана идти по from.id (отправитель), а не по chat.id (куда упало
    сообщение) — иначе следующий тест на группе не смог бы отличить
    «разрешить всем» от «не разрешить никому».
    """
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 222}, "from": {"id": 222}, "text": "Наш вариант поста",
                     "reply_to_message": {"text": "[черновик gtest456]\nПроект поста…"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gtest456"]
    assert rows and rows[0]["edited_text"] == "Наш вариант поста"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_moderation_reply_in_a_shared_group_checks_the_sender_not_the_group(client, monkeypatch):
    """Владелец и партнер обсуждают черновики в общей группе — а не в личке.

    В группе `chat.id` один на всех участников (сама группа), а `from.id` —
    личный id того, кто написал. Проверка по chat.id в группе либо пустила бы
    ЛЮБОГО участника группы (chat.id совпал бы с «разрешенным» случайно), либо
    не пустила бы НИКОГО (chat.id группы никогда не совпадает с личными id из
    TELEGRAM_REVIEW_CHAT_IDS) — оба исхода одинаково сломаны. Правильная
    проверка идет по from.id и не зависит от того, где физически идет разговор.
    """
    _mod_env(monkeypatch)
    GROUP_CHAT_ID = -1001234567890  # id группы — Telegram делает их отрицательными
    # Партнер (id 222, входит в TELEGRAM_REVIEW_CHAT_IDS) пишет в общей группе.
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": GROUP_CHAT_ID}, "from": {"id": 222},
                     "text": "Публикуем с моей правкой",
                     "reply_to_message": {"text": "[черновик gtest-group]\nПроект поста…"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gtest-group"]
    assert rows, "решение участника группы, у которого есть право, потеряно"
    assert rows[0]["edited_text"] == "Публикуем с моей правкой"
    assert rows[0]["decided_by"] == "222", "записан не тот, кто фактически ответил"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})

    # Посторонний участник той же группы (не входит в TELEGRAM_REVIEW_CHAT_IDS)
    # решений оставлять не может, хотя chat.id у него тот же самый.
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": GROUP_CHAT_ID}, "from": {"id": 999},
                     "text": "А давайте я тоже решу",
                     "reply_to_message": {"text": "[черновик gtest-group-2]\nПроект поста…"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    assert not [d for d in r.json()["decisions"] if d["deal_id"] == "gtest-group-2"]


def test_moderation_rejects_strangers_and_bad_tokens(client, monkeypatch):
    """Право решать — только у владельца и партнера; API — только с токеном.

    Бота может найти кто угодно: нажатая чужим человеком кнопка не должна
    публиковать карточки.
    """
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"data": "mod:gstranger:ok", "from": {"id": 999}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    assert not [d for d in r.json()["decisions"] if d["deal_id"] == "gstranger"]
    assert client.get("/api/moderation/decisions", params={"token": "чужой"}).status_code == 404
    # Без настроенного секрета мост закрыт совсем, а не открыт всем.
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET")
    monkeypatch.delenv("MODERATION_TOKEN", raising=False)
    assert client.get("/api/moderation/decisions", params={"token": ""}).status_code == 404


def test_approve_publishes_only_on_decision_and_respects_hold():
    """Исходы модерации: решение, «придержать», ожидание.

    До 12 ноября 2026 сутки молчания публиковали карточку как есть. Владелец:
    «Отмени правило молчания 1 день что выпускается пост. Теперь если вдруг
    мы не отреагировали, то пиши мне и артему в личку, что такой-то пост не
    опубликован». Теперь молчание — ожидание с причиной «ждет решения N ч».
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    fresh = (now - timedelta(hours=2)).isoformat(timespec="seconds")
    stale = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    # `reviewed` стоит у всех, кроме a7: с 9 августа НЕПРОЧИТАННАЯ карточка не
    # выходит по молчанию — черновик собран из заголовка, и публиковать его
    # «как есть» значит выпускать каркасные дефекты (см. approve.plan_actions).
    cards = [
        {"id": "a1", "title": "решили опубликовать", "draft_sent": True, "pending_since": fresh,
         "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        {"id": "a2", "title": "решили придержать",   "draft_sent": True, "pending_since": fresh,
         "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        {"id": "a3", "title": "молчание сутки",      "draft_sent": True, "pending_since": stale,
         "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        {"id": "a4", "title": "еще ждем",            "draft_sent": True, "pending_since": fresh,
         "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        {"id": "a5", "title": "придержана раньше",   "draft_sent": True, "pending_since": stale,
         "held": True, "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        # Черновик, который никому не разослали, по таймауту НЕ публикуется:
        # молчание — согласие только того, кто сообщение получил.
        {"id": "a6", "title": "не рассылался",       "pending_since": stale,
         "reviewed": "2026-08-09", "accepted": "2026-08-09"},
        # А этот разослан и отмолчался сутки, но НЕ ПРОЧИТАН против источника —
        # и потому тоже ждет. Владелец 9 августа: «косячные карточки не должны
        # появляться, пока не изучена статья».
        {"id": "a7", "title": "не прочитана",        "draft_sent": True, "pending_since": stale},
    ]
    decisions = [
        {"deal_id": "a1", "verdict": "approve", "edited_text": "текст владельца"},
        {"deal_id": "a2", "verdict": "hold"},
    ]
    publish, hold, wait, discard = approve.plan_actions(cards, decisions, now)
    assert {c["id"] for c, _o, _w in publish} == {"a1"}
    assert next(o for c, o, _ in publish if c["id"] == "a1") == "текст владельца"
    assert {c["id"] for c, _w in hold} == {"a2"}
    assert {c["id"] for c, _w in wait} == {"a3", "a4", "a5", "a6", "a7"}
    assert next(w for c, w in wait if c["id"] == "a3") == "ждет решения 30 ч"
    assert "не прочитана" in next(w for c, w in wait if c["id"] == "a7")


def test_webhook_subscribes_to_button_clicks_not_only_messages():
    """Забыть callback_query в ALLOWED_UPDATES — значит зарегистрировать вебхук,
    на который кнопки молча не доходят: Telegram их просто не шлет, если тип
    не в списке, а «зарегистрировано» при этом печатается как успех. Ровно
    так и было до 5 августа: модерация написана целиком, а ее кнопки были бы
    невидимы боту, потому что регистрация вебхука просила только 'message'.
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/publish")))
    import setup_telegram_webhook as w
    assert "callback_query" in w.ALLOWED_UPDATES
    assert "message" in w.ALLOWED_UPDATES


def test_send_targets_prefers_the_shared_group_over_personal_dms(monkeypatch):
    """TELEGRAM_REVIEW_GROUP_ID — куда слать; TELEGRAM_REVIEW_CHAT_IDS — кто решает.

    Это разные переменные с разным смыслом, и перепутать их легко: если бы
    отправка шла по группе, а авторизация проверялась бы тоже по группе,
    ответ любого ее участника засчитывался бы за решение — ровно тот баг,
    который поймал предыдущий тест на уровне вебхука. Здесь проверяется
    только выбор адреса отправки.

    `console_topics.review_group_id()` с 4 сентября 2026 сначала спрашивает
    сайт о свежем id супергруппы (реальный сетевой запрос) — без мока тест
    бил бы в боевой projectcompass.ru и получал ЕГО текущий ответ вместо
    проверки резервной логики по переменным окружения; подменяем функцию,
    чтобы тест не зависел от сети и от состояния прода.
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import send_drafts
    monkeypatch.setattr(send_drafts.console_topics, "review_group_id", lambda: None)
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "111, 222")
    monkeypatch.delenv("TELEGRAM_REVIEW_GROUP_ID", raising=False)
    assert send_drafts.send_targets() == ["111", "222"]
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-1001234567890")
    assert send_drafts.send_targets() == ["-1001234567890"]
    # Список авторизованных решать при этом не меняется — это отдельная величина.
    assert send_drafts.reviewers() == ["111", "222"]


def test_bot_answers_bare_start_and_help(client, monkeypatch):
    """Голый «/start» раньше не делал НИЧЕГО и молчал.

    Человек писал боту и получал тишину, неотличимую от поломки: ни ответа, ни
    ошибки. Тот же класс, что E9 — отсутствие ошибки читается как успех.
    """
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    # Консоль живет в группе: там «/start» участника — справка модерации.
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": -1001234567890, "type": "supergroup"}, "from": {"id": 111},
                    "text": "/start"}})
    assert sent, "«/start» остался без ответа"
    method, body = sent[0]
    assert method == "sendMessage"
    # Ответ объясняет, ЧТО человек может сделать, а не просто здоровается.
    assert "опубликовать" in body["text"].lower()
    # И показывает это кнопками: текстом непонятно, что вообще можно нажать.
    assert body.get("reply_markup", {}).get("inline_keyboard")
    # В личке тот же участник консоли получает /help — справку модерации.
    sent.clear()
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 111, "type": "private"}, "from": {"id": 111}, "text": "/help"}})
    assert sent and "опубликовать" in sent[0][1]["text"].lower()


def test_bot_queue_command_survives_the_group_suffix(client, monkeypatch):
    """В группе Telegram шлет «/queue@compass_bot», а не «/queue».

    Правило, написанное под личный чат, в группе молча не срабатывает: команда
    отправлена, бот молчит, причина невидима. Суффикс обязателен к отрезанию.
    """
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": -1001234567890}, "from": {"id": 222},
                     "text": "/queue@compass_bot"}})
    assert sent, "команда с суффиксом бота осталась без ответа"
    text = sent[0][1]["text"].lower()
    assert "на проверке" in text or "очередь пуста" in text

    # Посторонний в той же группе состав очереди не получает.
    sent.clear()
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": -1001234567890}, "from": {"id": 999}, "text": "/queue"}})
    assert sent and "только владельцу и партнеру" in sent[0][1]["text"]


def test_queue_report_shows_three_console_blocks():
    """/queue говорит на языке трех типов сообщений консоли.

    До 5 августа сырье показывалось строкой «кнопкой не решаются» и жило только
    файлом в git. По решению владельца оно теперь решается кнопками под своим
    сообщением (⚠️), поэтому сводка обязана считать его ЖДУЩИМ решения, а не
    справочным, — и отдельно от карточек предпросмотра (🗂📣): у них разные
    правила молчания (карточки по молчанию выходят, сырье — никогда).
    """
    report = main._queue_report()
    assert "🗂📣" in report or "Очередь пуста" in report
    if "⚠️" in report:
        assert "ждут вашего слова" in report.lower()
        assert "кнопками" in report.lower()


def test_post_no_is_a_modifier_and_does_not_hold_the_card():
    """«Без поста» — модификатор канала, а не вердикт по карточке.

    Старый план считал «любой не-approve вердикт» придержанием: post_no
    остановил бы публикацию карточки на сайт, хотя человек сказал ровно
    обратное — «карточку выпускай, канал промолчи».
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    stale = (now - timedelta(hours=30)).isoformat(timespec="seconds")
    cards = [{"id": "p1", "title": "карточка без поста", "draft_sent": True,
              "pending_since": stale, "reviewed": "2026-08-09", "accepted": "2026-08-09"}]
    decisions = [{"deal_id": "p1", "verdict": "post_no", "created_at": "x"}]
    publish, hold, wait, discard = approve.plan_actions(cards, decisions, now)
    assert not hold, "post_no придержал карточку — это модификатор, а не вердикт"
    # Молчание не публикует (12 ноября 2026): карточка ждет «Опубликовать».
    assert not publish and [c["id"] for c, _w in wait] == ["p1"]
    publish, hold, _w, _d = approve.plan_actions(
        cards, decisions + [{"deal_id": "p1", "verdict": "approve", "created_at": "y"}], now)
    assert not hold and {c["id"] for c, _o, _w in publish} == {"p1"}
    # …а сам модификатор читается отдельной выборкой.
    assert approve.last_by_deal(decisions, approve.POST_VERDICTS)["p1"]["verdict"] == "post_no"


def test_approved_joint_post_publishes_all_its_cards():
    """«📣 Пост одобрен» под общим постом одобряет и все его карточки.

    16 октября 2026 (указ № 738): партнер одобрил общий пост утром, а
    карточки ждали суток молчания, пост ждал карточек — к ночи не вышло
    ничего. Свое «придержать» у отдельной карточки сильнее.
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    fresh = now.isoformat(timespec="seconds")
    base = {"draft_sent": True, "pending_since": fresh,
            "reviewed": "2026-10-16", "accepted": "2026-10-16"}
    cards = [dict(base, id="j1", post_covers=["j1", "j2", "j3"]),
             dict(base, id="j2", no_post=True), dict(base, id="j3", no_post=True),
             dict(base, id="other")]
    decisions = [{"deal_id": "j1", "verdict": "post_yes", "created_at": "a"},
                 {"deal_id": "j3", "verdict": "hold", "created_at": "b"}]
    publish, hold, wait, _discard = approve.plan_actions(cards, decisions, now)
    assert {c["id"] for c, _o, _w in publish} == {"j1", "j2"}
    assert {c["id"] for c, _w in hold} == {"j3"}
    assert {c["id"] for c, _w in wait} == {"other"}


def test_raw_drafts_need_a_button_and_never_publish_on_silence():
    """Сырье решается только кнопкой: молчание не делает его сделкой.

    Ворота эти черновики уже не пропустили; таймаут «молчание — согласие»
    существует только для карточек, ПРОШЕДШИХ ворота.
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    drafts = [{"draft_id": "d1", "title": "взять"},
              {"draft_id": "d2", "title": "бросить"},
              {"draft_id": "d3", "title": "молчание — ничего не происходит"}]
    decisions = [{"deal_id": "d1", "verdict": "take"},
                 {"deal_id": "d2", "verdict": "drop"}]
    take, drop = approve.plan_raw(drafts, decisions)
    assert [d["draft_id"] for d in take] == ["d1"]
    assert [d["draft_id"] for d in drop] == ["d2"]


def test_plan_raw_skips_a_draft_already_recorded_as_decided():
    """Решение, уже примененное и записанное в `decided_raw`, не применяется
    повторно — даже если сайт все еще считает его «живым».

    Это и есть предохранитель от Wegosty 21 августа: `--consume` теперь
    отдельный шаг ПОСЛЕ git push, а значит между `--write` и подтверждением
    сайту есть окно, где решение локально уже применено, а сайт еще не
    знает об этом. Без проверки `decided_raw` следующий прогон увидел бы то
    же «живое» решение и создал бы ВТОРУЮ карточку того же черновика —
    `to_card()` каждый раз генерирует новый случайный id, второй раз не
    заметит, что первый уже был."""
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    drafts = [{"draft_id": "d1", "title": "уже применено"}]
    decisions = [{"deal_id": "d1", "verdict": "take"}]
    take, drop = approve.plan_raw(drafts, decisions, decided_raw={"d1": "take"})
    assert not take and not drop, "решение уже в decided_raw — применять снова нельзя"
    # без decided_raw (как раньше) оно бы прошло — проверяем, что тест не
    # проходит просто потому, что данные сломаны
    take2, _ = approve.plan_raw(drafts, decisions, decided_raw={})
    assert [d["draft_id"] for d in take2] == ["d1"]


def test_approve_main_deduplicates_the_same_raw_draft_across_hold_files(tmp_path, monkeypatch):
    """Один и тот же черновик, перенесенный в НЕСКОЛЬКО дневных hold-файлов
    (он там лежит, пока по нему нет решения), не должен породить несколько
    карточек на одно решение «в работу».

    Ровно так родились три карточки-близнеца 21 августа
    (g855e50b1/gf544dd13/g5cba276f) из одного и того же draft_id d59961733,
    лежавшего в трех дневных файлах сразу — `plan_raw` видел его три раза
    в объединенном списке `raw_all`."""
    import json
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    import promote
    import send_drafts
    # Взятый черновик рассылается в консоль сразу — не тот путь, который
    # проверяет этот тест; подменяем на заглушку, чтобы не задеть реальные
    # static/data/*.json (send_drafts.py считает свои ROOT/DATA/PENDING
    # независимо от approve.py, монкипатч ROOT/DATA/PENDING его не коснется).
    monkeypatch.setattr(send_drafts, "main", lambda write=False: 0)

    hold_dir = tmp_path / "data" / "inbox" / "hold"
    hold_dir.mkdir(parents=True)
    draft = {"draft_id": "dup1", "title": "Один и тот же черновик",
             "date": "2026-08-01", "src": [["Источник", "https://example.invalid/x"]],
             "sum": None, "type": "Инвестиция", "status": None, "events": [],
             "buyer_name": None, "asset": "Тест", "seller": None, "ind": "ИТ и интернет"}
    for day in ("2026-08-18", "2026-08-19", "2026-08-21"):
        (hold_dir / ("%s.json" % day)).write_text(
            json.dumps({"drafts": [draft]}, ensure_ascii=False), encoding="utf-8")

    monkeypatch.setattr(approve, "ROOT", str(tmp_path))
    monkeypatch.setattr(approve, "PENDING", str(tmp_path / "pending.json"))
    monkeypatch.setattr(approve, "DATA", str(tmp_path / "deals.json"))
    monkeypatch.setattr(promote, "STATE", str(tmp_path / "moderation_state.json"))
    (tmp_path / "pending.json").write_text(json.dumps({"cards": []}), encoding="utf-8")
    (tmp_path / "deals.json").write_text(
        json.dumps({"deals": [], "companies": {}}), encoding="utf-8")
    monkeypatch.setattr(approve, "fetch_decisions",
                        lambda: ([{"deal_id": "dup1", "verdict": "take", "id": 1}], None))

    approve.main(write=True)

    pending = json.loads((tmp_path / "pending.json").read_text(encoding="utf-8"))
    assert len(pending["cards"]) == 1, (
        "один draft_id в трех hold-файлах породил %d карточек вместо одной"
        % len(pending["cards"]))


def test_webhook_routes_raw_and_post_buttons(client, monkeypatch):
    """Кнопки трех типов сообщений дают три разных класса вердиктов."""
    _mod_env(monkeypatch)
    for data, verdict in (("mod:d9тест:take", "take"), ("mod:d9тест2:drop", "drop"),
                          ("mod:g9тест:post_no", "post_no")):
        client.post("/api/telegram/webhook/тайна", json={
            "callback_query": {"data": data.replace("тест", "test"),
                                "from": {"id": 111}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    got = {d["deal_id"]: d["verdict"] for d in r.json()["decisions"]}
    assert got.get("d9test") == "take" and got.get("d9test2") == "drop"
    assert got.get("g9test") == "post_no"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна",
                      "ids": [d["id"] for d in r.json()["decisions"]]})


def test_reply_to_card_message_becomes_a_note_not_a_publication(client, monkeypatch):
    """Ответ на [карточка <id>] — заметка для рутины, а не команда публиковать.

    Заметка применяется через review.py с его проверками цитат; будь она
    вердиктом approve, любой комментарий («дата какая-то странная») публиковал
    бы карточку немедленно.
    """
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 111}, "from": {"id": 111},
                     "text": "дата не та — в источнике сказано 4 мая",
                     "reply_to_message": {"text": "🗂 [карточка gnote1] — НА САЙТ"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gnote1"]
    assert rows and rows[0]["verdict"] == "note"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_note_reply_is_acked_instantly_and_carries_a_reply_target(client, monkeypatch):
    """Раздел C MILESTONES_BRIEF.md (22 августа): заметка получает мгновенное
    подтверждение прямо в исходном сообщении («— 💬 Заметка принята»), а
    решение несет chat_id/reply_message_id — иначе рутине нечем ответить
    реплаем позже (read_notes.py --reply). До этого заметка тонула молча:
    второй человек в группе не видел, принята ли она вообще.
    """
    _mod_env(monkeypatch)
    calls = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: calls.append((method, kw)) or {"ok": True})
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 111}, "from": {"id": 111, "first_name": "Борис"},
                     "text": "это отдельная веха, а не новая сделка",
                     "reply_to_message": {"message_id": 777,
                                          "text": "📌 [карточка gnote2] — НА САЙТ"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gnote2"]
    assert rows and rows[0]["verdict"] == "note"
    # Мост для рутины: без этих двух полей read_notes.py --reply ответить не сможет.
    assert rows[0]["chat_id"] == "111"
    assert rows[0]["reply_message_id"] == 777
    # Мгновенное подтверждение — штамп в ТО ЖЕ сообщение, editMessageText,
    # не отдельное новое сообщение (которое легко потерять среди прочих).
    edits = [kw for method, kw in calls if method == "editMessageText"]
    assert edits, "заметка не получила мгновенного подтверждения"
    assert edits[0]["message_id"] == 777
    assert "Заметка принята" in edits[0]["text"] and "Борис" in edits[0]["text"]
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_reply_to_inn_queue_message_becomes_a_namespaced_note(client, monkeypatch):
    """Этап 3, П3''': ответ на [инн <id компании>] — заметка, а deal_id несет
    префикс «инн~», а не голый id компании. Семь id в базе уже совпадают
    между сделками и компаниями (citibank и другие кураторские слаги) — без
    префикса заметка о номере ИНН могла бы быть прочитана как заметка о
    карточке сделки с тем же id."""
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 111}, "from": {"id": 111},
                     "text": "7740000076",
                     "reply_to_message": {"text": "⚠️ [инн citibank] — НУЖЕН ИНН"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "инн~citibank"]
    assert rows and rows[0]["verdict"] == "note"
    assert rows[0]["edited_text"] == "7740000076"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_reply_to_homonym_queue_message_uses_a_different_namespace(client, monkeypatch):
    """Этап 9, П8-9: ответ на [инн-омоним <id>] — заметка со своим префиксом
    «инн-омоним~», отдельным от «инн~». Компания уже есть в реестре как
    no_match, и запись нужно ПРАВИТЬ на месте — смешение с обычной
    очередью «нужен ИНН» (которая ДОПИСЫВАЕТ новую запись) дало бы дубль
    company_id, запрещенный тестом реестра."""
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 111}, "from": {"id": 111},
                     "text": "7736207543",
                     "reply_to_message": {
                         "text": "🔁 [инн-омоним g354705fa] — ПОВТОРНЫЙ ВОПРОС"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "инн-омоним~g354705fa"]
    assert rows and rows[0]["verdict"] == "note"
    assert rows[0]["edited_text"] == "7736207543"
    # Не тот же namespace, что у обычной очереди — старый тест того же id
    # не должен был бы ее увидеть.
    assert not [d for d in r.json()["decisions"] if d["deal_id"] == "инн~g354705fa"]
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_approve_reply_does_not_carry_a_note_reply_target(client, monkeypatch):
    """Только заметки (verdict='note') несут chat_id/reply_message_id —
    решению approve отвечать реплаем не нужно, оно уже подтверждается штампом
    у кнопок (_mark_decided). Смешивать нельзя: иначе рутина попытается
    ответить реплаем и на публикацию поста тоже, что не входит в контракт."""
    _mod_env(monkeypatch)
    monkeypatch.setattr(main.notification_service, "tg_api", lambda *a, **kw: {"ok": True})
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"chat": {"id": 222}, "from": {"id": 222},
                     "text": "Наш вариант поста",
                     "reply_to_message": {"message_id": 888,
                                          "text": "[черновик gnote3]\nПроект поста…"}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    rows = [d for d in r.json()["decisions"] if d["deal_id"] == "gnote3"]
    assert rows and rows[0]["verdict"] == "approve"
    assert rows[0]["chat_id"] is None and rows[0]["reply_message_id"] is None
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна", "ids": [rows[0]["id"]]})


def test_discard_kills_the_card_and_beats_the_silence_timeout():
    """«Выкинуть» сильнее и «придержать», и таймаута молчания.

    Просьба владельца 6 августа: нероссийский контур и не-M&A не «придержать
    навечно», а убрать совсем. Критично, чтобы discard побеждал таймаут: без
    этого выкинутая карточка с истекшими сутками все равно ушла бы на сайт.
    """
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    stale = (now - timedelta(hours=48)).isoformat(timespec="seconds")
    cards = [{"id": "x1", "title": "выкинутая, сутки прошли",
              "draft_sent": True, "pending_since": stale}]
    decisions = [{"deal_id": "x1", "verdict": "discard"}]
    publish, hold, wait, discard = approve.plan_actions(cards, decisions, now)
    assert not publish and not hold
    assert {c["id"] for c, _w in discard} == {"x1"}


def test_webhook_discard_button_and_edit_hint(client, monkeypatch):
    """🗑 пишет вердикт discard; ✏️ — только подсказка, НЕ решение."""
    _mod_env(monkeypatch)
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"data": "mod:gdel1:discard", "from": {"id": 111}}})
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"data": "mod:gdel2:edit", "from": {"id": 111}}})
    r = client.get("/api/moderation/decisions", params={"token": "тайна"})
    got = {d["deal_id"]: d["verdict"] for d in r.json()["decisions"]}
    assert got.get("gdel1") == "discard"
    assert "gdel2" not in got, "кнопка «изменить» не должна оставлять вердикт"
    client.post("/api/moderation/decisions/consume",
                json={"token": "тайна",
                      "ids": [d["id"] for d in r.json()["decisions"]]})


# ---------- панель основателей и меню бота (9 августа 2026) ----------

def test_ops_dashboard_is_closed_without_the_token(client):
    """Состав очереди и незаконченная работа — не для публичного показа."""
    assert client.get("/ops").status_code == 404
    assert client.get("/ops?token=неверный").status_code == 404
    assert client.get("/api/ops/summary").status_code == 404


def test_ops_dashboard_opens_with_the_token(client, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "тайна")
    r = client.get("/ops?token=тайна")
    assert r.status_code == 200
    assert "панель основателей" in r.text
    # Подписи называют МНОЖЕСТВО, а не только величину (урок CLAUDE.md).
    assert "сделок на сайте" in r.text
    assert "ждут кнопки — без нее не выйдут" in r.text
    assert "выйдут сами" not in r.text   # молчание не публикует с 12.11.2026


def test_ops_summary_counts_the_same_numbers_as_the_page(client, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "тайна")
    n = client.get("/api/ops/summary?token=тайна").json()
    for key in ("deals", "companies", "added_week", "queue_soon", "queue_unread", "queue_held",
                "unread", "from_ingest", "thin_2026", "published"):
        assert isinstance(n[key], int), key
    assert n["deals"] > 1000, "база должна быть непустой"
    assert n["unread"] <= n["from_ingest"]


def test_ops_week_counter_ignores_bulk_import_days(monkeypatch):
    """«Добавлено за неделю» обязано считать приток, а не разовый импорт: в
    день переноса архива приезжают сотни карточек, и счетчик показывал бы
    бурный рост рынка вместо нашей же заливки (урок CLAUDE.md про метку
    «новое»). День с более чем 30 карточками — импорт, а не новости."""
    from datetime import datetime, timedelta, timezone
    today = datetime.now(timezone.utc).date()
    bulk_day = (today - timedelta(days=2)).isoformat()
    drip_day = (today - timedelta(days=1)).isoformat()
    fake = {"deals": [{"id": "b%d" % i, "added": bulk_day} for i in range(50)]
                     + [{"id": "d%d" % i, "added": drip_day} for i in range(3)],
            "companies": {}, "telegram_posts": {}}

    def fake_read(path, default):
        return {"cards": []}

    monkeypatch.setattr(core, "_read_json", fake_read)
    # База читается через общий кэш `base_data` (заведен 8 сентября 2026
    # против OOM), а не своим json.load на каждый вызов, — подменяем его.
    monkeypatch.setattr(main.base_data, "promoted", lambda: fake)
    n = main._ops_numbers()
    assert n["added_week"] == 3, "день с 50 карточками — импорт, его считать нельзя"


def test_bot_start_offers_buttons_instead_of_a_wall_of_text():
    """Голый текст не показывает, что вообще можно нажать: команду приходилось
    помнить наизусть."""
    menu = main._bot_menu()["inline_keyboard"]
    data = [b["callback_data"] for row in menu for b in row]
    # Кнопки ведут туда, где можно РЕШАТЬ, а не только смотреть: очередь,
    # придержанное и сомнительные приходят карточками со своими кнопками.
    assert "show:soon" in data and "show:held" in data and "show:raw" in data
    assert "show:unread" in data
    assert "menu:stats" in data
    for row in menu:
        for button in row:
            assert button["text"].strip(), "кнопка без подписи"


def test_bot_help_speaks_to_a_partner_not_to_a_developer():
    """Справку читает партнер: никаких наших терминов и кодов бэклога."""
    text = main.BOT_HELP.lower()
    for jargon in ("g7", "pending", "from_ingest", "промоут", "драфт", "eco", "bulk"):
        assert jargon not in text, jargon
    assert "опубликовать" in text and "придержать" in text


def test_stats_report_is_readable_russian():
    """Сводка в боте — те же цифры, что на панели, но словами."""
    text = main._stats_report()
    assert "Сделок на сайте" in text and "Вы придержали" in text
    for jargon in ("G7", "pending", "from_ingest", "thin_2026"):
        assert jargon not in text


def test_queue_buttons_send_actionable_cards_not_a_plain_list(monkeypatch, tmp_path):
    """Список без кнопок — тупик: увидел и ничего не можешь сделать.

    Владелец 9 августа: «я так и не понял, как проверять те, которые
    придержаны». Первая версия присылала перечисление заголовков; теперь
    каждая карточка приходит своим сообщением с рабочими кнопками.
    """
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    monkeypatch.setattr(core, "_read_json", lambda path, default: {
        "cards": [{"id": "gh1", "title": "Придержанная сделка", "held": True,
                   "buyer_name": "«Покупатель»", "sum": "1 млрд ₽"},
                  {"id": "gs1", "title": "Выйдет сама", "buyer_name": "«Другой»",
                   "reviewed": "2026-08-01", "accepted": "2026-08-01", "draft_sent": True}],
    } if "pending" in path else default)

    main._send_queue_batch(-100, "held")
    buttons = [kw.get("reply_markup") for _m, kw in sent if kw.get("reply_markup")]
    assert buttons, "придержанные пришли без единой кнопки"
    data = [b["callback_data"] for row in buttons[0]["inline_keyboard"] for b in row]
    # Полный набор из четырех — тот же, что в исходном сообщении при первом
    # черновике (send_drafts.card_keyboard). Раньше /queue урезал до двух
    # (ok/discard для held, hold/discard для soon) — владелец 10 августа не
    # нашел кнопку «Опубликовать» у карточки, которая скоро выйдет сама.
    assert data == ["mod:gh1:ok", "mod:gh1:discard", "mod:gh1:edit"], data  # «Придержать» у карточки снято 10 ноября 2026
    # Заголовок и факты видны прямо в сообщении — решать можно не открывая сайт.
    card_text = [kw["text"] for _m, kw in sent if "gh1" in kw.get("text", "")][0]
    assert "Придержанная сделка" in card_text and "1 млрд ₽" in card_text

    sent.clear()
    main._send_queue_batch(-100, "soon")
    kb = [kw.get("reply_markup") for _m, kw in sent if kw.get("reply_markup")][0]
    data = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    assert data == ["mod:gs1:ok", "mod:gs1:discard", "mod:gs1:edit"], data  # «Придержать» у карточки снято 10 ноября 2026


def test_unread_card_is_not_counted_as_soon(monkeypatch):
    """«Скоро выйдет» и «ждет прочтения» — разные утверждения о карточке.

    До 18 августа «soon» значило просто «не придержана» — и непрочитанная
    карточка час за часом отчитывалась как «выйдет сама», хотя молчание ее
    никогда не публикует (approve.py, `plan_actions`): «Крупный комплекс в
    Ленобласти» и допэмиссия «М.видео» простояли так больше суток без
    единого изменения в отчете, и владелец не понимал, что вообще происходит.
    """
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    monkeypatch.setattr(core, "_read_json", lambda path, default: {
        "cards": [{"id": "gu1", "title": "Еще не прочитана", "buyer_name": "«Компания»"},
                  {"id": "gs1", "title": "Прочитана, ждет таймаута",
                   "buyer_name": "«Другая»", "reviewed": "2026-08-01", "accepted": "2026-08-01", "draft_sent": True}],
    } if "pending" in path else default)

    assert main._send_queue_batch(-100, "soon") == 1
    only_sent = [kw["text"] for _m, kw in sent if "gs1" in kw.get("text", "")]
    assert only_sent and "gu1" not in "".join(kw["text"] for _m, kw in sent)

    sent.clear()
    assert main._send_queue_batch(-100, "unread") == 1
    head = [kw["text"] for _m, kw in sent if "Ждут прочтения" in kw.get("text", "")]
    assert head, "заголовок непрочитанной очереди не отправлен"
    unread_card = [kw["text"] for _m, kw in sent if "gu1" in kw.get("text", "")]
    assert unread_card and "gs1" not in "".join(kw["text"] for _m, kw in sent)


def test_unaccepted_card_in_the_queue_says_nobody_read_it(monkeypatch):
    """Непроверенная карточка в /queue выглядела точно как готовая.

    21 сентября 2026 владелец открыл очередь и увидел «Корпорацию
    робототехники»: заголовок — обрезанное предложение из новости, покупатель
    со скобкой «[входит в АФК «Система»]», отрасль «Недвижимость» у складских
    роботов. Ворота сработали (карточка пришла кнопкой «это сделка — в
    работу», молчание ее не публикует), но сообщение об этом не говорило ни
    слова — и выглядело как «мусор пропустили». Теперь непринятая карточка
    начинается со строки о том, что ее никто не читал, а если приемка
    прочитала источник и не пропустила — первой идет ее причина. Кнопки
    остаются все четыре: их урезание — отдельная жалоба владельца 10 августа.
    """
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    monkeypatch.setattr(core, "_read_json", lambda path, default: {
        "cards": [{"id": "gu1", "title": "Сырой заголовок из новости",
                   "buyer_name": "«Компания» [входит в холдинг]"},
                  {"id": "gu2", "title": "Нероссийская сделка", "buyer_name": "Orlen",
                   "hold_reason": "обе стороны иностранные, рекомендую выкинуть"}],
    } if "pending" in path else default)

    main._send_queue_batch(-100, "unread")
    texts = [kw.get("text", "") for _m, kw in sent]
    raw = next(t for t in texts if "gu1" in t)
    assert "не сверили с источником" in raw, raw
    assert not [t for t in texts if "gu2" in t], \
        "прочитанная и отвергнутая приемкой карточка ждет решения, а не прочтения"
    keyboards = [kw["reply_markup"] for _m, kw in sent if "reply_markup" in kw]
    for kb in keyboards:
        buttons = [b["text"] for row in kb["inline_keyboard"] for b in row]
        # 28 октября 2026: у НЕПРОЧИТАННОЙ карточки кнопки «Опубликовать» нет —
        # явное решение сильнее защиты от каркасных дефектов, и владелец
        # увидел «Артмузу» с покупателем «Миллиардер Гомон» и кнопкой под ней.
        # Урок 10 августа (не урезать кнопки) — про прочитанные карточки.
        assert "✅ Опубликовать" not in buttons and "✋ Придержать" not in buttons, buttons
        assert buttons == ["✏️ Изменить", "🗑 Выкинуть"], buttons

    # …и владельцу не носится вовсе: прочитанную и не принятую карточку решает
    # рутина притока (владелец, 10 ноября 2026: «зачем выносить сомнительные, где
    # ты и сам можешь спокойно принять решение»).
    sent.clear()
    monkeypatch.setattr(main.os.path, "isdir", lambda p: False)
    main._send_queue_batch(-100, "raw")
    texts = [kw.get("text", "") for _m, kw in sent]
    assert any("Новости без вашего ответа" in t for t in texts), texts
    assert not [t for t in texts if "gu2" in t], texts


def test_queue_batch_says_out_loud_when_it_shows_only_a_part():
    """Умолчавший предел читается как «это все» — урок CLAUDE.md про консоль."""
    import inspect
    src = inspect.getsource(main._send_queue_batch)
    assert "Показаны первые" in src
    assert main.BATCH_LIMIT <= 10, "Telegram пускает ~20 сообщений в минуту"


def test_card_line_shows_every_source_not_just_the_first():
    """Урезанная строка «Источник: X» пряталa остальные источники карточки —

    владелец 19 августа принял карточку «HeadHunter»/Happy Job с четырьмя
    источниками и 1800+ знаками обогащенного текста за почти пустую именно
    по этой строке в консоли (там был виден только первый источник).
    """
    one_source = {"title": "Т", "src": [["Mergers.ru", "https://mergers.ru/x"]]}
    assert "Источник: Mergers.ru" in main._card_line(one_source)

    four_sources = {"title": "Т", "src": [
        ["Mergers.ru", "https://mergers.ru/x"], ["TAdviser", "https://tadviser.ru/x"],
        ["РБК Компании", "https://companies.rbc.ru/x"], ["Абирег", "https://abireg.ru/x"],
    ]}
    line = main._card_line(four_sources)
    assert "Источники (4)" in line
    for name in ("Mergers.ru", "TAdviser", "РБК Компании", "Абирег"):
        assert name in line, f"источник {name} пропал из строки"


def test_empty_queue_answers_instead_of_silence(monkeypatch):
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append(kw) or {"ok": True})
    monkeypatch.setattr(core, "_read_json",
                        lambda path, default: {"cards": []} if "pending" in path else default)
    # `_held_posts()` читает живую базу напрямую (base_data.promoted()), не
    # через core._read_json — без своего пэтча тест зависел от того, что на
    # сайте в этот момент нет ни одной придержанной, но не вышедшей карточки
    # (17 ноября 2026: `gcdfb645f` оказался придержан, и тест стал красным не
    # из-за кода, а из-за реального состояния базы).
    monkeypatch.setattr(console, "_held_posts", lambda: [])
    assert main._send_queue_batch(-100, "held") == 0
    assert any("пусто" in kw.get("text", "") for kw in sent)


def test_bot_help_explains_how_to_edit_a_card_and_a_post():
    """Владелец: «нужно, чтобы было понятно, как изменять карту, как изменять
    пост». Справка обязана объяснять оба пути ответом на сообщение."""
    text = main.BOT_HELP
    assert "станет текстом поста" in text
    assert "замечанием" in text and "по источнику" in text
    assert "callback" not in text.lower()


def test_bot_menu_offers_the_doubtful_queue_too():
    """Сомнительные (⚠️) до этого нельзя было вызвать заново — они приходили
    один раз и терялись в переписке."""
    data = [b["callback_data"] for row in main._bot_menu()["inline_keyboard"] for b in row]
    assert "show:raw" in data


def test_registry_sync_seeds_a_missing_company_and_survives_a_broken_row():
    """Профиль, заведенный в JSON-справочнике позже последнего `--seed`, не
    должен ронять стартовую загрузку ФНС.

    3 сентября 2026 в логах Timeweb: `Key (company_id)=(g113002a7-target) is
    not present in table "companies"` — запись юрлица уперлась во внешний
    ключ, IntegrityError не был ApiFnsError и потому не ловился, и весь
    стартовый скан прекращался на первой такой записи."""
    from pipeline.sync_fns import ensure_company_row
    from company_catalog import load_company_catalog
    from db.models import CompanyAlias

    known = next(iter(load_company_catalog()))
    db = get_session()
    try:
        db.query(CompanyAlias).filter_by(company_id=known).delete()
        db.query(Company).filter_by(id=known).delete()
        db.commit()
        assert db.get(Company, known) is None
        # Профиль есть в справочнике — досеивается по месту.
        assert ensure_company_row(db, known) is True
        db.commit()
        assert db.get(Company, known) is not None
        # Профиля нет нигде — честное False, а не исключение.
        assert ensure_company_row(db, "нет-такого-профиля") is False
    finally:
        db.close()


def test_channel_post_tells_the_console_the_private_channel_id(client, monkeypatch):
    """4 сентября 2026 канал сделали приватным, и публикация встала: у
    приватного канала нет @имени, `sendMessage` и `getChat` по имени отвечают
    «chat not found». Постить в него можно, но только по числовому id, а
    услышать этот id больше неоткуда — его приносит сам Telegram в посте
    канала. Сайт обязан назвать его в консоли: иначе адрес знает только
    Telegram, и никто из людей."""
    _mod_env(monkeypatch)
    import main as main_module
    main_module._CHANNEL_IDS_TOLD.clear()
    sent = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)))
    r = client.post("/api/telegram/webhook/тайна", json={
        "channel_post": {"message_id": 5,
                         "chat": {"id": -1001234567890, "type": "channel",
                                  "title": "Проект Компас"},
                         "text": "тест"}})
    assert r.status_code == 200
    texts = [kw.get("text", "") for method, kw in sent if method == "sendMessage"]
    assert texts, "сайт промолчал про канал"
    assert "Проект Компас" in texts[0], texts[0]
    # Самого номера в сообщении нет намеренно: человеку с ним делать нечего,
    # адрес уже сохранен (см. соседний тест) — а число в консоли выглядело бы
    # как задание, которое надо куда-то вписать.
    assert "-1001234567890" not in texts[0], texts[0]
    # Второй пост в том же канале — уже без напоминания: консоль не должна
    # получать одно и то же сообщение на каждый пост.
    sent.clear()
    client.post("/api/telegram/webhook/тайна", json={
        "channel_post": {"message_id": 6,
                         "chat": {"id": -1001234567890, "type": "channel",
                                  "title": "Проект Компас"}, "text": "еще"}})
    assert not [kw for method, kw in sent if method == "sendMessage"], sent


def test_channel_id_is_not_repeated_when_it_is_already_configured(client, monkeypatch):
    """Когда адрес канала уже настроен, напоминать о нем незачем: сообщение
    в консоли, которое приходит на каждый пост канала, читать перестанут."""
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-1009999999999")
    import main as main_module
    main_module._CHANNEL_IDS_TOLD.clear()
    sent = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)))
    r = client.post("/api/telegram/webhook/тайна", json={
        "channel_post": {"message_id": 7,
                         "chat": {"id": -1009999999999, "type": "channel",
                                  "title": "Проект Компас"}, "text": "тест"}})
    assert r.status_code == 200
    assert not sent, sent


def test_channel_id_is_stored_and_served_to_the_publishing_routine(client, monkeypatch):
    """Адрес закрытого канала знает САЙТ (Telegram называет его в посте
    канала, вебхук здесь), а нужен он РУТИНЕ публикации, у которой доступа к
    этой базе нет. Тот же мост, что у решений модерации: сайт пишет, рутина
    читает по токену. Иначе адрес пришлось бы вписывать руками в окружение —
    а оно не доезжает до уже работающих сессий рутин."""
    _mod_env(monkeypatch)
    import main as main_module
    main_module._CHANNEL_IDS_TOLD.clear()
    monkeypatch.setattr(main_module.notification_service, "tg_api", lambda method, **kw: None)
    r = client.post("/api/telegram/webhook/тайна", json={
        "channel_post": {"message_id": 9,
                         "chat": {"id": -1002222222222, "type": "channel",
                                  "title": "Проект Компас"}, "text": "тест"}})
    assert r.status_code == 200
    r = client.get("/api/moderation/channel", params={"token": "тайна"})
    assert r.status_code == 200 and r.json()["chat_id"] == "-1002222222222", r.json()
    # Чужой токен адреса не получает: канал закрытый, и его адрес — не то,
    # что стоит отдавать всем подряд.
    assert client.get("/api/moderation/channel", params={"token": "не тот"}).status_code == 404


def test_publishing_asks_the_site_for_the_channel_when_the_name_is_dead(monkeypatch):
    """@имя закрытого канала боту не видно, и по нему постить нельзя. Если в
    окружении осталось старое имя, публикация обязана спросить адрес у сайта,
    а не биться в «chat not found»."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline" / "publish"))
    import send_telegram
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@projectcompassru")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "тайна")

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"chat_id": "-1003333333333"}

    import httpx
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: FakeResponse())
    assert send_telegram.channel_address() == "-1003333333333"

    # Числовой адрес в окружении сильнее: он задан человеком осознанно.
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-1004444444444")
    assert send_telegram.channel_address() == "-1004444444444"


def test_forum_topic_created_is_learned_and_served_by_slug(client, monkeypatch):
    """4 сентября 2026 владелец превратил группу-консоль в форум и попросил
    разложить сообщения бота по темам вместо одной кучи. Bot API не дает
    список тем — номер темы (message_thread_id) узнается из служебного
    сообщения о ее создании, тем же приемом, что и адрес приватного канала."""
    _mod_env(monkeypatch)
    import main as main_module
    monkeypatch.setattr(main_module.notification_service, "tg_api", lambda *a, **kw: None)
    r = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 42, "message_thread_id": 42,
                   "forum_topic_created": {"name": "Подтверждение постов"},
                   "chat": {"id": -100111, "type": "supergroup"}}})
    assert r.status_code == 200
    r = client.get("/api/moderation/topics", params={"token": "тайна"})
    assert r.status_code == 200
    assert r.json()["topics"].get("подтверждение-постов") == "42", r.json()
    # Чужой токен тем не получает.
    assert client.get("/api/moderation/topics", params={"token": "не тот"}).status_code == 404


def test_forum_topic_bootstrap_by_typing_its_own_name(client, monkeypatch):
    """Для тем, заведенных ДО того, как бот начал слушать служебные
    сообщения, — служебное сообщение о создании уже пропало (Telegram не
    хранит недоставленные апдейты вечно). Бутстрап: человек один раз печатает
    точное название темы внутри нее самой."""
    _mod_env(monkeypatch)
    import main as main_module
    monkeypatch.setattr(main_module.notification_service, "tg_api", lambda *a, **kw: None)
    r = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 7, "message_thread_id": 99,
                   "text": "Обновления",
                   "chat": {"id": -100111, "type": "supergroup"},
                   "from": {"id": 111}}})
    assert r.status_code == 200
    r = client.get("/api/moderation/topics", params={"token": "тайна"})
    assert r.json()["topics"].get("обновления") == "99", r.json()
    # Случайное сообщение, совпавшее по тексту с посторонним словом, темой
    # не считается — бутстрап срабатывает ТОЛЬКО на точное совпадение с
    # одним из известных названий.
    r2 = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 8, "message_thread_id": 123,
                   "text": "привет всем",
                   "chat": {"id": -100111, "type": "supergroup"},
                   "from": {"id": 111}}})
    assert r2.status_code == 200
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert "123" not in topics.values()


def test_forum_topic_bootstrap_tolerates_case_and_stray_whitespace(client, monkeypatch):
    """5 сентября 2026: три темы висели пустыми (`{"topics":{}}`) после того,
    как владелец их уже переименовал, — точное посимвольное сравнение
    (`text == name`) молча не засчитывало сообщение, если клиент Telegram
    добавил лишний пробел или прислал другой регистр. Сверка теперь идет по
    тому же слагу, что и у служебных сообщений о переименовании (`_topic_slug`)
    — лишний пробел, перенос строки и регистр не мешают узнать свое название."""
    _mod_env(monkeypatch)
    import main as main_module
    monkeypatch.setattr(main_module.notification_service, "tg_api", lambda *a, **kw: None)
    r = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 9, "message_thread_id": 55,
                   "text": " подтверждение постов \n",
                   "chat": {"id": -100111, "type": "supergroup"},
                   "from": {"id": 111}}})
    assert r.status_code == 200
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert topics.get("подтверждение-постов") == "55", topics


def test_forum_topic_bootstrap_answers_in_the_same_topic_and_only_to_reviewers(client, monkeypatch):
    """Молчание при успехе неотличимо от молчания при неудаче: 5 сентября 2026
    владелец напечатал названия тем, не увидел ответа и решил, что нужны две
    отдельные группы. Бот отвечает «Запомнил» в ту же тему; настраивать
    консоль может только тот, у кого есть право решать (по отправителю, как
    у кнопок); а в общей ленте форума номера темы нет — об этом тоже
    говорится вслух, а не молчится."""
    _mod_env(monkeypatch)
    import main as main_module
    calls = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: calls.append((method, kw)) or {"ok": True})

    def post(text, from_id, thread=None, mid=10):
        body = {"message_id": mid, "text": text,
                "chat": {"id": -100111, "type": "supergroup"}, "from": {"id": from_id}}
        if thread:
            body["message_thread_id"] = thread
        return client.post("/api/telegram/webhook/тайна", json={"message": body})

    # Владелец в теме «Обновления»: запомнили и ответили в ту же тему.
    assert post("Обновления", 111, thread=99).status_code == 200
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert topics.get("обновления") == "99", topics
    assert len(calls) == 1 and calls[0][0] == "sendMessage"
    assert calls[0][1]["message_thread_id"] == 99 and calls[0][1]["chat_id"] == "-100111"
    assert "Запомнил" in calls[0][1]["text"] and "Обновления" in calls[0][1]["text"]

    # Посторонний, попавший в группу, тему не назначит и ответа не получит.
    calls.clear()
    assert post("Подтверждение постов", 999, thread=77).status_code == 200
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert "77" not in topics.values() and calls == []

    # Название темы, написанное в общей ленте (без номера темы): для «Общая
    # информация» это и есть верный ответ — общая лента, запоминать нечего;
    # для «Подтверждение постов» — объяснение, что писать надо внутри темы.
    calls.clear()
    assert post("Общая информация", 111).status_code == 200
    assert len(calls) == 1 and "message_thread_id" not in calls[0][1]
    assert "общая лента" in calls[0][1]["text"]
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert "общая-информация" not in topics

    # База у тестов модуля общая — сверяем не «ключа нет», а «ничего не
    # перезаписано»: значение (если оно есть от соседнего теста) не сдвинулось.
    before = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    calls.clear()
    assert post("Подтверждение постов", 111).status_code == 200
    assert len(calls) == 1 and "внутри темы" in calls[0][1]["text"]
    after = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert after == before, (before, after)


def test_topic_command_binds_the_thread_through_buttons(client, monkeypatch):
    """Настоящая причина тишины 5 сентября 2026: у бота режим приватности, и в
    группе он обычный участник — Telegram отдает ему только команды, ответы
    на его сообщения и нажатия кнопок. Напечатанное «Обновления» до бота не
    доходило вовсе. /topic внутри темы отвечает кнопками с тремя названиями,
    нажатие закрепляет номер ТОЙ темы, где стоит сообщение бота, и правит
    его на «Запомнил». Право — у владельца и партнера; в общей ленте номера
    темы нет, и бот говорит это словами."""
    _mod_env(monkeypatch)
    import main as main_module
    calls = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: calls.append((method, kw)) or {"ok": True})
    chat = {"id": -100111, "type": "supergroup"}

    # /topic в теме (с суффиксом @бот, как приходит из группы) -> кнопки в ту же тему.
    r = client.post("/api/telegram/webhook/тайна", json={"message": {
        "message_id": 20, "message_thread_id": 99, "text": "/topic@projectcompassru_bot",
        "chat": chat, "from": {"id": 111}}})
    assert r.status_code == 200
    assert len(calls) == 1 and calls[0][0] == "sendMessage"
    assert calls[0][1]["message_thread_id"] == 99
    buttons = [b for row in calls[0][1]["reply_markup"]["inline_keyboard"] for b in row]
    assert {b["callback_data"] for b in buttons} == {"topic:%s" % k for k in main_module.CONSOLE_TOPIC_NAMES}
    assert {b["text"] for b in buttons} == set(main_module.CONSOLE_TOPIC_NAMES.values())

    # Нажатие «Обновления» под сообщением бота в теме 99 -> запомнено, текст поправлен.
    calls.clear()
    r = client.post("/api/telegram/webhook/тайна", json={"callback_query": {
        "id": "cb1", "data": "topic:update", "from": {"id": 111},
        "message": {"message_id": 500, "message_thread_id": 99, "chat": chat}}})
    assert r.status_code == 200
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert topics.get("обновления") == "99", topics
    edited = [kw for m, kw in calls if m == "editMessageText"]
    assert edited and edited[0]["message_id"] == 500 and "Запомнил" in edited[0]["text"]
    assert any(m == "answerCallbackQuery" for m, _kw in calls)

    # КАЖДАЯ показанная кнопка обязана работать, а не две выбранные руками.
    # 20 сентября 2026 владелец нажал «Заметки от пользователей» — и ничего не
    # произошло: разбор нажатия знал три старых вида, а кнопок рисовалось
    # четыре. Прошлая версия этого теста проверяла, что кнопки ЕСТЬ, и
    # нажимала только две из них, поэтому дефект прошел мимо.
    for i, kind in enumerate(main_module.CONSOLE_TOPIC_NAMES):
        calls.clear()
        thread = 300 + i
        client.post("/api/telegram/webhook/тайна", json={"callback_query": {
            "id": "cb-%s" % kind, "data": "topic:%s" % kind, "from": {"id": 111},
            "message": {"message_id": 600 + i, "message_thread_id": thread, "chat": chat}}})
        topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
        slug = main_module._topic_slug(main_module.CONSOLE_TOPIC_NAMES[kind])
        assert topics.get(slug) == str(thread), (kind, topics)
        assert any(m == "editMessageText" and "Запомнил" in kw["text"]
                   for m, kw in calls), (kind, calls)

    # Посторонний жмет кнопку в теме 77 -> ничего не записано.
    calls.clear()
    client.post("/api/telegram/webhook/тайна", json={"callback_query": {
        "id": "cb2", "data": "topic:decision", "from": {"id": 999},
        "message": {"message_id": 501, "message_thread_id": 77, "chat": chat}}})
    topics = client.get("/api/moderation/topics", params={"token": "тайна"}).json()["topics"]
    assert "77" not in topics.values()
    assert [m for m, _kw in calls] == ["answerCallbackQuery"]

    # /topic в главной теме форума (номера у нее нет) -> объяснение, без
    # кнопок: закреплять ее не нужно, сообщения без темы приходят туда сами.
    calls.clear()
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "message_id": 21, "text": "/topic", "chat": dict(chat, is_forum=True), "from": {"id": 111}}})
    assert len(calls) == 1 and "reply_markup" not in calls[0][1]
    assert "главная тема" in calls[0][1]["text"] and "message_thread_id" not in calls[0][1]


def test_reactive_replies_stay_in_the_topic_they_were_asked_from(client, monkeypatch):
    """Ответ на команду/кнопку обязан остаться в той же теме, где ее
    нажали/напечатали — Telegram НЕ выводит тему сама по reply_to_message_id,
    ее нужно передать явно (message_thread_id)."""
    _mod_env(monkeypatch)
    import main as main_module
    sent = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    r = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 5, "message_thread_id": 42, "text": "/help",
                   "chat": {"id": -100111}, "from": {"id": 111}}})
    assert r.status_code == 200
    calls = [kw for m, kw in sent if m == "sendMessage"]
    assert calls and calls[0].get("message_thread_id") == 42, calls


def test_review_group_id_is_learned_from_a_reviewer_message(client, monkeypatch):
    """4 сентября 2026: включение тем в группе-консоли незаметно превратило
    ее в супергруппу, а Bot API при этом ВСЕГДА меняет chat_id — старый
    номер умер («group chat was upgraded to a supergroup chat»). Сайт учится
    актуальному id из любого сообщения владельца/партнера в группе."""
    _mod_env(monkeypatch)
    r = client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 1, "text": "привет",
                   "chat": {"id": -1005550001111, "type": "supergroup"},
                   "from": {"id": 111}}})
    assert r.status_code == 200
    r = client.get("/api/moderation/group", params={"token": "тайна"})
    assert r.status_code == 200 and r.json()["chat_id"] == "-1005550001111", r.json()
    # Сообщение от постороннего (не владельца/партнера) id группы не меняет —
    # иначе кто угодно, добавленный в группу, мог бы подменить адрес консоли.
    client.post("/api/telegram/webhook/тайна", json={
        "message": {"message_id": 2, "text": "привет",
                   "chat": {"id": -1009990002222, "type": "supergroup"},
                   "from": {"id": 999}}})
    assert client.get("/api/moderation/group", params={"token": "тайна"}).json()["chat_id"] \
        == "-1005550001111"
    assert client.get("/api/moderation/group", params={"token": "не тот"}).status_code == 404


def test_topic_command_in_the_general_topic_says_nothing_needs_binding(client, monkeypatch):
    """Скриншот владельца 6 сентября 2026: он стоит В теме «Общая информация»
    (главная тема форума, значок #), дает /topic — и слышит «это общая лента
    группы», то есть «вы не в теме». Так и есть по данным Telegram: у главной
    темы номера нет, сообщение без темы приходит именно в нее. Значит, менять
    надо не механику, а ответ: закреплять ее не нужно, все уже правильно."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda m, **kw: sent.append((m, kw)))
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "message_id": 7, "text": "/topic", "from": {"id": 111},
        "chat": {"id": -1004389405776, "type": "supergroup", "is_forum": True}}})
    assert sent, "бот обязан ответить"
    text = sent[-1][1]["text"]
    assert "главная тема" in text and "не нужно" in text, text
    assert "не в теме" not in text and "общая лента" not in text
    # А внутри обычной темы — по-прежнему кнопки с тремя названиями
    sent.clear()
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "message_id": 8, "text": "/topic", "from": {"id": 111}, "message_thread_id": 5,
        "chat": {"id": -1004389405776, "type": "supergroup", "is_forum": True}}})
    assert sent and sent[-1][1].get("message_thread_id") == 5
    assert "inline_keyboard" in str(sent[-1][1].get("reply_markup"))


def test_review_group_id_is_learned_when_the_bot_is_added_to_the_group(client, monkeypatch):
    """6 сентября 2026: консоль молчала сутки, а рутина час за часом писала,
    что ждет сообщения владельца в новой группе. Ждать было бесполезно с
    двух сторон: у бота включен режим приватности (обычный текст в группе до
    него не доходит), а в новом чате он вообще не состоял. Добавление бота
    и смена его прав приходят ВСЕГДА — по ним сайт и запоминает адрес, а в
    группу говорит, что подключился."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda m, **kw: sent.append((m, kw)))

    def added(chat_id, status="administrator", by=111):
        return client.post("/api/telegram/webhook/тайна", json={"my_chat_member": {
            "chat": {"id": chat_id, "type": "supergroup", "title": "Компас · консоль"},
            "from": {"id": by},
            "new_chat_member": {"user": {"id": 1, "is_bot": True}, "status": status}}})

    assert added(-1004440003333).status_code == 200
    group = client.get("/api/moderation/group", params={"token": "тайна"})
    assert group.status_code == 200 and group.json()["chat_id"] == "-1004440003333", group.json()
    assert sent and sent[0][0] == "sendMessage" and str(sent[0][1]["chat_id"]) == "-1004440003333"
    assert "консоль" in sent[0][1]["text"].lower()

    # Выход бота из чужого чата адрес консоли не подменяет: учимся только на входе.
    added(-1009990002222, status="left")
    # И посторонний, добавивший бота куда-то еще, — тоже.
    added(-1008880001111, by=999)
    assert client.get("/api/moderation/group", params={"token": "тайна"}).json()["chat_id"] \
        == "-1004440003333"
    # Повторное сообщение о правах в том же чате не рассылает приветствие снова.
    before = len(sent)
    added(-1004440003333)
    assert len(sent) == before


def test_review_chat_ids_prefers_the_learned_group_over_stale_env(client, monkeypatch):
    """Даже если TELEGRAM_REVIEW_GROUP_ID в окружении устарел, сайт обязан
    слать по свежему, только что узнанному номеру, а не по мертвому."""
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-100000000000")
    import main as main_module
    from db.session import get_session
    db = get_session()
    try:
        main_module._remember_setting(db, main_module.REVIEW_GROUP_SETTING, "-1007778889999")
        assert main_module._review_chat_ids(db) == ["-1007778889999"]
    finally:
        # Выученный адрес не должен пережить тест: база test_accounts.db общая
        # на все наборы, и с этой записью test_kompas.py (консоль по env
        # -100500) падал на каждом одиночном прогоне после этого модуля.
        row = db.get(main_module.AppSetting, main_module.REVIEW_GROUP_SETTING)
        if row is not None:
            db.delete(row)
            db.commit()
        db.close()


def test_home_screen_icon_and_manifest_are_served(client):
    """Просьба владельца 5 сентября 2026: при «Добавить на экран Домой» на
    айфоне должен появляться логотип «Компаса». iOS не берет SVG-фавикон из
    data:-ссылки — ему нужна PNG-иконка 180×180 по `apple-touch-icon`;
    Android берет иконки из манифеста. Все лежит в static/, без внешних
    сервисов (сайт обязан работать из России)."""
    html = client.get("/").text
    assert 'rel="apple-touch-icon"' in html and "/static/icons/apple-touch-icon.png" in html
    assert 'rel="manifest"' in html and "/static/site.webmanifest" in html
    assert 'name="apple-mobile-web-app-title" content="Компас"' in html
    icon = client.get("/static/icons/apple-touch-icon.png")
    assert icon.status_code == 200 and icon.headers["content-type"].startswith("image/png")
    assert icon.content[:8] == b"\x89PNG\r\n\x1a\n"
    manifest = client.get("/static/site.webmanifest")
    assert manifest.status_code == 200
    data = manifest.json()
    assert data["name"] == "Компас" and data["icons"]
    for entry in data["icons"]:
        assert client.get(entry["src"]).status_code == 200, entry
    # Скриншот владельца тем же вечером: в «Add Bookmark» Safari вместо
    # логотипа — буква «K». Safari не понимает SVG-фавикон в data: и сам
    # просит /favicon.ico и /apple-touch-icon.png по корню — а catch-all
    # отдавал на них index.html со статусом 200, то есть HTML вместо
    # картинки. Корневые адреса обязаны отдавать картинку с верным типом,
    # а PNG-фавиконы — стоять в <head> рядом с SVG.
    assert 'rel="icon" type="image/png" sizes="32x32" href="/static/icons/favicon-32.png"' in html
    for path, ctype, magic in (("/favicon.ico", "image/x-icon", b"\x00\x00\x01\x00"),
                               ("/apple-touch-icon.png", "image/png", b"\x89PNG"),
                               ("/apple-touch-icon-precomposed.png", "image/png", b"\x89PNG"),
                               ("/static/icons/favicon-32.png", "image/png", b"\x89PNG")):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["content-type"].startswith(ctype), (path, r.headers)
        assert r.content.startswith(magic), path
    # Остальные адреса с .png по-прежнему уходят в приложение (SPA), не в 404
    assert client.get("/whatever.png").headers["content-type"].startswith("text/html")


def test_fns_status_reports_the_last_background_runs_and_the_daily_budget(client):
    """5 сентября 2026: подтвержденный ИНН «МорТехПрома» два деплоя подряд
    оставался несопоставленным на проде, а снаружи было видно только
    «еще не сопоставлено» — причина (потолок? ошибка запроса? строка не
    дошла до работы?) жила в логе приложения. /api/fns/status обязан
    показывать, что сделал последний стартовый скан и сколько запросов
    осталось до дневного потолка."""
    db = get_session()
    try:
        db.add(FnsSyncRun(mode="startup", companies_total=3, matched=1, errors=1,
                          details_json='{"confirmed_now": 1, "synced": 0, "skipped_fresh": 2, '
                                       '"errors": 1, "requests": 1, "revoked": 0}'))
        db.commit()
    finally:
        db.close()
    body = client.get("/api/fns/status").json()
    assert body["provider"] == "API-ФНС"
    assert body["daily_cap"] in (main.FNS_DAILY_REQUEST_CAP, main.FNS_DAILY_REQUEST_CAP_HIGH)
    assert body["startup_limit"] == main.FNS_STARTUP_SYNC_LIMIT
    assert isinstance(body["requests_today"], int) and body["requests_today"] >= 1
    assert isinstance(body["registry_backlog"], int)
    last = body["last_runs"][0]
    assert last["mode"] == "startup" and last["errors"] == 1
    assert last["details"]["skipped_fresh"] == 2 and last["details"]["requests"] == 1
    assert last["started_at"]


def test_fns_sync_from_registry_takes_newest_registry_rows_first(monkeypatch):
    """5 сентября 2026: строка «МорТехПрома» (свежий пост канала) стояла
    последней в реестре за 278 строками кампании по сделкам 2024 года, а
    стартовый скан идет по 60 работ и упирается в дневной потолок — читатель
    из поста ждал бы отчетность несколько дней. Новые строки (по дате)
    обязаны получать работу первыми; внутри даты — порядок файла."""
    from pipeline import sync_fns

    fake_registry = [
        {"company_id": "old-campaign-1", "decision": "confirmed", "inn": "7700000501",
         "reason": "т", "date": "2026-09-01"},
        {"company_id": "old-campaign-2", "decision": "confirmed", "inn": "7700000502",
         "reason": "т", "date": "2026-09-01"},
        {"company_id": "fresh-intake", "decision": "confirmed", "inn": "7700000503",
         "reason": "т", "date": "2026-09-05"},
    ]
    monkeypatch.setattr(sync_fns, "FNS_REGISTRY", fake_registry)

    class FakeClient:
        def egr(self, inn):
            return {"items": [{"ЮЛ": {
                "ИНН": inn, "ОГРН": "10277" + inn[-8:],
                "НаимСокрЮЛ": 'ООО "Тест"', "Статус": "Действующая",
            }}]}

        def bo(self, inn):
            return {inn: {"2025": {"2110": "1000000"}}}

        def changes(self, inn):
            return {"items": []}

    db = get_session()
    try:
        for row in fake_registry:
            if not db.get(Company, row["company_id"]):
                db.add(Company(id=row["company_id"], name=row["company_id"]))
            leftover = db.query(LegalEntity).filter_by(company_id=row["company_id"]).one_or_none()
            if leftover is not None:
                db.delete(leftover)
        db.commit()

        stats = sync_fns.sync_from_registry(db, FakeClient(), limit=1, dry_run=False)
        assert stats["confirmed_now"] == 1
        assert db.query(LegalEntity).filter_by(company_id="fresh-intake").one_or_none() is not None, \
            "единственная работа обязана достаться самой новой строке реестра"
        for cid in ("old-campaign-1", "old-campaign-2"):
            assert db.query(LegalEntity).filter_by(company_id=cid).one_or_none() is None
    finally:
        db.close()


def test_fns_daily_resync_window_opens_five_minutes_after_utc_midnight():
    """Докачка по реестру шла только при старте процесса, а старт с
    3 сентября 2026 дает лишь пуш кода: бэклог реестра (278 строк 5 сентября)
    таял бы только по деплоям, а «МорТехПром» из свежего поста ждал бы
    следующего пуша кода. Окно суточной докачки — через пять минут после
    полуночи UTC, когда счетчик дневного потолка обнуляется; ждать меньше
    минуты нельзя (петля при сбое часов)."""
    from datetime import datetime, timezone

    evening = datetime(2026, 9, 5, 20, 30, tzinfo=timezone.utc)
    assert main._seconds_until_next_fns_window(evening) == 3 * 3600 + 35 * 60
    just_after = datetime(2026, 9, 6, 0, 6, tzinfo=timezone.utc)
    assert main._seconds_until_next_fns_window(just_after) == 24 * 3600 - 60
    at_window = datetime(2026, 9, 6, 0, 5, tzinfo=timezone.utc)
    assert main._seconds_until_next_fns_window(at_window) == 24 * 3600
    almost = datetime(2026, 9, 6, 0, 4, 30, tzinfo=timezone.utc)
    assert main._seconds_until_next_fns_window(almost) == 60
    naive = datetime(2026, 9, 5, 20, 30)
    assert main._seconds_until_next_fns_window(naive) == 3 * 3600 + 35 * 60


def test_deal_pdf_embeds_a_cyrillic_font_shipped_with_the_site():
    """Аудит перед бетой (5 сентября 2026): выгруженный с боевого сайта PDF
    карточки Яндекса перечислял невстроенные Helvetica/ZapfDingbats — на
    хосте нет системных DejaVu/Liberation, и кириллица превращалась в
    квадраты. Шрифт теперь едет в поставке (static/fonts) и берется оттуда
    первым; PDF обязан нести встроенный TrueType с кириллицей."""
    import deal_export

    regular = deal_export._font_path("DejaVuSans.ttf", "LiberationSans-Regular.ttf")
    bold = deal_export._font_path("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf")
    assert regular and regular.startswith(str(deal_export.FONT_DIR)), regular
    assert bold and bold.startswith(str(deal_export.FONT_DIR)), bold
    deal = {"id": "pdf-test", "title": "Тестовая сделка: покупка ООО «Ромашка» за 1,5 млрд ₽",
            "date": "2026-09-05", "status": "Закрыта", "type": "M&A", "sum": "1,5 млрд ₽",
            "buyer_name": "Покупатель", "seller": "Продавец", "eco": {}, "law": {}, "src": []}
    pdf = deal_export.render_deal_pdf(deal)
    assert pdf.startswith(b"%PDF")
    assert b"/FontFile2" in pdf, "TrueType-шрифт не встроен"
    assert b"DejaVuSans" in pdf or b"LiberationSans" in pdf, "нет шрифта с кириллицей"


def test_deal_pdf_carries_the_compass_mark_next_to_the_name():
    """Просьба владельца 19 сентября 2026: «в пдф не забыть рядом с названием
    компас добавить логотип, это важно». Отчет уходит из рук в руки, и без
    знака он выглядит распечаткой из чужой таблицы.

    Проверяем саму геометрию, а не байты файла: потоки PDF сжаты, и поиск
    по ним ничего не доказывает. Знак обязан совпадать с тем, что в шапке
    сайта (`.wordmark`, viewBox 48×48): круг радиуса 21, стрелка из двух
    треугольников — бронзовый вверх, темный вниз — и точка в центре."""
    import deal_export
    from reportlab.lib import colors

    class Recorder:
        """Холст-протокол: запоминает, что на нем рисовали."""
        def __init__(self):
            self.calls, self.fills, self.paths = [], [], []
        def __getattr__(self, name):
            def record(*args, **kwargs):
                self.calls.append((name, args))
                if name == "setFillColor" and args:
                    self.fills.append(args[0])
                return self
            return record
        def beginPath(self):
            path = Recorder()
            self.paths.append(path)
            return path

    ink, accent, paper = colors.HexColor("#0F2B21"), colors.HexColor("#A3814E"), colors.white
    mark = deal_export.CompassMark(21, ink, accent, paper)
    assert mark.wrap(0, 0) == (21, 21)
    mark.canv = Recorder()
    mark.draw()
    calls = mark.canv.calls
    circles = [args for name, args in calls if name == "circle"]
    assert (24, 24, 21) == circles[0][:3], "круг знака"
    assert (24, 24, 3.2) == circles[1][:3], "точка в центре"
    assert ("rotate", (38,)) in calls, "стрелка наклонена, как в шапке сайта"
    # Два треугольника, и бронзовый — тот, что смотрит вверх (в PDF ось Y
    # вверх, в SVG вниз; перепутать знак здесь значит перевернуть стрелку).
    apexes = [p.calls[0][1][1] for p in mark.canv.paths]
    assert apexes == [43, 5], apexes
    assert accent in mark.canv.fills and ink in mark.canv.fills
    # И целиком: файл собирается со знаком внутри и остается настоящим PDF.
    deal = {"id": "pdf-mark", "title": "Тестовая сделка", "date": "2026-09-19",
            "status": "Закрыта", "type": "M&A", "sum": "1 млрд ₽",
            "buyer_name": "Покупатель", "seller": "Продавец", "eco": {}, "law": {}, "src": []}
    assert deal_export.render_deal_pdf(deal).startswith(b"%PDF")


def test_deal_pdf_lines_everything_up_on_one_edge_and_writes_the_name_like_the_logo():
    """Замечание владельца 6 октября 2026 по выгрузке сделки: «нужно подвинуть
    текст, чтобы выравнивание ровное было. И почему-то в слове компас нет
    коричневых букв, как в нашем логотипе? Главное убедиться, что буквы не
    становятся шире друг от друга».

    Причина была в том, что Table по умолчанию стоит ПО ЦЕНТРУ рамки: шапка
    шириной в знак и слово и таблица сторон шириной 160 мм в поле 174 мм
    уезжали вправо от заголовка. Теперь все, что видно, начинается с одного
    края, а таблицы идут во всю ширину. Слово — шрифтом логотипа (PT Serif
    Bold, едет в static/fonts), «М» и «А» бронзовые, и все слово — ОДИН
    абзац: если раскладывать буквы по отдельным ячейкам или добавлять
    межбуквенный отступ, между ними появляются щели."""
    import re
    import deal_export
    from reportlab.platypus import Spacer
    from reportlab.platypus.frames import Frame

    plain = re.sub(r"<[^>]+>", "", deal_export.WORDMARK)
    assert plain == "КОМПАС", plain
    bronze = re.findall(r'<font color="#A3814E">(.)</font>', deal_export.WORDMARK)
    assert bronze == ["М", "А"], bronze
    assert "charSpace" not in deal_export.WORDMARK and " " not in plain

    font = deal_export._font_path("PTSerif-Bold.ttf")
    assert font and font.startswith(str(deal_export.FONT_DIR)), font

    drawn = []
    original = Frame.add

    def add(self, flowable, canv, trySplit=0):
        draw_on = flowable.drawOn

        def record(canvas, x, y, _sW=0):
            if not isinstance(flowable, Spacer):
                drawn.append((type(flowable).__name__, flowable._hAlignAdjust(x, _sW),
                              _sW, self._x, self._width))
            return draw_on(canvas, x, y, _sW)

        flowable.drawOn = record
        try:
            return original(self, flowable, canv, trySplit)
        finally:
            del flowable.drawOn

    Frame.add = add
    try:
        deal = {"id": "pdf-edge", "title": "Тестовая сделка: покупка ООО «Ромашка»",
                "date": "2026-10-06", "status": "Закрыта", "type": "M&A", "sum": "1 млрд ₽",
                "buyer_name": "Покупатель", "seller": "Продавец", "eco": {}, "law": {}, "src": [],
                "finance": [{"name": "ООО «Ромашка»", "role": "покупаемая компания", "year": 2025,
                             "revenue_rub": 1e9, "net_profit_rub": 1e8,
                             "assets_rub": 2e9, "equity_rub": 5e8}]}
        pdf = deal_export.render_deal_pdf(deal)
        deal_lines = list(drawn)
        drawn.clear()
        compare = deal_export.render_companies_pdf([{"name": "Ромашка"}, {"name": "Василек"}])
    finally:
        Frame.add = original

    assert b"PTSerif-Bold" in pdf and b"PTSerif-Bold" in compare, "слово не шрифтом логотипа"
    for lines in (deal_lines, drawn):
        tables = [line for line in lines if line[0] == "Table"]
        assert len(tables) >= 2, lines  # шапка со словом и таблица
        for kind, x, slack, frame_x, frame_w in lines:
            assert abs(x - frame_x) < 0.5, (kind, x, frame_x)
        for kind, x, slack, frame_x, frame_w in tables:
            assert abs(slack) < 0.5, ("таблица уже поля", slack, frame_w)
    assert sum(1 for line in deal_lines if line[0] == "Table") == 3, deal_lines


def test_deal_pdf_says_the_report_date_on_the_page():
    """Раньше внизу стояло «Дата формирования отчета указывается в свойствах
    файла» — отговорка: отчет пересылают и открывают через месяцы, и «на
    какое число эти данные» должно читаться глазами, а не через свойства
    документа."""
    import re

    import deal_export

    text = deal_export._report_date()
    assert re.match(r"^\d{1,2} [а-я]+ \d{4} года$", text), text
    assert not any(ch.isascii() and ch.isalpha() for ch in text)


def test_owner_payload_names_the_bank_of_russia_by_inn():
    """У РКЦ Банка России тот же ИНН, что у самого ЦБ, и API-ФНС отдает для
    учредителя Сбербанка имя ликвидированного РКЦ г. Курильска (аудит перед
    бетой, 5 сентября 2026). Имя по ИНН — «Банк России»."""
    row = OwnershipStake(owner_key="k", owner_name="РКЦ  Г. КУРИЛЬСКА", owner_type="legal",
                         inn="7702235133", ogrn="1026501100515", country=None,
                         share_percent=None, nominal_value_rub=None)
    assert main._owner_payload(row)["name"] == "Банк России"
    other = OwnershipStake(owner_key="k2", owner_name="ООО «Ромашка»", owner_type="legal",
                           inn="7700000001", ogrn=None, country=None, share_percent=None,
                           nominal_value_rub=None)
    assert main._owner_payload(other)["name"] == "ООО «Ромашка»"


def test_deal_pdf_strips_the_enrichment_method_label_from_advisor_notes():
    """Аудит, раунд 2 (6 сентября 2026): в PDF Яндекса у Morgan Lewis
    осталось «Источник: обогащение/веб-поиск» — на карточке сайта метку
    снимают, а в выгрузку она доезжала. Настоящий адрес из «Источник: …»
    остается ссылкой."""
    import deal_export

    assert deal_export._clean_note("Представляла продавца. Источник: обогащение/веб-поиск") == ("Представляла продавца.", None)
    assert deal_export._clean_note("Сопровождала сделку. Источник: https://example.ru/news/1") == \
        ("Сопровождала сделку.", "https://example.ru/news/1")
    assert deal_export._clean_note("") == ("", None)
    deal = {"id": "pdf-adv", "title": "Тестовая сделка", "date": "2026-09-06", "status": "Закрыта",
            "type": "M&A", "sum": "1 млрд ₽", "buyer_name": "Покупатель", "seller": "Продавец",
            "eco": {"finadv": "Банк — организатор"},
            "law": {"adv": [["Юридический консультант", "Morgan Lewis", "Представляла продавца. Источник: обогащение/веб-поиск"]]},
            "src": []}
    pdf = deal_export.render_deal_pdf(deal)
    assert pdf.startswith(b"%PDF")
    # текст в PDF лежит в потоках, но метка метода целиком в них попадать не должна
    assert "обогащение/веб-поиск".encode("utf-16-be") not in pdf and b"web-poisk" not in pdf


def test_registry_event_type_fits_a_whole_egrul_sentence():
    """Найдено на проде 7 сентября 2026, не тестом: ЕГРЮЛ пишет в «тип
    события» целое предложение — «Регистрирующим органом принято решение о
    предстоящем исключении юридического лица из ЕГРЮЛ (наличие в ЕГРЮЛ
    сведений о юридическом лице, в отношении которых внесена запись о
    недостоверности)», 189 знаков. Колонка была VARCHAR(160): SQLite длину не
    проверяет и молчал во всех прогонах, Postgres отверг вставку и откатил
    докачку по всей компании. Держим оба конца — ширину колонки и обрезку
    перед записью, чтобы ЛЮБАЯ длина не могла уронить прогон целиком."""
    from db.models import RegistryEvent
    from pipeline.sync_fns import _fit

    long_type = ("Регистрирующим органом принято решение о предстоящем исключении "
                 "юридического лица из ЕГРЮЛ (наличие в ЕГРЮЛ сведений о юридическом "
                 "лице, в отношении которых внесена запись о недостоверности)")
    assert len(long_type) > 160, "образец перестал быть длинным — возьмите другой"
    assert RegistryEvent.__table__.c.event_type.type.length >= len(long_type)
    assert _fit(long_type, 400) == long_type
    assert len(_fit("я" * 5000, 400)) == 400
    assert _fit(None, 400) is None


def test_telegram_updates_are_polled_and_one_bad_update_does_not_stall_the_queue(monkeypatch):
    """7 сентября 2026: владелец полдня не мог нажать кнопку в консоли, при
    этом НАШ запрос в тот же адрес вебхука отвечал за 0,9 с кодом 200, а
    Telegram в ту же секунду писал «Connection timed out». Сайт был жив и
    быстр — до него не доходил Telegram. Лечится не обработчиком, а
    направлением: обновления забираем сами (`getUpdates`), и весь обмен идет
    исходящим путем, где релей уже работает.

    Проверяем две вещи, каждая — про то, из-за чего очередь встает:
    обновления реально доходят до общего разбора, и обновление, на котором
    разбор упал, СМЕЩЕНИЕ ВСЕ РАВНО ДВИГАЕТ — иначе Telegram присылал бы его
    снова и снова, а все, что за ним, не пришло бы никогда."""
    import main

    seen = []

    def fake_handle(payload, db):
        seen.append(payload.update_id)
        if payload.update_id == 11:
            raise RuntimeError("нарочно ломаем разбор второго обновления")
        return {"ok": True}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": True, "result": [
                {"update_id": 10, "message": {"text": "раз"}},
                {"update_id": 11, "message": {"text": "два"}},
                {"update_id": 12, "message": {"text": "три"}},
            ]}

    monkeypatch.setattr(console, "_handle_telegram_update", fake_handle)
    monkeypatch.setattr(main.httpx, "post", lambda *a, **kw: FakeResponse())
    monkeypatch.setitem(main._poll_state, "offset", None)

    assert main._poll_once("токен") == 3
    assert seen == [10, 11, 12], "разбор должен получить все обновления по порядку"
    assert main._poll_state["offset"] == 13, "смещение двигается даже через сбойное обновление"


def test_console_never_sends_to_the_publication_channel(monkeypatch):
    """7 сентября 2026 отчет рутины «🔧 Компас · качество» ушел в ПУБЛИЧНЫЙ
    канал, к подписчикам: внутренняя кухня на витрине проекта. В контейнере
    рутин `TELEGRAM_REVIEW_GROUP_ID` содержал номер КАНАЛА, сайт в ту минуту
    перезапускался после сборки, и запасной путь честно отработал по
    неверному адресу.

    Цена ошибки несимметрична: сообщение консоли, не дошедшее до владельца, —
    неудобство; ушедшее подписчикам — публичный ущерб. Поэтому адрес канала
    вычеркивается из кандидатов в консоль ВСЕГДА, откуда бы он ни пришел, а
    последним рубежом остаются личные адреса владельца и партнера."""
    import importlib
    import main

    console_topics = importlib.import_module("pipeline.console_topics")

    # --- сторона рутины -----------------------------------------------------
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-1004448538393")
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-1004448538393")
    monkeypatch.setenv("TELEGRAM_REVIEW_CHAT_IDS", "160794536,57671646")
    monkeypatch.setattr(console_topics, "_group_cache", "", raising=False)
    monkeypatch.setattr(console_topics, "_channel_cache", "", raising=False)
    monkeypatch.setattr(console_topics, "_leak_note", None, raising=False)

    chats = console_topics.console_chats()
    assert "-1004448538393" not in chats, "канал публикации не может быть адресом консоли"
    assert chats == ["160794536", "57671646"], "остаются личные адреса владельца и партнера"
    assert console_topics.channel_leak_note(), "о подмене адреса надо сказать вслух"

    # Сайт тоже может ошибиться — и его ответ проверяется так же.
    monkeypatch.setattr(console_topics, "_group_cache", "-1004448538393", raising=False)
    assert "-1004448538393" not in console_topics.console_chats()

    # А ГЛАВНОЕ — защита не должна опираться на то, что кто-то верно заполнил
    # переменную. Вечером того же дня владелец, поправляя окружение, записал в
    # TELEGRAM_CHANNEL_ID старое @имя канала — а оно перестало существовать,
    # когда канал сделали приватным. Номера канала мы после этого не знали
    # вообще, и сравнение номеров стало пустым. Тип чата спрашиваем у самого
    # Telegram: он не может «не быть» из-за неверной переменной.
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@projectcompassru")
    monkeypatch.setenv("TELEGRAM_REVIEW_GROUP_ID", "-1004448538393")
    monkeypatch.setattr(console_topics, "_group_cache", "", raising=False)
    monkeypatch.setattr(console_topics, "_channel_cache", "", raising=False)
    monkeypatch.setattr(console_topics, "_type_cache", {"-1004448538393": True}, raising=False)
    assert console_topics.channel_ids() == {"@projectcompassru"}, "номера канала мы не знаем"
    assert console_topics.console_chats() == ["160794536", "57671646"], \
        "канал узнан по типу чата, а не по номеру"

    # --- сторона сайта ------------------------------------------------------
    # Тип чата сайт узнает тем же способом и тоже помнит; здесь подставляем
    # ответ Telegram, чтобы тест не ходил в сеть.
    monkeypatch.setattr(core, "_CHAT_IS_CHANNEL", {"-1004448538393": True}, raising=False)
    assert "-1004448538393" not in main._review_chat_ids()
    assert main._review_chat_ids() == ["160794536", "57671646"]

    # И то же самое, когда номер канала известен, а тип спросить не у кого
    # (нет токена): работает сравнение по номерам — второй рубеж.
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-1004448538393")
    monkeypatch.setattr(core, "_CHAT_IS_CHANNEL", {}, raising=False)
    assert main._review_chat_ids() == ["160794536", "57671646"]


def test_webhook_is_dropped_only_after_telegram_answered(monkeypatch):
    """7 сентября 2026 сборка с опросом упала уже ПОСЛЕ того, как контейнер
    стартовал и снял вебхук: платформа откатилась на прежний код, где опроса
    нет, а вебхука уже не было ни у кого. Консоль осталась вообще без входа —
    не «иногда не доходит», а глухо.

    Шаг, ломающий прежний способ работы, обязан идти ПОСЛЕ того, как новый
    подтвердил работоспособность. Здесь это одна проверка: пока Telegram не
    ответил ни разу, вебхук не трогаем."""
    import main

    monkeypatch.setattr(main.httpx, "post",
                        lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("сети нет")))
    assert main._telegram_reachable("токен") is False, \
        "недоступный Telegram не должен читаться как «можно снимать вебхук»"

    class Ok:
        def json(self):
            return {"ok": True, "result": {"id": 1}}

    monkeypatch.setattr(main.httpx, "post", lambda *a, **kw: Ok())
    assert main._telegram_reachable("токен") is True



def test_attempt_public_egrul_match_skips_liquidated_entities_and_strips_pao():
    """11 сентября 2026: за «ПАО «Группа Позитив»» бесплатный поиск отдавал
    красноярское ООО «Группа Позитив», исключенное из ЕГРЮЛ в 2014 году, —
    потому что у настоящего ПАО форма «публичное акционерное общество» не
    снималась при сравнении, а у ликвидированного ООО — снималась. Обе
    половины: ликвидированное (поле `e`) не считается, ПАО/НАО/МКАО
    снимаются так же, как ООО и АО."""
    from pipeline.fns_unresolved_queue import attempt_public_egrul_match

    rows = [
        {"k": "ul", "i": "9718077239", "n": 'ПУБЛИЧНОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО "ГРУППА ПОЗИТИВ"', "e": None},
        {"k": "ul", "i": "1903021500", "n": 'ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ "ГРУППА ПОЗИТИВ"', "e": "03.12.2014"},
    ]
    assert attempt_public_egrul_match("ПАО «Группа Позитив»", http_client=_FakeEgrulClient(rows)) == \
        ("9718077239", 'ПУБЛИЧНОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО "ГРУППА ПОЗИТИВ"')
    only_dead = [rows[1]]
    assert attempt_public_egrul_match("ООО «Группа Позитив»", http_client=_FakeEgrulClient(only_dead)) is None
    sar = [{"k": "ul", "i": "3906406196", "n": 'МЕЖДУНАРОДНАЯ КОМПАНИЯ АКЦИОНЕРНОЕ ОБЩЕСТВО "СОВКО КАПИТАЛ ПАРТНЕРС"'}]
    assert attempt_public_egrul_match("МКАО «Совко Капитал Партнерс»", http_client=_FakeEgrulClient(sar))[0] == "3906406196"


def test_site_bridge_tells_a_missing_endpoint_from_an_empty_answer():
    """Мост «рутина → сайт» обязан различать «данных нет» и «адреса нет».

    19 сентября 2026 рутина «заметки от пользователей» на первом же реальном
    прогоне упала трассировкой JSONDecodeError: боевой сайт ответил кодом 200
    и HTML-страницей, потому что эндпоинт еще не был выложен, а неизвестные
    адреса ловит catch-all. `raise_for_status` такой ответ пропускает —
    проверять надо СОДЕРЖИМОЕ, а не только код. Тот же catch-all однажды уже
    съел /favicon.ico (KNOWN_ISSUES.md), то есть класс дефекта был известен.
    """
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline"))
    import site_bridge

    class FakeResponse:
        def __init__(self, ctype, body):
            self.headers = {"content-type": ctype}
            self._body = body
        def json(self):
            import json as _json
            return _json.loads(self._body)

    page = FakeResponse("text/html; charset=utf-8", "<!DOCTYPE html><html></html>")
    with pytest.raises(site_bridge.BridgeUnavailable) as err:
        site_bridge._as_json(page, "/api/corrections/pending")
    reason = err.value.reason
    assert "не выложен" in reason and "/api/corrections/pending" in reason
    # Причина написана для человека: без английского и без трассировки.
    assert not any(ch.isascii() and ch.isalpha() for ch in reason.replace("/api/corrections/pending", ""))

    # Пустой, но настоящий ответ — это НЕ ошибка: заявок просто нет.
    empty = FakeResponse("application/json", '{"corrections": []}')
    assert site_bridge._as_json(empty, "/api/corrections/pending") == {"corrections": []}


def test_deal_pdf_carries_the_financial_context_section():
    """Финансовый контекст в выгрузке (просьба Ксюши, 19 сентября 2026): на
    карточке блок есть, а в PDF его не было. «За сколько купили» без «сколько
    компания зарабатывает» — половина разговора, а отчет уходит из рук в руки.

    Показатели берутся за последний год ДО сделки, юрлицо и год названы прямо:
    отчетность сдается по юрлицу, а сделка заключается по группе, и подменять
    одно другим нельзя (урок про периметр из CLAUDE.md).
    """
    import deal_export

    # Прочерк, а не ноль: пустая строка отчетности и ноль в отчете — разное.
    assert deal_export._money(None) == "—" and deal_export._money("") == "—"
    assert deal_export._money(19_400_000_000) == "19,4 млрд ₽"
    assert deal_export._money(-511_000_000) == "−511 млн ₽"

    deal = {"id": "pdf-fin", "title": "Тестовая сделка", "date": "2026-09-01",
            "status": "Закрыта", "type": "M&A", "sum": "Не раскрыта",
            "buyer_name": "Покупатель", "seller": "Продавец", "eco": {}, "law": {}, "src": [],
            "finance": [{"role": "Покупаемая компания", "name": "Аэромар",
                         "legal_name": "АО «АЭРОМАР»", "inn": "7712025950", "year": 2024,
                         "revenue_rub": 19_400_000_000, "net_profit_rub": -511_000_000,
                         "assets_rub": 12_000_000_000, "equity_rub": None}]}
    pdf = deal_export.render_deal_pdf(deal)
    assert pdf.startswith(b"%PDF")
    # Без финансовых данных раздела нет вовсе — пустая таблица хуже ее отсутствия.
    plain = deal_export.render_deal_pdf({k: v for k, v in deal.items() if k != "finance"})
    assert len(plain) < len(pdf)


def test_export_finance_takes_the_year_before_the_deal():
    """Показывать в отчете о сделке 2023 года отчетность за 2025-й — значит
    отвечать не на тот вопрос. Отбор года проверяем на самом запросе."""
    import inspect

    import main as m

    src = inspect.getsource(m._export_finance)
    assert "FinancialReport.year <= year_cap" in src, "отбор по году до сделки пропал"
    assert "order_by(FinancialReport.year.desc())" in src, "берется не самый свежий из допустимых"
    # Имя компании — из профиля базы, а не из ЕГРЮЛ: «ПУБЛИЧНОЕ АКЦИОНЕРНОЕ
    # ОБЩЕСТВО "ВЫМПЕЛ-КОММУНИКАЦИИ"» капсом уже нарушало правило «язык для
    # людей» на экране мультипликаторов, и в PDF повторять это незачем.
    assert 'profile.get("name") or' in src


def test_egrul_change_text_is_a_sentence_not_a_machine_dump():
    """Читателю показывался машинный слепок записи ЕГРЮЛ.

    Найдено 19 сентября 2026 замером по боевому сайту: у 330 записей из 334
    поле `event_type` пусто, а в тексте лежала строка вида
    `{"СПВЗ": "Изменение сведений о юридическом лице…"}` — и она уходила
    прямо на страницу компании. Причина: `normalize_changes` искала ключи
    «Текст»/«Описание»/«Статус», а API отдает «СПВЗ», и срабатывал запасной
    путь `json.dumps(item)`. Урок: запасной путь, показывающий человеку
    внутреннее представление данных, хуже пустой строки.
    """
    import fns_client
    import main as m

    live = '{"СПВЗ": "Представление лицензирующим органом сведений о предоставлении лицензии"}'
    assert fns_client.change_text(live) == \
        "Представление лицензирующим органом сведений о предоставлении лицензии"
    # И словарем (новые записи), и строкой (уже лежащие в базе) — одинаково.
    assert fns_client.change_text({"СПВЗ": "Текст записи"}) == "Текст записи"
    assert "{" not in fns_client.change_text(live)
    # Ключа не знаем — берем самую длинную человеческую строку, а не слепок.
    assert fns_client.change_text({"Код": "12", "Что": "Длинное описание записи"}) == "Длинное описание записи"
    assert fns_client.change_text({}) == ""

    # Вид записи выводится из фразы: собственного поля «тип» у записи нет.
    assert m._change_kind(live) == "license"
    assert m._change_kind('{"СПВЗ": "Государственная регистрация изменений, внесенных в учредительные документы"}') == "charter"
    # Незнакомая формулировка НЕ приписывается к выдуманной категории.
    assert m._change_kind('{"СПВЗ": "Нечто небывалое"}') == ""
    # Машинный ключ вида не должен попадать в поле, которое рисуется на экране.
    import inspect
    src = inspect.getsource(m.company_fns)
    assert '"type": row.event_type,' in src, "ключ вида снова подставляется в видимое поле"


def test_health_carries_a_build_fingerprint(client):
    """«Какой код сейчас на сайте» должно быть одним запросом, а не
    расследованием.

    19 сентября 2026 выкладка встала: за день в git уехало восемь коммитов, а
    сайт отдавал сборку 18-го — в том числе без гейта, который перестает
    отвечать на «найди компромат на X». Чтобы это увидеть, пришлось сравнивать
    размер index.html, искать в нем признаки отдельных коммитов и в конце
    спрашивать сам ассистент.

    Отпечаток считается ПО СОДЕРЖИМОМУ ФАЙЛОВ, а не по git: в развернутом
    контейнере каталога .git может не быть, а файлы есть всегда.
    """
    import hashlib
    from pathlib import Path

    import main as m

    body = client.get("/health").json()
    assert body["status"] == "ok"
    build = body.get("build")
    # С 1 ноября 2026 маршруты лежат в app/ (H7): правка роутера не трогает
    # main.py, поэтому у папки свой ключ — иначе сравнение «сайт отстал»
    # не увидело бы выкладку роутеров.
    assert build and set(build) == {"main.py", "static/index.html", "app/"}, build
    root = Path(m.__file__).resolve().parent
    for name in ("main.py", "static/index.html"):
        want = hashlib.sha256((root / name).read_bytes()).hexdigest()[:8]
        assert build[name] == want, f"отпечаток {name} не совпадает с файлом"
        assert len(build[name]) == 8
    assert len(build["app/"]) == 8

    # Сравнение «сайт и чекаут совпадают» живет одной функцией, а не
    # переписывается заново в каждой рутине.
    import sys as _sys
    _sys.path.insert(0, str(root / "pipeline"))
    import check_deploy
    assert check_deploy.local_fingerprint() == build


def test_assistant_thread_delete_removes_its_messages_too(client):
    """Артем 19 сентября 2026: «плюс возможность удалять диалоги». Сервер это
    умел с самого начала, кнопки в интерфейсе не было ни одной. Здесь держим
    то, что легко потерять при правке модели: сообщения обязаны уходить
    вместе с диалогом, иначе они останутся в базе сиротами."""
    from db.models import AssistantMessage, AssistantThread
    _login(client, "udalenie-dialogov@example.com")
    me = client.get("/api/me").json()
    assert me["logged_in"] is True

    with get_session() as db:
        user = db.query(User).filter(User.email == "udalenie-dialogov@example.com").one()
        thread = AssistantThread(user_id=user.id, title="Сделки в недвижимости")
        db.add(thread)
        db.flush()
        db.add(AssistantMessage(thread_id=thread.id, role="user", body="вопрос"))
        db.add(AssistantMessage(thread_id=thread.id, role="assistant", body="ответ"))
        db.commit()
        thread_id = thread.id

    assert any(t["id"] == thread_id for t in client.get("/api/assistant/threads").json())
    assert client.delete("/api/assistant/threads/%d" % thread_id).status_code == 200
    assert not any(t["id"] == thread_id for t in client.get("/api/assistant/threads").json())

    with get_session() as db:
        assert db.query(AssistantThread).filter(AssistantThread.id == thread_id).count() == 0
        assert db.query(AssistantMessage).filter(AssistantMessage.thread_id == thread_id).count() == 0


def test_assistant_thread_of_another_person_cannot_be_deleted(client):
    """Чужой диалог не удаляется и не выдает своим существованием: 404, а не 403."""
    from db.models import AssistantThread
    _login(client, "chuzhoy-dialog@example.com")
    with get_session() as db:
        owner = db.query(User).filter(User.email == "chuzhoy-dialog@example.com").one()
        thread = AssistantThread(user_id=owner.id, title="Мой разговор")
        db.add(thread)
        db.commit()
        thread_id = thread.id
    client.post("/api/auth/logout")
    _login(client, "postoronniy@example.com")
    assert client.delete("/api/assistant/threads/%d" % thread_id).status_code == 404


def test_a_missing_console_topic_is_reported_once(tmp_path, monkeypatch):
    """Пустой прогон тоже обязан заметить, что тема консоли не заведена.

    20 сентября 2026: тема «Заметки от пользователей» так и не была заведена
    (бот узнает номер только командой /topic внутри нее), а проверка стояла
    рядом с отправкой — то есть при пустой очереди не выполнялась вовсе, и
    рутина три дня отчитывалась «заметок нет», молча роняя будущие сообщения
    в общую ленту группы. Проверка переехала в начало прогона; чтобы
    напоминание раз в три часа не стало шумом, громко оно звучит один раз.
    """
    import importlib
    import json
    import sys as _sys
    root = Path(__file__).resolve().parent
    _sys.path.insert(0, str(root / "pipeline"))
    _sys.path.insert(0, str(root / "pipeline" / "ingest"))
    mod = importlib.import_module("send_corrections_to_console")
    marker = tmp_path / "console_topics_missing.json"
    monkeypatch.setattr(mod, "TOPIC_NOTE", str(marker))
    monkeypatch.setattr(mod.console_topics, "thread_id", lambda kind: None)

    first = mod.topic_note("user_notes", today="2026-09-20")
    assert first and "не заведена" in first and "/topic" in first
    assert marker.exists()

    second = mod.topic_note("user_notes", today="2026-09-21")
    assert second and "по-прежнему" in second and "2026-09-20" in second
    assert "/topic" not in second

    # Тему завели — молчим и снимаем отметку: если тема пропадет снова,
    # предупреждение должно прозвучать нормально, а не вполголоса со старой
    # датой.
    monkeypatch.setattr(mod.console_topics, "thread_id", lambda kind: 42)
    assert mod.topic_note("user_notes", today="2026-09-21") is None
    assert json.loads(marker.read_text(encoding="utf-8")) == {}

    monkeypatch.setattr(mod.console_topics, "thread_id", lambda kind: None)
    again = mod.topic_note("user_notes", today="2026-10-01")
    assert again and "/topic" in again, again

    # Сайт не ответил списком тем (29 октября 2026: обрыв связи ставил отметку
    # «не заведена», а следующий прогон ее снимал — два коммита шума каждые три
    # часа): отметка не трогается, ответ говорит про связь, а не про тему.
    marker.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(mod.console_topics, "site_answered", lambda: False)
    down = mod.topic_note("user_notes", today="2026-10-29")
    assert down and "не ответил" in down and "/topic" not in down, down
    assert json.loads(marker.read_text(encoding="utf-8")) == {}
    monkeypatch.setattr(mod.console_topics, "site_answered", lambda: True)


def _clear_channel_settings(main_module):
    from db.session import get_session
    db = get_session()
    try:
        for key in (main_module.CHANNEL_SETTING, main_module.REALTY_CHANNEL_SETTING):
            row = db.get(main_module.AppSetting, key)
            if row is not None:
                db.delete(row)
        db.commit()
    finally:
        db.close()


def test_realty_channel_gets_its_own_slot_and_never_replaces_the_main_one(client, monkeypatch):
    """2 октября 2026 владелец добавил бота во второй канал, «Компас -
    Недвижимость», и сайт записал его адрес в ячейку ОСНОВНОГО канала: пока
    канал был один, любой новый считался основным. Публикацию спасла только
    переменная окружения рутин. Канал с «недвижимостью» в названии — своя
    ячейка; основной остается основным; консоль не пишет ни в один из них."""
    _mod_env(monkeypatch)
    import main as main_module
    _clear_channel_settings(main_module)
    main_module._CHANNEL_IDS_TOLD.clear()
    sent = []
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)))
    try:
        for mid, chat in ((1, {"id": -1004448538000, "type": "channel", "title": "Проект Компас"}),
                          (2, {"id": -1003727637000, "type": "channel",
                               "title": "Компас - Недвижимость"})):
            r = client.post("/api/telegram/webhook/тайна", json={
                "channel_post": {"message_id": mid, "chat": chat, "text": "тест"}})
            assert r.status_code == 200
        body = client.get("/api/moderation/channel", params={"token": "тайна"}).json()
        assert body["chat_id"] == "-1004448538000", body
        assert body["realty_chat_id"] == "-1003727637000", body
        told = [kw["text"] for m, kw in sent if m == "sendMessage" and "Недвижимость" in kw["text"]]
        assert told and "о недвижимости" in told[0], told
        from db.session import get_session
        db = get_session()
        try:
            assert {"-1004448538000", "-1003727637000"} <= main_module._channel_chat_ids(db)
        finally:
            db.close()
    finally:
        _clear_channel_settings(main_module)


def test_realty_channel_stuck_in_the_main_slot_is_moved_to_its_own(client, monkeypatch):
    """Так база сайта выглядела 2 октября 2026: в ячейке основного канала —
    адрес канала недвижимости. Сайт спрашивает у Telegram название и
    перекладывает адрес в свою ячейку, не дожидаясь, пока кто-то напишет в канал."""
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    import main as main_module
    _clear_channel_settings(main_module)
    main_module._CHAT_TITLES.clear()
    monkeypatch.setattr(main_module.notification_service, "tg_api",
                        lambda method, **kw: {"ok": True, "result": {
                            "type": "channel", "title": "Компас - Недвижимость"}}
                        if method == "getChat" else None)
    from db.session import get_session
    db = get_session()
    try:
        main_module._remember_setting(db, main_module.CHANNEL_SETTING, "-1003727637000")
    finally:
        db.close()
    try:
        body = client.get("/api/moderation/channel", params={"token": "тайна"}).json()
        assert body["chat_id"] is None, body
        assert body["realty_chat_id"] == "-1003727637000", body
    finally:
        _clear_channel_settings(main_module)
        main_module._CHAT_TITLES.clear()


def test_robots_txt_keeps_robots_out_of_data_and_api(client):
    """База отдается сайтом одним файлом; robots.txt — первое, что видит
    добросовестный сборщик (см. docs/sources_legal.md, «Права на базу
    данных»)."""
    r = client.get("/robots.txt")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/plain")
    assert "Disallow: /static/data/" in r.text and "Disallow: /api/" in r.text


def test_access_gate_is_off_by_default_since_launch():
    """3 октября 2026 — запуск для всех: дверь «Войти / Запросить доступ» снята,
    умолчание ACCESS_GATE — «0» (docs/access_gate.md). Включается обратно только
    переменной окружения."""
    src = open(os.path.join(os.path.dirname(__file__), "app", "core.py"), encoding="utf-8").read()
    assert 'os.environ.get("ACCESS_GATE", "0") == "1"' in src


# ---------------------------------------------------------------------------
# Бот для читателя (4 октября 2026). Владелец нажал в кабинете «Подключить
# Telegram», потом «Старт» — и получил инструкцию модерации. Ее получал бы
# любой читатель: /start отвечал всем справкой консоли, привязка шла молча.

CONSOLE_WORDS = ("опубликовать", "придержать", "выкинуть", "черновик", "проект поста")


def _bot_sent(monkeypatch):
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    return sent


def _say(client, chat_id, text, sender=None):
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "chat": {"id": chat_id, "type": "private"}, "from": {"id": sender or chat_id}, "text": text}})


def test_reader_start_gets_a_reader_welcome_not_the_console(client, monkeypatch):
    _mod_env(monkeypatch)
    sent = _bot_sent(monkeypatch)
    _say(client, 555001, "/start")
    assert sent, "читатель нажал «Старт» и не получил ответа"
    text = sent[0][1]["text"].lower()
    assert "уведомления" in text and "личном кабинете" in text
    assert not any(w in text for w in CONSOLE_WORDS), text
    url = sent[0][1]["reply_markup"]["inline_keyboard"][0][0]["url"]
    assert url.endswith("/#/account?tab=notifications")
    # Просто текст — не тишина и не консоль.
    sent.clear()
    _say(client, 555001, "здравствуйте, как подписаться?")
    assert sent and "только присылает уведомления" in sent[0][1]["text"]
    # Участник консоли в личке видит то же приветствие и подсказку про /help.
    sent.clear()
    _say(client, 111, "/start")
    assert "уведомления" in sent[0][1]["text"] and "/help" in sent[0][1]["text"]
    assert "опубликовать" not in sent[0][1]["text"].lower()


def test_telegram_link_confirms_binding_and_explains_a_stale_link(client, monkeypatch):
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_BOT_USERNAME", "compass_test_bot")
    _login(client, "tg-link-%s@firm.ru" % uuid.uuid4().hex[:8])
    first = client.post("/api/notification-preferences/telegram-link").json()
    again = client.post("/api/notification-preferences/telegram-link").json()
    # Повторное нажатие не обесценивает уже открытую ссылку.
    assert first["url"] == again["url"] and first["code"].startswith("kompas_")
    assert first["url"].endswith("?start=" + first["code"])
    sent = _bot_sent(monkeypatch)
    _say(client, 555002, "/start " + first["code"])
    assert sent and "Telegram подключен" in sent[0][1]["text"]
    assert not any(w in sent[0][1]["text"].lower() for w in CONSOLE_WORDS)
    prefs = client.get("/api/notification-preferences").json()
    assert prefs["telegram_connected"] is True and prefs["telegram_enabled"] is True
    # Та же ссылка второй раз — «уже подключен», а не «ошибка».
    sent.clear()
    _say(client, 555002, "/start " + first["code"])
    assert "подключен" in sent[0][1]["text"]
    # Чужой или устаревший ключ — понятный ответ, что делать.
    sent.clear()
    _say(client, 555003, "/start kompas_" + "x" * 32)
    assert "устарела" in sent[0][1]["text"]
    # Ключ можно просто отправить текстом — на случай, когда Telegram открыл
    # чат без кнопки «Старт».
    client.delete("/api/notification-preferences/telegram-link")
    code = client.post("/api/notification-preferences/telegram-link").json()["code"]
    sent.clear()
    _say(client, 555004, code)
    assert "Telegram подключен" in sent[0][1]["text"]
    # /stop выключает уведомления, привязка остается.
    sent.clear()
    _say(client, 555004, "/stop")
    assert "выключены" in sent[0][1]["text"]
    prefs = client.get("/api/notification-preferences").json()
    assert prefs["telegram_connected"] is True and prefs["telegram_enabled"] is False
    # «Отвязать» в кабинете забывает чат.
    assert client.delete("/api/notification-preferences/telegram-link").json() == {"ok": True}
    assert client.get("/api/notification-preferences").json()["telegram_connected"] is False


def test_notification_reaches_telegram_with_bold_title_and_a_button(client, monkeypatch):
    import notification_service as ns
    user = _login(client, "tg-notify-%s@firm.ru" % uuid.uuid4().hex[:8])
    db = get_session()
    try:
        prefs = ns.get_preferences(db, user.id)
        prefs.telegram_chat_id, prefs.telegram_enabled = "555005", True
        db.commit()
        calls = []

        class _Resp:
            def raise_for_status(self):
                return None
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
        monkeypatch.setattr(ns.httpx, "post", lambda url, json, timeout: calls.append(json) or _Resp())
        create_notification(db, db.get(User, user.id), title="Новая сделка по вашей подписке: А & Б",
                            body="Совпало: отрасль «Банки».", link="https://projectcompass.ru/#/deal/x1")
    finally:
        db.close()
    assert calls, "уведомление не ушло в Telegram"
    body = calls[0]
    assert body["parse_mode"] == "HTML" and body["text"].startswith("<b>Новая сделка")
    assert "&amp;" in body["text"] and "https://" not in body["text"]
    assert body["reply_markup"]["inline_keyboard"][0][0] == {
        "text": "Открыть на сайте", "url": "https://projectcompass.ru/#/deal/x1"}


def test_weekly_digest_text_counts_deals_and_lots_apart():
    sys.path.insert(0, str(Path("pipeline")))
    import send_weekly_digest as wd
    today = date(2026, 10, 5)
    deals = [{"id": "a", "title": "А купила Б", "status": "Закрыта", "added": "2026-10-03"},
             {"id": "b", "title": "В купила Г", "status": "Обсуждается", "added": "2026-10-01"},
             {"id": "c", "title": "Лот", "type": "Продажа с торгов", "status": "Обсуждается",
              "added": "2026-10-02"},
             {"id": "d", "title": "Старое", "status": "Закрыта", "added": "2026-09-01"}]
    text = wd.digest_body(deals, today)
    assert text.startswith("За неделю в «Компасе» 2 новые сделки:")
    assert "• А купила Б — закрыта" in text and "Старое" not in text
    assert "1 лот выставлен на торги." in text
    assert wd.digest_body(deals[3:], today) is None
    linked = wd.digest_body(deals, today, "https://x.ru/")
    assert "• [А купила Б](https://x.ru/#/deal/a) — закрыта" in linked
    import notification_service as ns
    assert '<a href="https://x.ru/#/deal/a">А купила Б</a>' in ns.telegram_text("T", linked)
    assert "А купила Б (https://x.ru/#/deal/a)" in ns.plain_links(linked)


def test_weekly_digest_goes_once_a_week_on_monday_morning(client, monkeypatch):
    from datetime import timezone
    from db.models import AppSetting
    sent = []
    import pipeline.send_weekly_digest as wd
    monkeypatch.setattr(wd, "send_digest", lambda db, deals, today, base: sent.append(today) or 3)
    sunday = datetime(2026, 10, 11, 9, 0, tzinfo=timezone.utc)
    early = datetime(2026, 10, 12, 6, 0, tzinfo=timezone.utc)      # 09:00 МСК
    monday = datetime(2026, 10, 12, 7, 5, tzinfo=timezone.utc)     # 10:05 МСК
    db = get_session()
    try:
        key = main._weekly_digest_key(monday)
        row = db.get(AppSetting, key)
        if row:
            db.delete(row)
            db.commit()
        assert main._weekly_digest_once(db, sunday) is None
        assert main._weekly_digest_once(db, early) is None
        assert main._weekly_digest_once(db, monday) == 3
        assert main._weekly_digest_once(db, monday) is None, "вторая рассылка за ту же неделю"
        assert sent == [date(2026, 10, 12)]
    finally:
        db.close()


def test_question_on_a_post_draft_is_a_note_and_a_rewrite_can_be_undone(client, monkeypatch):
    """4 октября 2026: партнер ответил на проект поста OTP Bank «Что такое
    luminor?», бот принял вопрос за новый текст поста и одобрил его —
    ближайшая публикация ушла бы в канал тремя словами, а отменить было
    нечем. Вопрос — заметка, пост не тронут; настоящая замена текста
    отменяется ответом «отмена»."""
    from db.models import ModerationDecision
    _mod_env(monkeypatch)
    sent = _bot_sent(monkeypatch)
    deal = "gq%s" % uuid.uuid4().hex[:6]
    draft = {"message_id": 501, "text": "[пост %s] — В КАНАЛ, на одобрение\n\n%s" % (deal, "Длинный текст поста. " * 20)}
    group = {"id": -1001234567890, "type": "supergroup"}

    def reply(text, to):
        client.post("/api/telegram/webhook/тайна", json={"message": {
            "chat": group, "from": {"id": 111}, "text": text, "reply_to_message": to}})

    def decisions():
        db = get_session()
        try:
            return [(d.verdict, d.edited_text, d.consumed) for d in
                    db.query(ModerationDecision).filter_by(deal_id=deal).order_by(ModerationDecision.id)]
        finally:
            db.close()

    # Владелец: «если спрашивают и вопросительный знак в конце — не отправляй
    # карту в канал, а отвечай на вопрос». Вопрос придерживает карточку и
    # получает ответ следом.
    monkeypatch.setattr(core, "_in_background", lambda fn: fn())
    monkeypatch.setattr(console, "_console_answer", lambda deal_id, q: "Luminor — банк в странах Балтии.")
    reply("Что такое luminor?", draft)
    assert decisions() == [("hold", None, False), ("note", "Что такое luminor?", False)]
    texts = [kw["text"] for m, kw in sent if m == "sendMessage"]
    assert any("в канал ничего не уходит" in x for x in texts), texts
    assert texts[-1] == "Ответ: Luminor — банк в странах Балтии."
    assert not any(m == "editMessageText" for m, _ in sent), "проект поста с кнопками правиться не должен"
    # Модель не ответила — честно говорим, кто ответит.
    monkeypatch.setattr(console, "_console_answer", lambda deal_id, q: None)
    sent.clear()
    reply("А кто покупатель?", {"message_id": 503, "text": "[карточка %s] OTP" % deal})
    assert decisions()[-2:] == [("hold", None, False), ("note", "А кто покупатель?", False)]
    assert "рутина притока" in sent[-1][1]["text"]
    # Короткая реплика без вопросительного знака — не текст поста и не вопрос.
    sent.clear()
    reply("Убери строку про дивиденды", draft)
    assert decisions()[-1][0] == "note" and decisions()[-2][0] == "note"
    assert "пост не тронут" in sent[-1][1]["text"]
    # Полный новый текст — замена, и ее можно отменить.
    sent.clear()
    reply("Новый текст поста целиком. " * 12, draft)
    assert decisions()[-1][:2] == ("approve", ("Новый текст поста целиком. " * 12).strip())
    confirm = sent[-1][1]["text"]
    assert "Принято: пост уйдет с вашим текстом" in confirm and "(правка поста %s)" % deal in confirm
    sent.clear()
    reply("отмена", {"message_id": 502, "text": confirm})
    assert decisions()[-1] == ("approve", ("Новый текст поста целиком. " * 12).strip(), True)
    assert "Отменено" in sent[-1][1]["text"]
    # «отмена» не стала новой правкой.
    assert [d for d in decisions() if d[1] == "отмена"] == []


def test_ops_activity_counts_people_without_metrika(client, monkeypatch):
    """14 октября 2026: Метрика не отвечает — активность видна из нашей базы.
    Закрыто тем же токеном, что и панель основателей; без него — 404."""
    _mod_env(monkeypatch)
    assert client.get("/api/ops/activity").status_code == 404
    before = client.get("/api/ops/activity", params={"token": "тайна"}).json()
    r = client.post("/api/auth/register", json={"email": "activity-probe@example.com", "password": "Пароль-надежный-1", "full_name": "Проба Активности"})
    assert r.status_code in (200, 201), r.text
    after = client.get("/api/ops/activity", params={"token": "тайна"}).json()
    assert after["users"] == before["users"] + 1
    assert after["new_users_1d"] == before["new_users_1d"] + 1
    assert len(after["by_day"]) == 14 and after["by_day"][-1]["new_users"] >= 1
    page = client.get("/ops/activity", params={"token": "тайна"})
    assert page.status_code == 200 and "Активность на сайте" in page.text


def test_own_traffic_counter_records_views_and_shows_them(client, monkeypatch):
    """14 октября 2026: свой счетчик посещений вместо молчащей Метрики.
    Отметка экрана пишется без личных данных, роботы и наши проверки
    (безголовый браузер) не считаются, черновики карточек — тоже; страница
    /ops/traffic закрыта токеном и показывает, что смотрели и откуда пришли."""
    import traffic
    _mod_env(monkeypatch)
    human = {"user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1"}
    v, s = "a1b2c3d4e5f60718293a4b5c", "0f1e2d3c4b5a69788796a5b4"
    deal = next(d for d in main.base_data.promoted()["deals"] if d.get("title"))
    before = client.get("/api/ops/traffic", params={"token": "тайна", "days": 1}).json()
    client.post("/api/t", headers=human, json={"path": "/", "v": v, "s": s, "ref": "https://t.me/compass", "w": 390})
    client.post("/api/t", headers=human, json={"path": "/deal/%s" % deal["id"], "v": v, "s": s, "w": 390})
    client.post("/api/t", headers=human, json={"path": "/search/%D0%A1%D0%B1%D0%B5%D1%80", "v": v, "s": s, "w": 390})
    client.post("/api/t", headers={"user-agent": "Mozilla/5.0 HeadlessChrome/140"}, json={"path": "/", "v": v, "s": s})
    client.post("/api/t", headers={"user-agent": "YandexBot/3.0"}, json={"path": "/", "v": v, "s": s})
    client.post("/api/t", headers=human, json={"path": "/preview/gxyz", "v": v, "s": s})
    client.post("/api/t", headers=human, json={"path": "/", "v": "bad id!", "s": s})
    st = client.get("/api/ops/traffic", params={"token": "тайна", "days": 1}).json()
    assert st["views"] == before["views"] + 3, (before["views"], st["views"])
    assert any(p == "/deal/%s" % deal["id"] for p, *_ in st["top_deals"])
    assert any(p == "/search/Сбер" for p, *_ in st["top_searches"])
    assert dict(st["sources"]).get("Telegram", 0) >= 1
    assert st["labels"]["/deal/%s" % deal["id"]] == deal["title"]
    assert client.get("/ops/traffic", params={"metrika": 0}).status_code == 404
    page = client.get("/ops/traffic", params={"token": "тайна", "days": 1, "metrika": 0})
    assert page.status_code == 200 and "Посещаемость сайта" in page.text and "Что ищут" in page.text
    lines = traffic.console_lines(st)
    assert "Посетителей" in lines[1]
    assert traffic.normalize("/preview/x") is None and traffic.normalize("/deal/../../etc") is None


def test_text_reply_to_a_milestone_replaces_its_post_and_publishes_it(client, monkeypatch):
    """20 октября 2026: партнер ответил своим текстом на «[веха g97679d43~closed]»
    («Лабинский»), а сайт эту метку не разбирал — правка пропала молча. Полный
    текст заменяет пост этапа и выпускает его; вопрос — заметка к сделке."""
    _mod_env(monkeypatch)
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-100777")
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append((method, p))
                        or {"ok": True, "result": {"message_id": 9100}})
    monkeypatch.setattr(console, "_milestone_already_out", lambda event_id: False)
    deal = "g%s" % uuid.uuid4().hex[:8]
    combo = deal + "~closed"
    assert client.post("/api/ops/milestone-draft", json={
        "token": "тайна", "combo": combo, "event_id": deal + "-closed", "text": "📌 <b>старый текст</b>",
        "buttons": None, "route": ["main"]}).status_code == 200
    marker = "📌 [веха %s] — В КАНАЛ, на проверку" % combo
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": "А кто покупатель?", "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 11, "text": marker}}})
    assert not [p for m, p in sent if p.get("chat_id") == "-100777"]
    new = ("ВТБ продал агрохолдинг «Лабинский» за 50 млрд рублей\n\nПокупатель: агрохолдинг «Просторы»\n"
           "Продавец: ВТБ\nПредмет: агрокомплекс «Лабинский», включая земельные участки")
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": new, "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 12, "text": marker}}})
    assert _wait_for(lambda: [p for m, p in sent if p.get("chat_id") == "-100777"])
    post = [p for m, p in sent if p.get("chat_id") == "-100777"][0]
    assert "«Лабинский», включая земельные участки" in post["text"] and "старый" not in post["text"]
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] in (deal, combo)]
    assert {d["verdict"] for d in rows} == {"note", "post_yes"}, rows
    client.post("/api/moderation/decisions/consume", json={"token": "тайна", "ids": [d["id"] for d in rows]})


def test_text_reply_to_a_post_edit_proposal_becomes_the_new_post_text(client, monkeypatch):
    """29 октября 2026, «Агропромкредит». Владелец о постах со своим текстом:
    «напиши в консоли, что хочешь обновить в посте и как будет выглядеть новый
    пост… мы нажмем согласие или отказ или направим новую редакцию». Полный
    текст в ответ на «[правка поста <id>]» — решение `<id>~edit`/post_yes с
    этим текстом; вопрос — заметка; «отмена» снимает непримененное решение."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append((method, p))
                        or {"ok": True, "result": {"message_id": 9200}})
    deal = "g%s" % uuid.uuid4().hex[:8]
    marker = "✏️ [правка поста %s] — пост о сделке уже вышел в канале; предлагаю заменить его текст" % deal
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": "А сумма точно 1,4?", "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 21, "text": marker}}})
    new = ("«ЭсЭфАй» купила банк «Агропромкредит» за 1,427 млрд рублей\n\nПокупатель: ПАО «ЭсЭфАй»\n"
           "Продавец: Промсвязьбанк\nПредмет: 50% банка и две компании с оставшейся долей\nСумма: 1,427 млрд ₽")
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": new, "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 22, "text": marker}}})
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] in (deal, deal + "~edit")]
    assert {(d["deal_id"], d["verdict"]) for d in rows} == {(deal, "note"), (deal + "~edit", "post_yes")}, rows
    assert next(d for d in rows if d["verdict"] == "post_yes")["edited_text"] == new
    accepted = [p["text"] for m, p in sent if "(правка поста %s~edit)" % deal in str(p.get("text"))]
    assert accepted and "изменится на ваш текст" in accepted[0]
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": "отмена", "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 23, "text": accepted[0]}}})
    left = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == deal + "~edit"]
    assert left == [], left
    client.post("/api/moderation/decisions/consume", json={"token": "тайна", "ids": [d["id"] for d in rows]})


def test_unrecognised_reply_in_the_console_goes_to_the_agent_not_into_silence(client, monkeypatch):
    """Ответ человека на сообщение бота, которое ни одно правило не разобрало,
    не пропадает молча: он уходит агенту (тема «Клод»), а человеку сразу
    сказано, что будет дальше (20 октября 2026, «Лабинский»)."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append(p) or {"ok": True})
    marker = "Компас · публикация — непонятное сообщение %s" % uuid.uuid4().hex[:6]
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "message_id": 501, "text": "Сделай вот так", "chat": {"id": -1001, "type": "supergroup"},
        "from": {"id": 222, "first_name": "Артем"},
        "reply_to_message": {"message_id": 500, "text": marker, "from": {"id": 1, "is_bot": True}}}})
    assert any("передал агенту" in str(p.get("text")) for p in sent), sent
    rows = client.get("/api/claude/inbox", params={"token": "тайна"}).json()["messages"]
    mine = [m for m in rows if m.get("reply_to_text") == marker]
    assert mine and mine[0]["text"] == "Сделай вот так"
    client.post("/api/claude/inbox/consume", json={"token": "тайна", "ids": [m["id"] for m in mine]})


def test_manual_edit_in_the_channel_is_remembered_for_the_routine(client, monkeypatch):
    """21 октября 2026: владелец поправил пост прямо в канале, а агент следом
    вернул прежний текст — о ручной правке никто не знал. Сайт запоминает
    правку, рутина публикации ее не перезаписывает."""
    _mod_env(monkeypatch)
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: {"ok": True})
    mid = 70000 + int(uuid.uuid4().int % 1000)
    client.post("/api/telegram/webhook/тайна", json={"edited_channel_post": {
        "message_id": mid, "edit_date": 1, "text": "правка владельца",
        "chat": {"id": -100777, "type": "channel", "title": "Проект Компас"}}})
    edits = client.get("/api/ops/channel-edits", params={"token": "тайна"}).json()["edits"]
    assert "-100777:%d" % mid in edits
    assert edits["-100777:%d" % mid]["text"] == "правка владельца", "текст правки хранится — по нему видно, что владелец меняет"
    assert client.get("/api/ops/channel-edits", params={"token": "нет"}).status_code == 404


def test_ask_refuses_politely_when_all_slots_are_busy(client, monkeypatch):
    """Аудит кода 28 октября 2026 (H7): вопрос ассистенту держит поток до 60 с,
    потоков 40 — сорок вопросов разом вешали бы сайт. Лишний вопрос получает
    вежливый ответ, а не очередь на минуту."""
    import threading
    monkeypatch.setattr(assistant, "_ask_slots", threading.BoundedSemaphore(1))
    monkeypatch.setattr(assistant, "ASK_QUEUE_WAIT", 0.05)
    assert assistant._ask_slots.acquire(timeout=1)
    try:
        r = client.post("/api/ask", json={"question": "Крупнейшие сделки 2026 года"})
        assert r.status_code == 200 and r.json()["intent"] == "busy"
        assert "много вопросов" in r.json()["answer"]
    finally:
        assistant._ask_slots.release()


def test_queue_hides_raw_the_owner_already_answered_and_names_second_reading(monkeypatch):
    """28 октября 2026. Владелец ответил на 6 сомнительных, нажал /start — и
    увидел те же 13: решение живет в базе сайта до ближайшей публикации, а
    очередь читалась из файлов. Отвеченное сырье не показывается, его число
    названо. Карточка, принятая без второго чтения (ЛСР), раньше не попадала
    ни в один блок — теперь она в «ждут прочтения» без кнопки «Опубликовать»."""
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **kw: sent.append((method, kw)) or {"ok": True})
    monkeypatch.setattr(console, "_answered_decisions", lambda: {"d1": "drop", "gs2": "approve"})
    hold = {"drafts": [{"draft_id": "d1", "title": "Отвеченная новость", "hold_reasons": ["x"]},
                       {"draft_id": "d2", "title": "Новая новость", "hold_reasons": ["y"]}]}
    pending = {"cards": [
        {"id": "g2nd", "title": "ЛСР выкупит акции", "buyer_name": "«ЛСР»",
         "reviewed": "2026-10-28", "accepted": "2026-10-28"},
        {"id": "gs2", "title": "Уже одобренная", "buyer_name": "«Б»",
         "reviewed": "2026-10-28", "accepted": "2026-10-28", "second_read": "2026-10-28",
         "draft_sent": True},
    ]}
    state = {"raw_sent_titles": {"d1": "Отвеченная новость", "d2": "Новая новость"}}
    monkeypatch.setattr(core, "_read_json", lambda path, default:
                        pending if "pending" in path else (hold if "hold" in path
                                                           else (state if "moderation_state" in path else {})))
    monkeypatch.setattr(main.os.path, "isdir", lambda p: True)
    monkeypatch.setattr(main.os, "listdir", lambda p: ["2026-10-28.json"])

    main._send_queue_batch(-100, "raw")
    texts = [kw.get("text", "") for _m, kw in sent]
    assert any("без вашего ответа: 1" in t and "Еще 1 вы уже решили" in t for t in texts), texts
    assert not [t for t in texts if "d1" in t], "отвеченное сырье показано снова"
    assert [t for t in texts if "d2" in t]

    sent.clear()
    main._send_queue_batch(-100, "unread")
    texts = [kw.get("text", "") for _m, kw in sent]
    card = next(t for t in texts if "g2nd" in t)
    assert "ждет второго чтения" in card, card
    kb = next(kw["reply_markup"] for _m, kw in sent if "g2nd" in kw.get("text", ""))
    assert [b["text"] for row in kb["inline_keyboard"] for b in row] == ["✏️ Изменить", "🗑 Выкинуть"]

    # Карточка, по которой решение уже нажато, приходит без кнопок и с пометкой.
    sent.clear()
    main._send_queue_batch(-100, "soon")
    msg = next(kw for _m, kw in sent if "gs2" in kw.get("text", ""))
    assert "решение записано" in msg["text"] and "reply_markup" not in msg
    # …и в шапке «еще не ответили» не считается (15 декабря 2026, «Деметра»).
    head = next(kw["text"] for _m, kw in sent if "Вы еще не ответили" in kw.get("text", ""))
    assert "карточек 0" in head and "Еще 1 вы уже решили" in head, head


def test_telegram_poll_retries_within_seconds_not_a_minute():
    """30 октября 2026: связь хостинга с Telegram рвется часто (186 обрывов
    SSL на 22 ответа за два часа), а пауза после обрыва росла до минуты —
    кнопка в консоли висела. Потолок паузы — несколько секунд."""
    assert console.POLL_PAUSE_MAX <= 5 and console.TELEGRAM_POLL_TIMEOUT <= 10
    src = (Path(console.__file__)).read_text(encoding="utf-8")
    assert "pause = min(pause * 2, POLL_PAUSE_MAX)" in src and "pause * 2, 60.0" not in src


def test_text_reply_to_a_digest_draft_becomes_the_digest_text(client, monkeypatch):
    """2 ноября 2026: владелец переписал сводку за октябрь ответом на черновик
    «[сводка 2026-10]», а разбора такой метки не было — текст пропал без
    решения и без ответа. Полный текст — решение `digest~<месяц>`/post_yes с
    ним; вопрос — заметка."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append((method, p))
                        or {"ok": True, "result": {"message_id": 9300}})
    key = "2030-05"
    marker = "📊 [сводка %s] — В ОСНОВНОЙ КАНАЛ, на проверку\nИтоги месяца одним постом." % key
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": "А почему так мало сделок?", "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 31, "text": marker}}})
    new = ("📊 Рынок слияний и поглощений в мае 2030\n\nЗа май мы рассказали о 115 сделках.\n\n"
           "В каких отраслях больше всего сделок: недвижимость — 44, ГМК и добыча — 12.\n\n#статистика #MA")
    client.post("/api/telegram/webhook/тайна", json={"message": {
        "text": new, "chat": {"id": 222}, "from": {"id": 222},
        "reply_to_message": {"message_id": 32, "text": marker}}})
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "digest~" + key]
    # Ответ в консоли — всегда публикация (владелец, 2 ноября 2026).
    assert {d["verdict"] for d in rows} == {"note", "post_yes"}, rows
    assert next(d for d in rows if d["verdict"] == "post_yes")["edited_text"] == new
    assert any("сводка выйдет в канал с вашим текстом" in str(p.get("text")) for _m, p in sent)
    client.post("/api/moderation/decisions/consume", json={"token": "тайна", "ids": [d["id"] for d in rows]})


def test_post_channel_buttons_record_a_channel_choice(client, monkeypatch):
    """«🏠 Только недвижимость» / «📰 Только основной» под проектом поста (владелец,
    10 ноября 2026, «Форум-Групп»): сайт принимает нажатие и хранит выбор канала."""
    _mod_env(monkeypatch)
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: {"ok": True})
    for did, btn in (("gchanr", "post_realty"), ("gchanm", "post_main"), ("gchanb", "post_both")):
        client.post("/api/telegram/webhook/тайна", json={
            "callback_query": {"id": "cb-" + did, "from": {"id": 222, "first_name": "Борис"},
                                "data": "mod:%s:%s" % (did, btn),
                                "message": {"message_id": 9, "chat": {"id": 222}, "text": "[пост %s] x" % did}}})
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] in ("gchanr", "gchanm", "gchanb")]
    assert {(r["deal_id"], r["verdict"]) for r in rows} == {("gchanr", "post_realty"), ("gchanm", "post_main"),
                                                          ("gchanb", "post_both")}
    client.post("/api/moderation/decisions/consume", json={"token": "тайна", "ids": [r["id"] for r in rows]})


def test_held_post_waits_and_shows_in_held_list(client, monkeypatch):
    """«✋ Придержать пост» (владелец, 10 ноября 2026): сайт принимает нажатие, а
    придержанный пост карточки на сайте показывается в «Что придержано» с кнопками выпуска."""
    _mod_env(monkeypatch)
    sent = []
    monkeypatch.setattr(main.notification_service, "tg_api", lambda method, **p: sent.append((method, p)) or {"ok": True})
    client.post("/api/telegram/webhook/тайна", json={
        "callback_query": {"id": "cb-h", "from": {"id": 222, "first_name": "Борис"}, "data": "mod:gheld1:post_hold",
                            "message": {"message_id": 9, "chat": {"id": 222}, "text": "[пост gheld1] x"}}})
    rows = [d for d in client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
            if d["deal_id"] == "gheld1"]
    assert [r["verdict"] for r in rows] == ["post_hold"]
    client.post("/api/moderation/decisions/consume", json={"token": "тайна", "ids": [r["id"] for r in rows]})
    from app import console
    deal = {"id": "gheld1", "title": "Тест", "post_held": True, "ind": "ИТ", "status": "Закрыта", "src": []}
    monkeypatch.setattr(console.base_data, "promoted", lambda: {"deals": [deal], "companies": {}, "telegram_posts": {}})
    assert [d["id"] for d in console._held_posts()] == ["gheld1"]
    sent.clear()
    console._send_held_posts(1, [deal], {})
    kb = [m for m, p in sent if m == "sendMessage" and p.get("reply_markup")]
    assert kb, sent


def test_owner_take_beats_an_automatic_drop_of_the_same_news():
    """Владелец нажал «Это сделка», а забор через 8 минут отсеял ту же новость
    ('auto-drop', ТК Prisma, 16 ноября 2026) — решение человека обязано
    примениться: автоотсев карточку не рождает и новость не закрывает."""
    import sys
    sys.path.insert(0, str(Path("pipeline/ingest")))
    import approve
    drafts = [{"draft_id": "d1", "title": "Торговый комплекс продают за 800 млн рублей"}]
    decisions = [{"deal_id": "d1", "verdict": "take"}]
    take, drop = approve.plan_raw(drafts, decisions, decided_raw={"d1": "auto-drop"})
    assert [d["draft_id"] for d in take] == ["d1"] and not drop


def test_a_press_during_a_database_outage_is_not_lost_silently(client, monkeypatch):
    """17 ноября 2026 база сайта отвечала ошибкой на все подряд: опрос Telegram сдвигал
    номер обновления до обработки, и нажатия терялись насовсем; при этом «Принято»
    уходило человеку раньше записи решения. Теперь: база не отвечает — номер не
    сдвигается, обновление придет снова; ошибка базы на одном обновлении при живой базе —
    идем дальше; запись решения не прошла — человек видит «не записано», а не «Принято»."""
    from sqlalchemy.exc import OperationalError
    _mod_env(monkeypatch)
    seen = []

    def fake_handle(payload, db):
        seen.append(payload.update_id)
        if payload.update_id == 21:
            raise OperationalError("SELECT", {}, Exception("база не отвечает"))
        return {"ok": True}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": True, "result": [{"update_id": 20, "message": {"text": "раз"}},
                                           {"update_id": 21, "callback_query": {"id": "x"}},
                                           {"update_id": 22, "message": {"text": "три"}}]}

    monkeypatch.setattr(console, "_handle_telegram_update", fake_handle)
    monkeypatch.setattr(main.httpx, "post", lambda *a, **kw: FakeResponse())
    monkeypatch.setitem(main._poll_state, "offset", None)
    monkeypatch.setattr(console.ops, "_db_state", lambda: "error: OperationalError")
    with pytest.raises(RuntimeError):
        main._poll_once("токен")
    assert seen == [20, 21] and main._poll_state["offset"] == 21, "нажатие 21 должно прийти снова"
    # База жива, ошибка — на самом обновлении: очередь не встает.
    seen.clear()
    monkeypatch.setattr(console.ops, "_db_state", lambda: "ok")
    assert main._poll_once("токен") == 3
    assert seen == [20, 21, 22] and main._poll_state["offset"] == 23


def test_accepted_is_answered_only_after_the_decision_is_written(client, monkeypatch):
    """Ревизия 17 ноября 2026: «Принято» на нажатие уходило до записи в базу — при сбое
    базы человек видел подтверждение, а решения не было. Запись не прошла — ответ «не
    записано, нажмите еще раз», отметка под сообщением не ставится."""
    from sqlalchemy.exc import OperationalError
    _mod_env(monkeypatch)
    calls = []
    monkeypatch.setattr(main.notification_service, "tg_api",
                        lambda method, **payload: calls.append((method, payload)) or {"ok": True})
    db = get_session()
    try:
        def broken_commit():
            raise OperationalError("INSERT", {}, Exception("база не отвечает"))
        monkeypatch.setattr(db, "commit", broken_commit)
        payload = console.TelegramWebhookIn(callback_query={
            "id": "cb-lost", "from": {"id": 222}, "data": "mod:glost1:ok",
            "message": {"message_id": 9, "chat": {"id": 222}, "text": "[карточка glost1]"}})
        assert console._handle_telegram_update(payload, db) == {"ok": True}
    finally:
        db.close()
    answers = [p for m, p in calls if m == "answerCallbackQuery"]
    assert len(answers) == 1 and "Не записано" in answers[0]["text"] and answers[0].get("show_alert"), calls
    assert not [m for m, _p in calls if m.startswith("editMessage")], "под сообщением стоит отметка о решении, которого нет"
    rows = client.get("/api/moderation/decisions", params={"token": "тайна"}).json()["decisions"]
    assert not [d for d in rows if d["deal_id"] == "glost1"]


def test_server_records_that_the_post_draft_did_not_go(client, monkeypatch, caplog):
    """Ревизия 17 ноября 2026 («почему скинули проект карточки, но не скинули проект
    поста?»): сервер показал карточку, проект поста в Telegram не ушел — и об этом не
    было ни строки в журнале, ни пометки; рутина догадывалась по отсутствию снимка.
    Теперь неудача пишется в журнал и в запись показа; дослал рутина — пометка снята."""
    import logging
    _mod_env(monkeypatch)
    card = {"id": "gnopost1", "title": "«Ромашка» купила «Лютик»", "status": "Закрыта",
            "date": date.today().isoformat(), "type": "M&A", "ind": "Ритейл", "buyer_name": "ООО «Ромашка»",
            "asset": "сеть «Лютик»", "src": [["Ъ", "https://www.kommersant.ru/doc/8"]], "from_ingest": True,
            "reviewed": "2026-11-17", "accepted": "2026-11-17", "second_read": "2026-11-17", "eco": {}, "law": {}}
    monkeypatch.setattr(core, "_read_json", lambda path, default: {"cards": [card]} if "pending" in path else default)
    monkeypatch.setattr(main.base_data, "promoted", lambda: {"deals": [], "companies": {}})
    sent = []

    def tg(method, **payload):
        sent.append(payload)
        return {"ok": True, "result": {"message_id": 1}} if len(sent) == 1 else None    # карточка ушла, пост — нет
    monkeypatch.setattr(main.notification_service, "tg_api", tg)
    with caplog.at_level(logging.ERROR):
        assert main.console_show_ready_cards() == {"shown": 1}
    assert len(sent) == 3, "карточка, пост с разметкой, пост без разметки"
    assert any("проект поста gnopost1" in r.getMessage() for r in caplog.records), "неудача поста не записана в журнал"
    rec = client.get("/api/moderation/shown", params={"token": "тайна"}).json()["cards"]["gnopost1"]
    assert rec.get("shown_at") and rec.get("post_failed") and not rec.get("post_preview"), rec
    # Рутина по пометке досылает пост сразу, не выжидая двух минут.
    sys.path.insert(0, "pipeline/ingest")
    import send_drafts
    assert send_drafts.post_missing(rec, card) is True
    assert send_drafts.post_missing({"shown_at": rec["shown_at"]}, card) is False, "без пометки — прежние две минуты"
    # Дослала и записала снимок — пометка снята.
    client.post("/api/moderation/shown", json={"token": "тайна", "cards": [{"id": "gnopost1", "post_preview": "<b>Пост</b>"}]})
    rec = client.get("/api/moderation/shown", params={"token": "тайна"}).json()["cards"]["gnopost1"]
    assert rec.get("post_preview") and "post_failed" not in rec, rec
    assert send_drafts.post_missing(rec, card) is False


def test_a_post_without_a_decision_is_counted_however_long_it_waits(monkeypatch):
    """Ревизия 17 ноября 2026 (g2ab91f78, на сайте с 4 ноября): посты без кнопки «Пост в
    канал» считались только у карточек, вышедших за последние семь дней, — через неделю
    карточка выпадала из сводки дня, отчета и кнопки, хотя решения о посте не было.
    Срока нет; не ждет кнопки то, что закрыто: пост вышел (в любом канале), стоит пустая
    отметка «без отправки», есть решение о посте."""
    from datetime import timedelta
    sys.path.insert(0, "pipeline")
    import ops_status
    today = date.today()
    deal = lambda i, **kw: dict({"id": i, "title": "А купил Б", "status": "Закрыта", "from_ingest": True,
                                 "date": (today - timedelta(days=20)).isoformat(),
                                 "added": (today - timedelta(days=13)).isoformat()}, **kw)
    base = {"deals": [deal("gwait-old"), deal("gwait-new", added=today.isoformat()),
                      deal("gseeded"), deal("grealty"), deal("gsent"), deal("gnopost", no_post=True),
                      deal("gheld", post_held=True), deal("gstale", date="2019-01-01")],
            "telegram_posts": {"gseeded": None, "gsent": 501}, "telegram_posts_realty": {"grealty": 77},
            "companies": {}}
    assert [d["id"] for d in ops_status.waiting_posts(base)] == ["gwait-old", "gwait-new"]
    monkeypatch.setattr(main.base_data, "promoted", lambda: base)
    assert [d["id"] for d in console._waiting_posts()] == ["gwait-old", "gwait-new"]


def test_regulatory_advisor_is_labelled_regulatory_in_the_team_block():
    """«Регуляторный консультант» в роли подписан в «Команде сделки» как регуляторный, а не
    юридический (владелец, 18 ноября 2026: ALUMNI Partners на карточке Ситибанка)."""
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert 'const kindWord = /^\\s*регуляторн/i.test(it.role) ? "регуляторный" : it.kind;' in html
    assert "${kindWord}${det?" in html


def test_assistant_dialogs_export_is_keyed_and_anonymous(client, monkeypatch):
    """21 ноября 2026: выгрузка диалогов для разбора ошибок ассистента — только
    по служебному ключу и без данных о людях (вместо пользователя — номер)."""
    _mod_env(monkeypatch)
    assert client.get("/api/ops/assistant_dialogs").status_code == 404
    out = client.get("/api/ops/assistant_dialogs", params={"token": "тайна"}).json()
    assert set(out) >= {"threads", "anonymous", "feedback"}
    blob = str(out)
    assert "@" not in blob.replace("@projectcompassru", "") or not out["threads"]
    for t in out["threads"]:
        assert set(t) == {"person", "context", "messages"} and isinstance(t["person"], int)
