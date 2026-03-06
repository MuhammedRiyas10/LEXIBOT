from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('query/', views.query_view, name='query'),
    path('query/<int:query_id>/results/', views.query_results, name='query_results'),
    path('generate-document/', views.generate_document_view, name='generate_document'),
    path('generate-document/additional-info/', views.process_additional_info, name='submit_additional_info'),
    path('health/', views.system_health, name='health'),  # Add this line
]
