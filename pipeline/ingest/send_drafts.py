# -*- coding: utf-8 -*-
"""Приток, шаг 6: консоль основателей в Telegram — три типа сообщений.

ЗАЧЕМ ИМЕННО ТРИ. Просьба владельца: группа должна работать консолью, и
сообщения в ней должны различаться с первого взгляда. У одной сделки два
разных артефакта с разными решениями, и есть третий поток, который раньше
вообще не доходил до людей:

  📣 [пост <id>] — ПРОЕКТ ПОСТА В КАНАЛ. Кнопки: «пост в канал» / «без
     поста». Ответ на это сообщение своим текстом заменяет текст поста и
     одновременно одобряет карточку. «Без поста» — карточка выйдет на сайт,
     а канал промолчит (телеграм-состояние засеется как бэклог).

  🗂 [карточка <id>] — ПРОЕКТ КАРТОЧКИ САЙТА: поля + ссылка на предпросмотр.
     Кнопки: «опубликовать» / «придержать». Ответ на это сообщение — ЗАМЕТКА:
     ее читает суточная рутина притока и применяет через review.py с его
     механическими проверками цитат, а не пишет в базу напрямую.

  ⚠️ [сырье <draft_id>] — СОМНИТЕЛЬНАЯ СДЕЛКА: черновик, который ворота НЕ
     пропустили, с причиной. Раньше эти 29 штук лежали файлом в git, и
     смотреть их можно было только в репозитории. Кнопки: «это сделка — в
     работу» (черновик станет карточкой предпросмотра и придет сюда же
     сообщениями 📣 и 🗂) / «не сделка — убрать» (больше не покажется).
     Ответ — заметка для рутины притока, как у карточки.

КАК ВОЗВРАЩАЕТСЯ РЕШЕНИЕ. Кнопка или ответ приходят вебхуком на сайт, сайт
пишет их в таблицу moderation_decisions; рутина публикации забирает решения
по /api/moderation/decisions и применяет approve.py. Напрямую из контейнера
рутины решения не прочитать: база сайта в приватной сети хостинга. Решение
дописывается в само сообщение группы («— ✅ Одобрено (Борис)»), чтобы второй
человек видел, что первый уже нажал.

МОЛЧАНИЕ НЕ ПУБЛИКУЕТ НИЧЕГО (с 12 ноября 2026, решение владельца: «Отмени
правило молчания 1 день что выпускается пост. Теперь если вдруг мы не
отреагировали, то пиши мне и артему в личку, что такой-то пост не
опубликован»). Карточка без решения ждет; через сутки
pipeline/publish/remind_undecided.py напоминает владельцу и партнеру в личку.
Сырье по таймауту не публиковалось и раньше: ворота его не пропустили.

Запуск:
    python3 pipeline/ingest/send_drafts.py            # план без отправки
    python3 pipeline/ingest/send_drafts.py --write    # отправить
    python3 pipeline/ingest/send_drafts.py --resend <id> [--write]  # показать карточку заново
"""
import json
import os
import re
import sys
import time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)                                  # telegram_endpoint в корне
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'publish'))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))        # console_topics

import card_twin                                         # noqa: E402
import channels                                          # noqa: E402
import console_topics                                     # noqa: E402
import format_post                                       # noqa: E402
import promote                                           # noqa: E402
import readiness                                         # noqa: E402
import telegram_endpoint                                 # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
HOLD_DIR = os.path.join(ROOT, 'data', 'inbox', 'hold')
SITE = os.environ.get('APP_BASE_URL', 'https://projectcompass.ru').rstrip('/')


def reviewers():
    """Личные id владельца и партнера — ПРАВО решать, а не адрес отправки.
    Проверяется вебхуком по from.id: в группе chat.id один на всех."""
    return [x.strip() for x in os.environ.get('TELEGRAM_REVIEW_CHAT_IDS', '').split(',') if x.strip()]


def send_targets():
    """Куда слать — pipeline/console_topics.console_chats()."""
    return console_topics.console_chats()


# --- три типа сообщений -----------------------------------------------------
def field(label, value):
    return '%s: %s\n' % (label, value) if value else ''


def goes_to_channel(card):
    """Дойдет ли карточка до канала, если ее одобрить. Тот же гейт, что в
    send_telegram.py: сделка не первой свежести (`format_post.is_fresh`,
    30 дней по дате самой сделки; год без месяца свежим не считается) в
    канал не публикуется вовсе — кроме поста, который владелец продиктовал
    сам (`post_override`)."""
    return bool(card.get('post_override')) or format_post.is_fresh(card)


def _channel_gate_line(card):
    """Почему поста не будет — с возрастом сделки и с выходом, если он нужен.

    Владелец 7 сентября 2026: пришел черновик карточки про ТЦ «Родник» и
    «Алмаз» за 6 млрд ₽, а черновика поста не пришло — «это как?». Строка об
    этом в сообщении БЫЛА, но стояла обычным предложением между ссылкой на
    предпросмотр и подписью про кнопки, и читалась как еще одна служебная
    фраза. Правило она называла верно (сам владелец его и задал 5 сентября:
    не первой свежести сделки в канал не идут вовсе, иначе подписчики,
    пришедшие за новостями, отписываются), но не говорила ни насколько
    сделка старая, ни что делать, если пост все-таки нужен."""
    age = None
    raw = str(card.get('date') or '')[:10]
    try:
        age = (date.today() - date.fromisoformat(raw)).days
    except ValueError:
        pass
    how_old = ('сделке %d %s' % (age, _plural_days(age)) if age is not None
               else 'у сделки известен только год')
    # Тот же порог, что в format_post.is_fresh (аудит 1 ноября 2026, бэклог
    # D5): у свежей карточки притока предел — 180 дней от даты сделки, а не
    # 30; строка с «30 днями» о сделке 40-дневной давности, которая в канал
    # как раз пойдет, вводила бы владельца в заблуждение.
    limit = format_post.fresh_limit_days(card)
    return ('\n⛔ Поста в канал не будет: %s, а в канал идут только сделки не '
            'старше %d %s — иначе подписчики, пришедшие за новостями, видят '
            'архив. На сайт карточка выйдет как обычно.\n'
            'Если пост все-таки нужен — ответьте на это сообщение своим '
            'текстом, он и станет постом.\n'
            % (how_old, limit, _plural_days(limit)))


def _plural_days(n):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return 'день'
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return 'дня'
    return 'дней'


def card_message(card, companies=None):
    """🗂 Проект карточки сайта: поля + предпросмотр. Ответ = заметка.

    Стороны берутся ТАК ЖЕ, КАК ИХ УВИДИТ ЧИТАТЕЛЬ (`format_post.party_names`),
    а не из текстовых полей `buyer_name`/`asset` напрямую. Найдено 7 сентября
    2026 на карточке «Базис»/Proto: когда стороны привязаны к профилям
    компаний — то есть сделаны ПРАВИЛЬНО — текстовые поля пусты, и в консоли
    строки «Покупатель» и «Предмет» просто исчезали. Хорошо собранная карточка
    выглядела в консоли хуже плохо собранной, и решение по ней принималось
    вслепую — ровно тот класс, что уже записан в CLAUDE.md про поле,
    заполненное в данных и не показанное на экране."""
    src = next((s[1] for s in card.get('src') or [] if len(s) > 1), '')
    seller, asset, buyer = format_post.party_names(card, companies or {})
    # «Предмет» в консоли — тот же, что в посте: общество и доля из eco.share (владелец,
    # 13 декабря 2026, Finn Flare: карточка в консоли показывала «Предмет: Finn Flare»).
    asset = format_post.subject_share_head((card.get('eco') or {}).get('share')) or asset
    sides = field('Покупатель', buyer) + field('Продавец', seller) + field('Предмет', asset)
    if format_post.deal_kind(card) == 'jv':
        # У СП нет покупателя: участники равноправны (Яндекс/VK, 8 октября 2026).
        names, subject = format_post.jv_participants(card, companies or {})
        sides = field('Участники СП', ' и '.join(names)) + field('Предмет', subject)
    elif format_post.is_custody(card):
        # Временное управление (владелец, 16 октября 2026): не покупатель и
        # продавец, а управляющий и собственник — и только если названы.
        sides = (field('Временный управляющий', buyer) + field('Собственник', seller)
                 + field('Предмет', asset))
    elif format_post.deal_kind(card) == 'management':
        # Передача в управление (владелец, 6 ноября 2026): управляющая
        # компания — сторона карточки, собственник не меняется.
        sides = (field(format_post.manager_label(buyer), buyer) + field('Собственник', seller)
                 + field('Предмет', asset))
    channel = '' if goes_to_channel(card) else _channel_gate_line(card)
    return ('🗂 [карточка %s] — НА САЙТ, на проверку\n'
            '%s\n\n'
            '%s%s%s%s%s'
            'Предпросмотр: %s/#/preview/%s\n%s\n'
            '✅/✋ — кнопками. Ответ на это сообщение — заметка для рутины '
            '(«дата не та, в источнике 4 мая»): применит через проверки, не дословно.\n'
            'Без вашего решения не выйдет; через сутки напомним в личку.'
            % (card['id'], str(card.get('title') or ''),
               field('Дата', card.get('date')), field('Отрасль', card.get('ind')),
               field('Тип', card.get('type')), field('Статус', card.get('status')),
               sides + field('Сумма', card.get('sum'))
               + field('Источник', src),
               SITE, card['id'], channel))


