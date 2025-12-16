"""
Management command to index legal corpus into RAG vector store
"""
from django.core.management.base import BaseCommand
from services.rag_service import RAGService
from langchain.schema import Document
import os
from pathlib import Path
from django.conf import settings


class Command(BaseCommand):
    help = 'Index legal corpus documents into RAG vector store'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--corpus-path',
            type=str,
            default='legal_corpus',
            help='Path to legal corpus directory'
        )
        
        parser.add_argument(
            '--collection',
            type=str,
            default='legal_docs',
            help='Collection name for vector store'
        )
    
    def handle(self, *args, **options):
        corpus_path = options['corpus_path']
        collection_name = options['collection']
        
        self.stdout.write(self.style.SUCCESS(f'Starting RAG indexing from: {corpus_path}'))
        
        # Check if corpus path exists
        if not os.path.exists(corpus_path):
            self.stdout.write(self.style.ERROR(f'Corpus path not found: {corpus_path}'))
            self.stdout.write(self.style.WARNING('Creating sample corpus...'))
            self._create_sample_corpus(corpus_path)
        
        # Initialize RAG service
        rag_service = RAGService()
        
        # Collect all documents
        documents = []
        total_files = 0
        
        for root, dirs, files in os.walk(corpus_path):
            for file in files:
                if file.endswith('.txt'):
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Create LangChain Document
                        doc = Document(
                            page_content=content,
                            metadata={
                                'source': file_path,
                                'filename': file,
                                'category': os.path.basename(root)
                            }
                        )
                        
                        documents.append(doc)
                        total_files += 1
                        
                        self.stdout.write(f'  ✓ Loaded: {file}')
                    
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'  ✗ Error loading {file}: {str(e)}'))
        
        if not documents:
            self.stdout.write(self.style.ERROR('No documents found to index!'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'\nTotal documents loaded: {total_files}'))
        
        # Create vector store
        self.stdout.write('\nCreating vector store...')
        
        try:
            vectorstore = rag_service.create_vector_store(
                documents=documents,
                collection_name=collection_name
            )
            
            if vectorstore:
                self.stdout.write(self.style.SUCCESS(f'✓ Vector store created successfully!'))
                self.stdout.write(self.style.SUCCESS(f'  Collection: {collection_name}'))
                self.stdout.write(self.style.SUCCESS(f'  Location: {settings.VECTOR_STORE_PATH}'))
                self.stdout.write(self.style.SUCCESS(f'  Total documents indexed: {total_files}'))
            else:
                self.stdout.write(self.style.ERROR('✗ Failed to create vector store'))
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Indexing error: {str(e)}'))
    
    def _create_sample_corpus(self, corpus_path):
        """Create sample corpus if doesn't exist"""
        self.stdout.write('Creating sample legal corpus...')
        
        # This is a placeholder - user should add the actual files
        os.makedirs(corpus_path, exist_ok=True)
        os.makedirs(os.path.join(corpus_path, 'nda'), exist_ok=True)
        os.makedirs(os.path.join(corpus_path, 'rental'), exist_ok=True)
        os.makedirs(os.path.join(corpus_path, 'legal_notices'), exist_ok=True)
        os.makedirs(os.path.join(corpus_path, 'general'), exist_ok=True)
        
        self.stdout.write(self.style.WARNING(f'Created directories in {corpus_path}'))
        self.stdout.write(self.style.WARNING('Please add .txt files with legal knowledge to these directories'))
