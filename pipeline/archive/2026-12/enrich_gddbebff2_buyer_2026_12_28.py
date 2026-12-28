# -*- coding: utf-8 -*-
"""Карточка gddbebff2 (Akzo Nobel продала российские компании): назван покупатель — ООО «Глобал Энерджи».

ОТКУДА. Приток 28 декабря 2026, сырье d68150760: «Коммерсантъ» 28.12.2026 (doc/9225830, текст на диске
data/inbox/raw/2026-12-28-articles.jsonl) — «Российские активы нидерландского производителя красок Akzo Nobel N.V.
выкупило ООО «Глобал Энерджи», следует из данных ЕГРЮЛ». Проверено реестром (pipeline/fns_owners.py 5034019048 и
4825041742 --write, 28.12.2026): в обоих ООО запись 2026-12-25 — стало ООО "ГЛОБАЛ ЭНЕРДЖИ" (ИНН 9728114850) 100%.

Не через FIXES: у title и law.struct уже есть записи других партий (образец — reread_l1226a.py рядом): отпечатки
прежних записей поглощаются proofread.absorb_fixes, факты подтверждаются fact_edit_guard.log, новая проза идет через
prose_gate.prose_problems. Дата карточки (18.12.2026, объявление продавца) не тронута: продавец назвал сделку
завершенной 18 декабря, 25 декабря — день записи в реестре.

    python3 pipeline/archive/2026-12/enrich_gddbebff2_buyer_2026_12_28.py            # сухой прогон
    python3 pipeline/archive/2026-12/enrich_gddbebff2_buyer_2026_12_28.py --write
"""

ID = 'gddbebff2'
DAY = '2026-12-28'
BY = 'приток 28.12.2026, сырье d68150760'
URL = 'https://www.kommersant.ru/doc/9225830'
SRC = ['Коммерсантъ (28 декабря 2026)', URL]

BUYER = 'ООО «Глобал Энерджи»'
Q_BUYER = ('Российские активы нидерландского производителя красок Akzo Nobel N.V. выкупило ООО «Глобал Энерджи», '
           'следует из данных ЕГРЮЛ. К «Глобал Энерджи» 25 декабря перешли 100% в ООО «Акзо Нобель Лакокраска», '
           'управляющем производством порошковых красок в Орехово-Зуево, и 100% в ООО «Акзо Нобель Коутингс», которое '
           'выпускает материалы для рулонного проката, морских и защитных покрытий в Липецке. Смена собственника еще '
           'одной компании — ЗАО «Акзо Нобель Декор», занимающейся производством декоративных красок в Балашихе, в '
           'ЕГРЮЛ не отражена.')
Q_OWNER = ('«Глобал Энерджи» существует с конца 2023 года, учредитель — Владислав Киселев. По данным СПАРК, в '
           '2025–2026 годах он был гендиректором АО «РТ-Оператор системы учета баллонов», оператора ГИС ППР — системы '
           'учета жизненного цикла продукции повышенного риска. Господин Киселев с Татьяной Шереметьевой владеют по '
           '50% в компании «Альп Фасад», которая занимается строительством и поставкой техники. В числе ее партнеров '
           'названы «Удоканская медь», «Полюс», «Ростех», СИБУР и т. д.')

TITLE_OLD = 'Akzo Nobel продала свои активы в России'
TITLE_NEW = 'ООО «Глобал Энерджи» купило российские компании Akzo Nobel'

STRUCT_OLD_TAIL = ('Покупателя Akzo Nobel не назвала; ее юридический консультант называет его только российским '
                   'инвестором.\n\nО продаже сообщил продавец, а в ЕГРЮЛ смена владельцев на 18 декабря 2026 года еще '
                   'не записана. Поэтому участники обоих ООО в реестре пока прежние: в каждом их двое — Akzo Nobel '
                   'Coatings International B.V., у которой почти весь уставный капитал, и Panter B.V. Чья компания '
                   'Panter B.V. и продана ли ее доля, в сообщениях о сделке не сказано. «Акзо Нобель Декор» записано '
                   'в реестре как ЗАО, а в указе и в сообщениях о сделке названо АО; акционеров общества реестр не '
                   'показывает.')
STRUCT_NEW_TAIL = ('Покупателя Akzo Nobel не назвала, он стал известен из ЕГРЮЛ: с 25 декабря 2026 года ООО «Глобал '
                   'Энерджи» принадлежат 100% ООО «Акзо Нобель Лакокраска» и 100% ООО «Акзо Нобель Коутингс».\n\n'
                   'Раньше в каждом из двух ООО было по два участника — Akzo Nobel Coatings International B.V. с почти '
                   'всем уставным капиталом и Panter B.V.; новому владельцу отошли доли обеих. Перешли ли к нему акции '
                   '«Акзо Нобель Декор», по реестру не видно: акционеров общества он не показывает. В реестре оно '
                   'записано как ЗАО, а в указе и в сообщениях о сделке названо АО.')