def post_message_text(card, companies, rendered=None):
    """📣 Проект поста в канал — ровно тот текст, что уйдет подписчикам, плюс
    строка о кнопках: с 2 сентября 2026 ссылки на карточку и линзы живут не в
    тексте, а в клавиатуре под постом (см. `format_post.render_buttons`) — и
    без этой строки проверяющий не увидел бы в черновике ни их, ни адресов,
    по которым они ведут. `rendered` — уже посчитанный `format_post.render()`,
    чтобы его не пересчитывать дважды (вызывающий сохраняет тот же текст в
    `post_preview`, см. `build_plan()`)."""
    buttons = format_post.buttons_preview(card)
    text = rendered if rendered is not None else draft_post_text(card, companies)
    joint = ''
    if format_post.is_joint_post(card):
        # Общий пост на несколько карточек (решение владельца 16 октября
        # 2026, указ № 738): одобряя его, владелец должен видеть, что
        # отдельных постов по этим карточкам не будет.
        joint = ('Это ОБЩИЙ пост на %d карточек; отдельных постов по ним не будет — '
                 'прежние проекты постов по этим карточкам больше не действуют. '
                 'Карточки выходят на сайт как обычно.\n' % len(card['post_covers']))
    # Сообщение уходит с разметкой (`send_one(..., html=True)`): пост уже
    # HTML, а шапку и строку кнопок экранируем сами. Куда уйдет пост —
    # основной канал, канал недвижимости или оба, — решает `channels.py`.
    return ('📣 [пост %s] — %s, на проверку\n'
            '%sНиже — текст поста как он уйдет подписчикам. Ответ на это '
            'сообщение своим текстом ЗАМЕНИТ пост (и одобрит карточку).\n'
            '━━━━━━━━━━━━\n%s%s'
            % (format_post.esc(card['id']), channels.destination(card), format_post.esc(joint), text,
               '\n\n' + format_post.esc(buttons) if buttons else ''))


def draft_post_text(card, companies, fin=None):
    """Текст проекта поста — тот, что уйдет в канал. Если у карточки уже есть
    текст поста, заданный заранее (`post_override`: общий пост на несколько
    карточек, 16 октября 2026), показывается он — ровно так, как его соберет
    `send_telegram.initial_post_text`; иначе — автоформат."""
    if card.get('post_override'):
        return format_post.with_card_link(
            format_post.strip_platform_links(card['post_override']), card)
    return format_post.render(card, companies, fin=fin)


def raw_message(draft):
    """⚠️ Сырье, которое ворота не пропустили, — с причиной."""
    src = next((s[1] for s in draft.get('src') or [] if len(s) > 1), '')
    reasons = '\n'.join('• %s' % r for r in (draft.get('hold_reasons') or ['причина не записана']))
    # «⚡ Важное» — вне очереди, но через консоль (владелец, 6 ноября 2026; pipeline/ingest/priority.py).
    import priority
    hot = priority.reason(draft.get('title'), draft.get('sum'))
    return (('⚡ ВАЖНОЕ (%s) — решите в первую очередь\n' % hot if hot else '') +
            '⚠️ [сырье %s] — СОМНИТЕЛЬНАЯ, нужно ваше слово\n'
            '%s\n\n'
            'Почему не пропущена автоматически:\n%s\n\n'
            '%s%s%s%s'
            '✅ «Это сделка» — уйдет в предпросмотр и вернется сюда карточкой '
            'и постом. 🗑 «Не сделка» — больше не покажется. Ответ — заметка '
            'для рутины притока. По молчанию НЕ публикуется.'
            % (draft.get('draft_id'), str(draft.get('title') or ''), reasons,
               field('Дата', draft.get('date')),
               field('Покупатель', draft.get('buyer_name')),
               field('Продавец', draft.get('seller')) + field('Предмет', draft.get('asset')),
               field('Источник', src)))


def card_keyboard(card):
    return {'inline_keyboard': [[
        # «Придержать» у карточки не нужно (владелец, 10 ноября 2026: «сразу понятно, хотим ли мы
        # такое на сайт или нет») — придерживают пост, его кнопка под проектом поста.
        {'text': '✅ Опубликовать', 'callback_data': 'mod:%s:ok' % card['id']},
        {'text': '🗑 Выкинуть', 'callback_data': 'mod:%s:discard' % card['id']},
    ], [
        {'text': '✏️ Изменить', 'callback_data': 'mod:%s:edit' % card['id']},
    ]]}


CHANNEL_WORDS = {('main',): 'в основной канал', ('realty',): 'в недвижимость',
                 ('main', 'realty'): 'в оба канала'}


def suggested_channel_words(card):
    """Куда пост уйдет по правилу (`channels.channels_for`) — словами для кнопки."""
    return CHANNEL_WORDS.get(tuple(channels.channels_for(card)), 'в основной канал')


def post_keyboard(card, hold_button=True):
    """Кнопки под проектом поста (владелец, 17 ноября 2026: «чтобы было понятнее»):
    первой — куда пост предлагается по правилу, ниже — каждый канал явно и «в оба»,
    затем «без поста» и «придержать». Кнопка канала — то же одобрение поста, канал
    записывается карточке в `post_channels` (approve.CHANNEL_VERDICTS)."""
    cid = card['id']
    rows = [
        [{'text': '📣 Как предложено: %s' % suggested_channel_words(card), 'callback_data': 'mod:%s:post_ok' % cid}],
        [{'text': '📰 В основной канал', 'callback_data': 'mod:%s:post_main' % cid},
         {'text': '🏠 В недвижимость', 'callback_data': 'mod:%s:post_realty' % cid}],
        [{'text': '📰🏠 В оба канала', 'callback_data': 'mod:%s:post_both' % cid}],
    ]
    tail = [{'text': '🔕 Без поста', 'callback_data': 'mod:%s:post_no' % cid}]
    if hold_button:
        # Придержать ПОСТ (владелец, 10 ноября 2026): карточка выходит на сайт, пост ждет в
        # «✋ Что придержано» — вдруг утром будут сделки круче; оттуда — одной кнопкой.
        tail.append({'text': '✋ Придержать пост', 'callback_data': 'mod:%s:post_hold' % cid})
    rows.append(tail)
    return {'inline_keyboard': rows}


def raw_keyboard(draft):
    return {'inline_keyboard': [[
        {'text': '✅ Это сделка — в работу', 'callback_data': 'mod:%s:take' % draft['draft_id']},
        {'text': '🗑 Не сделка', 'callback_data': 'mod:%s:drop' % draft['draft_id']},
    ]]}


