# -*- coding: utf-8 -*-
"""Приток, предварительный отсев «сомнительного» сырья — шаг D
(MILESTONES_BRIEF.md, между `promote.py` и `send_drafts.py`).

ЗАЧЕМ. Владелец 21 августа: «Может хотя бы какую-то предварительную работу
проделывать прежде чем такое отправлять?» — про сырье вроде «Выкуп, каравай
и икона в банкетном зале. Какие свадьбы сейчас в моде» в консоли «на
решение». Механический фильтр (`classify.py`) ловит форму («выкуп»,
«приобрел»), но не смысл — «предварительная работа» здесь означает чтение
моделью, а не новую регулярку: то же разделение, что уже записано в
CLAUDE.md («механика отвечает за форму и запрет, чтение — за смысл»).

ЧТО ДЕЛАЕТ ЭТОТ ФАЙЛ, А ЧТО — РУТИНА. Файл только ПОКАЗЫВАЕТ несрешенное
сырье с контекстом (причины ворот + лучшее совпадение с уже существующей
карточкой через `matcher.match`) и ПРИМЕНЯЕТ решения, переданные явно
(`--drop`/`--enrich`). Суждение «это мусор» / «это сделка» / «это
дополнение к уже известной карточке» делает рутина (агент), читая вывод, —
как и everywhere в этом проекте, где нужен смысл, а не форма.

ТРИ ИСХОДА, КОТОРЫЕ РУТИНА ВЫБИРАЕТ САМА:
  1. МУСОР УВЕРЕННО (свадьбы, кладбища, макроэкономика, гайды «сколько
     стоит», спорт, политика без сделки) — `--drop <id> [<id> ...]
     --reason "..." --write`. Помечается `decided_raw[id]='auto-drop'` —
     ОТДЕЛЬНОЕ от ручного 'drop' значение: аудит должен различать, кто
     решил, человек или рутина (если понадобится откатить один класс
     автоматических решений, не трогая ручные).
  2. ПОХОЖЕ НА СДЕЛКУ ИЛИ НЕПОНЯТНО — не трогать: `send_drafts.py`
     покажет как обычно. ПРИ СОМНЕНИИ — ПОКАЗЫВАТЬ, а не отбрасывать:
     терять сделку молча дороже, чем показать человеку лишнее.
  3. СОВПАДАЕТ С УЖЕ СУЩЕСТВУЮЩЕЙ КАРТОЧКОЙ (случай Alumni Partners/
     «Полекс»: объявление консультанта об уже известной сделке) —
     `--enrich <draft_id>=<deal_id> --write`. Не идет в консоль как
     «новая сомнительная»; рутина сама читает статью тем же прогоном и
     переносит факты в `<deal_id>` через `review.py`. Флаг ТОЛЬКО
     помечает черновик решенным (чтобы не спросить снова) — сама работа
     чтения и обогащения этим файлом не делается.
     С 6 ноября 2026 такую новость сначала сравнивает с карточкой по фактам
     `card_news.py` (его вызывает `send_drafts.py`): нового нет — снята,
     новое есть — владельцу уходит предложение «добавить в карточку», не
     решено механикой — она в `card_news.py --queue`. Список ниже говорит,
     что с новостью уже стало; `--enrich` остается для ручного случая.

ПЕРЕД ВКЛЮЧЕНИЕМ В РУТИНУ — ЗАМЕР, НЕ МНЕНИЕ (см. MILESTONES_BRIEF.md,
раздел D): прогнать критерий «мусор уверенно» по уже принятым решениям
владельца в `moderation_state.json` (~100 его вчерашних 'drop' + все
'take') и убедиться, что ни один 'take' не попал бы под авто-drop.

Запуск:
    python3 pipeline/ingest/raw_screen.py                 # список на решение
    python3 pipeline/ingest/raw_screen.py --limit 40       # ограничить список
    python3 pipeline/ingest/raw_screen.py --drop d1 d2 --reason "свадьбы, не сделка" --write
    python3 pipeline/ingest/raw_screen.py --enrich d3=g123abc --write
"""
import argparse
import json
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import match as matcher  # noqa: E402
import promote  # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
HOLD_DIR = os.path.join(ROOT, 'data', 'inbox', 'hold')


