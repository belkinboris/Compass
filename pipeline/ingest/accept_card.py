#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приемка карточки: последнее чтение целиком перед консолью и каналом.

ЗАЧЕМ. 11 сентября 2026 владелец открыл две свежие карточки подряд —
Positive Technologies/CyberOK и «Совко Капитал Партнерс»/Совкомбанк — и в
каждой нашел то, что видно с первого взгляда: предмет в косвенном падеже с
описанием вместо имени, некликабельные стороны, дословную фразу газеты под
«Юристом», «Зачем», которое не отвечает на «зачем», единственный источник
там, где статья сама ссылается на пресс-релиз. «Это уже не первый раз… нужно
подойти с архитектурной точки зрения, чтобы такого больше не было».

ПОЧЕМУ ЭТО ПОВТОРЯЛОСЬ. Каждый из дефектов уже был закрыт правилом — но
правило стоит на ОДНОМ пути (draft.py, review.py, link_parties) и проверяет
ОДНО поле по ФОРМЕ (дословность, регэксп). Карточка приходит несколькими
путями (ворота притока, кнопка «в работу», правки дочитывания), а вопросы
владельца — про СМЫСЛ («это имя компании?», «это ответ на зачем?», «это
условие сделки или пресс-релиз?»), на который регэксп не отвечает. Не было
шага, где кто-то читает ГОТОВУЮ карточку и пост целиком глазами читателя.
Владельцу приходилось быть этим читателем.

ЧТО ЭТО. Шаг приемки: одно чтение на карточку по чек-листу
(`CARD_ACCEPTANCE_BRIEF.md`) — читатель (саб-агент рутины) правит карточку
через уже существующие механизмы (профили и привязки здесь, факты с цитатой
через review.py, проза через proofread.py) и отвечает файлом; скрипт
проверяет ответ механически и ставит штамп `accepted`. БЕЗ ШТАМПА карточка
не показывается в консоли (send_drafts), не выходит по молчанию (approve) и
не уходит постом в канал (send_telegram) — три места, куда карточка попадает
любым путем. Забыть шаг нельзя: он не совет в промпте, а замок на выходе.

ГРАНИЦА. Скрипт не судит о смысле — это делает читатель. Скрипт делает две
вещи: (1) собирает досье с механическими НАХОДКАМИ (`findings`), чтобы
читатель знал, куда смотреть, и (2) не дает ответу читателя внести
выдумку: новое имя в заголовке, профиль-описание, профиль-близнец,
описание с пресс-атрибуцией. Штамп ставится только когда находок не
осталось (кроме названных в `no_profile` с причиной).

Запуск:
    python3 pipeline/ingest/accept_card.py --queue            # досье по всем без штампа
    python3 pipeline/ingest/accept_card.py --queue <id>       # досье по одной
    python3 pipeline/ingest/accept_card.py --check  answers.json
    python3 pipeline/ingest/accept_card.py --apply  answers.json [--write]
    python3 pipeline/ingest/accept_card.py --self-check
