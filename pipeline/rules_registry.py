# -*- coding: utf-8 -*-
"""Реестр правил владельца: правило — чем проверяется — каким тестом закреплено.

ЗАЧЕМ (ревизия 14 декабря 2026). Из 70 правил о заголовке и строках поста 20 жили только
словами в документах, и «бесконечные ошибки» владельца были ровно ими: «половина сети»,
«Предмет: Finn Flare», «Покупатель: не раскрыт» у актива на продаже. Правило, записанное
прозой, исполняется с вероятностью; правило с проверкой и тестом — всегда. Здесь видно,
какое правило чем держится, и `test_docs.py` не дает назвать правило действующим, пока у него
нет настоящей проверки и настоящего теста.

Как пользоваться:
    python3 pipeline/rules_registry.py            # сводка: сколько правил чем закреплено
    python3 pipeline/rules_registry.py --gaps     # правила, которые записаны, но не проверяются

Новое правило владельца: сначала запись здесь (status='не проверяется', если проверки пока
нет), потом проверка и тест, потом status='действует'. Новая находка приемки (`accept_card`)
без записи здесь роняет `test_every_acceptance_finding_belongs_to_a_rule`.

Поля записи:
    id        короткое имя правила
    area      заголовок / пост / карточка / язык
    rule      правило одной фразой
    owner     когда и как сказал владелец (дата и слова), если известно
    doc       где правило описано подробно
    checks    чем проверяется: ('finding', код находки accept_card или deal_lines),
              ('reading', ключ вопроса второго читателя), ('code', 'модуль.функция')
    tests     имена тестов, которые его держат
    status    'действует' — есть проверка и тест; 'не проверяется' — только словами;
              'ждет решения владельца' — документы спорят, решения нет
"""
import os
import re
import sys

R = []


def rule(id, area, rule, checks=(), tests=(), status='действует', owner=None, doc=None):
    R.append({'id': id, 'area': area, 'rule': rule, 'owner': owner, 'doc': doc,
              'checks': list(checks), 'tests': list(tests), 'status': status})


# ---------------- заголовок ----------------
rule('title_standard', 'заголовок', 'Одна конструкция на тип и статус: «X купил N% Y у Z», «X покупает…», '
     '«X может купить…», «Y выставлен на продажу»; глагол по статусу',
     [('finding', 'title_standard'), ('code', 'title_standard.verb_ok')],
     ['test_acceptance_holds_a_new_card_whose_title_breaks_the_standard', 'test_curated_closed_titles_use_completed_action'],
     owner='6 ноября 2026: «Заголовки ок»', doc='docs/card_title.md')
rule('title_unnamed_buyer', 'заголовок', 'Покупатель не назван, продавец известен — заголовок от продавца: «Z продал N% Y»',
     [('finding', 'title_standard')], ['test_acceptance_holds_a_new_card_whose_title_breaks_the_standard'],
     owner='19 ноября 2026, «Медскан» / KDL', doc='docs/card_title.md')
rule('title_word_share', 'заголовок', 'Доля в заголовке — числом, не «половина / четверть / треть»',
     [('finding', 'title_word_share')], ['test_word_share_in_title_is_caught_before_any_company_word'],
     owner='10 ноября и 13 декабря 2026 (VK / «Р7», Finn Flare)', doc='docs/card_title.md')
rule('title_copied', 'заголовок', 'Заголовок — своей конструкцией, не заголовок издания',
     [('finding', 'title_copied')], ['test_acceptance_refuses_a_title_copied_from_the_source'],
     owner='28 октября 2026, Baggins Coffee', doc='docs/card_title.md')
rule('title_invested', 'заголовок', '«Проинвестировал», а не «вложился»', [('finding', 'title_invested')],
     ['test_title_style_findings'], owner='21 октября 2026', doc='docs/card_title.md')
rule('title_style', 'заголовок', 'Без канцелярита, одна мысль, «купила двух застройщиков», юрлицо — не в начале '
     'при узнаваемом имени, длина до 110 знаков', [('finding', 'title_style')],
     ['test_title_style_findings', 'test_title_style_catches_animate_noun_after_numeral'], doc='docs/card_title.md')
