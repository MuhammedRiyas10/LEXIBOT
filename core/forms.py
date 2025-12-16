from django import forms
from documents.models import Document

class QueryForm(forms.Form):
    """Form for submitting queries"""
    query = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Enter your legal query here...\nExample: "I need to create an NDA for my business partnership"'
        }),
        label='Your Legal Query',
        max_length=2000,
        required=True
    )
    
    document = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.txt,.png,.jpg,.jpeg'
        }),
        label='Upload Document (Optional)',
        required=False,
        help_text='Supported formats: PDF, TXT, PNG, JPG, JPEG (Max 10MB)'
    )
    
    def clean_document(self):
        document = self.cleaned_data.get('document')
        
        if document:
            # Check file size (10MB limit)
            if document.size > 10 * 1024 * 1024:
                raise forms.ValidationError('File size must be under 10MB')
            
            # Check file extension
            ext = document.name.split('.')[-1].lower()
            if ext not in ['pdf', 'txt', 'png', 'jpg', 'jpeg']:
                raise forms.ValidationError('Unsupported file format')
        
        return document


class DocumentGenerationForm(forms.Form):
    """Form for document generation"""
    DOCUMENT_CHOICES = [
        ('NDA', 'Non-Disclosure Agreement'),
        ('RENTAL', 'Rental Agreement'),
        ('LEGAL_NOTICE', 'Legal Notice'),
        ('CUSTOM', 'Custom Document'),
    ]
    
    document_type = forms.ChoiceField(
        choices=DOCUMENT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Document Type',
        required=True
    )
    
    requirements = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 6,
            'placeholder': 'Describe your requirements...\nExample: "NDA between Company A and Company B for software development project"'
        }),
        label='Document Requirements',
        max_length=3000,
        required=True
    )