def site_shown():
    """Что консоль уже видела по памяти САЙТА (/api/moderation/shown, 28 октября
    2026): карточки, показанные сервером сам или другим контейнером, и сырье
    по ключу заголовка. None — сайт не ответил (тогда полагаемся на отметки в
    pending.json и moderation_state, как раньше)."""
    token = os.environ.get('MODERATION_TOKEN') or os.environ.get('TELEGRAM_WEBHOOK_SECRET') or ''
    if not token:
        return None
    try:
        import httpx
        r = httpx.get('%s/api/moderation/shown' % SITE, params={'token': token}, timeout=15)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception as e:                                   # noqa: BLE001
        print('память консоли на сайте недоступна: %s' % e)
        return None


def record_shown(cards=(), raw=()):
    """Сказать сайту, что показано этим прогоном: карточки (со снимком поста)
    и ключи сырья. Сбой — не беда: отметки в pending.json и state остаются."""
    token = os.environ.get('MODERATION_TOKEN') or os.environ.get('TELEGRAM_WEBHOOK_SECRET') or ''
    if not token or not (cards or raw):
        return False
    try:
        import httpx
        r = httpx.post('%s/api/moderation/shown' % SITE, json={'token': token, 'cards': list(cards), 'raw': list(raw)}, timeout=15)
        return r.status_code == 200
    except Exception as e:                                   # noqa: BLE001
        print('не смог записать показ на сайт: %s' % e)
        return False


def claim_show(card_id):
    """Занять показ карточки на сайте ДО отправки. True — показ наш; False —
    карточку уже показал сервер или другой прогон; None — сайт не ответил
    (тогда НЕ шлем: сервер покажет карточку сам, а двойной показ хуже
    отложенного). Без токена (тесты, сухой прогон) — True.

    False — только когда память сайта карточку ПОМНИТ. 17 ноября 2026 база
    сайта отвечала ошибкой, захват вернул пустой список, это прочиталось как
    «показал другой» — и карточка gcdfb645f получила обе отметки показа, хотя
    ее не показывал никто. Отказ без записи о показе — это сбой, а не «занято»."""
    token = os.environ.get('MODERATION_TOKEN') or os.environ.get('TELEGRAM_WEBHOOK_SECRET') or ''
    if not token:
        return True
    import httpx
    for attempt in range(4):
        try:
            r = httpx.post('%s/api/moderation/shown' % SITE,
                           json={'token': token, 'cards': [{'id': card_id}], 'claim': True}, timeout=15)
            if r.status_code == 200:
                body = r.json()
                if 'claimed' not in body:      # сервер старой версии: показ записан, шлем как раньше
                    return True
                if card_id in body['claimed']:
                    return True
                return False if card_id in ((site_shown() or {}).get('cards') or {}) else None
        except Exception as e:                               # noqa: BLE001
            print('занять показ на сайте не удалось: %s' % e)
        time.sleep(3)
    return None


def release_show(card_id):
    """Снять свой захват показа на сайте: карточка в Telegram не ушла. Иначе запись
    показа остается, следующий запуск считает карточку показанной и досылает один
    пост — владелец получает пост без карточки. True — сайт захват снял."""
    token = os.environ.get('MODERATION_TOKEN') or os.environ.get('TELEGRAM_WEBHOOK_SECRET') or ''
    if not token:
        return False
    try:
        import httpx
        r = httpx.post('%s/api/moderation/shown/release' % SITE,
                       json={'token': token, 'cards': [{'id': card_id}]}, timeout=15)
        return r.status_code == 200
    except Exception as e:                                   # noqa: BLE001
        print('снять захват показа на сайте не удалось: %s' % e)
        return False


def post_missing(rec, card, now=None):
    """Сайт помнит показ карточки, а снимка поста нет, хотя пост ей положен, —
    проект поста не дошел. Две минуты после показа не трогаем: сервер шлет
    карточку и пост подряд, и запись могла застать его между ними.

    Сервер, у которого пост не ушел, с 17 ноября 2026 пишет это сам (пометка
    `post_failed` в записи показа) — тогда гадать и ждать две минуты незачем."""
    if not rec or rec.get('post_preview') or not goes_to_channel(card):
        return False
    if rec.get('post_failed'):
        return True
    try:
        shown_at = datetime.fromisoformat(str(rec.get('shown_at'))).replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return ((now or datetime.now(timezone.utc)) - shown_at).total_seconds() > 120


def site_pending_ids():
    """Какие черновики уже ВИДНЫ на сайте. None — проверить не удалось.

    6 августа ссылки на предпросмотр ушли в группу ДО того, как pending.json
    доехал до сайта деплоем: первые ~20 минут владелец видел пустой черновик и
    решил, что предпросмотр бесполезен. Сообщение со ссылкой, которая пока
    никуда не ведет, хуже сообщения, отложенного на час, — поэтому карточные
    сообщения не отправляются, пока сайт не отдает этот черновик. Сырье
    ссылок не несет и уходит сразу. Если проверить не удалось (сеть), шлем с
    предупреждением: недоставленная консоль хуже риска ранней ссылки.
    """
    try:
        import httpx
        r = httpx.get('%s/static/data/pending.json' % SITE,
                      params={'nocache': os.getpid()}, timeout=15)
        if r.status_code != 200:
            return None
        return {c.get('id') for c in r.json().get('cards', [])}
    except Exception as e:                                   # noqa: BLE001
        print('очередь на сайте недоступна: %s' % e)
        return None


# ОДНО ОБЩЕЕ НАЗВАНИЕ В КАВЫЧКАХ — НЕ ПОВОД ПРЯТАТЬ (30 октября 2026):
# «Газпром» стоит в десятках разных сделок, и особняк на Фурштатской был
# скрыт как «дополнение» к продаже газпромовской котельной в Пермском крае.
# С такой подсказкой сырье идет в консоль — владелец: «если сомневаешься, то
# лучше направлять в консоль, чем сделку пропустить важную».
# Номер карточки — любой: у старых карточек он не вида g1234abcd
# («rosatom-mali», «ksk», «baltika»). «По всей базе» и слабые совпадения
# заголовка (31 октября 2026) — тоже повод проверить этап, а не прятать.
_DUP_HINT = re.compile(r'%s ([\w-]{2,40}) \((названия из заголовка|общие редкие слова|по всей базе'
                       r'|общие слова заголовка|общее название в кавычках и общие слова|общее редкое название в кавычках)'
                       % re.escape(promote.DUP_CANDIDATE_MARK))


# Сколько часов новость, похожая на карточку, ждет притока (тот проверяет,
# этап ли это или дополнение), прежде чем уйти в консоль. Приток ходит раз в час.
ENRICH_WAIT_H = 3


def _hours_since(iso):
    try:
        then = datetime.fromisoformat(str(iso))
    except ValueError:
        return 0.0
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - then).total_seconds() / 3600.0


def covered_by_base_card(draft, base_ids):
    """id карточки БАЗЫ, на которую ворота указали как на ту же сделку
    (`promote.near_duplicate`: кавычки, названия, редкие слова), или None.
    Подсказка «тот же предмет у карточки „Обсуждается“» сюда не входит: там
    вопрос человеку уместен."""
    for reason in draft.get('hold_reasons') or []:
        m = _DUP_HINT.search(str(reason))
        if m and m.group(1) in base_ids:
            return m.group(1)
    return None


def latest_hold_drafts():
    names = sorted(n for n in os.listdir(HOLD_DIR) if n.endswith('.json')) \
        if os.path.isdir(HOLD_DIR) else []
    if not names:
        return []
    doc = json.load(open(os.path.join(HOLD_DIR, names[-1]), encoding='utf-8'))
    return [d for d in doc.get('drafts', []) if d.get('draft_id')]


# СКОЛЬКО СЫРЬЯ ПОКАЗЫВАТЬ ЗА ПРОГОН. Ворота отправляют на решение куда
# больше, чем проходит: 6 августа это 11 карточек против 75 черновиков, и без
# предела в группу ушло бы 97 сообщений разом. Консоль, где нужные 22 тонут в
# 75 сомнительных, человек перестает читать вообще — а сырье по молчанию не
# публикуется никогда, значит показать его позже ничего не стоит. Карточки и
# посты предела НЕ имеют: это то, ради чего консоль заведена, — без показа
# им не выйти (молчание не публикует с 12 ноября 2026).
RAW_PER_RUN = 10


