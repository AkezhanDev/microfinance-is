"""More translations: English text -> (Russian, Kazakh). Merged into T by translations.py.

The Kazakh text should be checked by a native speaker (see docs/KK_REVIEW.md, local file).
"""

T_PORTAL = {
    # ---- model labels
    "Description (Russian)": ("Описание (русский)", "Сипаттамасы (орысша)"),
    "Description (Kazakh)": ("Описание (казахский)", "Сипаттамасы (қазақша)"),
    "Next payment": ("Следующий платёж", "Келесі төлем"),
    "Close the loan early": ("Закрыть кредит досрочно", "Несиені мерзімінен бұрын жабу"),
    "Expired": ("Истёк", "Мерзімі өтті"),
    "Cancelled": ("Отменён", "Бас тартылды"),
    # ---- trust ladder
    "Newcomer": ("Новичок", "Жаңа клиент"),
    "Reliable": ("Надёжный", "Тұрақты"),
    "Trusted": ("Проверенный", "Сенімді"),
    "Premium": ("Премиум", "Премиум"),
    "Gold": ("Золотой", "Алтын"),
    "You closed %(count)s loan(s) without being late.": (
        "Закрыто кредитов без просрочек: %(count)s.", "Кешіктірмей жабылған несиелер: %(count)s."),
    "%(count)s closed loan(s) had a late payment and do not count.": (
        "Закрытых кредитов с просрочкой (не учитываются): %(count)s.",
        "Кешіккен төлемі бар жабылған несиелер (есепке алынбайды): %(count)s."),
    "If you close %(extra)s more loan(s) on time you reach level %(level)s (%(name)s).": (
        "Если закроете ещё кредитов вовремя: %(extra)s, вы достигнете уровня %(level)s (%(name)s).",
        "Тағы %(extra)s несиені уақытында жапсаңыз, %(level)s деңгейіне (%(name)s) жетесіз."),
    "Level %(level)s of %(max)s (%(name)s): advisory limit %(limit)s KZT, rate %(discount)s points lower.": (
        "Уровень %(level)s из %(max)s (%(name)s): рекомендуемый лимит %(limit)s KZT, ставка ниже на %(discount)s п.п.",
        "%(max)s ішінен %(level)s деңгей (%(name)s): ұсынылатын лимит %(limit)s KZT, мөлшерлеме %(discount)s п.т. төмен."),
    "You have an overdue payment. Your benefits are paused until you pay it.": (
        "У вас есть просроченный платёж. Преимущества приостановлены, пока вы его не оплатите.",
        "Сізде мерзімі өткен төлем бар. Оны төлегенше жеңілдіктер тоқтатылған."),
    "You are at the top level.": ("Вы на самом высоком уровне.", "Сіз ең жоғары деңгейдесіз."),
    "To reach level %(level)s (%(name)s) close 1 more loan without being late.": (
        "Чтобы достичь уровня %(level)s (%(name)s), закройте ещё один кредит без просрочек.",
        "%(level)s деңгейіне (%(name)s) жету үшін тағы бір несиені кешіктірмей жабыңыз."),
    # ---- demo bank
    "Only an active loan can be paid.": ("Платить можно только по действующему кредиту.", "Тек әрекет етіп тұрған несие бойынша төлеуге болады."),
    "There is nothing to pay on this loan.": ("По этому кредиту платить нечего.", "Бұл несие бойынша төлейтін ештеңе жоқ."),
    "This payment request has expired.": ("Срок этого запроса на оплату истёк.", "Бұл төлем сұрауының мерзімі өтті."),
    "The amount to pay has changed. Please start again.": (
        "Сумма к оплате изменилась. Начните заново.", "Төлем сомасы өзгерді. Қайта бастаңыз."),
    "This payment request was cancelled.": ("Этот запрос на оплату отменён.", "Бұл төлем сұрауы бас тартылды."),
    "This payment request is already paid.": ("Этот запрос на оплату уже оплачен.", "Бұл төлем сұрауы бұрын төленген."),
    "Enter a number from 0 to 4.": ("Введите число от 0 до 4.", "0-ден 4-ке дейінгі санды енгізіңіз."),
    # ---- passwords
    "The password must contain at least one letter.": (
        "Пароль должен содержать хотя бы одну букву.", "Құпиясөзде кемінде бір әріп болуы керек."),
    "The password must contain at least one digit.": (
        "Пароль должен содержать хотя бы одну цифру.", "Құпиясөзде кемінде бір сан болуы керек."),
    "Your password must contain at least one letter and one digit.": (
        "Пароль должен содержать хотя бы одну букву и одну цифру.", "Құпиясөзде кемінде бір әріп пен бір сан болуы керек."),
    "The current password is wrong.": ("Текущий пароль неверный.", "Ағымдағы құпиясөз қате."),
    "The new password must be different from the current one.": (
        "Новый пароль должен отличаться от текущего.", "Жаңа құпиясөз ағымдағыдан өзгеше болуы керек."),
    "The two new passwords are not the same.": ("Два новых пароля не совпадают.", "Екі жаңа құпиясөз сәйкес емес."),
    "Your password was changed.": ("Пароль изменён.", "Құпиясөз өзгертілді."),
}
