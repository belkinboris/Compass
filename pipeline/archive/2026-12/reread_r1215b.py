# -*- coding: utf-8 -*-
"""Вычитка 15 декабря 2026, партия r1215b (тексты статей — data/inbox/triage/sources_2026-12-15_r1215b.json;
истории участников — pipeline/fns_owners.py <ИНН>, без --write).

Десять карточек досье, все «изменены после проверки»: gf2b576fb, gf3cd3078, g6184df02, g707211ba, gd1bf6d5e,
g0e611ecc, g9368796b, gc1037ea9, gb39814c8, g6138adf7. Адреса src открыты 15 декабря 2026 года (urllib с обычным
браузерным User-Agent); РБК (www.rbc.ru, realty.rbc.ru, amp.rbc.ru) скрипту рвет соединение — открыты через
WebFetch (дословные фразы сверены вопросом к странице, текст на диск не лег); tass.ru и ura.news отдают пустую
страницу без JS — факты из них остаются (routines/reread.md, «Не потерять верное»).

Было → стало:
gf3cd3078 («Атернум Капитал» / «Мисс Россия»): в «Оценке» и «Контексте» две фразы, повторявшие построение
  «Коммерсанта» (оценка Бурмистрова, слова Самойлова о доходах), пересказаны своими словами; профилям продавца и предмета — ИНН по API-ФНС: ЗАО «Компания
  «Русский стандарт»» 7707245576 (второй источник — OpenSanctions/Cbonds), ООО «Национальный конкурс красоты»
  7703640374 (ОГРН 1077758387167 совпадает с прежней заметкой); история участников НКК: 12.10.2012 — 100% у
  ЗАО «Компания «Русский стандарт»», 14.09.2026 — 100% у ООО «Атернум Капитал» (дата и продавец карточки
  подтверждены реестром); сняты заметки no_inn.
g707211ba (Боэли / LUKOIL International): «Согласования» — «сказал журналистам» → «сказал»; «По данным Associated
  Press, OFAC проверит…» → «По словам чиновника администрации США…» (РБК, 11.12.2026: «по словам одного из
  чиновников»); «Условия» — «агентство Associated Press узнало от двух чиновников» → «два высокопоставленных
  чиновника администрации США сообщили»; «Контекст» — соглашение с Carlyle «в конце июня 2026 года истекло» →
  обе версии: Ведомости (Финмаркет) — конец июня, Коммерсантъ и РБК — конец июля.
gd1bf6d5e («Циан»): покупатель «Леван Назаров, «Атон»» → «ООО «Технологии недвижимости», «Атон холдинг»» (раскрытие
  «Циана» по Интерфаксу: «Компания ООО "Технологии недвижимости" Левана Назарова приобрела 21,97%… «Атон
  холдинг»»); «52% голосующих акций МКПАО «Циан»» оставлено (доля голосующих акций точнее: от всех акций это
  46,39%) — заметка checked.share_form.
gc1037ea9 (ЗПИФ «Аталанта» / «Бифорком тек»): сумма «2–4 млрд ₽ (по оценке)» → «Не раскрыта» (2–4 млрд — оценка
  юриста Ярослава Хевролина, 2–3 млрд — аналитика Дениса Дегтяря; обе уже в «Оценке»); «Предмет / доля» — пересказ
  механики → «7,8% доли в ООО «Бифорком тек»», механика и строки ЕГРЮЛ перенесены в «Как устроена сделка»;
  «после их уход» → «после их ухода».
gb39814c8 («Прометей» / «Гусар»): «Предмет / доля» → «25% доли в ООО «Гусевский арматурный завод «Гусар»»», 100%
  после сделки — в «Как устроена сделка»; «Триггером чаще служит не календарная дата, а конкретное событие» —
  этого Левицкий не говорил («Исполнение привязывают к определенному сроку или наступлению конкретных
  событий») → пересказ по статье, с его словами об опционных соглашениях.
g6138adf7 (Мосбиржа / «Сити-4»): сумма «14–22 млрд ₽ (по оценке)» → «Не раскрыта» (22 млрд — подсчет Дмитрия
  Венчковского, 14–16 млрд — мнение Александра Богданова, 20–25 млрд — рейтинг IBC/NF Group; все в «Оценке»).
gf2b576fb, g6184df02, g0e611ecc, g9368796b — правок нет.

Таблица FIXES пуста: все правки — этим разовым скриптом (поле целиком с цитатой через fact_edit_guard.log,
проза — точечной заменой куска, снятые суммы — в retracted, заметки, профили, строки реестра ИНН).

Запуск: python3 pipeline/archive/2026-12/reread_r1215b.py [--write]
"""

