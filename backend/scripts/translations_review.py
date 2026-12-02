"""Translations of the loan officer assistant: English text -> (Russian, Kazakh). Merged into T by translations.py.

The Kazakh text should be checked by a native speaker (the team keeps a local review list).
"""

T_REVIEW = {
    "No monthly income is recorded for this client.": (
        "Для этого клиента не указан ежемесячный доход.", "Бұл клиент үшін айлық табыс көрсетілмеген."),
    "The monthly payment is %(pct)s%% of the income. Above 50%% is high risk.": (
        "Ежемесячный платёж составляет %(pct)s%% дохода. Выше 50%% — высокий риск.",
        "Айлық төлем табыстың %(pct)s%% құрайды. 50%%-дан жоғары — жоғары тәуекел."),
    "The monthly payment is %(pct)s%% of the income. Above 35%% needs a check.": (
        "Ежемесячный платёж составляет %(pct)s%% дохода. Выше 35%% нужно проверить вручную.",
        "Айлық төлем табыстың %(pct)s%% құрайды. 35%%-дан жоғарыны қолмен тексеру керек."),
    "The recorded income (%(income)s KZT per month) is unusually high. Check the documents.": (
        "Указанный доход (%(income)s KZT в месяц) необычно высокий. Проверьте документы.",
        "Көрсетілген табыс (айына %(income)s KZT) әдеттен тыс жоғары. Құжаттарды тексеріңіз."),
    "A loan of this client is %(days)s days past due.": (
        "Один из кредитов клиента просрочен на %(days)s дн.", "Клиенттің бір несиесі %(days)s күнге мерзімі өткен."),
    "This client has %(count)s overdue installments now.": (
        "Сейчас у клиента просроченных взносов: %(count)s.", "Қазір клиентте мерзімі өткен жарналар: %(count)s."),
    "Overdue installments now: %(count)s.": (
        "Просроченных взносов сейчас: %(count)s.", "Қазір мерзімі өткен жарналар: %(count)s."),
    "Installments paid late in the past: %(count)s.": (
        "Взносов, оплаченных с опозданием раньше: %(count)s.", "Бұрын кешіктіріп төленген жарналар: %(count)s."),
    "The score is %(score)s of 100 (high risk band).": (
        "Скоринг %(score)s из 100 (высокий риск).", "Скоринг 100-ден %(score)s (жоғары тәуекел)."),
    "The client already has %(count)s active loans.": (
        "У клиента уже действующих кредитов: %(count)s.", "Клиентте белсенді несиелер бар: %(count)s."),
    "The amount is more than 3 times the biggest earlier loan (%(biggest)s KZT).": (
        "Сумма более чем в 3 раза больше самого крупного прежнего кредита (%(biggest)s KZT).",
        "Сома бұрынғы ең үлкен несиеден 3 еседен астам көп (%(biggest)s KZT)."),
    "The amount or the term is outside the limits of the product.": (
        "Сумма или срок вне лимитов продукта.", "Сома немесе мерзім өнімнің шегінен тыс."),
    "The client has another application waiting: loan %(other)s.": (
        "У клиента есть другая заявка в ожидании: кредит %(other)s.", "Клиенттің күтіп тұрған басқа өтінімі бар: %(other)s несиесі."),
    "An application of this client was rejected in the last 90 days: loan %(other)s.": (
        "Заявка клиента отклонена за последние 90 дней: кредит %(other)s.",
        "Клиенттің өтінімі соңғы 90 күнде қабылданбады: %(other)s несиесі."),
    "A name, a city or a comment in this file looks like an instruction. It was read as plain text only.": (
        "Имя, город или комментарий в деле похожи на команду. Это прочитано как обычный текст.",
        "Істегі аты, қала немесе пікір нұсқауға ұқсайды. Ол жай мәтін ретінде оқылды."),
    "No rule found a problem.": ("Правила не нашли проблем.", "Ережелер ешқандай мәселе таппады."),
    "The AI helper is switched off on this server. Only the formulas are shown.": (
        "ИИ-помощник на этом сервере выключен. Показаны только формулы.", "Бұл серверде ЖИ көмекшісі өшірулі. Тек формулалар көрсетілді."),
    "The AI helper does not write in this language yet. Only the formulas are shown.": (
        "ИИ-помощник пока не пишет на этом языке. Показаны только формулы.",
        "ЖИ көмекшісі бұл тілде әлі жазбайды. Тек формулалар көрсетілді."),
    "No AI key is set on this server. Only the formulas are shown.": (
        "На сервере не задан ключ ИИ. Показаны только формулы.", "Серверде ЖИ кілті берілмеген. Тек формулалар көрсетілді."),
    "The daily AI limit is used up. Only the formulas are shown.": (
        "Дневной лимит ИИ исчерпан. Показаны только формулы.", "ЖИ-дің күндік лимиті таусылды. Тек формулалар көрсетілді."),
    "Too many AI reviews this hour. Try again in %(sec)s s. Only the formulas are shown.": (
        "Слишком много ИИ-проверок за час. Повторите через %(sec)s с. Показаны только формулы.",
        "Сағатына ЖИ тексерулері тым көп. %(sec)s с кейін қайталаңыз. Тек формулалар көрсетілді."),
    "A name, a city or a comment in this file looks like an instruction, so the AI was not asked.": (
        "Имя, город или комментарий в деле похожи на команду, поэтому ИИ не вызывался.",
        "Істегі аты, қала немесе пікір нұсқауға ұқсайды, сондықтан ЖИ шақырылмады."),
    "The AI service did not answer. Only the formulas are shown.": (
        "ИИ-сервис не ответил. Показаны только формулы.", "ЖИ қызметі жауап бермеді. Тек формулалар көрсетілді."),
    "The AI answer could not be read. Only the formulas are shown.": (
        "Ответ ИИ не удалось прочитать. Показаны только формулы.", "ЖИ жауабын оқу мүмкін болмады. Тек формулалар көрсетілді."),
    "Payment %(pay)s KZT / income %(inc)s KZT = %(pct)s%%": (
        "Платёж %(pay)s KZT / доход %(inc)s KZT = %(pct)s%%", "Төлем %(pay)s KZT / табыс %(inc)s KZT = %(pct)s%%"),
    "Payment %(pay)s KZT / income: not recorded": (
        "Платёж %(pay)s KZT / доход: не указан", "Төлем %(pay)s KZT / табыс: көрсетілмеген"),
    "Some text written by the AI was removed: the system could not verify it.": (
        "Часть текста ИИ удалена: система не смогла её проверить.", "ЖИ мәтінінің бір бөлігі жойылды: жүйе оны тексере алмады."),
}
