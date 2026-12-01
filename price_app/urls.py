
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    path('verify-otp/', views.verify_otp_view, name='verify_otp'),
    path('resend-otp/', views.resend_otp, name='resend_otp'),

    path('google/otp/', views.google_otp_start, name='google_otp_start'),

    path('predict/', views.predict, name='predict'),
    path('history/', views.prediction_history, name='prediction_history'),
]
