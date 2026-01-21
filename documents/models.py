from django.db import models
from django.contrib.auth.models import User
import uuid


class Document(models.Model):
    """Stores uploaded documents (PDF, TEXT, IMAGE)"""

    DOCUMENT_TYPES = [
        ('PDF', 'PDF Document'),
        ('TEXT', 'Text Document'),
        ('IMAGE', 'Image Document'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    file = models.FileField(upload_to='uploads/%Y/%m/%d/')
    document_type = models.CharField(max_length=10, choices=DOCUMENT_TYPES)
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField(help_text="File size in bytes")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'

    def __str__(self):
        return f"{self.original_filename} ({self.document_type})"


class GeneratedDocument(models.Model):
    """Stores AI-generated legal documents"""

    TEMPLATE_TYPES = [
        ('NDA', 'Non-Disclosure Agreement'),
        ('RENTAL', 'Rental Agreement'),
        ('LEGAL_NOTICE', 'Legal Notice'),
        ('CUSTOM', 'Custom Document'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query = models.ForeignKey(
        'core.Query',                 # ✅ string app_label.ModelName, no import
        on_delete=models.CASCADE,
        related_name='generated_documents'
    )
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES)
    title = models.CharField(max_length=255)
    content = models.TextField(help_text="Generated document content")
    file = models.FileField(upload_to='generated/%Y/%m/%d/', null=True, blank=True)
    metadata = models.JSONField(default=dict, help_text="Additional document metadata")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Generated Document'
        verbose_name_plural = 'Generated Documents'

    def __str__(self):
        return f"{self.title} ({self.template_type})"