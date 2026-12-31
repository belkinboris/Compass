# -*- coding: utf-8 -*-
"""Разовая правка, 31 декабря 2026 (приток, приемка gee5db8cb).

Профиль g7b8acf13 «Холдинг ЮМГ» (МКПАО «ЮМГ», головная компания ЕМС) с 24 августа 2026
нес в реестре ИНН 7709461815 — это московское ООО «ЮМГ» (100% у физлица, консалтинг),
тезка по сокращению. Настоящее юрлицо — МКПАО «Юнайтед Медикал Груп», ИНН 3900020125,
ОГРН 1233900014985, Калининград (лента раскрытия эмитента disclosure.1prime.ru отдается
по этому ИНН; он же единственный акционер АО «ЕМС-ХолдКо» по ЕГРЮЛ).

Без ключа — сухой прогон, запись — --write.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fns_registry                      # noqa: E402
import fns_notes_to_registry as notes    # noqa: E402

NEW = {"company_id": "g7b8acf13", "decision": "confirmed", "inn": "3900020125",
       "reason": "МКПАО «Юнайтед Медикал Груп» (МКПАО «ЮМГ»), Калининград, ОГРН 1233900014985 — "
                 "головная компания Европейского медицинского центра: по этому ИНН лента раскрытия "
                 "ПРАЙМ отдает сообщения эмитента, он же единственный акционер АО «ЕМС-ХолдКо» по "
                 "ЕГРЮЛ (API-ФНС). Прежний ИНН 7709461815 (с 24.08.2026) — московское ООО «ЮМГ», "
                 "тезка по сокращению, снят 31.12.2026 при приемке gee5db8cb.",
       "date": "2026-12-31"}


def main(write):
    cur = fns_registry.by_company_id()['g7b8acf13']
    if cur['inn'] == NEW['inn']:
        print('g7b8acf13: уже актуально')
        return
    assert cur['inn'] == '7709461815', cur
    assert fns_registry.inn_is_valid(NEW['inn'])
    print('g7b8acf13 ИНН: 7709461815 -> 3900020125')
    if write:
        assert notes.edit_registry_entry('g7b8acf13', NEW)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
