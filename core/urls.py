# core/urls.py

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Auth
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    
    # Objects
    path('', views.objects_list, name='objects_list'),
    path('object/<int:object_id>/', views.object_detail, name='object_detail'),
    path('object/create/', views.create_object, name='create_object'),
    path('object/<int:object_id>/delete/', views.delete_object, name='delete_object'),
]