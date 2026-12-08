"""Карточка так, как ее видит читатель на сайте: три экрана и пост, текстом.

Нужна второму читателю (`second_reading.py --queue`): до 27 октября 2026 он
получал поля с вопросом к каждому и не видел карточку целиком — «Обзор» с
«Не раскрыта» рядом с «Экономистом» с 1,427 млрд ₽ («Агропромкредит») по
полям читался нормально. Порядок и подписи — как в `static/index.html`
(renderDeal: «Обзор» и «Финансы» — с 28 октября 2026); пустые значения («—») не
показываются, как и на экране.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'publish'))
import format_post  # noqa: E402

EMPTY = {'', '—', '-', '–', 'None'}


def has(v):
    return isinstance(v, str) and v.strip() not in EMPTY


def _row(label, v):
    return ['%s: %s' % (label, v.strip())] if has(v) else []


def _norm(v):
    return re.sub(r'\s+', '', str(v or '')).lower()


def render_screens(card, companies):
    seller, asset, buyer = format_post.party_names(card, companies)
    eco, law = card.get('eco') or {}, card.get('law') or {}
    listing = card.get('type') == 'Продажа с торгов' and card.get('status') != 'Закрыта'
    out = ['ШАПКА', '%s · %s · %s' % (card.get('date') or 'дата не указана', card.get('status') or 'статус не указан', card.get('ind') or ''),
           '%s → %s' % (buyer or '?', asset or '?'), card.get('title') or '', 'Тип: %s' % (card.get('type') or ''), '',
           'ОБЗОР', '%s: %s' % ('Начальная цена лота' if listing else 'Сумма',
                                 card.get('sum') if has(card.get('sum')) else 'Не раскрыта')]
    # Подпись покупателя — как на плашке сайта: у передачи в управление это
    # «Управляющая компания» (владелец, 6 ноября 2026).
    buyer_label = {'management': format_post.manager_label(buyer), 'custody': 'Временный управляющий'}.get(
        format_post.deal_kind(card), 'Покупатель')
    out += _row('Продавец', seller) + _row('Предмет сделки', card.get('asset') or asset) + _row(buyer_label, buyer)
    # С 28 октября 2026 на сайте две вкладки: «Обзор» (стороны, структура,
    # согласования, условия, консультанты, цель, контекст) и «Финансы»
    # (сумма и оценка, доля, показатели из статьи, форма расчетов,
    # финансовые консультанты, отчетность сторон).
    advs = [a for a in (law.get('adv') or []) if isinstance(a, list) and len(a) > 1 and re.search(r'финанс|инвест', str(a[0]), re.I)]
    legal = [a for a in (law.get('adv') or []) if isinstance(a, list) and len(a) > 1 and a not in advs]
    out += _row('Как устроена сделка', law.get('struct')) + _row('Статус', card.get('status'))
    if legal or advs:
        out.append('Команда сделки: ' + '; '.join('%s — %s' % (a[1], a[0]) for a in legal + advs))
    out += (_row('Предмет / доля', eco.get('share')) + _row('Согласования', law.get('appr')) + _row('Условия сделки', law.get('terms'))
            + _row('Цель сделки', eco.get('rationale')) + _row('Контекст', eco.get('context')) + _row('Дополнительно', card.get('extra'))
            + ([] if advs else _row('Финансовый консультант', eco.get('finadv'))))
    # «Финансы» — только деньги (владелец, 28 октября 2026).
    out += ['', 'ФИНАНСЫ']
    if has(eco.get('sum')) and (listing or _norm(eco.get('sum')) != _norm(card.get('sum'))):
        out += _row('Начальная цена лота' if listing else 'Сумма сделки', eco.get('sum'))
    out += (_row('Цена', eco.get('price_per_share')) + _row('Оценка и дисконт', eco.get('val')) + _row('Показатели компании', eco.get('target_fin'))
            + _row('Форма расчетов', eco.get('fin')))
    out += ['', 'ПОСТ В КАНАЛ']
    try:
        # Заданный текст поста (`post_override`) — тот, что уйдет: второе чтение обязано
        # читать его, а не автоформат (11 ноября 2026, «О23» / Ozon, g90767425) — так же,
        # как `send_drafts.draft_post_text`.
        post = (format_post.with_card_link(format_post.strip_platform_links(card['post_override']), card)
                if card.get('post_override') else format_post.render(card, companies))
        post = re.sub(r'<a href="([^"]*)">([^<]*)</a>', r'\2 (\1)', post)
        out.append(re.sub(r'<[^>]+>', '', post))
    except Exception as e:  # noqa: BLE001
        out.append('Пост не собирается: %s' % e)
    return '\n'.join(out)
