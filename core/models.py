"""
Core models for LexiBot
"""
from django.db import models
from django.utils import timezone


class Query(models.Model):
    """User query model"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    query_text = models.TextField(help_text="User's query text")
    uploaded_document = models.FileField(
        upload_to='uploads/queries/',
        null=True,
        blank=True,
        help_text="Optional document upload"
    )
    response = models.TextField(
        blank=True,
        null=True,
        help_text="AI-generated response"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Query"
        verbose_name_plural = "Queries"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Query #{self.id}: {self.query_text[:50]}..."


class AgentExecution(models.Model):
    """Track individual agent executions"""
    
    AGENT_CHOICES = [
        ('ANALYZER', 'Query Analyzer Agent'),
        ('PROCESSOR', 'Processor Agent'),
        ('FORMATOR', 'Formator Agent'),
    ]
    
    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('SKIPPED', 'Skipped'),
    ]
    
    query = models.ForeignKey(
        Query,
        on_delete=models.CASCADE,
        related_name='agent_executions'
    )
    agent_name = models.CharField(max_length=50, choices=AGENT_CHOICES)
    input_data = models.JSONField(help_text="Input data for the agent")
    output_data = models.JSONField(help_text="Output from the agent")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    execution_time = models.FloatField(help_text="Execution time in seconds")
    error_message = models.TextField(blank=True, null=True)
    executed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Agent Execution"
        verbose_name_plural = "Agent Executions"
        ordering = ['executed_at']
    
    def __str__(self):
        return f"{self.agent_name} - Query #{self.query.id}"
