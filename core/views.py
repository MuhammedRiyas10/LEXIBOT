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
            # 1) Determine action and handle file
            action = request.POST.get('action')
            
            # Logic: If query_only, explicitly ignore uploaded file
            if action == 'query_only':
                uploaded_file = None
            
            # 2) create Query row
            query = Query.objects.create(
                query_text=query_text,
                uploaded_document=uploaded_file, # Save file if present (even if ignored for processing, good for audit)
                status='PROCESSING'
            )

            # 3) prepare input for orchestrator
            orchestrator = AgentOrchestrator()
            input_data = {
                'query': query_text,
                'query_id': str(query.id)
            }
            
            # Pass document to agent ONLY if we are NOT in query_only mode
            # Fix: Pass the actual file path from the saved Query model, not the raw uploaded_file object
            if uploaded_file:
                # Ensure the file is actually on disk (Django saves it when creating the Query object)
                if query.uploaded_document and hasattr(query.uploaded_document, 'path'):
                    input_data['document'] = query.uploaded_document
                else:
                    # Fallback for some storage backends (though local FS should have path)
                    input_data['document'] = uploaded_file


            # 4) call orchestrator
            logger.info(f"Processing query {query.id} (Action: {action}): {query_text[:50]}...")
            result = orchestrator.process_query(input_data)

            # 5) log result
            logger.info(f"Orchestrator result for query {query.id}: {result}")

            # 6) save final answer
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
            
            # 7) If action was 'query_with_doc', auto-generate a Document entry
            if action == 'query_with_doc' and query.response:
                try:
                    GeneratedDocument.objects.create(
                        query=query,
                        template_type='CUSTOM', # Default or infer from context
                        title=f"Analysis: {uploaded_file.name}" if uploaded_file else "Query Analysis",
                        content=query.response
                    )
                    messages.info(request, "Document analysis saved to My Documents.")
                except Exception as e:
                    logger.error(f"Failed to auto-save generated document: {e}")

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

            # Handle Missing Information Flow
            if result.get('status') == 'NEEDS_MORE_INFO':
                return render(request, 'core/additional_info.html', {
                    'missing_fields': result.get('missing_fields'),
                    'document_type': document_type,
                    'query_id': query.id,
                    'original_requirements': requirements
                })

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


def process_additional_info(request):
    """Handle submission of missing document information"""
    if request.method == 'POST':
        try:
            query_id = request.POST.get('query_id')
            document_type = request.POST.get('document_type')
            original_requirements = request.POST.get('original_requirements')
            
            # Collect all other fields as supplementary info
            supplementary_info = {}
            for key, value in request.POST.items():
                if key not in ['csrfmiddlewaretoken', 'query_id', 'document_type', 'original_requirements']:
                    supplementary_info[key] = value
            
            # Construct enhanced context
            enhanced_context = f"Additional User Input:\n"
            for k, v in supplementary_info.items():
                enhanced_context += f"{k}: {v}\n"
            
            query = get_object_or_404(Query, id=query_id)
            
            # Re-run orchestrator with skip_completeness_check=True
            orchestrator = AgentOrchestrator()
            
            input_data = {
                'query': original_requirements,
                'query_id': str(query.id),
                'document_type': document_type,
                'generate_document': True,
                'context': enhanced_context,
                'user_data': supplementary_info,
                'skip_completeness_check': True # Skip loop
            }
            
            logger.info(f"Resuming document generation for {query_id} with additional info")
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
                
                messages.success(request, f'{document_type} completed successfully!')
                return redirect('documents:detail', pk=document.id)
            else:
                messages.error(request, f"Generation failed: {result.get('error')}")
                return redirect('core:generate_document')
                
        except Exception as e:
            logger.error(f"Error processing additional info: {e}")
            messages.error(request, "An error occurred while processing your input.")
            return redirect('core:generate_document')
            
    return redirect('core:generate_document')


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
