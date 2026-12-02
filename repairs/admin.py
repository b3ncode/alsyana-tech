from django.contrib import admin
from .models import Customer, Device, RepairTicket


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "phone")
    search_fields = ("name", "phone")


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "brand", "model", "customer")
    search_fields = ("brand", "model", "serial_number", "customer__name")
    autocomplete_fields = ("customer",)


@admin.register(RepairTicket)
class RepairTicketAdmin(admin.ModelAdmin):
    list_display = ("id", "device", "status", "assigned_to", "created_at")
    list_filter = ("status",)
    search_fields = ("=id", "device__customer__name", "reported_issue")
    autocomplete_fields = ("device", "assigned_to")
