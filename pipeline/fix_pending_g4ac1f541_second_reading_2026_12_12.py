# -*- coding: utf-8 -*-
"""Второе чтение 12 декабря 2026, «Стереотек» (g4ac1f541, очередь) — правки, которые не проходят через
proofread.py (поле снимается целиком; в текст приходят числа из выписки ЕГРЮЛ и год прошлого раунда).

  eco.val      снято: ни оценки, ни мультипликатора, повтор суммы; фраза о раунде А на 150 млн ₽ — в law.struct.
  extra        снято: повтор eco.val и law.struct.
  law.struct   абзац о владельцах — по истории участников ЕГРЮЛ (ИНН 3459068062, fns_owners.py): полные имена,
               все доли, даты 28.12.2023 и 28.05.2024; «(Kama Flow)» при ООО «КФ Венчурс» убрано — в источниках
               карточки этой связки нет.
  eco.context  прошлый раунд — февраль 2022 года, клиенты — на 2022 год, слова гендиректора — конец 2024 года;
               «ИВФ РТ» и «ФИОП» расшифрованы.
  src          страница реестра ЕГРЮЛ на нашем сайте (та же запись — в fixes/zzz2_g4ac1f541_…: review.py --write
               пишет долго, и параллельная запись соседней карточки ее стерла; здесь то же значение ставится
               в коротком окне «прочитал — записал»).
  профиль g1615cc25 (deals_promoted.json) — в описании фонда расшифрован «ИВФ РТ»: описание попадает в пост.

Без ключа — сухой прогон; запись — `--write`. Оба файла перечитываются прямо перед записью, старые значения
сверяются assert.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g4ac1f541'

VAL_OLD = ('Фонд «Лобачевский» вложит в «Стереотек» 40 млн ₽. Эта сумма входит в раунд А общим объемом 150 млн ₽; '
           'остальные участники раунда не названы.')
EXTRA_OLD = ('Из участников раунда А на 150 млн ₽ назван только фонд «Лобачевский». Проверить его долю по ЕГРЮЛ '
             'нельзя: состав участников «Стереотека» в реестре закрыт.')
STRUCT_OLD = ('Инвестиционное соглашение подписано 7 декабря 2026 года на форуме «ТехПред-2026» в Москве. '
              'О перечислении денег и о вхождении фонда в состав участников ООО «Стереотек» сведений нет.\n\n'
              'Сведения об участниках общества в ЕГРЮЛ сейчас скрыты. По последним открытым данным, у трех '
              'учредителей — Артема Авдеева, Алексея Дроботова и Андрея Швеца — было по 18,81%, доли были также '
              'у Гущина и Тулаева. Еще 31,1% принадлежало инвестиционному товариществу, управляющий товарищ '
              'которого — ООО «КФ Венчурс» (Kama Flow).')
STRUCT_NEW = ('Инвестиционное соглашение подписано 7 декабря 2026 года на форуме «ТехПред-2026» в Москве. '
              'Деньги фонда входят в раунд А общим объемом 150 млн ₽; остальные участники раунда не названы. '
              'О перечислении денег и о вхождении фонда в состав участников ООО «Стереотек» сведений нет.\n\n'
              'По ЕГРЮЛ сведения об участниках общества скрыты с 28 мая 2024 года. Последний открытый состав — '
              'на 28 декабря 2023 года: у Артема Романовича Авдеева, Алексея Владимировича Дроботова и Андрея '
              'Александровича Швеца было по 18,81%, у Ильи Александровича Гущина — 6,27%, у Анатолия Игоревича '
              'Тулаева — 6,2%. Еще 31,1% принадлежало инвестиционному товариществу, управляющий товарищ '
              'которого — ООО «КФ Венчурс».')
CTX_REPL = (
    ('Среди клиентов — «Северсталь», «Нефтемаш», TEXXCORE и Grass.',
     'В 2022 году среди клиентов компания называла «Северсталь», «Нефтемаш», TEXXCORE и Grass.'),
    ('В предыдущем раунде 100 млн ₽ в компанию вложил венчурный фонд НТИ под управлением Kama Flow. Гендиректор '
     'и сооснователь Артем Авдеев говорил, что компания планирует выйти на раунд А в 2025 году.',
     'В предыдущем раунде, в феврале 2022 года, 100 млн ₽ в компанию вложил венчурный фонд НТИ под управлением '
     'Kama Flow. Гендиректор и сооснователь Артем Авдеев в конце 2024 года говорил, что компания планирует выйти '
     'на раунд А в 2025 году.'),
    ('созданный ИВФ РТ совместно с ФИОП и технопарком «Идея»',
     'созданный Инвестиционно-венчурным фондом Республики Татарстан совместно с Фондом инфраструктурных и '
     'образовательных программ и технопарком «Идея»'),
    # accept_card: 8 слов подряд как в источнике — учредители переставлены
    ('созданный Инвестиционно-венчурным фондом Республики Татарстан совместно с Фондом инфраструктурных и '
     'образовательных программ и технопарком «Идея»',
     'который учредили Инвестиционно-венчурный фонд Республики Татарстан, технопарк «Идея» и Фонд '
     'инфраструктурных и образовательных программ'),
)
SRC = ['ЕГРЮЛ: история участников ООО «Стереотек»', 'https://projectcompass.ru/api/companies/g61871336/fns']
FUND = 'g1615cc25'
DESC_OLD = ('Университетский венчурный фонд: вкладывает в компании, которые основали вузы, их студенты и '
            'сотрудники. Создан ИВФ РТ вместе с Фондом инфраструктурных и образовательных программ и '
            'технопарком «Идея».')
DESC_NEW = DESC_OLD.replace('Создан ИВФ РТ вместе', 'Создан Инвестиционно-венчурным фондом Республики Татарстан вместе')


def fix_card(c):
    out = []
    if c['eco'].get('val') != '—':
        assert c['eco'].get('val') == VAL_OLD, c['eco'].get('val')
        c['eco']['val'] = '—'
        out.append('eco.val: снято')
    if c.get('extra') != '—':
        assert c.get('extra') == EXTRA_OLD, c.get('extra')
        c['extra'] = '—'
        out.append('extra: снято')
    if c['law'].get('struct') != STRUCT_NEW:
        assert c['law'].get('struct') == STRUCT_OLD, c['law'].get('struct')
        c['law']['struct'] = STRUCT_NEW
        out.append('law.struct: раунд А и владельцы по ЕГРЮЛ')
    ctx = c['eco']['context']
    for old, new in CTX_REPL:
        if new in ctx or (old not in ctx and CTX_REPL[-1][1] in ctx):
            continue
        assert ctx.count(old) == 1, old
        ctx = ctx.replace(old, new)
    if ctx != c['eco']['context']:
        assert 'ИВФ РТ' not in ctx and 'ФИОП' not in ctx
        c['eco']['context'] = ctx
        out.append('eco.context: годы и расшифровки')
    if SRC not in c['src']:
        assert all(s[1] != SRC[1] for s in c['src'])
        c['src'].append(SRC)
        out.append('src: ЕГРЮЛ')
    # записи таблицы FIXES на переписанные поля — отпечаток прежнего `new` в proofread_absorbed (docs/card_editing.md)
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review
    for field in ('eco.val', 'extra', 'law.struct', 'eco.context'):
        marks = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
        for f in review.FIXES:
            if f.get('id') == CID and f.get('field') == field and f.get('new') is not None \
                    and not review.already_applied(f, c, {}):
                fp = review.fix_fingerprint(f['new'])
                if fp not in marks:
                    marks.append(fp)
                    out.append('%s: отпечаток прежней записи FIXES в proofread_absorbed' % field)
    return out


def main():
    write = '--write' in sys.argv
    sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))
    import review                                    # долгий импорт — до чтения файлов
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    lines = fix_card({c['id']: c for c in data['cards']}[CID])
    if lines and write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    with open(DATA, encoding='utf-8') as f:
        base = json.load(f)
    prof = base['companies'][FUND]
    if prof['desc'] != DESC_NEW:
        assert prof['desc'] == DESC_OLD, prof['desc']
        prof['desc'] = DESC_NEW
        lines.append('профиль %s: desc — расшифрован ИВФ РТ' % FUND)
        if write:
            with open(DATA, 'w', encoding='utf-8') as f:
                json.dump(base, f, ensure_ascii=False, indent=1)
                f.write('\n')
    for line in lines:
        print(line)
    if not lines:
        print('нечего менять')
    else:
        print('записано' if write else 'Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
