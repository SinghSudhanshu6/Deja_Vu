from django.conf import settings
from django.db import models


class DatasetVersion(models.Model):
    version = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    case_count = models.IntegerField()
    hash = models.CharField(max_length=64)
    created_by = models.CharField(max_length=150, default="system")
    top3_accuracy = models.FloatField(null=True, blank=True)
    class Meta:
        ordering = ["-version"]