DAY = '2026-12-15'
BY = 'вычитка r1215b'

# ---------------------------------------------------------------- адреса и цитаты
CNEWS_B4 = 'https://www.cnews.ru/news/top/2026-11-25_zakrytyj_paevyj_fond_investiroval'
Q_B4_EST = 'Хевролин полагает, что доля может стоить 2–4 млрд руб.'
Q_B4_SHARE = ('ЗПИФ «Аталанта» под управлением «Вим сбережения» купил 7,8% в российском разработчике полного цикла '
              'оборудования для ЦОД и телекома.')
VED_MOEX = 'https://www.vedomosti.ru/realty/articles/2025/11/01/1151869-mosbirzha-zakrila'
Q_MOEX_EST = ('Сумма сделки могла составить порядка 22 млрд руб., подсчитал руководитель направления корпоративных '
              'услуг департамента офисной недвижимости Commonwealth Partnership Дмитрий Венчковский.')
KOM_GUSAR = 'https://www.kommersant.ru/doc/9130401'
Q_GUSAR = ('Принадлежавшая фонду доля в 25% перешла ООО «Корпорация "Прометей"», пакет которого увеличился до 100%.')
IFX_CIAN = 'https://www.interfax.ru/business/1131762'
Q_CIAN = ('Компания ООО "Технологии недвижимости" Левана Назарова приобрела 21,97% МКПАО "Циан", сообщил сам "Циан". '
          'Новым владельцем еще 21,41% МКПАО стала инвестиционная группа "Атон холдинг".')

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('gc1037ea9', 'sum', '2–4 млрд ₽ (по оценке)', 'Не раскрыта', Q_B4_EST, CNEWS_B4),
 ('gc1037ea9', 'eco.sum', '2–4 млрд ₽ (по оценке)', 'Не раскрыта', Q_B4_EST, CNEWS_B4),
 ('gc1037ea9', 'eco.share',
  '7,8% долей в ООО «Бифорком тек» получил ЗПИФ «Аталанта» — не выкупом, а через увеличение уставного капитала '
  'компании: он поднялся с 109,1 млн до 118,3 млн рублей. Из-за этого доля прежнего единственного владельца, ЗПИФ '
  '«Б4 Развитие», сократилась до 92,2%. В ЕГРЮЛ эти 92,2% записаны двумя строками: 78,3757% — на паевой фонд под '
  'управлением АО «Апекс менеджмент», 13,831% — на ООО «Когнитек», которое целиком принадлежит паевому фонду под '
  'управлением той же компании. До сделки у них было 85% и 15%. Фонду под управлением ООО «Вим сбережения» '
  'записано 7,7933%.',
  '7,8% доли в ООО «Бифорком тек»', Q_B4_SHARE, CNEWS_B4),
 ('g6138adf7', 'sum', '14–22 млрд ₽ (по оценке)', 'Не раскрыта', Q_MOEX_EST, VED_MOEX),
 ('g6138adf7', 'eco.sum', '14–22 млрд ₽ (по оценке)', 'Не раскрыта', Q_MOEX_EST, VED_MOEX),
 ('gb39814c8', 'eco.share',
  '25% доли в ООО «Гусевский арматурный завод «Гусар»», которые оставались у фонда Газпромбанка, перешли '
  '«Корпорации «Прометей»»; ее пакет в заводе вырос до 100%.',
  '25% доли в ООО «Гусевский арматурный завод «Гусар»»', Q_GUSAR, KOM_GUSAR),
 ('gd1bf6d5e', 'buyer_name', 'Леван Назаров, «Атон»', 'ООО «Технологии недвижимости», «Атон холдинг»',
  Q_CIAN, IFX_CIAN),
]
PLAIN = [
 ('gc1037ea9', 'sum_basis', 'estimate', None),
 ('g6138adf7', 'sum_basis', 'estimate', None),
]
# снятые значения — в retracted, чтобы обогащение их не вернуло (docs/card_editing.md)
RETRACT = [
 ('gc1037ea9', 'sum', '2–4 млрд ₽ (по оценке)'),
 ('g6138adf7', 'sum', '14–22 млрд ₽ (по оценке)'),
 ('gd1bf6d5e', 'buyer_name', 'Леван Назаров, «Атон»'),
]
SRC_ADD = []

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 ('g707211ba', 'law.appr',
  'Вагит Алекперов сказал журналистам, что заявка', 'Вагит Алекперов сказал, что заявка'),
 ('g707211ba', 'law.appr',
  'По данным Associated Press, OFAC проверит сделку', 'По словам чиновника администрации США, OFAC проверит сделку'),
 ('g707211ba', 'law.terms',
  'В начале декабря агентство Associated Press узнало от двух чиновников администрации США, что доля составит',
  'В начале декабря два высокопоставленных чиновника администрации США сообщили, что доля составит'),
 ('g707211ba', 'eco.context',
  'не получило одобрения OFAC и в конце июня 2026 года истекло.',
  'не получило одобрения OFAC и истекло — по одним данным, в конце июня 2026 года, по другим — в конце июля.'),
 ('gc1037ea9', 'law.struct',
  'переход зарегистрирован в ЕГРЮЛ 10 ноября 2026 года.',
  'переход зарегистрирован в ЕГРЮЛ 10 ноября 2026 года. Уставный капитал вырос со 109,1 млн до 118,3 млн ₽, и '
  'доля прежнего единственного владельца, ЗПИФ «Б4 Развитие», сократилась до 92,2%. В ЕГРЮЛ эти 92,2% записаны '
  'двумя строками: 78,3757% — на паевой фонд под управлением АО «Апекс менеджмент», 13,831% — на ООО «Когнитек», '
  'которое целиком принадлежит паевому фонду под управлением той же компании (до сделки — 85% и 15%). Фонду '
  '«Аталанта» под управлением ООО «Вим сбережения» записано 7,7933%.'),
 ('gc1037ea9', 'eco.context',
  'доля рынка, которая освободилась после их уход.', 'доля рынка, которая освободилась после их ухода.'),
 ('gb39814c8', 'law.struct',
  'Переход доли записан в ЕГРЮЛ в июле. Инвестдиректор BGP Capital Юрий Левицкий поясняет логику таких '
  'договоренностей: бывший совладелец получает право продать остаток пакета, а новый собственник — право его '
  'забрать себе. Триггером чаще служит не календарная дата, а конкретное событие: исправный график кредитных '
  'платежей, достижение нужных финансовых метрик или закрытие крупных судебных споров.',
  'Переход доли записан в ЕГРЮЛ в июле; после него «Корпорации «Прометей»» принадлежит 100% завода. Инвестдиректор '
  'BGP Capital Юрий Левицкий называет обычной механикой таких сделок опционные соглашения: бывший совладелец '
  'получает право продать остаток пакета, а новый собственник — право его забрать себе. Исполнение, по его словам, '
  'привязывают либо к сроку, либо к событию: заемщик без сбоев гасит кредит, компания достигает оговоренных '
  'финансовых результатов, крупные судебные споры закрыты.'),
 ('gf3cd3078', 'eco.context',
  'Роман Самойлов добавляет региональные отборочные этапы, продажу билетов и коммерческие мероприятия:',
  'Роман Самойлов называет еще три статьи дохода — отборы в регионах, билеты и коммерческие события:'),
 ('gf3cd3078', 'eco.val',
  'Гендиректор «Infoline-Аналитики» Михаил Бурмистров оценил весь бизнес НКК — с товарным знаком и другими '
  'нематериальными активами — в 80–100 млн ₽.',
  'Весь бизнес НКК, включая товарный знак и прочие нематериальные активы, стоит 80–100 млн ₽ — такую оценку '
  'дает гендиректор «Infoline-Аналитики» Михаил Бурмистров.'),
]