def all_raw_drafts():
    """Все черновики сырья по всем hold-файлам, БЕЗ дублей по draft_id —
    один и тот же недорешенный черновик переносится вперед каждый день,
    пока по нему нет решения (см. урок approve.py от 21 августа, там же
    дедуп на сборке `raw_all`)."""
    seen_ids, out = set(), []
    if not os.path.isdir(HOLD_DIR):
        return out
    for name in sorted(os.listdir(HOLD_DIR)):
        if not name.endswith('.json'):
            continue
        for d in json.load(open(os.path.join(HOLD_DIR, name), encoding='utf-8')).get('drafts', []):
            did = str(d.get('draft_id'))
            if did and did not in seen_ids:
                seen_ids.add(did)
                out.append(d)
    return out


def undecided(state=None):
    """Сырье, которое `send_drafts.py` показал бы дальше: не решено ни по
    draft_id, ни по заголовку, не дубль внутри партии. Та же фильтрация,
    что в `send_drafts.build_plan()` — держать в одном месте нельзя (файлы
    разных рутин), но логика обязана совпадать дословно."""
    state = state if state is not None else promote.load_state()
    import readiness
    # Показанное владельцу (`raw_titles` = 'sent') отсеву не предлагается: по
    # нему решает человек, `apply_drop` такую новость все равно не снимет.
    shown = {k for k, v in (state.get('raw_titles') or {}).items() if v == 'sent'}
    return [d for d in readiness.undecided_raw(all_raw_drafts(), state)
            if promote.raw_key(d.get('title')) not in shown]


def best_match(draft, idx):
    """Лучшее совпадение с уже существующей карточкой (база + очередь) —
    подсказка рутине для исхода 3 («это дополнение, а не новая сделка»),
    не решение: `matcher.match` считает дублем не только буквальные
    повторы, порог подобран замером в match.py."""
    src = draft.get('src') or []
    found, why = matcher.match(
        {'title': draft.get('title'), 'date': draft.get('date'),
         'url': src[0][1] if src and len(src[0]) > 1 else None,
         'buyer': draft.get('buyer_name'), 'asset': draft.get('asset'),
         'seller': draft.get('seller'), 'status': draft.get('status')}, idx)
    return found, why


def build_index():
    data = json.load(open(DATA, encoding='utf-8'))
    pending = promote.load_pending()
    idx = matcher.index_base(data['deals'] + pending['cards'],
                             data.get('companies'), data.get('match_keys'))
    return idx


def card_match(d, idx, cards):
    """Карточка, на этап или дополнение которой похожа новость: (id, почему) или (None, ...)."""
    found, why = best_match(d, idx)
    if not found:
        # Та же сверка заголовков, что у send_drafts: такая новость ждет
        # притока ENRICH_WAIT_H часов, потом идет в консоль (30 октября 2026).
        found, title = promote.card_same_news(d.get('title'), cards)
        why = 'похожий заголовок: «%s»' % str(title or '')[:70] if found else why
    return found, why


def unread_drop_refusal(flagged, reason):
    """Отказ отсеять новость, похожую на дополнение к карточке, без чтения статьи.

    2 декабря 2026: рутина забора отсеивала такие новости как «повтор» по одному
    заголовку, и новые факты (спецкомитет «Циана», подробности продажи НСПК) в
    карточки не попадали — владелец заметил сам. Отсеять можно, только прочитав:
    в причине слово «прочитано» и что именно сверено. Пусто — можно отсеивать."""
    if not flagged or 'прочитан' in (reason or '').lower():
        return ''
    return ('ОТКАЗ: похоже на этап или дополнение к карточке — %s. Сначала прочитайте статью: '
            'новое есть — --enrich <draft>=<карточка> --added --quote «…»; нового нет — '
            '--enrich <draft>=<карточка> --nothing-new или --drop с причиной «прочитано: нового нет — …».'
            % ', '.join('%s → %s' % (i, c) for i, c in flagged))


