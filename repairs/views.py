import datetime
import json
import logging
import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
from django.db.models import Count, F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CustomerForm, DeviceForm, InvoiceForm, TicketAddForm, TicketForm, TicketStatusForm
from .models import Customer, Device, Invoice, RepairTicket

logger = logging.getLogger(__name__)

FAQ_DAILY_LIMIT = 20

FAQ_SYSTEM = (
    "أنت «مساعد الزوار» في موقع تجريبي لنظام تتبع صيانة أجهزة اللابتوب اسمه «الصيانة تك»، أعدّه المطور مشروعًا لعرض مهاراته. "
    "أجب بلغة سؤال الزائر، باختصار ووضوح. "
    "عن النظام: إدارة العملاء والأجهزة وطلبات الصيانة والفواتير، وحالات الطلب هي: تم الاستلام، جاري الفحص، في انتظار قطع غيار، جاهز للتسليم، تم التسليم. "
    "التقنيات: Python وDjango وقاعدة بيانات SQLite، وواجهة عربية بتنسيق RTL، والموقع مستضاف على PythonAnywhere، والمحادثة مدعومة بنموذج Gemini. "
    "كل البيانات في هذا الموقع تجريبية ووهمية وليست لعملاء حقيقيين. "
    "يمكنك ذكر الأرقام الإجمالية المعطاة لك فقط، ولا تخترع أرقامًا أو حقائق أخرى. "
    "لا تصل إليك أسماء العملاء أو بياناتهم؛ إذا سُئلت عنها فوضّح أنها غير متاحة في هذا العرض. "
    "عن المطور: محمد إبراهيم، مطوّر هذا النظام. حاصل على بكالوريوس تقنية المعلومات من جامعة وادي النيل – كلية العلوم والتقانة (2017)، ويعمل في صيانة الأجهزة والدعم الفني منذ 2017، ودرّس الحاسوب من 2020 إلى 2023، وأكمل ثلاث دورات سيسكو، ومن مشاريعه هذا النظام ونظام إدارة مدرسي ومحرر نصوص بـ Qt. إذا سأل الزائر عن التواصل مع المطور أو عن توظيفه فأعطه بريده: myangleee6@gmail.com. "
    "المطور يلقب بـ BenCode"
)


def _ask_gemini_faq(history):
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None, "مفتاح Gemini غير موجود. تأكد من متغير البيئة GEMINI_API_KEY ثم أعد تشغيل الخادم."
    client = genai.Client(api_key=api_key)
    contents = [
        {"role": role, "parts": [{"text": text}]} for role, text in history
    ]
    try:
        response = client.models.generate_content(
            model=CHAT_MODEL,
            contents=contents,
            config={
                "system_instruction": FAQ_SYSTEM
                + "\n\nأرقام الموقع الحالية:\n"
                + _chat_stats(),
                "temperature": 0.4,
                "max_output_tokens": 400,
            },
        )
        return response.text, None
    except Exception as exc:
        return None, "تعذر الاتصال بخدمة Gemini: %s" % exc


def faq_chat(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"error": "طلب غير صالح"}, status=400)
        message = (data.get("message") or "").strip()
        if not message:
            return JsonResponse({"error": "الرسالة فارغة"}, status=400)
        today = datetime.date.today().isoformat()
        usage = request.session.get("faq_usage") or {}
        if usage.get("day") != today:
            usage = {"day": today, "n": 0}
        if usage["n"] >= FAQ_DAILY_LIMIT:
            return JsonResponse(
                {"reply": "وصلت للحد اليومي للأسئلة في هذا العرض التجريبي. جرّب مرة ثانية بكرة!"}
            )
        history = []
        for item in (data.get("history") or [])[-10:]:
            try:
                role, text = item
            except (TypeError, ValueError):
                continue
            history.append(("user" if role == "user" else "model", str(text)[:2000]))
        history.append(("user", message[:2000]))
        reply, error = _ask_gemini_faq(history)
        if error:
            return JsonResponse({"error": error}, status=503)
        usage["n"] += 1
        request.session["faq_usage"] = usage
        return JsonResponse({"reply": reply})
    return render(request, "rt_faq.html")


# ===== المساعد الذكي (للمدير فقط) =====
CHAT_MODEL = "gemini-3.5-flash-lite"