rule('title_bare_surname', 'заголовок', 'Люди — именем и фамилией, не одной фамилией', [('finding', 'bare_surname')],
     ['test_acceptance_flags_a_bare_surname_in_the_title'], doc='docs/card_parties.md')
rule('title_explains_unknown_name', 'заголовок', 'Неизвестное читателю имя предмета (иностранное общество, проект, '
     'месторождение) пояснено в заголовке: что это и где', [('reading', 'title')], [], status='не проверяется',
     owner='14 декабря 2026: «органично выглядит объяснение в наименовании… круто написать, что Курна в Ираке»',
     doc='docs/card_title.md')
rule('title_no_owner_names', 'заголовок', 'Имя человека — только если стороной выступает он сам', [], [],
     status='не проверяется', owner='17 октября 2026: «вообще без имен, если не физик сторона»', doc='docs/card_title.md')
rule('title_no_price', 'заголовок', 'Цена и мелкая доля — в полях, не в заголовке', [], [],
     status='ждет решения владельца', owner='31 октября 2026 (правки 32 постов); стандарт при этом допускает '
     '«за N ₽» — вопрос 1 отчета 14 декабря', doc='docs/card_title.md')
rule('title_length_90', 'заголовок', 'Заголовок около 90 знаков (проверка стоит на 110)', [('finding', 'title_style')],
     ['test_title_style_findings'], status='не проверяется', doc='pipeline/ingest/WRITING_BRIEF.md')
rule('custody_title', 'заголовок', 'Временное управление — «Активы X переданы во временное управление Y», только по указу',
     [('finding', 'custody_title_taken'), ('finding', 'custody_not_decree')],
     ['test_temporary_management_is_by_decree', 'test_temporary_management_has_no_buyer_or_seller'],
     owner='16 октября 2026', doc='docs/card_deal_kinds.md')

# ---------------- строки поста ----------------
rule('post_subject_entity', 'пост', '«Предмет» — общество и доля из записи доли, а не голое имя или описание',
     [('finding', 'post_subject_entity'), ('code', 'deal_lines.subject_share_head')],
     ['test_every_post_prints_parties_and_subject_by_the_owner_rules',
      'test_post_subject_prints_the_entity_named_in_the_share_record',
      'test_post_subject_is_entity_and_share_without_profile_description'],
     owner='12 ноября 2026: «с названием общества корректным и количеством доли/акций»; 13 декабря 2026, Finn Flare',
     doc='docs/channel_post_lines.md')
rule('post_seller_entity', 'пост', '«Продавец» — юрлицо, а не имя группы: явное поле post_seller, иначе '
     'продавец-юрлицо из карточки главнее имени привязанного профиля',
     [('code', 'deal_lines.seller_text'), ('finding', 'post_seller_bad')],
     ['test_post_seller_prints_the_legal_entity_not_the_group_name'],
     owner='16 декабря 2026, «Деметра»: «Мы обсуждали, что нельзя бренд писать. Непонятно, доставка морем — '
     'это что вообще»', doc='docs/channel_post_lines.md')
rule('post_buyer_absent', 'пост', 'Покупателя нет: лот — «определится на торгах», актив на продаже — «пока не '
     'определен», иначе «не раскрыт»; так же в посте об этапе',
     [('finding', 'post_buyer_absent'), ('code', 'deal_lines.absent_buyer_text')],
     ['test_every_post_prints_parties_and_subject_by_the_owner_rules', 'test_every_milestone_post_has_the_right_absent_buyer'],
     owner='28 октября и 14 декабря 2026: «с какой стати покупатель „не раскрыт“? Его же еще нет»',
     doc='docs/channel_post_lines.md')
rule('post_fields', 'пост', 'Явные поля строк поста главнее угадывания: «Предмет» печатает post_subject, вместо '
     'покупателя — buyer_absent; поле короткое, числа — из карточки',
     [('finding', 'post_subject_field'), ('finding', 'post_buyer_field'), ('finding', 'post_subject_bad'),
      ('finding', 'buyer_absent_bad'), ('code', 'deal_lines.field_problems')],
     ['test_explicit_post_fields_beat_guessing_and_acceptance_asks_for_them',
      'test_every_post_prints_parties_and_subject_by_the_owner_rules'],
     owner='14 декабря 2026: шаг 5 ревизии «поля вместо прозы»', doc='docs/channel_post_lines.md')
