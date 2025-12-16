"""
Management command to test RAG queries
"""
from django.core.management.base import BaseCommand
from services.rag_service import RAGService


class Command(BaseCommand):
    help = 'Test RAG system with sample queries'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--query',
            type=str,
            help='Custom query to test'
        )
        
        parser.add_argument(
            '--collection',
            type=str,
            default='legal_docs',
            help='Collection name to query'
        )
    
    def handle(self, *args, **options):
        custom_query = options.get('query')
        collection_name = options['collection']
        
        self.stdout.write(self.style.SUCCESS(f'Testing RAG system with collection: {collection_name}'))
        
        # Initialize RAG service
        rag_service = RAGService()
        
        # Test queries
        if custom_query:
            queries = [custom_query]
        else:
            queries = [
                "What are the key clauses in an NDA?",
                "How to create a rental agreement in India?",
                "What should be included in a legal notice?",
                "What is the Indian Contract Act?",
            ]
        
        for query in queries:
            self.stdout.write('\n' + '='*80)
            self.stdout.write(self.style.WARNING(f'Query: {query}'))
            self.stdout.write('='*80)
            
            try:
                result = rag_service.query(
                    query_text=query,
                    collection_name=collection_name,
                    k=3
                )
                
                if result['success']:
                    self.stdout.write(self.style.SUCCESS('\n📝 Answer:'))
                    self.stdout.write(result['answer'])
                    
                    self.stdout.write(self.style.SUCCESS(f'\n📚 Sources ({len(result["source_documents"])} found):'))
                    for i, source in enumerate(result['source_documents'], 1):
                        self.stdout.write(f'\n--- Source {i} ---')
                        self.stdout.write(source[:200] + '...' if len(source) > 200 else source)
                else:
                    self.stdout.write(self.style.ERROR(f'✗ Query failed: {result.get("error")}'))
            
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Error: {str(e)}'))
        
        self.stdout.write('\n' + '='*80)
        self.stdout.write(self.style.SUCCESS('RAG testing complete!'))
