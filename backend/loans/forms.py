from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Client, LoanProduct


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["iin", "full_name", "phone", "city", "monthly_income_kzt"]


class LoanForm(forms.Form):
    client = forms.ModelChoiceField(queryset=Client.objects.all(), label=_("Client"))
    product = forms.ModelChoiceField(
        queryset=LoanProduct.objects.filter(is_active=True), label=_("Product")
    )
    amount_kzt = forms.DecimalField(label=_("Amount (KZT)"), min_value=1, decimal_places=2)
    term_months = forms.IntegerField(label=_("Term (months)"), min_value=1, max_value=120)


class DecisionForm(forms.Form):
    comment = forms.CharField(label=_("Comment"), max_length=300, required=False)


class RestructureRequestForm(forms.Form):
    new_term_months = forms.IntegerField(
        label=_("New term (months left)"), min_value=1, max_value=60
    )
    comment = forms.CharField(label=_("Reason"), max_length=300, required=False)


class ImportForm(forms.Form):
    file = forms.FileField(label=_("Bank file (CSV)"))

    def clean_file(self):
        f = self.cleaned_data["file"]
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError(_("Please upload a .csv file."))
        return f


class ResolveForm(forms.Form):
    loan_id = forms.IntegerField(label=_("Loan number"), min_value=1)
