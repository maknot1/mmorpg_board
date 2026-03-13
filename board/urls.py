from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path('', views.ad_list, name='ad_list'),
    path('register/', views.register_view, name='register'),
    path('confirm-email/', views.confirm_email_view, name='confirm_email'),
    path('confirm-email/resend/', views.resend_verification_code_view, name='resend_verification_code'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html',
            authentication_form=LoginForm,
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('ads/create/', views.ad_create, name='ad_create'),
    path('ads/<int:pk>/', views.ad_detail, name='ad_detail'),
    path('ads/<int:pk>/edit/', views.ad_edit, name='ad_edit'),
    path('ads/<int:pk>/delete/', views.ad_delete, name='ad_delete'),
    path('ads/<int:pk>/respond/', views.add_response, name='add_response'),
    path('responses/', views.response_dashboard, name='response_dashboard'),
    path('responses/<int:pk>/accept/', views.accept_response, name='accept_response'),
    path('responses/<int:pk>/delete/', views.delete_response, name='delete_response'),
    path("upload-editor-image/", views.upload_editor_image, name="upload_editor_image"),
]
