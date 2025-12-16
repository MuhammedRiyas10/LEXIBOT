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


class Query(models.Model):
    """Stores user queries/requests"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    query_text = models.TextField(help_text="User's legal query")
    document = models.ForeignKey(
        Document, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='queries'
    )
    session_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Query'
        verbose_name_plural = 'Queries'
    
    def __str__(self):
        return f"Query: {self.query_text[:50]}..."


class AgentExecution(models.Model):
    """Tracks agent execution logs"""
    
    AGENT_TYPES = [
        ('QUERY_ANALYZER', 'Query Analyzer - Agent 1'),
        ('PROCESSOR', 'Processor - Agent 2'),
        ('FORMATOR', 'Formator - Agent 3'),
    ]
    
    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('PENDING', 'Pending'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query = models.ForeignKey(Query, on_delete=models.CASCADE, related_name='executions')
    agent_type = models.CharField(max_length=20, choices=AGENT_TYPES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    input_data = models.JSONField(help_text="Data sent to agent")
    output_data = models.JSONField(help_text="Data returned by agent")
    execution_time = models.FloatField(help_text="Execution time in seconds")
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Agent Execution'
        verbose_name_plural = 'Agent Executions'
    
    def __str__(self):
        return f"{self.agent_type} - {self.status} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class GeneratedDocument(models.Model):
    """Stores AI-generated legal documents"""
    
    TEMPLATE_TYPES = [
        ('NDA', 'Non-Disclosure Agreement'),
        ('RENTAL', 'Rental Agreement'),
        ('LEGAL_NOTICE', 'Legal Notice'),
        ('CUSTOM', 'Custom Document'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query = models.ForeignKey(Query, on_delete=models.CASCADE, related_name='generated_documents')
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
