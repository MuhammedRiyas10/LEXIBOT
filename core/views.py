"""
Core views for LexiBot
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import Query, AgentExecution          # ← from core.models
from documents.models import GeneratedDocument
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
            # 1) create Query row – note status
            query = Query.objects.create(
                query_text=query_text,
                status='PROCESSING'
            )

            # 2) prepare input for orchestrator
            orchestrator = AgentOrchestrator()
            input_data = {
                'query': query_text,
                'query_id': str(query.id)
            }
            if uploaded_file:
                input_data['document'] = uploaded_file

            # 3) call orchestrator
            logger.info(f"Processing query {query.id}: {query_text[:50]}...")
            result = orchestrator.process_query(input_data)

            # 4) log full result so you can see its structure in terminal
            logger.info(f"Orchestrator result for query {query.id}: {result}")

            # 5) save final answer into Query.response
            #    (try common keys; if none, fall back to string(result))
            agent2 = result.get('agent2_result', {}) or {}
            final_answer = (
                agent2.get('processed_content')
                or agent2.get('llm_response')
                or result.get('processed_content')
                or result.get('llm_response')
                or result.get('answer')
                or str(result)
            )

            query.response = final_answer
            query.status = 'COMPLETED'
            query.save()

            messages.success(request, 'Query processed successfully!')
            return redirect('core:query_results', query_id=query.id)

        except Exception as e:
            logger.error(f"Query processing error: {str(e)}")
            # mark this query as failed if it was created
            try:
                query.status = 'FAILED'
                query.save(update_fields=['status'])
            except Exception:
                pass
            messages.error(request, f'Error processing query: {str(e)}')
            return render(request, 'core/query.html')

    return render(request, 'core/query.html')



def query_results(request, query_id):
    """Display query results"""
    query = get_object_or_404(Query, id=query_id)

    agent_executions = AgentExecution.objects.filter(
        query=query
    ).order_by('executed_at')   # field name from your model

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
            query = Query.objects.create(
                query_text=f"Generate {document_type}: {requirements}",
                status='PROCESSING'
            )

            orchestrator = AgentOrchestrator()

            input_data = {
                'query': requirements,
                'query_id': str(query.id),
                'document_type': document_type,
                'generate_document': True
            }

            logger.info(f"Generating document type: {document_type}")
            result = orchestrator.generate_document(input_data)

            if result.get('status') == 'SUCCESS' and result.get('generated_content'):
                document = GeneratedDocument.objects.create(
                    query=query,
                    template_type=document_type,
                    title=f"{document_type} - {query.created_at.strftime('%Y-%m-%d')}",
                    content=result['generated_content']
                )

                query.status = 'COMPLETED'
                query.save(update_fields=['status'])

                logger.info(f"Document generated successfully: {document.id}")
                messages.success(request, f'{document_type} generated successfully!')
                return redirect('documents:detail', pk=document.id)
            else:
                error_msg = result.get('error', 'Unknown error')
                query.status = 'FAILED'
                query.save(update_fields=['status'])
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

    health['components']['database'] = {
        'status': 'ok',
        'stats': {
            'total_queries': Query.objects.count(),
            'total_documents': GeneratedDocument.objects.count(),
            'total_agent_executions': AgentExecution.objects.count()
        }
    }

    all_ok = all(
        comp.get('status') == 'ok'
        for comp in health['components'].values()
    )
    health['status'] = 'healthy' if all_ok else 'degraded'

    return JsonResponse(health, json_dumps_params={'indent': 2})
