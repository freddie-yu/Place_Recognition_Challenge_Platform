from django import forms
from .models import Submission, Evaluation
MAX_BYTES = 10*1024*1024
class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["title","description","artifact"]
    def clean_artifact(self):
        f = self.cleaned_data["artifact"]
        if not f.name.lower().endswith(".zip") or f.size > MAX_BYTES or f.size < 4:
            raise forms.ValidationError("Upload a ZIP from 4 bytes to 10 MiB.")
        signature = f.read(4); f.seek(0)
        if signature not in (b"PK\x03\x04",b"PK\x05\x06"):
            raise forms.ValidationError("File does not have a ZIP signature.")
        # Opaque storage only: never extract or execute untrusted files.
        return f
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ["accuracy","latency_ms","memory_mb","provenance","notes"]
class RejectForm(forms.Form):
    reason = forms.CharField(max_length=240, widget=forms.Textarea)
