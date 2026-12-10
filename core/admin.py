from django.contrib import admin
from .models import AuditLog, SystemSetting
@admin.register(AuditLog)
class AuditAdmin(admin.ModelAdmin):
    list_display = ("id", "timestamp", "actor", "event", "obj")
    def has_add_permission(self, r): return False
    def has_change_permission(self, r, o=None): return False
    def has_delete_permission(self, r, o=None): return False
admin.site.register(SystemSetting)