Q_STRUCT = Q_BUYER + ' 25 декабря 2026 года. 18 декабря 2026 года.'

CTX_ADD = ('\n\nООО «Глобал Энерджи» работает с конца 2023 года, его учредил Владислав Киселев. В 2025–2026 годах '
           'Киселев, по данным СПАРК, руководил АО «РТ-Оператор системы учета баллонов». Вместе с Татьяной '
           'Шереметьевой он владеет компанией «Альп Фасад» — у каждого по 50%. «Альп Фасад» строит и поставляет '
           'технику; своими партнерами она называет «Удоканскую медь», «Полюс», «Ростех» и СИБУР.')

NO_PROFILE_BUYER = ('ООО «Глобал Энерджи» (ИНН 9728114850 по ЕГРЮЛ, API-ФНС 28.12.2026) создано в конце 2023 года и в '
                    'базе участвует только в этой сделке — профиль не заводили; учредитель по «Коммерсанту» '
                    '(28.12.2026) — Владислав Киселев. До 28.12.2026 покупателя не называл никто: сообщение Akzo Nobel '
                    'от 18.12.2026, «Коммерсантъ», Интерфакс, Прайм, Фонтанка, Эксперт, «Деловой Петербург», Coatings '
                    'World, Reuters, Bloomberg, Ведомости, ТАСС, mergers.ru.')
REG_ADD = (' Приток 28.12.2026 (API-ФНС, fns_owners.py): в ООО «Акзо Нобель Лакокраска» (ИНН 5034019048) и ООО «Акзо '
           'Нобель Коутингс» (ИНН 4825041742) запись 25.12.2026 — единственным участником стало ООО «Глобал Энерджи» '
           '(ИНН 9728114850) 100%; доли Akzo Nobel Coatings International B.V. и Panter B.V. ушли целиком. «Акзо '
           'Нобель Декор» — акционерное общество, акционеров реестр не показывает.')


def _apply(c):
    import fact_edit_guard
    import proofread
    n = 0
    if c.get('buyer_name') != BUYER:
        assert c.get('buyer_name') is None and c.get('buyer') is None, (c.get('buyer'), c.get('buyer_name'))
        c['buyer_name'] = BUYER
        fact_edit_guard.log(c, 'buyer_name', BUYER, Q_BUYER, URL, BY, DAY)
        n += 1
    if c['title'] != TITLE_NEW:
        assert c['title'] == TITLE_OLD, c['title']
        c['title'] = TITLE_NEW
        fact_edit_guard.log(c, 'title', TITLE_NEW, Q_BUYER, URL, BY, DAY)
        proofread.absorb_fixes(c, {'title'})
        n += 1
    s = c['law']['struct']
    if STRUCT_NEW_TAIL not in s:
        assert s.count(STRUCT_OLD_TAIL) == 1 and s.endswith(STRUCT_OLD_TAIL), s
        c['law']['struct'] = s.replace(STRUCT_OLD_TAIL, STRUCT_NEW_TAIL, 1)
        proofread.absorb_fixes(c, {'law.struct'})
        n += 1
    if CTX_ADD.strip() not in c['eco']['context']:
        assert 'Глобал Энерджи' not in c['eco']['context']
        c['eco']['context'] += CTX_ADD
        proofread.absorb_fixes(c, {'eco.context'})
        n += 1
    if not any(len(x) > 1 and x[1] == URL for x in c['src']):
        c['src'].append(SRC)
        n += 1
    notes = c.setdefault('accepted_notes', {})
    if notes.setdefault('no_profile', {}).get('buyer') != NO_PROFILE_BUYER:
        notes['no_profile']['buyer'] = NO_PROFILE_BUYER
        n += 1
    reg = notes.setdefault('checked', {}).get('registry_owners') or ''
    if REG_ADD.strip() not in reg:
        notes['checked']['registry_owners'] = (reg + REG_ADD).strip()
        n += 1
    return n


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    import prose_gate
    for field, text, quote in (('law.struct', STRUCT_NEW_TAIL, Q_STRUCT), ('eco.context', CTX_ADD.strip(), Q_OWNER)):
        bad = prose_gate.prose_problems(text, quote, field)
        assert not bad, (field, bad)
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(next(d for d in data['deals'] if d['id'] == ID))
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data)
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: правок %d. Запись — с ключом --write.' % n)
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(next(d for d in fresh['deals'] if d['id'] == ID))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: правок %d.' % n)
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