def render_list(limit=None):
    state = promote.load_state()
    idx = build_index()
    items = undecided(state)
    if limit:
        items = items[:limit]
    if not items:
        print('Несрешенного сырья нет.')
        return
    print('Несрешенного сырья: %d%s\n' % (len(undecided(state)),
          ' (показаны первые %d)' % limit if limit and len(undecided(state)) > limit else ''))
    data = json.load(open(DATA, encoding='utf-8'))
    cards = promote.known_card_titles(promote.load_pending().get('cards') or [], data.get('deals') or [])
    waiting = state.get('enrich_wait') or {}
    for d in items:
        found, why = card_match(d, idx, cards)
        print('draft_id=%s' % d.get('draft_id'))
        print('  заголовок: %s' % str(d.get('title'))[:200])
        print('  дата: %s | источник: %s' % (
            d.get('date'), (d.get('src') or [[None, None]])[0][1] if d.get('src') else '—'))
        reasons = d.get('hold_reasons') or []
        if reasons:
            print('  причина не пропущена автоматически: %s' % '; '.join(reasons))
        known = (state.get('card_news') or {}).get(str(d.get('draft_id')))
        if found and known:
            print('  СРАВНЕНА С КАРТОЧКОЙ %s: %s — %s (card_news.py)'
                  % (known.get('deal_id'), known.get('outcome'), known.get('reason')))
        elif found:
            print('  ПОХОЖЕ НА ЭТАП ИЛИ ДОПОЛНЕНИЕ к %s (%s) — прочитать статью: новое есть — '
                  '--enrich; ничего нового — --drop с причиной «прочитано: нового нет — …»; другая сделка — не трогать, уйдет в консоль%s'
                  % (found, why, ' (ждет с %s)' % waiting[str(d.get('draft_id'))]['since'][:16]
                     if str(d.get('draft_id')) in waiting else ''))
        print()


def shown_or_decided(ids, shown):
    """Номера из `ids`, которые автоотсеву трогать нельзя: уже показаны в
    консоли (`shown`) или по ним на сайте лежит решение человека."""
    out = [i for i in ids if i in shown]
    try:
        import approve
        decisions, _handle = approve.fetch_decisions()
    except Exception:
        decisions = []
    decided = {str(d.get('deal_id')) for d in decisions if d.get('verdict') in ('take', 'drop')}
    return out + [i for i in ids if i in decided and i not in out]


def apply_drop(ids, reason, write):
    state = promote.load_state()
    drafts_by_id = {str(d.get('draft_id')): d for d in all_raw_drafts()}
    missing = [i for i in ids if i not in drafts_by_id]
    if missing:
        print('ОТКАЗ: черновиков нет в hold-файлах: %s' % ', '.join(missing))
        return 1
    if 'прочитан' not in (reason or '').lower():
        idx = build_index()
        data = json.load(open(DATA, encoding='utf-8'))
        cards = promote.known_card_titles(promote.load_pending().get('cards') or [], data.get('deals') or [])
        known = state.get('card_news') or {}
        flagged = [(i, card_match(drafts_by_id[i], idx, cards)[0]) for i in ids if i not in known]
        refusal = unread_drop_refusal([(i, c) for i, c in flagged if c], reason)
        if refusal:
            print(refusal)
            return 1
    # ПОКАЗАННОЕ ВЛАДЕЛЬЦУ АВТООТСЕВ НЕ ТРОГАЕТ (16 ноября 2026: забор отсеял
    # новость о ТК Prisma через 8 минут после «Это сделка»). Новость, которая
    # уже ушла в консоль или по которой на сайте лежит решение, — не наша:
    # по ней решает человек, а молчание ее и так не публикует.
    shown = set(str(x) for x in state.get('sent_raw') or []) | set(state.get('raw_sent_titles') or {})
    human = shown_or_decided(ids, shown)
    if human:
        # Не трогаем только сами показанные; остальные из списка отсеиваем (18 ноября 2026:
        # отказ на весь список пропустил в консоль семь новостей, которые надо было выбросить).
        print('НЕ ТРОГАЮ: новость уже показана в консоли или по ней есть решение — решает человек: %s'
              % ', '.join(human))
        ids = [i for i in ids if i not in human]
        if not ids:
            return 1
    print('ВЫКИДЫВАЮ (авто, причина: %s):' % (reason or '(без причины)'))
    for i in ids:
        print('  %s | %s' % (i, str(drafts_by_id[i].get('title'))[:100]))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    for i in ids:
        state.setdefault('decided_raw', {})[i] = 'auto-drop'
        state.setdefault('raw_titles', {})[promote.raw_key(drafts_by_id[i].get('title'))] = 'auto-drop'
        state.setdefault('auto_drop_reasons', {})[i] = reason or ''
    promote.save_state(state)
    print('Записано: %d.' % len(ids))
    return 0


