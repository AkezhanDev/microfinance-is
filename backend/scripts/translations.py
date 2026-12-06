"""Translations: English text -> (Russian, Kazakh).

Edit this file, then run:  python scripts/build_translations.py
The Kazakh text should be checked by a native speaker before the final demo.
"""

T = {
    # ---- forms and models
    "Client": ("Клиент", "Клиент"),
    "Product": ("Продукт", "Өнім"),
    "Amount (KZT)": ("Сумма (KZT)", "Сома (KZT)"),
    "Term (months)": ("Срок (мес.)", "Мерзімі (ай)"),
    "Comment": ("Комментарий", "Пікір"),
    "New term (months left)": ("Новый срок (осталось мес.)", "Жаңа мерзім (қалған ай)"),
    "Reason": ("Причина", "Себебі"),
    "Bank file (CSV)": ("Банковский файл (CSV)", "Банк файлы (CSV)"),
    "Loan number": ("Номер кредита", "Несие нөмірі"),
    "Please upload a .csv file.": ("Загрузите файл .csv.", ".csv файлын жүктеңіз."),
    "IIN must have exactly 12 digits.": ("ИИН должен состоять ровно из 12 цифр.", "ЖСН дәл 12 саннан тұруы керек."),
    "Phone must have 10 to 15 digits. It may start with +.": (
        "Телефон должен содержать от 10 до 15 цифр. Может начинаться с +.",
        "Телефон 10-нан 15-ке дейін саннан тұруы керек. + белгісінен басталуы мүмкін.",
    ),
    "IIN": ("ИИН", "ЖСН"),
    "Full name": ("ФИО", "Аты-жөні"),
    "Phone": ("Телефон", "Телефон"),
    "City": ("Город", "Қала"),
    "Monthly income (KZT)": ("Доход в месяц (KZT)", "Айлық табыс (KZT)"),
    "Created": ("Создан", "Құрылды"),
    "Role": ("Роль", "Рөл"),
    "Name": ("Название", "Атауы"),
    "Rate per year (%)": ("Ставка в год (%)", "Жылдық мөлшерлеме (%)"),
    "Min amount (KZT)": ("Мин. сумма (KZT)", "Ең аз сома (KZT)"),
    "Max amount (KZT)": ("Макс. сумма (KZT)", "Ең көп сома (KZT)"),
    "Min term (months)": ("Мин. срок (мес.)", "Ең аз мерзім (ай)"),
    "Max term (months)": ("Макс. срок (мес.)", "Ең ұзақ мерзім (ай)"),
    "Active": ("Активен", "Белсенді"),
    "Description": ("Описание", "Сипаттамасы"),
    "Only a loan officer can close a loan early.": (
        "Только кредитный специалист может закрыть кредит досрочно.",
        "Несиені мерзімінен бұрын тек несие инспекторы жаба алады.",
    ),
    "Bank reference is required.": ("Нужен номер в банке.", "Банк нөмірі қажет."),
    "Only an active loan can be closed early.": (
        "Досрочно можно закрыть только действующий кредит.",
        "Мерзімінен бұрын тек әрекет етіп тұрған несиені жабуға болады.",
    ),
    "This loan has a pending restructuring request.": (
        "По этому кредиту есть заявка на реструктуризацию.",
        "Бұл несие бойынша қайта құрылымдау өтінімі бар.",
    ),
    "This bank reference is already used.": (
        "Этот номер в банке уже использован.",
        "Бұл банк нөмірі бұрын қолданылған.",
    ),
    "The amount must be exactly %(total)s KZT.": (
        "Сумма должна быть ровно %(total)s KZT.",
        "Сома дәл %(total)s KZT болуы керек.",
    ),
    "Early repayment fee (%)": ("Комиссия за досрочное погашение (%)", "Мерзімінен бұрын өтеу комиссиясы (%)"),
    "Status": ("Статус", "Мәртебесі"),
    "Applied": ("Заявка", "Өтінім"),
    "Disbursed": ("Выдан", "Берілді"),
    "Score": ("Оценка", "Баға"),
    "Score explanation": ("Пояснение к оценке", "Бағаның түсіндірмесі"),
    "Due date": ("Срок платежа", "Төлем мерзімі"),
    "Amount due (KZT)": ("К оплате (KZT)", "Төлем сомасы (KZT)"),
    "Paid (KZT)": ("Оплачено (KZT)", "Төленді (KZT)"),
    "Paid on": ("Дата оплаты", "Төлем күні"),
    "Bank reference": ("Номер в банке", "Банк нөмірі"),
    "Loan officer": ("Кредитный инспектор", "Несие инспекторы"),
    "Risk manager": ("Риск-менеджер", "Тәуекел менеджері"),
    "Collector / Operations": ("Взыскатель / Операции", "Өндіріп алушы / Операциялар"),
    "Admin": ("Администратор", "Әкімші"),
    "Approved": ("Одобрен", "Мақұлданды"),
    "Rejected": ("Отклонён", "Қабылданбады"),
    "Closed": ("Закрыт", "Жабылды"),
    "Approve": ("Одобрить", "Мақұлдау"),
    "Reject": ("Отклонить", "Қабылдамау"),
    "Pending": ("Ожидает", "Күтуде"),
    "Paid": ("Оплачен", "Төленді"),
    "Late": ("Просрочен", "Кешіктірілді"),
    "Restructured": ("Реструктурирован", "Қайта құрылымдалды"),
    "Open": ("Открыто", "Ашық"),
    "Resolved": ("Решено", "Шешілді"),
    "Dismissed": ("Отклонено", "Бас тартылды"),
    # ---- errors from services
    "Date is not valid (use YYYY-MM-DD)": ("Дата неверная (формат ГГГГ-ММ-ДД)", "Күн дұрыс емес (ЖЖЖЖ-АА-КК пішімі)"),
    "This product is not active.": ("Этот продукт не активен.", "Бұл өнім белсенді емес."),
    "Amount must be more than zero.": ("Сумма должна быть больше нуля.", "Сома нөлден көп болуы керек."),
    "Payment date is in the future.": ("Дата платежа в будущем.", "Төлем күні болашақта."),
    "Amount must be more than zero": ("Сумма должна быть больше нуля", "Сома нөлден көп болуы керек"),
    "File is too big (limit 2 MB).": ("Файл слишком большой (лимит 2 МБ).", "Файл тым үлкен (шегі 2 МБ)."),
    "Only a loan officer can ask for a restructuring.": (
        "Просить о реструктуризации может только кредитный инспектор.",
        "Қайта құрылымдауды тек несие инспекторы сұрай алады.",
    ),
    "New term must be from 1 to %(max)s months.": ("Новый срок должен быть от 1 до %(max)s месяцев.", "Жаңа мерзім 1-ден %(max)s айға дейін болуы керек."),
    "Only a risk manager can decide on a restructuring.": (
        "Решение по реструктуризации принимает только риск-менеджер.",
        "Қайта құрылымдау бойынша шешімді тек тәуекел менеджері қабылдайды.",
    ),
    "Monthly income is not filled in: -%(points)s points": (
        "Месячный доход не заполнен: -%(points)s баллов", "Айлық табыс толтырылмаған: -%(points)s ұпай"),
    "Monthly payment is %(pct)s%% of income (ok, 0 points lost)": (
        "Ежемесячный платёж: %(pct)s%% от дохода (нормально, потеряно 0 баллов)",
        "Айлық төлем табыстың %(pct)s%% (қалыпты, 0 ұпай жоғалды)"),
    "Monthly payment is %(pct)s%% of income (over 20%%): -%(points)s points": (
        "Ежемесячный платёж: %(pct)s%% от дохода (больше 20%%): -%(points)s баллов",
        "Айлық төлем табыстың %(pct)s%% (20%%-дан көп): -%(points)s ұпай"),
    "Monthly payment is %(pct)s%% of income (over 35%%): -%(points)s points": (
        "Ежемесячный платёж: %(pct)s%% от дохода (больше 35%%): -%(points)s баллов",
        "Айлық төлем табыстың %(pct)s%% (35%%-дан көп): -%(points)s ұпай"),
    "Monthly payment is %(pct)s%% of income (over 50%%): -%(points)s points": (
        "Ежемесячный платёж: %(pct)s%% от дохода (больше 50%%): -%(points)s баллов",
        "Айлық төлем табыстың %(pct)s%% (50%%-дан көп): -%(points)s ұпай"),
    "%(count)s late payment(s) in the history: -%(points)s points": (
        "Просроченных платежей в истории: %(count)s: -%(points)s баллов",
        "Тарихтағы кешіккен төлемдер: %(count)s: -%(points)s ұпай"),
    "%(count)s active loans already: -%(points)s points": (
        "Уже есть активных кредитов: %(count)s: -%(points)s баллов",
        "Белсенді несиелер бар: %(count)s: -%(points)s ұпай"),
    "Trust ladder level %(level)s: the rate is %(discount)s points lower than the product rate.": (
        "Уровень лестницы доверия %(level)s: ставка ниже ставки продукта на %(discount)s п.п.",
        "Сенім сатысының %(level)s деңгейі: мөлшерлеме өнім мөлшерлемесінен %(discount)s п.т. төмен."),
    "Amount for this product must be from %(min)s to %(max)s KZT.": (
        "Сумма для этого продукта: от %(min)s до %(max)s KZT.", "Бұл өнім үшін сома: %(min)s – %(max)s KZT."),
    "Term for this product must be from %(min)s to %(max)s months.": (
        "Срок для этого продукта: от %(min)s до %(max)s мес.", "Бұл өнім үшін мерзім: %(min)s – %(max)s ай."),
    "This loan is not waiting for a decision.": ("Этот кредит не ждёт решения.", "Бұл несие шешімді күтпейді."),
    "Your role cannot approve or reject loans.": (
        "Ваша роль не может одобрять или отклонять кредиты.", "Сіздің рөліңіз несиені мақұлдай немесе қабылдамай алмайды."),
    "You created this loan. Another employee must decide.": (
        "Вы создали этот кредит. Решение должен принять другой сотрудник.",
        "Бұл несиені сіз құрдыңыз. Шешімді басқа қызметкер қабылдауы керек."),
    "You already decided on this loan.": ("Вы уже приняли решение по этому кредиту.", "Сіз бұл несие бойынша шешім қабылдап қойдыңыз."),
    "Only an approved loan can be disbursed.": ("Выдать можно только одобренный кредит.", "Тек мақұлданған несиені беруге болады."),
    "Amount is bigger than the loan balance.": ("Сумма больше остатка по кредиту.", "Сома несие қалдығынан көп."),
    "Amount is not a valid number": ("Сумма не является числом", "Сома сан емес"),
    "File must be UTF-8 text (CSV).": ("Файл должен быть текстом UTF-8 (CSV).", "Файл UTF-8 мәтіні (CSV) болуы керек."),
    "CSV must have these columns: %(cols)s.": ("В CSV должны быть колонки: %(cols)s.", "CSV-де мына бағандар болуы керек: %(cols)s."),
    "Date is in the future": ("Дата в будущем", "Күн болашақта"),
    "This row is already closed.": ("Эта строка уже закрыта.", "Бұл жол бұрын жабылған."),
    "Amount or date is not valid. Dismiss this row instead.": (
        "Сумма или дата неверны. Лучше отклоните эту строку.", "Сома немесе күн дұрыс емес. Бұл жолды қабылдамаңыз."),
    "Loan not found.": ("Кредит не найден.", "Несие табылмады."),
    "Only an active loan can be restructured.": (
        "Реструктуризировать можно только активный кредит.", "Тек белсенді несиені қайта құрылымдауға болады."),
    "This loan already has a pending request.": ("По этому кредиту уже есть заявка на рассмотрении.", "Бұл несие бойынша қаралып жатқан өтінім бар."),
    "This request is already decided.": ("По этой заявке решение уже принято.", "Бұл өтінім бойынша шешім қабылданған."),
    "You cannot approve your own request.": ("Нельзя одобрить собственную заявку.", "Өз өтініміңізді мақұлдай алмайсыз."),
    "Loan is not active (status: %(status)s).": ("Кредит не активен (статус: %(status)s).", "Несие белсенді емес (мәртебесі: %(status)s)."),
    "Loan number is missing": ("Не указан номер кредита", "Несие нөмірі көрсетілмеген"),
    "Loan not found": ("Кредит не найден", "Несие табылмады"),
    # ---- messages after actions
    "Client was added.": ("Клиент добавлен.", "Клиент қосылды."),
    "New client": ("Новый клиент", "Жаңа клиент"),
    "New loan application": ("Новая заявка на кредит", "Жаңа несие өтінімі"),
    "Your decision was saved.": ("Ваше решение сохранено.", "Шешіміңіз сақталды."),
    "Loan was disbursed. The payment plan is ready.": ("Кредит выдан. График платежей готов.", "Несие берілді. Төлем кестесі дайын."),
    "Please check the form.": ("Проверьте форму.", "Форманы тексеріңіз."),
    "Request was sent to the risk manager.": ("Запрос отправлен риск-менеджеру.", "Сұраныс тәуекел менеджеріне жіберілді."),
    "Enter a loan number.": ("Введите номер кредита.", "Несие нөмірін енгізіңіз."),
    "Row was dismissed.": ("Строка отклонена.", "Жол қабылданбады."),
    "Application was created.": ("Заявка создана.", "Өтінім құрылды."),
    "Restructuring was approved.": ("Реструктуризация одобрена.", "Қайта құрылымдау мақұлданды."),
    "Request was rejected.": ("Запрос отклонён.", "Сұраныс қабылданбады."),
    "File was processed.": ("Файл обработан.", "Файл өңделді."),
    "Payment was posted to the loan.": ("Платёж проведён по кредиту.", "Төлем несиеге өткізілді."),
    # ---- errors pages
    "Your role has no access to this page.": ("У вашей роли нет доступа к этой странице.", "Сіздің рөліңізге бұл бетке кіруге рұқсат жоқ."),
    "Back to the dashboard": ("Назад на главную", "Басты бетке оралу"),
    "This page or record does not exist.": ("Такой страницы или записи нет.", "Мұндай бет немесе жазба жоқ."),
    # ---- general
    "Balance": ("Остаток", "Қалдық"),
    "Days late": ("Дней просрочки", "Кешігу күндері"),
    "Nothing found.": ("Ничего не найдено.", "Ештеңе табылмады."),
    "Previous": ("Назад", "Алдыңғы"),
    "Next": ("Вперёд", "Келесі"),
    "Audit log": ("Журнал действий", "Әрекеттер журналы"),
    "Who did what and when. The log is only for reading.": (
        "Кто, что и когда сделал. Журнал только для чтения.", "Кім, не және қашан істегені. Журнал тек оқуға арналған."),
    "Time": ("Время", "Уақыты"),
    "User": ("Пользователь", "Пайдаланушы"),
    "Action": ("Действие", "Әрекет"),
    "Object": ("Объект", "Нысан"),
    "Details": ("Детали", "Мәліметтер"),
    "Nothing yet.": ("Пока ничего.", "Әзірге ештеңе жоқ."),
    "Backup": ("Резервная копия", "Сақтық көшірме"),
    "Offline data backup": ("Офлайн-резервная копия данных", "Деректердің офлайн сақтық көшірмесі"),
    "Download a backup": ("Скачать резервную копию", "Сақтық көшірмені жүктеу"),
    "One JSON file with users, clients, loans, decisions, installments, payments and the audit log. Keep it on a safe disk.": (
        "Один JSON-файл: пользователи, клиенты, кредиты, решения, графики, платежи и журнал. Храните его на надёжном диске.",
        "Бір JSON файл: пайдаланушылар, клиенттер, несиелер, шешімдер, кестелер, төлемдер және журнал. Оны сенімді дискіде сақтаңыз."),
    "Download JSON backup": ("Скачать JSON-копию", "JSON көшірмесін жүктеу"),
    "Restore": ("Восстановление", "Қалпына келтіру"),
    "Restore is a server command, not a button. This keeps it away from daily work.": (
        "Восстановление — это команда на сервере, а не кнопка. Так её не нажмут случайно.",
        "Қалпына келтіру — серверде орындалатын команда, батырма емес. Сондықтан кездейсоқ басылмайды."),
    "Last actions": ("Последние действия", "Соңғы әрекеттер"),
    "Open the full audit log": ("Открыть весь журнал", "Толық журналды ашу"),
    "Microfinance IS": ("Микрофинансовая ИС", "Микроқаржы АЖ"),
    "Dashboard": ("Главная", "Басты бет"),
    "Clients": ("Клиенты", "Клиенттер"),
    "Loans": ("Кредиты", "Несиелер"),
    "Payments": ("Платежи", "Төлемдер"),
    "Bank import": ("Импорт из банка", "Банктен импорт"),
    "Unmatched": ("Нераспознанные", "Танылмаған"),
    "Late clients": ("Клиенты с просрочкой", "Кешіккен клиенттер"),
    "Search": ("Поиск", "Іздеу"),
    "Reports": ("Отчёты", "Есептер"),
    "Users & CRUD": ("Пользователи и справочники", "Пайдаланушылар және анықтамалықтар"),
    "Log out": ("Выйти", "Шығу"),
    "Name, IIN or phone": ("Имя, ИИН или телефон", "Аты, ЖСН немесе телефон"),
    "Only name, phone and the late amount. This is the list for the collector.": (
        "Только имя, телефон и сумма просрочки. Это список для взыскателя.",
        "Тек аты, телефон және кешіккен сома. Бұл өндіріп алушыға арналған тізім."),
    "Download CSV": ("Скачать CSV", "CSV жүктеу"),
    "Min days late": ("Мин. дней просрочки", "Кешігудің ең аз күні"),
    "Filter": ("Фильтр", "Сүзгі"),
    "Loan": ("Кредит", "Несие"),
    "Overdue amount (KZT)": ("Просроченная сумма (KZT)", "Мерзімі өткен сома (KZT)"),
    "No late payments.": ("Просрочек нет.", "Кешіккен төлем жоқ."),
    "Active loans": ("Активные кредиты", "Белсенді несиелер"),
    "Money still owed (KZT)": ("Остаток долга (KZT)", "Қалған қарыз (KZT)"),
    "loans more than 30 days late": ("кредиты с просрочкой больше 30 дней", "30 күннен астам кешіккен несиелер"),
    "My loans": ("Мои кредиты", "Менің несиелерім"),
    "months": ("мес.", "ай"),
    "days late": ("дн. просрочки", "күн кешікті"),
    "You have no loans yet.": ("У вас пока нет кредитов.", "Сізде әлі несие жоқ."),
    "Waiting for your decision": ("Ждут вашего решения", "Сіздің шешіміңізді күтуде"),
    "Nothing is waiting.": ("Ничего не ждёт.", "Күтіп тұрған ештеңе жоқ."),
    "Approved, ready to disburse": ("Одобрены, готовы к выдаче", "Мақұлданды, беруге дайын"),
    "Nothing to disburse.": ("Выдавать нечего.", "Беретін несие жоқ."),
    "Restructuring requests": ("Запросы на реструктуризацию", "Қайта құрылымдау сұраныстары"),
    "No requests.": ("Запросов нет.", "Сұраныс жоқ."),
    "See all": ("Показать все", "Барлығын көру"),
    "loan": ("кредит", "несие"),
    "days": ("дн.", "күн"),
    "Unmatched bank payments": ("Нераспознанные банковские платежи", "Танылмаған банк төлемдері"),
    "rows need a manual check.": ("строк нужно проверить вручную.", "жолды қолмен тексеру керек."),
    "Open the list": ("Открыть список", "Тізімді ашу"),
    "My latest applications": ("Мои последние заявки", "Менің соңғы өтінімдерім"),
    "Latest actions": ("Последние действия", "Соңғы әрекеттер"),
    "Save": ("Сохранить", "Сақтау"),
    "Cancel": ("Отмена", "Болдырмау"),
    "Loan products": ("Кредитные продукты", "Несие өнімдері"),
    "The rate comes from the product. You do not type it.": (
        "Ставка берётся из продукта. Вводить её не нужно.", "Мөлшерлеме өнімнен алынады. Оны енгізудің қажеті жоқ."),
    "Disburse the loan": ("Выдать кредит", "Несиені беру"),
    "Loan terms": ("Условия кредита", "Несие шарттары"),
    "Balance (calculated by the database)": ("Остаток (считает база данных)", "Қалдық (деректер базасы есептейді)"),
    "Total to pay": ("Всего к оплате", "Барлығы төленуі керек"),
    "low risk": ("низкий риск", "төмен тәуекел"),
    "medium risk": ("средний риск", "орташа тәуекел"),
    "high risk": ("высокий риск", "жоғары тәуекел"),
    "Approval": ("Одобрение", "Мақұлдау"),
    "Approvals": ("Одобрений", "Мақұлдаулар"),
    "Over 1 000 000 KZT: two approvers, one of them the Risk manager.": (
        "Больше 1 000 000 KZT: два одобряющих, один из них риск-менеджер.",
        "1 000 000 KZT-дан көп: екі мақұлдаушы, олардың бірі тәуекел менеджері."),
    "Risk manager approval is still missing": ("Одобрения риск-менеджера ещё нет", "Тәуекел менеджерінің мақұлдауы әлі жоқ"),
    "No decisions yet.": ("Решений пока нет.", "Шешім әлі жоқ."),
    "You created this loan. Another employee must decide (maker-checker rule).": (
        "Вы создали этот кредит. Решение должен принять другой сотрудник (правило maker-checker).",
        "Бұл несиені сіз құрдыңыз. Шешімді басқа қызметкер қабылдауы керек (maker-checker ережесі)."),
    "Restructuring request": ("Запрос на реструктуризацию", "Қайта құрылымдау сұранысы"),
    "months left": ("мес. осталось", "ай қалды"),
    "debt": ("долг", "қарыз"),
    "Payment plan": ("График платежей", "Төлем кестесі"),
    "Principal": ("Основной долг", "Негізгі қарыз"),
    "Interest": ("Проценты", "Пайыз"),
    "Restructuring": ("Реструктуризация", "Қайта құрылымдау"),
    "The loan keeps its number. Open installments are replaced by new ones. A risk manager must approve.": (
        "Номер кредита не меняется. Неоплаченные платежи заменяются новыми. Нужно одобрение риск-менеджера.",
        "Несие нөмірі өзгермейді. Төленбеген төлемдер жаңасымен ауыстырылады. Тәуекел менеджерінің мақұлдауы керек."),
    "Send request": ("Отправить запрос", "Сұраныс жіберу"),
    "Restructuring history": ("История реструктуризации", "Қайта құрылымдау тарихы"),
    "Date": ("Дата", "Күні"),
    "Requested by": ("Запросил", "Сұраған"),
    "Decided by": ("Решил", "Шешім қабылдаған"),
    "Months left": ("Осталось мес.", "Қалған ай"),
    "Debt": ("Долг", "Қарыз"),
    "Loan number or client name": ("Номер кредита или имя клиента", "Несие нөмірі немесе клиент аты"),
    "All statuses": ("Все статусы", "Барлық мәртебелер"),
    "Import": ("Импортировать", "Импорттау"),
    "File format": ("Формат файла", "Файл пішімі"),
    "The same bank reference is never saved twice. You can import the same file again safely.": (
        "Один и тот же номер банка не сохраняется дважды. Один файл можно загрузить повторно без риска.",
        "Бір банк нөмірі екі рет сақталмайды. Бір файлды қайта жүктеуге қауіпсіз."),
    "Rows with a problem (no loan, bad amount, future date) go to the Unmatched list.": (
        "Строки с проблемой (нет кредита, плохая сумма, дата в будущем) попадают в список нераспознанных.",
        "Мәселесі бар жолдар (несие жоқ, сома дұрыс емес, күн болашақта) танылмағандар тізіміне түседі."),
    "Result": ("Результат", "Нәтиже"),
    "Posted": ("Проведено", "Өткізілді"),
    "Duplicates skipped": ("Дублей пропущено", "Қайталанғандар өткізілмеді"),
    "Sent to Unmatched": ("Отправлено в нераспознанные", "Танылмағандарға жіберілді"),
    "Invalid rows": ("Неверных строк", "Қате жолдар"),
    "Line": ("Строка", "Жол"),
    "Outcome": ("Итог", "Нәтиже"),
    "posted": ("проведено", "өткізілді"),
    "duplicate": ("дубль", "қайталану"),
    "unmatched": ("не распознано", "танылмады"),
    "invalid": ("ошибка", "қате"),
    "Open the Unmatched list": ("Открыть список нераспознанных", "Танылмағандар тізімін ашу"),
    "Payments come only from the bank import. They cannot be edited or deleted.": (
        "Платежи приходят только из банковского импорта. Их нельзя менять или удалять.",
        "Төлемдер тек банк импортынан келеді. Оларды өзгертуге немесе жоюға болмайды."),
    "Bank reference or loan number": ("Номер в банке или номер кредита", "Банк нөмірі немесе несие нөмірі"),
    "Numbers are calculated by the database from installments and payments.": (
        "Цифры считает база данных по графикам и платежам.", "Сандарды деректер базасы кесте мен төлемдер бойынша есептейді."),
    "Late loans": ("Просроченные кредиты", "Кешіккен несиелер"),
    "Loans by status": ("Кредиты по статусам", "Мәртебе бойынша несиелер"),
    "No data yet.": ("Данных пока нет.", "Деректер әлі жоқ."),
    "Loans by officer": ("Кредиты по инспекторам", "Инспекторлар бойынша несиелер"),
    "Officer": ("Инспектор", "Инспектор"),
    "Late loans by officer": ("Просроченные кредиты по инспекторам", "Инспекторлар бойынша кешіккен несиелер"),
    "One search over clients, loans and payments.": (
        "Один поиск по клиентам, кредитам и платежам.", "Клиенттер, несиелер және төлемдер бойынша бір іздеу."),
    "Name, IIN, phone, loan number or bank reference": (
        "Имя, ИИН, телефон, номер кредита или номер в банке", "Аты, ЖСН, телефон, несие нөмірі немесе банк нөмірі"),
    "Money came, but the system could not post it. A person checks each row, then posts it to a loan or dismisses it.": (
        "Деньги пришли, но система не смогла их провести. Человек проверяет каждую строку и проводит её по кредиту или отклоняет.",
        "Ақша келді, бірақ жүйе оны өткізе алмады. Адам әр жолды тексеріп, несиеге өткізеді немесе қабылдамайды."),
    "All": ("Все", "Барлығы"),
    "Amount": ("Сумма", "Сома"),
    "Loan #": ("Кредит №", "Несие №"),
    "Post": ("Провести", "Өткізу"),
    "Note": ("Заметка", "Ескертпе"),
    "Dismiss": ("Отклонить", "Қабылдамау"),
    "Nothing to check.": ("Проверять нечего.", "Тексеретін ештеңе жоқ."),
    "Log in": ("Войти", "Кіру"),
    "Use the account that your administrator gave you.": (
        "Используйте учётную запись, которую выдал администратор.", "Әкімші берген тіркелгіні пайдаланыңыз."),
    "Wrong username or password.": ("Неверный логин или пароль.", "Логин немесе құпиясөз дұрыс емес."),
    "Too many wrong attempts. Login is blocked for 5 minutes.": (
        "Слишком много неверных попыток. Вход заблокирован на 5 минут.",
        "Қате әрекеттер тым көп. Кіру 5 минутқа бұғатталды.",
    ),
    "Username": ("Логин", "Логин"),
    "Password": ("Пароль", "Құпиясөз"),
    # ---- REST API (PROMPT 2)
    "Not found.": ("Не найдено.", "Табылмады."),
    "Please log in.": ("Войдите в систему.", "Жүйеге кіріңіз."),
    "This method is not allowed.": ("Этот метод не разрешён.", "Бұл әдіске рұқсат жоқ."),
    "Your session is not valid. Reload the page and try again.": (
        "Сессия недействительна. Обновите страницу и повторите.",
        "Сессия жарамсыз. Бетті жаңартып, қайталаңыз."),
    "Only employees can be edited here.": (
        "Здесь можно изменять только сотрудников.", "Мұнда тек қызметкерлерді өзгертуге болады."),
    "You cannot change your own role or lock your own account.": (
        "Нельзя менять свою роль или блокировать свою учётную запись.",
        "Өз рөліңізді өзгертуге немесе өз тіркелгіңізді бұғаттауға болмайды."),
    "You cannot delete your own account.": (
        "Нельзя удалить свою учётную запись.", "Өз тіркелгіңізді жоюға болмайды."),
    "A user with this login already exists.": (
        "Пользователь с таким логином уже существует.", "Мұндай логині бар пайдаланушы бұрыннан бар."),
    "Min amount must not be bigger than max amount.": (
        "Мин. сумма не может быть больше макс. суммы.", "Ең аз сома ең көп сомадан үлкен болмауы керек."),
    "Min term must not be bigger than max term.": (
        "Мин. срок не может быть больше макс. срока.", "Ең аз мерзім ең ұзақ мерзімнен үлкен болмауы керек."),
    "This field is required.": ("Обязательное поле.", "Міндетті өріс."),
}