rule('post_fields_asked', 'пост', 'Приемка спрашивает поле, где угадывание ненадежно: общество в записи доли не дошло '
     'до «Предмета»; «не раскрыт» у неподписанной сделки — покупатель скрыт или его еще нет',
     [('finding', 'subject_field_needed'), ('finding', 'buyer_absent_needed'), ('code', 'deal_lines.field_questions')],
     ['test_explicit_post_fields_beat_guessing_and_acceptance_asks_for_them'],
     owner='13–14 декабря 2026, Finn Flare: «если ты нашел, что за ООО или АО продается, почему это в предмете '
     'не написано?»; «с какой стати покупатель „не раскрыт“? Его же еще нет»', doc='docs/card_acceptance.md')
rule('post_broken', 'пост', 'Пост каждой карточки собирается', [('finding', 'post_broken')],
     ['test_every_post_prints_parties_and_subject_by_the_owner_rules'], doc='docs/channel_post_lines.md')
rule('post_parties_block', 'пост', 'Блок «Покупатель / Продавец / Предмет» в этом порядке, у покупки — всегда',
     [('code', 'format_post.post_roles')], ['test_post_always_has_buyer_seller_and_subject_in_that_order'],
     owner='24 сентября 2026', doc='docs/channel_post_lines.md')
rule('post_seizure_roles', 'пост', 'Изъятие — без покупателя и продавца: «Получатель», «Прежний владелец»',
     [('code', 'format_post.post_roles')], ['test_seizure_post_has_no_buyer_and_seller_lines'],
     owner='28 ноября 2026: «Какой покупатель, продавец, когда в доход государства?»', doc='docs/channel_post_lines.md')
rule('post_no_placeholders', 'пост', 'В посте нет строк-заглушек', [('finding', 'post')],
     ['test_post_has_no_placeholder_lines'], doc='docs/channel_post_lines.md')
rule('post_no_finance', 'пост', 'Финансов в посте нет', [('code', 'format_post.render')],
     ['test_post_never_prints_the_financial_line'], owner='29 октября 2026: «надо перестать финансы в посты добавлять»',
     doc='docs/channel_post_lines.md')
rule('post_no_why', 'пост', 'Строки «Зачем» в посте нет', [('code', 'format_post.render')],
     ['test_post_never_shows_a_why_line'], doc='docs/channel_post_lines.md')
rule('post_guillemets', 'пост', 'Кавычки в посте — елочки', [('code', 'format_post.render')],
     ['test_post_quotes_are_all_guillemets'], doc='docs/card_parties.md')
rule('post_party_detail_from_profile', 'пост', 'Пояснение к стороне — только из профиля, одной фразой о ней самой',
     [('code', 'format_post._party_detail')], ['test_post_buyer_detail_requires_a_sentence_about_the_buyer_itself'],
     owner='28 октября 2026', doc='docs/channel_post_lines.md')
rule('post_detail_no_owner_names', 'пост', 'В пояснениях к сторонам — без имен владельцев, «миллиардеров», года '
     'основания и мелких цифр', [], [], status='не проверяется',
     owner='17 октября и 31 октября 2026 (правки 32 постов)', doc='docs/channel_owner_edits.md')
rule('post_price_per_share', 'пост', 'Цена за акцию — отдельной строкой, без премии', [('code', 'format_post.render')],
     ['test_post_shows_price_per_share_without_premium', 'test_price_per_share_is_a_bare_price'],
     doc='docs/channel_post_lines.md')
rule('post_listing_price', 'пост', 'У лота — «Начальная цена лота», не «Сумма»', [('code', 'format_post.render')],
     ['test_post_labels_a_listing_price_as_a_starting_price'], owner='3 октября 2026', doc='docs/channel_post_lines.md')
