from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('register', views.register, name='register'),
    path('queue details', views.view_queue, name='queue details'),
    path('otp/<str:phoneNumber>/', views.otp, name='otp'),
    path('login', views.login, name='login'),
    path('employee', views.employee, name='employee'),
    path('logout', views.logout, name='logout'),
    path('selectCounter', views.selectCounter, name='selectCounter'),
    path('technician/', views.technician_panel, name='technician_panel'),
    path('call/<int:order_id>/', views.call_customer, name='call_customer'),
    path('finish/<int:order_id>/', views.finish_delivery, name='finish_delivery'),
    # API y pantalla pública
    path('api/cola/', views.api_cola_estado, name='api_cola_estado'),
    path('pantalla/', views.pantalla_publica, name='pantalla_publica'),
    # Dashboard administrativo
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('api/dashboard-stats/', views.api_dashboard_stats, name='api_dashboard_stats'),
]