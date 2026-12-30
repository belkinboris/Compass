"""Разовый: «Т-Технологии»/«Точка» (ga7020b5e) — перенос нового из дубля gf65ef2c6.

Ворота пропустили заметку «Коммерсанта» о закрытии сделки отдельной карточкой
(gf65ef2c6). Перед снятием дубля новое из нее переносится сюда вместе с
источником (routines/intake.md, шаг 10):
1. источник — «Коммерсантъ», doc/9204348;
2. сумма у «Коммерсанта» 84,9 млрд ₽, у ТАСС 84,8 млрд ₽ — оба со ссылкой на
   пресс-службу; поле sum не трогаем, расхождение — в eco.context
   (docs/card_money.md, «Когда источники расходятся»);
3. eco.fin: доля выпущенных акций и погашение остатка допэмиссии.

Без ключа — сухой прогон, запись по --write. Повторный запуск ничего не меняет.
"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'ga7020b5e'
BY = 'fixes_oneoff_ga7020b5e_kommersant_2026_12_21'
URL = 'https://www.kommersant.ru/doc/9204348'
SRC = ['Коммерсантъ', URL]
Q_SUM = 'Сумма сделки составила 84,9 млрд руб., сообщила пресс-служба группы.'
Q_FIN = ('169,6 млн акций «Т-Технологий» (5,95% общего количества бумаг) получил владелец 64% АО «Точка» — '
         '«Каталитик Пипл»')
Q_REDEEM = ('Все невостребованные при консолидации «Точки» дополнительные акции «Т-Технологий», предусмотренные '
            'ранее при утверждении максимального объема допэмиссии в 550 млн акций, будут погашены.')
CTX_ADD = ('\n\nСумму сделки при закрытии издания передали по-разному, оба со ссылкой на группу: '
           'ТАСС — 84,8 млрд ₽, «Коммерсантъ» — 84,9 млрд ₽.')
FIN_ADD = (' Акции, которые получил «Каталитик Пипл», — это 5,95% всех акций группы. Допэмиссию утверждали '
           'с запасом, до 550 млн акций; бумаги, которые для сделки не понадобились, «Т-Технологии» погасят.')


URL2 = 'https://frankmedia.ru/322489'
SRC2 = ['Frank Media', URL2]
Q_QUASI = ('так как «Т-технологиям» принадлежит 50,01% «Каталитик пипл», половина объема допэмиссии включена '
           'в квазиказначейский пакет группы. «Т-технологии» не собираются продавать квазиказначейский пакет '
           'акций в рынок или использовать другим способом, приводящим к увеличению эффективного размытия')
Q_MAY = ('В мае 2025 года «Т-технологии» установили контроль над компанией «Каталитик пипл», которая владела '
         'долей 64% в банке «Точка».')
FIN_ADD2 = (' Половина выпущенных акций осталась внутри группы: «Каталитик Пипл» на 50,01% принадлежит самим '
            '«Т-Технологиям». Продавать этот пакет на рынке группа не собирается.')
CTX_ADD2 = ('\n\nКонтроль над «Каталитик Пипл», владельцем 64% «Точки», «Т-Технологии» получили в мае 2025 года; '
            'тогда финансовый директор группы Илья Писемский говорил, что объединять «Точку» с группой в ближайшие '
            'годы не планируют.')
Q_CFO = ('Тогда финдиректор «Т-технологий» Илья Писемский заявлял , что группа не планирует консолидировать '
         '«Точку», и, по его словам, в ближайшие годы вопрос слияния не будет рассматриваться.')


def edit2(card):
    """Сырье d43508605 (Frank Media): дополнение к этой же карточке."""
    import fact_edit_guard
    n = 0
    if SRC2 not in card['src']:
        assert not any(u == URL2 for _, u in card['src'])
        card['src'].append(list(SRC2)); n += 1
    if FIN_ADD2 not in card['eco']['fin']:
        assert card['eco']['fin'].endswith(FIN_ADD), card['eco']['fin']
        card['eco']['fin'] += FIN_ADD2; n += 1
        fact_edit_guard.log(card, 'eco.fin', card['eco']['fin'], Q_QUASI, URL2, BY)
    if CTX_ADD2 not in card['eco']['context']:
        assert 'Писемск' not in card['eco']['context']
        card['eco']['context'] += CTX_ADD2; n += 1
        fact_edit_guard.log(card, 'eco.context', card['eco']['context'], Q_MAY + ' ' + Q_CFO, URL2, BY)
    return n


def edit(card):
    import fact_edit_guard, proofread
    n = 0
    assert card['status'] == 'Закрыта', card['status']
    assert card['sum'] == '84,8 млрд ₽', card['sum']
    if SRC not in card['src']:
        assert not any(u == URL for _, u in card['src'])
        card['src'].append(list(SRC)); n += 1
    if CTX_ADD not in card['eco']['context']:
        assert '84,9' not in card['eco']['context']
        card['eco']['context'] += CTX_ADD; n += 1
        fact_edit_guard.log(card, 'eco.context', card['eco']['context'], Q_SUM, URL, BY)
    if FIN_ADD not in card['eco']['fin']:
        assert card['eco']['fin'].endswith('это 30,5 млрд ₽.'), card['eco']['fin']
        card['eco']['fin'] += FIN_ADD; n += 1
        fact_edit_guard.log(card, 'eco.fin', card['eco']['fin'], Q_FIN + ' … ' + Q_REDEEM, URL, BY)
    # старые записи FIXES по дописанным полям — отпечатком, иначе review.py отказывает писать
    n += proofread.absorb_fixes(card, {'eco.context', 'eco.fin'})
    return n


def main():
    import mass_edit_guard
    new = json.load(open(DATA, encoding='utf-8'))   # перечитываем прямо перед записью
    old = copy.deepcopy(new)
    card = next(d for d in new['deals'] if d['id'] == CID)
    n = edit(card) + edit2(card)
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
