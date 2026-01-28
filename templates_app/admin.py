from django.contrib import admin

from .models import Template, TemplateBlock, TemplateAssignment


admin.site.register(Template)
admin.site.register(TemplateBlock)
admin.site.register(TemplateAssignment)