# «ДОПОЛНЕНИЕ» — НЕ СПОСОБ ЗАКРЫТЬ НОВОСТЬ, А УТВЕРЖДЕНИЕ, КОТОРОЕ НАДО ДОКАЗАТЬ.
# 23 ноября 2026: сырье d02193838 (ЗПИФ «Цифровые горизонты» вышел из
# «Юрента», 10,49% перешли МТС) владелец утром признал сделкой, а прогон
# пометил его `enrich:ga95746a3` — «дополнение» к карточке покупки контроля
# 2024 года — и ничего в нее не внес. Сделка пропала до вечера, пока владелец
# не спросил «почему не проработал?». Его правило: «если новость отмечается
# как дополнение к существующей карте, то нужно читать и проверять… таких
# историй больше быть не должно».
#
# Поэтому отметка ставится ПОСЛЕ чтения и только с доказательством:
#   * `--quote` — цитата из прочитанной статьи (не из заголовка);
#   * `--reason` — что именно в новости относится к карточке;
#   * исход назван явно: `--added` (факты уже внесены в карточку через
#     review.py или этапом — адрес новости должен стоять в ее источниках) или
#     `--nothing-new` (в новости нет ничего сверх карточки);
# и механика сама ловит признаки ДРУГОЙ сделки, при которых «ничего нового»
# сказать нельзя: владелец признал сырье сделкой; новость вышла намного позже
# закрытой карточки; в заголовке новости есть доля или сумма, которых в
# карточке нет. В этих случаях годится только `--added` со следом в карточке —
# или новая карточка.
LATER_DAYS = 120          # новость позже закрытой сделки на столько дней — почти наверняка другое событие
MIN_QUOTE, MIN_REASON = 40, 20
_NUM = re.compile(r'\d+(?:[.,]\d+)?\s*(?:%|млн|млрд|тыс)')


def _norm_num(x):
    return re.sub(r'\s+', '', x).replace('.', ',')


def _card_by_id(deal_id):
    data = json.load(open(DATA, encoding='utf-8'))
    for card in data['deals'] + promote.load_pending()['cards']:
        if card.get('id') == deal_id:
            return card
    return None


def _draft_url(draft):
    src = draft.get('src') or []
    return src[0][1] if src and len(src[0]) > 1 else None


def enrich_refusals(draft, card, state, mode):
    """Почему сырье нельзя пометить дополнением к карточке — список причин.
    Пусто — можно. `mode`: 'added' или 'nothing_new'."""
    if card is None:
        return ['карточки с таким id нет ни в базе, ни в очереди']
    out = []
    blob = json.dumps(card, ensure_ascii=False)
    url = _draft_url(draft)
    carried = bool(url) and url in blob
    did = str(draft.get('draft_id'))
    other_deal = []
    if (state.get('decided_raw') or {}).get(did) == 'take':
        other_deal.append('владелец признал это сырье сделкой («в работу»)')
    days = matcher.days_between(draft.get('date'), card.get('date'))
    if days is not None and days > LATER_DAYS and card.get('status') in ('Закрыта', 'Не состоялась') \
            and str(draft.get('date') or '') > str(card.get('date') or ''):
        other_deal.append('новость вышла на %d дн. позже карточки со статусом «%s»' % (days, card.get('status')))
    card_nums = {_norm_num(m) for m in _NUM.findall(blob)}
    fresh = [m for m in _NUM.findall(str(draft.get('title') or '')) if _norm_num(m) not in card_nums]
    if fresh:
        other_deal.append('в заголовке новости есть числа, которых нет в карточке: %s' % ', '.join(fresh[:4]))
    if mode == 'added' and not carried:
        out.append('сказано «факты внесены», но адреса новости нет в источниках и этапах карточки %s — '
                   'сначала внесите факты (review.py / этап), потом ставьте отметку' % card.get('id'))
    if mode == 'nothing_new' and other_deal:
        out.append('«ничего нового» сказать нельзя: ' + '; '.join(other_deal) +
                   '. Это либо новый этап (внесите его в карточку и ставьте --added), либо ДРУГАЯ сделка '
                   '(отметку не ставить, собрать новую карточку)')
    if mode == 'added' and other_deal and not carried:
        out.append('признаки другой сделки: ' + '; '.join(other_deal))
    return out


