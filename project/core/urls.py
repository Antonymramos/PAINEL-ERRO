"""
URL Configuration for Basketball Analysis System
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [  # type: ignore[var-annotated]
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('', TemplateView.as_view(template_name='dashboard.html'), name='dashboard'),
]
