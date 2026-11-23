"""Translations for the bank reconciliation helper: English text -> (Russian, Kazakh). Merged into T by translations.py.

The Kazakh text should be checked by a native speaker (see docs/KK_REVIEW.md, local file).
"""

T_RECONCILE = {
    # ---- reasons (loan is a loan number)
    "The bank row names loan %(loan)s.": (
        "В банковской строке указан кредит %(loan)s.", "Банк жолында %(loan)s несиесі көрсетілген."),
    "The loan number in the bank row looks like a typo of loan %(loan)s.": (
        "Номер кредита в банковской строке похож на опечатку в номере %(loan)s.",
        "Банк жолындағы несие нөмірі %(loan)s нөміріндегі қате болуы мүмкін."),
    "The payment text names loan %(loan)s.": (
        "В тексте платежа указан кредит %(loan)s.", "Төлем мәтінінде %(loan)s несиесі көрсетілген."),
    "The name in the payment text matches the client of loan %(loan)s.": (
        "Имя в тексте платежа совпадает с клиентом кредита %(loan)s.",
        "Төлем мәтініндегі аты %(loan)s несиесінің клиентімен сәйкес келеді."),
    "This client has one active loan: %(loan)s.": (
        "У этого клиента один действующий кредит: %(loan)s.", "Бұл клиенттің бір белсенді несиесі бар: %(loan)s."),
    "The amount fits the balance of loan %(loan)s.": (
        "Сумма не превышает остаток по кредиту %(loan)s.", "Сома %(loan)s несиесінің қалдығынан аспайды."),
    "The amount equals an unpaid installment of loan %(loan)s.": (
        "Сумма равна неоплаченному взносу по кредиту %(loan)s.",
        "Сома %(loan)s несиесінің төленбеген жарнасына тең."),
    "The amount equals the payoff of loan %(loan)s.": (
        "Сумма равна сумме полного погашения кредита %(loan)s.",
        "Сома %(loan)s несиесін толық өтеу сомасына тең."),
    # ---- risks
    "The amount does not equal an unpaid installment.": (
        "Сумма не равна неоплаченному взносу.", "Сома төленбеген жарнаға тең емес."),
    "A payment of the same amount was posted to the loan within 3 days.": (
        "На этот кредит в течение 3 дней уже проведён платёж на такую же сумму.",
        "Осы несиеге 3 күн ішінде дәл осындай сомада төлем өткізілген."),
    "The amount is bigger than the balance of loan %(loan)s.": (
        "Сумма больше остатка по кредиту %(loan)s.", "Сома %(loan)s несиесінің қалдығынан көп."),
    "Loan %(loan)s is not active yet, so it cannot take a payment now.": (
        "Кредит %(loan)s ещё не действует, платёж сейчас принять нельзя.",
        "%(loan)s несиесі әлі белсенді емес, қазір төлем қабылдай алмайды."),
    "Loan %(loan)s is closed or rejected and cannot take a payment.": (
        "Кредит %(loan)s закрыт или отклонён, платёж принять нельзя.",
        "%(loan)s несиесі жабылған немесе қабылданбаған, төлем қабылдай алмайды."),
    "Several clients or loans fit this text. A person must choose.": (
        "Под этот текст подходит несколько клиентов или кредитов. Выбрать должен человек.",
        "Бұл мәтінге бірнеше клиент немесе несие сәйкес келеді. Таңдауды адам жасауы керек."),
    "No client or loan could be found from this row.": (
        "По этой строке не удалось найти клиента или кредит.", "Бұл жол бойынша клиент немесе несие табылмады."),
    "The client has no active loan.": ("У клиента нет действующего кредита.", "Клиентте белсенді несие жоқ."),
    "The loan number and the name in the text point to different clients.": (
        "Номер кредита и имя в тексте указывают на разных клиентов.",
        "Несие нөмірі мен мәтіндегі аты әртүрлі клиенттерді көрсетеді."),
    "The payment text looks like an instruction. It was read as plain text only.": (
        "Текст платежа похож на инструкцию. Он прочитан только как обычный текст.",
        "Төлем мәтіні нұсқауға ұқсайды. Ол тек қарапайым мәтін ретінде оқылды."),
    "The amount or the date of the row cannot be read.": (
        "Сумму или дату строки прочитать нельзя.", "Жолдың сомасын немесе күнін оқу мүмкін емес."),
    "The payment date is in the future.": ("Дата платежа в будущем.", "Төлем күні болашақта."),
    "The checks did not confirm the choice of the model. A person must choose.": (
        "Проверки не подтвердили выбор модели. Выбрать должен человек.",
        "Тексерулер модельдің таңдауын растамады. Таңдауды адам жасауы керек."),
    "The model and the rules point to different loans. A person must choose.": (
        "Модель и правила указывают на разные кредиты. Выбрать должен человек.",
        "Модель мен ережелер әртүрлі несиелерді көрсетеді. Таңдауды адам жасауы керек."),
    "A detail written by the model could not be verified and was removed.": (
        "Деталь, написанная моделью, не прошла проверку и удалена.",
        "Модель жазған бір мәлімет тексеруден өтпей, жойылды."),
    # ---- API and model labels
    "Too many AI suggestions. Try again in a while.": (
        "Слишком много подсказок ИИ. Попробуйте позже.", "ИИ кеңестері тым көп. Сәл кейін қайталап көріңіз."),
    "Template": ("Шаблон", "Үлгі"),
    "AI": ("ИИ", "ЖИ"),
}
