from django import forms
from .models import Incident, Outcome


class IncidentForm(forms.ModelForm):
    indicators_text = forms.CharField(required=False, label="Extra indicators (comma separated)")

    class Meta:
        model = Incident
        fields = ["title", "incident_type", "source", "severity", "description", "src_ip",
                  "asset_criticality", "user_role", "environment", "business_hours"]

    def save(self, commit=True):
        obj = super().save(commit=False)
        extra = [x.strip() for x in self.cleaned_data.get("indicators_text", "").split(",") if x.strip()]
        obj.indicators = extra
        if commit:
            obj.save()
        return obj


class CloseForm(forms.ModelForm):
    prevention_step = forms.CharField(label="Prevention step (required)")
    prevention_owner = forms.CharField()
    prevention_due = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    class Meta:
        model = Outcome
        fields = ["verdict", "actions_taken", "time_to_resolve_min", "good_outcome",
                  "analyst_notes", "root_cause"]


class RecFeedbackForm(forms.Form):
    accepted = forms.BooleanField(required=False)
    helpful = forms.NullBooleanField(required=False)
