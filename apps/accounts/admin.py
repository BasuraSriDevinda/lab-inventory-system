from django.contrib import admin
from .models import User, UndergraduateStudent, ResearchAssistant, Lecturer, LabInCharge, TechnicalOfficer

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display  = ['name', 'email', 'user_type', 'is_active', 'date_joined']
    list_filter   = ['user_type', 'is_active']
    search_fields = ['name', 'email']
    list_editable = ['user_type']   # ← admin can change role directly from list!

admin.site.register(UndergraduateStudent)
admin.site.register(ResearchAssistant)
admin.site.register(Lecturer)
admin.site.register(LabInCharge)
admin.site.register(TechnicalOfficer)