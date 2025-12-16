"""
Document views for LexiBot
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, FileResponse
from documents.models import GeneratedDocument
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from io import BytesIO
import logging

logger = logging.getLogger(__name__)


def document_list(request):
    """List all generated documents"""
    documents = GeneratedDocument.objects.all().order_by('-created_at')
    
    context = {
        'documents': documents
    }
    return render(request, 'documents/list.html', context)


def document_detail(request, pk):
    """View document details"""
    document = get_object_or_404(GeneratedDocument, pk=pk)
    
    context = {
        'document': document
    }
    return render(request, 'documents/detail.html', context)


def download_document(request, pk):
    """Download document as PDF"""
    document = get_object_or_404(GeneratedDocument, pk=pk)
    
    try:
        # Create PDF in memory
        buffer = BytesIO()
        
        # Create PDF document
        pdf = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Container for PDF elements
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor='#1a1a1a',
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        # Content style
        content_style = ParagraphStyle(
            'CustomBody',
            parent=styles['BodyText'],
            fontSize=11,
            leading=16,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
            fontName='Helvetica'
        )
        
        # Add title - Fixed line (use template_type not document_type)
        title = Paragraph(
            f"{document.get_template_type_display()}",  # Fixed!
            title_style
        )
        elements.append(title)
        elements.append(Spacer(1, 0.2 * inch))
        
        # Add content
        # Split content into paragraphs
        paragraphs = document.content.split('\n\n')
        
        for para in paragraphs:
            if para.strip():
                # Clean and format paragraph
                para_text = para.strip().replace('\n', '<br/>')
                p = Paragraph(para_text, content_style)
                elements.append(p)
                elements.append(Spacer(1, 0.1 * inch))
        
        # Build PDF
        pdf.build(elements)
        
        # Get PDF value
        buffer.seek(0)
        
        # Create response
        response = FileResponse(
            buffer,
            content_type='application/pdf'
        )
        
        # Set filename - Fixed line (use template_type)
        filename = f"{document.get_template_type_display().replace(' ', '_')}_{document.created_at.strftime('%Y%m%d')}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        logger.info(f"Document {document.id} downloaded successfully")
        
        return response
        
    except Exception as e:
        logger.error(f"Error generating PDF: {str(e)}")
        return HttpResponse(f"Error generating PDF: {str(e)}", status=500)
def upload_document(request):
    """Upload document (placeholder for future feature)"""
    from django.contrib import messages
    messages.info(request, 'Document upload feature coming soon!')
    return redirect('documents:list')
