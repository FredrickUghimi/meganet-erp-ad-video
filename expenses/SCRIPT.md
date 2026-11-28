# Expenses tutorial: voiceover and scene plan

Record every expense, categorise it, and see where the money goes. 77.3 s, 1280x720, 30 fps. Voice: en-NG-AbeoNeural, 180 words.
Scene length = max(planned, narration + 0.4 s lead + 1 s). Narration fits every scene (table at the bottom).

| # | Start | Scene | Narration (one line per sentence) | Caption | Screen |
|---|-------|-------|-----------------------------------|---------|--------|
| 0 | 0:00 | Title | Expenses, in Mega-Net ERP Cloud. | Record it. Sort it. See it. | drawn |
| 1 | 0:05 | Problem | Rent, fuel, power, supplies: it all adds up, and money leaves the business every week. / Then nobody can say where it went. | Money leaves every week / Where did it go? | drawn |
| 2 | 0:14 | Record | To record an expense, open Expenses and choose New Expense. / Pick a category, type the amount and the date. / Then say where the money came from: cash, or a bank account. | Expenses, then New Expense / Category, amount, date / Paid from: cash or bank | real (Expenses list, New Expense form) |
| 3 | 0:27 | List and balance | It joins your list at once. / Cash in hand and each bank account keep their own balance, and the one you paid from goes down by the same amount. | It joins the list / The balance goes down | real (Expenses list, Banking before and after) |
| 4 | 0:37 | More, limits | Add more the same way. Need a category that is not there yet? Add it from the same form. / The app will not take an account below zero. / Once saved, an expense cannot be changed, so check it first. | Any category that fits / Not enough money? Refused / Check before you save | real (list with three more, the refusal message, the list) |
| 5 | 0:51 | Report | The Expense Report shows spending by category, biggest first, with a chart. / Each category has its share of the total, for any period you choose. | Spending by category / Share of the total | real (Expense Report) |
| 6 | 1:02 | Dashboard | The dashboard shows this month's expenses beside your income, and lists the latest ones. | On the dashboard too | real (Profit Summary, Recent Transactions) |
| 7 | 1:10 | Close | Know where the money goes. / Learn more at meganet software dot com dot N G. | Know where it goes / meganetsoftware.com.ng | drawn summary card |

Narration vs scene length (seconds, from voice_timings.json): 0: 2.42/5.00, 1: 7.93/9.33, 2: 10.41/13.00, 3: 7.52/10.00, 4: 12.19/14.00, 5: 8.19/11.00, 6: 4.65/8.00, 7: 4.38/7.00.

## Claims and where each comes from
| Claim in the video | Source |
|---|---|
| New Expense form: category, amount, date, paid from, optional description | web `src/pages/ExpensesPage.tsx` `NewExpenseForm`; backend `apps/expenses/serializers.py` `ExpenseWriteSerializer` |
| Say where the money came from: cash or a bank account | `BankAccountSelect` ("Paid from"); `apps/banking/services.py` `resolve_bank_account` (required when two or more accounts are active) |
| It joins the list at once | `ExpensesPage.tsx` reloads the list after save; capture_log `list_after` |
| The paid-from account's balance goes down by the amount | `ExpenseWriteSerializer.create` credits the account's own ledger account; capture_log `banking_before` 572.00 / 7,985.00 -> `banking_after` 477.00 / 7,655.00 (95.00 and 120.00 + 210.00 paid) |
| Add a category from the same form | `ExpensesPage.tsx` "New Category" button; `ExpenseCategoryViewSet` (create) |
| The app will not take an account below zero | `apps/banking/serializers.py` `ensure_funds_or_error`; the message on screen is the app's own; probe `insufficient_funds` |
| Once saved, an expense cannot be changed | `ExpenseViewSet` is create/list/retrieve only; probe `expense_patch` / `expense_put` / `expense_delete` all 405; no edit button on the page |
| Expense Report: by category, biggest first, chart, share of total, any period | `apps/reports/services.py` `expense_report` (sorted by amount, `percent_of_total`); web `ExpenseReportPage.tsx` (`BarChart`, `PeriodSelector`) |
| Dashboard shows this month's expenses beside income | `apps/dashboard/services.py` `profit_summary`; web `DashboardPage.tsx` Profit Summary subtitle "Income x · Expenses y"; probe `dashboard_profit_summary` (period Nov 1 to Nov 28) |
| Dashboard lists the latest expenses | `dashboard/services.py` `recent_transactions` (Sale, Purchase, Expense, Payment) |

Real screens: every web screen in scenes 2-6 is a screenshot of the real front end on the real backend (see capture.mjs). Drawn: title, problem, closing card, and the highlight boxes and pills laid over the screenshots.
