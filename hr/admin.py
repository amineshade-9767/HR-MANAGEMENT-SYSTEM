from django.contrib import admin
from . import models as m
admin.site.register([m.Employee, m.Leave, m.Attendance, m.Payroll, m.Review, m.Job, m.Applicant])