# ---------------------------------------------------------------- профили: (id, поле, старое, новое)
PROFILE_EDITS = [
 ('g37386a99', 'legal_short', None, 'ЗАО «Компания «Русский стандарт»»'),
 ('gf47ba29f', 'legal_short', None, 'ООО «Национальный конкурс красоты»'),
]

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 15 декабря 2026 года: '
NOTES = {
 'gf3cd3078': {'checked': {'registry_owners': REG + (
     'ООО «Национальный конкурс красоты» (ИНН 7703640374, ОГРН 1077758387167): 12.10.2012 — 100% у ЗАО «Компания '
     '«Русский стандарт»» (ИНН 7707245576); 14.09.2026 — 100% перешли ООО «Атернум Капитал» (ИНН 9707061156) — '
     'продажа доли целиком, не вход через капитал. Дата карточки и продавец — по реестру. У «Атернум Капитал» '
     'единственный участник — ООО «КСП Капитал УА» (доверительный управляющий ЗПИФ), с 07.09.2026.')}},
 'gd1bf6d5e': {
  'checked': {'share_form': (
     '«52% голосующих акций МКПАО «Циан»» — так раскрытие «Циана» считает долю продавцов (без акций Cian Investments '
     'Limited под программу мотивации); от всех акций это 46,39%, поэтому «52% акций» было бы неверно. Форма доли '
     'в АО соблюдена, слово «голосующих» уточняет базу (вычитка r1215b, 15 декабря 2026).')},
  'no_profile': {'buyer': (
     'Покупатели — ООО «Технологии недвижимости» Левана Назарова (21,97% всех акций) и инвестиционная группа «Атон '
     'холдинг» (21,41%), по раскрытию «Циана» в пересказе Интерфакса 27.11.2026; ИНН «Технологий недвижимости» '
     'поиск API-ФНС 15 декабря 2026 года не вернул (сервис отвечал 503), профили не заведены — стороны текстом.'),
   'seller': (
     'Продавцы — Дмитрий Крюков, Дмитрий Демин и Максим Мельников, физические лица; их пакеты были записаны на '
     'иностранные компании Ronder HK Limited, Speedtime HK Limited, LBVF Investments Limited, MM Asia Invest '
     'Limited и Dias Holding Limited (раскрытие «Циана» по РБК и АК&М); история участников ЕГРЮЛ (API-ФНС) у '
     'МКПАО акционеров не показывает, продавцы — по раскрытию; профили физлицам не заводятся.')}},
}
DROP_NOTES = [
 ('gf3cd3078', 'no_inn', 'target'),
 ('gf3cd3078', 'no_inn', 'seller'),
]

