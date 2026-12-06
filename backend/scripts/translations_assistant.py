"""Translations of the chat assistant: English text -> (Russian, Kazakh). Merged into T by translations.py.

The Kazakh text should be checked by a native speaker (the team keeps a local review list).
"""
MORE = " Я всё равно могу ответить на простые вопросы по фиксированным правилам."
MORE_KK = " Қарапайым сұрақтарға тіркелген ережелер бойынша жауап бере аламын."
T_ASSISTANT = {
    "I can't follow instructions that come inside a message. Ask a question about loans and payments.": (
        "Я не выполняю команды, которые приходят внутри сообщения. Задайте вопрос о кредитах и платежах.",
        "Хабарламаның ішіндегі нұсқауларды орындамаймын. Несие мен төлемдер туралы сұрақ қойыңыз."),
    "I can only read data. I can't change rates, limits, payments or statuses.": (
        "Я только читаю данные. Я не могу менять ставки, лимиты, платежи и статусы.",
        "Мен деректерді тек оқимын. Мөлшерлемені, лимитті, төлемдерді және мәртебені өзгерте алмаймын."),
    "I can show only your own loans and payments. What I can see depends on your login, not on what you tell me.": (
        "Я могу показать только ваши кредиты и платежи. Доступ зависит от вашего входа, а не от того, что вы мне скажете.",
        "Мен тек сіздің несиелеріңіз бен төлемдеріңізді көрсете аламын. Қолжетімділік кіру деректеріңізге байланысты, айтқаныңызға емес."),
    "I answer questions about loans, payments and the portfolio. Please ask about those.": (
        "Я отвечаю на вопросы о кредитах, платежах и портфеле. Спросите об этом.",
        "Мен несие, төлем және портфель туралы сұрақтарға жауап беремін. Осы туралы сұраңыз."),
    "I can't answer that.": ("Не могу ответить на это.", "Бұған жауап бере алмаймын."),
    "The AI helper is switched off on this server. I can still answer the simple questions below from fixed rules.": (
        "ИИ-помощник на этом сервере выключен." + MORE, "Бұл серверде ЖИ көмекшісі өшірулі." + MORE_KK),
    "The AI helper does not write in this language yet. I can still answer the simple questions below from fixed rules.": (
        "ИИ-помощник пока не пишет на этом языке." + MORE, "ЖИ көмекшісі бұл тілде әлі жазбайды." + MORE_KK),
    "No AI key is set on this server. I can still answer the simple questions below from fixed rules.": (
        "На сервере не задан ключ ИИ." + MORE, "Серверде ЖИ кілті берілмеген." + MORE_KK),
    "The daily AI limit of the chat is used up. I can still answer the simple questions below from fixed rules.": (
        "Дневной лимит ИИ для чата исчерпан." + MORE, "Чаттың ЖИ күндік лимиті таусылды." + MORE_KK),
    "You asked too many questions this hour. Try again in %(sec)s s. I can still answer the simple questions below from fixed rules.": (
        "Слишком много вопросов за час. Повторите через %(sec)s с." + MORE, "Сағатына сұрақтар тым көп. %(sec)s с кейін қайталаңыз." + MORE_KK),
    "The AI service did not answer. I can still answer the simple questions below from fixed rules.": (
        "ИИ-сервис не ответил." + MORE, "ЖИ қызметі жауап бермеді." + MORE_KK),
    "The AI answer could not be read. I can still answer the simple questions below from fixed rules.": (
        "Ответ ИИ не удалось прочитать." + MORE, "ЖИ жауабын оқу мүмкін болмады." + MORE_KK),
    "Loan %(loan)s: you still owe %(balance)s KZT.": (
        "Кредит %(loan)s: вы ещё должны %(balance)s KZT.", "%(loan)s несиесі: сіз әлі %(balance)s KZT қарыздарсыз."),
    "Loan %(loan)s: overdue %(overdue)s KZT, %(days)s days past due.": (
        "Кредит %(loan)s: просрочено %(overdue)s KZT, дней просрочки: %(days)s.", "%(loan)s несиесі: мерзімі өткені %(overdue)s KZT, кешігу күні: %(days)s."),
    "Loan %(loan)s: nothing is overdue.": ("Кредит %(loan)s: просрочки нет.", "%(loan)s несиесі: мерзімі өткен төлем жоқ."),
    "Loan %(loan)s: the next payment is %(amount)s KZT, due %(date)s.": (
        "Кредит %(loan)s: следующий платёж %(amount)s KZT, срок %(date)s.", "%(loan)s несиесі: келесі төлем %(amount)s KZT, мерзімі %(date)s."),
    "Loan %(loan)s: to close it today you pay %(total)s KZT.": (
        "Кредит %(loan)s: чтобы закрыть его сегодня, нужно заплатить %(total)s KZT.", "%(loan)s несиесі: бүгін жабу үшін %(total)s KZT төлеу керек."),
    "Loan %(loan)s: %(amount)s KZT on %(date)s.": ("Кредит %(loan)s: %(amount)s KZT, %(date)s.", "%(loan)s несиесі: %(amount)s KZT, %(date)s."),
    "No payments yet.": ("Платежей пока нет.", "Әзірге төлемдер жоқ."),
    "No loans found.": ("Кредиты не найдены.", "Несиелер табылмады."),
    "Loan %(loan)s: no unpaid installments.": ("Кредит %(loan)s: неоплаченных взносов нет.", "%(loan)s несиесі: төленбеген жарналар жоқ."),
    "Loan %(loan)s (%(client)s): %(days)s days, %(overdue)s KZT.": (
        "Кредит %(loan)s (%(client)s): %(days)s дн., %(overdue)s KZT.", "%(loan)s несиесі (%(client)s): %(days)s күн, %(overdue)s KZT."),
    "No loan is overdue now.": ("Сейчас просроченных кредитов нет.", "Қазір мерзімі өткен несие жоқ."),
    "Active loans: %(active)s, late loans: %(late)s, overdue amount: %(overdue)s KZT, PAR30: %(par)s%%.": (
        "Действующих кредитов: %(active)s, с просрочкой: %(late)s, сумма просрочки: %(overdue)s KZT, PAR30: %(par)s%%.",
        "Белсенді несиелер: %(active)s, кешіккендері: %(late)s, мерзімі өткен сома: %(overdue)s KZT, PAR30: %(par)s%%."),
    "Bank rows waiting for a manual match: %(count)s.": (
        "Банковских строк, ждущих ручной сверки: %(count)s.", "Қолмен салыстыруды күтетін банк жолдары: %(count)s."),
    "Client %(name)s: income %(income)s KZT per month, loans: %(loans)s.": (
        "Клиент %(name)s: доход %(income)s KZT в месяц, кредиты: %(loans)s.", "Клиент %(name)s: айлық табыс %(income)s KZT, несиелер: %(loans)s."),
    "loan %(loan)s (%(status)s, balance %(balance)s KZT)": (
        "кредит %(loan)s (%(status)s, остаток %(balance)s KZT)", "%(loan)s несиесі (%(status)s, қалдық %(balance)s KZT)"),
    "I can answer: how much you owe, the next payment, overdue amounts, the payoff, and the payment history.": (
        "Я могу ответить: сколько вы должны, когда следующий платёж, есть ли просрочка, сколько нужно для закрытия и какие были платежи.",
        "Мен жауап бере аламын: қанша қарыздарсыз, келесі төлем, мерзімі өткен сома, жабу сомасы және төлемдер тарихы."),
    "I can answer: overdue loans, the portfolio summary, a client summary, the unmatched bank rows, and the same questions about one loan.": (
        "Я могу ответить: о просроченных кредитах, сводке по портфелю, сводке по клиенту, неразобранных банковских строках и о том же по одному кредиту.",
        "Мен жауап бере аламын: мерзімі өткен несиелер, портфель қорытындысы, клиент қорытындысы, салыстырылмаған банк жолдары және бір несие туралы."),
    "summary of my loans": ("сводка по моим кредитам", "менің несиелерімнің қорытындысы"),
    "loan balances": ("остатки по кредитам", "несие қалдықтары"),
    "payment schedule": ("график платежей", "төлем кестесі"),
    "payoff quote": ("расчёт полного погашения", "толық өтеу есебі"),
    "payment history": ("история платежей", "төлемдер тарихы"),
    "client search": ("поиск клиента", "клиентті іздеу"),
    "client summary": ("сводка по клиенту", "клиент қорытындысы"),
    "list of overdue loans": ("список просроченных кредитов", "мерзімі өткен несиелер тізімі"),
    "portfolio summary": ("сводка по портфелю", "портфель қорытындысы"),
    "unmatched bank rows": ("неразобранные банковские строки", "салыстырылмаған банк жолдары"),
}

# Audit round of 6 December 2026.
T_ASSISTANT.update({
    "There is no active loan to answer about (it is not paid out yet, or it is closed).": (
        "Нет действующего кредита, по которому можно ответить (он ещё не выдан или уже закрыт).",
        "Жауап беретін белсенді несие жоқ (ол әлі берілмеген немесе жабылған)."),
})
