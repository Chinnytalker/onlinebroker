"""URL routes for authentication and profile."""

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.EmailLoginView.as_view(), name='login'),
    path('logout/', views.AppLogoutView.as_view(), name='logout'),
    path('profile/', views.profile, name='profile'),
    path('preferences/', views.set_preferences, name='set_preferences'),
]
