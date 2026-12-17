from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import path, reverse_lazy
from django.views.generic import RedirectView

from . import views


def admin_write(view):
    # الزائر التجريبي يطّلع على كل شيء،
    # لكن الإضافة والتعديل والحذف وتغيير الحالة للمشرف فقط.
    @login_required(login_url="/login/")
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.warning(
                request,
                "هذه نسخة عرض فقط: الزائر يمكنه الاطلاع، لكن لا يمكنه الإضافة أو التعديل أو الحذف.",
            )
            return redirect("/")
        return view(request, *args, **kwargs)
    return wrapper


urlpatterns = [
    path("", login_required(views.ticket_list, login_url="/login/"), name="ticket_list"),
    path("add/", admin_write(views.ticket_add), name="ticket_add"),
    path("ticket/<int:ticket_id>/status/", admin_write(views.ticket_status), name="ticket_status"),
    path("ticket/<int:ticket_id>/invoice/", admin_write(views.invoice_add), name="invoice_add"),
    path("invoice/<int:invoice_id>/", login_required(views.invoice_print, login_url="/login/"), name="invoice_print"),
    path("notifications/", login_required(views.notifications_feed, login_url="/login/"), name="notifications_feed"),
    path("customer/add/", admin_write(views.customer_add), name="customer_add"),
    path("device/add/", admin_write(views.device_add), name="device_add"),
    path("device/<int:device_id>/edit/", admin_write(views.device_edit), name="device_edit"),
    path("device/<int:device_id>/delete/", admin_write(views.device_delete), name="device_delete"),
    path("customers/", login_required(views.customer_list, login_url="/login/"), name="customer_list"),
    path("ticket/<int:ticket_id>/delete/", admin_write(views.ticket_delete), name="ticket_delete"),
    path("customer/<int:customer_id>/delete/", admin_write(views.customer_delete), name="customer_delete"),
    path("login/", auth_views.LoginView.as_view(template_name="rt_login.html", next_page="/", redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="/login/"), name="logout"),
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_add, name="user_add"),
    path("users/<int:user_id>/password/", views.user_password, name="user_password"),
    path("chat/", views.admin_chat, name="admin_chat"),
    path("faq/", views.faq_chat, name="faq_chat"),
    path("about/", views.about, name="about"),
    # روابط قديمة؛ نحوّلها للصفحات الحالية بدل 404
    path("assistant/", RedirectView.as_view(url=reverse_lazy("faq_chat"), permanent=True)),
    path("about-developer/", RedirectView.as_view(url=reverse_lazy("about"), permanent=True)),
]