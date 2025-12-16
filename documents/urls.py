"""
URL patterns for documents app
"""
from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('list/', views.document_list, name='list'),
    path('upload/', views.upload_document, name='upload'),

    path('detail/<uuid:pk>/', views.document_detail, name='detail'),
    path('download/<uuid:pk>/', views.download_document, name='download'),
]