CHAT_SYSTEM = (
    "أنت «مساعد الصيانة تك» داخل نظام لتتبع صيانة أجهزة اللابتوب، وتتحدث مع مدير النظام. "
    "أجب دائمًا بالعربية، باختصار ووضوح. "
    "حالات الطلب في النظام: تم الاستلام، جاري الفحص، في انتظار قطع غيار، جاهز للتسليم، تم التسليم. "
    "كل طلب مرتبط بجهاز وعميل، ويمكن أن تكون له فاتورة (أجور عمل + قطع غيار). "
    "الأرقام المعطاة لك (الأعداد الإجمالية، وعدد الطلبات حسب الحالة، وعدد الأجهزة حسب الماركة) ليست بيانات خاصة، اذكرها للمدير بحرية وفسّرها له. "
    "لا تخترع أرقامًا غير موجودة. "
    "لا تصل إليك أسماء العملاء أو بياناتهم؛ إذا سُئلت عنها فوضّح ذلك."
)


def _chat_stats():
    """أرقام إجمالية فقط، بدون أسماء أو أي بيانات تعرّف بالعملاء."""
    rows = (
        RepairTicket.objects.values("status")
        .annotate(n=Count("id"))
        .order_by("status")
    )
    by_status = "\n".join("- %s: %s" % (r["status"], r["n"]) for r in rows) or "لا توجد طلبات"
    brands = (
        Device.objects.values("brand")
        .annotate(n=Count("id"))
        .order_by("-n", "brand")
    )
    by_brand = "\n".join("- %s: %s" % (b["brand"], b["n"]) for b in brands) or "لا توجد أجهزة"
    return (
        "عدد العملاء: %d\n"
        "عدد الأجهزة: %d\n"
        "عدد طلبات الصيانة: %d\n"
        "الطلبات حسب الحالة:\n%s\n"
        "الأجهزة حسب النوع (الماركة):\n%s"
        % (
            Customer.objects.count(),
            Device.objects.count(),
            RepairTicket.objects.count(),
            by_status,
            by_brand,
        )
    )


def _ask_gemini(history):
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None, "مفتاح Gemini غير موجود. تأكد من متغير البيئة GEMINI_API_KEY ثم أعد تشغيل الخادم."
    client = genai.Client(api_key=api_key)
    contents = [
        {"role": role, "parts": [{"text": text}]} for role, text in history
    ]
    try:
        response = client.models.generate_content(
            model=CHAT_MODEL,
            contents=contents,
            config={
                "system_instruction": CHAT_SYSTEM
                + "\n\nأرقام النظام الحالية:\n"
                + _chat_stats(),
                "temperature": 0.4,
                "max_output_tokens": 500,
            },
        )
        return response.text, None
    except Exception:
        logger.exception("Gemini service call failed in _ask_gemini")
        return None, "تعذر الاتصال بخدمة Gemini. يرجى المحاولة لاحقًا."


admin_only = user_passes_test(lambda u: u.is_superuser, login_url="/")


@admin_only
def admin_chat(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"error": "طلب غير صالح"}, status=400)
        message = (data.get("message") or "").strip()
        if not message:
            return JsonResponse({"error": "الرسالة فارغة"}, status=400)
        history = []
        for item in (data.get("history") or [])[-10:]:
            try:
                role, text = item
            except (TypeError, ValueError):
                continue
            history.append(("user" if role == "user" else "model", str(text)[:2000]))
        history.append(("user", message[:2000]))
        reply, error = _ask_gemini(history)
        if error:
            return JsonResponse({"error": error}, status=503)
        return JsonResponse({"reply": reply})
    return render(request, "rt_chat.html")


def ticket_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    tickets = RepairTicket.objects.select_related("device__customer", "invoice")
    valid_statuses = {value for value, _label in RepairTicket.Status.choices}
    if status in valid_statuses:
        tickets = tickets.filter(status=status)
    else:
        status = ""
    if q:
        query = (
            Q(device__customer__name__icontains=q)
            | Q(device__brand__icontains=q)
            | Q(device__model__icontains=q)
            | Q(reported_issue__icontains=q)
        )
        number = q.lstrip("#").strip()
        if number.isdigit():
            query |= Q(id=int(number))
        tickets = tickets.filter(query)

    stale_limit = timezone.now() - timedelta(days=3)
    rows = []
    for t in tickets:
        t.is_stale = (
            t.status != RepairTicket.Status.DELIVERED
            and t.updated_at < stale_limit
        )
        t.stale_days = (timezone.now() - t.updated_at).days if t.is_stale else 0
        rows.append((t, TicketStatusForm(instance=t)))

    status_counts = {
        row["status"]: row["n"]
        for row in RepairTicket.objects.values("status").annotate(n=Count("id"))
    }
    stats = {
        "total_tickets": RepairTicket.objects.count(),
        "open_tickets": RepairTicket.objects.exclude(
            status=RepairTicket.Status.DELIVERED
        ).count(),
        "ready_tickets": status_counts.get(RepairTicket.Status.READY, 0),
        "delivered_tickets": status_counts.get(RepairTicket.Status.DELIVERED, 0),
        "stale_tickets": RepairTicket.objects.filter(
            updated_at__lt=stale_limit
        ).exclude(status=RepairTicket.Status.DELIVERED).count(),
        "customers": Customer.objects.count(),
        "devices": Device.objects.count(),
        "invoices_total": Invoice.objects.aggregate(
            total=Sum(F("labor_cost") + F("parts_cost"))
        )["total"] or 0,
        "by_status": [
            (label, status_counts.get(value, 0))
            for value, label in RepairTicket.Status.choices
        ],
    }
    return render(
        request,
        "rt_ticket_list.html",
        {
            "rows": rows,
            "q": q,
            "status": status,
            "statuses": RepairTicket.Status.choices,
            "stats": stats,
        },
    )
