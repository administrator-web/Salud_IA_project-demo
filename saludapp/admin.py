from django.contrib import admin
from .models import (
    BadgeType,
    LabReport,
    MoodEntry,
    UserBadge,
    UserMetricSnapshot,
    UserProfile,
    ConsultaChatbot,
)

# ELIMINAR esta línea duplicada: admin.site.register(UserProfile)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'edad', 'genero', 'direccion', 'fecha_registro')
    list_filter = ('genero', 'fecha_registro')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'direccion')

@admin.register(ConsultaChatbot)
class ConsultaChatbotAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'preclasificacion', 'fecha_creacion')
    list_filter = ('preclasificacion', 'fecha_creacion')
    search_fields = ('usuario__username', 'mensaje', 'respuesta')
    readonly_fields = ('fecha_creacion',)


@admin.register(UserMetricSnapshot)
class UserMetricSnapshotAdmin(admin.ModelAdmin):
    list_display = ('user', 'captured_at', 'bmi', 'hydration_liters', 'sleep_hours', 'source')
    list_filter = ('source', 'captured_at')
    search_fields = ('user__username',)


@admin.register(MoodEntry)
class MoodEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'value', 'created_at')
    list_filter = ('value',)
    search_fields = ('user__username', 'note')


@admin.register(BadgeType)
class BadgeTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'earned_at')
    list_filter = ('badge', 'earned_at')
    search_fields = ('user__username', 'badge__name')


@admin.register(LabReport)
class LabReportAdmin(admin.ModelAdmin):
    list_display = ('user', 'file', 'uploaded_at')
    list_filter = ('uploaded_at',)
    search_fields = ('user__username', 'description')