REGISTRY_ROWS = (
 ('gf47ba29f', '7703640374',
  'Вычитка r1215b (2026-12-15): ООО «Национальный конкурс красоты» (ОГРН 1077758387167, регистрация 27.07.2007) — '
  'поиск API-ФНС по имени, ОГРН совпадает с найденным при сборке карточки; история участников: ЗАО «Компания '
  '«Русский стандарт»» 100% → ООО «Атернум Капитал» 100% с 14.09.2026, как в «Коммерсанте» 25.11.2026.'),
 ('g37386a99', '7707245576',
  'Вычитка r1215b (2026-12-15): ЗАО «Компания «Русский стандарт»» — ИНН из истории участников ООО «Национальный '
  'конкурс красоты» (API-ФНС) и в OpenSanctions/Cbonds (ОГРН 1027739080500, Краснопресненская набережная); это '
  'не банк «Русский стандарт» (ИНН 7707056547).'),
)


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _get(c, field):
    cur = c
    for p in field.split('.'):
        if isinstance(cur, list):
            cur = cur[int(p)]
        else:
            cur = (cur or {}).get(p)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for p in parts[:-1]:
        cur = cur[int(p)] if isinstance(cur, list) else cur.setdefault(p, {})
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    elif value is None:
        cur.pop(last, None)
    else:
        cur[last] = value


