# -*- coding: utf-8 -*-
"""Вычитка 17 декабря 2026, партия d1217b: десять карточек, добавленных 2–7 декабря 2026 года (полная вычитка, «по
порядку»). Тексты статей — data/inbox/triage/sources_2026-12-17_d1217b.json (все 47 адресов src открыты скриптом:
urllib, обычный браузерный User-Agent; плюс saby.ru для gde630f71); реестр — pipeline/party_legal_names.py (без
--write).

Отметку получают все десять: g1c67696d, g2102fa4a, gde630f71, g93f4b1e9, g5ca943ae, g27b7743b, g2193455a,
gbdbb72e9, gb276639b, g6a1f3aee. Таблица FIXES пуста: все правки — разовой частью этого файла (заголовок, сумма
«До …», куски прозы и адрес источника таблицей не пишутся); факты — с fact_edit_guard.log.

Было → стало:
g1c67696d (ПромИнвест / Ключевский завод ферросплавов):
  title: «„ПромИнвест“ купил четверть Ключевского завода ферросплавов» (доля словом — находка title_word_share) →
    «„ПромИнвест“ купил пакет акций Ключевского завода ферросплавов» (Накануне.RU: «17 февраля ВТБ перевел 91,48 млн
    акций КЗФ… Конечным получателем указан „Техноимпульс Инвест“, позднее переименованный в АО „ПромИнвест“»; доли
    процентом ни один источник не называет — 25% было бы нашим расчетом 91,48 из 365,9 млн).
  law.struct: «Рассмотрение продолжится 16 декабря 2026 года.» (событие позже закрытия, подсказка late_event_in_terms)
    → снято; в конец eco.context — «Продолжение рассмотрения иска о пакете 50,02% акций было назначено на 16 декабря
    2026 года.» (Pervo.info: «16 декабря Арбитражный суд Свердловской области продолжит рассмотрение дела»).
g27b7743b («Индекс Групп» / «Линк Фэшн»):
  sum, eco.sum: «500 млн ₽ (по оценке)» → «До 500 млн ₽ (по оценке)» (Известия: Сумишевская и Бурмистров «считают,
    что она могла составить до 500 млн рублей» — это верхняя граница; в eco.val верно «не выше 500 млн ₽»).
g2193455a («ПНК-Урал» / ПНК):
  title: «„ПНК-Урал“ купила…» → «„ПНК-Урал“ купил у РЖД 25% акций ПНК» (аббревиатура — мужской род,
    docs/card_title.md; так же d1216b «Эфко» и «Оз8»).
gbdbb72e9 («Промышленные сооружения» / «Айти Технологии»):
  extra: снято второе предложение «В единственной публикации о сделке покупатель назван «Промышленные активы» и
    «Промышленные технологии»…» — пересказ ошибок статьи, а не факт о сделке; к тому же сегодня в тексте Фонтанки
    покупатель назван верно («АО „Промышленные сооружения“»), осталась только «Айти Групп» в одном месте. Стороны
    сверены с ЕГРЮЛ (API-ФНС), заметка в accepted_notes.checked.
g6a1f3aee (ЛУКОЙЛ / КТК-Р):
  eco.rationale: «ЛУКОЙЛ, скорее всего, готовит продажу зарубежного бизнеса и до нее забирает российские активы…»
    (версия без автора) → с автором: Freedom Finance Global («По всей видимости, компания готовится к продаже Lukoil
    International… концерну Тодда Боэли»; «ЛУКОЙЛ получает право выкупить у своей иностранной „дочки“ входящие в
    группу активы»).
gde630f71 («Уберемонт»):
  src: + Saby.ru (saby.ru/profile/9717136509) — карточка юрлица, откуда взяты финансы в «Показателях» («Чистые активы
    отрицательные», выручка 0 / 0 / 37 тыс. ₽ и убыток за 2023–2025 годы): источник читали при сборке, но в src его
    не было.

Проверено, правок нет: g2102fa4a (реестр: 27.11.2026 Кремнев А. Н. 100% → 50%, Кремнев И. А. +50%), g93f4b1e9
  (реестр: 05.10.2026 «Просвещение-Союз» 50,1%, доли троих уменьшились пропорционально), g5ca943ae (ПАО, акционеров
  реестр не показывает; продавец по ЕАН, предписание ЦБ от 10.11.2026), gb276639b (реестр: 04.12.2026 «Плаза Групп»
  100%; все числа торгов и УФАС сверены с Коммерсантом, Абирегом, Площадью, АБН).

Не правилось, на заметку исполнителю:
  gde630f71 extra «Платформа работает с мая 2026 года в пилотном режиме: …первые 6 месяцев…» — 1 декабря фраза
    стояла на uberemont.ru (цитата в written_2026_12_01_vm.py), 17 декабря на главной ее уже нет (метка «Ранний
    доступ»). Факт из источника, который сегодня изменился, не снимается.
  «Индекс Групп» и «Плаза Групп» в заголовках — «купила»: род названия «…Групп» в базе разнобойный (АлфиГрупп,
    Сетново Групп — «купил»; Биннофарм Групп, Е1 Групп — «купила»), пост «Индекс Групп» владелец правил 4 декабря и
    род не тронул — оставлено.

Поиск источников: все адреса src открылись (Ведомости у g93f4b1e9 — 22% текста за подпиской, факты из закрытой части
  не снимались). Первоисточники агрегаторов: Sostav у g93f4b1e9 и g27b7743b пересказывает «Ведомости» и «Известия» —
  обе статьи стоят в src первыми; Рамблер у g1c67696d — перепечатка «Уральского меридиана» (signalural.ru), факт о
  декабре 2025 года подтвержден самим текстом Рамблера. kad.arbitr.ru (ссылка из Накануне.RU) — не открывали
  (капча, отмечено при приемке).

Запуск: python3 pipeline/ingest/fixes/reread_2026_12_17_d1217b.py [--write]     (разовая часть; FIXES пуст)
"""

