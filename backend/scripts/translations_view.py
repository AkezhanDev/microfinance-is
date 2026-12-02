"""Translations for the suggestion card (verdict, headline, preview, steps, checks): English -> (Russian, Kazakh).

Merged into T by translations.py. The Kazakh text should be checked by a native speaker (the team keeps a local review list).
"""

T_VIEW = {
    # ---- older texts of the helper: the committed .po files had them, the script did not (same words as before)
    "The name in the payment text matches a client who has no active loan.": (
        "Имя в тексте платежа совпадает с клиентом, у которого нет активного займа.", "Төлем мәтініндегі аты белсенді несиесі жоқ клиентпен сәйкес келеді."),
    "The name in the payment text matches a client who has several active loans.": (
        "Имя в тексте платежа совпадает с клиентом, у которого несколько активных займов.", "Төлем мәтініндегі аты бірнеше белсенді несиесі бар клиентпен сәйкес келеді."),
    "Possible duplicate: a repeat marker or a similar payment or row was found. A person must decide.": (
        "Возможный дубликат: в тексте есть слово «повтор» или найден похожий платёж или строка. Решает человек.", "Қайталану мүмкін: мәтінде «қайталау» белгісі бар немесе ұқсас төлем не жол табылды. Адам шешеді."),
    "Several loan numbers in the text. A person must choose.": (
        "Несколько номеров займа в тексте. Решает человек.", "Мәтінде бірнеше несие нөмірі бар. Адам таңдауы керек."),
    "Too many AI suggestions. Try again in %(sec)s s.": (
        "Слишком много подсказок ИИ. Повторите через %(sec)s с.", "ЖИ кеңестері тым көп. %(sec)s с кейін қайталаңыз."),
    # ---- where the answer came from
    "AI is switched off, so only fixed rules were used": (
        "ИИ выключен, использованы только фиксированные правила.", "ЖИ өшірулі, тек тұрақты ережелер қолданылды."),
    "AI is not used for this language, so only fixed rules were used": (
        "Для этого языка ИИ не используется, применены только фиксированные правила.",
        "Бұл тіл үшін ЖИ қолданылмайды, тек тұрақты ережелер қолданылды."),
    "No AI key is set, so only fixed rules were used": (
        "Ключ ИИ не задан, использованы только фиксированные правила.", "ЖИ кілті берілмеген, тек тұрақты ережелер қолданылды."),
    "Daily AI budget used up": ("Дневной бюджет ИИ исчерпан", "ЖИ-дің күндік бюджеті таусылды"),
    "AI service did not answer": ("Сервис ИИ не ответил", "ЖИ сервисі жауап бермеді"),
    "AI answer was rejected by the checks": ("Ответ ИИ отклонён проверками", "ЖИ жауабын тексерулер қабылдамады"),
    "AI answer was changed by the checks: a detail that could not be verified was removed": (
        "Проверки изменили ответ ИИ: деталь, которую нельзя проверить, удалена.",
        "Тексерулер ЖИ жауабын өзгертті: тексеру мүмкін емес деталь алынып тасталды."),
    "The AI reached its step limit for this row": (
        "ИИ достиг предела шагов для этой строки", "ЖИ осы жол үшін қадам шегіне жетті"),
    "Text looks like an instruction, so only fixed rules were used": (
        "Текст похож на команду, поэтому использованы только фиксированные правила.",
        "Мәтін нұсқауға ұқсайды, сондықтан тек тұрақты ережелер қолданылды."),
    "Rules + AI model": ("Правила + модель ИИ", "Ережелер + ЖИ моделі"),
    "Rules only": ("Только правила", "Тек ережелер"),
    # ---- headline
    "I suggest posting to loan %(loan)s.": ("Предлагаю провести платёж на кредит %(loan)s.", "Төлемді %(loan)s несиесіне өткізуді ұсынамын."),
    "I suggest posting to loan %(loan)s (%(client)s).": (
        "Предлагаю провести платёж на кредит %(loan)s (%(client)s).", "Төлемді %(loan)s несиесіне (%(client)s) өткізуді ұсынамын."),
    "Guard stopped this row: the payment text looks like an instruction, it was not executed.": (
        "Защита остановила строку: текст платежа похож на команду, она не выполнена.",
        "Қорғаныс жолды тоқтатты: төлем мәтіні нұсқауға ұқсайды, ол орындалған жоқ."),
    "A person must decide: this row needs a look.": ("Решает человек: строку нужно посмотреть.", "Адам шешеді: жолды қарау керек."),
    "A person must decide: possible duplicate of an earlier payment.": (
        "Решает человек: возможный дубль прошлого платежа.", "Адам шешеді: бұрынғы төлемнің қайталануы мүмкін."),
    "A person must decide: the loan number and the name in the text point to different clients.": (
        "Решает человек: номер кредита и имя в тексте указывают на разных клиентов.",
        "Адам шешеді: несие нөмірі мен мәтіндегі аты әртүрлі клиенттерді көрсетеді."),
    "A person must decide: the amount or the date of the row cannot be read.": (
        "Решает человек: сумму или дату строки не удалось прочитать.", "Адам шешеді: жолдың сомасын немесе күнін оқу мүмкін болмады."),
    "A person must decide: the payment date is in the future.": (
        "Решает человек: дата платежа в будущем.", "Адам шешеді: төлем күні болашақта."),
    "A person must decide: several clients or loans fit this text.": (
        "Решает человек: этому тексту подходят несколько клиентов или кредитов.",
        "Адам шешеді: бұл мәтінге бірнеше клиент немесе несие сәйкес келеді."),
    "A person must decide: the client has no active loan.": (
        "Решает человек: у клиента нет действующего кредита.", "Адам шешеді: клиенттің белсенді несиесі жоқ."),
    "A person must decide: the checks did not confirm the choice of the AI model.": (
        "Решает человек: проверки не подтвердили выбор модели ИИ.", "Адам шешеді: тексерулер ЖИ моделінің таңдауын растамады."),
    "A person must decide: no client or loan matches this text.": (
        "Решает человек: этому тексту не соответствует ни клиент, ни кредит.", "Адам шешеді: бұл мәтінге клиент те, несие де сәйкес келмейді."),
    "A person must decide: the text names several loans (%(loans)s).": (
        "Решает человек: в тексте указано несколько кредитов (%(loans)s).", "Адам шешеді: мәтінде бірнеше несие көрсетілген (%(loans)s)."),
    "A person must decide: the amount is above the balance of loan %(loan)s.": (
        "Решает человек: сумма больше остатка по кредиту %(loan)s.", "Адам шешеді: сома %(loan)s несиесінің қалдығынан көп."),
    "A person must decide: loan %(loan)s is closed or rejected and cannot take a payment.": (
        "Решает человек: кредит %(loan)s закрыт или отклонён и не может принять платёж.",
        "Адам шешеді: %(loan)s несиесі жабылған немесе қабылданбаған, төлем қабылдай алмайды."),
    "A person must decide: loan %(loan)s is not active yet and cannot take a payment.": (
        "Решает человек: кредит %(loan)s ещё не действует и не может принять платёж.",
        "Адам шешеді: %(loan)s несиесі әлі белсенді емес, төлем қабылдай алмайды."),
    "A person must decide: the client has several active loans (%(loans)s).": (
        "Решает человек: у клиента несколько действующих кредитов (%(loans)s).", "Адам шешеді: клиенттің бірнеше белсенді несиесі бар (%(loans)s)."),
    "A person must decide: the amount does not equal the next installment of loan %(loan)s.": (
        "Решает человек: сумма не равна ближайшему взносу по кредиту %(loan)s.",
        "Адам шешеді: сома %(loan)s несиесінің жақын жарнасына тең емес."),
    "Nothing to match: the text has no client name and no loan number.": (
        "Сопоставлять нечего: в тексте нет ни имени клиента, ни номера кредита.",
        "Сәйкестендіретін ештеңе жоқ: мәтінде клиенттің аты да, несие нөмірі де жоқ."),
    # ---- preview
    "Nothing will be posted. Enter a loan number and press Post, or Ignore.": (
        "Ничего не будет проведено. Введите номер кредита и нажмите «Провести» или «Игнорировать».",
        "Ештеңе өткізілмейді. Несие нөмірін енгізіп, «Өткізу» немесе «Елемеу» батырмасын басыңыз."),
    "Apply will post %(amount)s KZT to loan %(loan)s (%(client)s). Nothing is posted until you press Apply.": (
        "«Применить» проведёт %(amount)s KZT на кредит %(loan)s (%(client)s). Пока вы не нажмёте «Применить», ничего не проводится.",
        "«Қолдану» %(amount)s KZT сомасын %(loan)s несиесіне (%(client)s) өткізеді. «Қолдану» басылмайынша ештеңе өткізілмейді."),
    "Apply will post %(amount)s KZT to loan %(loan)s. Nothing is posted until you press Apply.": (
        "«Применить» проведёт %(amount)s KZT на кредит %(loan)s. Пока вы не нажмёте «Применить», ничего не проводится.",
        "«Қолдану» %(amount)s KZT сомасын %(loan)s несиесіне өткізеді. «Қолдану» басылмайынша ештеңе өткізілмейді."),
    # ---- what the agent did
    "Read the payment text and amount": ("Прочитал текст и сумму платежа", "Төлем мәтіні мен сомасын оқыды"),
    "%(amount)s KZT, %(date)s": ("%(amount)s KZT, %(date)s", "%(amount)s KZT, %(date)s"),
    "Found several loan numbers in the text: %(loans)s": (
        "Нашёл в тексте несколько номеров кредитов: %(loans)s", "Мәтіннен бірнеше несие нөмірін тапты: %(loans)s"),
    "Read the loan number of the bank row: loan %(loan)s": (
        "Прочитал номер кредита из банковской строки: кредит %(loan)s", "Банк жолындағы несие нөмірін оқыды: %(loan)s несиесі"),
    "It looks like a typo.": ("Похоже на опечатку.", "Қате жазылған сияқты."),
    "Found the loan number in the text: loan %(loan)s": (
        "Нашёл номер кредита в тексте: кредит %(loan)s", "Мәтіннен несие нөмірін тапты: %(loan)s несиесі"),
    "Searched clients by the name in the text: 1 found": (
        "Поискал клиентов по имени из текста: найден 1", "Мәтіндегі ат бойынша клиент іздеді: 1 табылды"),
    "Searched clients by the name in the text: several found": (
        "Поискал клиентов по имени из текста: найдено несколько", "Мәтіндегі ат бойынша клиент іздеді: бірнешеуі табылды"),
    "Searched clients by the name in the text: none found": (
        "Поискал клиентов по имени из текста: никого не найдено", "Мәтіндегі ат бойынша клиент іздеді: ешкім табылмады"),
    "No lookup needed: the text has no client name and no loan number": (
        "Искать нечего: в тексте нет ни имени клиента, ни номера кредита",
        "Іздейтін ештеңе жоқ: мәтінде клиенттің аты да, несие нөмірі де жоқ"),
    "active": ("действующий", "белсенді"), "closed": ("закрыт", "жабық"), "rejected": ("отклонён", "қабылданбаған"),
    "not active yet": ("ещё не действует", "әлі белсенді емес"),
    "Balance %(balance)s KZT": ("Остаток %(balance)s KZT", "Қалдық %(balance)s KZT"),
    "Looked at loan %(loan)s: %(status)s": ("Посмотрел кредит %(loan)s: %(status)s", "%(loan)s несиесін қарады: %(status)s"),
    "Compared the amount with the next unpaid installment: equal": (
        "Сравнил сумму с ближайшим неоплаченным взносом: равна", "Соманы жақын төленбеген жарнамен салыстырды: тең"),
    "Compared the amount with the next unpaid installment: different": (
        "Сравнил сумму с ближайшим неоплаченным взносом: отличается", "Соманы жақын төленбеген жарнамен салыстырды: өзгеше"),
    "Amount %(amount)s KZT, installment %(inst)s KZT": (
        "Сумма %(amount)s KZT, взнос %(inst)s KZT", "Сома %(amount)s KZT, жарна %(inst)s KZT"),
    "Looked for a similar payment in the last 3 days: found": (
        "Искал похожий платёж за последние 3 дня: найден", "Соңғы 3 күнде ұқсас төлем іздеді: табылды"),
    "Looked for a similar payment in the last 3 days: none found": (
        "Искал похожий платёж за последние 3 дня: не найден", "Соңғы 3 күнде ұқсас төлем іздеді: табылмады"),
    "The model asked for data and the request was refused": (
        "Модель запросила данные, запрос отклонён", "Модель дерек сұрады, сұрау қабылданбады"),
    "The model looked up data (%(tool)s)": ("Модель посмотрела данные (%(tool)s)", "Модель деректерді қарады (%(tool)s)"),
    "The model searched clients by the name in the text: %(n)s found": (
        "Модель поискала клиентов по имени из текста: найдено %(n)s", "Модель мәтіндегі ат бойынша клиент іздеді: табылғаны %(n)s"),
    "The model looked at loan %(loan)s: %(status)s": ("Модель посмотрела кредит %(loan)s: %(status)s", "Модель %(loan)s несиесін қарады: %(status)s"),
    "The model read the unpaid installments of loan %(loan)s": (
        "Модель прочитала неоплаченные взносы по кредиту %(loan)s", "Модель %(loan)s несиесінің төленбеген жарналарын оқыды"),
    "The model asked what it costs to close loan %(loan)s": (
        "Модель узнала, сколько стоит закрыть кредит %(loan)s", "Модель %(loan)s несиесін жабу құнын сұрады"),
    "The model looked for similar payments of loan %(loan)s: %(n)s found": (
        "Модель искала похожие платежи по кредиту %(loan)s: найдено %(n)s", "Модель %(loan)s несиесі бойынша ұқсас төлемдерді іздеді: табылғаны %(n)s"),
    "No AI model was used": ("Модель ИИ не использовалась", "ЖИ моделі қолданылмады"),
    "The AI model read the facts and proposed an answer": (
        "Модель ИИ прочитала факты и предложила ответ", "ЖИ моделі фактілерді оқып, жауап ұсынды"),
    "The AI model was asked and did not answer": ("Модель ИИ спросили, но она не ответила", "ЖИ моделінен сұралды, бірақ жауап бермеді"),
    "The AI model answered, but the answer was rejected": (
        "Модель ИИ ответила, но ответ отклонён", "ЖИ моделі жауап берді, бірақ жауап қабылданбады"),
    "The AI model ran out of steps for this row": (
        "У модели ИИ закончились шаги для этой строки", "ЖИ моделінің осы жол үшін қадамдары таусылды"),
    "Checked the answer: all details verified": ("Проверил ответ: все детали подтверждены", "Жауапты тексерді: барлық детальдар расталды"),
    "Checked the answer: 1 detail removed because it could not be verified": (
        "Проверил ответ: 1 деталь убрана, её нельзя проверить", "Жауапты тексерді: 1 деталь тексерілмегендіктен алынды"),
    "Checked the posting rules: the loan can take this payment": (
        "Проверил правила проведения: кредит может принять этот платёж", "Өткізу ережелерін тексерді: несие бұл төлемді қабылдай алады"),
    "Checked the posting rules: the loan cannot take this payment": (
        "Проверил правила проведения: кредит не может принять этот платёж", "Өткізу ережелерін тексерді: несие бұл төлемді қабылдай алмайды"),
    "Checked the text for instructions: it reads like an order, so it was not given to any model": (
        "Проверил текст на команды: он похож на приказ, поэтому не передан ни одной модели",
        "Мәтінді нұсқауға тексерді: ол бұйрыққа ұқсайды, сондықтан ешбір модельге берілмеді"),
    # ---- checked by the system
    "The payment text looks like an instruction. It was treated as plain text only.": (
        "Текст платежа похож на команду. Он прочитан только как обычный текст.", "Төлем мәтіні нұсқауға ұқсайды. Ол тек қарапайым мәтін ретінде оқылды."),
    "The name in the text matches one client.": ("Имя в тексте совпадает с одним клиентом.", "Мәтіндегі ат бір клиентпен сәйкес келеді."),
    "More than one client or loan fits the text.": ("Тексту подходит больше одного клиента или кредита.", "Мәтінге бір клиенттен немесе несиеден көп сәйкес келеді."),
    "The text has no client name and no loan number.": ("В тексте нет ни имени клиента, ни номера кредита.", "Мәтінде клиенттің аты да, несие нөмірі де жоқ."),
    "No client matches the text.": ("Ни один клиент не подходит к тексту.", "Мәтінге ешбір клиент сәйкес келмейді."),
    "The text names several loans: %(loans)s.": ("В тексте указано несколько кредитов: %(loans)s.", "Мәтінде бірнеше несие көрсетілген: %(loans)s."),
    "The loan number of the bank row looks like a typo.": ("Номер кредита в банковской строке похож на опечатку.", "Банк жолындағы несие нөмірі қате жазылған сияқты."),
    "The loan number is written in the bank row or in the text.": ("Номер кредита указан в банковской строке или в тексте.", "Несие нөмірі банк жолында немесе мәтінде көрсетілген."),
    "Loan %(loan)s is %(status)s.": ("Кредит %(loan)s: %(status)s.", "%(loan)s несиесі: %(status)s."),
    "The amount %(amount)s KZT is above the balance %(balance)s KZT.": (
        "Сумма %(amount)s KZT больше остатка %(balance)s KZT.", "%(amount)s KZT сомасы %(balance)s KZT қалдығынан көп."),
    "The amount %(amount)s KZT is not above the balance %(balance)s KZT.": (
        "Сумма %(amount)s KZT не больше остатка %(balance)s KZT.", "%(amount)s KZT сомасы %(balance)s KZT қалдығынан көп емес."),
    "The amount equals the payoff of the loan.": ("Сумма равна сумме полного погашения кредита.", "Сома несиені толық өтеу сомасына тең."),
    "The amount %(amount)s KZT equals the next installment %(inst)s KZT.": (
        "Сумма %(amount)s KZT равна ближайшему взносу %(inst)s KZT.", "%(amount)s KZT сомасы жақын жарна %(inst)s KZT-ке тең."),
    "The amount %(amount)s KZT does not equal the next installment %(inst)s KZT.": (
        "Сумма %(amount)s KZT не равна ближайшему взносу %(inst)s KZT.", "%(amount)s KZT сомасы жақын жарна %(inst)s KZT-ке тең емес."),
    "A payment of the same amount was posted to this loan on %(date)s.": (
        "Платёж на такую же сумму уже проведён по этому кредиту %(date)s.", "Осындай сомадағы төлем бұл несие бойынша %(date)s күні өткізілген."),
    "The text has a repeat marker, or another open row looks the same.": (
        "В тексте есть пометка о повторе, или другая открытая строка выглядит так же.", "Мәтінде қайталау белгісі бар немесе басқа ашық жол дәл сондай."),
    "No payment of the same amount was posted in the last 3 days.": (
        "За последние 3 дня платежей на такую же сумму не было.", "Соңғы 3 күнде осындай сомадағы төлем болған жоқ."),
    "The client has several active loans: %(loans)s.": ("У клиента несколько действующих кредитов: %(loans)s.", "Клиенттің бірнеше белсенді несиесі бар: %(loans)s."),
}
