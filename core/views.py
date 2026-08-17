# core/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, get_user_model
from django.contrib import messages
from django import forms
import json
from .models import UserObject, ObjectSystem
from .ml_utils import MLModelLoader

User = get_user_model()

# ============================================
# CUSTOM REGISTRATION FORM
# ============================================

class CustomUserCreationForm(forms.Form):
    """Custom registration form - Django 6.0 uchun"""
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-green-500',
            'placeholder': 'Foydalanuvchi nomi'
        })
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-green-500',
            'placeholder': 'Parol'
        })
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-green-500',
            'placeholder': 'Parolni tasdiqlash'
        })
    )
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Bu foydalanuvchi nomi band.")
        return username
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Parollar mos kelmadi!")
        
        return cleaned_data
    
    def save(self):
        username = self.cleaned_data['username']
        password = self.cleaned_data['password1']
        user = User.objects.create_user(username=username, password=password)
        return user

# ============================================
# AUTH VIEWS
# ============================================

def register(request):
    """Ro'yxatdan o'tish"""
    if request.user.is_authenticated:
        return redirect('objects_list')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Muvaffaqiyatli ro'yxatdan o'tdingiz!")
            return redirect('objects_list')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'register.html', {'form': form})

# ============================================
# HELPER FUNCTION - Check if user is admin
# ============================================

def is_admin_user(user):
    """Check if user is 'energo' or superuser"""
    return user.username == 'energo' or user.is_superuser or user.is_staff

# ============================================
# MAIN VIEW - BARCHA GLOBAL OBYEKTLAR
# ============================================

@login_required
def objects_list(request):
    """
    Asosiy sahifa - barcha global obyektlarni ko'rsatadi
    """
    # Barcha global obyektlarni olish
    objects = UserObject.objects.filter(is_global=True).prefetch_related('systems')
    
    # Agar obyektlar bo'lsa
    if objects.exists():
        first_system = objects[0].systems.first()
        if first_system:
            return redirect(f'/object/{objects[0].id}/?system={first_system.id}')
    
    # Agar obyekt yo'q bo'lsa
    context = {
        'objects': objects,
        'active_system': None,
        'current_object': None,
        'table_data': [],
        'chart_data': json.dumps([]),
        'accuracy_chart_data': json.dumps({}),
        'avg_accuracy': 0,
        'current_model': 'adam',
        'is_admin': is_admin_user(request.user),  # Admin huquqini tekshirish
    }
    
    return render(request, 'object_detail.html', context)

# ============================================
# OBJECT DETAIL VIEW
# ============================================

@login_required
def object_detail(request, object_id):
    """Obyekt detail sahifasi"""
    current_object = get_object_or_404(UserObject, id=object_id, is_global=True)
    objects = UserObject.objects.filter(is_global=True).prefetch_related('systems')
    
    system_id = request.GET.get('system')
    active_system = None
    table_data = []
    chart_data = []
    accuracy_chart_data = {}
    avg_accuracy = 0
    
    if system_id:
        active_system = get_object_or_404(ObjectSystem, id=system_id, object=current_object)
        
        model_type = request.GET.get('model', 'adam')
        
        print(f"\n{'#'*80}")
        print(f"🚀 YANGI SO'ROV")
        print(f"📦 Obyekt: {current_object.name}")
        print(f"⚙️  Tizim: {active_system.name} (type: {active_system.system_type})")
        print(f"🤖 Model: {model_type}")
        print(f"👤 User: {request.user.username} (Admin: {is_admin_user(request.user)})")
        print(f"{'#'*80}")
        
        ml_loader = MLModelLoader(
            system_type=active_system.system_type,
            model_type=model_type
        )
        
        table_data = ml_loader.get_table_data(active_system.columns)
        chart_data = ml_loader.get_chart_data(active_system.columns)
        accuracy_chart_data = ml_loader.get_accuracy_chart(active_system.columns)
        avg_accuracy = ml_loader.get_avg_accuracy(active_system.columns)
        
        chart_data_json = json.dumps(chart_data)
        accuracy_chart_json = json.dumps(accuracy_chart_data)
        
        print(f"\n{'#'*80}")
        print(f"✅ SO'ROV TUGADI")
        print(f"{'#'*80}\n")
    
    context = {
        'objects': objects,
        'current_object': current_object,
        'active_system': active_system,
        'table_data': table_data,
        'chart_data': chart_data_json if 'chart_data_json' in locals() else '[]',
        'accuracy_chart_data': accuracy_chart_json if 'accuracy_chart_json' in locals() else '{}',
        'avg_accuracy': avg_accuracy,
        'current_model': request.GET.get('model', 'adam'),
        'is_admin': is_admin_user(request.user),  # Admin huquqini tekshirish
    }
    
    return render(request, 'object_detail.html', context)

