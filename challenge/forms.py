import zipfile, stat
from pathlib import PurePosixPath
from django import forms
from django.conf import settings
from .models import Submission, Evaluation
MAX_BYTES = 10*1024*1024
class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["title","description","artifact"]
    @property
    def artifact_max_mib(self):
        return getattr(settings, 'ARTIFACT_MAX_BYTES', MAX_BYTES) // (1024*1024)
    def clean_artifact(self):
        f = self.cleaned_data["artifact"]
        if not f.name.lower().endswith(".zip") or f.size > getattr(settings, 'ARTIFACT_MAX_BYTES', MAX_BYTES) or f.size < 4:
            raise forms.ValidationError(f"Upload a ZIP from 4 bytes to {self.artifact_max_mib} MiB.")
        signature = f.read(4); f.seek(0)
        if signature not in (b"PK\x03\x04",b"PK\x05\x06"):
            raise forms.ValidationError("File does not have a ZIP signature.")
        # Inspect bounded central-directory metadata only; never extract or execute.
        try:
            with zipfile.ZipFile(f) as z:
                entries=z.infolist()
                if not entries or len(entries)>1000 or sum(i.file_size for i in entries)>100*1024*1024:
                    raise forms.ValidationError("Archive entry or expanded-size limit exceeded.")
                names=set()
                for i in entries:
                    n=i.filename.replace("\\","/")
                    path=PurePosixPath(n)
                    if path.is_absolute() or ".." in path.parts or ":" in n or n in names or stat.S_ISLNK(i.external_attr >> 16) or i.flag_bits & 1:
                        raise forms.ValidationError("Unsafe, duplicate or encrypted archive entries are not supported.")
                    names.add(n)
        except (zipfile.BadZipFile, UnicodeError, ValueError, NotImplementedError):
            raise forms.ValidationError("Invalid ZIP central directory.")
        finally:
            f.seek(0)
        # Opaque storage only: never extract or execute untrusted files.
        return f
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ["accuracy","latency_ms","memory_mb","provenance","notes"]
class RejectForm(forms.Form):
    reason = forms.CharField(max_length=240, widget=forms.Textarea)
