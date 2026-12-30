"""Разовый: СФН / пять центров «Место встречи» (gff8d6ce7), закрытие 22 декабря 2026.

Новость ПРАЙМ о закрытии написана от лица покупателя без слов старого
заголовка, enrich.py карточку не узнал, ворота завели вторую (gba836135,
снята drop_pending.py). Здесь этап вносится в карточку базы: прежний этап
(enrich.prior_stage_event), событие closed, статус, дата, заголовок в
прошедшем времени, итоговая оценка 7,9 млрд ₽ вместо «примерно 9,3 млрд с
НДС» из объявления, проза без будущего времени. Отпечатки старых записей
FIXES — в proofread_absorbed, иначе review.py --milestone откажет
(docs/intake_run_known.md, шаг 3а).

Без ключа — сухой прогон, запись по --write. Повторный запуск ничего не меняет.
"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'gff8d6ce7'
BY = 'fixes_oneoff_gff8d6ce7_closed_2026_12_22'
SRC = ['ПРАЙМ', 'https://1prime.ru/20261222/tts-876239282.html']
URL = SRC[1]
Q_CLOSED = ('Parus Asset Management и УК "Современные фонды недвижимости" (СФН) завершили передачу пяти районных '
            'центров сети "Место встречи" из портфеля ЗПИФ "Парус - Место встречи" в новый ЗПИФ УК "СФН" с '
            'одноименным названием "Место встречи".')
Q_SUM = ('Оценка переданных объектов составила 7,9 миллиарда рублей, стороны завершили все необходимые '
         'юридические и регистрационные процедуры')
Q_DATE = ('МОСКВА, 22 дек - ПРАЙМ. УК "Современные фонды недвижимости" приобрела у Parus Asset Management пять '
          'московских торговых центров "Место встречи", сообщила пресс-служба Parus Asset Management.')
Q_FUND = ('Паи нового фонда доступны широкому кругу лиц, включая неквалифицированных инвесторов. Сделка должна '
          'позволить снизить кредитную нагрузку на ЗПИФ "Парус - Место встречи", в котором остается 21 районный '
          'торговый центр, отмечается в сообщении.')
Q_MGMT = 'операционное управление всеми 26 центрами продолжит вести УК "Место встречи" (ADG Group).'

T_OLD = 'УК «Современные фонды недвижимости» собирается купить пять районных центров «Место встречи»'
T_NEW = 'УК «Современные фонды недвижимости» купила пять районных центров «Место встречи»'
SUM_OLD, SUM_NEW = '9,3 млрд ₽', '7,9 млрд ₽ (по оценке)'
VAL_OLD = ('Пять центров первого этапа продаются примерно за 9,3 млрд ₽ с НДС, эту сумму назвал основатель PARUS '
           'Asset Management Денис Степанов. По другим данным, объем сделки составляет почти 10 млрд ₽.')
VAL_NEW = ('При закрытии сделки пять центров оценили в 7,9 млрд ₽, эту цифру назвала пресс-служба Parus Asset '
           'Management. До закрытия основатель компании Денис Степанов говорил, что пять центров продаются '
           'примерно за 9,3 млрд ₽ с НДС, а по другим данным объем сделки составлял почти 10 млрд ₽.')
RAT_OLD, RAT_NEW = 'УК «Парус» продает часть центров, чтобы', 'УК «Парус» продала часть центров, чтобы'
CTX_OLD = ('По неофициальным данным, УК «Современные фонды недвижимости» собирается купить центры в новый ЗПИФ '
           'недвижимости «Место встречи» для неквалифицированных инвесторов. Банк России зарегистрировал правила '
           'фонда 9 ноября 2026 года, фонд сформирован 19 ноября. УК планирует начать продажу паев в декабре.')
CTX_V1 = ('Центры перешли в новый ЗПИФ недвижимости «Место встречи» под управлением УК «Современные фонды '
          'недвижимости»; его паи доступны и неквалифицированным инвесторам.')
CTX_V2 = ('Купленные центры теперь принадлежат новому ЗПИФ недвижимости «Место встречи», которым управляет '
          'УК «Современные фонды недвижимости». Купить паи этого фонда могут и неквалифицированные инвесторы.')
CTX_NEW = (CTX_V2 + ' Банк России зарегистрировал правила '
           'фонда 9 ноября 2026 года, фонд сформирован 19 ноября. В фонде-продавце после сделки остался '
           '21 районный центр.')
STR_OLD = ('Сделка разбита на этапы. На первом этапе продаются пять центров. На втором этапе УК «Парус» может '
           'продать еще столько объектов, сколько потребуется, чтобы довести долю долга до уровня, который фонд '
           'сочтет комфортным. После этого сделка будет завершена.')
STR_NEW = ('О закрытии пресс-служба Parus Asset Management сообщила 22 декабря 2026 года: передача пяти центров '
           'завершена, юридические и регистрационные процедуры пройдены.\n\nДо закрытия УК «Парус» говорила, что '
           'сделка разбита на этапы: после первых пяти центров фонд может продать еще столько объектов, сколько '
           'потребуется, чтобы довести долю долга до уровня, который сочтет комфортным.')
TERMS_OLD = ('Управление всеми объектами должно остаться за командой УК «Место встречи». Вырученные деньги фонд '
             'собирается направить на погашение части кредита.')
TERMS_NEW = ('Операционное управление всеми 26 центрами сети, включая пять проданных, осталось за УК «Место '
             'встречи» (ADG Group). Вырученные деньги фонд собирался направить на погашение части кредита.')
EXTRA_OLD = ('Сделка не подписана: в УК «Парус» говорят, что она на этапе подписания, УК «Современные фонды '
             'недвижимости» от комментариев отказалась. Раньше фонды')
EXTRA_NEW = 'Раньше фонды'
NOTE = ('Parus Asset Management сообщила, что передача пяти районных центров из фонда «Парус — Место встречи» '
        'в новый фонд «Место встречи» под управлением УК «Современные фонды недвижимости» завершена. '
        'Переданные центры оценили в 7,9 млрд ₽.')
ACC = (' 22.12.2026: закрытие по сообщению пресс-службы Parus (ПРАЙМ): статус «Закрыта», дата — день сообщения '
       '(день регистрации перехода не назван), сумма — оценка переданных объектов 7,9 млрд руб. вместо '
       '«примерно 9,3 млрд с НДС» из объявления; обе цифры в eco.val. Других сообщений о закрытии на момент '
       'записи не нашлось (веб-поиск, канал Parus в Telegram).')
ACC2 = (' АО «Старт» и ООО «СФО СБ ФКП» в статье ПРАЙМ — владельцы самой УК «Современные фонды недвижимости» '
        '(цепочка до фонда «Модерн»), в сделке не участвуют и сторонами не записаны.')


def swap(card, path, old, new, quote):
    import fact_edit_guard
    box, key = (card, path) if '.' not in path else (card[path.split('.')[0]], path.split('.')[1])
    if old in box[key]:
        box[key] = box[key].replace(old, new)
        fact_edit_guard.log(card, path, box[key], quote, URL, BY)
        return 1
    assert new in box[key], (path, box[key])
    return 0


def edit(card):
    import fact_edit_guard, proofread, enrich
    n = 0
    ev = {'kind': 'closed', 'date': '2026-12-22', 'title': 'Сделка завершена', 'note': NOTE,
          'source': SRC, 'sources': [SRC]}
    if not any(e.get('kind') == 'closed' for e in card.get('events') or []):
        assert card['status'] == 'Обсуждается' and card['date'] == '2026-11-29', (card['status'], card['date'])
        prior = enrich.prior_stage_event(card, ev)
        card.setdefault('events', [])
        if prior:
            card['events'].append(prior)
        card['events'].append(ev)
        card['status'] = 'Закрыта'
        fact_edit_guard.log(card, 'status', 'Закрыта', Q_CLOSED, URL, BY)
        card['date'] = '2026-12-22'
        fact_edit_guard.log(card, 'date', '2026-12-22', Q_DATE, URL, BY)
        n += 1
    assert card['status'] == 'Закрыта' and card['date'] == '2026-12-22'
    if card['title'] == T_OLD:
        card['title'] = T_NEW; n += 1
        fact_edit_guard.log(card, 'title', T_NEW, Q_CLOSED, URL, BY)
    assert card['title'] == T_NEW, card['title']
    if card['sum'] == SUM_OLD:
        card['sum'] = SUM_NEW; card['eco']['sum'] = SUM_NEW; n += 1
        fact_edit_guard.log(card, 'sum', SUM_NEW, Q_SUM, URL, BY)
        fact_edit_guard.log(card, 'eco.sum', SUM_NEW, Q_SUM, URL, BY)
    assert card['sum'] == SUM_NEW == card['eco']['sum'], card['sum']
    n += swap(card, 'eco.val', VAL_OLD, VAL_NEW, Q_SUM)
    n += swap(card, 'eco.rationale', RAT_OLD, RAT_NEW, Q_FUND)
    if CTX_V1 in card['eco']['context']:
        card['eco']['context'] = card['eco']['context'].replace(CTX_V1, CTX_V2); n += 1
    n += swap(card, 'eco.context', CTX_OLD, CTX_NEW, Q_FUND)
    n += swap(card, 'law.struct', STR_OLD, STR_NEW, Q_SUM)
    n += swap(card, 'law.terms', TERMS_OLD, TERMS_NEW, Q_MGMT)
    n += swap(card, 'extra', EXTRA_OLD, EXTRA_NEW, Q_CLOSED)
    if SRC not in card['src']:
        card['src'].append(SRC); n += 1
    notes = card['accepted_notes']
    if ACC not in notes['notes']:
        notes['notes'] += ACC; n += 1
    if ACC2 not in notes['notes']:
        notes['notes'] += ACC2; n += 1
    n += proofread.absorb_fixes(card, {'title', 'sum', 'eco.sum', 'eco.val', 'eco.rationale', 'eco.context',
                                       'law.struct', 'law.terms', 'extra', 'status', 'date'})
    return n


def main():
    import mass_edit_guard
    new = json.load(open(DATA, encoding='utf-8'))   # перечитываем прямо перед записью
    old = copy.deepcopy(new)
    card = next(d for d in new['deals'] if d['id'] == CID)
    n = edit(card)
    print('%s: %s | %s | %s | изменений: %d' % (CID, card['title'], card['status'], card['sum'], n))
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
