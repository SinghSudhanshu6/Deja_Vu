from django.contrib import admin
from .models import *
for m in (Incident, Outcome, PreventionTask, Recommendation):
    admin.site.register(m)