rule('post_old_not_edited', 'пост', 'Посты старше трех дней сами не правятся', [('code', 'send_telegram.post_is_old')],
     ['test_old_posts_are_not_edited_automatically'], owner='13 ноября 2026: «Старые посты править не надо»',
     doc='docs/channel_post_lines.md')
rule('post_seller_not_disclosed', 'пост', 'Строка «Продавец: не раскрыт» — убирать, когда продавец неизвестен?',
     [], [], status='ждет решения владельца', owner='владелец срезает ее в правках постов; вопрос 2 отчета 14 декабря',
     doc='docs/channel_owner_edits.md')
rule('post_advisers_line', 'пост', 'Строка «Консультанты» в посте — оставлять?', [], [],
     status='ждет решения владельца', owner='вопрос 3 отчета 14 декабря', doc='docs/channel_owner_edits.md')
rule('post_estimate_sum', 'пост', 'Сумма «(по оценке)» в посте — печатать?', [], [],
     status='ждет решения владельца', owner='вопрос 4 отчета 14 декабря', doc='docs/channel_owner_edits.md')

# ---------------- карточка ----------------
rule('share_form', 'карточка', '«Предмет / доля» — доля в обществе: «100% доли в ООО «X»», «N% акций АО «Y»»',
     [('finding', 'share_form'), ('finding', 'share_missing')], ['test_share_form_and_plain_words_hold_every_write_not_only_acceptance'],
     owner='12 ноября 2026, ПармаВуд: «мы же договорились писать столько-то доли в конкретной компании»',
     doc='docs/card_money.md')
rule('sum_billions', 'карточка', 'Сумма от миллиарда — в миллиардах: «2,5 млрд ₽»', [('finding', 'sum_format')],
     ['test_sum_over_billion_in_mlrd'], owner='10 ноября 2026', doc='docs/card_money.md')
rule('sum_estimate', 'карточка', 'Оценка — не цена: число рядом с «оценивает» помечается «(по оценке)»',
     [('finding', 'sum_is_estimate'), ('finding', 'sum_is_expert_estimate')],
     ['test_9nov_estimate_written_as_a_price_is_refused', 'test_estimate_note_is_short'], doc='docs/card_money.md')
rule('sum_fields_agree', 'карточка', 'Сумма на «Обзоре» и в «Экономисте» одна', [('finding', 'sum_fields_differ')],
     ['test_the_sum_in_the_economist_is_the_sum_on_the_overview'], doc='docs/card_money.md')
rule('sum_short', 'карточка', 'Сумма и доля — короткие поля, без рассказа', [('finding', 'sum_estimate_prose')],
     ['test_sum_and_share_fields_stay_short'], doc='docs/card_money.md')
rule('date_is_event', 'карточка', 'Дата — день события из источника, а не день статьи', [('finding', 'date_unbased'),
     ('finding', 'date_not_in_source'), ('finding', 'date_is_article_day'), ('reading', 'status_date')],
     ['test_card_text_follows_the_house_rules'], doc='docs/card_status_dates.md')
rule('status_matches_title', 'карточка', 'Статус не спорит с заголовком; закрыв сделку — перечитать прозу',
     [('finding', 'status_title_done'), ('finding', 'stale_statement')],
     ['test_law_fields_do_not_carry_denials_or_stale_speculation'], doc='docs/card_status_dates.md')
rule('party_placeholder', 'карточка', 'Нераскрытая сторона — пустое поле, не «не раскрыт» в данных',
     [('finding', 'party_placeholder')], ['test_seller_is_not_a_placeholder'], doc='docs/card_parties.md')
rule('auction_seller', 'карточка', 'У торгов продавец назван', [('finding', 'auction_seller')],
     ['test_auction_deal_names_its_seller'], doc='docs/card_parties.md')
rule('asset_is_name', 'карточка', 'Предмет — имя в именительном падеже, без описания',
     [('finding', 'asset_case'), ('finding', 'asset_description')], ['test_card_text_follows_the_house_rules'],
     owner='9 ноября 2026: «предмет — именем, без описания»', doc='docs/card_title.md')
