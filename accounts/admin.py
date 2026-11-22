
from django.contrib import admin
from .models import Child, ParentSecurity, ChildPreferences


@admin.register(Child)
class ChildAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'level', 'created_at')
    search_fields = ('name', 'parent__username')
    list_filter = ('level',)


@admin.register(ParentSecurity)
class ParentSecurityAdmin(admin.ModelAdmin):
    list_display = ('parent', 'created_at')
    search_fields = ('parent__username',)


@admin.register(ChildPreferences)
class ChildPreferencesAdmin(admin.ModelAdmin):
    list_display = (
        'child',
        'theme',
        'dark_mode',
        'font_family',
        'font_size',
        'narration_volume',
        'updated_at',
    )
    list_filter = ('theme', 'dark_mode', 'font_family', 'font_size')
    search_fields = ('child__name', 'child__parent__username')
