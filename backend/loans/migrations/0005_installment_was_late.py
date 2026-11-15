"""Installments remember if they were ever late (used by the trust ladder).

1. New column installments.was_late (false by default).
2. Old rows: was_late = (status = 'late').
3. Trigger: was_late can go from false to true, never back (a late payment cannot be forgotten).
"""
from django.db import migrations, models

BACKFILL = "UPDATE installments SET was_late = (status = 'late');"

TRIGGER = """
CREATE FUNCTION mf_was_late_sticky() RETURNS trigger AS $$
BEGIN
    IF OLD.was_late AND NOT NEW.was_late THEN
        RAISE EXCEPTION 'An installment that was late cannot be marked as never late';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_was_late_sticky
BEFORE UPDATE ON installments
FOR EACH ROW EXECUTE FUNCTION mf_was_late_sticky();
"""

DROP_TRIGGER = """
DROP TRIGGER IF EXISTS trg_was_late_sticky ON installments;
DROP FUNCTION IF EXISTS mf_was_late_sticky();
"""


class Migration(migrations.Migration):

    dependencies = [
        ('loans', '0004_product_translations'),
    ]

    operations = [
        migrations.AddField(
            model_name='installment',
            name='was_late',
            field=models.BooleanField(default=False),
        ),
        migrations.RunSQL(BACKFILL, migrations.RunSQL.noop),
        migrations.RunSQL(TRIGGER, DROP_TRIGGER),
    ]