"""
import json
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, os.path.join(ROOT, 'pipeline', 'publish'), os.path.join(ROOT, 'pipeline'), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import disclosure                  # noqa: E402
import card_twin                   # noqa: E402
import casing                      # noqa: E402
import link_parties                # noqa: E402
import review                      # noqa: E402
import format_post                 # noqa: E402
import check_post                  # noqa: E402
import proofread                   # noqa: E402
import readiness                   # noqa: E402
import title_style                 # noqa: E402
from fns_registry import inn_is_valid  # noqa: E402
import source_names                # noqa: E402
import normalize_sum               # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
RAW_DIR = os.path.join(ROOT, 'data', 'inbox', 'raw')
HOLD_DIR = os.path.join(ROOT, 'data', 'inbox', 'hold')
TRIAGE_DIR = os.path.join(ROOT, 'data', 'inbox', 'triage')
REGISTRY_PATH = os.path.join(ROOT, 'pipeline', 'fns_registry.py')
# Сколько дней назад приток мог найти публикацию об этой же сделке: карточка
# принимается в день-два после появления, дальше ее читают дельта-уровни.
COVERAGE_DAYS = 14

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from pipeline import fns_registry          # noqa: E402
from pipeline import placeholders           # noqa: E402

STAMP = 'accepted'
CHECKLIST = ('sources', 'parties', 'asset', 'title', 'why', 'fields', 'wording', 'post', 'status')
ROLES = {'target': ('asset', 'target'), 'buyer': ('buyer_name', 'buyer'), 'seller': ('seller', 'seller_id')}
PROSE_FIELDS = proofread.PROOFREAD_FIELDS
# Заглушки — один канон на весь код: pipeline/placeholders.py (H5, 31 октября 2026).
PLACEHOLDER = placeholders.PLACEHOLDER

# Аудит 12 сентября 2026 (audit_prompt_fable): опровержение или неснятая
# гипотеза о МЕХАНИКЕ сделки, дожившая до закрытия/срыва. Шире узкого
# `denial_re`/`speculative_re` из test_data.py (тот регэксп — для уже
# записанных карточек с именным списком исключений; здесь исключений нет,
# потому что это НОВЫЕ карточки — находка обязана быть починена, а не
# унаследована). Проверяется на себе в `_self_check()`.
STALE_STATEMENT_RE = re.compile(
    r'не соответствует действительности|опроверг|опровержени'
    r'|возможно,?\s*будет\s+провед|может быть проведена?\s+через|будет\s+проведена?\s+через'
    r'|планир(?:ует|уется|ует[а-яё]*)\s+(?:провести|заключить|закрыть|осуществить)'
    r'|рассматрива(?:ет|ют)\s+возможность\s+(?:провед|заключ|закрыти|осуществ)'
    r'|ожида(?:ется|ем)\s+закрыти'
    r'|в случае одобрени'
    # Намерение в НАСТОЯЩЕМ/БУДУЩЕМ времени о самой сделке, дожившее до «Закрыта»
    # (ВТБ/«Деметра», 1 ноября 2026: «продать долю планируют в этом году»,
    # «посредством которой будет продаваться доля»). Только настоящее время:
    # «собиралась купить, но вышла» — прошлая история, ей место в контексте.
    r'|планир(?:ует|уют|уется|уются)\s+(?:\w+\s+){0,2}(?:продать|купить|приобрести|выкупить)'
    r'|продать\s+(?:\S+\s+){0,3}планиру(?:ют|ется)'
    r'|(?:намерен\w*|собира(?:ется|ются))\s+(?:\w+\s+){0,2}(?:продать|купить|приобрести|выкупить)'
    r'|будет\s+продава\w+|будут\s+продава\w+|ожидаемая\s+(?:дополнительная\s+)?эмисси'
    # Сама сделка в настоящем времени при «Закрыта» (X5/ВКТ, 2 ноября 2026:
    # «X5 Group приобретает 100% долей…» в цели сделки закрытой покупки).
    r'|(?:приобрета|покупа|выкупа|прода)(?:ет|ют)\s+(?:\S+\s+){0,2}\d+(?:[,.]\d+)?\s*%', re.I)
# Допэмиссия (деньги в саму компанию) описана как ЭТАП ПРОДАЖИ доли: в карточке
# типа M&A это перепутанные сделки — ВТБ/«Деметра», фраза «один из ее этапов —
# допэмиссия холдинга» стояла три месяца. В карточке типа «Инвестиция» допэмиссия
# и есть сделка, там слово законно.
CASH_IN_STAGE_RE = re.compile(
    r'этап\w*\W+(?:\w+\W+){0,5}(?:допэмисси\w*|дополнительн\w+\s+эмисси\w*|закрыт\w+\s+подписк\w*)'
    r'|(?:допэмисси\w*|дополнительн\w+\s+эмисси\w*)\W+(?:\w+\W+){0,5}этап\w*', re.I)
CASH_IN_STAGE_TYPES = ('M&A',)
SHARE_FORM_RE = re.compile(
    # «До 100% акций МКПАО «Циан»» — доля добровольного предложения: оферта на
    # покупку ДО N% акций, итог зависит от того, сколько акционеров ее примут
    # (g637fe00a, 6 ноября 2026: «100% акций» выдавало верхнюю границу за итог).
    r'\s*(?:(?:до\s+)?(?:\d+(?:[.,]\d+)?\s*%(?:\s*(?:плюс|\+)\s*(?:1|одна)\s*акци\w*)?|контрольн\w+|контролирующ\w+|блокирующ\w+|миноритарн\w+)'
    r'\s+(?:доли|долей|акций|пакет\w*\s+акций)'
    # размер доли источники не называют — «Доля в ООО «X»» / «Акции АО «X»» (12 ноября 2026, ВТС)
    r'|доля|акции|пакет\s+акций)\s+(?:в\s+)?(?:ООО|АО|ПАО|НАО|ЗАО|ОАО|САО|МКПАО|МКАО)(?:\s+[А-ЯA-Z]{2,5})?\s+«', re.I)
# «ООО МКК «X»», «АО НПФ «X»»: вид организации перед кавычками (m204, 13 ноября 2026); САО — m046.
LEGAL_NAME_HEAD = re.compile(r'(?:ООО|АО|ПАО|НАО|ЗАО|ОАО|МКПАО|МКАО)\s+«')
# «ООО «ВТС» — поставщик медицинского оборудования…»: имя и следом описание через тире.
ASSET_NAME_THEN_DESCRIPTION = re.compile(r'»\s+[—–]\s+[а-яё]')
# Разговорные слова — общие с проверкой любой записи (pipeline/text_rules.py, 27 ноября 2026).
from text_rules import PLAIN_WORDS_RE, plain_words  # noqa: E402
PROSE_CHECK_FIELDS = ('eco.share', 'eco.val', 'eco.target_fin', 'eco.fin', 'eco.fin_context', 'eco.rationale',
                      'eco.context', 'law.struct', 'law.terms', 'law.appr', 'extra')
LITIGATION_LAWYER_RE = re.compile(
    r'адвокат\w*\s+(?:\S+\s+){0,2}(?:ответчик|обвиняем|подсудим|осужденн|истц|бывш\w+\s+владел)|защитник\w*\b|сторон\w+\s+(?:ответчик|обвинени|защит)', re.I)
# ТОЛЬКО law.struct/law.terms: `eco.context` — ЕДИНСТВЕННОЕ документированное
# место для «кто опроверг» и «чем кончилось потом» (см. семантику поля в
# CARD_ACCEPTANCE_BRIEF.md/READER_BRIEF) — сканировать его на слово
# «опроверг» значило бы находить факт ровно там, где ему положено быть.
# Проверено на живой базе 12 сентября 2026: с этим набором полей находки —
# ровно два уже известных, сознательно оставленных исключения
# (`DENIAL_ALLOWED_IN_LAW` в test_data.py), новых ложных срабатываний нет.
STALE_STATEMENT_FIELDS = ('law.struct', 'law.terms', 'eco.rationale')
# «Активы <иностранца>»/«(российский бизнес X)»/«(бренд X в России)» —
# документированное соглашение для проданного российского бизнеса
# иностранной компании (см. «Knauf (российский бизнес)», «российские активы
# Rockwool», «Viola (бренд Valio в России)» в брифе читателя), а не
# PARTY_IN_ASSET_NAME: имя стороны стоит там по замыслу.
PARTY_IN_ASSET_NAME_EXEMPT = re.compile(
    r'\(российск\w+\s+бизнес|российск\w+\s+актив|\(бренд\s+\S+\s+в\s+росси', re.I)

# Аудит 13 сентября 2026 (2420 находок, 62 партии): пять узких проверок,
# каждая измерена на живой базе перед принятием (см. коммит с отчетом
# `pipeline/audit_field_placement/2026-09-13-report.md`) — ни одна не дает
# ложных срабатываний на текущих 1382 карточках.
#
# Служебная вики-разметка источника (TAdviser): «Компания:», «Персона:»,
# заголовок «История 20XX: …» — те же три маркера, что нашлись в трех
# карточках живой базы (gc5951fac, gac1a0c11, gb0f1f736), узнаваемы дословно.
TADVISER_MARKUP_RE = re.compile(r'(?:^|\n)\s*(?:Компания|Персона)\s*:\s|История\s+20\d\d\s*:\s', re.I)
# Обрыв текста многоточием на середине предложения — НЕ регрессия (проверено
# 13 сентября: `truncate_note()` в draft.py — единственное место записи
# `events[].note` во всем пайплайне, и работает верно: режет по границе слова
# и честно ставит «…», а не молча посередине слова). Девять найденных живых
# случаев старше самого гейта приемки или старше этой проверки — чего не
# хватало, так это узла, который ловит НЕЗАКРЫТЫЙ обрыв ПЕРЕД публикацией, а
# не переписывает код, который его производит. Узкий признак (текст
# оканчивается на «…»/«...») — обрыв в НАЧАЛЕ поля этим не ловится, это
# отдельный, более редкий класс (см. TRUNCATED в отчете).
TRAILING_CUTOFF_RE = re.compile(r'(?:…|\.\.\.)\s*$')
# Две точки подряд посреди текста — опечатка источника, перенесенная
# дословно («в I квартале 2027 г.. то есть», Яндекс/VK, 8 октября 2026);
# многоточие (три точки) — не она.
DOUBLE_PERIOD_RE = re.compile(r'[^.\s]\.\.(?!\.)')
# Голая фамилия человека в заголовке («у Боброва и Бикова») — газетный тон;
# владелец 9 октября 2026: человек называется по имени и фамилии. Ловим
# предлог/союз + слово с окончанием фамилии в косвенном падеже без имени перед ним.
BARE_SURNAME_RE = re.compile(
    r'(?:^|[\s(])(?:у|от|для|по|с|со|и|вместо|к|о|об)\s+'
    r'(?![А-ЯЁ][а-яё]+\s+[А-ЯЁ])([А-ЯЁ][а-яё]+(?:ова|ева|ёва|ина|ына))(?=[\s,.»)]|$)')
FIRST_NAME_ENDINGS = re.compile(r'(?:ея|ия|ья|ра|ла|ана|ина|ая|ма|ка|ла|ема|ема)$')
# «Такой симбиоз в итоге приведет…» (Яндекс/VK, 8 октября 2026): фраза
# опирается на предыдущий абзац источника, которого у читателя нет.
WHY_DANGLING_RE = re.compile(r'^(так(ой|ая|ое|ие)|эт(о|от|а|и)|он[аи]?|подобн[а-яё]+)\b', re.I)
# ДОСЛОВНОСТЬ (правило 1 docs/sources_legal.md, с 3 октября 2026): до 8
# октября 2026 проверка жила только в очереди рутины качества, и карточка
# Яндекс/VK прошла приемку с 79 словами CNews подряд. С 31 октября 2026 мера
# одна на всех — `pipeline/verbatim_check.py` (`verbatim_findings` ниже).
# «Форма расчетов» с рассказом о бизнесе (чем занимается, продукты, клиенты,
# выручка) и без единого слова об оплате — поле перепутано: у Яндекс/VK там
# лежало описание VK Tech. Родня `FIN_IS_REPORTING`, но ловит не только
# отчетность, начинающуюся с «Выручка».
FIN_IS_BUSINESS = re.compile(r'(занимается|разработк|выручк|клиент|конкурент|продукт|сервис)', re.I)
# Одна и та же фраза дословно в двух прозаических полях — расширение уже
# существовавшей проверки `why_dup` (только rationale/extra) на соседние
# пары, которые аудит нашел дублирующими друг друга (`c59e65efb`,
# `c71e19cc1`). Порог — точное совпадение после `review.flat()`, без
# нечеткого сравнения: как и у `sum_fields_differ`, риска ложных
# срабатываний нет, потому что совпадение либо есть побайтово, либо нет.
DUPLICATE_PAIRS = (
    ('eco.rationale', 'extra'),          # исторический код 'why_dup', не переименован
    ('eco.rationale', 'eco.context'),
    ('eco.context', 'extra'),
    ('eco.share', 'extra'),
    ('eco.rationale', 'eco.share'),
)


INVESTED_COLLOQUIAL = re.compile(r'\bвложил(?:ся|ась|ось|ись|а|и)?\b', re.I)


INN_NOT_IN_ARTICLE = re.compile(r'(?:в\s+)?(?:источник\w*|стать\w*|публикаци\w*)[^.;]{0,40}?не\s+(?:назван|указан|приведен|раскрыт)'
                                r'|не\s+(?:назван|указан)\w*\s+в\s+(?:источник|стать|публикаци)', re.I)
INN_SEARCHED = re.compile(r'егрюл|rusprofile|list-org|listorg|saby|checko|datanewton|api-?фнс|api-?fns|fns_owners|реестр\w*|иностран|физлиц|лот\b', re.I)


def has(v, field=None):
    return placeholders.has(v, field)


def _party_name_inside(needle, haystack):
    """Заметная часть имени `needle` встречается внутри `haystack` — признак
    PARTY_IN_ASSET_NAME (см. Dogma/ПИК: продавец «ГК ПИК» внутри имени
    профиля предмета «2 участка ГК ПИК в Москве (6 га)»). Правовая форма
    (ООО/ЗАО/ПАО/АО/МКАО/НКО) снимается — профили чаще носят бренд без нее;
    короткие обрубки (<4 знаков) не проверяются, чтобы не поймать «ВТБ» на
    любом упоминании банка где угодно в тексте."""
    n = re.sub(r'^(ооо|зао|пао|мкао|нко|ао)\s+', '', str(needle or '').strip().strip('«»"').strip(), flags=re.I)
    n = n.strip('«»" ').lower()
    if len(n) < 4:
        return False
    return n in str(haystack or '').lower()


# ---------------------------------------------------------------------------
# Загрузка: карточка может лежать в базе или в очереди предпросмотра

def load():
    base = json.load(open(DATA, encoding='utf-8'))
    pending = json.load(open(PENDING, encoding='utf-8')) if os.path.exists(PENDING) else {'cards': []}
    return base, pending


def save(base, pending):
    for path, obj in ((DATA, base), (PENDING, pending)):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write('\n')


def find_card(cid, base, pending):
    for c in pending.get('cards', []):
        if c['id'] == cid:
            return c, 'pending'
    for c in base['deals']:
        if c['id'] == cid:
            return c, 'base'
    return None, None


def queue(base, pending):
    """Что ждет приемки: вся очередь предпросмотра без штампа и карточки базы,
    которым еще предстоит ПЕРВЫЙ пост (свежие, без записи в telegram_posts) —
    ровно те, кого гейты ниже по течению не пропустят. Состояние — одно
    место, readiness.state: придержанную и не пропущенную приемкой
    (`hold_reason`) очередь не берет — они ждут человека."""
    comps = base.get('companies') or {}
    out = [c for c in pending.get('cards', [])
           if readiness.state(c, comps) in ('unaccepted', 'unreviewed', 'stale')]
    posts = base.get('telegram_posts') or {}
    for c in base['deals']:
        if c['id'] in posts or c.get('no_post') or c.get('post_override'):
            continue
        if readiness.state(c, comps) in ('unaccepted', 'unreviewed', 'stale') and format_post.is_fresh(c):
            out.append(c)
    # Важное — первым (владелец, 6 ноября 2026: указ о JTI и оферта по «Циану» ждали в
    # общей очереди). Порядок внутри групп прежний; признак — pipeline/ingest/priority.py.
    import priority
    out.sort(key=lambda c: priority.reason(c.get('title'), c.get('sum'), base) is None)
    return out


# ---------------------------------------------------------------------------
# Механические находки — куда смотреть читателю (и что не даст поставить штамп)

def _text(card, field):
    return proofread.get_field(card, field) if '.' in field else card.get(field)


def _scannable_texts(card):
    """(поле, текст) по прозаическим полям и по заметкам этапов — общее место
    для проверок, которым все равно, где именно лежит текст (обрыв на
    многоточии, чужая вики-разметка источника: оба класса находились в
    аудите и в `events[].note`, и в обычных прозаических полях)."""
    for f in PROSE_FIELDS:
        v = _text(card, f)
        if has(v):
            yield f, str(v)
    for i, e in enumerate(card.get('events') or []):
        v = e.get('note') if isinstance(e, dict) else None
        if has(v):
            yield 'events[%d].note' % i, str(v)


def _title_words(text):
    # В заголовке первое слово — тоже имя (титул начинается со стороны:
    # «Иванов купил…»), поэтому начало предложения НЕ пропускается. Обычное
    # первое слово («Пакет», «Правительство») найдется в карточке по
    # `name_match` без учета регистра и отказ не вызовет.
    return proofread.capitalised_words(text or '', skip_sentence_start=False)


def coverage(card, days=COVERAGE_DAYS):
    """Публикации об ЭТОЙ сделке, которые приток нашел и никто не прочитал.

    11 сентября 2026 CNews о Positive Technologies/CyberOK лежал в
    `data/inbox/hold/2026-09-11-enrich.json` с вердиктом «слабое совпадение:
    общие слова заголовка: 3» — `enrich.py` по слабому совпадению правильно
    ничего не пишет, но файл, куда он откладывает такие находки, не читал ни
    один шаг: ни дочитывание, ни приемка, ни консоль. Конкурент тем временем
    процитировал CNews. Здесь тот же файл (и разбор дня, если он на диске)
    читается для карточки, которую принимают: каждая найденная публикация —
    или источник карточки после чтения (`src_add`), или отведена с причиной
    (`no_source`), но не потеряна молча."""
    have = {str(s[1]) for s in card.get('src') or [] if len(s) > 1}
    want = 'enrich:%s' % card.get('id')
    since = (date.today() - timedelta(days=days)).isoformat()
    out, seen = [], set()
    for folder, only_enrich in ((HOLD_DIR, True), (TRIAGE_DIR, False)):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.json') or name[:10] < since:
                continue
            if only_enrich and not name.endswith('-enrich.json'):
                continue
            try:
                doc = json.load(open(os.path.join(folder, name), encoding='utf-8'))
            except ValueError:
                continue
            for it in (doc.get('items') if isinstance(doc, dict) else None) or []:
                if str(it.get('verdict') or '') != want:
                    continue
                url = str(it.get('news') or it.get('url') or '')
                if not url.startswith('http') or url in have or url in seen:
                    continue
                seen.add(url)
                out.append({'url': url, 'title': it.get('title'), 'why': it.get('why'), 'day': name[:10]})
    return out


def registry_ids(registry=None):
    """Профили, о юрлице которых реестр ИНН уже что-то знает — подтвержденный
    ИНН или честное решение «иностранец / физлицо / лот / банк»."""
    return {r.get('company_id') for r in (fns_registry.REGISTRY if registry is None else registry)}


_RESOLVED = {}


SINGLE_LEGAL = re.compile(
    r'^\s*(?:ООО|ОАО|ПАО|ЗАО|НАО|АО|МКПАО|МКАО|МКООО|АНО|ГУП|ФГУП|МУП|НПАО)\s*«.+»\s*$', re.I)
# Закрывающая елочка, за которой идет запятая или «и», — это перечисление,
# а не одно имя: «АО «Норд-Вест СВ», «Инструмент-СВ»…». Внутри ОДНОГО имени
# кавычки бывают вложенными («ООО «Кинокомпания «Парадиз продакшнз»»»),
# поэтому берем жадно до последней елочки и отсекаем списки отдельно.
LEGAL_LIST = re.compile(r'»\s*(?:,|и\s)')


def single_legal_entity(text):
    """Имя, если текст роли называет РОВНО ОДНО юрлицо и больше ничего.

    Зачем отдельное правило, а не просто «встретилось ООО». Владелец
    23 сентября 2026: «мы же на этапе черновика уже можем найти профиль и
    посмотреть отчетность». Может — но только когда названо одно юрлицо.
    Замер по базе в тот же день: из 29 отложенных профилей юрлицо названо у
    четырех, и у двух из них откладывать ПРАВИЛЬНО — «АО «Норд-Вест СВ»,
    «Инструмент-СВ», «Машиностроение СВ»…» (лот из пяти) и «ООО «Некстеп»,
    Теймур Штернлиб и Дмитрий Васильев» (юрлицо вместе с физлицами). Для них
    профиль одной кнопкой не заводится. А «ООО «Розница К-1»» — заводится, и
    вместе с ним приходят ИНН из ЕГРЮЛ и отчетность из ГИР БО.
    """
    t = ' '.join(str(text or '').split())
    if LEGAL_LIST.search(t):
        return None
    return t if SINGLE_LEGAL.match(t) else None


# Бренд компании без правовой формы: «Газпром добыча Уренгой», Группа «Норебо»,
# ГК «Самолет», Shell, Prosus N.V. Это тоже ОДНА компания, и профиль ей
# заводится так же, как юрлицу: владелец 23 октября 2026 — «каждый раз когда
# ты карту делаешь, надо идентифицировать компании». До этого читатель
# откладывал такие роли причиной «отдельный профиль не заводится» или
# «конкретное юрлицо группы не названо», и проверка пропускала: она знала
# только имя с ООО/АО. Группа без названной дочки — профиль группы на
# головной компании (docs/company_data.md), а не повод оставить текст.
SINGLE_BRAND = re.compile(
    r'^(?:(?:[Гг]руппа(?:\s+компаний)?|ГК|[Хх]олдинг|[Кк]омпания|[Кк]онцерн|[Кк]орпорация)\s+)?'
    r'«[^«»]+(?:«[^«»]*»[^«»]*)?»$'
    r'|^[A-Z][A-Za-z0-9&.\'’-]*(?:\s+[A-Za-z0-9&.\'’-]+){0,3}$')


def single_brand(text):
    """Имя, если текст роли — один бренд компании (в кавычках или латиницей)."""
    t = ' '.join(str(text or '').split())
    return t if t and SINGLE_BRAND.match(t) else None


def resolve_inn(legal_name):
    """(ИНН, официальное имя) по бесплатному поиску ЕГРЮЛ — единственное
    действующее юрлицо с точным именем, иначе None. Латинский бренд ЕГРЮЛ не
    знает («CyberOK» → пусто), поэтому читатель называет юрлицо кириллицей —
    с сайта компании, из статьи или из раскрытия."""
    key = str(legal_name or '').strip()
    if not key:
        return None
    if key not in _RESOLVED:
        from pipeline import fns_unresolved_queue
        _RESOLVED[key] = fns_unresolved_queue.attempt_public_egrul_match(key)
    return _RESOLVED[key]


def add_registry_row(cid, name, inn, legal_name, card_id, registry=None, path=None, day=None,
                      from_egrul_match=False):
    """Дописывает подтвержденный ИНН в `pipeline/fns_registry.py` — тем же
    блоком в конце REGISTRY, что и очередь «нужен ИНН». Реестр — код, который
    импортирует сайт: строка доедет до боевого процесса со следующей сборкой
    `release`, а пост канала (send_telegram.build_fin) увидит ее сразу.

    `from_egrul_match` — ИНН нашелся сам, точным совпадением имени в ЕГРЮЛ
    (`resolve_inn(legal_name)`); иначе ИНН назвал читатель прямо в ответе
    (`inn`) — обоснование в `accepted_notes` карточки, не в ЕГРЮЛ-поиске, и
    запись реестра должна говорить это честно, а не всегда одно и то же
    (6 ноября 2026, нашло второе чтение: запись на «Островную» заявляла
    ЕГРЮЛ-совпадение, хотя ИНН был выведен через управляющего, названного в
    двух отраслевых источниках, а не через поиск по имени)."""
    registry = fns_registry.REGISTRY if registry is None else registry
    path = path or REGISTRY_PATH
    day = day or date.today().isoformat()
    if from_egrul_match:
        reason = ('Приемка карточки %s (%s): юрлицо %s названо читателем, ИНН подтвержден точным '
                  'совпадением имени в ЕГРЮЛ (единственное действующее юрлицо).'
                  % (card_id, day, (legal_name or name).replace('"', "'")))
    else:
        reason = ('Приемка карточки %s (%s): юрлицо %s и его ИНН названы читателем прямо в ответе '
                  '(обоснование — в accepted_notes карточки, не автопоиск по ЕГРЮЛ).'
                  % (card_id, day, (legal_name or name).replace('"', "'")))
    row = {'company_id': cid, 'decision': 'confirmed', 'inn': str(inn), 'reason': reason, 'date': day}
    src = open(path, encoding='utf-8').read()
    marker = "\n\ndef by_company_id() -> dict[str, dict]:"
    assert marker in src, 'не нашли конец REGISTRY в fns_registry.py — формат файла изменился'
    if '"company_id": %r,' % cid in src or '"company_id": "%s",' % cid in src:
        # Повторный прогон того же ответа (приемка не поставила штамп с
        # первого раза) не должен дописать ту же строку второй раз.
        registry.append(row)
        return row
    block = '\n'.join([
        '', '',
        '# Приемка карточки %s — %s (pipeline/ingest/accept_card.py).' % (card_id, day),
        'REGISTRY += [',
        '    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, str(inn)),
        '     "reason": %r,' % reason,
        '     "date": %r},' % day,
        ']',
    ])
    open(path, 'w', encoding='utf-8').write(src.replace(marker, block + marker, 1))
    registry.append(row)
    return row


def fns_client_or_none():
    """Живой клиент ФНС или None — без ключа приемка обходится без финансов,
    а не падает (тот же прием, что у send_telegram)."""
    try:
        from fns_client import ApiFnsClient
        return ApiFnsClient()
    except Exception:                                                     # noqa: BLE001
        return None


def employees_from_egr(egr):
    """(год, средняя численность) из открытых данных ЕГРЮЛ; None, если нет."""
    try:
        # Ответ метода `egr` завернут так же, как у `changes`: {"items": [{"ЮЛ": {...}}]}.
        if isinstance(egr, dict) and egr.get('items'):
            egr = (egr['items'][0] or {}).get('ЮЛ') or egr['items'][0]
        block = egr.get('ОткрСведения') or {}
        if isinstance(block, list):
            block = block[-1] if block else {}
        n = int(str(block.get('КолРаб') or '').strip())
        when = str(block.get('Дата') or '')
        year = int(when[:4]) - (1 if when[5:10] == '01-01' else 0)
        return (year, n) if n > 0 else None
    except (ValueError, TypeError, AttributeError):
        return None


def fin_prose(rows, legal_name=None, employees=None):
    """«Финансы покупаемой компании» из ГИР БО человеческим языком.

    Владелец 11 сентября 2026: конкурент показал выручку, убыток и
    численность АО «Сайбер ОК» за 2025 год, у нас в этом поле стояло
    описание технологий. Цифры берутся из той же отчетности, что и блок на
    странице компании, — но карточка сделки обязана нести их сама: пост и
    PDF читают поле, а не сайт. Атрибуция «по данным ГИР БО/ЕГРЮЛ» — не
    пресс-язык, а квалификация числа (правило вычитки)."""
    rows = sorted([r for r in rows or []
                   if r.get('revenue_rub') is not None or r.get('net_profit_rub') is not None],
                  key=lambda r: r['year'])
    if not rows:
        return None
    latest = rows[-1]
    prior = next((r for r in rows[:-1] if r['year'] == latest['year'] - 1), None)
    who = legal_name or 'компании'
    parts = []
    if latest.get('revenue_rub') is not None:
        s = 'выручка %s за %d год — %s' % (who, latest['year'], format_post._fmt_rub(latest['revenue_rub']))
        if prior and prior.get('revenue_rub') is not None:
            s += ' (за %d год — %s)' % (prior['year'], format_post._fmt_rub(prior['revenue_rub']))
        parts.append(s)
    if latest.get('net_profit_rub') is not None:
        v = float(latest['net_profit_rub'])
        # Без выручки год больше нигде не назван — «чистая прибыль — 85,6 млрд ₽» читалась
        # без года (второе чтение, 11 ноября 2026, АО «О23»).
        s = '%s%s — %s' % ('чистая прибыль' if v >= 0 else 'чистый убыток',
                           '' if parts else ' за %d год' % latest['year'], format_post._fmt_rub(abs(v)))
        if prior and prior.get('net_profit_rub') is not None:
            pv = float(prior['net_profit_rub'])
            s += ' (за %d год — %s %s)' % (prior['year'], 'прибыль' if pv >= 0 else 'убыток',
                                           format_post._fmt_rub(abs(pv)))
        parts.append(s)
    text = 'По данным ГИР БО, ' + ', '.join(parts) + '.'
    if employees:
        from pipeline.textutil import plural   # «153 человека», а не «153 человек»
        text += ' Средняя численность работников за %d год — %d %s (ЕГРЮЛ).' % (
            employees[0], employees[1], plural(employees[1], 'человек', 'человека', 'человек'))
    return text



REFUSAL_REASON = re.compile(r'не\s+стал[аио]?\b|не\s+заводил[аио]?|ради\s+одной\s+сделки|нет\s+смысла|не\s+нужен', re.I)


def existing_profiles_named(text, comps, skip=()):
    """Профили базы, чье имя целиком стоит в тексте стороны или заголовке (имя от
    трех букв, без кавычек и организационной формы; латиница — с учетом регистра,
    чтобы «KDL» не ловился внутри слов). Нужны, чтобы «профиля нет» не писали,
    когда он есть («Медскан Лаб», KDL — 20 ноября 2026)."""
    out = []
    t = str(text or '')
    for cid, c in comps.items():
        if cid in skip or c.get('lot'):
            continue
        name = re.sub(r'^(?:ООО|АО|ПАО|ЗАО|ОАО|ГК|АНО)\s+', '', str(c.get('name') or '')).strip('«»" ')
        if len(re.sub(r'\W', '', name)) < 3:
            continue
        # Имя-слово с заглавной («Управление», «Апрель») ловит обычную речь —
        # берем только имена-бренды: латиница, цифры или несколько слов.
        if not (re.search(r'[A-Za-z0-9]', name) or ' ' in name):
            continue
        if re.search(r'(?<![\w])' + re.escape(name) + r'(?![\w])', t):
            out.append(cid)
    return out

def target_financials(card, comps, inn, legal_name, fns):
    """Пишет `eco.target_fin` из ГИР БО, если там еще нет ни одного числа.
    Описание, которое стояло вместо показателей, не выбрасывается — уезжает в
    `extra`, если его там еще нет. Возвращает строку отчета или None."""
    if fns is None or not inn:
        return None
    try:
        from fns_client import normalize_bo
        rows = normalize_bo(fns.bo(inn), inn)
    except Exception as e:                                                # noqa: BLE001
        return 'ФНС не ответила по %s: %s' % (inn, e)
    employees = None
    try:
        employees = employees_from_egr(fns.egr(inn))
    except Exception:                                                     # noqa: BLE001
        pass
    prose = fin_prose(rows, legal_name=legal_name, employees=employees)
    if not prose:
        return 'ГИР БО по %s пуста — финансов нет' % inn
    eco = card.setdefault('eco', {})
    old = eco.get('target_fin')
    if has(old) and re.search(r'\d', str(old)):
        return None
    if has(old):
        extra = str(card.get('extra') or '')
        if review.flat(old) not in review.flat(extra):
            card['extra'] = (extra.rstrip() + '\n\n' + old).strip() if has(extra) else old
    # Прежнее значение могла поставить таблица FIXES (у PT/CyberOK так и
    # было: описание технологий пришло записью дочитывания). После замены
    # запись перестанет совпадать с полем посимвольно, и
    # `test_review_table_is_applied_and_not_pending` назовет ее непримененной
    # — хотя факт не потерян, он уехал в `extra`. Тот же ответ, что у вычитки:
    # отпечаток примененной записи ложится в `proofread_absorbed`, и
    # `review.already_applied` узнает ее по нему. Только УЖЕ примененные
    # записи: непримененную отпечаток спрятал бы навсегда.
    _absorb_applied_fixes(card, 'eco.target_fin')
    eco['target_fin'] = prose
    return 'eco.target_fin из ГИР БО: %s' % prose


def _absorb_applied_fixes(card, field):
    """Запомнить отпечатки записей FIXES по полю, которые применены к карточке
    СЕЙЧАС, — перед тем как поле перепишется. Возвращает число записей."""
    n = 0
    for f in review.FIXES:
        if f['id'] != card['id'] or f['field'] != field:
            continue
        if not review.already_applied(f, card):
            continue
        absorbed = card.setdefault('proofread_absorbed', {}).setdefault(field, [])
        fp = review.fix_fingerprint(f['new'])
        if fp not in absorbed:
            absorbed.append(fp)
            n += 1
    return n


FIN_IS_PAYMENT = re.compile(
    r'(денежн|деньгами|наличн|рассрочк|взаимозач|аккредитив|эскроу|заемн|заемн|'
    r'оплат|расч[ёе]т|транш|рублями|обмен|финансир|кредит|долг|выплат|'
    r'структура цены|погашен|вкладов|инвестиру)', re.I)
FIN_IS_REPORTING = re.compile(
    r'^(По данным (СПАРК|отч[ёе]тности|ЕГРЮЛ|РСБУ|МСФО)|Выручка|Чистая прибыль|'
    r'Совокупная выручка|В \d{4} году выручка|Оборот)', re.I)


_SOURCE_INDEX = None   # адрес -> подготовленный текст, один раз на процесс


def _sources(card=None):
    """Тексты источников САМОЙ карточки (по адресам из `src`), подготовленные
    политикой дословности. До 2 ноября 2026 здесь были все тексты на диске
    (56 тыс.), и каждая карточка сверялась со всеми: минута на карточку,
    проверка всей базы — больше суток. Списать фразу можно только из статьи,
    которую читали, — то есть из источника карточки."""
    global _SOURCE_INDEX
    from pipeline import verbatim_check
    if _SOURCE_INDEX is None:
        raw = {}
        for r in source_records():
            text = re.sub(r'\s+', ' ', ' '.join((r['title'], r['summary']))).strip()
            if text and len(text) > len(raw.get(r['url'], '')):
                raw[r['url']] = text
        _SOURCE_INDEX = {'raw': raw, 'prepared': {}}
    urls = [str(s[1]) for s in (card or {}).get('src') or [] if isinstance(s, (list, tuple)) and len(s) > 1]
    out = []
    for u in urls:
        if u not in _SOURCE_INDEX['raw']:
            continue
        if u not in _SOURCE_INDEX['prepared']:
            _SOURCE_INDEX['prepared'][u] = verbatim_check.prepare([_SOURCE_INDEX['raw'][u]])
        out.extend(_SOURCE_INDEX['prepared'][u])
    return out


def verbatim_findings(card, texts=None):
    """Находки политики дословности (`pipeline/verbatim_check.py`, решение
    владельца 31 октября 2026) по прозе карточки против текстов источников:
    `texts` — строки или `verbatim_check.prepare(...)`; по умолчанию — тексты
    источников самой карточки, что лежат на диске. До 31 октября здесь жили свои меры: 12 любых слов подряд
    (`verbatim_runs`), скелет предложения (`near_copy_sentences`) и
    `proofread.long_quotes` — любая цитата длиннее 6 слов, даже с автором."""
    from pipeline import verbatim_check
    sources = _sources(card) if texts is None else verbatim_check.prepare(texts)
    return verbatim_check.check_card(card, sources)


def verbatim_runs(card, texts=None):
    """[(поле, слов, кусок)] — цепочки обычных слов как в источнике (политика:
    от `verbatim_check.MIN_WORDS`, одна замена прощается)."""
    return [(f.field, f.words, f.span) for f in verbatim_findings(card, texts) if f.kind == 'verbatim_run']


def near_copy_sentences(card, texts=None):
    """[(поле, доля, предложение)] — предложения прозы, повторяющие скелет
    предложения источника с заменой отдельных слов (14 октября 2026, отель
    «Азимут»)."""
    return [(f.field, f.share, f.span) for f in verbatim_findings(card, texts) if f.kind == 'near_copy']


# Обороты, которыми пересказ выдает, что его писала программа, а не человек
# (владелец 14 октября 2026 об «Азимуте»: «это пиздец какой-то»).
STIFF_RE = re.compile(r'на\s+момент\s+(?:записи|написания|подготовки)|\bэто\s+и\s+привело\b', re.I)


def source_records():
    """Записи сырья с диска: {'url', 'title', 'summary'} — чтобы найти текст
    ИМЕННО этой карточки по адресу ее источника (accept_card: юрлицо, названное
    в источнике, обязано стоять на карточке)."""
    out = []
    for folder, load in ((review.RAW, 'jsonl'), (review.TRIAGE, 'json')):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            try:
                if load == 'jsonl' and name.endswith('.jsonl'):
                    recs = [json.loads(line) for line in open(path, encoding='utf-8')]
                elif load == 'json' and name.endswith('.json'):
                    recs = json.load(open(path, encoding='utf-8')).get('items', [])
                else:
                    continue
            except (ValueError, OSError):
                continue
            out += [{'url': str(r.get('url') or ''), 'title': str(r.get('title') or ''),
                     'summary': str(r.get('summary') or ''), 'published': str(r.get('published') or ''),
                     'cites': [str(c) for c in (r.get('cites') or []) if c]}
                    for r in recs if isinstance(r, dict) and r.get('url')]
    return out


LEGAL_ENTITY = re.compile(r'\b(?:ООО|АО|ПАО|ЗАО|НАО|МКАО|МКПАО)\s*[«"]([^»"]{2,80})[»"]')


def _title_wordset(t):
    return {w for w in re.findall(r'[\wа-яё]+', str(t or '').lower()) if len(w) >= 3}


def title_copied_from(card, records=None):
    """Заголовок источника, который карточка повторяет (дословно или почти —
    те же слова в другом порядке), или None. Источники: заголовок сырья
    (`from_raw.title`) и записи сырья по адресам из `src`."""
    mine = _title_wordset(card.get('title'))
    if len(mine) < 3:
        return None
    candidates = []
    raw = card.get('from_raw') or {}
    if raw.get('title'):
        candidates.append(raw['title'])
    urls = {str(u) for _l, u in (card.get('src') or []) if u}
    if urls:
        records = source_records() if records is None else records
        candidates += [r['title'] for r in records if r.get('url') in urls and r.get('title')]
    import difflib
    mine_seq = _title_stems(card.get('title'))
    for full in candidates:
        # Заголовок страницы на диске часто несет хвост сайта («… — РБК Поиск
        # Смена региона», «--> понедельник, 09 ноября», «Реклама www…»): с ним
        # доля общих слов падала ниже порога, и дословная копия проходила
        # (короткая проверка 9 ноября 2026: «Уралбиофарм», Вольчек). Сверяем и
        # полный заголовок, и его начало до разделителя.
        for t in dict.fromkeys((full, _headline(full))):
            theirs = _title_wordset(t)
            if not theirs:
                continue
            if review.flat(str(card.get('title'))) == review.flat(str(t)):
                return t
            if len(mine & theirs) / len(mine | theirs) >= 0.75:
                return t
            # Те же слова в том же порядке с другими окончаниями («купила 25%
            # в разработчике» → «купила 25% разработчика», «Экспанта»/«Стаксель»).
            theirs_seq = _title_stems(t)
            if len(mine_seq) >= 3 and difflib.SequenceMatcher(None, mine_seq, theirs_seq).ratio() >= 0.85:
                return t
    return None


HEADLINE_CUT = re.compile(
    r'\s+(?:—|–|-|\||::)\s+|\s*-->|\s+Реклама\b|\s+\d{1,2}\s+(?:%s)\s+\d{4}|'
    r'\s+(?:понедельник|вторник|среда|четверг|пятница|суббота|воскресенье),' % '|'.join(
        ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября',
         'ноября', 'декабря')), re.I)


def _headline(t):
    return HEADLINE_CUT.split(str(t or ''), 1)[0].strip()


def _title_stems(t):
    return [w[:6] for w in re.findall(r'[\wа-яё]+', str(t or '').lower().replace('ё', 'е')) if len(w) >= 3]


def milestone_copied(card, kind, headline):
    """Заголовок вехи (поста об этапе) повторяет заголовок источника этапа —
    тот же запрет, что у заголовка карточки (владелец, 3 ноября 2026, OTP:
    «отвратительное название полностью скопировав из РБК, мы же это тоже
    обсуждали»). Возвращает заголовок источника или None."""
    src = [list(e['source'])[:2] for e in card.get('events') or []
           if isinstance(e, dict) and e.get('kind') == kind and e.get('source')]
    return title_copied_from({'title': headline, 'src': src})


MS_OBJECT_FIRST = re.compile(r'^(сделку|продажу|покупку)\s', re.I)
MS_COLLOQUIAL = re.compile(r'\bдал[аио]? добро\b|\bпочти\b|\bуш[её]л[аи]? за\b|\bприбрал[аи]?\b|\bзабрал[аи]?\b|\bдоговорил(?:ся|ась|ись) купить\b', re.I)
MS_IMPERSONAL = re.compile(r'\b(закрыли|одобрили|согласовали|продали|купили|разрешили|запретили|завершили|сорвали|отменили)\s*$', re.I)


def milestone_headline_style(headline):
    """Заголовок поста об этапе пишется как заголовок карточки (docs/card_title.md):
    кто действует — сказуемое — что. Владелец, 12 ноября 2026: «Сделку по покупке …
    группой «Арнест» закрыли» и «Совет директоров Шереметьево дал добро … почти за
    40 млрд» ушли в консоль. Возвращает причину отказа или None."""
    h = str(headline or '').strip()
    if MS_OBJECT_FIRST.search(h):
        return 'заголовок начинается с предмета («%s…») — первым идет тот, кто действует' % h.split()[0]
    m = MS_IMPERSONAL.search(h)
    if m:
        return 'безличное «%s» в конце — назовите, кто действует («X завершил покупку Y»)' % m.group(1)
    m = MS_COLLOQUIAL.search(h)
    if m:
        return 'разговорное «%s» — нейтральным словом («одобрил», «примерно за»)' % m.group(0)
    return None


def _card_blob(card, comps):
    parts = [str(card.get(k) or '') for k in ('title', 'asset', 'extra', 'seller', 'buyer_name')]
    parts += [str(v or '') for sec in ('eco', 'law') for v in (card.get(sec) or {}).values() if isinstance(v, str)]
    parts += [str(e.get('note') or '') + ' ' + str(e.get('title') or '') for e in card.get('events') or [] if isinstance(e, dict)]
    parts += [str(comps.get(card.get(k), {}).get('name') or '') for k in ('buyer', 'seller_id', 'target', 'asset_id') if card.get(k)]
    parts.append(json.dumps(card.get(STAMP + '_notes') or {}, ensure_ascii=False))
    return review.typo_flat(' '.join(parts)).lower().replace('ё', 'е')


def entities_missing_from_card(card, comps, records=None):
    """Юрлица (ООО/АО «…»), названные в тексте источников ЭТОЙ карточки, которых
    на карточке нет нигде — ни в предмете, ни в сторонах, ни в прозе, ни в
    заметках приемки. 27 октября 2026, 5Yes!: Коммерсантъ писал «стала
    владельцем ООО «Полигрин»», а карточка вышла с предметом «бренд», без
    продавца и с покупателем без ИНН; владелец — «до формирования черновика
    карты нужно делать проверку и поиск всех обществ, участвующих в сделке»."""
    urls = {str(u) for _n, u in (card.get('src') or []) if u}
    if not urls:
        return []
    records = source_records() if records is None else records
    blob = _card_blob(card, comps)
    seen, out = set(), []
    for rec in records:
        if rec.get('url') not in urls:
            continue
        text = rec.get('title', '') + ' ' + rec.get('summary', '')
        for m in LEGAL_ENTITY.finditer(text):
            # Подвал сайта несет СОБСТВЕННОЕ юрлицо издания («© ООО «Сеть
            # городских порталов» © ООО «Интернет Технологии»», Ufa1.ru,
            # g861c5553, 29 октября 2026) — не сторона ни одной сделки,
            # которую это издание пишет. Знак «©» прямо перед именем —
            # надежный и узкий признак копирайта, а не предмета/стороны.
            # Тот же подвал у АК&M пишет не значком, а словом («Учредитель:
            # ЗАО "Анализ, Консультации и Маркетинг"», gadee3ca7, 30 октября
            # 2026) — второй узкий признак рядом с первым, а не замена.
            # Третий — рекламная плашка видеоплеера («Реклама. 12+. ООО
            # «Единое Видео». VK Видео: ...», Lenta.ru, gc6fa5d80, 2 ноября
            # 2026): юрлицо рекламной сети на странице издания, не сторона
            # сделки, о которой эта страница пишет. Четвертый — обязательная
            # по закону о маркировке рекламы плашка «Рекламодатель: ООО
            # «1С-Битрикс»» (CNews, g15e1807a, 13 ноября 2026) — «реклама»
            # как точная подстрока не ловит «рекламодатель» (другая гласная
            # после «м»), поэтому маркер — стем «реклам», а не целое слово.
            name = m.group(1).strip()
            key = review.typo_flat(name).lower().replace('ё', 'е')
            prefix = text[max(0, m.start() - 20):m.start()]
            if '©' in prefix or re.search(r'(?i)учредител|реклам', prefix):
                # Юрлицо издателя страницы встречается в ее футере не всегда
                # рядом со значком — у "Ведомостей" оно повторяется дважды:
                # один раз после "Учредитель:", второй — без маркера рядом
                # (блок про персональные данные). Запоминаем по имени, а не
                # только по отдельному вхождению, иначе второе упоминание
                # того же издательского юрлица снова всплывает находкой.
                seen.add(key)
                continue
            if key in seen or key in blob:
                continue
            seen.add(key)
            out.append(name)
    return out


MANAGEMENT_TYPE = 'Передача в управление'
MANAGEMENT_WORDS = re.compile(r'переда\w*\s+в\s+управлени', re.I)
CUSTODY_DECREE = re.compile(r'указ', re.I)


def _custody_blob(card):
    law, eco = card.get('law') or {}, card.get('eco') or {}
    return ' '.join(str(v or '') for v in (card.get('title'), card.get('no_parties'), card.get('extra'),
                                           law.get('struct'), law.get('appr'), eco.get('context')))


CUSTODY_TAKEN = re.compile(r'\b(?:забра\w*|отобра\w*|отня\w*|отнял\w*|лиши\w*|изъя\w*|конфиск\w*|национализ\w*|'
                           r'перешл\w*\s+(?:к\s+)?государств\w*|стал\w*\s+собственник\w*)', re.I)


# ---------------------------------------------------------------------------
# Короткая проверка 9 ноября 2026: 273 карточки, созданные с 3 октября, прошли
# приемку, а сверка с источниками нашла ошибки по существу. Ниже — находки,
# закрывающие механизм каждой ошибки (known_issues/card.md, «Короткая проверка
# 9 ноября»). Каждая сверяет карточку с ТЕКСТАМИ ЕЕ ИСТОЧНИКОВ на диске; нет
# текста — находка молчит (ее вопрос остается за чтением).

MONTHS_GEN = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа',
              'сентября', 'октября', 'ноября', 'декабря')
ISO_DAY = re.compile(r'\d{4}-\d{2}-\d{2}$')
# Статусы, у которых дата — день СОБЫТИЯ (закрытие, подписание, срыв), а не
# день новости (docs/card_status_dates.md, «Дата: какое событие и в каком виде»).
EVENT_DAY_STATUSES = ('Закрыта', 'Подписана', 'Не состоялась')


def _resolve_records(records):
    """Записи сырья: переданные или с диска (параметр `source_records` у
    findings() затеняет имя функции, поэтому разрешаем здесь)."""
    return records if records is not None else globals()['source_records']()


def source_texts(card, records=None, discovery=True):
    """{адрес: текст} — тексты источников ЭТОЙ карточки, что лежат на диске."""
    pairs = list(card.get('src') or []) + (list(card.get('discovery_src') or []) if discovery else [])
    urls = {str(s[1]) for s in pairs if isinstance(s, (list, tuple)) and len(s) > 1 and s[1]}
    if not urls:
        return {}
    out = {}
    for r in _resolve_records(records):
        u = r.get('url')
        if u in urls:
            t = re.sub(r'\s+', ' ', '%s . %s' % (r.get('title') or '', r.get('summary') or '')).strip()
            if len(t) > len(out.get(u, '')):
                out[u] = t
    return out


def day_named_in(texts, iso):
    """Назван ли день `iso` (ГГГГ-ММ-ДД) хоть в одном тексте: «5 октября»,
    «05.10.2026», «2026-10-05»."""
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    words = re.compile(r'(?<!\d)0?%d\s+%s' % (d, MONTHS_GEN[m - 1]), re.I)
    digits = re.compile(r'(?<!\d)0?%d\.0?%d\.(?:%d|%02d)(?!\d)' % (d, m, y, y % 100))
    return any(words.search(t) or digits.search(t) or iso in t for t in texts)


def date_not_in_sources(card, records=None):
    """Дата-день у закрытой/подписанной/сорвавшейся сделки, которой нет ни в
    одном тексте ее источников, и без `date_basis` — или None.

    Самый частый тип ошибки короткой проверки 9 ноября 2026 (20 карточек):
    черновик рождается с днем публикации статьи (`triage.to_date`: published,
    а без него — день забора), и если читатель день не заменил, он доезжает до
    базы. Или читатель сам ставит «1 сентября» за «закрыта в сентябре». Когда
    день назван в статье, его можно сверить; когда не назван — он взят не из
    статьи: день публикации, день добавления карточки или выдуманное число.
    Замер на 299 карточках с 3 октября: находка помечает 19, у 9 из них дата
    оказалась ошибкой; у сделок «Обсуждается» (12 помеченных, ни одной
    ошибки) не применяется."""
    dt = str(card.get('date') or '')
    if not ISO_DAY.match(dt) or has(card.get('date_basis')) or card.get('status') not in EVENT_DAY_STATUSES:
        return None
    texts = list(source_texts(card, records).values())
    if not texts or day_named_in(texts, dt):
        return None
    return dt


def _url_days(url):
    out = set()
    for m in re.finditer(r'(?<!\d)(20\d\d)[/_.-](\d\d)[/_.-](\d\d)(?!\d)', url):
        out.add('%s-%s-%s' % m.groups())
    for m in re.finditer(r'/(20\d\d)(\d\d)(\d\d)(?:/|-|$)', url):
        out.add('%s-%s-%s' % m.groups())
    for m in re.finditer(r'(?<!\d)(\d\d)/(\d\d)/(20\d\d)(?!\d)', url):
        out.add('%s-%s-%s' % (m.group(3), m.group(2), m.group(1)))
    return {d for d in out if 1 <= int(d[5:7]) <= 12 and 1 <= int(d[8:10]) <= 31}


def source_days(card, records=None):
    """Дни публикации источников карточки: по дате в адресе и по полю
    `published` записи сырья."""
    from email.utils import parsedate_to_datetime
    days = set()
    urls = [str(s[1]) for s in (card.get('src') or []) if isinstance(s, (list, tuple)) and len(s) > 1 and s[1]]
    for u in urls:
        days |= _url_days(u)
    want = set(urls)
    for r in _resolve_records(records):
        p = r.get('published')
        if r.get('url') in want and p:
            try:
                days.add(parsedate_to_datetime(str(p)).date().isoformat())
            except (TypeError, ValueError, IndexError):
                if ISO_DAY.match(str(p)[:10]):
                    days.add(str(p)[:10])
    return days


# Число из суммы и слова оценки рядом с ним в статье (короткая проверка
# 9 ноября 2026: «Карат» — «может составлять 1,5–2 млрд руб., оценивает
# источник РБК»; Desport — «как оценивают аналитики… 458 млн»; Baggins —
# «считает, что стоимость сети не превышает 350 млн»; «Масловский» —
# «оценили в 395 млн»). Сумма шла в карточку голым числом, как цена.
SUM_NUMBER = re.compile(r'(\d+(?:[  ]\d{3})*(?:[,.]\d+)?)\s*(тыс|млн|млрд|трлн)')
SUM_UNIT_WORDS = {'тыс': r'тыс\w*', 'млн': r'(?:млн|миллион\w*)', 'млрд': r'(?:млрд|миллиард\w*)',
                  'трлн': r'(?:трлн|триллион\w*)'}
ESTIMATE_NEAR = re.compile(
    r'\bоценива\w*|\bоценил\w*|\bпо\s+(?:нашей\s+|его\s+|ее\s+|их\s+)?оценк\w*|\bсобеседник\w*'
    r'|\bисточник\w*\s+(?:[«"]?[А-ЯA-Z]\w*\s+)?(?:на\s+рынке|в\s+отрасли|близк\w*|знаком\w*|в\s+окружении)'
    r'|\bпо\s+данным\s+(?:источник|собеседник)\w*'
    r'|\bпо\s+(?:словам|информации|сведениям)\s+(?:источник|собеседник|неназван|участник\w*\s+рынка|знаком|близк)\w*'
    r'|\bпо\s+(?:подсчетам|расчетам|прикидкам)\b|\bмо(?:жет|гла|гли|г)\s+(?:составить|составлять|стоить|обойтись)'
    r'|\bне\s+превыша\w*|\bпо\s+неофициальн\w*', re.I)
# Смысл суммы, который читатель уже назвал явно (deal_multiples.SUM_BASES):
# сайт подписывает такую сумму сам. «range» и «lower_bound» говорят о форме
# числа, а не о том, кто его назвал («Карат»: «2 млрд ₽» с range), — не спасают;
# «estimate» без «(по оценке)» в самой сумме — тоже (Baggins, «Пометка
# недостоверности — только «(по оценке)»», docs/card_money.md).
SUM_BASIS_NOT_ESTIMATE = ('disclosed', 'reported', 'auction_start', 'not_a_price', 'raise', 'valuation',
                          'undisclosed')


def sum_estimate_sentence(card, records=None):
    """Отрывок статьи, где число суммы карточки названо оценкой (оценивают,
    по данным источников, не превышает, может составить), а в сумме нет
    «(по оценке)» — или None."""
    s = str(card.get('sum') or '')
    if not has(s) or re.search(r'оценк|не\s+раскры', s, re.I) or card.get('sum_basis') in SUM_BASIS_NOT_ESTIMATE:
        return None
    m = SUM_NUMBER.search(s)
    if not m:
        return None
    num = m.group(1).replace(' ', '').replace(' ', '')
    rx = re.compile(r'(?<![\d,.])' + re.sub(r'\\?[,.]', '[,.]', re.escape(num)) + r'(?:[,.]0+)?\s*'
                    + SUM_UNIT_WORDS[m.group(2)], re.I)
    for text in source_texts(card, records).values():
        for found in rx.finditer(text):
            # то же предложение: 120 знаков до числа (с начала предложения) и 40 после
            window = re.split(r'(?<=[.!?])\s+', text[max(0, found.start() - 120):found.start()])[-1] \
                + text[found.start():found.end() + 40].split('. ')[0]
            if ESTIMATE_NEAR.search(window):
                return window.strip()
    return None


JOINT_STOCK = re.compile(r'(?<![А-Яа-яЁё])(?:МК)?[ПНЗО]?АО(?![А-Яа-яЁё])')


def disclosure_parties(card, comps):
    """Стороны покупки — акционерные общества: по имени в карточке или по юрлицу профиля."""
    if card.get('type') not in ('M&A', 'Инвестиция'):
        return []
    out = []
    for role, id_field, name_field in (('предмет', 'target', 'asset'), ('покупатель', 'buyer', 'buyer_name'),
                                       ('продавец', 'seller_id', 'seller')):
        prof = comps.get(card.get(id_field) or (card.get('asset_id') if role == 'предмет' else None)) or {}
        text = ' '.join(str(x or '') for x in (card.get(name_field), prof.get('name'), prof.get('legal_short'),
                                                prof.get('legal_name')))
        if JOINT_STOCK.search(text):
            out.append(role)
    return out


def party_is_target(card, comps):
    """Покупатель или продавец назван тем же юрлицом, что и предмет («Местное
    руководство (ООО «Ново Пакаджинг ББ»)» при предмете «…теперь «Ново
    Пакаджинг ББ»», Stora Enso, g3e6171f4: доля перешла к ООО «Новопак», а
    в покупатели попал сам покупаемый завод). Возвращает (роль, имя) или None."""
    tc = card.get('target') or card.get('asset_id') or ''
    tgt = ' '.join(str(x or '') for x in (card.get('asset'), (comps.get(tc) or {}).get('name'),
                                          (comps.get(tc) or {}).get('legal_short')))
    target_names = {n.strip().lower().replace('ё', 'е') for n in re.findall(r'[«"]([^»"]{2,80})[»"]', tgt)}
    if not target_names:
        return None
    # Только покупатель: продавец-юрлицо, чье имущество продают (ООО «Донстар»
    # при «имущественном комплексе «Донстар»»), — законная пара (замер: 5 из 5).
    for role, text_f, id_f in (('buyer', 'buyer_name', 'buyer'),):
        texts = [str(card.get(text_f) or '')]
        cid = card.get(id_f)
        if cid and cid != tc:
            texts += [str((comps.get(cid) or {}).get(k) or '') for k in ('name', 'legal_short')]
        for t in texts:
            for m in LEGAL_ENTITY.finditer(t):
                if m.group(1).strip().lower().replace('ё', 'е') in target_names:
                    return role, m.group(0)
    return None


# Консультант назван в источнике (сайт юрфирмы, пресс-релиз), а в карточке
# «Не раскрывались»: Huhtamaki (castren.fi — «We advised Huhtamaki in the sale
# of its operations in Russia»), Frigoglass (milbank.com — «Milbank Advises
# Frigoglass»). Глаголы — только о сопровождении СДЕЛКИ: «сопровождалась»,
# «выступают ответчиками» и рейтинги сюда не попадают (замер по базе: 4
# карточки, 3 — настоящие пропуски).
ADVISER_IN_SOURCE = re.compile(
    r'консультировал\w*|сопровожда\w*\s+(?:\w+\s+){0,2}сделк\w*'
    r'|сопроводил\w*\s+(?:\w+\s+){0,2}(?:сделк|продаж|покупк|приобретени)\w*'
    r'|выступил\w*\s+(?:\w+\s+){0,3}(?:консультант|советник)\w*'
    r'|(?:юридическ\w+|финансов\w+)\s+(?:консультант\w*|советник\w*)\s+(?:сделки|продавц\w*|покупател\w*|сторон\w*)'
    r'|консультант\w*\s+(?:сделки|продавц\w*|покупател\w*)'
    r'|\badvis(?:ed|es|ing)\b|\bacted\s+as\s+(?:\w+\s+){0,3}(?:counsel|advis\w+)|\bcounsel\s+to\b', re.I)
NOT_DISCLOSED = re.compile(r'не\s+раскры|не\s+сообщ|не\s+назван|^\s*(?:—|-)?\s*$', re.I)


def card_has_advisers(card):
    adv = (card.get('law') or {}).get('adv') or []
    names = [str(a[1]) for a in adv if isinstance(a, (list, tuple)) and len(a) > 1]
    fin = str((card.get('eco') or {}).get('finadv') or '')
    return any(not NOT_DISCLOSED.search(n) for n in names) or (has(fin) and not NOT_DISCLOSED.search(fin))


def adviser_sentence(card, records=None):
    """Предложение источника о консультанте сделки при карточке без
    консультантов — или None."""
    if card_has_advisers(card):
        return None
    for text in source_texts(card, records, discovery=False).values():
        for sentence in re.split(r'(?<=[.!?])\s+', text):
            if len(sentence) <= 400 and ADVISER_IN_SOURCE.search(sentence):
                return sentence.strip()
    return None


def seller_adviser_without_seller(card):
    """У сделки есть консультант продавца, а продавца нет (ВИМ/Swordfish
    Security, gf6c084b9: ALUMNI «консультировала основателей», Advance Capital
    — «консультант продавцов», а карточка вышла «Инвестицией» без продавца)."""
    if has(card.get('seller')) or has(card.get('seller_id')) or card.get('type') not in ('M&A', 'Инвестиция'):
        return None
    adv = (card.get('law') or {}).get('adv') or []
    roles = [str(a[0]) for a in adv if isinstance(a, (list, tuple)) and len(a) > 1 and not NOT_DISCLOSED.search(str(a[1]))]
    for text in roles + [str((card.get('eco') or {}).get('finadv') or '')]:
        m = re.search(r'консультант\w*\s+(?:\w+\s+)?продав\w*', text, re.I)
        if m:
            return text.strip()[:120]
    return None


# Владельцы с долями в заметке о «продавце нет» и смена состава участников —
# продавцы известны (Umbrella IT, g5b2cf7bd: «учредители — Мешков (90%) и
# Меньшинский (10%)… изменение состава 24 сентября 2026», продавец не вписан).
OWNER_WITH_SHARE = re.compile(r'[А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z][а-яёa-z]+)?\s*\(\s*\d+(?:[,.]\d+)?\s*%')
COMPOSITION_CHANGED = re.compile(r'измен\w*\s+состав|смен\w*\s+(?:состав|участник|учредител|владел)|'
                                 r'вышл[аио]?\b|выбыл\w*|перешл[аио]?\b|переш[её]л\b', re.I)


def seller_known_in_note(card, waived):
    note = str((waived or {}).get('seller') or '')
    if not note or has(card.get('seller')) or has(card.get('seller_id')) or has(card.get('no_parties')):
        return None
    if re.match(r'\s*Продавца нет', note):
        return None
    m = OWNER_WITH_SHARE.search(note)
    if m and COMPOSITION_CHANGED.search(note):
        return m.group(0)
    return None


# Заголовок о свершившемся при статусе «Обсуждается» (изъятия по суду
# 4 ноября 2026: «изъяты в доход государства», «обращены», «истребовано», а
# статус остался «Обсуждается», хотя решение вступило в силу).
DONE_IN_TITLE = re.compile(
    r'\b(?:обращен[аоы]?|изъят[аоы]?|истребован[аоы]?|конфискован[аоы]?|национализирован[аоы]?|'
    r'перешл[аои]|переш[её]л|купил[аио]?|продал[аио]?|приобр[её]л[аио]?|выкупил[аио]?|закрыл[аио]?|'
    r'завершил[аио]?|стал[аио]?\s+владел\w*|получил[аио]?\s+контроль)\b', re.I)
AUCTION_WORDS = re.compile(r'\b(?:торг(?:и|ах|ов|ам)|аукцион\w*|с\s+молотка|начальн\w+\s+цен\w*|'
                           r'стартов\w+\s+цен\w*)\b', re.I)
FUND_LAUNCH = re.compile(r'\b(?:запусти\w*|созда\w*|объяви\w*|сформирова\w*)\b[^.]{0,60}\bфонд\w*|'
                         r'\bфонд\w*\b[^.]{0,40}\b(?:запущен|создан)\w*', re.I)


# Коды находок, которые читатель может закрыть причиной (`checked`): их
# признак — текст статьи, и он изредка ошибается (замеры — в known_issues/card.md).
SUM_THOUSANDS_MLN = re.compile(r'(?<![\d,–-])\d{1,3}[\s\u00a0]\d{3}(?:,\d+)?\s*млн')
# Словесная доля ловится перед ЛЮБЫМ словом, кроме части объекта («половину проекта»,
# «треть здания», «половину участка» — это не доля в капитале). До 13 декабря 2026 ловилась
# только перед «акций / доли / капитала / пакета», и «Половина сети одежды Finn Flare
# выставлена на продажу» (g11d3ff3a) прошла приемку: партнер прочитал это как часть
# магазинов, владелец — «мы же писали правила заголовков».
WORD_SHARE_TITLE = re.compile(r'(?i)(?<![\w])(четверть|половин[ауы]|треть[юи]?)\s+'
                              r'(?!(?:\S+\s+)?(?:проект|здани|участк|помещени|площад|территори|этаж|корпус|'
                              r'квартал|комплекс|земел|недвижим|объект|бизнес-центр|торгов\w+ центр|склад|портфел))\S')

LEGAL_ENTITY_NAMED = re.compile(r'(?:ООО|АО|ПАО|ЗАО|ОАО|НАО)\s*«[^»]{2,60}»')
INN_SEARCH_PLACES = re.compile(r'(?i)datanewton|датаньютон|api-?фнс|api-?fns|fns_owners|egrul|егрюл|saby|sbis|сбис|спарк|spark|rusprofile|руспрофайл|'
                               r'checko|чекко|list-org|т-банк|tbank|контур|zachestny|rbc\.ru|companies\.rbc')
REGISTRY_PLACE = re.compile(r'(?i)datanewton|датаньютон|egrul\.nalog|егрюл|api-?фнс|api-?fns|fns_owners')

CHECKED_CODES = ('registry_owners', 'disclosure', 'date_not_in_source', 'custody_news_day', 'sum_is_estimate', 'party_is_target',
                 'adviser_in_source', 'seller_adviser_no_seller', 'seller_known', 'status_title_done',
                 'auction_type', 'fund_status', 'aggregator_cites_primary',
                 # марафон вычитки, 13 ноября 2026: менеджеры названы где-то еще; эксперт пересказал цену сторон
                 'party_placeholder', 'sum_is_expert_estimate',
                 # Источник не говорит, что доля сменила владельца (утрата контроля без
                 # названного способа, «О23» / Ozon, g90767425, 11 ноября 2026): форма
                 # «N% / контрольный пакет акций» была бы выдумкой — читатель закрывает причиной.
                 'share_form',
                 # Двойник в базе оказался другой сделкой (второй пакет, новый покупатель) —
                 # card_twin.py, 13 ноября 2026.
                 'duplicate_card',
                 # Предмет — имущество или проект, а не общество из записи доли (deal_lines.field_questions).
                 'subject_field_needed')


def _url_key(url):
    """Адрес без схемы, www и хвостового слеша: так сравниваются ссылки."""
    u = re.sub(r'^https?://(?:www\.)?', '', str(url or '').strip().lower()).split('#', 1)[0]
    # Метки перехода (`?from=copy_text`, `utm_*`, `%20tg`) — та же статья (10 ноября 2026: пять ложных
    # «первоисточников» отличались от адреса в src только хвостом).
    if '?' in u:
        path, query = u.split('?', 1)
        keep = [q for q in query.split('&') if q and not re.match(r'(utm_\w+|from|%20tg|tg|ref)(=|$)', q)]
        u = path + ('?' + '&'.join(keep) if keep else '')
    return u.rstrip('/')


def aggregator_cited_missing(card, records=None):
    """Адреса, на которые ссылается заметка агрегатора этой карточки (поле
    `cites` записи сырья, его пишет fetch_article_texts), а в `src` карточки их
    нет. Агрегатор пересказал чужую статью — читателю показываем ее, а не
    пересказ (владелец, 10 ноября 2026, «Медприбор» gb89d3a84)."""
    pairs = list(card.get('src') or []) + list(card.get('discovery_src') or [])
    aggs = {_url_key(s[1]) for s in pairs if isinstance(s, (list, tuple)) and len(s) > 1
            and source_names.is_aggregator(s[1])}
    if not aggs:
        return []
    have = {_url_key(s[1]) for s in (card.get('src') or []) if isinstance(s, (list, tuple)) and len(s) > 1}
    out = []
    for r in _resolve_records(records):
        if _url_key(r.get('url')) in aggs:
            for c in r.get('cites') or []:
                if _url_key(c) not in have and c not in out and not source_names.is_undesirable(c):
                    out.append(c)
    return out


# ---------------------------------------------------------------------------
# Находки марафона вычитки 12–13 ноября 2026 (журнал pipeline/reread_errors.jsonl):
# ошибки, которые помощники правили руками десятки раз, — механически.
# Замеры по базе на 13 ноября 2026 — в docs/card_acceptance.md.

# Сторона без имени: «менеджмент», «местное руководство» — не покупатель, а
# описание (MBO без имен). Имена менеджеров — в стороне, без имен — сторона пуста.
PARTY_PLACEHOLDER = re.compile(
    r'^\s*(?:(?:местн|действующ|бывш|прежн|топ-?)\w*\s+)?(?:менеджмент|руководств\w*|топ-?менеджмент|менеджер\w*)'
    r'(?:\s+(?:компании|предприятия|общества|банка|группы|холдинга|бизнеса))?\s*$', re.I)
PARTY_TEXT_FIELDS = (('buyer_name', 'покупатель'), ('seller', 'продавец'), ('seller_name', 'продавец'))


def party_placeholder(card, comps=None):
    """[(поле, значение)] — сторона записана словом «менеджмент/руководство» без имен."""
    out = []
    comps = comps or {}
    for f, _role in PARTY_TEXT_FIELDS:
        v = str(card.get(f) or '')
        if PARTY_PLACEHOLDER.match(v.strip('«»"')):
            out.append((f, v))
    for f in ('buyer', 'seller_id'):
        name = str((comps.get(card.get(f) or '') or {}).get('name') or '')
        if name and PARTY_PLACEHOLDER.match(name.strip('«»"')):
            out.append((f, name))
    return out


# Оценка вместо цены (решение 13 ноября 2026, docs/card_money.md «Что идет в сумму»):
# цифра в sum, а карточка сама рассказывает, что это чья-то оценка или стартовая цена.
SUM_ESTIMATE_PROSE = re.compile(
    r'\bэксперт\w*[^.]{0,60}\bоцени\w*|\bоцени\w*[^.]{0,30}\bэксперт\w*'
    r'|\bаналитик\w*[^.]{0,60}\bоцени\w*|\bпо\s+оценк\w+\s+(?:\w+\s+){0,2}(?:аналитик|эксперт|консультант|участник|банк)\w*'
    r'|\bмо(?:жет|гла|гли|г)\s+(?:бы\s+)?(?:составить|составлять|обойтись|стоить)'
    r'|\bисходя\s+из\b|\b(?:стартов|начальн)\w+\s+(?:цен|стоимост)\w*', re.I)


def _number_rx(sum_text):
    m = SUM_NUMBER.search(str(sum_text or ''))
    if not m:
        return None
    num = m.group(1).replace(' ', '').replace(' ', '')
    return re.compile(r'(?<![\d,.])' + re.sub(r'\\?[,.]', '[,.]', re.escape(num)) + r'(?:[,.]0+)?\s*'
                      + SUM_UNIT_WORDS[m.group(2)], re.I)


# ПРОДАННОЕ РАВНО КУПЛЕННОМУ (владелец, 2 декабря 2026, «Циан» gd1bf6d5e: «В названии 52, а в блоке
# как устроена сделка не бьются проценты»). Продавцы вышли из капитала полностью — значит, их доли
# целиком перешли покупателям, и суммы в «Как устроена сделка» обязаны сойтись в одной базе. У «Циана»
# продавцы стояли от всех акций (46,39%), заголовок — от голосующих (52%), покупатели получили на
# 3 пункта меньше, и об этом не было ни слова. Только при полном выходе: продавец, оставивший себе
# часть, сходиться и не должен (замер по базе 2 декабря — без этого условия 11 ложных срабатываний).
# Разрыв объяснен в тексте («кому перешли остальные, не раскрыто») — находки нет; иначе читатель
# объясняет в тексте или подтверждает `accepted_notes.checked.share_gap` (многоступенчатая история).
SHARE_PCT = re.compile(r'(?<![\d,])(\d{1,3}(?:,\d{1,2})?)\s?%')
SHARE_PCT_SKIP = re.compile(r'(?:всего|вместе|чуть более|более|около|до|свыше|менее|выше)\s*$', re.I)
SHARE_FULL_EXIT = re.compile(r'вышл\w*\s+из\s+капитала|полностью\s+вышл', re.I)
SHARE_SELL = re.compile(r'продав|продал|вышл\w*\s+из\s+капитала|принадлежал', re.I)
SHARE_BUY = re.compile(r'(?:получил|купил|приобрел)\w*', re.I)
SHARE_THRESHOLD = re.compile(r'превыша|обязан\w*\s+предложить|оферт', re.I)
SHARE_GAP_EXPLAINED = re.compile(r'(?:кому|к\s+кому)[^.]*(?:не\s+раскры|неизвестн|не\s+назва)'
                                 r'|разниц|не\s+сход|расход', re.I)


def share_gap(card):
    """(продано, куплено) в процентах, если продавцы вышли из капитала полностью, а суммы долей в
    `law.struct` расходятся больше чем на 1 пункт без объяснения; иначе None."""
    st = str((card.get('law') or {}).get('struct') or '')
    if not SHARE_FULL_EXIT.search(st):
        return None
    sums = {'sell': [], 'buy': []}
    for para in st.split('\n'):
        for sent in re.split(r'(?<=[.;])\s+', para):
            if SHARE_THRESHOLD.search(sent):
                continue
            if SHARE_GAP_EXPLAINED.search(sent):
                return None
            role = 'buy' if SHARE_BUY.search(sent) and not re.search(r'продавц', sent, re.I) \
                else 'sell' if SHARE_SELL.search(sent) else None
            if not role:
                continue
            for m in SHARE_PCT.finditer(sent):
                if not SHARE_PCT_SKIP.search(sent[:m.start()]):
                    sums[role].append(float(m.group(1).replace(',', '.')))
    if not sums['sell'] or not sums['buy']:
        return None
    sold, bought = round(sum(sums['sell']), 2), round(sum(sums['buy']), 2)
    return (sold, bought) if abs(sold - bought) > 1 else None


def card_prose(card, fields=PROSE_CHECK_FIELDS):
    eco, law = card.get('eco') or {}, card.get('law') or {}
    out = []
    for f in fields:
        top, _, sub = f.partition('.')
        v = (eco if top == 'eco' else law if top == 'law' else card).get(sub or top) if sub else card.get(top)
        if isinstance(v, str) and has(v):
            out.append((f, v))
    return out


def sum_estimate_in_prose(card):
    """Отрывок прозы или цитаты карточки, где число суммы названо оценкой
    («эксперт оценил», «могла составить», «исходя из», «стартовая цена»), — или None.
    Сумма «Не раскрыта» и стартовая цена у торгов (sum_basis auction_start) не проверяются."""
    s = str(card.get('sum') or '')
    if not has(s) or re.search(r'не\s+раскры', s, re.I) or card.get('sum_basis') in ('auction_start',) \
            or card.get('type') == 'Продажа с торгов':
        return None
    rx = _number_rx(s)
    if not rx:
        return None
    texts = [v for _f, v in card_prose(card)]
    texts += [str(e.get('quote') or '') for e in card.get('fact_log') or []
              if isinstance(e, dict) and e.get('field') in ('sum', 'eco.sum')]
    for text in texts:
        for found in rx.finditer(text):
            # то же предложение до числа (с «;» — уже другая мысль) и короткий хвост после:
            # «VK заплатила 2,5 млрд ₽; исходя из этой цены…» — цена, а не оценка
            window = re.split(r'(?<=[.!?;])\s+', text[max(0, found.start() - 160):found.start()])[-1] \
                + re.split(r'[;]|\.\s', text[found.start():found.end() + 50])[0]
            m = SUM_ESTIMATE_PROSE.search(window)
            if m and not re.search(r'\bбез\s+(?:торгов|аукцион)', window, re.I):
                return window.strip()
    return None


# Узкая, блокирующая часть: в sum стоит «(по оценке)» (или sum_basis estimate), а оценивает
# цифру эксперт, аналитик, консультант, издание — не стороны и не источники о самой сделке.
# Замер 13 ноября 2026: 47 карточек, все — оценки экспертов (Бурмистров, Делицын, Шумов…).
EXPERT_ESTIMATOR = re.compile(r'эксперт|аналитик|банкир|консалтинг|консультант|Infoline|INFOLine|BGP\s+Capital'
                              r'|\bVeta\b|NF\s+Group|IBC\s+Real|CMWP|CORE\.XP|TelecomDaily|Forbes', re.I)
UNOFFICIAL_SOURCE = re.compile(r'неофициальн|собеседник|источник', re.I)


def sum_is_expert_estimate(card):
    """Отрывок, где сумму карточки «(по оценке)» назвал эксперт или аналитик, — или None."""
    s = str(card.get('sum') or '')
    if not (re.search(r'оценк', s, re.I) or card.get('sum_basis') == 'estimate'):
        return None
    w = sum_estimate_in_prose(card)
    if w and EXPERT_ESTIMATOR.search(w) and not UNOFFICIAL_SOURCE.search(w):
        return w
    return None


def date_is_article_day(card, records=None):
    """Дата-день карточки = день публикации ее первого источника, и обоснования
    даты (date_basis) нет — дата, скорее всего, взята со статьи. Или None."""
    dt = str(card.get('date') or '')
    if not ISO_DAY.match(dt) or has(card.get('date_basis')) or card.get('status') not in EVENT_DAY_STATUSES:
        return None
    first = (card.get('src') or [None])[0]
    if not (isinstance(first, (list, tuple)) and len(first) > 1):
        return None
    days = source_days(dict(card, src=[first]), records)
    return dt if dt in days else None


AUCTION_TEXT = re.compile(r'Сбербанк[- ]АСТ|\bРАД\b|Российск\w+\s+аукционн\w+\s+дом\w*|\b(?:стартов|начальн)\w+\s+цен\w*'
                          r'|\bвыстав\w+\s+(?:\w+\s+){0,3}на\s+(?:торги|аукцион)|\bаукцион\w*|\bс\s+торгов\b', re.I)


def auction_in_text(card):
    """Слово торгов в тексте карточки, а тип не «Продажа с торгов» — или None."""
    if card.get('type') not in ('M&A',):
        return None
    blob = ' '.join([str(card.get(k) or '') for k in ('title', 'asset', 'sum')] + [v for _f, v in card_prose(card)])
    blob = re.sub(r'(?i)\b(?:без|не\s+через|не\s+на\s+(?:открыт\w+\s+)?|вне)\s+(?:торгов|аукцион\w*)', '', blob)
    m = AUCTION_TEXT.search(blob)
    if not m:
        return None
    a = max(0, m.start() - 60)
    return blob[a:m.end() + 60]


MONTHS_RX = '|'.join(MONTHS_GEN)
_MONTH_WORDS = {'январ': 1, 'феврал': 2, 'март': 3, 'апрел': 4, 'ма': 5, 'июн': 6, 'июл': 7, 'август': 8,
                'сентябр': 9, 'октябр': 10, 'ноябр': 11, 'декабр': 12}
LATE_DATE = re.compile(r'(?:(?<!\d)(\d{1,2})\s+(%s)\s+)?(?:(январ|феврал|март|апрел|ма|июн|июл|август|сентябр|октябр|ноябр|декабр)\w*\s+)?'
                       r'(20[12]\d)\s*(?:года|году|г\.)' % MONTHS_RX, re.I)
DEADLINE_BEFORE = re.compile(r'(?:\bдо|не\s+позднее|не\s+позже|в\s+течение|к|срок\w*|по|вплоть\s+до|начиная\s+с|с|обязу\w+|должн\w+|план\w*)\s*$', re.I)


def late_event_in_terms(card, today=None):
    """[(поле, фраза)] — в law.terms/law.struct фраза с датой позже даты закрытия
    (и не позже сегодняшнего дня: это уже случилось, а не срок условия). Место
    такой фразе — в «Контексте»: условия сделки описывают сделку на день закрытия."""
    if card.get('status') != 'Закрыта':
        return []
    dt = str(card.get('date') or '')
    if not re.match(r'\d{4}', dt):
        return []
    today = today or __import__('datetime').date.today().isoformat()
    out = []
    for f, text in card_prose(card, ('law.terms', 'law.struct')):
        for sent in re.split(r'(?<=[.!?])\s+', text):
            for m in LATE_DATE.finditer(sent):
                y = m.group(4)
                if m.group(2):
                    when = '%s-%02d-%02d' % (y, MONTHS_GEN.index(m.group(2).lower()) + 1, int(m.group(1)))
                elif m.group(3):
                    when = '%s-%02d' % (y, _MONTH_WORDS[m.group(3).lower()])
                else:
                    when = y
                n = min(len(when), len(dt))
                if when[:n] <= dt[:n] or when[:n] > today[:n]:
                    continue
                if DEADLINE_BEFORE.search(sent[:m.start()]):
                    continue
                out.append((f, sent.strip()))
                break
    return out


def marathon_findings(card, comps):
    """[(код, текст)] — блокирующие находки марафона вычитки (без учета `checked`)."""
    out = []
    for f, v in party_placeholder(card, comps):
        out.append(('party_placeholder',
                    '%s «%s» — описание, а не сторона: назовите менеджеров по именам (ЕГРЮЛ, статья) или '
                    'оставьте сторону пустой с причиной в accepted_notes.no_profile' % (f, v)))
    # ОЦЕНКА ЭКСПЕРТА В СУММЕ — ПРАВИЛЬНО (владелец, 18 ноября 2026: «если специалисты
    # давали оценку, то конечно должны писать в картах цену по оценке. 6-8 правильно
    # написано было»). Находка `sum_is_expert_estimate` решения 13 ноября выключена:
    # она снимала оценки экспертов в «Не раскрыта» (158 карточек). Функция оставлена
    # для подсказки `hints` и для истории.
    est = None
    if est:
        out.append(('sum_is_expert_estimate',
                    'сумма %r — оценка эксперта или аналитика, а не цена сделки: «%s». В sum и eco.sum — '
                    '«Не раскрыта», цифра с автором — в eco.val (docs/card_money.md#Что идет в сумму)'
                    % (card.get('sum'), est[:160])))
    return out


def hints(card, base=None, records=None):
    """[(код, текст)] — подсказки читателю марафона вычитки: не держат ни приемку, ни
    отметку вычитки (много законных срабатываний), но называют, куда посмотреть."""
    out = []
    est = sum_estimate_in_prose(card)
    if est and not sum_is_expert_estimate(card):
        out.append(('sum_estimate_prose', 'рядом с суммой %r в тексте карточки — слова оценки: «%s». В sum — '
                    'только цена этой сделки; оценка с автором — в eco.val' % (card.get('sum'), est[:140])))
    dt = date_is_article_day(card, records)
    if dt:
        out.append(('date_is_article_day', 'дата %s похожа на день статьи (день публикации первого источника, '
                    'date_basis нет) — день события из реестра или документа, или дата годом' % dt))
    a = auction_in_text(card)
    if a:
        out.append(('auction_in_text', 'в тексте карточки торги («…%s…»), а тип «%s» — продажа шла с торгов? '
                    'Тогда тип «Продажа с торгов»' % (a.strip()[:120], card.get('type'))))
    for f, sent in late_event_in_terms(card):
        out.append(('late_event_in_terms', '%s: событие позже закрытия — «%s» — перенести в контекст'
                    % (f, sent[:140])))
    return out


def new_source_findings(card, comps, waived=None, records=None):
    """[(код, текст)] — находки короткой проверки 9 ноября 2026 (без учета `checked`)."""
    out = []
    cited = aggregator_cited_missing(card, records)
    if cited:
        out.append(('aggregator_cites_primary',
                    'заметка агрегатора пересказывает чужую статью и ссылается на нее: %s — это первоисточник: '
                    'скачайте (fetch_article_texts.py <адрес> --write), прочитайте и поставьте первым в src, '
                    'факты дополните из него; агрегатор уйдет в discovery_src (docs/card_reading.md)'
                    % ', '.join(cited[:3])))
    dt = date_not_in_sources(card, records)
    if dt:
        out.append(('date_not_in_source',
                    'дата %s при статусе «%s» — этого дня нет ни в одном источнике карточки: день статьи, день '
                    'добавления или выдуманное число не годятся. Статья называет только месяц или сезон — '
                    'дата годом («%s»); день события есть в реестре или документе — поставьте его и запишите '
                    'date_basis (registry/closing/signing) правкой review.py (docs/card_status_dates.md#Дата)'
                    % (dt, card.get('status'), dt[:4])))
    if card.get('type') == 'Временное управление' and ISO_DAY.match(str(card.get('date') or '')) \
            and not has(card.get('date_basis')) and card.get('date') in source_days(card, records):
        out.append(('custody_news_day',
                    'дата временного управления %s — день публикации новости; нужна дата подписания указа '
                    '(publication.pravo.gov.ru, номер указа) с date_basis signing' % card.get('date')))
    est = sum_estimate_sentence(card, records)
    if est:
        out.append(('sum_is_estimate',
                    'сумма %r в источнике — оценка, а не цена сторон: «%s». Пишется «N (по оценке)» в sum и '
                    'eco.sum, кто оценил — в eco.val (docs/card_money.md); цену назвали стороны — '
                    'sum_basis disclosed с цитатой' % (card.get('sum'), est[:160])))
    same = party_is_target(card, comps)
    if same:
        out.append(('party_is_target',
                    '%s назван тем же юрлицом, что и предмет (%s): покупаемое общество не может быть своим '
                    'покупателем — по истории участников ЕГРЮЛ найдите, к кому перешла доля'
                    % ({'buyer': 'покупатель', 'seller': 'продавец'}[same[0]], same[1])))
    adv = adviser_sentence(card, records)
    if adv:
        out.append(('adviser_in_source',
                    'в источнике назван консультант сделки, а в карточке консультантов нет: «%s» — впишите '
                    'его в law.adv / eco.finadv с клиентом' % adv[:200]))
    seller_adv = seller_adviser_without_seller(card)
    if seller_adv and 'seller' not in (waived or {}):
        out.append(('seller_adviser_no_seller',
                    'у сделки есть консультант продавца («%s»), а продавца нет: кто продавал — назовите '
                    '(чья доля уменьшилась по ЕГРЮЛ, кого консультировали)' % seller_adv))
    owner = seller_known_in_note(card, waived)
    if owner:
        out.append(('seller_known',
                    'в заметке «продавца нет» названы владельцы с долями («%s…») и смена состава участников: '
                    'вышедшие участники и есть продавцы — впишите их или объясните, почему нет' % owner))
    if card.get('status') == 'Обсуждается':
        m = DONE_IN_TITLE.search(str(card.get('title') or ''))
        if m:
            out.append(('status_title_done',
                        'заголовок говорит о свершившемся («%s»), а статус «Обсуждается»: решение вступило в '
                        'силу или сделка закрыта — статус «Закрыта» по событию; не закрыта — заголовок по '
                        'стандарту идущей сделки (pipeline/title_standard.py)' % m.group(0)))
        blob = ' '.join(str(card.get(k) or '') for k in ('title', 'sum', 'asset')) + ' ' + \
            str((card.get('eco') or {}).get('sum') or '')
        m = AUCTION_WORDS.search(blob) if card.get('type') == 'M&A' else None
        if m:
            out.append(('auction_type',
                        'продажа идет через торги («%s»), а тип «M&A»: тип «Продажа с торгов», сумма — '
                        'начальная цена лота' % m.group(0)))
    if card.get('status') == 'Закрыта' and not (card.get('target') or card.get('asset_id')) \
            and FUND_LAUNCH.search(str(card.get('title') or '')):
        out.append(('fund_status',
                    'запуск фонда со статусом «Закрыта»: фонд закрыт, только когда собраны деньги (первое '
                    'закрытие); объявление о создании — «Обсуждается»'))
    return out


def findings(card, base, waived=None, waived_inn=None, waived_sources=None, registry=None,
             waived_names=None, waived_stale=None, source_records=None, waived_checked=None):
    """Список (код, текст). Пусто — механика претензий не имеет; смысл судит
    читатель. `waived` — роли, для которых читатель назвал причину без профиля;
    `waived_inn` — роли, у которых юрлица с ИНН быть не может (иностранец,
    физлицо, лот); `waived_sources` — найденные притоком публикации, которые
    читатель отвел с причиной (о другой сделке); `waived_names` — роли, для
    которых читатель подтвердил, что имя внутри имени предмета — не Dogma/ПИК,
    а законное совпадение бренда (дочка названа в честь материнской компании и
    т. п.); `waived_stale` — поля (law.struct/law.terms), в которых читатель
    подтвердил, что денай/гипотеза — часть намеренно рассказанной истории
    сделки (родня `DENIAL_ALLOWED_IN_LAW` в test_data.py, только для новых
    карточек, где решение принимает читатель, а не именной список)."""
    notes = card.get(STAMP + '_notes') or {}
    waived = waived or notes.get('no_profile') or {}
    inn_why = waived_inn if isinstance(waived_inn, dict) else (notes.get('no_inn') or {})
    waived_inn = set(waived_inn or notes.get('no_inn') or {})
    waived_sources = set(waived_sources or notes.get('no_source') or {})
    waived_names = waived_names or notes.get('name_ok') or {}
    waived_stale = set(waived_stale or notes.get('stale_ok') or {})
    checked_notes = waived_checked if isinstance(waived_checked, dict) else (notes.get('checked') or {})
    checked = set(waived_checked if waived_checked is not None else (notes.get('checked') or {}))
    records = _resolve_records(source_records)
    out = []
    comps = base.get('companies') or {}
    # ЛОТ НА ТОРГАХ БЕЗ РЕЗУЛЬТАТА ПРИЕМКУ НЕ ПРОХОДИТ (24 ноября 2026,
    # `g69f9b746`): ворота смотрят черновик, а тип «Продажа с торгов» карточке
    # поставило уже чтение — и лот дошел до консоли с проектом поста. Снять
    # заметкой приемки нельзя: решение владельца 21 ноября 2026 без исключений.
    import promote as _promote
    if _promote.is_open_listing(card):
        out.append(('open_lot', 'лот на торгах без результата — не сделка: карточку в консоль и на сайт не '
                    'выпускаем, ее снимает забор (purge_open_lots.py); продали на торгах — статус «Закрыта»'))
    # «ВЛОЖИЛСЯ» — НЕ НАШЕ СЛОВО (владелец, 21 октября 2026: «Не пиши больше
    # „вложился“, пиши „проинвестировал“»). Заголовок карточки — и заголовок
    # поста в канале.
    for name in entities_missing_from_card(card, comps, records):
        out.append(('entity_in_source', 'в источнике названо юрлицо «%s», а на карточке его нет: это предмет или '
                    'сторона сделки — заведите профиль с ИНН (история участников ЕГРЮЛ покажет и продавцов), '
                    'или запишите в заметке приемки, почему это не сторона сделки' % name))
    if INVESTED_COLLOQUIAL.search(str(card.get('title') or '')):
        out.append(('title_invested', 'в заголовке «вложил(ся/ась)» — пишем «проинвестировал(а)»: '
                    '«ЗПИФ «ВИМ инвестиций» проинвестировал в 42% Swordfish Security»'))
    # Единый стиль заголовка (владелец, 31 октября 2026: «перепиши, надо чтобы
    # все единообразно было»; база переписана партией G3) — новая карточка
    # проверяется тем же правилом: длина, юрлицо вместо бренда, канцелярит,
    # вторая мысль, глагол по статусу (title_style.py, docs/card_title.md).
    # Сверяются профили СТОРОН карточки, а не вся база: иначе ЗАО «Глобус»
    # (покупатель-юрлицо) ловилось об авиакомпанию «Глобус» S7 (1 ноября 2026).
    party_profiles = {k: comps[k] for k in (card.get('buyer'), card.get('seller_id'), card.get('target'),
                                            card.get('asset_id')) if k and k in comps}
    for problem in title_style.title_style_findings(card.get('title'), party_profiles, card.get('status')):
        if 'вложил' in problem:
            continue  # уже названо выше, своей находкой
        out.append(('title_style', 'заголовок не по стилю базы: %s — перепишите по docs/card_title.md' % problem))
    asset = card.get('asset')
    if asset:
        fixed, changed = casing.to_nominative_asset(asset)
        if changed:
            out.append(('asset_case', 'предмет в косвенном падеже: %r → %r' % (asset, fixed)))
        if review.ASSET_IS_A_DESCRIPTION.search(asset):
            out.append(('asset_description', 'предмет — описание, а не имя компании: %r — найдите юрлицо '
                                          '(реестр, сайт компании, другие издания)' % asset))
        elif ASSET_NAME_THEN_DESCRIPTION.search(asset) and 'asset_description' not in checked:
            # Владелец, 12 ноября 2026 (ВТС): «откуда тут описание?» — у предмета только имя
            # общества; чем оно занимается — в «Контекст».
            out.append(('asset_description', 'в предмете после имени стоит описание: %r — оставьте имя общества, '
                                          'описание перенесите в контекст' % asset[:90]))
    if not (card.get('target') or card.get('asset_id') or has(asset)) \
            and card.get('type') in ('M&A', 'Продажа с торгов', 'Инвестиция') and 'target' not in waived:
        out.append(('asset_missing', 'предмет сделки не назван (ни профиль, ни текст) — найдите, что именно '
                                      'покупают: юрлицо, долю, объект'))
    # Стороны сделки — то, ради чего карточку открывают. 12 октября 2026 владелец
    # нашел «Ренессанс Капитал» / «Онэксим» без покупателя и продавца при прямых
    # именах в источниках; таких M&A было 84, все прошли приемку и аудиты.
    # Пустые стороны допустимы только с причиной в `no_parties` (временное
    # управление, обратный выкуп, суд…) — ту же границу держит
    # test_data.py::test_ma_deal_names_a_party.
    if card.get('type') == 'M&A' and not any(has(card.get(f)) for f in ('buyer', 'buyer_name', 'seller', 'seller_id')) \
            and not has(card.get('no_parties')):
        out.append(('parties_missing', 'не названы ни покупатель, ни продавец — впишите стороны по источнику '
                    'или причину в no_parties (временное управление, обратный выкуп, суд)'))
    # ВРЕМЕННОЕ УПРАВЛЕНИЕ ПО УКАЗУ (решение владельца 16 октября 2026):
    # не M&A — тип «Временное управление», покупателя и продавца нет
    # (`no_parties`), управляющий и собственник — в прозе карточки.
    custody_words = re.search(r'(?:во?|под)\s+временн\w+\s+управлени',
                              str(card.get('title') or ''), re.I)
    if custody_words and card.get('type') == 'M&A':
        out.append(('custody_type', 'передача во временное управление с типом «M&A» — нужен тип '
                    '«Временное управление» (собственник не меняется)'))
    if card.get('type') == 'Временное управление':
        named = [f for f in ('buyer', 'buyer_name', 'seller', 'seller_id') if has(card.get(f))]
        if named:
            out.append(('custody_parties', 'у временного управления нет покупателя и продавца: '
                        'очистите %s, управляющего и собственника — в прозу '
                        '(law.struct/eco.context)' % ', '.join(named)))
        # Заголовок не говорит, что указ «забрал» активы или компания их «лишилась»
        # (владелец, 6 ноября 2026: «Как указ что-то может забрать?» — Tarkett, «Каппа Рус»):
        # собственник не меняется, активы «переданы во временное управление».
        if CUSTODY_TAKEN.search(str(card.get('title') or '')):
            out.append(('custody_title_taken', 'заголовок временного управления говорит, что активы '
                        'забрали или компания их лишилась, а собственник не меняется — «переданы во '
                        'временное управление …»'))
        # Временное управление — только по указу президента (владелец, 6 ноября
        # 2026, «Островная»): собственник сам передал управление по конкурсу —
        # это «Передача в управление», со стороной «Управляющая компания».
        if not CUSTODY_DECREE.search(_custody_blob(card)):
            out.append(('custody_not_decree', 'временное управление без указа: если управление передал сам '
                        'собственник (по конкурсу, по договору) — тип «Передача в управление», управляющая '
                        'компания — в buyer'))
        if not has(card.get('no_parties')):
            out.append(('custody_no_parties', 'временное управление без no_parties — впишите «Временное '
                        'управление по указу, собственность не переходила — покупателя и продавца нет.»'))
    # ПЕРЕДАЧА В УПРАВЛЕНИЕ (решение владельца 6 ноября 2026): собственник сам
    # передает управление управляющей компании; собственность не переходит.
    # Управляющая компания — сторона карточки (`buyer` профилем или
    # `buyer_name`), продавца нет. Заголовок «X передана в управление Y».
    mgmt_words = MANAGEMENT_WORDS.search(str(card.get('title') or ''))
    if mgmt_words and card.get('type') == 'M&A':
        out.append(('management_type', 'передача в управление с типом «M&A» — нужен тип «Передача в '
                    'управление» (собственность не переходит)'))
    if card.get('type') == MANAGEMENT_TYPE:
        if not (has(card.get('buyer')) or has(card.get('buyer_name'))):
            out.append(('management_manager', 'у передачи в управление не названа управляющая компания — '
                        'поставьте ее в buyer (профиль) или buyer_name, она видна как «Управляющая компания»'))
        sold = [f for f in ('seller', 'seller_id') if has(card.get(f))]
        if sold:
            out.append(('management_seller', 'у передачи в управление нет продавца — собственность не '
                        'переходит: очистите %s, собственника — в прозу (law.struct)' % ', '.join(sold)))
        if not mgmt_words:
            out.append(('management_title', 'заголовок передачи в управление — «X передана в управление Y» '
                        '(pipeline/title_standard.py)'))
    # ПОЛЯ ИЗ ЗАКРЫТЫХ СПИСКОВ (11 ноября 2026): у «Адаманта»/Ginza (g1c060772)
    # в очереди стояло `date_basis: unknown`, приемка его пропустила, а тест базы
    # остановил выпуск сразу пяти постов на час. Проверка та же, что в
    # test_data.test_explicit_date_basis_and_stake_acquired_are_valid.
    if has(card.get('date_basis')):
        import deal_multiples as _dm
        if card['date_basis'] not in _dm.DATE_BASES:
            out.append(('date_basis_invalid', 'date_basis «%s» не из списка %s — поставьте верное значение '
                        'или снимите поле' % (card['date_basis'], ', '.join(_dm.DATE_BASES))))
    stake = card.get('stake_acquired')
    if stake is not None and not (isinstance(stake, (int, float)) and not isinstance(stake, bool) and 0 < stake <= 100):
        out.append(('stake_acquired_invalid', 'stake_acquired «%s» — нужно число процентов от 0 до 100, не текст' % (stake,)))
    # СТАНДАРТ ЗАГОЛОВКА (владелец одобрил 6 ноября 2026: «Заголовки ок»).
    # Глагол — по типу и статусу (pipeline/title_standard.py, RULES). Держит
    # ВСЕ, что еще не вышло постом, — по дате сделки отсекать нельзя: в тот же
    # день «Хогвартс» (сделка 5 ноября) и «Модный сезон» (30 октября) прошли
    # приемку с заголовками не по стандарту. Опубликованные (есть запись в
    # telegram_posts) переписываются в вычитке (routines/reread.md).
    if card.get('id') not in (base.get('telegram_posts') or {}):
        import title_standard
        if title_standard.verb_ok(card) is False:
            out.append(('title_standard', 'заголовок не по стандарту для «%s», статус «%s»: %s'
                        % (card.get('type'), card.get('status'),
                           title_standard.hint(card))))
        if title_standard.unnamed_buyer_title(card):
            out.append(('title_standard', 'покупатель не назван, а продавец известен — заголовок от '
                        'продавца: «Z продал [N%%] Y» (владелец и партнер, 19 ноября 2026; '
                        'pipeline/title_standard.py)'))
    # СЛУЖЕБНЫЙ ID КАРТОЧКИ В ТЕКСТЕ ДЛЯ ЧИТАТЕЛЯ (21 ноября 2026, FES retail
    # ge7003718: «(карточка gfa14411d)» в контексте дошло до кнопки владельца и
    # остановило публикацию на test_no_internal_card_id_in_reader_text).
    for path in ('extra', 'eco.share', 'eco.val', 'eco.target_fin', 'eco.fin', 'eco.rationale',
                 'eco.context', 'law.struct', 'law.terms', 'law.appr'):
        a, _, b = path.partition('.')
        v = card.get(a)
        v = (v or {}).get(b) if b else v
        m = re.search(r'\b[gc][0-9a-f]{8}\b', str(v or ''))
        if m:
            out.append(('internal_id', '%s: служебный номер карточки «%s» в тексте для читателя — '
                        'связь с другой сделкой пишется словами и датой' % (path, m.group(0))))
    # СУММА ОТ МИЛЛИАРДА — В МИЛЛИАРДАХ, ДОЛЯ В ЗАГОЛОВКЕ — ЧИСЛОМ (владелец, 10 ноября
    # 2026, VK/«Р7» g075e9738: «что это название? что это за цена?» — было «Холдинг VK
    # купил четверть акций «Р7»» и «2 500 млн ₽» после вычитки). Механика держит форму,
    # чтобы читатель не пропускал ее второй раз.
    for f, v in (('sum', card.get('sum')), ('eco.sum', (card.get('eco') or {}).get('sum'))):
        if isinstance(v, str) and SUM_THOUSANDS_MLN.search(v):
            out.append(('sum_format', '%s «%s»: сумма от миллиарда пишется в миллиардах — '
                        '«2,5 млрд ₽», а не «2 500 млн ₽» (docs/card_money.md)' % (f, v)))
    if WORD_SHARE_TITLE.search(str(card.get('title') or '')):
        out.append(('title_word_share', 'доля в заголовке словом («четверть», «половина», «треть») — '
                    'пишется числом из поля доли и без родового слова перед именем: «купил 25% «Р7»», '
                    '«50% Finn Flare выставлены на продажу», а не «половина сети одежды Finn Flare» '
                    '(docs/card_title.md)'))
    for role, (text_field, id_field) in ROLES.items():
        text = card.get(text_field)
        linked = card.get(id_field) or (role == 'target' and card.get('asset_id'))
        if has(text) and not linked and role not in waived:
            out.append(('party_unlinked:' + role, '%s «%s» — текстом, без профиля' % (role, text)))
    # ЗАГОЛОВОК НЕ СПИСЫВАЕТСЯ С ИЗДАНИЯ (владелец, 28 октября 2026, Baggins
    # Coffee: «как так вышло, что название дословно списано с коммерсанта? Мы же
    # пересказываем и переделываем, чтобы не обвинили в краже»). Карточка
    # рождается с заголовком новости, переписать его обязан собирающий — а
    # механической проверки не было. Сверяем с заголовком сырья и заголовками
    # источников карточки по адресу: совпадение или почти совпадение слов — отказ.
    # ОДИН ИСТОЧНИК — ТОЛЬКО ПОСЛЕ ПОИСКА (владелец, 3 ноября 2026,
    # «Концентрация»: «там источник только mergers.ru… мы же только сегодня
    # обсуждали, как можно глубже искать»). У сделки нашлись сообщение
    # консультанта (Buzko Legal), abn.agency и разбор канала — поиск не делали.
    # Одна ссылка проходит, только если в `accepted_notes.searched` перечислено
    # не меньше пяти мест, где искали еще (READING_BRIEF.md, «ПЕРВОИСТОЧНИКИ»).
    # ИЗДАНИЕ, ПРИЗНАННОЕ В РФ НЕЖЕЛАТЕЛЬНЫМ, — НЕ ИСТОЧНИК (4 ноября 2026,
    # Артем: «мы же убирали везде»). Список — source_names.UNDESIRABLE_HOSTS.
    from pipeline.source_names import is_undesirable
    banned = [u for _l, u in (card.get('src') or []) + (card.get('discovery_src') or []) if u and is_undesirable(u)]
    if banned:
        out.append(('undesirable_source', 'источник — издание, признанное в РФ нежелательным (%s): уберите ссылку '
                    'и найдите то же в другом источнике' % ', '.join(sorted(set(banned)))))
    outlets = {re.sub(r'^www\.', '', re.sub(r'^https?://', '', str(u)).split('/')[0])
               for _l, u in (card.get('src') or []) if u}
    searched = notes.get('searched') or []
    if len(outlets) < 2 and len(searched) < 5:
        out.append(('one_source', 'у карточки один источник (%s), а где еще искали — не записано: найдите '
                    'остальные (сообщения сторон и консультантов, раскрытие, отраслевые издания, '
                    'Telegram-каналы сторон) или перечислите не меньше пяти мест поиска в '
                    'accepted_notes.searched' % (', '.join(sorted(outlets)) or 'нет ссылок')))
    copied = title_copied_from(card, records)
    if copied:
        out.append(('title_copied', 'заголовок повторяет заголовок источника «%s» — перепишите своими словами: '
                    'другая конструкция фразы, не перестановка слов (docs/card_parties.md)' % copied[:90]))
    for m in BARE_SURNAME_RE.finditer(str(card.get('title') or '')):
        before = str(card.get('title'))[:m.start(1)].split()
        prev = before[-1] if before else ''
        if not (prev[:1].isupper() and FIRST_NAME_ENDINGS.search(prev)):
            out.append(('bare_surname', 'в заголовке фамилия без имени: «%s» — назовите человека по '
                        'имени и фамилии (имя — из источника)' % m.group(1)))
    for f in ('title', 'asset', 'buyer_name', 'seller'):
        if '"' in str(card.get(f) or ''):
            out.append(('straight_quotes:' + f, 'прямые кавычки в %s' % f))
    for f in PROSE_FIELDS:
        v = _text(card, f)
        if not has(v):
            continue
        p = proofread.press_attribution(v)
        if p:
            out.append(('press:' + f, 'пресс-язык в %s: %s' % (f, p)))
    rationale = _text(card, 'eco.rationale')
    if has(rationale):
        first = (format_post._sentences(rationale) or [''])[0]
        if format_post.NOT_A_MOTIVE.search(first):
            out.append(('why', '«Цель сделки» начинается с оценки рынка, а не с мотива'))
        if rationale[:1].islower() or WHY_DANGLING_RE.match(rationale):
            out.append(('why_fragment', '«Цель сделки» начинается с обрывка или отсылки к тексту, '
                        'которого в карточке нет: %r — нужна самостоятельная фраза' % rationale[:50]))
    for fa, fb in DUPLICATE_PAIRS:
        va, vb = _text(card, fa), _text(card, fb)
        if has(va) and has(vb) and review.flat(str(va)) == review.flat(str(vb)):
            code = 'why_dup' if (fa, fb) == ('eco.rationale', 'extra') else 'duplicate_text:%s=%s' % (fa, fb)
            out.append((code, '«%s» дословно повторяет «%s»' % (fa, fb)))
    # Почти дословный повтор двух полей (28 октября 2026, gf31c1d53: «Дополнительно»
    # пересказывало «Цель сделки» теми же словами) — DUPLICATE_PAIRS ловит только
    # буквальное совпадение.
    for fa, fb in DUPLICATE_PAIRS:
        va, vb = _text(card, fa), _text(card, fb)
        if has(va) and has(vb) and review.flat(str(va)) != review.flat(str(vb)):
            wa, wb = set(re.findall(r'[а-яa-z0-9]{4,}', str(va).lower())), set(re.findall(r'[а-яa-z0-9]{4,}', str(vb).lower()))
            if len(wa) >= 8 and len(wb) >= 8 and len(wa & wb) / min(len(wa), len(wb)) >= 0.7:
                out.append(('near_dup:%s=%s' % (fa, fb), '«%s» почти повторяет «%s» (%d%% общих слов) — одно из полей лишнее'
                            % (fa, fb, 100 * len(wa & wb) // min(len(wa), len(wb)))))
    for f, v in _scannable_texts(card):
        if re.search('[ёЁ]', v):
            out.append(('yo_letter:' + f, 'буква «е» в %s — база без «е» (владелец, 27 октября 2026)' % f))
        if TADVISER_MARKUP_RE.search(v):
            out.append(('tadviser_markup:' + f,
                        'служебная вики-разметка источника (TAdviser) просочилась в %s: %r' % (f, v[:80])))
        if TRAILING_CUTOFF_RE.search(v.rstrip()):
            out.append(('truncated:' + f, 'текст обрывается многоточием на середине в %s: %r' % (f, v[-60:])))
        if DOUBLE_PERIOD_RE.search(v):
            out.append(('double_period:' + f, 'две точки подряд в %s: %r — опечатка источника, '
                        'переносится без нее' % (f, DOUBLE_PERIOD_RE.search(v).group())))
    # Дословность и прямая речь — одна политика (`pipeline/verbatim_check.py`,
    # 31 октября 2026): цепочка обычных слов с одной заменой — `verbatim:<поле>`,
    # скелет предложения — `near_copy:<поле>`, чужие слова в кавычках без
    # говорящего и без издания — `quote:<поле>` (цитата с автором — не находка).
    from pipeline import verbatim_check
    for fnd in verbatim_findings(card):
        code = {'verbatim_run': 'verbatim', 'near_copy': 'near_copy', 'quote_without_source': 'quote',
                'quote_altered': 'quote_altered'}[fnd.kind]
        out.append((code + ':' + fnd.field, verbatim_check.describe(fnd)))
    for f, v in _scannable_texts(card):
        m = STIFF_RE.search(v)
        if m:
            out.append(('stiff:' + f, 'в %s казенный оборот «%s» — сказать, как сказал бы человек' % (f, m.group(0))))
    if not any(str(s[1]).startswith('http') for s in card.get('src') or [] if len(s) > 1):
        out.append(('source', 'ни одной http-ссылки в источниках'))
    for c in coverage(card):
        if c['url'] not in waived_sources:
            out.append(('coverage:' + c['url'],
                        'публикация об этой сделке не прочитана: %s — %s' % (c['url'], c.get('title'))))
    known = registry_ids(registry)
    for role, (_tf, idf) in ROLES.items():
        cid = card.get(idf) or (role == 'target' and card.get('asset_id'))
        if cid and cid not in known and role not in waived_inn:
            out.append(('inn_missing:' + role,
                        '%s «%s» — юрлицо не установлено: в реестре ИНН нет ни строки'
                        % (role, comps.get(cid, {}).get('name') or cid)))
    tf = _text(card, 'eco.target_fin')
    if has(tf) and not re.search(r'\d', str(tf)):
        out.append(('target_fin_prose',
                    '«Финансы покупаемой компании» без единого числа — это описание, а не показатели'))
    if card.get('type') == 'Продажа с торгов' and not (card.get('seller') or card.get('seller_id')) \
            and 'seller' not in waived:
        out.append(('auction_seller', 'у продажи с торгов продавец назван всегда — здесь его нет'))
    # ПРОДАВЕЦ НЕ НАЗВАН — ЗНАЧИТ, ИСКАТЬ ВЛАДЕЛЬЦА (владелец, 14 октября 2026,
    # «Соликамскбумпром»: «почему этого сразу не было сделано? мы же обогащаем
    # карту перед черновиком»). Поиск притока ищет статьи О СДЕЛКЕ, а кто
    # владеет предметом, пишут в других статьях — о банкротстве, о наследстве,
    # в реестре. Пусто в продавце у новой покупки — находка, пока читатель не
    # нашел владельца (ООО — история участников ЕГРЮЛ, АО — акционеры по
    # прессе и раскрытию; `docs/card_parties.md`) или не записал в
    # `no_profile.seller`, где искал и почему продавца нет.
    # Владелец в тот же день: «если в карте нет продавца и покупателя или
    # непонятен таргет — их нужно искать обязательно». Покупатель — у покупки,
    # инвестиции и завершенных торгов (у объявленных торгов его еще нет).
    # Пояснение «реестры закрыты» не снимает находку, если предмет — ООО/АО, а
    # история участников ЕГРЮЛ (datanewton, без ключа) не проверена: 15 октября
    # 2026 Nomi/«Гельтек» ушел к владельцу с «продавец не раскрыт» после
    # попыток rusprofile/list-org/checko — они отсюда закрыты, datanewton нет.
    # 19 октября 2026 («Стаксель», VEON/Perfectum) находка молчала дважды:
    # «ООО «СиЭс Технологии»» стояло в заметке этапа, а не в `asset`/`title`
    # (предмет записан описанием «разработчик PLM-платформы»), а у
    # иностранного предмета проверять было нечего — datanewton не про него.
    # Теперь юрлицо узнается и по прозе карточки, и по строке реестра ИНН у
    # профиля предмета (кроме АО: акционеров ЕГРЮЛ не показывает);
    # иностранному предмету нужен реестр его страны.
    seller_note = str((waived or {}).get('seller') or '')
    target_cid = card.get('target') or card.get('asset_id')
    asset_is_company = re.search(r'\b(?:ООО|АО|ПАО|ЗАО|НАО)\b', ' '.join(
        str(card.get(k) or '') for k in ('asset', 'title', 'extra')) + ' ' + ' '.join(
        str(_text(card, f) or '') for f in ('eco.share', 'eco.context', 'law.struct')) + ' ' + ' '.join(
        str(e.get('note') or '') for e in card.get('events') or [] if isinstance(e, dict))) \
        or (target_cid and target_cid in known and not re.search(
            r'\b(?:МК)?(?:П|З|Н)?АО\b', str(comps.get(target_cid, {}).get('name') or '')))
    foreign_target = re.search(r'иностран', str(inn_why.get('target') or ''), re.I)
    if seller_note and foreign_target:
        if not re.search(r'реестр|ЕГРПО|regist|orginfo|opencorporates|companies house', seller_note, re.I):
            out.append(('seller_registry_unchecked',
                        'предмет — иностранная компания, а реестр ее страны не проверен: кто сейчас '
                        'владеет предметом, показывает реестр страны (часто — через местную прессу, '
                        'которая его цитирует) и раскрытие покупателя (6-K/20-F, годовой отчет); '
                        'покупка 100% — это покупка у всех нынешних участников'))
    elif seller_note and asset_is_company and not re.search(r'datanewton|api-?фнс|fns_owners|истори[яи] участник', seller_note, re.I):
        out.append(('seller_registry_unchecked',
                    'предмет — юрлицо, а история участников ЕГРЮЛ не проверена: '
                    'python3 pipeline/fns_owners.py <ИНН|ОГРН> (наш API-ФНС; ИНН по имени — --find "<имя>"; '
                    'сторонние сайты для реестра не используются, владелец 2 декабря 2026)'))
    # ИСТОРИЯ УЧАСТНИКОВ — ПРИ СОЗДАНИИ КАЖДОЙ КАРТОЧКИ С РОССИЙСКИМ ООО, А НЕ ТОЛЬКО
    # КОГДА ПРОДАВЦА НЕТ (владелец, 18 ноября 2026: «реестр сразу проверяется… стандарт
    # заголовка и историю собственников нужно при создании карты проверять»). Вычитка
    # 18 ноября нашла у новых карточек неверных продавцов (Prisma, Таганрог), дату и
    # покупателя («Мантсинен»): продавец был взят из статьи, и реестр не открывали.
    # Читатель записывает в `checked.registry_owners`, что показала история участников:
    # кто владел, когда сменился, вход через капитал или продажа доли.
    llc_text = ' '.join(str(card.get(k) or '') for k in ('asset', 'title')) + ' ' + ' '.join(
        str(_text(card, f) or '') for f in ('eco.share', 'law.struct'))
    target_legal = str((comps.get(target_cid) or {}).get('legal_short') or (comps.get(target_cid) or {}).get('legal_name') or '') \
        if target_cid else ''
    if not foreign_target and (re.search(r'\bООО\b', llc_text) or target_legal.startswith('ООО')) \
            and 'registry_owners' not in checked:
        out.append(('registry_owners_unchecked',
                    'предмет — российское ООО: история участников ЕГРЮЛ проверяется у каждой новой карточки, '
                    'даже если продавец назван в статье — python3 pipeline/fns_owners.py <ИНН|ОГРН> '
                    '(наш API-ФНС); что показал реестр (кто владел, дата записи, '
                    'продажа доли или вход через капитал) — в checked.registry_owners'))
    # РАСКРЫТИЕ — У КАЖДОЙ НОВОЙ КАРТОЧКИ С АКЦИОНЕРНЫМ ОБЩЕСТВОМ (владелец, 29 декабря
    # 2026, Selectel: «нельзя чтобы собирались бедные сделки»): у ООО владельцев показывает
    # реестр, у АО — только сообщения о существенных фактах. «e-disclosure закрыт» — не ответ:
    # те же сообщения открыто отдает лента ПРАЙМ (disclosure.py).
    issuers = disclosure_parties(card, comps)
    note = str((checked_notes or {}).get('disclosure') or '')
    if issuers and not (disclosure.NOTE_SOURCE.search(note) and '<впишите' not in note):
        out.append(('disclosure_unchecked',
                    'сторона сделки — акционерное общество (%s), а сообщения о существенных фактах не прочитаны: '
                    'python3 pipeline/ingest/disclosure.py --card %s — продавец, доля, цена и день сделки часто '
                    'только там; что нашли — в карточку с этим источником, итог — в checked.disclosure '
                    '(строку печатает скрипт)' % (', '.join(issuers), card.get('id'))))
    if card.get('type') == 'M&A' and not (card.get('seller') or card.get('seller_id')) \
            and 'seller' not in waived:
        out.append(('seller_search', 'продавец не назван: найдите, кто владел предметом до сделки '
                                     '(реестр, раскрытие, статьи о компании, а не только о сделке), '
                                     'или запишите, где искали и почему продавца нет'))
    buyer_expected = card.get('type') in ('M&A', 'Инвестиция') or (
        card.get('type') == 'Продажа с торгов' and card.get('status') == 'Закрыта')
    if buyer_expected and not (card.get('buyer') or card.get('buyer_name')) and 'buyer' not in waived:
        out.append(('buyer_search', 'покупатель не назван: найдите его (итоги торгов, реестр — у кого '
                                    'теперь доля, раскрытие покупателя, другие издания) или запишите, '
                                    'где искали и почему его нет'))
    # Аудит 12 сентября 2026 — четыре класса, найденные владельцем на живых
    # карточках (БКС/«Форштадт», S8/«Аквариус», Мать и дитя/«Инвитро»,
    # Dogma/ПИК), теперь проверяются механически у КАЖДОЙ новой карточки, а
    # не только у тех, что владелец успел открыть сам.
    target_id = card.get('target') or card.get('asset_id')
    seller_id = card.get('seller_id')
    if seller_id and target_id and seller_id == target_id and 'seller' not in waived:
        out.append(('self_sale', 'продавец и предмет — один и тот же профиль (%s): похоже на cash-in '
                    '(допэмиссия/инвестиция) под неверным типом сделки, а не на продажу'
                    % (comps.get(seller_id, {}).get('name') or seller_id)))
    # Аудит 13 сентября 2026, сквозной паттерн №1: поле «Форма расчетов»
    # (eco.fin) систематически несло выручку и прибыль ПОКУПАТЕЛЯ вместо
    # ответа на вопрос «чем и как платили». Замер по базе: поле заполнено у
    # 122 карточек, отчетность без единого слова об оплате стояла у 16.
    fin_text = ((card.get('eco') or {}).get('fin') or '').strip()
    if placeholders.has(fin_text) and not FIN_IS_PAYMENT.search(fin_text) \
            and FIN_IS_BUSINESS.search(fin_text) and not FIN_IS_REPORTING.match(fin_text):
        out.append(('fin_is_business',
                    '«Форма расчетов» рассказывает о бизнесе, а не о том, чем платили: %r. '
                    'Описание компании — в профиль или «Контекст», показатели — в '
                    '«Показатели»' % fin_text[:70]))
    # СП: тип «Создание СП» и оба участника профилями (docs/card_status_dates.md,
    # docs/card_parties.md) — иначе сайт и пост показывают покупку (Яндекс/VK).
    is_jv = card.get('kind') == 'jv' or format_post._kind_from_type(card.get('type')) == 'jv'
    if is_jv and card.get('type') != 'Создание СП':
        out.append(('jv_type', 'совместное предприятие с типом %r — нужен тип «Создание СП»' % card.get('type')))
    if is_jv and not (card.get('buyer') and card.get('target')):
        out.append(('jv_participants', 'у СП оба участника — профилями в buyer и target '
                    '(учредители, а не вносимые бизнесы); сейчас: %r, %r'
                    % (card.get('buyer'), card.get('target'))))
    if fin_text and FIN_IS_REPORTING.match(fin_text) and not FIN_IS_PAYMENT.search(fin_text):
        out.append(('fin_is_reporting',
                    '«Форма расчетов» отвечает не на свой вопрос: %r — это отчетность, '
                    'а не то, чем платили. Показатели покупателя — в «Историю и '
                    'окружение», покупаемой компании — в «Финансы покупаемой компании»'
                    % fin_text[:70]))
    # Аудит 13 сентября 2026, подкласс ROLE_WRONG: на IPO компания не покупает
    # сама себя. Из 40 карточек об IPO у 20 эмитент стоял покупателем, у 19 —
    # предметом сделки, как и должно быть: на бирже покупателей тысячи, назвать
    # одного нельзя. Починено 20 сентября (fix_audit_ipo_issuer_2026_09_20.py),
    # а этот признак не дает дефекту вернуться с новой карточкой.
    # Слово «фонд» в заголовке выводит карточку из-под признака: там покупателем
    # стоит не эмитент, а фонд-инвестор («Суточно.ру» привлекло инвестиции
    # pre-IPO фондов «ВИМ Инвестиции») либо создатель фонда («Финам» создает
    # Pre-IPO фонд). Оба случая прочитаны, и без этой оговорки признак давал бы
    # на живой базе два ложных срабатывания из сорока.
    if (card.get('type') or '') == 'IPO' and card.get('buyer') and not target_id \
            and 'фонд' not in (card.get('title') or '').lower() \
            and 'buyer' not in waived:
        out.append(('ipo_issuer_as_buyer',
                    'тип сделки IPO, а компания «%s» стоит покупателем: на размещении '
                    'она предмет сделки, покупателей же тысячи и назвать одного нельзя'
                    % (comps.get(card['buyer'], {}).get('name') or card['buyer'])))
    asset_text = (comps.get(target_id, {}).get('name') if target_id else None) or card.get('asset')
    is_lot = bool(comps.get(target_id, {}).get('lot')) if target_id else False
    if has(asset_text) and not is_lot and not PARTY_IN_ASSET_NAME_EXEMPT.search(str(asset_text)):
        for role, role_text in (('seller', card.get('seller')), ('buyer', card.get('buyer_name'))):
            if has(role_text) and role not in waived_names and _party_name_inside(role_text, asset_text):
                out.append(('party_in_asset_name:' + role,
                            'имя стороны «%s» — внутри имени предмета «%s» (см. Dogma/ПИК: имя '
                            'продавца должно стоять в %s, а не в имени профиля предмета)'
                            % (role_text, asset_text, role)))
    # Аудит 13 сентября 2026: `check_answer()` уже проверяет описание-вместо-
    # имени для НОВОГО профиля, который читатель создает этим же ответом
    # (`review.ASSET_IS_A_DESCRIPTION.search(name)`), но не для профиля, УЖЕ
    # существующего в базе, на который читатель просто ссылается — а именно
    # так родился класс ASSET_IS_DESCRIPTION у 14 из 21 карточек аудита
    # (профиль создан раньше, задолго до приемки, другим путем). Тот же
    # доверенный регэксп, примененный к уже привязанному имени: измерено на
    # живой базе 13 сентября — 0 существующих профилей ему соответствуют, то
    # есть находка появится только у НОВОГО совпадения, а не как шум сейчас.
    for role, (_tf, idf) in ROLES.items():
        cid = card.get(idf) or (role == 'target' and card.get('asset_id'))
        name = comps.get(cid, {}).get('name') if cid else None
        if name and role not in waived_names and review.ASSET_IS_A_DESCRIPTION.search(name):
            out.append(('profile_name_is_description:' + role,
                        '%s — профиль %r уже в базе, но имя — описание, а не имя компании; переименование '
                        'профиля — отдельный скрипт, не эта карточка (см. `name_ok`, если сейчас не до этого)'
                        % (role, name)))
    # То же самое для ОПИСАНИЯ уже привязанного профиля. `check_answer()`
    # проверяет описание только у профиля, который читатель создает этим же
    # ответом; профиль, созданный раньше другим путем, не проверял никто — и
    # 22 сентября 2026 владелец увидел в проекте поста «ВИМ Сбережения —
    # Управляющая компания фонда … (подтверждено чтением источника
    # mergers.ru)»: профиль написан кампанией #122 13 сентября, карточка
    # привязалась к нему сегодня, пост напечатал описание дословно. Правило
    # здесь УЖЕ мягче, чем для нового профиля (`source_note`, а не
    # `press_attribution`): слово «издание» законно стоит у РБК и Rusbase.
    for role, (_tf, idf) in ROLES.items():
        cid = card.get(idf) or (role == 'target' and card.get('asset_id'))
        desc = str(comps.get(cid, {}).get('desc') or '') if cid else ''
        for rule, frag in proofread.source_note(desc):
            out.append(('profile_desc_source_note:' + role,
                        '%s — в описании профиля %r пометка о том, где мы это прочитали: «%s» (%s); '
                        'ее увидит подписчик в посте' % (role, comps.get(cid, {}).get('name'), frag, rule)))
    # Та же проверка, что `test_source_label_matches_the_link` держит для
    # всей базы (урок 9 сентября: подпись «@dealsma» на ссылке в
    # torgi.gov) — здесь раньше, до того как карточка вообще попадет в базу.
    for item in card.get('src') or []:
        if not (isinstance(item, list) and len(item) >= 2):
            continue
        label, url = str(item[0]), str(item[1])
        if not url.startswith('http'):
            continue
        host = source_names.host_of(url)
        if source_names.label_promises_telegram(label) and not host.endswith(('t.me', 'telegram.me')):
            out.append(('source_telegram_mismatch',
                        'подпись «%s» обещает Telegram, а ссылка ведет на %s' % (label, host)))
    top_sum, eco_sum = card.get('sum'), (card.get('eco') or {}).get('sum')
    if has(top_sum) and has(eco_sum) \
            and normalize_sum.normalize_full(str(top_sum)) != normalize_sum.normalize_full(str(eco_sum)):
        out.append(('sum_fields_differ', 'sum %r ≠ eco.sum %r — одна и та же цена должна совпадать в обоих полях'
                    % (top_sum, eco_sum)))
    # Число в одной вкладке и пусто в другой — та же болезнь («Агропромкредит»,
    # 27 октября 2026: «Обзор» — «Не раскрыта», «Экономист» — 1,427 млрд ₽).
    elif has(eco_sum) and not has(top_sum) and re.match(r'\s*(?:≈|~|более|около|не менее|свыше|до)?\s*\d', str(eco_sum), re.I):
        out.append(('sum_fields_differ', 'eco.sum %r назван, а sum пуст — «Обзор» покажет «Не раскрыта»' % eco_sum))
    # ОТРАСЛЬ — РЕШЕНИЕ ЧИТАТЕЛЯ, НЕ СЛОВАРЯ (владелец, 2 ноября 2026, Главпочтамт):
    # карточка с «Не определена» не принимается. Читатель ставит отрасль в
    # ответе (`industry: {value, why}`) — без цитаты и без словаря: отрасль
    # не факт из статьи, а классификация по предмету сделки (docs/card_parties.md).
    if card.get('ind') in (None, '', 'Не определена'):
        out.append(('industry_undefined', 'отрасль не определена — назовите ее в ответе '
                    '(industry: {"value": "<из списка>", "why": "<по предмету сделки>"}); '
                    'без отрасли пост о недвижимости уйдет в основной канал'))
    # ПРЕДМЕТ СДЕЛКИ — ДОЛЯ В КОНКРЕТНОМ ОБЩЕСТВЕ (владелец, 2 ноября 2026,
    # ПармаВуд: «мы же договорились писать столько-то доли в конкретной
    # компании: 100% доли в ООО «ПармаВуд» или 56% акций в АО»). У покупки
    # общества `eco.share` начинается с доли и называет общество с формой.
    comps_ = base.get('companies') or {}
    tgt = comps_.get(card.get('target') or '') or {}
    share_v = str((card.get('eco') or {}).get('share') or '')
    # Профиля предмета нет (ИНН не нашли), но общество названо в тексте предмета — правило то же:
    # 12 ноября 2026 карточка ВТС прошла приемку с «Доля: —» и описанием вместо предмета,
    # потому что проверка смотрела только на профиль.
    named = tgt.get('legal_short') or (LEGAL_NAME_HEAD.search(str(card.get('asset') or '')) and str(card.get('asset')).split(' — ')[0].strip())
    if card.get('type') == 'M&A' and named and not has(share_v) and not tgt.get('legal_short') \
            and 'share_form' not in checked and 'share_missing' not in checked:
        out.append(('share_missing', 'предмет не записан долей в обществе (eco.share пуст): «100%% доли в %s»; '
                    'размер не назван — «Доля в %s»' % (named, named)))
    gap = share_gap(card) if 'share_gap' not in checked else None
    if gap:
        out.append(('share_gap', '«Как устроена сделка»: продавцы вышли из капитала полностью, но им '
                    'принадлежало %s%%, а покупатели получили %s%% — доли в одной базе (все акции или '
                    'голосующие) обязаны сойтись; разрыв объясните в тексте («кому перешли остальные '
                    'акции, не раскрыто») или подтвердите в accepted_notes.checked.share_gap'
                    % (str(gap[0]).replace('.', ','), str(gap[1]).replace('.', ','))))
    # Доля записана, но не по форме, а профиля у предмета нет («51% ООО «X»» без «доли в»):
    # проверка смотрела только на профиль (m053, 12 ноября 2026: ga2e9c5b1, ga8cb5cab).
    if card.get('type') == 'M&A' and named and not tgt.get('legal_short') and has(share_v) \
            and not SHARE_FORM_RE.match(share_v) and 'share_form' not in checked:
        out.append(('share_form', 'eco.share %r — предмет пишется долей в обществе: «100%% доли в %s» '
                    '(размер не назван — «Доля в %s»), описание — в контекст' % (share_v[:80], named, named)))
    if card.get('type') == 'M&A' and tgt.get('legal_short') and has(share_v) \
            and not SHARE_FORM_RE.match(share_v) and 'share_form' not in checked:
        out.append(('share_form', 'eco.share %r — предмет пишется долей в обществе: «100%% доли в %s» '
                    '(несколько ООО — «долей в ООО «А» и ООО «Б»», АО — «N%% акций АО «X»»), описание — в контекст'
                    % (share_v[:80], tgt['legal_short'])))
    # ОБЩЕСТВО ИЗ «ПРЕДМЕТА / ДОЛИ» ОБЯЗАНО ДОЙТИ ДО ПОСТА (владелец, 13 декабря 2026, Finn Flare
    # g11d3ff3a: «если ты нашел, что за ООО или АО продается, почему это в предмете не написано?
    # Мы договаривались»). eco.share называл оба общества, а пост печатал «Предмет: Finn Flare»:
    # сборка строки брала запись доли только короче 100 знаков и с цифры, и никто этого не видел.
    # Проверка ГОТОВОГО поста — тем же модулем, что его собирает (deal_lines, ревизия 14 декабря
    # 2026). Раньше условие было уже правила сборки (72 карточки из 80 не проверялись), а сбой
    # сборки молча выключал проверку: теперь сбой — сам по себе находка.
    if not card.get('post_override'):
        try:
            post_html = format_post.render(card, comps_)
        except Exception as e:                                  # noqa: BLE001
            post_html = None
            out.append(('post_broken', 'пост не собирается: %s: %s' % (type(e).__name__, e)))
        if post_html is not None:
            import deal_lines
            jv_ = format_post.deal_kind(card) == 'jv'
            for code, text in (deal_lines.post_line_problems(card, post_html, jv=jv_)
                               + deal_lines.field_problems(card)
                               + deal_lines.field_questions(card, post_html, jv=jv_)):
                if code not in checked:
                    out.append((code, text))
    # СТОРОНЫ С ПРАВОВОЙ ФОРМОЙ (владелец, 2 ноября 2026: «тремя разными
    # способами написаны стороны»): у российского юрлица с ИНН в реестре —
    # `legal_short` профиля (pipeline/party_legal_names.py).
    reg_ids = {r.get('company_id') for r in (fns_registry.REGISTRY if registry is None else registry)
               if r.get('decision') == 'confirmed' and r.get('inn')}
    for role in ('buyer', 'seller_id', 'target'):
        cid = card.get(role)
        if cid and cid in comps_ and cid in reg_ids and not comps_[cid].get('legal_short') \
                and not SINGLE_LEGAL.match(str(comps_[cid].get('name') or '')):
            out.append(('party_legal_form:' + role, 'у стороны «%s» нет имени с правовой формой (legal_short) — '
                        'python3 pipeline/party_legal_names.py %s' % (comps_[cid].get('name'), card.get('id'))))
    # РАЗГОВОРНЫЕ И ЖЕЛТЫЕ СЛОВА (владелец, 2 ноября 2026: «в минусе» —
    # слишком разговорно; «теряет деньги» — желтушно; «сам» — зачем?;
    # «не раскрываются в силу обязательств» — если не раскрываются, не писать).
    for field in PROSE_CHECK_FIELDS:
        v = _text(card, field)
        m = plain_words(str(v)) if has(v) else None
        if m:
            out.append(('plain_words:' + field, 'в %s «%s» — разговорно, оценочно или пусто; написать фактом '
                        '(«по отчетности компания убыточна несколько лет»), пустое — снять' % (field, m.group(0))))
    # ДАТА НА 15-Е БЕЗ ОСНОВАНИЯ (вычитка 2 ноября 2026: X5/ВКТ — 15 мая при
    # «4 мая» во всех статьях, Cosmos — 15 июня без источника; в базе 58 таких).
    # Пятнадцатое — след старой заглушки «середина месяца». Читатель называет,
    # откуда день (`date_basis`), или ставит настоящую дату.
    if re.match(r'\d{4}-\d{2}-15$', str(card.get('date') or '')) and not has(card.get('date_basis')):
        out.append(('date_unbased', 'дата %s — 15-е число без основания (date_basis): назовите, откуда день, '
                    'или поставьте дату из статьи (docs/card_status_dates.md#Дата)' % card.get('date')))
    # АДВОКАТ СТОРОНЫ СПОРА — НЕ КОНСУЛЬТАНТ СДЕЛКИ (CarPrice/Ростех, 2 ноября
    # 2026: адвокат ответчика стояла в «Команде сделки», docs/card_parties.md).
    adv = str((card.get('law') or {}).get('adv') or '')
    if has(adv) and LITIGATION_LAWYER_RE.search(adv):
        out.append(('adviser_not_deal', 'в консультантах сделки — защитник стороны спора: %r; '
                    'это проза (eco.context), а не «Команда сделки»' % adv[:120]))
    if card.get('status') in ('Закрыта', 'Не состоялась'):
        for field in STALE_STATEMENT_FIELDS:
            if field in waived_stale:
                continue
            v = _text(card, field)
            if has(v) and STALE_STATEMENT_RE.search(str(v)):
                out.append(('stale_statement:' + field,
                            'денай или неснятая гипотеза о механике сделки в %s при статусе «%s»: %r'
                            % (field, card.get('status'), str(v)[:120])))
    # Допэмиссия как «этап» продажи в карточке M&A — другая сделка, а не часть этой.
    if card.get('type') in CASH_IN_STAGE_TYPES:
        for field in STALE_STATEMENT_FIELDS:
            if field in waived_stale:
                continue
            v = _text(card, field)
            m = CASH_IN_STAGE_RE.search(str(v)) if has(v) else None
            if m:
                out.append(('stale_statement:' + field,
                            'допэмиссия (деньги в саму компанию) названа этапом продажи в %s: %r — это отдельная сделка; '
                            'если допэмиссия законно часть этой сделки, скажите причиной (stale_ok)'
                            % (field, str(v)[max(0, m.start() - 40):m.end() + 40])))
    # КОРОТКАЯ ПРОВЕРКА 9 НОЯБРЯ 2026 (known_issues/card.md, «Короткая проверка
    # 9 ноября»): ошибки по существу у карточек, прошедших приемку. Каждая
    # находка снимается правкой поля или причиной в `accepted_notes.checked`
    # ({код: почему это не ошибка}) — читатель ответил, а не промолчал.
    for code, text in marathon_findings(card, comps):
        if code not in checked:
            out.append((code, text))
    for code, text in new_source_findings(card, comps, waived, records):
        if code not in checked:
            out.append((code, text))
    # КАРТОЧКА-ДВОЙНИК (13 ноября 2026, «К+» / «Комфорт» и «Библио-Глобус»): новая
    # карточка о сделке, которая уже есть в базе, до владельца не идет. Сочетания
    # признаков и замер — card_twin.py; очередь сверяет показ (send_drafts).
    if card_twin.CODE not in checked:
        twin = card_twin.twins(card, base)
        if twin:
            out.append((card_twin.CODE, card_twin.finding_text(twin)))
    # Карточка без поста (`no_post`: исторические сделки, сводимые партией)
    # в канал не уходит — проверять строку поста у нее нечего.
    try:
        text = '' if card.get('no_post') else format_post.render(card, base.get('companies') or {})
        for p in (check_post.check(text) if text else []):
            out.append(('post', 'пост: %s' % p))
    except Exception as e:  # пост, который не собирается, — тоже находка
        out.append(('post', 'пост не собирается: %s' % e))
    return out


# ---------------------------------------------------------------------------
# Досье для читателя

def candidates(name, base, limit=5):
    """Профили, похожие на имя: по ключу близнецов и по вхождению слов."""
    if not has(name):
        return []
    comps = base['companies']
    key = link_parties.company_key(name)
    out = [(cid, c['name'], 'тот же ключ') for cid, c in comps.items()
           if len(key) >= 3 and link_parties.company_key(c.get('name')) == key]
    words = [w for w in re.findall(r'[A-Za-zА-Яа-яЁё0-9-]{4,}', name.lower())
             if w not in ('ооо', 'зао', 'пао', 'акции', 'доля', 'компания', 'группа', 'холдинг')]
    for cid, c in comps.items():
        low = (c.get('name') or '').lower()
        if any(w in low for w in words) and all(cid != o[0] for o in out):
            out.append((cid, c['name'], 'по слову'))
        if len(out) >= limit:
            break
    return out


def cached_text_available(url):
    if not os.path.isdir(RAW_DIR):
        return False
    for name in os.listdir(RAW_DIR):
        if not name.endswith('-articles.jsonl'):
            continue
        with open(os.path.join(RAW_DIR, name), encoding='utf-8') as f:
            for line in f:
                if url in line:
                    return True
    return False


def dossier(card, base):
    comps = base.get('companies') or {}
    lines = ['=' * 78, '%s  %s  %s' % (card['id'], card.get('date'), card.get('status')),
             'Заголовок: %s' % card.get('title'),
             'Тип: %s · Отрасль: %s · Сумма: %s' % (card.get('type'), card.get('ind'), card.get('sum'))]
    for role, (tf, idf) in ROLES.items():
        ref = card.get(idf) or (role == 'target' and card.get('asset_id'))
        prof = comps.get(ref, {}).get('name') if ref else None
        lines.append('%-10s текст: %r | профиль: %s' % (role, card.get(tf), '%s (%s)' % (prof, ref) if ref else '—'))
        if not ref:
            for cid, nm, why in candidates(card.get(tf), base):
                lines.append('           кандидат: %s  %s  [%s]' % (cid, nm, why))
    for f in ('extra',) + tuple(PROSE_FIELDS) + ('law.appr', 'law.terms'):
        v = _text(card, f)
        if has(v):
            lines.append('%s: %s' % (f, v))
    lines.append('Источники:')
    for s in card.get('src') or []:
        url = s[1] if len(s) > 1 else ''
        lines.append('  %s — %s%s' % (s[0], url, '  [текст в кэше]' if cached_text_available(url) else ''))
    cov = coverage(card)
    if cov:
        lines.append('Другие публикации об этой сделке, найденные притоком и не прочитанные:')
        for c in cov:
            lines.append('  %s — %s  [%s, %s]%s' % (c['url'], c.get('title'), c.get('day'), c.get('why'),
                                                  '  [текст в кэше]' if cached_text_available(c['url']) else ''))
    known = registry_ids()
    for role, (_tf, idf) in ROLES.items():
        ref = card.get(idf) or (role == 'target' and card.get('asset_id'))
        if ref:
            lines.append('%-10s юрлицо: %s' % (role, 'в реестре ИНН есть' if ref in known
                                               else 'НЕТ в реестре ИНН — назовите legal_name (кириллицей, как в ЕГРЮЛ) или inn'))
    lines.append('Пост, как он уйдет подписчику:')
    try:
        lines.extend('  | ' + l for l in format_post.render(card, comps).splitlines())
    except Exception as e:
        lines.append('  пост не собирается: %s' % e)
    f = findings(card, base)
    lines.append('Механические находки: %s' % ('нет' if not f else ''))
    lines.extend('  - %s' % t for _c, t in f)
    lines.extend('  подсказка: %s' % t for _c, t in hints(card, base))
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Ответ читателя: проверка и применение

# Отрасли профилей на 11 сентября 2026 — та же таблица, что `INDUSTRIES` в
# static/index.html; к ней добавляется все, что уже стоит у профилей базы.
KNOWN_INDUSTRIES = {
    'E-commerce', 'Автопром', 'Агро', 'Банки', 'ГМК и добыча', 'Гостиницы и туризм',
    'ЖКХ и обращение с отходами', 'Здравоохранение', 'ИТ и интернет', 'Искусственный интеллект',
    'Лесопром', 'Машиностроение', 'Медиа', 'Недвижимость', 'Нефть и газ', 'Образование',
    'Пищепром и напитки', 'Порты и инфраструктура', 'Потребительские товары', 'Производство тары',
    'Профессиональные услуги', 'Развлечения', 'Ритейл', 'Рынок ценных бумаг', 'Страхование',
    'Строительство', 'Телеком', 'Транспорт и логистика', 'Уголь', 'Управление активами',
    'Фармацевтика', 'Финансовые услуги', 'Финтех', 'Химия и удобрения', 'Холдинги', 'Энергетика',
    'Не определена'}


def industries(base):
    return KNOWN_INDUSTRIES | {c.get('ind') for c in base['companies'].values() if c.get('ind')}


def check_answer(ans, card, base):
    """Причины, по которым ответ принимать нельзя. Пусто — можно."""
    bad = []
    comps = base['companies']
    verdict = ans.get('verdict')
    if verdict not in ('accept', 'hold'):
        bad.append('verdict — accept или hold')
    if verdict == 'hold' and not str(ans.get('hold_reason') or '').strip():
        bad.append('hold без hold_reason — человеку нечего решать')
    if verdict == 'accept':
        cl = ans.get('checklist') or {}
        missing = [k for k in CHECKLIST if cl.get(k) is not True]
        if missing:
            bad.append('чек-лист не закрыт: %s' % ', '.join(missing))
    taken_roles = {r: card.get(idf) for r, (_tf, idf) in ROLES.items()}
    for p in ans.get('profiles') or []:
        role = p.get('role')
        if role not in ROLES:
            bad.append('profiles: роль %r не из target/buyer/seller' % role)
            continue
        inn, legal = p.get('inn'), str(p.get('legal_name') or '').strip()
        # Контрольное число — то же, что у реестра (fns_registry.inn_is_valid):
        # опечатка в одной цифре дает чужую компанию и ее выручку в посте.
        if inn is not None and not (re.fullmatch(r'\d{10}', str(inn)) and inn_is_valid(str(inn))):
            bad.append('profiles: inn %r — ИНН юрлица это десять цифр с верным контрольным числом' % inn)
        if legal and '"' in legal:
            bad.append('profiles: прямые кавычки в legal_name %r' % legal)
        if legal and inn is None and not resolve_inn(legal):
            bad.append('profiles: ЕГРЮЛ не нашел единственного действующего юрлица с именем %r — '
                       'уточните legal_name (кириллицей, как в ЕГРЮЛ) или назовите inn' % legal)
        if p.get('id'):
            if p['id'] not in comps:
                bad.append('profiles: профиля %s нет в базе' % p['id'])
            elif p['id'] in {v for r, v in taken_roles.items() if r != role and v}:
                bad.append('profiles: %s уже стоит в другой роли этой карточки' % p['id'])
            continue
        name = str(p.get('name') or '').strip()
        if not name:
            bad.append('profiles: у нового профиля нет имени')
            continue
        if '"' in name:
            bad.append('profiles: прямые кавычки в имени %r' % name)
        if review.ASSET_IS_A_DESCRIPTION.search(name):
            bad.append('profiles: %r — описание, а не имя компании' % name)
        fixed, changed = casing.to_nominative_asset(name)
        if changed:
            bad.append('profiles: имя %r в косвенном падеже (%r)' % (name, fixed))
        key = link_parties.company_key(name)
        twins = [cid for cid, c in comps.items() if len(key) >= 3 and link_parties.company_key(c.get('name')) == key]
        if twins:
            bad.append('profiles: %r — уже есть профиль %s, привяжите его вместо нового' % (name, twins))
        desc = str(p.get('desc') or '')
        if len(desc) < 20:
            bad.append('profiles: у %r нет описания (что это за компания)' % name)
        if proofread.press_attribution(desc):
            bad.append('profiles: описание %r с пресс-атрибуцией' % name)
        if p.get('ind') and p['ind'] not in industries(base):
            bad.append('profiles: отрасль %r не из списка' % p['ind'])
    for key in ('no_profile', 'no_inn', 'name_ok'):
        for role, reason in (ans.get(key) or {}).items():
            if role not in ROLES:
                bad.append('%s: роль %r не из target/buyer/seller' % (key, role))
            elif not str(reason or '').strip():
                bad.append('%s: у %s нет причины' % (key, role))
            elif key == 'no_profile':
                # «Профиля еще нет» — не причина, а задача: имя юрлица уже
                # названо в карточке. Отложить можно лот, список сторон или
                # физлицо; одно юрлицо — заводится, и вместе с профилем
                # приходят ИНН и отчетность. Без этого пост о сделке выходит
                # без финансов предмета, хотя они были в двух кликах
                # («Лента»/«Мария-Ра», 23 сентября 2026).
                text = str(card.get(ROLES[role][0]) or '')
                named = single_legal_entity(text)
                # НЕСКОЛЬКО НАЗВАННЫХ ЮРЛИЦ — ТОЖЕ НЕ ПРИЧИНА (11 ноября 2026,
                # пышечные Ginza, g1c060772): предмет — доли ДВУХ ООО, читатель
                # записал «профиль не заводится, слишком малые, ИНН не нашли»
                # после двух веб-поисков, и проверка «одно юрлицо» его пропустила.
                # Пост вышел без финансов и без оценки цены; оба ИНН нашлись одним
                # запросом к datanewton.ru/search. Владелец: «если не нашел, надо
                # как минимум еще в 5 источниках проверить». Названное юрлицо
                # (купленное или покупатель) без профиля принимается, только если
                # причина перечисляет не меньше пяти мест поиска, включая реестр.
                # ОТКАЗ — НЕ ПРИЧИНА, И ЗАВЕДЕННЫЙ ПРОФИЛЬ — НЕ «НЕТ ПРОФИЛЯ» (владелец,
                # 20 ноября 2026, «Медскан»/KDL gb82efd9f: «где профиль KDL и отчетность?
                # Это какой раз я прошу это делать при создании карты?»). Приемка записала
                # «отдельного профиля в базе нет; заводить ради одной сделки не стали», а в
                # базе были и «Медскан Лаб» (g6288a1cc, ИНН в реестре, отчетность ФНС), и KDL.
                if REFUSAL_REASON.search(str(reason)):
                    bad.append('no_profile: %s — «%s»: решение не заводить профиль — не причина. '
                               'Причина — только где искали и не нашли (docs/company_data.md)'
                               % (role, REFUSAL_REASON.search(str(reason)).group(0)))
                if role in ('target', 'buyer'):
                    same = existing_profiles_named(text, comps,
                                                   skip={card.get(i) for _r, (_t, i) in ROLES.items()})
                    if same:
                        bad.append('no_profile: %s — в базе уже есть %s: привяжите профиль '
                                   '(profiles: [{"role": "%s", "id": ...}]), а не пишите, что его нет'
                                   % (role, ', '.join('%s «%s»' % (cid, comps[cid]['name']) for cid in same[:3]), role))
                entities = LEGAL_ENTITY_NAMED.findall(text)
                if role in ('target', 'buyer') and len(entities) >= 2 and not named:
                    places = {m.lower()[:6] for m in INN_SEARCH_PLACES.findall(
                        str(reason) + ' ' + ' '.join(map(str, card.get('accepted_notes', {}).get('searched') or []))
                        + ' ' + ' '.join(map(str, ans.get('searched') or [])))}
                    if len(places) < 5 or not REGISTRY_PLACE.search(str(reason) + ' '.join(
                            map(str, (ans.get('searched') or []) + (card.get('accepted_notes', {}).get('searched') or [])))):
                        bad.append('no_profile: %s — названы юрлица (%s): профиль не откладывается, пока ИНН не '
                                   'искали минимум в пяти местах, включая реестр (python3 pipeline/fns_owners.py --find "<имя>", '
                                   'egrul.nalog.ru, Saby, СПАРК, Rusprofile/Checko/List-org через веб-поиск по имени '
                                   'и адресу). Найдено мест: %d. «Слишком малые» — не причина (docs/company_data.md)'
                                   % (role, ', '.join(entities[:3]), len(places)))
                if named:
                    bad.append('no_profile: %s назван одним юрлицом «%s» — заведите профиль, '
                               'а не откладывайте: имя есть, ИНН ищется по ЕГРЮЛ, и тогда '
                               'отчетность подтянется сама' % (role, named))
                elif single_brand(text):
                    bad.append('no_profile: %s — компания «%s»: профиль заводится и без названного '
                               'юрлица (группе — на головной компании), ИНН ищется по ЕГРЮЛ (fns_owners.py --find); '
                               'откладывать можно только физлицо, имущество, госорган и список сторон'
                               % (role, single_brand(text)))
                # «Профиля в базе еще нет» — утверждение, и его никто не
                # проверял. У «Марии-Ра» профиль существовал с 2023 года
                # (карточка ТРЦ «Саларис», где сеть была покупателем), а
                # читатель отложил роль именно с этой причиной.
                key = link_parties.company_key(re.sub(
                    r'^(?:ООО|ОАО|ПАО|ЗАО|НАО|АО|МКПАО|МКООО)\s*', '', text).strip('«» "'))
                twin = [c for c, v in comps.items()
                        if len(key) >= 3 and link_parties.company_key(v.get('name')) == key]
                if twin and not named:
                    bad.append('no_profile: %s — профиль «%s» в базе УЖЕ ЕСТЬ (%s), '
                               'привяжите его' % (role, comps[twin[0]].get('name'), twin[0]))
            elif key == 'no_inn' and INN_NOT_IN_ARTICLE.search(str(reason)) \
                    and not INN_SEARCHED.search(str(reason)):
                # «ИНН в источнике не назван» — не причина: статьи ИНН не
                # называют почти никогда, он ищется по названию в ЕГРЮЛ и
                # справочниках. 21 октября 2026 так прошел «Туроператор БГ»
                # («Библио-Глобус»), и «Финансовый контекст» сделки показал
                # продавца вместо актива; юрлицо нашлось за две минуты поиска
                # (ИНН 7731447686). Партнер: «почему сразу не находишь юрлицо?»
                bad.append('no_inn: %s — «в источнике не назван» не причина: найдите юрлицо по названию '
                           '(ЕГРЮЛ, rusprofile, list-org, реестры отрасли, маркировка рекламы с ИНН) и '
                           'добавьте в реестр; отложить можно иностранца, физлицо, лот — с тем, что '
                           'искали и где' % role)
    for url, reason in (ans.get('no_source') or {}).items():
        if not str(url).startswith('http'):
            bad.append('no_source: ключ должен быть адресом публикации')
        elif not str(reason or '').strip():
            bad.append('no_source: у %s нет причины' % url)
    for code, reason in (ans.get('checked') or {}).items():
        if code not in CHECKED_CODES:
            bad.append('checked: находку %r причиной не закрыть (можно: %s)' % (code, ', '.join(CHECKED_CODES)))
        elif len(str(reason or '').strip()) < 15:
            bad.append('checked: у %s нет причины — что проверено и почему это не ошибка' % code)
        elif code == 'registry_owners' and not re.search(r'datanewton|api-?фнс|fns_owners|истори[яи] участник|ЕГРЮЛ', str(reason), re.I):
            bad.append('checked.registry_owners: назовите, что показала история участников ЕГРЮЛ (fns_owners.py)')
    for field, reason in (ans.get('stale_ok') or {}).items():
        if field not in STALE_STATEMENT_FIELDS:
            bad.append('stale_ok: поле %r не из %s' % (field, STALE_STATEMENT_FIELDS))
        elif not str(reason or '').strip():
            bad.append('stale_ok: у %s нет причины' % field)
    ind = ans.get('industry')
    if ind is not None:
        if not isinstance(ind, dict) or not str(ind.get('value') or '').strip():
            bad.append('industry: ожидается {"value": "<отрасль из списка>", "why": "<по предмету сделки>"}')
        elif ind['value'] == 'Не определена' or ind['value'] not in industries(base):
            bad.append('industry: %r не из списка отраслей (и не «Не определена»)' % ind.get('value'))
        elif not str(ind.get('why') or '').strip():
            bad.append('industry: нет why — по какому предмету сделки выбрана отрасль')
    title = ans.get('title')
    if title:
        old_blob = ' '.join(str(card.get(k) or '') for k in ('title', 'asset', 'buyer_name', 'seller', 'extra'))
        old_blob += ' ' + ' '.join(str(_text(card, f) or '') for f in PROSE_FIELDS)
        for p in ans.get('profiles') or []:
            old_blob += ' ' + str(p.get('name') or '') + ' ' + str(comps.get(p.get('id'), {}).get('name') or '')
        for ref in (card.get('target'), card.get('asset_id'), card.get('buyer'), card.get('seller_id')):
            old_blob += ' ' + str(comps.get(ref, {}).get('name') or '')
        known = proofread.all_words(old_blob)
        for w in _title_words(title):
            if not any(proofread.name_match(w, k) for k in known):
                bad.append('title: имя %r не встречается в карточке — новых имен в заголовке быть не может' % w)
        for n in proofread.numbers(title) - proofread.numbers(old_blob):
            bad.append('title: числа %r нет в карточке' % n)
        if '"' in title:
            bad.append('title: прямые кавычки')
        if not (20 <= len(title) <= 180):
            bad.append('title: длина вне 20–180 знаков')
    asset = ans.get('asset')
    if asset:
        fixed, changed = casing.to_nominative_asset(asset)
        if changed:
            bad.append('asset: косвенный падеж, ожидалось %r' % fixed)
        if review.ASSET_IS_A_DESCRIPTION.search(asset):
            bad.append('asset: описание вместо имени')
        if '"' in asset:
            bad.append('asset: прямые кавычки')
    share = ans.get('share')
    if share:
        if proofread.press_attribution(share):
            bad.append('share: пресс-атрибуция')
        card_blob = ' '.join(str(card.get(k) or '') for k in ('title', 'sum', 'asset', 'extra')) \
            + ' ' + ' '.join(str(_text(card, f) or '') for f in PROSE_FIELDS)
        for n in proofread.numbers(share) - proofread.numbers(card_blob):
            bad.append('share: числа %r нет в карточке' % n)
    # Явные поля строк поста (deal_lines, шаг 5 ревизии 14 декабря 2026): числа строки
    # «Предмет» — из карточки, формула вместо покупателя — короткая, со строчной.
    if ans.get('post_subject') or ans.get('buyer_absent'):
        import deal_lines
        trial = dict(card)
        for k in ('post_subject', 'buyer_absent'):
            if ans.get(k):
                trial[k] = ans[k]
        bad += ['%s: %s' % (code, text) for code, text in deal_lines.field_problems(trial)]
        ps = ans.get('post_subject')
        if ps:
            card_blob = ' '.join(str(card.get(k) or '') for k in ('title', 'sum', 'asset', 'extra')) \
                + ' ' + ' '.join(str(_text(card, f) or '') for f in PROSE_FIELDS)
            for n in proofread.numbers(ps) - proofread.numbers(card_blob):
                bad.append('post_subject: числа %r нет в карточке' % n)
            if '"' in ps:
                bad.append('post_subject: прямые кавычки')
    status = ans.get('status')
    if status and status not in review.STATUS_WORDS:
        bad.append('status: %r не из списка статусов' % status)
    for s in ans.get('src_add') or []:
        if not (isinstance(s, list) and len(s) == 2 and str(s[1]).startswith('http')):
            bad.append('src_add: ожидается пара [имя, http-адрес]')
        elif any(len(x) > 1 and x[1] == s[1] for x in card.get('src') or []):
            bad.append('src_add: адрес уже в источниках: %s' % s[1])
    return bad


def _absorb_direct_write(card, field, new_value):
    """Приемка меняет поле прямой записью (title/asset/status/ind), а не
    через таблицу `review.FIXES`, — и живая запись на то же поле для
    СТАРОГО значения осталась бы непримененной навсегда (16 ноября 2026,
    ge42606a4: `ind` сменили на «ИТ и интернет», старая запись `review.py`
    ждала «Искусственный интеллект» и красила main). Отмечаем отпечаток
    КАЖДОЙ записи на это поле этой карточки — она либо уже применена (тогда
    отметка ничего не меняет), либо только что вытеснена этой правкой."""
    marks = card.setdefault('proofread_absorbed', {}).setdefault(field, [])
    for f in review.FIXES:
        if f.get('id') == card.get('id') and f.get('field') == field and f.get('new') is not None:
            fp = review.fix_fingerprint(f['new'])
            if fp not in marks:
                marks.append(fp)


def _restore_notes(card, notes_before):
    """Откатывает временную запись accepted_notes, если приемка не состоялась
    (см. apply_answer: searched нужен findings() до того, как ясно, что
    ответ принят)."""
    if notes_before is None:
        card.pop(STAMP + '_notes', None)
    else:
        card[STAMP + '_notes'] = notes_before


def apply_answer(ans, card, base, day=None, registry=None, registry_path=None, fns=None):
    """Применяет проверенный ответ к карточке. Возвращает строки отчета и
    признак «штамп поставлен». `registry`/`registry_path`/`fns` подменяются в
    самопроверке и тестах, чтобы не трогать настоящий реестр и не ходить в сеть."""
    comps = base['companies']
    lines = []
    if fns is None and any((p.get('inn') or p.get('legal_name')) for p in ans.get('profiles') or []):
        fns = fns_client_or_none()
    known = registry_ids(registry)
    for p in ans.get('profiles') or []:
        role = p['role']
        tf, idf = ROLES[role]
        cid = p.get('id')
        if not cid:
            cid = _new_profile_id(base, p['name'])
            comps[cid] = {'name': p['name'], 'ind': p.get('ind') or card.get('ind') or 'Не определена',
                          'desc': p['desc'], 'kpi': []}
            if p.get('group'):
                comps[cid]['group'] = True
            keys = p.get('match_keys') or []
            if keys:
                base.setdefault('match_keys', {})[cid] = list(keys)
            lines.append('профиль %s: %s' % (cid, p['name']))
        card[idf] = cid
        if role == 'buyer':
            card.pop('buyer_name', None)
        elif role == 'target':
            card.pop('asset_id', None)
            if not has(card.get('asset')) and not ans.get('asset'):
                card['asset'] = comps[cid]['name']
        lines.append('%s -> %s (%s)' % (role, cid, comps[cid]['name']))
        inn, legal = p.get('inn'), str(p.get('legal_name') or '').strip()
        inn_from_egrul_match = False
        if legal and inn is None:
            hit = resolve_inn(legal)
            inn = hit[0] if hit else None
            inn_from_egrul_match = inn is not None
        if inn and cid not in known:
            add_registry_row(cid, comps[cid]['name'], inn, legal or None, card['id'],
                             registry=registry, path=registry_path, day=day,
                             from_egrul_match=inn_from_egrul_match)
            known.add(cid)
            lines.append('реестр ИНН + %s: %s (%s)' % (cid, inn, legal or comps[cid]['name']))
        # Имя с правовой формой для схемы и «Отчетности сторон» (2 ноября 2026).
        if legal and SINGLE_LEGAL.match(legal) and not comps[cid].get('legal_short'):
            comps[cid]['legal_short'] = legal
            lines.append('legal_short %s: %s' % (cid, legal))
        if legal and legal not in str(comps[cid].get('desc') or ''):
            desc = str(comps[cid].get('desc') or '').rstrip()
            comps[cid]['desc'] = ((desc.rstrip('.') + '. ') if desc else '') + 'Юрлицо — %s.' % legal
        if role == 'target' and inn:
            note = target_financials(card, comps, inn, legal or None, fns)
            if note:
                lines.append(note)
    for k in ('title', 'asset', 'status'):
        if ans.get(k) and card.get(k) != ans[k]:
            lines.append('%s: %r -> %r' % (k, card.get(k), ans[k]))
            card[k] = ans[k]
            _absorb_direct_write(card, k, ans[k])
    ind = ans.get('industry')
    if ind and ind.get('value') and card.get('ind') != ind['value']:
        lines.append('ind: %r -> %r (%s)' % (card.get('ind'), ind['value'], ind.get('why')))
        card['ind'] = ind['value']
        _absorb_direct_write(card, 'ind', ind['value'])
        if card.get('industries') and ind['value'] not in card['industries']:
            card['industries'] = [ind['value']] + [i for i in card['industries'] if i != 'Не определена']
    if ans.get('share'):
        card.setdefault('eco', {})['share'] = ans['share']
        lines.append('eco.share -> %r' % ans['share'])
    for k in ('post_subject', 'buyer_absent'):
        if ans.get(k) and card.get(k) != ans[k]:
            lines.append('%s: %r -> %r' % (k, card.get(k), ans[k]))
            card[k] = ans[k]
    for s in ans.get('src_add') or []:
        label = s[0] if has(s[0]) and not re.match(r'^(tg|web):', str(s[0])) else source_names.edition_label(s[1])
        card.setdefault('src', []).append([label, s[1]])
        lines.append('src + %s' % s[1])
    if source_names.settle_sources(card):
        lines.append('агрегатор ушел из видимых источников (discovery_src)')
    waived = ans.get('no_profile') or {}
    # `searched` читается findings() только из card[accepted_notes] — проставляем
    # заранее, иначе свежий ответ с пятью местами поиска всегда покажет
    # one_source на первой же приемке (notes на карточке еще нет). Если
    # приемка не состоится (ниже), временную запись откатываем.
    notes_before = card.get(STAMP + '_notes')
    pending_notes = {k: v for k, v in (('no_profile', waived), ('no_inn', ans.get('no_inn')),
                                       ('no_source', ans.get('no_source')), ('name_ok', ans.get('name_ok')),
                                       ('stale_ok', ans.get('stale_ok')), ('checked', ans.get('checked')),
                                       ('notes', ans.get('notes')),
                                       ('searched', ans.get('searched'))) if v}
    if pending_notes:
        card[STAMP + '_notes'] = pending_notes
    left = findings(card, base, waived=waived, waived_inn=ans.get('no_inn') or {},
                    waived_sources=ans.get('no_source') or {}, registry=registry,
                    waived_names=ans.get('name_ok') or {}, waived_stale=ans.get('stale_ok') or {},
                    waived_checked=ans.get('checked') or {})
    # ПРИЕМКА БЕЗ ПРОЧТЕНИЯ — ТУПИК (4 октября 2026, OTP Bank `gd937c845`).
    # Порядок притока — сначала чтение (шаг 9, `reviewed`), потом приемка (шаг
    # 10). Карточку приняли, а отметку прочтения не поставили: консоль ее не
    # показывает (send_drafts), по молчанию она не выходит никогда — и весь
    # день карточка лежала невидимой, пока владелец не нашел сделку у
    # конкурента. Штамп ставится только прочитанной карточке.
    if ans.get('verdict') == 'accept' and not left and not card.get('reviewed'):
        _restore_notes(card, notes_before)
        lines.append('штамп НЕ поставлен — карточку еще не прочитали: сначала шаг 9 '
                     '(review.py правкой или --mark-read), потом приемка')
        return lines, False
    if ans.get('verdict') == 'accept' and not left:
        card[STAMP] = day or date.today().isoformat()
        # Штамп привязан к содержимому, пока карточку не показали (H4,
        # 31 октября 2026): разошелся отпечаток — readiness.state = stale.
        readiness.stamp_hash(card, STAMP, comps)   # у показанной — и shown_hash (D7)
        if pending_notes:
            card[STAMP + '_notes'] = pending_notes
        # Вопрос приемки отвечен, раз читатель принял карточку (27 ноября 2026,
        # указ № 601 g121443b6: владелец ответил о заголовке, карточку приняли, а
        # `hold_reason` остался — readiness считал ее «doubted», в консоль она не
        # шла). `held` — придержал человек, это снимает только он.
        if card.get('hold_reason') and not card.get('held'):
            card.pop('hold_reason')
            lines.append('вопрос приемки снят: карточка принята')
        lines.append('ПРИНЯТА (%s)' % card[STAMP])
        return lines, True
    _restore_notes(card, notes_before)
    if ans.get('verdict') == 'hold':
        card['hold_reason'] = ans['hold_reason']
        lines.append('НА РЕШЕНИЕ ЧЕЛОВЕКУ: %s' % ans['hold_reason'])
    else:
        lines.append('штамп НЕ поставлен — остались находки: ' + '; '.join(t for _c, t in left))
    return lines, False


def _new_profile_id(base, name):
    import hashlib
    for n in range(1000):
        cid = 'g' + hashlib.sha1(('%s|%d' % (name, n)).encode('utf-8')).hexdigest()[:8]
        if cid not in base['companies']:
            return cid
    raise RuntimeError('не удалось выбрать id профиля')


# ---------------------------------------------------------------------------
# Правила проверяются на себе

def _self_check():
    base = {'companies': {'gsb': {'name': 'ПАО «Совкомбанк»', 'ind': 'Банки', 'desc': 'Банк.'}},
            'deals': [], 'telegram_posts': {}}
    card = {'id': 'gtest', 'ind': 'Банки', 'title': '«Совко капитал партнерс» нарастил долю в Совкомбанке за счет акционера',
            'type': 'M&A', 'date': '2026-09-09', 'status': 'Обсуждается', 'buyer_name': '«Совко капитал партнерс»',
            'src': [['Ведомости', 'https://www.vedomosti.ru/x']],
            'eco': {'rationale': 'По оценке компании, объем рынка может достичь 8 млрд рублей.'},
            'law': {'struct': 'Книгу заявок закрыли семь инвесторов, пишут «Ведомости».'},
            'reviewed': '2026-09-09'}
    codes = {c for c, _t in findings(card, base)}
    assert 'party_unlinked:buyer' in codes and 'asset_missing' in codes and 'why' in codes, codes
    assert any(c.startswith('press:') for c in codes), codes
    # Описание вместо имени, близнец, чужое имя в заголовке — отказ.
    bad = check_answer({'verdict': 'accept', 'checklist': {k: True for k in CHECKLIST},
                        'profiles': [{'role': 'buyer', 'name': 'компания-разработчик решений в области ИБ', 'desc': 'x' * 30},
                                     {'role': 'target', 'name': 'Совкомбанк', 'desc': 'y' * 30}],
                        'title': 'Иванов купил долю в Совкомбанке'}, card, base)
    assert any('описание' in b for b in bad) and any('уже есть профиль' in b for b in bad) \
        and any('Иванов' in b for b in bad), bad
    # hold без причины, accept с незакрытым чек-листом — отказ.
    assert check_answer({'verdict': 'hold'}, card, base)
    assert any('чек-лист' in b for b in check_answer({'verdict': 'accept', 'checklist': {}}, card, base))
    # ИНН — десять цифр; legal_name, которого ЕГРЮЛ не знает, — отказ (без сети:
    # резолвер подменен). no_inn/no_source — только с причиной.
    import tempfile
    saved = dict(_RESOLVED)
    _RESOLVED.clear()
    _RESOLVED.update({'АО «Сайбер ОК»': ('9722020179', 'АКЦИОНЕРНОЕ ОБЩЕСТВО "САЙБЕР ОК"'),
                      'ООО «Нет такого»': None})
    bad = check_answer({'verdict': 'accept', 'checklist': {k: True for k in CHECKLIST},
                        'profiles': [{'role': 'target', 'id': 'gsb', 'inn': '12345'},
                                     {'role': 'buyer', 'name': 'Икс', 'desc': 'z' * 30, 'legal_name': 'ООО «Нет такого»'}],
                        'no_inn': {'seller': ''}, 'no_source': {'ftp://x': 'о другой сделке'}}, card, base)
    assert any('десять цифр' in b for b in bad) and any('ЕГРЮЛ не нашел' in b for b in bad) \
        and any('no_inn' in b for b in bad) and any('no_source' in b for b in bad), bad
    # Верный ответ: привязка, новый профиль, честная пустота у продавца — штамп.
    ok = {'verdict': 'accept', 'checklist': {k: True for k in CHECKLIST},
          'profiles': [{'role': 'target', 'id': 'gsb', 'inn': '4401116480'},
                       {'role': 'buyer', 'name': '«Совко Капитал Партнерс»', 'ind': 'Холдинги',
                        'desc': 'Холдинговая компания основных акционеров Совкомбанка.', 'group': True,
                        'inn': '3906406196', 'legal_name': 'МКАО «Совко Капитал Партнерс»'}],
          'no_profile': {'seller': 'один из акционеров, имя не раскрыто'},
          'checked': {'disclosure': 'disclosure.1prime.ru: сообщений о сделке нет'},
          'title': '«Совко Капитал Партнерс» купил акции Совкомбанка',
          'asset': 'акции Совкомбанка', 'status': 'Закрыта',
          'src_add': [['Совкомбанк', 'https://sovcombank.ru/press']]}
    assert not check_answer(ok, card, base), check_answer(ok, card, base)

    # Аудит 12 сентября 2026: четыре класса, проверенные на живых примерах,
    # которые владелец нашел сам (БКС/«Форштадт», S8/«Аквариус», Мать и
    # дитя/«Инвитро», Dogma/ПИК) — здесь на минимальных карточках, чтобы
    # проверка не зависела от текущего состояния базы.
    src1 = [['Ведомости', 'https://www.vedomosti.ru/x']]
    card4 = {'id': 'gtest4', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
             'seller_id': 'gsb', 'target': 'gsb', 'src': src1}
    assert 'self_sale' in {c for c, _t in findings(card4, base)}, findings(card4, base)

    base5 = {'companies': {'gpik2': {'name': '2 участка ГК ПИК в Москве (6 га)',
                                     'ind': 'Недвижимость', 'desc': 'x'}},
             'deals': [], 'telegram_posts': {}}
    card5 = {'id': 'gtest5', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
             'target': 'gpik2', 'seller': 'ГК ПИК', 'src': src1}
    assert 'party_in_asset_name:seller' in {c for c, _t in findings(card5, base5)}, findings(card5, base5)
    card5b = dict(card5); card5b['seller'] = 'Не раскрыт'
    assert 'party_in_asset_name:seller' not in {c for c, _t in findings(card5b, base5)}
    # Лот, документированная конвенция «(российский бизнес X)» и явная
    # причина читателя (`name_ok`) снимают находку без переименования.
    base5c = {'companies': {'gpik3': {'name': '2 участка ГК ПИК в Москве (6 га)',
                                      'ind': 'Недвижимость', 'desc': 'x', 'lot': True}},
              'deals': [], 'telegram_posts': {}}
    card5c = {'id': 'gtest5c', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
              'target': 'gpik3', 'seller': 'ГК ПИК', 'src': src1}
    assert 'party_in_asset_name:seller' not in {c for c, _t in findings(card5c, base5c)}
    base5d = {'companies': {'gknauf': {'name': 'Knauf (российский бизнес)', 'ind': 'Строительство', 'desc': 'x'}},
              'deals': [], 'telegram_posts': {}}
    card5d = {'id': 'gtest5d', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
              'target': 'gknauf', 'seller': 'Knauf', 'src': src1}
    assert 'party_in_asset_name:seller' not in {c for c, _t in findings(card5d, base5d)}
    assert 'party_in_asset_name:seller' not in \
        {c for c, _t in findings(card5, base5, waived_names={'seller': 'дочка названа в честь материнской'})}

    card6 = {'id': 'gtest6', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
             'sum': '12 млрд ₽', 'eco': {'sum': '15 млрд ₽'}, 'src': src1}
    assert 'sum_fields_differ' in {c for c, _t in findings(card6, base)}, findings(card6, base)
    card6b = dict(card6); card6b['eco'] = {'sum': '12 млрд ₽'}
    assert 'sum_fields_differ' not in {c for c, _t in findings(card6b, base)}

    card7 = {'id': 'gtest7', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта',
             'law': {'struct': 'Сделка возможно, будет проведена через SPV.'}, 'src': src1}
    assert any(c.startswith('stale_statement:') for c, _t in findings(card7, base)), findings(card7, base)
    card7b = dict(card7); card7b['status'] = 'Обсуждается'
    assert not any(c.startswith('stale_statement:') for c, _t in findings(card7b, base))
    # eco.context — документированное место для «кто опроверг»: то же слово
    # там НЕ находка (иначе проверка ловила бы факт ровно там, где ему место).
    card7c = {'id': 'gtest7c', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта',
              'eco': {'context': 'Компания публично опровергала переговоры об этом активе.'}, 'src': src1}
    assert not any(c.startswith('stale_statement:') for c, _t in findings(card7c, base))
    # Намерение в настоящем/будущем времени при «Закрыта» и допэмиссия «этапом» продажи.
    card7d = {'id': 'gtest7d', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта',
              'eco': {'rationale': 'Продать долю планируют в этом году.'}, 'src': src1}
    assert any(c == 'stale_statement:eco.rationale' for c, _t in findings(card7d, base))
    card7e = {'id': 'gtest7e', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта', 'src': src1,
              'law': {'struct': 'Продажа шла сделкой, и один из ее этапов — допэмиссия холдинга.'}}
    assert any(c == 'stale_statement:law.struct' for c, _t in findings(card7e, base))
    card7f = dict(card7e, id='gtest7f', type='Инвестиция')   # допэмиссия и есть сделка — слово законно
    assert not any(c == 'stale_statement:law.struct' for c, _t in findings(card7f, base))
    card7g = {'id': 'gtest7g', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта', 'src': src1,
              'eco': {'rationale': 'Покупатель давно собирался выкупить актив, но торги сорвались.'}}
    assert not any(c.startswith('stale_statement:') for c, _t in findings(card7g, base))   # прошедшее время — история
    # Вычитка 2 ноября 2026: сама сделка в настоящем времени, дата 15-го без основания, адвокат в консультантах.
    card7x = {'id': 'gtest7x', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Закрыта', 'src': src1,
              'date': '2026-05-15', 'eco': {'rationale': 'X5 Group приобретает 100% долей дистрибьютора.'},
              'law': {'adv': [['Юридический консультант', 'Кира Корума', 'адвокат Галицкого (сторона ответчика)']]}}
    codes_x = {c for c, _t in findings(card7x, base)}
    assert {'stale_statement:eco.rationale', 'date_unbased', 'adviser_not_deal'} <= codes_x, codes_x
    card7y = dict(card7x, id='gtest7y', date_basis='регистрация в ЕГРЮЛ 15 мая', eco={'rationale': 'X5 приобрела 100%.'},
                  law={'adv': [['Юридический консультант', 'Delcredere', 'консультант продавца']]})
    assert not {'stale_statement:eco.rationale', 'date_unbased', 'adviser_not_deal'} & {c for c, _t in findings(card7y, base)}
    # Владелец, 2 ноября 2026: предмет — доля в обществе, стороны с правовой формой, без «в минусе» и «сам».
    base_l = dict(base, companies=dict(base.get('companies') or {},
                                       t9={'name': 'ПармаВуд', 'legal_short': 'ООО «ПармаВуд»'}))
    card7z = {'id': 'gtest7z', 'title': 'x', 'type': 'M&A', 'ind': 'Лесопром', 'status': 'Закрыта', 'src': src1,
              'target': 't9', 'eco': {'share': 'Лесозаготовительная компания ПармаВуд.',
                                      'target_fin': 'В минусе компания работает несколько лет.'}}
    codes_z = {c for c, _t in findings(card7z, base_l)}
    assert {'share_form', 'plain_words:eco.target_fin'} <= codes_z, codes_z
    card7w = dict(card7z, id='gtest7w', eco={'share': '100% доли в ООО «ПармаВуд».',
                                             'target_fin': 'По отчетности компания убыточна несколько лет.'})
    assert not {'share_form', 'plain_words:eco.target_fin'} & {c for c, _t in findings(card7w, base_l)}
    # Отрасль не определена — находка; ответ `industry` ставит ее без цитаты (2 ноября 2026).
    card7h = {'id': 'gtest7h', 'title': 'x', 'type': 'Продажа с торгов', 'status': 'Обсуждается',
              'ind': 'Не определена', 'src': src1, 'reviewed': '2026-11-02'}
    assert any(c == 'industry_undefined' for c, _t in findings(card7h, base))
    assert any('industry' in b for b in check_answer({'verdict': 'accept', 'industry': {'value': 'Космос'}}, card7h, base))
    assert not any('industry' in b for b in check_answer(
        {'verdict': 'accept', 'industry': {'value': 'Недвижимость', 'why': 'здание на торгах'}}, card7h, base))
    # Явная причина читателя (`stale_ok`) снимает находку без правки текста.
    assert not any(c.startswith('stale_statement:') for c, _t in
                   findings(card7, base, waived_stale={'law.struct': 'осознанно оставлено, полная история'}))

    class _FakeFns:
        """ГИР БО и ЕГРЮЛ без сети — ровно те числа, что у АО «Сайбер ОК»."""
        def bo(self, inn):
            return {inn: {'2024': {'2110': '87116', '2400': '1047'}, '2025': {'2110': '41371', '2400': '-40225'}}}

        def egr(self, inn):
            return {'ОткрСведения': {'КолРаб': '49', 'Дата': '2026-01-01'}}

    def _tmp_registry():
        f = tempfile.NamedTemporaryFile('w', suffix='.py', delete=False, encoding='utf-8')
        f.write('REGISTRY = []\n\n\ndef by_company_id() -> dict[str, dict]:\n    return {}\n')
        f.close()
        return f.name

    # Но проза еще с пресс-языком и «Зачем» о рынке — штампа нет, пока не вычитано.
    _lines, stamped = apply_answer(json.loads(json.dumps(ok)), json.loads(json.dumps(card)), json.loads(json.dumps(base)),
                                   registry=[], registry_path=_tmp_registry(), fns=_FakeFns())
    assert not stamped, _lines
    card2 = json.loads(json.dumps(card))
    card2['law']['struct'] = 'Пакет продан в формате ускоренного формирования книги заявок.'
    card2['eco']['rationale'] = '—'
    # «Финансы покупаемой компании» без единого числа — описание; после приемки
    # там показатели из ГИР БО, а описание переехало в extra, не пропало.
    card2['eco']['target_fin'] = 'Банк специализируется на розничном кредитовании.'
    base2 = json.loads(json.dumps(base))
    reg2, reg_path = [], _tmp_registry()
    assert 'target_fin_prose' in {c for c, _t in findings(card2, base2, registry=reg2)}
    lines, stamped = apply_answer(json.loads(json.dumps(ok)), card2, base2, day='2026-09-11',
                                  registry=reg2, registry_path=reg_path, fns=_FakeFns())
    assert stamped and card2[STAMP] == '2026-09-11' and card2['target'] == 'gsb' and card2.get('buyer') \
        and 'buyer_name' not in card2 and len(base2['companies']) == 2, (lines, card2)
    assert card2['accepted_notes']['no_profile']['seller']
    assert card2['eco']['target_fin'].startswith('По данным ГИР БО, выручка') and '49 человек' in card2['eco']['target_fin'] \
        and 'розничном кредитовании' in card2['extra'], card2
    assert {r['company_id'] for r in reg2} == {'gsb', card2['buyer']} and 'REGISTRY += [' in open(reg_path, encoding='utf-8').read()
    assert 'Юрлицо — МКАО «Совко Капитал Партнерс».' in base2['companies'][card2['buyer']]['desc']
    assert not findings(card2, base2, registry=reg2), findings(card2, base2, registry=reg2)
    # Без ИНН и без причины штампа нет; с причиной — есть.
    card3 = json.loads(json.dumps(card2)); card3.pop(STAMP); card3.pop(STAMP + '_notes')
    assert 'inn_missing:target' in {c for c, _t in findings(card3, base2, registry=[])}
    assert not [c for c, _t in findings(card3, base2, registry=[], waived_inn={'target': 'x', 'buyer': 'y'})
                if c.startswith('inn_missing')]
    _RESOLVED.clear()
    _RESOLVED.update(saved)

    # Аудит 13 сентября 2026 — пять новых механических классов.
    card8 = {'id': 'gtest8', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
             'events': [{'kind': 'closed', 'date': '2026-01-01', 'title': 'x',
                         'note': 'История 2026: компания купила другую в январе…'}],
             'src': src1}
    codes8 = {c for c, _t in findings(card8, base)}
    assert 'tadviser_markup:events[0].note' in codes8, codes8
    assert 'truncated:events[0].note' in codes8, codes8
    card8b = dict(card8); card8b['events'] = [{'kind': 'closed', 'date': '2026-01-01', 'title': 'x',
                                               'note': 'Сделка закрыта в январе 2026 года.'}]
    codes8b = {c for c, _t in findings(card8b, base)}
    assert not any(c.startswith(('tadviser_markup', 'truncated')) for c in codes8b), codes8b

    card9 = {'id': 'gtest9', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
             'eco': {'rationale': 'Компания расширяет присутствие на рынке за счет нового актива.',
                     'context': 'Компания расширяет присутствие на рынке за счет нового актива.'},
             'src': src1}
    assert 'duplicate_text:eco.rationale=eco.context' in {c for c, _t in findings(card9, base)}
    card9b = dict(card9); card9b['eco'] = dict(card9['eco'], context='Совсем другой факт про сроки.')
    assert 'duplicate_text:eco.rationale=eco.context' not in {c for c, _t in findings(card9b, base)}

    base10 = {'companies': {'gdesc': {'name': 'компания-разработчик решений для ритейла',
                                      'ind': 'ИТ и интернет', 'desc': 'x'}},
              'deals': [], 'telegram_posts': {}}
    card10 = {'id': 'gtest10', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
              'target': 'gdesc', 'src': src1}
    assert 'profile_name_is_description:target' in {c for c, _t in findings(card10, base10)}

    card11 = {'id': 'gtest11', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается', 'target': 'gsb',
              'src': [['@dealsma (Telegram)', 'https://torgi.gov.ru/x']]}
    assert 'source_telegram_mismatch' in {c for c, _t in findings(card11, base)}, findings(card11, base)
    card11b = dict(card11); card11b['src'] = [['@dealsma (Telegram)', 'https://t.me/dealsma/12345']]
    assert 'source_telegram_mismatch' not in {c for c, _t in findings(card11b, base)}

    # Описание уже привязанного профиля попадает в пост дословно: 22 сентября
    # 2026 владелец прочитал в проекте поста «(подтверждено чтением источника
    # mergers.ru)». Профиль был создан раньше, поэтому check_answer() его не
    # видел, а findings() до этого дня не смотрел на описание вовсе.
    base12 = {'companies': {'gnote': {'name': 'ВИМ Сбережения', 'ind': 'Финансовые услуги',
                                      'desc': 'Управляющая компания фонда, ранее называлась '
                                              '«ВТБ Капитал Пенсионный резерв» (подтверждено '
                                              'чтением источника mergers.ru).'},
                            'gclean': {'name': 'РБК (медиахолдинг)', 'ind': 'Медиа',
                                       'desc': 'Медиахолдинг: деловой телеканал, интернет-издание '
                                               'и печатные издания РБК.'}},
              'deals': [], 'telegram_posts': {}}
    card12 = {'id': 'gtest12', 'title': 'x', 'type': 'M&A', 'ind': 'Банки', 'status': 'Обсуждается',
              'buyer': 'gnote', 'src': src1}
    assert 'profile_desc_source_note:buyer' in {c for c, _t in findings(card12, base12)}
    # Слово «издание» у медиахолдинга — факт о нем самом, а не пометка о нас.
    card12b = dict(card12); card12b['buyer'] = 'gclean'
    assert not any(c.startswith('profile_desc_source_note')
                   for c, _t in findings(card12b, base12)), findings(card12b, base12)
    return True


# ---------------------------------------------------------------------------

def main(argv):
    if '--self-check' in argv:
        _self_check()
        print('Самопроверка приемки пройдена.')
        return 0
    base, pending = load()
    if '--queue' in argv:
        rest = [a for a in argv if a != '--queue']
        cards = queue(base, pending)
        if rest:
            cards = [c for c in cards if c['id'] in rest] or \
                [c for c in (find_card(r, base, pending)[0] for r in rest) if c]
        print('Ждут приемки: %d' % len(cards))
        for c in cards:
            print(dossier(c, base))
        return 0
    path = next((a for a in argv if a.endswith('.json')), None)
    if not path:
        print(__doc__)
        return 1
    answers = json.load(open(path, encoding='utf-8'))
    if not isinstance(answers, list):
        print('Файл ответов обязан быть списком объектов с id и verdict.')
        return 1
    _self_check()
    write = '--write' in argv
    apply = '--apply' in argv
    refused, stamped, changed = 0, 0, 0
    for ans in answers:
        card, where = find_card(str(ans.get('id')), base, pending)
        if not card:
            print('  ОТКАЗ  %s: карточки нет ни в базе, ни в очереди' % ans.get('id'))
            refused += 1
            continue
        bad = check_answer(ans, card, base)
        if bad:
            refused += 1
            print('  ОТКАЗ  %s (%s):' % (card['id'], where))
            for b in bad:
                print('         - %s' % b)
            continue
        if not apply:
            left = findings(card, base, waived=ans.get('no_profile') or {},
                            waived_inn=ans.get('no_inn') or {}, waived_sources=ans.get('no_source') or {},
                            waived_names=ans.get('name_ok') or {}, waived_stale=ans.get('stale_ok') or {})
            print('  ГОДЕН  %s (%s)%s' % (card['id'], where,
                                          '' if not left else ' — но штамп не встанет, пока есть: ' + '; '.join(t for _c, t in left)))
            continue
        if write:
            lines, ok = apply_answer(ans, card, base)
        else:
            # Сухой прогон не пишет реестр ИНН (13 ноября 2026: `--apply` без
            # `--write` дописал строку в fns_registry.py, и test_facts_are_current
            # покраснел на карточке, которую еще не принимали): та же работа —
            # на копии реестра во временном файле.
            import shutil
            import tempfile
            dry_registry = os.path.join(tempfile.mkdtemp(), 'fns_registry.py')
            shutil.copy(REGISTRY_PATH, dry_registry)
            lines, ok = apply_answer(ans, card, base, registry=list(fns_registry.REGISTRY),
                                     registry_path=dry_registry)
        changed += 1
        stamped += int(ok)
        print('  %s %s (%s)' % ('ПРИНЯТА' if ok else 'ПРАВКИ ', card['id'], where))
        for l in lines:
            print('         %s' % l)
    print('\nответов %d, отказов %d, применено %d, штампов %d' % (len(answers), refused, changed, stamped))
    if apply and write and changed:
        save(base, pending)
        print('Записано.')
    elif apply and changed:
        print('Сухой прогон. Запись — с ключом --write.')
    return 1 if refused else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