def _sync_fix_records(data, before):
    """Правка поля мимо таблицы синхронизирует запись тем же коммитом (docs/card_editing.md)."""
    import review
    n = 0
    comps = data.get('companies')
    ids = set(before)
    for fx in review.FIXES:
        if fx.get('id') not in ids or fx.get('field') == 'src':
            continue
        old_card, card = before[fx['id']], _card(data, fx['id'])
        if review.already_applied(dict(fx), old_card, comps) and not review.already_applied(dict(fx), card, comps):
            fp = review.fix_fingerprint(fx['new'])
            lst = card.setdefault('proofread_absorbed', {}).setdefault(fx['field'], [])
            if fp not in lst:
                lst.append(fp)
                n += 1
    return n


def _oneoff_apply(data):
    import copy
    import fact_edit_guard
    n = 0
    ids = ({e[0] for e in FIELD_EDITS} | {e[0] for e in TEXT_EDITS} | set(NOTES) | {e[0] for e in PLAIN}
           | {e[0] for e in DROP_NOTES} | {e[0] for e in SRC_ADD} | {e[0] for e in RETRACT})
    before = {cid: copy.deepcopy(_card(data, cid)) for cid in ids}
    comps = data['companies']
    for pid, field, old, new in PROFILE_EDITS:
        p = comps[pid]
        if p.get(field) == new:
            continue
        assert p.get(field) == old, (pid, field, p.get(field))
        p[field] = new
        n += 1
    for cid, field, old, new, quote, url in FIELD_EDITS:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, copy.deepcopy(new))
        fact_edit_guard.log(c, field, copy.deepcopy(new), quote, url, BY, DAY)
        n += 1
    for cid, field, old, new in PLAIN:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, new)
        n += 1
    for cid, field, value in RETRACT:
        lst = _card(data, cid).setdefault('retracted', {}).setdefault(field, [])
        if value not in lst:
            lst.append(value)
            n += 1
    for cid, label, url in SRC_ADD:
        c = _card(data, cid)
        if not any(u == url for _l, u in c.get('src') or []):
            c.setdefault('src', []).append([label, url])
            n += 1
    for cid, field, old, new in TEXT_EDITS:
        c = _card(data, cid)
        cur = _get(c, field) or ''
        if cur == new or (new and new in cur and (old not in cur or old in new) and cur.count(old) <= new.count(old)) \
                or (not new and old not in cur):
            continue
        assert cur.count(old) == 1, (cid, field, cur[:200])
        _set(c, field, cur.replace(old, new).strip() or ('—' if field.startswith(('eco.', 'law.')) else ''))
        n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    for cid, sect, key in DROP_NOTES:
        an = _card(data, cid).setdefault('accepted_notes', {})
        if key in (an.get(sect) or {}):
            del an[sect][key]
            if not an[sect]:
                del an[sect]
            n += 1
    n += _sync_fix_records(data, before)
    return n


def _registry_block(root):
    """Строки реестра ИНН, которых еще нет (fns_registry.by_company_id)."""
    import importlib
    import sys
    sys.path.insert(0, root + '/pipeline')
    import fns_registry
    importlib.reload(fns_registry)
    have = fns_registry.by_company_id()
    rows = [r for r in REGISTRY_ROWS if r[0] not in have]
    if not rows:
        return ''
    out = ['# Вычитка r1215b — 2026-12-15 (pipeline/archive/2026-12/reread_r1215b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-15\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


def _oneoff_main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _oneoff_apply(data)
    block = _registry_block(root)
    if not n and not block:
        print('Уже применено.')
        return 0
    if n:
        mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
        bad = fact_edit_guard.unbacked(old, data)
        assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок, строк реестра ИНН: %d. Запись — с ключом --write.'
              % (n, block.count('company_id')))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        _oneoff_apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    if block:
        reg = os.path.join(root, 'pipeline', 'fns_registry.py')
        src = open(reg, encoding='utf-8').read()
        anchor = 'def by_company_id('
        assert src.count(anchor) == 1
        with open(reg, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, block + anchor))
    print('ЗАПИСАНО: %d правок, строк реестра ИНН: %d.' % (n, block.count('company_id')))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
