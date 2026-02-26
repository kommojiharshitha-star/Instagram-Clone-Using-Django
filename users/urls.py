from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('search/', views.search_users, name='search'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('send-password-reset/', views.send_password_reset_email, name='send_password_reset'),
    path('verify-email/<str:token>/', views.verify_email, name='verify_email'),
    path('<str:username>/', views.profile_view, name='profile'),
    path('<str:username>/edit/', views.edit_profile_view, name='edit_profile'),
    path('<str:username>/follow/', views.follow_toggle, name='follow_toggle'),
    path('<str:username>/followers/', views.followers_list, name='followers'),
    path('<str:username>/following/', views.following_list, name='following'),
]
