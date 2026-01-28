from django.conf import settings
from django.db import models


class Template(models.Model):
    """Reusable schedule template."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='templates')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class TemplateBlock(models.Model):
    """Time block within a template."""
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='blocks')
    start_time_minutes = models.IntegerField()
    end_time_minutes = models.IntegerField()
    title = models.CharField(max_length=200, blank=True, null=True)
    activities = models.ManyToManyField('activities.Activity', related_name='template_blocks')
    tags = models.ManyToManyField('activities.Tag', related_name='template_blocks', blank=True)
    notes = models.TextField(blank=True, null=True)
    reminder_config = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ['start_time_minutes']

    def __str__(self):
        return f"{self.template.name} {self.start_time_minutes}-{self.end_time_minutes}"


class TemplateAssignment(models.Model):
    """Template applied to a specific date."""
    POLICY_CHOICES = [
        ('replace_day', 'Replace Day'),
        ('merge_into_day', 'Merge into Day'),
    ]

    CONFLICT_RESOLUTION_CHOICES = [
        ('allow_overlaps', 'Allow Overlaps'),
        ('shift', 'Shift'),
        ('replace_conflicts', 'Replace Conflicts'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='template_assignments')
    date = models.DateField()
    templates = models.ManyToManyField(Template, related_name='assignments')
    policy = models.CharField(max_length=15, choices=POLICY_CHOICES, default='merge_into_day')
    conflict_resolution = models.CharField(
        max_length=20,
        choices=CONFLICT_RESOLUTION_CHOICES,
        default='allow_overlaps',
    )

    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'date']

    def __str__(self):
        return f"{self.user_id} {self.date}"