def apply_enrich(pairs, write, reason='', quote='', mode=None):
    state = promote.load_state()
    drafts_by_id = {str(d.get('draft_id')): d for d in all_raw_drafts()}
    missing = [did for did, _ in pairs if did not in drafts_by_id]
    if missing:
        print('ОТКАЗ: черновиков нет в hold-файлах: %s' % ', '.join(missing))
        return 1
    if mode not in ('added', 'nothing_new'):
        print('ОТКАЗ: назовите исход чтения — --added (факты уже внесены в карточку) или '
              '--nothing-new (в новости нет ничего сверх карточки). Отметка ставится ПОСЛЕ чтения статьи.')
        return 1
    if len(quote.strip()) < MIN_QUOTE or len(reason.strip()) < MIN_REASON:
        print('ОТКАЗ: нужны --quote (цитата из прочитанной статьи, не короче %d знаков) и --reason '
              '(что в новости относится к карточке, не короче %d знаков).' % (MIN_QUOTE, MIN_REASON))
        return 1
    if len(pairs) > 1:
        print('ОТКАЗ: по одной новости за вызов — у каждой своя цитата и свое обоснование.')
        return 1
    refused = False
    for did, deal_id in pairs:
        draft = drafts_by_id[did]
        if quote.strip() in str(draft.get('title') or ''):
            print('ОТКАЗ %s: цитата взята из заголовка — нужна цитата из текста статьи.' % did)
            refused = True
            continue
        why = enrich_refusals(draft, _card_by_id(deal_id), state, mode)
        if why:
            refused = True
            print('ОТКАЗ %s -> %s:' % (did, deal_id))
            for w in why:
                print('   • ' + w)
    if refused:
        return 1
    print('ПОМЕЧАЮ КАК ДОПОЛНЕНИЕ (%s):' % ('факты внесены' if mode == 'added' else 'ничего нового'))
    for did, deal_id in pairs:
        print('  %s -> %s | %s' % (did, deal_id, str(drafts_by_id[did].get('title'))[:100]))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    from datetime import datetime, timezone
    for did, deal_id in pairs:
        state.setdefault('decided_raw', {})[did] = 'enrich:%s' % deal_id
        state.setdefault('raw_titles', {})[promote.raw_key(drafts_by_id[did].get('title'))] = 'enrich:%s' % deal_id
        state.setdefault('enrich_log', {})[did] = {
            'deal_id': deal_id, 'mode': mode, 'reason': reason.strip(), 'quote': quote.strip(),
            'url': _draft_url(drafts_by_id[did]),
            'at': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    promote.save_state(state)
    print('Записано: %d.' % len(pairs))
    return 0


def main(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--limit', type=int, default=None)
    p.add_argument('--drop', nargs='+', default=None, metavar='DRAFT_ID')
    p.add_argument('--reason', default='')
    p.add_argument('--enrich', nargs='+', default=None, metavar='DRAFT_ID=DEAL_ID')
    p.add_argument('--quote', default='')
    p.add_argument('--added', action='store_true')
    p.add_argument('--nothing-new', dest='nothing_new', action='store_true')
    p.add_argument('--write', action='store_true')
    args = p.parse_args(argv)

    if args.drop:
        return apply_drop(args.drop, args.reason, args.write)
    if args.enrich:
        pairs = []
        for item in args.enrich:
            assert '=' in item, '--enrich требует вид draft_id=deal_id, получено %r' % item
            did, deal_id = item.split('=', 1)
            pairs.append((did, deal_id))
        mode = 'added' if args.added else ('nothing_new' if args.nothing_new else None)
        return apply_enrich(pairs, args.write, args.reason, args.quote, mode)
    render_list(args.limit)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
