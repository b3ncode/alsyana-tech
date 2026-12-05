from django.conf import settings
from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return self.name


class Device(models.Model):
    # Protect repair history from accidental cascading deletion.
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="devices"
    )
    brand = models.CharField(max_length=80)
    model = models.CharField(max_length=120)
    serial_number = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return f"{self.brand} {self.model} (#{self.pk})"


class RepairTicket(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "تم الاستلام", "تم الاستلام"
        CHECKING = "جاري الفحص", "جاري الفحص"
        WAITING_PARTS = "في انتظار قطع غيار", "في انتظار قطع غيار"
        READY = "جاهز للتسليم", "جاهز للتسليم"
        DELIVERED = "تم التسليم", "تم التسليم"

    device = models.ForeignKey(
        Device, on_delete=models.PROTECT, related_name="tickets"
    )
    reported_issue = models.TextField()
    technician_notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.RECEIVED,
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="repair_tickets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Ticket #{self.pk} - {self.get_status_display()}"


class Invoice(models.Model):
    ticket = models.OneToOneField(
        RepairTicket, on_delete=models.PROTECT, related_name="invoice"
    )
    labor_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    parts_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total(self):
        return self.labor_cost + self.parts_cost

    def __str__(self):
        return f"Invoice #{self.pk} for ticket #{self.ticket_id}"
