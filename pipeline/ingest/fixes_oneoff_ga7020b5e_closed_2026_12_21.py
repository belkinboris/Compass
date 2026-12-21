"""Разовый: «Т-Технологии»/«Точка» (ga7020b5e), закрытие 21 декабря 2026.

1. enrich.py обновил заголовок по новости о закрытии, и старая запись FIXES по
   title («собираются купить») перестала считаться примененной — review.py
   --milestone отказывал писать (docs/intake_run_known.md, шаг 3а/14).
   Отпечаток записи — в proofread_absorbed.
2. Заголовок от enrich.py дословно повторял заголовок Ведомостей и не по
   стандарту закрытой покупки — «X купил N% Y» (docs/card_title.md).
3. Проза говорила о закрытии в будущем времени («Закрыть сделку планируют до
   конца 2026 года», «оплатят») — переписана по сообщению Интерфакса о закрытии;
   этапу «Сделка завершена» дописано пояснение.

Без ключа — сухой прогон, запись по --write. Повторный запуск ничего не меняет.
"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'ga7020b5e'
BY = 'fixes_oneoff_ga7020b5e_closed_2026_12_21'
URL = 'https://www.interfax.ru/business/1137899'
Q_CLOSED = 'МКПАО "Т-Технологии" завершило консолидацию 100% АО "Точка", говорится в сообщении группы.'
Q_FIN = ('"Т-Технологии" разместили допэмиссию в объеме 169,6 млн акций (5,95% общего количества акций) '
         'по цене 320 рублей за бумагу в пользу МКООО "Каталитик Пипл" за 64% "Точки" (общая сумма допэмиссии '
         'по цене размещения - 54,3 млрд рублей). Группа также выкупила оставшийся пакет акций у других '
         'акционеров "Точки" за счет заемных средств (исходя из суммы сделки, эта часть финансирования '
         'составила 30,5 млрд рублей).')
T_ENRICH = '«Т-Технологии» завершили консолидацию 100% «Точки»'
T_NEW = '«Т-Технологии» купили 100% «Точки»'
STRUCT_OLD = 'Закрыть сделку планируют до конца 2026 года.'
STRUCT_NEW = ('Сделку закрыли 21 декабря 2026 года: «Т-Технологии» сообщили, что им принадлежит '
              '100% «Точки».')
FIN_OLD = ('Смешанная оплата. Пакет «Каталитик Пипл» (64%) «Т-Технологии» оплатят своими акциями из допэмиссии '
           'по закрытой подписке по 320 ₽ за акцию, остальным акционерам «Точки» заплатят деньгами. '
           'Часть денег группа займет.')
FIN_NEW = ('Смешанная оплата. За 64% «Точки» «Т-Технологии» отдали «Каталитик Пипл» 169,6 млн своих акций '
           'из допэмиссии по 320 ₽ за акцию — это 54,3 млрд ₽. Пакеты остальных акционеров «Точки» группа '
           'выкупила на заемные деньги; исходя из суммы сделки, это 30,5 млрд ₽.')
NOTE = ('«Т-Технологии» сообщили, что консолидировали 100% «Точки». За 64% группа расплатилась с '
        '«Каталитик Пипл» 169,6 млн акций допэмиссии по 320 ₽ (54,3 млрд ₽), остальные пакеты '
        'выкупила на заемные деньги.')


def edit(card):
    import fact_edit_guard, proofread
    n = 0
    if card['title'] == T_ENRICH:
        card['title'] = T_NEW; n += 1
        fact_edit_guard.log(card, 'title', T_NEW, Q_CLOSED, URL, BY)
    assert card['title'] == T_NEW, card['title']
    assert card['status'] == 'Закрыта', card['status']
    if STRUCT_OLD in card['law']['struct']:
        card['law']['struct'] = card['law']['struct'].replace(STRUCT_OLD, STRUCT_NEW); n += 1
        fact_edit_guard.log(card, 'law.struct', card['law']['struct'], Q_CLOSED, URL, BY)
    assert STRUCT_NEW in card['law']['struct']
    if card['eco']['fin'] == FIN_OLD:
        card['eco']['fin'] = FIN_NEW; n += 1
        fact_edit_guard.log(card, 'eco.fin', FIN_NEW, Q_FIN, URL, BY)
    assert card['eco']['fin'] == FIN_NEW, card['eco']['fin']
    ev = [e for e in card['events'] if e.get('kind') == 'closed']
    assert len(ev) == 1, ev
    if not ev[0].get('note'):
        ev[0]['note'] = NOTE; n += 1
    if isinstance(ev[0].get('snapshot'), dict) and ev[0]['snapshot'].get('title') == T_ENRICH:
        ev[0]['snapshot']['title'] = T_NEW; n += 1
    n += proofread.absorb_fixes(card, {'title', 'law.struct', 'eco.fin'})
    return n


def main():
    import mass_edit_guard
    new = json.load(open(DATA, encoding='utf-8'))   # перечитываем прямо перед записью
    old = copy.deepcopy(new)
    card = next(d for d in new['deals'] if d['id'] == CID)
    n = edit(card)
    print('%s: %s | %s | изменений: %d' % (CID, card['title'], card['status'], n))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv and n:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print('Записано.')
    else:
        print('Сухой прогон или нечего менять.')

if __name__ == '__main__':
    main()
