from django import forms

from .models import Customer, Device, Invoice, RepairTicket


class TicketForm(forms.ModelForm):
    device = forms.ModelChoiceField(
        queryset=Device.objects.all(), label="الجهاز", empty_label="- اختر -"
    )

    class Meta:
        model = RepairTicket
        fields = ["device", "reported_issue", "status"]
        labels = {
            "device": "الجهاز",
            "reported_issue": "المشكلة",
            "status": "الحالة",
        }


class TicketStatusForm(forms.ModelForm):
    class Meta:
        model = RepairTicket
        fields = ["status"]


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ["labor_cost", "parts_cost", "notes"]
        labels = {
            "labor_cost": "أجرة الصيانة",
            "parts_cost": "سعر القطع",
            "notes": "ملاحظات",
        }

    def clean_labor_cost(self):
        value = self.cleaned_data["labor_cost"]
        if value < 0:
            raise forms.ValidationError("المبلغ لا يكون سالباً.")
        return value

    def clean_parts_cost(self):
        value = self.cleaned_data["parts_cost"]
        if value < 0:
            raise forms.ValidationError("المبلغ لا يكون سالباً.")
        return value


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone"]
        labels = {"name": "اسم العميل", "phone": "رقم الجوال"}


class DeviceForm(forms.ModelForm):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.all(), label="العميل", empty_label="- اختر -"
    )

    class Meta:
        model = Device
        fields = ["customer", "brand", "model", "serial_number"]
        labels = {
            "customer": "العميل",
            "brand": "الماركة",
            "model": "الموديل",
            "serial_number": "الرقم التسلسلي",
        }
