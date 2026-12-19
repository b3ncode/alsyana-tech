from django import forms

from .models import Customer, Device, Invoice, RepairTicket


def _normalize_phone(phone):
    phone = (phone or "").strip().replace(" ", "").replace("-", "")
    if not phone:
        return ""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if phone.startswith("+"):
        normalized = "+" + digits
    elif digits.startswith("966") and len(digits) == 12:
        normalized = "+" + digits
    elif digits.startswith("249") and len(digits) == 12:
        normalized = "+" + digits
    elif digits.startswith("05") and len(digits) == 10:
        normalized = "+966" + digits[1:]
    elif digits.startswith(("09", "01")) and len(digits) == 10:
        normalized = "+249" + digits[1:]
    else:
        raise forms.ValidationError(
            "رقم الجوال غير صحيح. اكتبو سعودي 05xxxxxxxx أو سوداني 09xxxxxxxx أو بالصيغة الدولية +966 / +249."
        )
    if normalized.startswith("+966") and len(normalized) != 13:
        raise forms.ValidationError("الرقم السعودي لازم يكون +966 وبعدو 9 أرقام.")
    if normalized.startswith("+249") and len(normalized) != 13:
        raise forms.ValidationError("الرقم السوداني لازم يكون +249 وبعدو 9 أرقام.")
    if not normalized.startswith(("+966", "+249")):
        raise forms.ValidationError("بنقبل الأرقام السعودية +966 والسودانية +249 بس.")
    return normalized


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


class TicketAddForm(forms.Form):
    customer_name = forms.CharField(label="اسم العميل", max_length=120)
    customer_phone = forms.CharField(label="رقم الجوال", max_length=30, required=False)
    device_brand = forms.CharField(label="ماركة الجهاز", max_length=80)
    device_model = forms.CharField(label="موديل الجهاز", max_length=80)
    serial_number = forms.CharField(label="الرقم التسلسلي", max_length=80, required=False)
    reported_issue = forms.CharField(label="المشكلة", widget=forms.Textarea)
    status = forms.ChoiceField(label="الحالة", choices=RepairTicket.Status.choices)

    def clean_customer_phone(self):
        return _normalize_phone(self.cleaned_data.get("customer_phone"))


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

    def clean_phone(self):
        phone = _normalize_phone(self.cleaned_data.get("phone"))
        if not phone:
            return phone
        duplicates = Customer.objects.exclude(phone="")
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        for customer in duplicates:
            try:
                existing = _normalize_phone(customer.phone)
            except forms.ValidationError:
                existing = customer.phone
            if existing == phone:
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