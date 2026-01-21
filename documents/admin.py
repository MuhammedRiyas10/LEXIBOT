from django.contrib import admin
from .models import Document,GeneratedDocument

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'document_type', 'user', 'uploaded_at', 'processed']
    list_filter = ['document_type', 'processed', 'uploaded_at']
    search_fields = ['original_filename', 'user__username']
    readonly_fields = ['id', 'uploaded_at']
    
    fieldsets = (
        ('Document Info', {
            'fields': ('id', 'original_filename', 'document_type', 'file', 'file_size')
        }),
        ('User & Status', {
            'fields': ('user', 'processed', 'uploaded_at')
        }),
    )


# @admin.register(Query)
# class QueryAdmin(admin.ModelAdmin):
#     list_display = ['query_text_short', 'user', 'document', 'created_at']
#     list_filter = ['created_at']
#     search_fields = ['query_text', 'user__username']
#     readonly_fields = ['id', 'created_at']
    
#     def query_text_short(self, obj):
#         return obj.query_text[:50] + '...' if len(obj.query_text) > 50 else obj.query_text
#     query_text_short.short_description = 'Query'


# @admin.register(AgentExecution)
# class AgentExecutionAdmin(admin.ModelAdmin):
#     list_display = ['agent_type', 'status', 'execution_time', 'created_at']
#     list_filter = ['agent_type', 'status', 'created_at']
#     search_fields = ['query__query_text']
#     readonly_fields = ['id', 'created_at']
    
#     fieldsets = (
#         ('Execution Info', {
#             'fields': ('id', 'query', 'agent_type', 'status', 'execution_time', 'created_at')
#         }),
#         ('Data', {
#             'fields': ('input_data', 'output_data', 'error_message'),
#             'classes': ('collapse',)
#         }),
#     )


@admin.register(GeneratedDocument)
class GeneratedDocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'template_type', 'query', 'created_at']
    list_filter = ['template_type', 'created_at']
    search_fields = ['title', 'content']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Document Info', {
            'fields': ('id', 'title', 'template_type', 'query')
        }),
        ('Content', {
            'fields': ('content', 'file', 'metadata')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
