# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, 21:20), очередь pending.json.

g7cc7660e, находки второго чтения после добавления «Коммерсанта»:
- law.terms: залог долей «Соврудника» — не условие сделки; поле снова «—».
  В контекст залог тоже не пишется: фраза «Коммерсанта» не говорит, чьи доли
  заложены (самого «Соврудника» или купленные им), а реестр не запрашивали —
  повторное второе чтение фразу сняло;
- eco.context: «46 млн унций ресурсов золота» (в источниках нет «золотого
  эквивалента»), «получил» вместо «получал»;
- eco.fin_context: показатели «Мелтэк» за 2025 год по «Коммерсанту».

Почему не FIXES: дописать абзац к прозе таблица не дает (сверяет числа всего
поля с одной цитатой), proofread.py не добавляет новых имен и не чистит поле.
Цитаты проверяются по тексту статьи на диске. Без ключа — сухой прогон.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
URL = 'https://www.kommersant.ru/doc/9167350'
QUOTES = [
    'Доли «Соврудника» находятся в залоге у Газпромбанка (ГПБ).',
    'в 2025 году компания сократила отгрузки на 17%, до 2,5 млн тонн',
    'Выручка за 2025 год снизилась на 17%, до 12,3 млрд руб., чистый убыток превысил 15,7 млрд руб. '
    'Размер обязательств на конец 2025 года — 35,9 млрд руб. В эту сумму входит долг перед УК ЮГК и '
    'ПАО ЮГК в размере 24,1 млрд руб.',
    'Оцененные, выявленные и предполагаемые (MI&I) ресурсы — 46 млн унций',
]
OLD_TERMS = 'Доли самого «Соврудника» заложены Газпромбанку.'
PLEDGE = 'Доли «Соврудника» находятся в залоге у Газпромбанка.'
MELTEK = ('«Мелтэк» в 2025 году отгрузил 2,5 млн тонн угля, на 17% меньше, чем годом раньше. '
          'Выручка компании упала на 17%, до 12,3 млрд ₽, чистый убыток превысил 15,7 млрд ₽. '
          'На конец 2025 года обязательства «Мелтэк» составляли 35,9 млрд ₽, из них 24,1 млрд ₽ — '
          'долг перед «УК ЮГК» и ПАО «ЮГК».')


def source_text():
    for path in glob.glob(os.path.join(ROOT, 'data', 'inbox', 'raw', '*articles*.jsonl')):
        for line in open(path, encoding='utf-8'):
            if URL in line:
                rec = json.loads(line)
                return max((str(v) for v in rec.values()), key=len)
    return None


def main(write):
    text = source_text()
    if text is None:
        print('текста статьи на диске нет — цитаты не сверены (правка уже в базе или нужен fetch_article_texts.py)')
    else:
        flat = ' '.join(text.split())
        for q in QUOTES:
            assert q in flat, 'цитаты нет в источнике: ' + q
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = [d for d in data['cards'] if d['id'] == 'g7cc7660e']
    assert card, 'карточки g7cc7660e в очереди нет'
    c = card[0]
    if MELTEK in c['eco']['fin_context']:
        if c['eco']['context'].endswith('\n\n' + PLEDGE):
            c['eco']['context'] = c['eco']['context'][:-len('\n\n' + PLEDGE)]
            print('eco.context: фраза о залоге снята')
            if write:
                with open(PENDING, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=1)
                print('Записано.')
            return
        print('уже применено')
        return
    assert text is not None, 'без текста источника не пишем'
    assert c['law']['terms'] == OLD_TERMS, c['law']['terms']
    ctx = c['eco']['context']
    assert 'ресурсов в золотом эквиваленте' in ctx and 'холдинг получал доли' in ctx
    c['law']['terms'] = '—'
    c['eco']['context'] = (ctx.replace('ресурсов в золотом эквиваленте', 'ресурсов золота')
                           .replace('холдинг получал доли', 'холдинг получил доли'))
    c['eco']['fin_context'] = c['eco']['fin_context'] + '\n\n' + MELTEK
    print('law.terms -> —; eco.context: две формулировки и залог; eco.fin_context: показатели «Мелтэк»')
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
