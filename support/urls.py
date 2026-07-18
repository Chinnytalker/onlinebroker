"""Support widget endpoints."""

from django.urls import path

from . import views

app_name = 'support'

urlpatterns = [
    path('thread/', views.thread_json, name='thread'),
    path('send/', views.send_message, name='send'),
]