# Texts added for the client portal, trust ladder, demo bank and passwords live in the next file.
from translations_portal import T_PORTAL  # noqa: E402

T.update(T_PORTAL)

# Texts of the bank reconciliation helper live in the third file.
from translations_reconcile import T_RECONCILE  # noqa: E402
from translations_audit import T_AUDIT  # noqa: E402

T.update(T_RECONCILE)
T.update(T_AUDIT)

# Texts of the suggestion card (verdict, headline, preview, steps, checks).
from translations_view import T_VIEW  # noqa: E402

T.update(T_VIEW)

# Texts of the loan officer assistant.
from translations_review import T_REVIEW  # noqa: E402

T.update(T_REVIEW)

# Texts of the chat assistant.
from translations_assistant import T_ASSISTANT  # noqa: E402

T.update(T_ASSISTANT)

# Audit round of 6 December 2026: payment date, restructuring, trust ladder, bank import lines.
T.update({
    "Payment date is before the loan was disbursed.": (
        "Дата платежа раньше даты выдачи кредита.", "Төлем күні несие берілген күннен ерте."),
    "Amount is too small for this term.": (
        "Сумма слишком мала для такого срока.", "Бұл мерзім үшін сома тым аз."),
    "The rest of the debt is too small for this term. Choose a shorter term.": (
        "Остаток долга слишком мал для такого срока. Выберите срок короче.",
        "Қарыз қалдығы бұл мерзім үшін тым аз. Қысқарақ мерзім таңдаңыз."),
    "%(count)s loan(s) were closed before the first payment date and do not count.": (
        "Кредитов, закрытых до первой даты платежа: %(count)s. Они не учитываются.",
        "Алғашқы төлем күніне дейін жабылған несиелер: %(count)s. Олар есепке алынбайды."),
    "Amount is not clear: use 45000 or 45000.00": (
        "Сумма записана неясно: пишите 45000 или 45000.00", "Сома анық емес: 45000 немесе 45000.00 деп жазыңыз"),
    "The file is broken near line %(line)s (check the quotes).": (
        "Файл повреждён около строки %(line)s (проверьте кавычки).",
        "Файл %(line)s-жол маңында бүлінген (тырнақшаларды тексеріңіз)."),
    "%(ref)s was already imported": ("%(ref)s уже загружен", "%(ref)s бұрын жүктелген"),
    "The database refused this row": ("База данных не приняла эту строку", "Дерекқор бұл жолды қабылдамады"),
    "The database cannot hold this row": ("База данных не может сохранить эту строку", "Дерекқор бұл жолды сақтай алмайды"),
    "bank_ref is empty": ("Пустой bank_ref", "bank_ref бос"),
    "bank_ref is longer than %(max)s characters": (
        "bank_ref длиннее %(max)s символов", "bank_ref %(max)s таңбадан ұзын"),
    "%(ref)s: %(amount)s KZT to loan %(loan)s": (
        "%(ref)s: %(amount)s KZT на кредит %(loan)s", "%(ref)s: %(amount)s KZT, несие %(loan)s"),
    "%(ref)s went to Unmatched: %(reason)s": (
        "%(ref)s отправлен в нераспознанные: %(reason)s", "%(ref)s танылмағандарға жіберілді: %(reason)s"),
})
