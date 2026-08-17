# core/admin.py

from django.contrib import admin
from .models import UserObject, ObjectSystem

@admin.register(UserObject)
class UserObjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_global', 'user', 'status', 'current_power', 'created_at']
    list_filter = ['is_global', 'status']
    search_fields = ['name']
    
    # Admin qo'shganda avtomatik is_global=True bo'lsin
    def save_model(self, request, obj, form, change):
        if not change:  # Yangi obyekt
            obj.is_global = True
            obj.user = None
        super().save_model(request, obj, form, change)

@admin.register(ObjectSystem)
class ObjectSystemAdmin(admin.ModelAdmin):
    list_display = ['name', 'object', 'system_type', 'status', 'current_power']
    list_filter = ['system_type', 'status']
    search_fields = ['name', 'object__name']