rule('party_legal_form', 'карточка', 'У российской стороны с ИНН — имя с правовой формой', [('finding', 'party_legal_form')],
     ['test_card_text_follows_the_house_rules'], owner='2 ноября 2026: «тремя разными способами написаны стороны»',
     doc='docs/card_parties.md')
rule('straight_quotes', 'карточка', 'Прямые кавычки в именах и заголовке запрещены', [('finding', 'straight_quotes')],
     ['test_no_straight_quotes_in_structural_fields'], doc='docs/card_parties.md')
rule('buyer_when_seller_named', 'карточка', 'Доля куплена у названного продавца — «Покупатель» и «Продавец»; «Инвестор» только у раунда',
     [('code', 'format_post.post_roles')], ['test_minority_stake_with_a_seller_has_a_buyer_not_an_investor'],
     owner='30 декабря 2026, «Группа Астра»: «почему не продавец покупатель»', doc='docs/card_deal_kinds.md')

# ---------------- язык ----------------
rule('no_yo', 'язык', 'Без буквы «ё» во всех текстах для людей', [('finding', 'yo_letter')],
     ['test_cards_have_no_yo_letter'], owner='26 октября 2026: «забудь, что в русском алфавите есть буква ё»', doc='CLAUDE.md')
rule('plain_words', 'язык', 'Без разговорных и желтых слов («в минусе», «теряет деньги»), без диалекта',
     [('finding', 'plain_words'), ('code', 'text_rules.plain_words')],
     ['test_card_text_follows_the_house_rules', 'test_share_form_and_plain_words_hold_every_write_not_only_acceptance'],
     owner='2 ноября 2026', doc='docs/card_prose.md')
rule('verbatim', 'язык', 'Пересказ своими словами, дословно — только в кавычках с указанием, кто сказал',
     [('reading', 'verbatim')], ['test_card_text_follows_the_house_rules'], doc='docs/sources_legal.md')


RULES = R

