from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home_redirect, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html', next_page='marketplace'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='register', http_method_names=['get', 'post']), name='logout'),
    path('marketplace/', views.marketplace, name='marketplace'),
    path('marketplace2/', views.marketplace2, name='marketplace2'),
    path('maintenance/', views.maintenance, name='maintenance'),
    path('maintenance2/', views.maintenance2, name='maintenance2'),   # advanced dashboard
    path('equipment/<int:equipment_id>/', views.equipment_detail, name='equipment_detail'),
    path('rental/<int:equipment_id>/', views.rental, name='rental'),
    path('booking/<int:equipment_id>/', views.booking, name='booking'),
    path('payment/', views.payment, name='payment'),
    path('payment/success/', views.payment_success, name='payment_success'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('redirect/', views.role_redirect, name='role_redirect'),
    path('vendor/dashboard/', views.vendor_dashboard, name='vendor_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('equipment/add/', views.add_equipment, name='add_equipment'),
    path('equipment/edit/<int:equipment_id>/', views.edit_equipment, name='edit_equipment'),
    path('equipment/delete/<int:equipment_id>/', views.delete_equipment, name='delete_equipment'),
    path('purchase/<int:equipment_id>/', views.purchase, name='purchase'),

    # Maintenance action URLs (used in advanced dashboard modals)
    path('maintenance/export/', views.export_maintenance_logs, name='export_maintenance_logs'),
    path('maintenance/log/', views.log_maintenance, name='log_maintenance'),
    path('maintenance/calibrate/', views.schedule_calibration, name='schedule_calibration'),
    path('maintenance/upload/', views.upload_document, name='upload_document'),
path('maintenance2/', views.maintenance2, name='maintenance2'),
   path('checkout/<int:booking_id>/', views.checkout_booking, name='checkout_booking'),
    # Password reset URLs
    path('password-reset/',
         auth_views.PasswordResetView.as_view(template_name='accounts/password_reset.html'),
         name='password_reset'),
    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(template_name='accounts/password_reset_done.html'),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(template_name='accounts/password_reset_confirm.html'),
         name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(template_name='accounts/password_reset_complete.html'),
         name='password_reset_complete'),
]