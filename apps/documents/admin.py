from django.contrib import admin

from apps.documents.models import CoverLetterTemplate, Document

admin.site.register(Document)
admin.site.register(CoverLetterTemplate)