# Находки приемки, которые проверяют не правило владельца о тексте, а полноту и источники
# карточки (поиск сторон, ИНН, реестры, источники, тип сделки). Записаны здесь списком, чтобы
# новая находка не появлялась без записи в реестре; новых кодов сюда НЕ добавлять — новое
# правило получает запись выше.
NOT_EDITORIAL = {
    'adviser_in_source', 'adviser_not_deal', 'aggregator_cites_primary', 'asset_missing', 'auction_in_text',
    'auction_type', 'buyer_search', 'coverage', 'custody_news_day', 'custody_no_parties', 'custody_parties',
    'custody_type', 'date_basis_invalid', 'disclosure_unchecked', 'double_period', 'entity_in_source', 'fin_is_business',
    'fin_is_reporting', 'fund_status', 'industry_undefined', 'inn_missing', 'internal_id', 'ipo_issuer_as_buyer',
    'jv_participants', 'jv_type', 'late_event_in_terms', 'management_manager', 'management_seller',
    'management_title', 'management_type', 'near_dup', 'one_source', 'open_lot', 'parties_missing',
    'party_in_asset_name', 'party_is_target', 'party_unlinked', 'press', 'profile_desc_source_note',
    'profile_name_is_description', 'registry_owners_unchecked', 'self_sale', 'seller_adviser_no_seller',
    'seller_known', 'seller_registry_unchecked', 'seller_search', 'share_gap', 'source', 'source_telegram_mismatch',
    'stake_acquired_invalid', 'stiff', 'tadviser_markup', 'target_fin_prose', 'truncated', 'undesirable_source',
    'why', 'why_fragment',
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def finding_codes():
    """Коды находок, которые реально выдают приемка (`accept_card`) и проверка готового поста
    (`deal_lines`) — по тексту исходников."""
    codes = set()
    src = open(os.path.join(ROOT, 'pipeline', 'ingest', 'accept_card.py'), encoding='utf-8').read()
    codes |= set(re.findall(r"out\.append\(\(\s*'([a-z_]+)(?::|')", src))
    codes |= set(re.findall(r"\(\s*'([a-z_]+)'\s*\+\s*", src))
    src = open(os.path.join(ROOT, 'pipeline', 'publish', 'deal_lines.py'), encoding='utf-8').read()
    codes |= set(re.findall(r"out\.append\(\(\s*'([a-z_]+)'", src))
    return codes


def reading_keys():
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
    import second_reading
    return set(second_reading.FIELD_QUESTIONS) | set(second_reading.GENERAL_QUESTIONS)


def test_names():
    names = set()
    for name in os.listdir(ROOT):
        if name.startswith('test_') and name.endswith('.py'):
            names |= set(re.findall(r'^def (test_\w+)\(', open(os.path.join(ROOT, name), encoding='utf-8').read(), re.M))
    return names


def code_exists(dotted):
    """'модуль.функция' — есть ли такая функция в pipeline/, pipeline/publish/ или pipeline/ingest/."""
    mod, func = dotted.rsplit('.', 1)
    for sub in ('pipeline', os.path.join('pipeline', 'publish'), os.path.join('pipeline', 'ingest')):
        path = os.path.join(ROOT, sub, mod + '.py')
        if os.path.exists(path) and re.search(r'^def %s\(' % re.escape(func), open(path, encoding='utf-8').read(), re.M):
            return True
    return False


def problems():
    """Что не сходится в реестре — список строк (пустой — все в порядке)."""
    out, codes, keys, tests = [], finding_codes(), reading_keys(), test_names()
    seen = set()
    for r in RULES:
        if r['id'] in seen:
            out.append('%s: повтор id' % r['id'])
        seen.add(r['id'])
        if r['status'] not in ('действует', 'не проверяется', 'ждет решения владельца'):
            out.append('%s: неизвестный статус %r' % (r['id'], r['status']))
        for kind, name in r['checks']:
            if kind == 'finding' and name not in codes:
                out.append('%s: находки %r нет ни в accept_card, ни в deal_lines' % (r['id'], name))
            elif kind == 'reading' and name not in keys:
                out.append('%s: вопроса второго читателя %r нет' % (r['id'], name))
            elif kind == 'code' and not code_exists(name):
                out.append('%s: функции %s нет' % (r['id'], name))
            elif kind not in ('finding', 'reading', 'code'):
                out.append('%s: неизвестный вид проверки %r' % (r['id'], kind))
        for t in r['tests']:
            if t not in tests:
                out.append('%s: теста %s нет' % (r['id'], t))
        if r['status'] == 'действует' and (not r['checks'] or not r['tests']):
            out.append('%s: «действует», но нет %s — поставьте «не проверяется», пока их нет'
                       % (r['id'], 'проверки' if not r['checks'] else 'теста'))
        if r['doc'] and not os.path.exists(os.path.join(ROOT, r['doc'])):
            out.append('%s: документа %s нет' % (r['id'], r['doc']))
    registered = {name for r in RULES for kind, name in r['checks'] if kind == 'finding'}
    for c in sorted(codes - registered - NOT_EDITORIAL):
        out.append('находка %r не записана в реестре правил (pipeline/rules_registry.py)' % c)
    for c in sorted(NOT_EDITORIAL & registered):
        out.append('находка %r и в реестре правил, и в NOT_EDITORIAL — уберите из NOT_EDITORIAL' % c)
    for c in sorted(NOT_EDITORIAL - codes):
        out.append('находки %r больше нет в коде — уберите из NOT_EDITORIAL' % c)
    return out


def main(argv):
    from collections import Counter
    by = Counter(r['status'] for r in RULES)
    print('Правил в реестре: %d — %s' % (len(RULES), ', '.join('%s: %d' % kv for kv in by.most_common())))
    if True:   # пробелы печатаются всегда: это и есть смысл сводки
        for st in ('не проверяется', 'ждет решения владельца'):
            rows = [r for r in RULES if r['status'] == st]
            if rows:
                print('\n%s:' % st.capitalize())
                for r in rows:
                    print('  [%s] %s — %s%s' % (r['area'], r['id'], r['rule'], ('  (%s)' % r['owner']) if r['owner'] else ''))
    bad = problems()
    if bad:
        print('\nРеестр не сходится с кодом:')
        for b in bad:
            print('  - ' + b)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
