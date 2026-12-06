from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.urls import path

from . import views


urlpatterns = [
    path("", login_required(views.ticket_list, login_url="/login/"), name="ticket_list"),
    path("add/", login_required(views.ticket_add, login_url="/login/"), name="ticket_add"),
    path("ticket/<int:ticket_id>/status/", login_required(views.ticket_status, login_url="/login/"), name="ticket_status"),
    path("ticket/<int:ticket_id>/invoice/", login_required(views.invoice_add, login_url="/login/"), name="invoice_add"),
    path("invoice/<int:invoice_id>/", login_required(views.invoice_print, login_url="/login/"), name="invoice_print"),
    path("customer/add/", login_required(views.customer_add, login_url="/login/"), name="customer_add"),
    path("device/add/", login_required(views.device_add, login_url="/login/"), name="device_add"),
    path("device/<int:device_id>/edit/", login_required(views.device_edit, login_url="/login/"), name="device_edit"),
    path("device/<int:device_id>/delete/", login_required(views.device_delete, login_url="/login/"), name="device_delete"),
    path("customers/", login_required(views.customer_list, login_url="/login/"), name="customer_list"),
    path("ticket/<int:ticket_id>/delete/", login_required(views.ticket_delete, login_url="/login/"), name="ticket_delete"),
    path("customer/<int:customer_id>/delete/", login_required(views.customer_delete, login_url="/login/"), name="customer_delete"),
    path("login/", auth_views.LoginView.as_view(template_name="rt_login.html", next_page="/", redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="/login/"), name="logout"),
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_add, name="user_add"),
    path("users/<int:user_id>/password/", views.user_password, name="user_password"),
    path("chat/", views.admin_chat, name="admin_chat"),
    
]



