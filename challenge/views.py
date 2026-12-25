import hashlib, logging
from django.contrib.auth.decorators import login_required
from django.db import transaction, connection
from django.db.models import Q, Exists, OuterRef
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from .models import Challenge, Submission, Evaluation, EvaluationArchive, AuditEvent
from .forms import SubmissionForm, ReviewForm, RejectForm
log = logging.getLogger("challenge")
def challenges(user):
    return Challenge.objects.filter(Q(members=user)|Q(reviewers=user)).distinct().annotate(can_submit=Exists(Challenge.members.through.objects.filter(challenge_id=OuterRef("pk"),user_id=user.pk)))
def is_reviewer(user, challenge):
    return challenge.reviewers.filter(pk=user.pk).exists()
def visible(user):
    return Submission.objects.filter(Q(owner=user,challenge__members=user)|Q(challenge__reviewers=user)).distinct()
def log_event(submission, actor, action, detail=""):
    AuditEvent.objects.create(submission=submission,actor=actor,action=action,detail=detail)
    log.info("workflow action=%s submission=%s",action,submission.pk)
@require_GET
def live(request):
    return JsonResponse({"status":"ok"})
@require_GET
def ready(request):
    try:
        with connection.cursor() as cursor: cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status":"unavailable"},status=503)
    return JsonResponse({"status":"ready"})
@login_required
@require_GET
def home(request):
    return render(request,"challenge/home.html",{"challenges":challenges(request.user),"submissions":visible(request.user).order_by("-created_at")[:50]})
@login_required
@require_http_methods(["GET","POST"])
def submit(request, pk):
    c = get_object_or_404(challenges(request.user),pk=pk,members=request.user)
    form = SubmissionForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        artifact = form.cleaned_data["artifact"]
        digest = hashlib.sha256()
        for chunk in artifact.chunks(): digest.update(chunk)
        artifact.seek(0)
        # Serializes deadline and per-challenge quota checks on PostgreSQL.
        with transaction.atomic():
            c = get_object_or_404(Challenge.objects.select_for_update(), pk=pk)
            if not c.members.filter(pk=request.user.pk).exists(): raise Http404
            if not c.active or c.closes_at <= timezone.now():
                form.add_error(None,"Challenge is closed.")
            elif c.submissions.filter(owner=request.user).count() >= 20:
                form.add_error(None,"Submission limit reached (20 per challenge).")
            elif c.submissions.filter(owner=request.user,sha256=digest.hexdigest()).exists():
                form.add_error("artifact","This exact artifact has already been submitted.")
            else:
                s = form.save(commit=False)
                s.owner=request.user; s.challenge=c; s.benchmark_version=c.benchmark_version
                s.sha256=digest.hexdigest(); s.size_bytes=artifact.size
                try:
                    with transaction.atomic(): 
                        s.save()
                        log_event(s,request.user,"submitted")
                except Exception:
                    if s.artifact._committed:
                        s.artifact.storage.delete(s.artifact.name)
                    raise
                return redirect("detail",pk=s.pk)
    return render(request,"challenge/submit.html",{"form":form,"challenge":c})
@login_required
@require_GET
def detail(request, pk):
    s = get_object_or_404(visible(request.user).select_related("challenge","owner","evaluation"),pk=pk)
    return render(request,"challenge/detail.html",{"s":s,"reviewer":is_reviewer(request.user,s.challenge) and request.user!=s.owner,
                 "review_form":ReviewForm(),"reject_form":RejectForm()})
@login_required
@require_GET
def download(request,pk):
    s = get_object_or_404(visible(request.user),pk=pk)
    if s.owner != request.user and not is_reviewer(request.user,s.challenge): raise Http404
    try: f = s.artifact.open("rb")
    except FileNotFoundError: raise Http404
    response = FileResponse(f,as_attachment=True,filename=f"submission-{s.id}.zip",content_type="application/octet-stream")
    response["Cache-Control"]="private, no-store"
    return response
@login_required
@require_POST
def decision(request,pk,action):
    with transaction.atomic():
        s = get_object_or_404(Submission.objects.select_for_update().select_related("challenge"),pk=pk)
        if not is_reviewer(request.user,s.challenge) or request.user == s.owner: raise Http404
        if action=="review" and s.state==Submission.State.PENDING:
            form=ReviewForm(request.POST)
            if not form.is_valid(): return render(request,"challenge/detail.html",{"s":s,"reviewer":True,"review_form":form,"reject_form":RejectForm()},status=400)
            result=form.save(commit=False); result.submission=s; result.reviewer=request.user; result.save()
            s.state=Submission.State.REVIEWED
        elif action=="publish" and s.state==Submission.State.REVIEWED:
            e=s.evaluation; e.published_at=timezone.now(); e.save(update_fields=["published_at"])
            s.state=Submission.State.PUBLISHED
        elif action=="withdraw" and s.state in (Submission.State.REVIEWED,Submission.State.PUBLISHED):
            form=RejectForm(request.POST)
            if not form.is_valid(): return render(request,"challenge/detail.html",{"s":s,"reviewer":True,"reject_form":form,"review_form":ReviewForm()},status=400)
            e=s.evaluation
            EvaluationArchive.objects.create(submission=s,reviewer=e.reviewer,withdrawn_by=request.user,
                accuracy=e.accuracy,latency_ms=e.latency_ms,memory_mb=e.memory_mb,provenance=e.provenance,
                notes=e.notes,evaluated_at=e.created_at,published_at=e.published_at,reason=form.cleaned_data["reason"])
            e.delete()
            s.state=Submission.State.PENDING
        elif action=="reject" and s.state==Submission.State.PENDING:
            form=RejectForm(request.POST)
            if not form.is_valid(): return render(request,"challenge/detail.html",{"s":s,"reviewer":True,"reject_form":form,"review_form":ReviewForm()},status=400)
            s.state=Submission.State.REJECTED
        else: return JsonResponse({"error":"Invalid transition"},status=409)
        s.save(update_fields=["state"])
        log_event(s,request.user,action,form.cleaned_data["reason"] if action in ("reject","withdraw") else "")
    return redirect("detail",pk=s.pk)
def ranked(c):
    return c.submissions.filter(state=Submission.State.PUBLISHED,benchmark_version=c.benchmark_version,
        evaluation__published_at__isnull=False).select_related("evaluation").order_by("-evaluation__accuracy","evaluation__latency_ms","evaluation__memory_mb","created_at","id")[:100]
@login_required
@require_GET
def leaderboard(request,pk):
    c=get_object_or_404(challenges(request.user),pk=pk)
    return render(request,"challenge/leaderboard.html",{"challenge":c,"rows":ranked(c)})
@login_required
@require_GET
def leaderboard_api(request,pk):
    c=get_object_or_404(challenges(request.user),pk=pk)
    return JsonResponse({"benchmark":c.benchmark_version,"results":[{"rank":i,"title":s.title,"accuracy":str(s.evaluation.accuracy),"latency_ms":str(s.evaluation.latency_ms),"memory_mb":str(s.evaluation.memory_mb)} for i,s in enumerate(ranked(c),1)]})
