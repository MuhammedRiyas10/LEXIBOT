"""
Core views for LexiBot
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from documents.models import Query, AgentExecution, GeneratedDocument  # Fixed import
from agents.orchestrator import AgentOrchestrator
from services.rag_service import RAGService
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def home(request):
    """Home page with statistics"""
    context = {
        'total_queries': Query.objects.count(),
        'total_documents': GeneratedDocument.objects.count(),
        'total_agent_executions': AgentExecution.objects.count(),
        'recent_queries': Query.objects.order_by('-created_at')[:5],
        'recent_documents': GeneratedDocument.objects.order_by('-created_at')[:5],
    }
    return render(request, 'core/home.html', context)


def query_view(request):
    """Query submission page"""
    if request.method == 'POST':
        query_text = request.POST.get('query_text', '').strip()
        uploaded_file = request.FILES.get('document')
        
        if not query_text:
            messages.error(request, 'Please enter a query.')
            return render(request, 'core/query.html')
        
        try:
            # Create Query object
            query = Query.objects.create(
                query_text=query_text
            )
            
            # Handle file upload if needed
            # (You can enhance this later to create Document objects)
            
            # Initialize orchestrator
            orchestrator = AgentOrchestrator()
            
            # Prepare input data
            input_data = {
                'query': query_text,
                'query_id': str(query.id)  # Convert UUID to string
            }
            
            if uploaded_file:
                input_data['document'] = uploaded_file
            
            # Execute agents
            logger.info(f"Processing query {query.id}: {query_text[:50]}...")
            result = orchestrator.process_query(input_data)
            
            # Update query status (add a status field to Query model if needed)
            # For now, just log success
            logger.info(f"Query {query.id} processed successfully")
            
            messages.success(request, 'Query processed successfully!')
            return redirect('core:query_results', query_id=query.id)
            
        except Exception as e:
            logger.error(f"Query processing error: {str(e)}")
            messages.error(request, f'Error processing query: {str(e)}')
            return render(request, 'core/query.html')
    
    return render(request, 'core/query.html')


def query_results(request, query_id):
    """Display query results"""
    query = get_object_or_404(Query, id=query_id)
    
    # Get agent executions for this query
    agent_executions = AgentExecution.objects.filter(
        query=query
    ).order_by('created_at')
    
    context = {
        'query': query,
        'agent_executions': agent_executions,
    }
    return render(request, 'core/query_results.html', context)


def generate_document_view(request):
    """Document generation page"""
    if request.method == 'POST':
        document_type = request.POST.get('document_type', 'CUSTOM')
        requirements = request.POST.get('requirements', '').strip()
        
        if not requirements:
            messages.error(request, 'Please provide document requirements.')
            return render(request, 'core/generate_document.html')
        
        try:
            # Create Query for document generation
            query = Query.objects.create(
                query_text=f"Generate {document_type}: {requirements}"
            )
            
            # Initialize orchestrator
            orchestrator = AgentOrchestrator()
            
            # Prepare input for document generation
            input_data = {
                'query': requirements,
                'query_id': str(query.id),  # Convert UUID to string
                'document_type': document_type,
                'generate_document': True
            }
            
            # Execute agents with document generation
            logger.info(f"Generating document type: {document_type}")
            result = orchestrator.generate_document(input_data)
            
            if result.get('status') == 'SUCCESS' and result.get('generated_content'):
                # Create GeneratedDocument
                document = GeneratedDocument.objects.create(
                    query=query,
                    template_type=document_type,  # Fixed field name
                    title=f"{document_type} - {query.created_at.strftime('%Y-%m-%d')}",
                    content=result['generated_content']
                )
                
                logger.info(f"Document generated successfully: {document.id}")
                
                messages.success(request, f'{document_type} generated successfully!')
                return redirect('documents:detail', pk=document.id)
            else:
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"Document generation failed: {error_msg}")
                messages.error(request, f'Error generating document: {error_msg}')
                
        except Exception as e:
            logger.error(f"Document generation error: {str(e)}")
            messages.error(request, f'Error: {str(e)}')
    
    return render(request, 'core/generate_document.html')


def system_health(request):
    """System health check endpoint"""
    health = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'components': {}
    }
    
    try:
        # Test LLM (Groq or Gemini)
        if settings.USE_GROQ:
            from services.groq_service import GroqService
            llm = GroqService()
            test_result = llm.generate("Respond with 'OK'")
            health['components']['llm'] = {
                'provider': 'groq',
                'status': 'ok' if test_result['success'] else 'error',
                'model': settings.GROQ_MODEL
            }
        else:
            from services.gemini_service import GeminiService
            llm = GeminiService()
            test_result = llm.generate("Respond with 'OK'")
            health['components']['llm'] = {
                'provider': 'gemini',
                'status': 'ok' if test_result['success'] else 'error',
                'model': settings.GEMINI_MODEL
            }
    except Exception as e:
        health['components']['llm'] = {
            'status': 'error',
            'error': str(e)
        }
    
    try:
        # Test RAG
        rag = RAGService()
        health['components']['rag'] = {
            'status': 'ok',
            'vector_store': 'FAISS',
            'embeddings': 'HuggingFace (sentence-transformers)'
        }
    except Exception as e:
        health['components']['rag'] = {
            'status': 'error',
            'error': str(e)
        }
    
    try:
        # Test Orchestrator
        orchestrator = AgentOrchestrator()
        agent_stats = orchestrator.get_agent_stats()
        health['components']['orchestrator'] = {
            'status': 'ok',
            'stats': agent_stats
        }
    except Exception as e:
        health['components']['orchestrator'] = {
            'status': 'error',
            'error': str(e)
        }
    
    # Database stats
    health['components']['database'] = {
        'status': 'ok',
        'stats': {
            'total_queries': Query.objects.count(),
            'total_documents': GeneratedDocument.objects.count(),
            'total_agent_executions': AgentExecution.objects.count()
        }
    }
    
    # Overall status
    all_ok = all(
        comp.get('status') == 'ok' 
        for comp in health['components'].values()
    )
    health['status'] = 'healthy' if all_ok else 'degraded'
    
    return JsonResponse(health, json_dumps_params={'indent': 2})
