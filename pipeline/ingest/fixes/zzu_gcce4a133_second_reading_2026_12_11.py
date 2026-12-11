# -*- coding: utf-8 -*-
"""Приток 11 декабря 2026: gcce4a133 (BNY) — правка второго чтения: «Дополнительно» очищено,
поле было целиком о другой сделке (Citibank и расписки «Лукойла»).
"""
FIXES = [{'id': 'gcce4a133',
  'field': 'extra',
  'old': 'У Citibank похожая история с расписками «Лукойла»: компания подтвердила объединению держателей '
         'EAHCISS, что почти все акции, лежавшие под расписками, ушли со счета депозитария и что нужные '
         'разрешения в России получены. EAHCISS делает вывод, что Citibank эти акции продал, и ждет выплаты '
         'держателям около 30% цены акций на Мосбирже.',
  'new': '—',
  'quote': 'для их последующей реализации на российском рынке могут потребоваться отдельные разрешения '
           'российских регуляторов, которые вправе установить ограничения на продажу бумаг … Lukoil also '
           'confirmed this transaction was allowed under the depositary receipts agreement for the Lukoil '
           'ADR program and that relevant permissions were obtained in Russia. This confirms that Citibank '
           'has liquidated the shares underlying Lukoil depositary receipts. || EAHCISS expects the cash '
           'distribution to amount to approximately 30% of the value of Lukoil shares on the MOEX (Moscow '
           'stock exchange).',
  'why': 'второе чтение: поле было целиком о чужой сделке (Citibank и расписки «Лукойла»)'}]
