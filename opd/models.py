from django.db import models
from django.db import models

class Doctor(models.Model):
    name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.specialization})"

class Slot(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    max_capacity = models.PositiveIntegerField()
    current_allocated = models.PositiveIntegerField(default=0)
    cancellation_reason = models.TextField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("doctor", "date", "start_time")

    def __str__(self):
        return f"{self.doctor} {self.start_time}-{self.end_time}"
class Token(models.Model):

    SOURCE_CHOICES = [
        ("EMERGENCY", "Emergency"),
        ("PAID", "Paid Priority"),
        ("FOLLOW_UP", "Follow Up"),
        ("ONLINE", "Online"),
        ("WALK_IN", "Walk In"),
    ]

    STATUS_CHOICES = [
        ("REQUESTED", "Requested"),
        ("ALLOCATED", "Allocated"),
        ("WAITLISTED", "Waitlisted"),
        ("CANCELLED", "Cancelled"),
        ("NO_SHOW", "No Show"),
        ("COMPLETED", "Completed"),
    ]

    patient_id = models.CharField(max_length=50)
    slot = models.ForeignKey(Slot, on_delete=models.CASCADE)

    source = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    priority = models.IntegerField()

    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-priority", "created_at"]
class OverflowToken(models.Model):
    token = models.OneToOneField(Token, on_delete=models.CASCADE)
    slot = models.ForeignKey(Slot, on_delete=models.CASCADE)
    queued_at = models.DateTimeField(auto_now_add=True)
