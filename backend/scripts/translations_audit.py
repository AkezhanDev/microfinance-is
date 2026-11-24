"""Translations for the messages added after the audit: English text -> (Russian, Kazakh). Merged into T by translations.py.

The Kazakh text should be checked by a native speaker.
"""

T_AUDIT = {
    "Amount is too large": ("Сумма слишком большая", "Сома тым үлкен"),
    "Too many rows (limit %(limit)s).": ("Слишком много строк (лимит %(limit)s).", "Жол тым көп (шегі %(limit)s)."),
    "The payment date cannot be before %(date)s.": (
        "Дата платежа не может быть раньше %(date)s.", "Төлем күні %(date)s күнінен ерте болмауы керек."),
    "This record is used by other records, so it cannot be deleted.": (
        "Эта запись используется в других записях, поэтому её нельзя удалить.",
        "Бұл жазба басқа жазбаларда қолданылады, сондықтан оны жоюға болмайды."),
    "The database refused this value. Please check the form.": (
        "База данных не приняла это значение. Проверьте форму.", "Дерекқор бұл мәнді қабылдамады. Форманы тексеріңіз."),
}
