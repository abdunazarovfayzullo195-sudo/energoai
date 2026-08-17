# core/models.py

from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class UserObject(models.Model):
    """Foydalanuvchi obyektlari - universal model"""
    
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='user_objects',
        null=True,  # Admin yaratgan obyektlar uchun
        blank=True
    )
    name = models.CharField(max_length=200, verbose_name="Obyekt nomi")
    icon = models.CharField(max_length=50, default='zap', verbose_name="Icon nomi")
    status = models.CharField(
        max_length=20, 
        choices=[
            ('active', 'Active'),
            ('idle', 'Idle'),
            ('maintenance', 'Maintenance')
        ],
        default='active'
    )
    current_power = models.FloatField(default=0, verbose_name="Hozirgi quvvat")
    unit = models.CharField(max_length=10, default='W', verbose_name="O'lchov birligi")
    is_global = models.BooleanField(default=False, verbose_name="Global obyekt")  # Admin uchun
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Obyekt"
        verbose_name_plural = "Obyektlar"
    
    def __str__(self):
        if self.is_global:
            return f"{self.name} (Global)"
        return f"{self.name} ({self.user.username if self.user else 'No user'})"

class ObjectSystem(models.Model):
    """Obyekt ichidagi tizimlar (quyosh, shamol, batareya...)"""
    
    object = models.ForeignKey(UserObject, on_delete=models.CASCADE, related_name='systems')
    name = models.CharField(max_length=200, verbose_name="Tizim nomi")
    system_type = models.CharField(max_length=50, verbose_name="Tizim turi")
    icon = models.CharField(max_length=50, default='sun')
    status = models.CharField(max_length=20, default='active')
    current_power = models.FloatField(default=0)
    columns = models.JSONField(default=list, verbose_name="ML ustunlari")
    
    class Meta:
        ordering = ['name']
        verbose_name = "Tizim"
        verbose_name_plural = "Tizimlar"
    
    def __str__(self):
        return f"{self.object.name} - {self.name}"