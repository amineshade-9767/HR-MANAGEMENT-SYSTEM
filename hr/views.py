from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.forms import modelform_factory
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from rest_framework import generics, permissions, serializers
from . import models as m

PAGES = {  # slug: (model, title, table columns)
    "employees": (m.Employee, "Employees", "name email department designation salary"),
    "leaves": (m.Leave, "Leave", "employee start end reason status"),
    "attendance": (m.Attendance, "Attendance", "employee date check_in check_out hours"),
    "payroll": (m.Payroll, "Payroll", "employee month basic bonus deductions net"),
    "reviews": (m.Review, "Reviews", "employee date rating comments"),
    "jobs": (m.Job, "Jobs", "title description is_open"),
    "applicants": (m.Applicant, "Applicants", "name email job stage"),
}

def page(slug):
    if slug not in PAGES: raise Http404
    return PAGES[slug]

def me(user):
    return m.Employee.objects.filter(user=user).first()

def scoped(model, user):
    qs = model.objects.all()
    if user.is_staff or model is m.Job: return qs
    if model in (m.Employee, m.Applicant): raise PermissionDenied
    return qs.filter(employee__user=user)

@login_required
def dashboard(request):
    emp = me(request.user)
    stats = [(PAGES[s][1], scoped(PAGES[s][0], request.user).count())
             for s in (PAGES if request.user.is_staff else ["leaves", "attendance", "payroll", "reviews"])]
    chart = list(m.Employee.objects.values("department").annotate(n=Count("id"))) if request.user.is_staff else []
    return render(request, "dashboard.html", {"emp": emp, "stats": stats, "chart": chart})

@login_required
def listing(request, slug):
    model, title, cols = page(slug)
    cols = cols.split()
    rows = [(o, [getattr(o, c) for c in cols]) for o in scoped(model, request.user)]
    return render(request, "list.html", {"slug": slug, "title": title, "rows": rows,
        "heads": [c.replace("_", " ").capitalize() for c in cols],
        "can_add": request.user.is_staff or slug == "leaves"})

def widget(field, **kw):
    f = field.formfield(**kw)
    if f:
        kind = {"DateField": "date", "TimeField": "time"}.get(field.get_internal_type())
        if kind: f.widget.input_type = kind
        css = "form-check-input" if field.get_internal_type() == "BooleanField" else "form-control"
        f.widget.attrs["class"] = css
    return f

@login_required
def edit(request, slug, pk=None):
    model, title, _ = page(slug)
    staff = request.user.is_staff
    if staff:
        obj = get_object_or_404(model, pk=pk) if pk else None
        opts = {"fields": "__all__"}
    else:
        emp = me(request.user)
        if slug != "leaves" or pk or not emp: raise PermissionDenied
        obj = m.Leave(employee=emp)
        opts = {"fields": ["start", "end", "reason"]}
    Form = modelform_factory(model, formfield_callback=widget, **opts)
    form = Form(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect("list", slug)
    return render(request, "form.html", {"form": form, "title": title, "slug": slug})

@login_required
@require_POST
def delete(request, slug, pk):
    if not request.user.is_staff: raise PermissionDenied
    get_object_or_404(page(slug)[0], pk=pk).delete()
    messages.success(request, "Deleted.")
    return redirect("list", slug)

@login_required
@require_POST
def decide(request, pk, status):
    if not request.user.is_staff or status not in ("Approved", "Rejected"): raise PermissionDenied
    leave = get_object_or_404(m.Leave, pk=pk)
    leave.status = status
    leave.save()
    return redirect("list", "leaves")

@login_required
def export(request, kind):
    head = ["Employee", "Month", "Basic", "Bonus", "Deductions", "Net"]
    data = [[p.employee.name, p.month.strftime("%b %Y"), p.basic, p.bonus, p.deductions, p.net]
            for p in scoped(m.Payroll, request.user)]
    res = HttpResponse(content_type="application/pdf" if kind == "pdf" else
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    res["Content-Disposition"] = f"attachment; filename=payroll.{'pdf' if kind == 'pdf' else 'xlsx'}"
    if kind == "pdf":
        from reportlab.platypus import SimpleDocTemplate, Table
        SimpleDocTemplate(res).build([Table([head] + data, style=[("GRID", (0, 0), (-1, -1), .5, "grey")])])
    else:
        from openpyxl import Workbook
        wb = Workbook()
        for row in [head] + data: wb.active.append(row)
        wb.save(res)
    return res

class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.Employee
        fields = ["id", "name", "email", "department", "designation"]

class EmployeeAPI(generics.ListAPIView):
    queryset = m.Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAdminUser]
