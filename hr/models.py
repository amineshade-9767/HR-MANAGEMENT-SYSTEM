from datetime import datetime
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

def choices(*a): return [(x, x) for x in a]
def money(**k): return models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], **k)

class Employee(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    department = models.CharField(max_length=50)
    designation = models.CharField(max_length=50)
    joined = models.DateField()
    salary = money()
    def __str__(self): return self.name

class Base(models.Model):
    employee = models.ForeignKey(Employee, models.CASCADE)
    class Meta:
        abstract = True
        ordering = ["-id"]

class Leave(Base):
    start = models.DateField()
    end = models.DateField()
    reason = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=choices("Pending", "Approved", "Rejected"), default="Pending")
    def clean(self):
        if self.start and self.end and self.end < self.start:
            raise ValidationError("End date cannot be before start date.")

class Attendance(Base):
    date = models.DateField()
    check_in = models.TimeField()
    check_out = models.TimeField(null=True, blank=True)
    class Meta(Base.Meta):
        constraints = [models.UniqueConstraint(fields=["employee", "date"], name="one_per_day")]
    def clean(self):
        if self.check_in and self.check_out and self.check_out < self.check_in:
            raise ValidationError("Check-out cannot be before check-in.")
    @property
    def hours(self):
        if not self.check_out: return "-"
        d = datetime.combine(self.date, self.check_out) - datetime.combine(self.date, self.check_in)
        return round(d.seconds / 3600, 2)

class Payroll(Base):
    month = models.DateField(help_text="Pick any date in the month")
    bonus = money(default=0)
    deductions = money(default=0)
    basic = money(editable=False)
    net = models.DecimalField(max_digits=11, decimal_places=2, editable=False)
    class Meta(Base.Meta):
        constraints = [models.UniqueConstraint(fields=["employee", "month"], name="one_per_month")]
    def clean(self):
        if self.month: self.month = self.month.replace(day=1)
    def save(self, *a, **k):
        if self.basic is None: self.basic = self.employee.salary
        self.net = self.basic + self.bonus - self.deductions
        super().save(*a, **k)

class Review(Base):
    date = models.DateField()
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comments = models.TextField()

class Job(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField()
    is_open = models.BooleanField(default=True)
    def __str__(self): return self.title

class Applicant(models.Model):
    job = models.ForeignKey(Job, models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    stage = models.CharField(max_length=10, choices=choices("Applied", "Interview", "Hired", "Rejected"), default="Applied")