FIXES = []

DAY = '2026-12-17'
BY = 'вычитка d1217b'

# ---------------------------------------------------------------- адреса и цитаты
NAK = 'https://www.nakanune.ru/articles/125323/'
Q_KZF = ('17 февраля ВТБ перевел 91,48 млн акций КЗФ в депозитарий "НК Банк". Конечным получателем указан '
         '"Техноимпульс Инвест" , позднее переименованный в АО "ПромИнвест"')
IZ = 'https://iz.ru/2212909/denis-kuznetcov/stokmann-prodal-byvshie-magaziny-hugo-boss-v-rossii'
Q_LINK = ('Партнер One Story Ольга Сумишевская и генеральный директор «Infoline-аналитики» Михаил Бурмистров '
          'считают, что она могла составить до 500 млн рублей.')
PRIME = 'https://1prime.ru/20261203/rzhd-875754845.html'
Q_PNK = ('"Аукцион проводился с соблюдением преимущественного права ООО "ПНК-Урал" - акционера АО "ПНК" - на '
         'приобретение акций компаний. 20 ноября акционер этим правом воспользовался, а 26 ноября сделка была '
         'закрыта: акции оплачены и перешли новому владельцу"')

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('g1c67696d', 'title', '«ПромИнвест» купил четверть Ключевского завода ферросплавов',
  '«ПромИнвест» купил пакет акций Ключевского завода ферросплавов', Q_KZF, NAK),
 ('g27b7743b', 'sum', '500 млн ₽ (по оценке)', 'До 500 млн ₽ (по оценке)', Q_LINK, IZ),
 ('g27b7743b', 'eco.sum', '500 млн ₽ (по оценке)', 'До 500 млн ₽ (по оценке)', Q_LINK, IZ),
 ('g2193455a', 'title', '«ПНК-Урал» купила у РЖД 25% акций ПНК', '«ПНК-Урал» купил у РЖД 25% акций ПНК', Q_PNK, PRIME),
]
PLAIN = []
RETRACT = []
SRC_ADD = [
 ('gde630f71', 'Saby.ru', 'https://saby.ru/profile/9717136509'),
]

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 # Заседание 16 декабря 2026 года — позже закрытия: из «Как устроена сделка» в «Контекст», прошедшим временем
 # (Pervo.info: «16 декабря Арбитражный суд Свердловской области продолжит рассмотрение дела о смене владельца КЗФ»).
 ('g1c67696d', 'law.struct', ' Рассмотрение продолжится 16 декабря 2026 года.', ''),
 ('g1c67696d', 'eco.context', 'механизм, держателя акций и долю он не назвал.',
  'механизм, держателя акций и долю он не назвал.\n\nПродолжение рассмотрения иска о пакете 50,02% акций было '
  'назначено на 16 декабря 2026 года.'),
 # Пересказ опечаток статьи — не факт о сделке; в нынешнем тексте Фонтанки покупатель назван верно.
 ('gbdbb72e9', 'extra',
  ' В единственной публикации о сделке покупатель назван «Промышленные активы» и «Промышленные технологии», а '
  'купленная компания в одном месте — «Айти Групп»; в ЕГРЮЛ это АО «Промышленные сооружения» и АО «Айти Технологии».',
  ''),
 # Версия без автора в «Цели сделки» — с автором (Freedom Finance Global, smart-lab.ru).
 ('g6a1f3aee', 'eco.rationale',
  'ЛУКОЙЛ, скорее всего, готовит продажу зарубежного бизнеса и до нее забирает российские активы у LUKOIL '
  'International GmbH: саму эту компанию покупает консорциум во главе с Eldridge.',
  'В Freedom Finance Global считают, что ЛУКОЙЛ готовится продать LUKOIL International GmbH консорциуму во главе с '
  'Eldridge и до этого забирает у нее российские активы группы.'),
]

PROFILE_EDITS = []

# ---------------------------------------------------------------- заметки
NOTES = {
 'gbdbb72e9': {'checked': {'source_names': (
     'Вычитка d1217b, 17 декабря 2026 года: в тексте Фонтанки (fontanka.ru/2026/12/04/76812333) покупатель теперь '
     'назван «Промышленные сооружения», «Айти Групп» осталось в одном месте; по ЕГРЮЛ (API-ФНС) — АО «Промышленные '
     'сооружения» (ИНН 9727091649) и АО «Айти Технологии» (ИНН 9719080611), запись 02.12.2026. Предложение extra о '
     'путанице названий снято.')}},
}
DROP_NOTES = []
REGISTRY_ROWS = ()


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
    out = ['# Вычитка d1217b — 2026-12-17 (pipeline/ingest/fixes/reread_2026_12_17_d1217b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-17\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


def _oneoff_main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))  # pipeline/ingest/fixes → корень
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