def ticket_add(request):
    if request.method == "POST":
        form = TicketAddForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            customer = None
            if data["customer_phone"]:
                customer = Customer.objects.filter(phone=data["customer_phone"]).first()
            if customer is None:
                customer = Customer.objects.create(
                    name=data["customer_name"],
                    phone=data["customer_phone"],
                )
            device = Device.objects.create(
                customer=customer,
                brand=data["device_brand"],
                model=data["device_model"],
                serial_number=data["serial_number"],
            )
            RepairTicket.objects.create(
                device=device,
                reported_issue=data["reported_issue"],
                status=data["status"],
            )
            return redirect("ticket_list")
    else:
        form = TicketAddForm(initial={
        "customer_name": request.GET.get("customer_name", ""),
        "customer_phone": request.GET.get("customer_phone", ""),})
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
            if request.POST.get("next_action") == "ticket":
                return redirect(
                    "/add/?customer_name=%s&customer_phone=%s"
                    % (customer.name, customer.phone)
                )
            return redirect("customer_list")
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


# ===== الإشعارات (داخل الموقع) =====
def _days_word(n):
    if n == 1:
        return "يوم واحد"
    if n == 2:
        return "يومين"
    if 3 <= n <= 10:
        return "%d أيام" % n
    return "%d يومًا" % n


@login_required(login_url="/login/")
def notifications_feed(request):
    """إشعارات محسوبة لحظيًا من بيانات الطلبات، بلا جداول جديدة."""
    now = timezone.now()
    items = []

    # طلبات مستلمة حديثًا (خلال ٤٨ ساعة)
    recent = RepairTicket.objects.filter(
        created_at__gte=now - timedelta(hours=48)
    ).select_related("device__customer")
    for t in recent:
        items.append({
            "id": "new-%d" % t.id,
            "type": "t-new",
            "icon": "move_to_inbox",
            "text": "طلب جديد مستلم: %s (%s) — رقم %d" % (t.device, t.device.customer.name, t.id),
            "ts": t.created_at.isoformat(),
        })

    # طلبات جاهزة للتسليم بانتظار العميل
    ready = RepairTicket.objects.filter(
        status=RepairTicket.Status.READY
    ).select_related("device__customer")
    for t in ready:
        items.append({
            "id": "ready-%d" % t.id,
            "type": "t-ready",
            "icon": "task_alt",
            "text": "جاهز للتسليم: %s (%s) — رقم %d" % (t.device, t.device.customer.name, t.id),
            "ts": t.updated_at.isoformat(),
        })

    # طلبات غير مسلَّمة بلا تحديث منذ أكثر من ٣ أيام
    stale_limit = now - timedelta(days=3)
    stale = RepairTicket.objects.filter(
        updated_at__lt=stale_limit
    ).exclude(status=RepairTicket.Status.DELIVERED)
    for t in stale:
        days = (now - t.updated_at).days
        items.append({
            "id": "stale-%d" % t.id,
            "type": "t-stale",
            "icon": "schedule",
            "text": "بدون تحديث منذ %s (الحالة: %s) — رقم %d" % (_days_word(days), t.get_status_display(), t.id),
            "ts": t.updated_at.isoformat(),
        })

    done = RepairTicket.objects.filter(status=RepairTicket.Status.DELIVERED).count()
    open_count = RepairTicket.objects.exclude(status=RepairTicket.Status.DELIVERED).count()
    return JsonResponse({"items": items, "done": done, "open": open_count})


def about(request):
    return render(request, "rt_about.html")