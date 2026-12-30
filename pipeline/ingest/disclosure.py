# -*- coding: utf-8 -*-
"""Сообщения о существенных фактах — по ИНН компании, одной командой.

ЗАЧЕМ (владелец, 29 декабря 2026: «нельзя чтобы собирались бедные сделки… почему первый не
нашел официальное раскрытие Селектела?»). Карточка g44155306 вышла в канал с «Продавец: не
раскрыт»: e-disclosure.ru закрыт от роботов, чтение на нем остановилось. А те же сообщения
открыто отдает лента ПРАЙМ — у любого эмитента, в том числе того, кто публикуется через
Интерфакс (проверено на «Медси», Альфа-Банке и «Селектеле»).

    python3 pipeline/ingest/disclosure.py --card g44155306        # все стороны карточки с ИНН
    python3 pipeline/ingest/disclosure.py 7810962785 --date 2026-12-29
    python3 pipeline/ingest/disclosure.py 7810962785 --from 2026-12-01 --to 2026-12-29 --all

Печатает список сообщений за дни вокруг даты (по умолчанию 14 до и 7 после) и ПОЛНЫЙ ТЕКСТ тех,
что могут говорить о сделке: доли и голоса, цена, решения о крупных сделках, размещение акций.
Последняя строка — готовая заметка для `accepted_notes.checked.disclosure`; приемка
(`accept_card`, находка `disclosure_unchecked`) без нее карточку с акционерным обществом
не пропускает.
"""
import concurrent.futures
import html
import json
import os
import re
import subprocess
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SITE = 'https://disclosure.1prime.ru/Portal/'
DAYS_BEFORE, DAYS_AFTER, MAX_TEXTS = 14, 7, 12

# Сообщения, где бывают продавец, доля, цена и день сделки. Купоны, рейтинги и погашения — нет.
ABOUT_DEAL = re.compile(
    r'голос|дол[яиюе]\b|контрол|крупн\w+ сделк|заинтересован|существенн\w+ сделк|приобретени|отчуждени|'
    r'оферт|выкуп|дополнительн\w+ (?:акци|выпуск)|размещени|совет\w* директоров|решени\w+ (?:общих|единственного)|'
    r'реорганизац|влияние на стоимость', re.I)
# Эти читаются первыми: у банка сотня сообщений за три недели, и предел текстов съели бы облигации.
FIRST = re.compile(r'голос|крупн\w+ сделк|заинтересован|отчуждени|приобретени|оферт|выкуп|доли', re.I)
BONDS = re.compile(r'купон|погашени|рейтинг|выплаченн\w+ доход|начисленн\w+ доход', re.I)
NOTE_SOURCE = re.compile(r'disclosure\.1prime\.ru|azipi\.ru|disclosure\.skrin\.ru|disclosure\.py', re.I)


def fetch(url):
    r = subprocess.run(['curl', '-sL', '--fail', '-m', '40', '-A', 'Mozilla/5.0', url], capture_output=True)
    if r.returncode:
        raise OSError('лента не ответила (curl %d): %s' % (r.returncode, url))
    try:
        return r.stdout.decode('utf-8')
    except UnicodeDecodeError:
        return r.stdout.decode('cp1251', 'replace')


def plain(markup):
    t = re.sub(r'(?s)<(script|style)\b.*?</\1>|<!--.*?-->', ' ', markup)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip()


def parse_list(page):
    """[(день ISO, название сообщения, адрес)] со страницы эмитента."""
    out = []
    for row in re.findall(r'(?s)<tr[^>]*>((?:(?!<tr\b).)*?)</tr>', page):
        link = re.search(r'GetMessage\.aspx\?[^"\'\s>]+', html.unescape(row))
        text = plain(row)
        day = re.search(r'\b(\d\d)\.(\d\d)\.(\d{4})\b', text)
        if not (link and day):
            continue
        title = re.sub(r'^\d+\s+', '', text[:day.start()]).strip()
        url = SITE + link.group(0).replace('{', '%7B').replace('}', '%7D')
        out.append(('%s-%s-%s' % day.groups()[::-1], title, url))
    return out


def message_text(page):
    t = plain(page)
    for mark in ('2. Содержание сообщения', 'Содержание сообщения', '1. Общие сведения'):
        if mark in t:
            return t[t.index(mark):]
    return t


def company_page(inn):
    return SITE + 'Default.aspx?emid=' + str(inn)