def answered_cards():
    """{id карточки: [вердикты]} — ответы владельца из консоли, которые сайт
    хранит, а рутина публикации еще не применила.

    ПОВТОРНЫЙ ПОКАЗ ПОВЕРХ ОТВЕТА (13 октября 2026, «Медси», g4d7b2e19).
    Партнер владельца ответил на проект: заметкой поправил заголовок, ответом
    на пост прислал свой текст. Через четыре минуты сессия сняла с карточки
    отметки отправки (поправила сумму) и показала проект ЗАНОВО — в старом
    виде, без его правок. Со стороны это выглядело так, будто его ответ
    проигнорирован. Пока по карточке лежит необработанный ответ, второй раз
    ее в консоль не шлем: сначала ответ применяют (approve.py — решения,
    рутина притока — заметки), потом, если нужно, показывают новую версию."""
    try:
        import approve
        decisions, _handle = approve.fetch_decisions()
    except Exception as e:                                   # noqa: BLE001
        # Молчание здесь — повторный показ карточки поверх непримененного
        # ответа партнера («Медси», 13 октября 2026). Причина — в отчет.
        print('ответы консоли недоступны: %s — карточки с ответами не отличить' % e)
        return {}
    return _answered(decisions, approve)


def _answered(decisions, approve):
    answered = {}
    for d in decisions or []:
        if d.get('verdict') in approve.RAW_VERDICTS:
            continue
        answered.setdefault(str(d.get('deal_id')), []).append(d.get('verdict'))
    return answered


def reshow_queue():
    """[id] карточек, поправленных ПОСЛЕ показа и заново принятых и
    прочитанных (readiness `reshow`, бэклог D7, 7 ноября 2026), — их main()
    показывает заново тем же путем, что `--resend`: с пометкой «поправили»,
    сутки молчания с нуля. До этого дня такая карточка застревала в консоли со
    старым текстом (6 ноября: «Островной», «Циан», Омск, «Хогвартс», «Сезон» —
    вручную). Ответ владельца по прежней версии, еще не примененный, повторный
    показ держит («Медси», answered_cards); решения консоли не прочитались —
    тоже держит: поверх ответа, которого мы не видим, не показываем."""
    if not os.path.exists(PENDING):
        return []
    pending = promote.load_pending()
    comps = json.load(open(DATA, encoding='utf-8')).get('companies') or {}
    ids = [c['id'] for c in pending.get('cards') or [] if readiness.state(c, comps) == 'reshow']
    if not ids:
        return []
    import approve
    decisions, handle = approve.fetch_decisions()
    if handle is None:
        print('НЕ ПОКАЗЫВАЮ ЗАНОВО %s: карточку поправили после показа, но ответы консоли не '
              'прочитаны — по прежней версии может быть ответ; следующий прогон.' % ', '.join(ids))
        return []
    answered = _answered(decisions, approve)
    out = []
    for cid in ids:
        if cid in answered:
            print('НЕ ПОКАЗЫВАЮ ЗАНОВО %s: карточку поправили после показа, а в консоли есть ответ '
                  'по прежней версии (%s), он не применен — сначала approve.py / заметка.'
                  % (cid, ', '.join(answered[cid])))
        else:
            out.append(cid)
    return out

# ТЕМП ОТПРАВКИ. Telegram пускает в группу около 20 сообщений в минуту, а
# 21-е возвращает 429 с полем `retry_after`. Прогон 6 августа отправил ровно
# 20 сообщений из 32 и уперся: одиннадцатая карточка и все сырье остались
# недоставленными, причем вслух об этом сказала только строка в логе прогона,
# которого никто не читает. Пауза между сообщениями убирает причину; повтор
# по `retry_after` оставлен на случай, когда в группу пишет кто-то еще.
PAUSE = 3.5
RETRIES = 3


def plain_text(html):
    """Тот же текст без разметки — запасной вид черновика, если Telegram
    не принял HTML: лучше показать пост без жирного, чем не показать вовсе."""
    text = re.sub(r'<a href="([^"]*)">([^<]*)</a>', r'\2 (\1)', html)
    text = re.sub(r'<[^>]+>', '', text)
    return text.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&amp;', '&')


def send_one(client, token, chat, text, keyboard, thread_id=None, html=False, sent=None):
    """Отправить одно сообщение, дождавшись, если Telegram просит подождать.
    keyboard=None — сообщение без кнопок (решение приходит только ответом
    текстом, как у очереди «нужен ИНН»): `reply_markup` тогда не кладем в
    тело запроса вовсе, а не шлем null — так же, как notification_service.
    _send_telegram уже делает для обычных уведомлений без клавиатуры.
    thread_id — номер темы форума (console_topics.thread_id); None — не
    указываем вовсе, сообщение уйдет в общую ленту.

    html=True — текст с разметкой Telegram (черновики поста, вехи и сводки:
    проверяющий видит пост ровно таким, каким его увидят подписчики). До
    25 сентября 2026 черновики уходили без `parse_mode`, и владелец читал
    в консоли «<b>Покупатель:</b>» с тегами. Telegram отверг разметку —
    повторяем тот же текст без нее, а не теряем черновик.

    sent — список, куда дописывается [чат, номер сообщения] дошедшего сообщения:
    по нему у прежнего показа потом снимают кнопки (send_milestone_drafts.py,
    27 ноября 2026)."""
    payload = {'chat_id': chat, 'text': text, 'disable_web_page_preview': True}
    if html:
        payload['parse_mode'] = 'HTML'
    if keyboard is not None:
        payload['reply_markup'] = keyboard
    if thread_id is not None:
        payload['message_thread_id'] = thread_id
    for attempt in range(RETRIES):
        r = client.post(telegram_endpoint.method_url(token, 'sendMessage'), json=payload)
        if r.status_code == 200 and r.json().get('ok'):
            if sent is not None:
                mid = (r.json().get('result') or {}).get('message_id')
                if mid:
                    sent.append([payload['chat_id'], mid])
            return True
        try:
            data = r.json()
        except ValueError:
            data = {}
        # Отказ «группа стала супергруппой» несет новый номер чата — идем по
        # нему, а не считаем это сбоем связи (6 сентября 2026).
        if payload.get('parse_mode') and "can't parse entities" in str(data.get('description') or ''):
            print('  разметку не приняли — повторяю без нее: %s' % str(data.get('description'))[:120])
            del payload['parse_mode']
            payload['text'] = plain_text(payload['text'])
            continue
        moved = console_topics.migrated_chat_id(data)
        if moved and moved != payload['chat_id']:
            print('  адрес консоли изменился на %s — повторяю по нему' % moved)
            payload['chat_id'] = chat = moved
            continue
        wait = 0
        try:
            wait = int((data.get('parameters') or {}).get('retry_after') or 0)
        except (ValueError, AttributeError):
            wait = 0
        if wait and attempt < RETRIES - 1:
            print('  Telegram просит подождать %d с — жду' % wait)
            time.sleep(wait + 1)
            continue
        print('  не дошло до %s: %s' % (chat, r.text[:120]))
        return False
    return False


