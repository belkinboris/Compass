# -*- coding: utf-8 -*-
"""Строки сторон и предмета сделки — ОДНО место для поста, поста об этапе, консоли и приемки.

ЗАЧЕМ (ревизия 14 декабря 2026). «Предмет» собирался в пяти местах по разным правилам:
пост (`format_post._subject_detail`), пост об этапе (`milestone_subject`), консоль
(`send_drafts.card_message`), страницы для поисковиков и сайт. Правило владельца «Предмет —
общество и доля» (12 ноября 2026) выполнял только один из них, и то с порогами длины:
Finn Flare и «Западная Курна — 2» выходили с голым именем, а «Покупатель: не раскрыт»
стоял у актива, у которого покупателя еще нет. Здесь — сами правила; вызывающие места
только печатают результат. Поменять правило — поменять здесь.

Модуль без тяжелых импортов: его зовут и `format_post`, и рутины притока.
"""
import re

# Общество с формой собственности перед кавычками: «ООО «X»», «ПАО «Y»».
LEGAL_FORM_IN_SHARE = re.compile(r'(?:ООО|АО|ПАО|НАО|ЗАО|ОАО|МКПАО|МКАО)\s+«')
# Запись доли начинается с размера или с самого слова доли / акций.
SHARE_HEAD = re.compile(r'(?i)^(?:(?:до\s+)?\d+(?:[.,]\d+)?\s*%|доля|доли|акции|пакет\s+акций|контрольн\w+|'
                        r'блокирующ\w+|миноритарн\w+)')
SHARE_PCT_HEAD = re.compile(r'(?i)^(?:до\s+|около\s+|более\s+)?\d+(?:[.,]\d+)?\s*%')
FOR_SALE_TITLE = re.compile(r'(?i)выставлен[аоы]?\s+на\s+продажу')
_ABBR_END = re.compile(r'(?:\b[A-Za-zА-Яа-я]\.[A-Za-zА-Яа-я]{1,3}|\b(?:Ltd|Inc|Corp|Plc|Co|LLC|LLP|S\.A|B\.V|N\.V'
                       r'|S\.r\.l|S\.p\.A|кв\. м|руб|долл))\.$')


def drop_final_dot(text):
    """Точка в конце строки поста не нужна, но «B.V.», «Ltd.», «S.r.l.» — часть имени."""
    text = str(text or '').strip()
    return text if _ABBR_END.search(text) else text.rstrip('.')


def subject_share_head(share):
    """Что печатает строка «Предмет» из записи доли (`eco.share`), или '' — запись не о доле.

    Первое предложение записи, если оно — доля в названном обществе («До 50% долей в ООО «А»
    и (или) ООО «Б»», «Доля в ООО «X»»), или доля в проекте или активе, начинающаяся с
    процента («75% в проекте «Западная Курна — 2» в Ираке»). Пояснение после тире, двоеточия
    или в скобках отрезается («… — одним лотом», «…: по 10% у…»)."""
    share = str(share or '').strip()
    first = re.split(r'(?<=[»\w)])[.;](?:\s|$)', share, maxsplit=1)[0].strip()
    for cut in (' — ', ': ', ' ('):
        head = first.split(cut)[0].strip()
        if head != first and LEGAL_FORM_IN_SHARE.search(head) and head.count('«') == head.count('»') \
                and not re.search(r'\s(?:и|или|а)$', head):
            first = head
    if first and len(first) <= 160 and SHARE_HEAD.match(first) and LEGAL_FORM_IN_SHARE.search(first):
        return first
    if first and len(first) <= 100 and SHARE_PCT_HEAD.match(first):
        return first
    return ''


def deal_subject_head(deal):
    """Запись доли карточки для строки «Предмет» — '' если ее нет."""
    return subject_share_head((deal.get('eco') or {}).get('share'))


def is_listing(deal):
    """Лот на торгах без покупателя — еще не сделка (владелец, 3 октября 2026)."""
    return str(deal.get('type') or '') == 'Продажа с торгов' and deal.get('status') != 'Закрыта'


def buyer_not_yet(deal):
    """Актив выставлен на продажу, сделки еще нет: стандарт заголовка — «Y выставлен на продажу»
    (title_standard), статус — обсуждается или объявлена (владелец, 14 декабря 2026, Finn Flare:
    «с какой стати покупатель „не раскрыт“? Его же еще нет»)."""
    return str(deal.get('status') or '') in ('Обсуждается', 'Объявлена') \
        and bool(FOR_SALE_TITLE.search(str(deal.get('title') or '')))


def absent_buyer_text(deal):
    """Что пишется в строке покупателя, когда его нет в карточке:
    лот на торгах — «определится на торгах»; актив только выставлен на продажу —
    «пока не определен»; иначе — «не раскрыт» (покупатель есть, но не назван)."""
    if is_listing(deal):
        return 'определится на торгах'
    if buyer_not_yet(deal):
        return 'пока не определен'
    return 'не раскрыт'


def _plain(text):
    import html
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', str(text or '')))).strip()


def post_line(post_html, label):
    """Строка поста с подписью `label` («Предмет», «Покупатель») без разметки, или None."""
    for line in str(post_html or '').splitlines():
        plain = _plain(line)
        if plain.startswith(label + ':'):
            return plain
    return None


def _norm(text):
    """Для сравнения строки поста с записью: без регистра, кавычки «» одного вида."""
    t = _plain(text).replace('„', '«').replace('“', '»').replace('"', '«')
    return drop_final_dot(t).casefold()


def post_line_problems(deal, post_html, jv=False):
    """Нарушения правил строк сторон и предмета в ГОТОВОМ посте — список (код, текст).

    Одна проверка на приемку новой карточки и на тест по всей базе: правило, которое здесь
    не проверено, ничем не закреплено (урок 13–14 декабря 2026: Finn Flare, «Западная Курна»,
    «не раскрыт» у актива на продаже — все три записаны словами, а печатались иначе)."""
    out = []
    head = deal_subject_head(deal)
    subj = post_line(post_html, 'Предмет')
    # Исключения по устройству поста: у СП доли идут отдельной строкой «Доли»; у карточки с
    # заданным именем предмета (`target_label`) общества названы прямо в строке «Предмет».
    skip = jv or (deal.get('target_label') and subj and LEGAL_FORM_IN_SHARE.search(subj))
    if head and subj is not None and not skip and _norm(head) not in _norm(subj):
        out.append(('post_subject_entity',
                    'строка «%s», а запись доли (eco.share) начинается с «%s» — «Предмет» печатает общество и '
                    'долю (docs/channel_post_lines.md)' % (subj, head)))
    buyer = post_line(post_html, 'Покупатель')
    want = absent_buyer_text(deal)
    if buyer is not None and buyer.endswith(': не раскрыт') and want != 'не раскрыт':
        out.append(('post_buyer_absent',
                    'строка «%s», а у карточки покупателя еще нет — «Покупатель: %s» '
                    '(docs/channel_post_lines.md)' % (buyer, want)))
    return out