def messages(inn, since, until, get=fetch):
    page = get(company_page(inn))
    if 'GetMessage' not in page and str(inn) not in page:
        raise OSError('страница эмитента %s не похожа на ленту — проверьте %s' % (inn, company_page(inn)))
    return [m for m in parse_list(page) if since <= m[0] <= until]


def party_inns(card, companies, registry):
    """{ИНН: имя} сторон карточки, известных реестру."""
    inns = {r.get('company_id'): r.get('inn') for r in registry if r.get('inn')}
    out = {}
    for f in ('target', 'asset_id', 'buyer', 'seller_id'):
        cid = card.get(f)
        if cid and inns.get(cid):
            out[str(inns[cid])] = (companies.get(cid) or {}).get('name') or cid
    return out


def find_card(card_id):
    base = json.load(open(os.path.join(ROOT, 'static', 'data', 'deals_promoted.json'), encoding='utf-8'))
    path = os.path.join(ROOT, 'static', 'data', 'pending.json')
    cards = (json.load(open(path, encoding='utf-8')).get('cards') or []) if os.path.exists(path) else []
    for c in cards + base['deals']:
        if c.get('id') == card_id:
            return c, base.get('companies') or {}
    raise SystemExit('карточки %s нет ни в очереди, ни в базе' % card_id)


def window(day):
    d = date.fromisoformat(day if len(day) == 10 else (day + '-01-01')[:10])
    return (d - timedelta(days=DAYS_BEFORE)).isoformat(), (d + timedelta(days=DAYS_AFTER)).isoformat()


def report(inns, since, until, everything=False, get=fetch):
    """Печатает и возвращает (заметка для приемки или None, если хоть одна лента не ответила)."""
    parts, failed = [], []
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        lists = {inn: pool.submit(messages, inn, since, until, get) for inn in inns}
        for inn, name in inns.items():
            try:
                rows = lists[inn].result()
            except OSError as e:
                failed.append('%s (%s)' % (name, e))
                continue
            print('\n%s, ИНН %s: сообщений с %s по %s — %d' % (name, inn, since, until, len(rows)))
            for d, title, _u in rows:
                print('  %s  %s' % (d, title[:150]))
            read = [r for r in rows if everything or (ABOUT_DEAL.search(r[1]) and not BONDS.search(r[1]))]
            read.sort(key=lambda r: not FIRST.search(r[1]))   # порядок внутри групп — по дням, как в ленте
            if len(read) > MAX_TEXTS:
                print('  ! о сделке могут говорить %d сообщений, показаны первые %d — сузьте даты' % (len(read), MAX_TEXTS))
            futures = [(r, pool.submit(get, r[2])) for r in read[:MAX_TEXTS]]
            for (d, title, url), f in futures:
                print('\n### %s %s\n%s' % (d, title[:200], url))
                try:
                    print(message_text(f.result())[:6000])
                except OSError as e:
                    failed.append(str(e))
            parts.append('%s (ИНН %s) — %d, прочитано %d' % (name, inn, len(rows), min(len(read), MAX_TEXTS)))
    if failed:
        print('\nНЕ ПРОЧИТАНО: ' + '; '.join(failed) + ' — повторите; пока лента не ответила, «не раскрыт» писать рано.')
        return None
    return ('сообщения о существенных фактах с %s по %s, disclosure.1prime.ru: %s; о сделке в них: <впишите, что '
            'сказано о продавце, доле, цене и дне — или «ничего»>' % (since, until, '; '.join(parts)))


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    if opt('--card'):
        import fns_registry
        card, companies = find_card(opt('--card'))
        inns = party_inns(card, companies, fns_registry.REGISTRY)
        day = str(card.get('date') or date.today().isoformat())
        if not inns:
            print('У сторон карточки нет ИНН в реестре: найдите их — python3 pipeline/fns_owners.py --find "<имя>" — '
                  'и вызовите disclosure.py <ИНН> --date %s' % day)
            return 1
    else:
        inns = {a: a for a in argv if re.fullmatch(r'\d{10}', a)}
        day = opt('--date') or date.today().isoformat()
        if not inns:
            print(__doc__)
            return 1
    since, until = window(day)
    note = report(inns, opt('--from') or since, opt('--to') or until, '--all' in argv)
    if note:
        print('\nДЛЯ ПРИЕМКИ (accepted_notes.checked.disclosure):\n' + note)
    return 0 if note else 1


sys.path.insert(0, os.path.join(ROOT, 'pipeline'))

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
