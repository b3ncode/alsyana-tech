from .models import Customer, Invoice, RepairTicket
from .models import Customer, Device, Invoice, RepairTicket
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
from django.db.models import Q
from django.db.models.deletion import ProtectedError

from .forms import CustomerForm, DeviceForm, InvoiceForm, TicketForm, TicketStatusForm
from .models import Customer, Invoice, RepairTicket


def ticket_list(request):
    tickets = RepairTicket.objects.select_related("device__customer", "invoice")
    rows = [(t, TicketStatusForm(instance=t)) for t in tickets]
    return render(request, "rt_ticket_list.html", {"rows": rows})


def ticket_add(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("ticket_list")
    else:
        form = TicketForm()
    return render(request, "rt_ticket_add.html", {"form": form})


def ticket_status(request, ticket_id):
    ticket = get_object_or_404(RepairTicket, id=ticket_id)
    if request.method == "POST":
        form = TicketStatusForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
    return redirect("ticket_list")


def invoice_add(request, ticket_id):
    ticket = get_object_or_404(RepairTicket, id=ticket_id)
    if hasattr(ticket, "invoice"):
        return redirect("invoice_print", invoice_id=ticket.invoice.id)
    if request.method == "POST":
        form = InvoiceForm(request.POST)
        if form.is_valid():
            invoice = form.save(commit=False)
            invoice.ticket = ticket
            invoice.save()
            return redirect("invoice_print", invoice_id=invoice.id)
    else:
        form = InvoiceForm()
    return render(request, "rt_invoice_form.html", {"form": form, "ticket": ticket})


def invoice_print(request, invoice_id):
    invoice = get_object_or_404(
        Invoice.objects.select_related("ticket__device__customer"), id=invoice_id
    )
    return render(request, "rt_invoice_print.html", {"invoice": invoice})


def customer_add(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save()
            return redirect("/device/add/?customer=%d" % customer.id)
    else:
        form = CustomerForm()
    return render(request, "rt_customer_add.html", {"form": form})
def device_edit(request, device_id):
    device = get_object_or_404(Device, id=device_id)
    if request.method == "POST":
        form = DeviceForm(request.POST, instance=device)
        if form.is_valid():
            form.save()
            return redirect("customer_list")
    else:
        form = DeviceForm(instance=device)
    return render(request, "rt_device_add.html", {"form": form})

def device_add(request):
    if request.method == "POST":
        form = DeviceForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("ticket_add")
    else:
        form = DeviceForm(initial={"customer": request.GET.get("customer")})
    return render(request, "rt_device_add.html", {"form": form})

def customer_list(request):
    q = request.GET.get("q", "").strip()
    customers = Customer.objects.all().order_by("name")
    if q:
        customers = customers.filter(Q(name__icontains=q) | Q(phone__icontains=q))
    return render(request, "rt_customers.html", {"customers": customers, "q": q})


def _blocked(request, what):
    return render(request, "rt_blocked.html", {"what": what})


def ticket_delete(request, ticket_id):
    ticket = get_object_or_404(RepairTicket, id=ticket_id)
    if request.method == "POST":
        Invoice.objects.filter(ticket=ticket).delete()
        ticket.delete()
    return redirect("ticket_list")


def customer_delete(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)
    if request.method == "POST":
        try:
            customer.delete()
        except ProtectedError:
            return _blocked(request, "العميل (عنده أجهزة أو طلبات مسجلة)")
    return redirect("customer_list")
def device_delete(request, device_id):
    device = get_object_or_404(Device, id=device_id)
    if request.method == "POST":
        try:
            device.delete()
        except ProtectedError:
            return _blocked(request, "الجهاز (عنده طلبات صيانة مسجلة)")
    return redirect("customer_list")

User = get_user_model()

LABELS = {
    "username": "اسم المستخدم",
    "password1": "كلمة المرور",
    "password2": "تأكيد كلمة المرور",
    "new_password1": "كلمة المرور الجديدة",
    "new_password2": "تأكيد كلمة المرور الجديدة",
}


def _arabic(form):
    for name, field in form.fields.items():
        field.label = LABELS.get(name, field.label)
        field.help_text = ""
    return form
admin_only = user_passes_test(lambda u: u.is_superuser, login_url="/")


@admin_only
def user_list(request):
    return render(request, "rt_users.html", {"users": User.objects.order_by("username")})


@admin_only
def user_add(request):
    if request.method == "POST":
        form = _arabic(UserCreationForm(request.POST))
        if form.is_valid():
            form.save()
            return redirect("user_list")
    else:
        form = _arabic(UserCreationForm())
    return render(request, "rt_user_form.html", {"form": form, "title": "مستخدم جديد", "target": None})


@admin_only
def user_password(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if request.method == "POST":
        form = _arabic(SetPasswordForm(target, request.POST))
        if form.is_valid():
            form.save()
            return redirect("user_list")
    else:
        form = _arabic(SetPasswordForm(target))
    return render(request, "rt_user_form.html", {"form": form, "title": "إعادة تعيين كلمة المرور", "target": target})
