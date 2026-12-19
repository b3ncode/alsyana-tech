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


def _normalize_phone(phone):
    phone = (phone or "").strip().replace(" ", "").replace("-", "")
    if phone.startswith("+"):
        return "+" + "".join(ch for ch in phone[1:] if ch.isdigit())
    return "".join(ch for ch in phone if ch.isdigit())


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone"]
        labels = {"name": "اسم العميل", "phone": "رقم الجوال"}

    def clean_phone(self):
        phone = _normalize_phone(self.cleaned_data.get("phone"))
        if not phone:
            return phone
        duplicates = Customer.objects.exclude(phone="")
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        for customer in duplicates:
            if _normalize_phone(customer.phone) == phone:
                raise forms.ValidationError(
                    "الرقم دا مسجل قبل كدا للعميل «%s». ابحث عنو في صفحة العملاء بدل ما تضيفو من جديد."
                    % customer.name
                )
        return phone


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