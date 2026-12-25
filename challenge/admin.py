from django.contrib import admin
from .models import Challenge, Submission, Evaluation, AuditEvent, EvaluationArchive
@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("name","benchmark_version","active","closes_at")
    filter_horizontal = ("members","reviewers")
    def get_readonly_fields(self, request, obj=None):
        return ("benchmark_version",) if obj and obj.submissions.exists() else ()
class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
@admin.register(Submission)
class SubmissionAdmin(ReadOnly):
    list_display=("id","title","challenge","state","created_at")
    exclude=("artifact",)
@admin.register(Evaluation)
class EvaluationAdmin(ReadOnly):
    list_display=("submission","accuracy","created_at","published_at")
@admin.register(AuditEvent)
class AuditAdmin(ReadOnly):
    list_display=("submission","action","created_at")

@admin.register(EvaluationArchive)
class ArchiveAdmin(ReadOnly):
    list_display=("submission","accuracy","withdrawn_at")