def build_plan(resend=None, only=None):
    """(текст, клавиатура, как отметить отправленным) для всего неразосланного.

    `resend` — id карточки, которую нужно ЗАНОВО показать в консоли целиком
    (🗂 карточка и 📣 проект поста) после правок: план тогда состоит только
    из нее, без сырья и чужих карточек, а часы молчания идут заново. Раньше
    это делали разовыми скриптами, сбрасывая один `post_draft_sent`, — и
    20 октября 2026 партнер получил новый пост «Стакселя» рядом со СТАРОЙ
    карточкой («Сумма: 300 млн ₽»), а рутина «тема Клод» сброс флага не
    смогла сделать вовсе (система разрешений остановила правку данных).

    Возвращает еще и число сомнительных черновиков, отложенных до следующего
    прогона: предел, о котором не сказано вслух, читается как «это все».
    """
    plan = []
    pending = promote.load_pending() if os.path.exists(PENDING) else {'cards': []}
    base = json.load(open(DATA, encoding='utf-8'))
    comps = base['companies']
    live = site_pending_ids()
    answered = answered_cards() if pending['cards'] else {}
    shown = site_shown() or {}
    shown_cards, shown_raw = shown.get('cards') or {}, set(shown.get('raw') or [])
    # Карточку уже показал сервер (или другой контейнер) — догоняем отметки
    # в очереди и снимок поста, второй раз не шлем.
    for card in pending['cards']:
        rec = shown_cards.get(card['id'])
        # БЕЗ ШТАМПОВ НЕ ДОГОНЯЕМ (бэклог D11, 27 ноября 2026). 18 ноября `g74dbc4b1`
        # (еще без приемки и чтения, пустые eco/law) получила `draft_sent: True`:
        # сайт помнил показ по этому id, а карточка в очереди была другой версией —
        # собранной заново. Показать можно только прочитанную и принятую, значит
        # запись сайта о показе — не про ЭТУ версию: отметку не ставим, карточка
        # идет обычной дорогой (чтение, приемка, показ).
        if rec and not readiness.is_shown(card) and not (card.get('reviewed') and card.get(readiness.ACCEPTED)):
            print('НЕ ДОГОНЯЮ %s: сайт помнит показ, а у карточки в очереди нет отметок чтения и приемки — '
                  'это другая версия, она пойдет обычной дорогой.' % card['id'])
            continue
        if rec and not (card.get('draft_sent') and card.get('post_draft_sent', card.get('draft_sent'))):
            card['draft_sent'] = True
            # ПРОЕКТ ПОСТА ДОГОНЯЕМ (17 ноября 2026: «почему скинули проект карточки,
            # но не скинули проект поста?»). Сервер показал карточку, а пост у него
            # не ушел — снимка поста на сайте нет. Раньше здесь ставилась и отметка
            # поста, и проект поста не показывался никогда: карточка выходила на
            # сайт и молча ждала кнопки, которой владелец не видел.
            card['post_draft_sent'] = not post_missing(rec, card)
            if rec.get('post_preview') and not card.get('post_preview'):
                card['post_preview'] = format_post.strip_console_wrapper(rec['post_preview'])
        elif rec and card.get('post_draft_sent') and not card.get('post_preview') and post_missing(rec, card):
            # отметка поста уже стоит со старого прогона, а снимка поста нет нигде — поста не было
            card['post_draft_sent'] = False
    postponed, unread, unaccepted, unread2 = 0, 0, 0, 0
    if resend:
        target = [c for c in pending['cards'] if c['id'] == resend]
        if not target:
            raise SystemExit('Карточки %s нет в очереди (pending.json) — переслать нечего.' % resend)
        card = target[0]
        before = {k: card[k] for k in ('draft_sent', 'post_draft_sent', 'post_preview', 'pending_since')
                  if k in card}
        card['draft_sent'] = False
        card['post_draft_sent'] = False
        old_preview = card.pop('post_preview', None)
        card['pending_since'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        answered = {}
    for card in pending['cards']:
        if resend and card['id'] != resend:
            continue
        # `only` — показать одну готовую карточку сразу (ship_card.py, 28 октября
        # 2026), не дожидаясь остальных и не трогая сырье.
        if only and card['id'] != only:
            continue
        # Ответ владельца на карточку еще не применен — не показываем ее
        # заново (см. answered_cards). Отметки отправки при этом не трогаем.
        if card['id'] in answered and not (card.get('draft_sent') and card.get('post_draft_sent')):
            print('НЕ ПОКАЗЫВАЮ ЗАНОВО %s: в консоли уже есть ответ (%s), он не применен — '
                  'сначала approve.py / заметка, потом новая версия.'
                  % (card['id'], ', '.join(answered[card['id']])))
            continue
        if live is not None and card['id'] not in live \
                and not (card.get('draft_sent') and card.get('post_draft_sent')):
            postponed += 1
            continue
        # ЧЕГО ЖДЕТ КАРТОЧКА — ОДНО МЕСТО: readiness.state (31 октября 2026).
        # Непоказанная карточка уходит в консоль только из состояния
        # `ready_unsent`; показанную (отметка отправки есть) не трогаем —
        # догоняем лишь второе сообщение. Три гейта, которые здесь жили:
        # — НЕПРОЧИТАННАЯ НЕ ПОКАЗЫВАЕТСЯ ВООБЩЕ (10 августа `g15386e04` дошла
        #   до Telegram без отметки `reviewed`: заголовок нес «340 миллионов»,
        #   «Сумма» — частичные «113 млн ₽»); отметку ставит только review.py;
        # — ПРИЕМКА (11 сентября 2026): без штампа `accepted` владелец первым
        #   читал предмет-описание и некликабельные стороны;
        # — ВТОРОЕ ЧТЕНИЕ (8 октября 2026, Яндекс/VK): принятую с 9 октября
        #   перед консолью читает другая сессия (second_reading.py).
        # Придержанная и не пропущенная приемкой (`held`/`hold_reason`) тоже
        # не показывается заново — она ждет человека, а не отправки.
        st = readiness.state(card, comps)
        if resend and st != 'ready_unsent':
            # Поправленную, но не принятую заново — не шлем и отметки
            # показа возвращаем: снятые, они ушли бы в pending.json, и
            # карточка потеряла бы «показана» (бэклог D7, 7 ноября 2026).
            for k in ('draft_sent', 'post_draft_sent', 'post_preview', 'pending_since'):
                card.pop(k, None)
            card.update(before)
            print('ПЕРЕСЫЛКА ОТЛОЖЕНА: %s — %s. После этого send_drafts.py --write покажет ее '
                  'заново сам.' % (card['id'], readiness.WAIT_TEXT.get(st, st)))
            continue
        # Показанная, но поправленная после показа (D7): ждет переприемки и
        # второго чтения, а готовую новую версию показывает main() через
        # reshow_queue — с пометкой «поправили». Второе сообщение по старому
        # тексту не догоняем.
        if readiness.is_shown(card) and st in ('stale', 'unread2', 'reshow'):
            if st == 'stale':
                unaccepted += 1
            elif st == 'unread2':
                unread2 += 1
            continue
        if st != 'ready_unsent' and not readiness.is_shown(card):
            if st in ('unreviewed', 'accepted_unread'):
                unread += 1
            elif st in ('unaccepted', 'stale'):
                unaccepted += 1
            elif st == 'unread2':
                unread2 += 1
            else:
                postponed += 1
            continue
        # КАРТОЧКА-ДВОЙНИК В КОНСОЛЬ НЕ ИДЕТ (13 ноября 2026: «К+» / «Комфорт» и
        # «Библио-Глобус» дошли до кнопки владельца, хотя сделки уже были в базе).
        # Приемка сверяет карточку с базой; здесь — еще раз в момент показа (базу
        # могла дополнить другая сессия) и с соседями по очереди.
        if not readiness.is_shown(card):
            twin = card_twin.blocked(card, base, pending['cards'])
            if twin:
                print('НЕ ПОКАЗЫВАЮ %s: %s' % (card['id'], card_twin.finding_text(twin)))
                postponed += 1
                continue
        # У ОДНОЙ КАРТОЧКИ ДВА СООБЩЕНИЯ, И ОТМЕТКА У КАЖДОГО СВОЯ. Раньше
        # флаг был один на оба: если 429 приходил МЕЖДУ ними, карточка
        # считалась разосланной целиком, и проект поста не уходил уже никогда
        # — канал молча терял текст, который никто не одобрял. Старые записи
        # знают только `draft_sent`, поэтому его значение и служит ответом за
        # пост, пока не появился отдельный флаг.
        if not card.get('draft_sent'):
            plan.append((card_message(card, comps), card_keyboard(card),
                         ('card', card, 'draft_sent')))
        # СДЕЛКА НЕ ПЕРВОЙ СВЕЖЕСТИ В КАНАЛ НЕ ПОЙДЕТ (5 сентября 2026, см.
        # send_telegram.py и CLAUDE.md, «МорТехПром») — значит, и проект поста
        # с кнопкой «пост в канал» ей не нужен: это вопрос, ответ на который
        # ничего не решает («кнопка нужна ровно там, где виден ее эффект»).
        # Карточка (🗂) уходит как обычно и сама говорит, что канал промолчит.
        if not goes_to_channel(card):
            continue
        if not card.get('post_draft_sent', card.get('draft_sent')):
            # СНИМОК, А НЕ ССЫЛКА НА ЖИВЫЕ ДАННЫЕ (11 сентября 2026, Трамплин
            # Холдинг/«Мальт Систем», g6743f902): между показом этого превью
            # и настоящей отправкой карточку успевает дообогатить ФНС и
            # вычитка — `send_telegram.py` раньше всегда собирал пост ЗАНОВО
            # из ТЕКУЩИХ полей карточки, и владелец одобрял кнопкой один
            # текст, а подписчики получали другой (два новых финансовых блока
            # и переписанные фразы появились уже ПОСЛЕ «Пост одобрен»).
            # Ровно тот текст, что видит владелец здесь, кладем во временное
            # поле `_pending_post_preview` — `main()` при успешной отправке
            # переносит его в постоянное `post_preview` (и чистит временное
            # в любом случае, даже при сбое отправки — оно не должно
            # просочиться в pending.json). Кортеж записи НЕ меняем (3
            # элемента, `kind='card'`) — тесты на `build_plan()` уже
            # распаковывают его фиксированной формой.
            # Финансы банка или НКО по данным Банка России — уже в проекте
            # поста: одобряется снимок, и без строки здесь ее не было бы и в
            # канале (4 октября 2026, OTP Bank). Без сети и без ключа ФНС.
            # Финансов в посте нет (владелец, 29 октября 2026).
            rendered = draft_post_text(card, comps)
            card['_pending_post_preview'] = rendered
            plan.append((post_message_text(card, comps, rendered=rendered), post_keyboard(card),
                         ('card', card, 'post_draft_sent')))
    if resend:
        # ПОВТОРНЫЙ ПОКАЗ ВИДЕН КАК ПОВТОРНЫЙ (владелец, 3 ноября 2026,
        # Шерегеш: «почему-то два раза отправили и карту и пост» — второй
        # показ ничем не отличался от первого на вид). Карточка помечается
        # «показываем заново», а проект поста, не изменившийся ни буквой,
        # второй раз не шлется: прежний текст и отметка остаются.
        fixed = []
        for text, kb, (kind, c, flag) in plan:
            if c is target[0] and flag == 'post_draft_sent' and c.get('_pending_post_preview') == old_preview:
                c['post_draft_sent'] = True
                c['post_preview'] = old_preview
                c.pop('_pending_post_preview', None)
                continue
            if c is target[0] and flag == 'draft_sent':
                text = ('🔁 ПОКАЗЫВАЕМ ЗАНОВО: карточку поправили после первого показа, '
                        'прежние кнопки не действуют.\n' + text)
            fixed.append((text, kb, (kind, c, flag)))
        plan = fixed
    state = promote.load_state()
    seen = set(state.get('sent_raw', [])) | set(state.get('decided_raw', {}))
    # Память и по ЗАГОЛОВКУ, не только по draft_id: одна и та же новость на
    # следующий день приходит новым id, и Рижский вокзал партнер выкидывал
    # трижды. Показанное или решенное однажды больше не показывается.
    seen_titles = set(state.get('raw_titles', {}))
    # Новость, по которой карточка уже собрана, сырьем в консоль не идет: ее
    # адрес стоит в источниках карточки (`src`) или там, где узнали о сделке
    # (`discovery_src`, если источник факта — первоисточник). 6 октября 2026
    # «Печерский вошел в „Каро“» пришел владельцу «сомнительной» новостью
    # вместе с готовой карточкой g0710e7a1, и он второй раз нажал «Это сделка».
    carded = set()
    for c in list(pending.get('cards') or []) + list(base.get('deals') or []):
        for key in ('src', 'discovery_src'):
            for ref in c.get(key) or []:
                if isinstance(ref, (list, tuple)) and len(ref) > 1 and ref[1]:
                    carded.add(str(ref[1]))
    base_ids = {str(c.get('id')) for c in base.get('deals') or []}
    fresh_raw, foreign = [], 0
    # Та же новость другими словами (другой источник, другой заголовок) — не
    # новое сырье: сверяем значимые слова с решенным и показанным сырьем и с
    # карточками последних месяцев (promote.raw_same_news, 28 октября 2026,
    # «Аккую» второй раз). Совпало — помним как дубль и не показываем.
    # Сырье сверяется ОТДЕЛЬНО с уже решенным сырьем и с карточками (30 октября
    # 2026, владелец: «если совпадает — убедиться, не этап ли это другой сделки
    # и не нужно ли обогатить сделку; если нет — в консоль»). Повтор решенной
    # новости — выбрасывается сразу. Похожесть на карточку — кандидат в этап
    # или дополнение: консоль не видит его ENRICH_WAIT_H часов, пока приток
    # (raw_screen.py --enrich) читает статью; не разобрал — новость идет в
    # консоль с пометкой, на какую карточку похожа.
    import card_news
    firms = card_news.firm_dictionary(base)
    known_titles = promote.known_raw_titles(state, [], [])
    known_cards = promote.known_card_titles(pending.get('cards') or [], base.get('deals') or [])
    waiting = state.setdefault('enrich_wait', {})
    for d in ([] if resend else latest_hold_drafts()):
        if str(d['draft_id']) in seen or promote.raw_key(d.get('title')) in seen_titles \
                or promote.raw_key(d.get('title')) in shown_raw \
           or d.get('dup_in_batch'):
            continue
        same = promote.raw_same_news(d.get('title'), known_titles)
        if same:
            print('  дубль по смыслу, не показываю: «%s» = «%s»' % (str(d.get('title'))[:60], same[:60]))
            state.setdefault('raw_titles', {})[promote.raw_key(d.get('title'))] = 'auto-drop'   # сохранится под --write
            state.setdefault('decided_raw', {})[str(d['draft_id'])] = 'auto-drop'
            continue
        if any(len(ref) > 1 and str(ref[1]) in carded for ref in d.get('src') or []):
            continue
        twin = covered_by_base_card(d, base_ids)
        why_twin = 'ворота нашли общие названия или редкие слова'
        if not twin:
            twin, twin_title = promote.card_same_news(d.get('title'), known_cards)
            why_twin = 'похожий заголовок: «%s»' % str(twin_title or '')[:80]
        if twin:
            # Новость о сделке, которая уже есть в базе, — не вопрос «это
            # сделка?»: «Это сделка» делала дубль, а новое из новости в ту
            # карточку доходило не всегда (6 ноября 2026, BIRCH/Swordfish).
            # Новость сравнивается с карточкой по фактам (card_news.py): нового
            # нет — снята с причиной; новое есть — конкретное предложение
            # «добавить в карточку» (ниже, plan_offers); ворота ошиблись
            # карточкой — обычное сырье без подсказки на чужую карточку;
            # механика не решает — ждет чтения агентом ENRICH_WAIT_H часов,
            # потом решается сама (card_news.escalate): название карточки в
            # новости есть — повтор, снята; нет — новая сделка обычным путем.
            # Вопроса «та же ли это сделка» владельцу нет (6 ноября 2026).
            did = str(d.get('draft_id'))
            entry = card_news.sort_news(card_news.news_of_draft(d), twin, why_twin, base,
                                        pending.get('cards') or [], 'raw', firms=firms)
            old_wait = waiting.pop(did, None)
            if old_wait and old_wait.get('since'):
                entry['since'] = old_wait['since']
            entry = card_news.register(state, entry)
            if card_news.escalate(entry) and entry['outcome'] == 'same':
                card_news.mark_raw(state, entry, 'enrich:%s' % entry['deal_id'])
            if entry['outcome'] == 'new_deal':
                d = dict(d, hold_reasons=[r for r in d.get('hold_reasons') or []
                                          if promote.DUP_CANDIDATE_MARK not in str(r)] + [
                    'ворота сочли новость похожей на карточку %s, но %s — похоже на новую сделку'
                    % (twin, entry.get('reason'))])
                fresh_raw.append(d)
            elif entry['outcome'] == 'same':
                print('  повтор карточки %s, нового нет — снята: «%s» (%s)'
                      % (entry['deal_id'], str(d.get('title'))[:60], entry.get('reason')))
            elif entry['outcome'] == 'read' and _hours_since(entry.get('since')) >= ENRICH_WAIT_H \
                    and not entry.get('clashes'):
                # Предлагать нечего (у сырья нет адреса) — тогда, как раньше,
                # владельцу сырьем с подсказкой, на какую карточку похоже.
                d = dict(d, hold_reasons=list(d.get('hold_reasons') or []) + [
                    'похоже на карточку %s (%s), но приток не нашел, что в нее дописать, — '
                    'возможно, это другая сделка или новый этап' % (twin, why_twin)])
                fresh_raw.append(d)
            elif entry['outcome'] == 'read':
                print('  похоже на карточку %s (%s) — ждет чтения (card_news.py --queue) до %d ч, '
                      'потом предложением в консоль | «%s»'
                      % (entry['deal_id'], why_twin, ENRICH_WAIT_H, str(d.get('title'))[:60]))
            continue
        # Иностранный контур без российского элемента не публикуем (решение
        # владельца 5–6 августа) — и в консоль не носим: сырье по молчанию не
        # выходит никогда, так что скрыть его безопасно, а черновик остается
        # в hold-файле, если захочется поднять руками. Полностью собранный
        # черновик со сторонами латиницей ворота с 11 сентября 2026 держат
        # под ДРУГОЙ причиной («стороны названы латиницей…»), и она сюда не
        # попадает: PT/CyberOK прятался именно здесь (см. promote.py).
        if any(str(r).startswith('не видно связи с российским рынком')
               for r in d.get('hold_reasons') or []):
            foreign += 1
            continue
        fresh_raw.append(d)
    for draft in ([] if only else fresh_raw[:RAW_PER_RUN]):
        plan.append((raw_message(draft), raw_keyboard(draft), ('raw', draft, None)))
    # Предложения «добавить в карточку» (card_news.py): из обогащения, из
    # сырья выше, из чтения агентом. Ссылка ведет на ту карточку — значит, она
    # уже на сайте или в очереди, которую сайт отдает.
    if not (resend or only):
        for entry in card_news.plan_offers(state, base, pending.get('cards') or [], shown=shown_raw):
            plan.append((card_news.offer_message(entry), card_news.offer_keyboard(entry),
                         ('offer', entry, None)))
    return plan, pending, state, max(0, len(fresh_raw) - RAW_PER_RUN), postponed, foreign, unread, unaccepted, unread2


def drop_old_decisions(card_id):
    """Переслать на проверку — значит, прежние кнопки по этой карточке больше
    не в счет: 20 октября 2026 владелец нажал «Пост одобрен» на «Стакселе» и
    тут же попросил «не выкладывай, снова направь на проверку». Снимаем на
    сайте решения карточки и поста (заметки не трогаем — их читает приток).

    НО ЖИВОЙ ОТВЕТ ЧЕЛОВЕКА НЕ СНИМАЕТСЯ НИКОГДА. В тот же день, 09:48, партнер
    ответил на проект поста СВОИМ текстом, а `--resend`, запущенный в ту же
    минуту, снял его ответ как «прежний» и прислал следом старый текст. Если по
    карточке висит «опубликовать», «выкинуть» или «придержать» — пересылка
    отменяется (возвращаем False), сначала approve.py. Снимаются только
    кнопки поста («пост одобрен» / «без поста»)."""
    import approve
    decisions, handle = approve.fetch_decisions()
    live = [d for d in decisions if d.get('deal_id') == card_id
            and d.get('verdict') in approve.CARD_VERDICTS]
    if live:
        for d in live:
            print('ПЕРЕСЫЛКА ОТМЕНЕНА: по %s есть ответ «%s»%s от %s — сначала approve.py.'
                  % (card_id, d.get('verdict'), ' со своим текстом' if d.get('edited_text') else '',
                     str(d.get('created_at'))[:16]))
        return False
    ids = [d['id'] for d in decisions if d.get('deal_id') == card_id
           and d.get('verdict') in approve.POST_VERDICTS]
    if ids:
        approve.consume(handle, ids)
        print('Сняты прежние решения по %s: %s.' % (card_id, ', '.join(
            '%s от %s' % (d.get('verdict'), str(d.get('created_at'))[:16]) for d in decisions
            if d['id'] in ids)))
    return True


def mark_sent(card, mark, now=None, comps=None):
    """Отметка «показано в консоли». Сутки молчания считаются от ПОКАЗА, а не от
    приемки: 27 октября 2026 тринадцать карточек трое суток не доходили до
    консоли, и первая же отправка выпустила бы их молчанием через час —
    `hours_pending` считает от `pending_since`. Поэтому при первом показе
    карточки `pending_since` переставляется на сейчас."""
    first = not (card.get('draft_sent') or card.get('post_draft_sent'))
    card[mark] = True
    if mark == 'draft_sent':
        # Какой текст видел владелец: правка после этого — снова приемка и
        # повторный показ (readiness.edited_after_shown, D7).
        card['shown_hash'] = readiness.fingerprint(card, comps)
    if first:
        card['pending_since'] = (now or datetime.now(timezone.utc)).isoformat(timespec='seconds')


def main(write=False, resend=None, only=None):
    if not (resend or only):
        for cid in reshow_queue():
            print('Карточку %s поправили после показа, приемка и второе чтение пройдены — '
                  'показываю заново.' % cid)
            main(write=write, resend=cid)
    plan, pending, state, deferred, postponed, foreign, unread, unaccepted, unread2 = build_plan(resend, only=only)
    if write and not (resend or only):
        # Новость о ТОЙ ЖЕ сделке с фактом, дословно стоящим в тексте, —
        # в карточку сразу, без вопроса владельцу (card_news.apply_ready,
        # владелец 7 ноября 2026). Сразу и записываем: ниже есть выходы без
        # записи памяти, а база уже изменена.
        import card_news
        applied = card_news.apply_ready(state=state, pending=pending, data_path=DATA)
        if applied:
            promote.save_state(state)
            json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        if any(where for _e, where in applied):
            print('Новости о тех же сделках внесены в карточки сами — база изменилась: '
                  'facts_derive, pytest, diff, коммит и push.')
    if unread2:
        print('Не показано карточек без второго чтения: %d — second_reading.py --queue → '
              'саб-агент по SECOND_READING_BRIEF.md → second_reading.py --apply <ответ> --write.' % unread2)
    if unaccepted:
        print('Не показано карточек без приемки: %d — сначала accept_card.py '
              '(--queue, ответ читателя, --apply --write), потом консоль.' % unaccepted)
    if postponed:
        print('Отложено карточек: %d — сайт еще не отдает их в pending.json.' % postponed)
        print('Сначала закоммитьте и запушьте pending.json, дождитесь деплоя, потом отправка.')
    if unread:
        print('Не показано непрочитанных карточек: %d — сначала review.py '
              '(правкой или --mark-read), потом консоль.' % unread)
        # Принятая, но не прочитанная карточка — тупик, а не очередь: в
        # консоль не уйдет, по молчанию не выйдет (OTP Bank, 4 октября 2026,
        # пролежала так весь день под общей строкой со счетчиком). Называем
        # каждую по имени — счетчик рутина пропускала.
        for card in pending['cards']:
            if readiness.state(card) == 'accepted_unread' and not readiness.is_shown(card):
                print('  ТУПИК: %s «%s» — принята, но не прочитана; в консоль и в канал '
                      'не уйдет, пока не будет review.py %s (правкой или --mark-read) --write'
                      % (card['id'], str(card.get('title') or '')[:70], card['id']))
    if foreign:
        print('Скрыто как иностранный контур без российского элемента: %d '
              '(решение владельца — не публикуем; лежат в hold-файле).' % foreign)
    chats = send_targets()
    group = bool(os.environ.get('TELEGRAM_REVIEW_GROUP_ID', '').strip())
    print('Сообщений к отправке: %d | адресов: %d%s'
          % (len(plan), len(chats), ' (общая группа)' if group else ''))
    if deferred:
        print('Сомнительных черновиков отложено до следующего прогона: %d '
              '(за раз показываем %d, чтобы карточки не тонули в сырье).'
              % (deferred, RAW_PER_RUN))
    for text, _kb, _mark in plan[:4]:
        print('\n%s\n%s' % ('-' * 40, text[:400]))
    if not plan:
        # Отправлять нечего, но отметки сырья (когда новость начала ждать
        # притока, повтор решенной новости) сохраняются — иначе отсчет
        # ENRICH_WAIT_H начинался бы заново каждый прогон и новость, похожая
        # на карточку, не дошла бы до консоли никогда.
        if write:
            promote.save_state(state)
            # build_plan() мог догнать отметки карточки по памяти сайта
            # (другой контейнер уже показал ее) и из-за этого план стал
            # пустым — тогда отметки есть только в памяти, пока не записаны
            # сюда (известная ошибка: карточка реально доставлена, а
            # draft_sent/post_draft_sent в pending.json остаются None,
            # 3 ноября 2026, known_issues/intake.md).
            json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        return 0
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
    if not (write and token and chats):
        if not chats:
            print('\nНи TELEGRAM_REVIEW_GROUP_ID, ни TELEGRAM_REVIEW_CHAT_IDS не заданы — отправлять некому.')
        if not token:
            print('TELEGRAM_BOT_TOKEN не задан — показываю план, не отправляю.')
        if not write:
            print('Сухой прогон. Отправка — с ключом --write.')
        return 0

    if resend and not drop_old_decisions(resend):
        return 1
    import httpx
    sent = 0
    claimed = set()      # карточки, чей показ на сайте занял этот запуск
    comps = json.load(open(DATA, encoding='utf-8')).get('companies') or {}
    # Все три вида сообщений (пост/карточка/сырье) ждут решения владельца или
    # партнера — тема одна на всех, «Подтверждение постов».
    thread = console_topics.thread_id('decision')
    if thread is None and console_topics.unreachable():
        # Сайт не назвал номер темы — в общую ленту карточки и посты не шлем
        # (владелец, 17 ноября 2026: «Логика молока» пришла в «Общую информацию»,
        # а не в «Подтверждение постов»). Отметки показа не ставим: покажет следующий прогон.
        print('Сайт не ответил, в какую тему слать, — показ отложен до следующего прогона.')
        for _c in pending['cards']:
            _c.pop('_pending_post_preview', None)
            _c.pop('_skip_this_run', None)
        return 1
    with httpx.Client(timeout=20) as client:
        for i, (text, keyboard, (kind, item, mark)) in enumerate(plan):
            # Прямо перед отправкой — еще раз память сайта: второй прогон
            # (другой контейнер, тот же час) мог показать карточку минутой
            # раньше (3 ноября 2026, Шерегеш: карточка и пост ушли дважды
            # в 09:39 — план строился до чужого показа).
            if kind == 'card' and not resend:
                fresh = (site_shown() or {}).get('cards') or {}
                # СВОЙ ЗАХВАТ — НЕ ЧУЖОЙ ПОКАЗ (ревизия 17 ноября 2026). Захват
                # (с 13 ноября) пишет на сайт запись показа ДО отправки карточки;
                # следом шел проект поста той же карточки, видел эту запись,
                # считал «показал другой» и не уходил — карточка, показанная
                # запуском, оставалась без проекта поста до следующего запуска.
                if item['id'] in fresh and item['id'] not in claimed \
                        and not (mark == 'post_draft_sent' and post_missing(fresh[item['id']], item)):
                    item['draft_sent'] = item['post_draft_sent'] = True
                    item.pop('_pending_post_preview', None)
                    continue
                if mark != 'post_draft_sent':
                    got = claim_show(item['id'])
                    if got is None:
                        print('  %s: сайт не ответил — карточку не шлю, покажет сервер или следующий прогон' % item['id'])
                        item['_skip_this_run'] = True
                        continue
                    if got is False:
                        item['draft_sent'] = item['post_draft_sent'] = True
                        item.pop('_pending_post_preview', None)
                        continue
                    claimed.add(item['id'])
                elif item.get('_skip_this_run') or item.get('post_draft_sent'):
                    continue
            if i:
                time.sleep(PAUSE)
            ok_all, ok_any = True, False
            for chat in chats:
                if send_one(client, token, chat, text, keyboard, thread,
                            html=(mark == 'post_draft_sent')):
                    ok_any = True
                else:
                    ok_all = False
            if kind == 'card' and mark == 'draft_sent' and not ok_any and item['id'] in claimed:
                # КАРТОЧКА НЕ УШЛА — ЗАХВАТ СНИМАЕМ (ревизия 17 ноября 2026). Запись
                # показа, оставшаяся на сайте, значила бы «карточка показана»:
                # следующий запуск дослал бы один пост. Пост без карточки в этом
                # запуске тоже не шлем — карточку и пост покажет следующий показ.
                claimed.discard(item['id'])
                item['_skip_this_run'] = True
                if release_show(item['id']):
                    print('  %s: карточка в консоль не ушла — захват показа на сайте снят' % item['id'])
                else:
                    print('  %s: карточка в консоль НЕ УШЛА, и захват показа на сайте снять не удалось — '
                          'сайт считает ее показанной; показать заново: send_drafts.py --resend %s --write'
                          % (item['id'], item['id']))
            # Временное поле `_pending_post_preview` (см. build_plan()) живет
            # на карточке ДО отправки ее собственного поста — у одной
            # карточки в `plan` два отдельных пункта («карточка» и «пост»), и
            # оба видят один и тот же объект `card`, поэтому снимать поле
            # нужно РОВНО на записи с `mark == 'post_draft_sent'`, а не на
            # любой записи `kind == 'card'` (иначе более раннее сообщение
            # «карточка» для той же сделки забрало бы его первым и «пост»
            # остался бы ни с чем). Не должно просочиться в pending.json ни
            # при успехе, ни при сбое — забираем его всегда, сохраняем как
            # `post_preview` только если сообщение реально дошло.
            pending_preview = (item.pop('_pending_post_preview', None)
                                if kind == 'card' and mark == 'post_draft_sent' else None)
            if ok_all:
                sent += 1
                if kind == 'card':
                    mark_sent(item, mark, comps=comps)
                    if mark == 'post_draft_sent' and pending_preview is not None:
                        item['post_preview'] = pending_preview
                    if mark == 'post_draft_sent' or not goes_to_channel(item):
                        record_shown(cards=[{'id': item['id'], 'post_preview': item.get('post_preview')}])
                elif kind == 'offer':
                    item['sent_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
                else:
                    state.setdefault('sent_raw', []).append(str(item['draft_id']))
                    state.setdefault('raw_titles', {})[promote.raw_key(item.get('title'))] = 'sent'
                    # Номер -> заголовок: по нему approve.py найдет новость,
                    # даже если ее номер к моменту решения сменился.
                    state.setdefault('raw_sent_titles', {})[str(item['draft_id'])] = str(item.get('title') or '')
    for _c in pending['cards']:
        _c.pop('_skip_this_run', None)
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    promote.save_state(state)
    record_shown(cards=[{'id': item['id'], 'post_preview': item.get('post_preview')}
                        for _t, _k, (kind, item, mark) in plan if kind == 'card' and item.get(mark)],
                 raw=[promote.raw_key(item.get('title')) for _t, _k, (kind, item, _m) in plan
                      if kind == 'raw' and str(item['draft_id']) in state.get('sent_raw', [])]
                 + ['offer:%s' % item['id'] for _t, _k, (kind, item, _m) in plan
                    if kind == 'offer' and item.get('sent_at')])
    print('Отправлено сообщений: %d' % sent)
    return 0


if __name__ == '__main__':
    # --resend <id>: показать карточку в консоли заново (карточка и проект
    # поста), часы молчания — с нуля. Без --write — только план.
    _resend = sys.argv[sys.argv.index('--resend') + 1] if '--resend' in sys.argv else None
    _only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    sys.exit(main(write='--write' in sys.argv, resend=_resend, only=_only))