# ============================================
# CREATE OBJECT - energo user uchun
# ============================================

@login_required
def create_object(request):
    """Yangi obyekt yaratish - faqat energo user yoki superuser"""
    
    # Faqat energo yoki admin
    if not is_admin_user(request.user):
        messages.error(request, "❌ Sizda obyekt yaratish huquqi yo'q!")
        return redirect('objects_list')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        icon = request.POST.get('icon', 'zap')
        
        # Global obyekt yaratish
        obj = UserObject.objects.create(
            user=None,  # Global obyekt
            name=name,
            icon=icon,
            current_power=0,
            is_global=True
        )
        
        # Default 6 ta tizim yaratish
        default_systems = [
            {
                'name': 'Quyosh Elektr Taminoti',
                'type': 'solar',
                'icon': 'sun',
                'columns': ["QETM_Tok", "QETM_Kuchlanish", "QETM_Radiatsiya", 
                           "QETM_Chang", "QETM_Harorat", "QETM_Quvvat", "QETM_Holati"],
                'power': 2750
            },
            {
                'name': 'Shamol Elektr Taminoti',
                'type': 'wind',
                'icon': 'wind',
                'columns': ["SHETM_Tok", "SHETM_Kuchlanish", "SHETM_Shamol_tezligi", 
                           "SHETM_Shamol_yo'nalishi", "SHETM_Quvvat", "SHETM_Holati"],
                'power': 1850
            },
            {
                'name': 'Akumlator Batareyasi',
                'type': 'battery',
                'icon': 'battery-charging',
                'columns': ["AB_Tok", "AB_Kuchlanish", "AB_Quvvat", 
                           "AB_ZaryadMiqdori", "AB_Holati"],
                'power': 5000
            },
            {
                'name': 'Markazlashgan Elektr Taminoti',
                'type': 'mini',
                'icon': 'plug-zap',
                'columns': ["METM_Tok", "METM_Kuchlanish", "METM_Chastota", 
                           "METM_Quvvat", "METM_Holati"],
                'power': 450
            },
            {
                'name': 'Dizel Generatori',
                'type': 'diesel',
                'icon': 'fuel',
                'columns': ["DG_Tok", "DG_Kuchlanish", "DG_Yoqilgi_miqdori", 
                           "DG_Quvvat", "DG_Holati"],
                'power': 0
            },
            {
                'name': 'Yuklanma',
                'type': 'load',
                'icon': 'plug',
                'columns': ["Yuklanma_Tok", "Yuklanma_Kuchlanish", "Yuklanma_Quvvat", 
                           "Yuklanma_Reaktiv", "Yuklanma_Holati"],
                'power': 4100
            }
        ]
        
        for sys_data in default_systems:
            ObjectSystem.objects.create(
                object=obj,
                name=sys_data['name'],
                system_type=sys_data['type'],
                icon=sys_data['icon'],
                columns=sys_data['columns'],
                current_power=sys_data['power']
            )
        
        first_system = obj.systems.first()
        messages.success(request, f"✅ '{name}' obyekti muvaffaqiyatli yaratildi! Barcha foydalanuvchilar uchun ko'rinadi.")
        
        if first_system:
            return redirect(f'/object/{obj.id}/?system={first_system.id}')
        return redirect('objects_list')
    
    return redirect('objects_list')

# ============================================
# DELETE OBJECT - energo user uchun
# ============================================

@login_required
def delete_object(request, object_id):
    """Obyektni o'chirish - faqat energo yoki admin"""
    
    if not is_admin_user(request.user):
        messages.error(request, "❌ Sizda obyekt o'chirish huquqi yo'q!")
        return redirect('objects_list')
    
    obj = get_object_or_404(UserObject, id=object_id, is_global=True)
    name = obj.name
    obj.delete()
    messages.success(request, f"🗑️ '{name}' obyekti o'chirildi!")
    return redirect('objects_list')