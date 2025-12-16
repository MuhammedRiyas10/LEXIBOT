"""
RAG service with HuggingFace embeddings and Groq/Gemini LLM (LangChain)
"""
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from django.conf import settings
import os
import logging

logger = logging.getLogger(__name__)


class RAGService:
    """RAG service using LangChain architecture"""
    
    def __init__(self):
        logger.info("Initializing HuggingFace embeddings...")
        
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        self.vector_store_path = str(settings.VECTOR_STORE_PATH)
        
        # Choose LLM: Groq or Gemini (both use LangChain)
        if settings.USE_GROQ:
            logger.info("Using Groq with LangChain")
            from langchain_groq import ChatGroq
            self.llm = ChatGroq(
                groq_api_key=settings.GROQ_API_KEY,
                model_name=settings.GROQ_MODEL,
                temperature=settings.AGENT_TEMPERATURE
            )
        else:
            logger.info("Using Gemini with LangChain")
            from langchain_google_genai import ChatGoogleGenerativeAI
            self.llm = ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=settings.AGENT_TEMPERATURE
            )
        
        os.makedirs(self.vector_store_path, exist_ok=True)
        logger.info("✓ RAGService initialized")
    
    def create_vector_store(self, documents, collection_name="legal_docs"):
        """Create FAISS vector store with embeddings"""
        try:
            logger.info(f"Processing {len(documents)} documents...")
            
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len,
            )
            
            texts = text_splitter.split_documents(documents)
            logger.info(f"Split into {len(texts)} chunks")
            
            logger.info("Creating embeddings...")
            vectorstore = FAISS.from_documents(texts, self.embeddings)
            
            store_path = os.path.join(self.vector_store_path, collection_name)
            vectorstore.save_local(store_path)
            
            logger.info(f"✓ Vector store created with {len(texts)} chunks")
            logger.info(f"✓ Saved to: {store_path}")
            
            return vectorstore
            
        except Exception as e:
            logger.error(f"Vector store creation error: {str(e)}")
            return None
    
    def query(self, query_text, collection_name="legal_docs", k=4):
        """Query using LangChain RAG"""
        try:
            store_path = os.path.join(self.vector_store_path, collection_name)
            
            if not os.path.exists(store_path):
                logger.warning(f"Vector store not found")
                return {
                    'success': False,
                    'error': 'Vector store not indexed',
                    'answer': None,
                    'source_documents': []
                }
            
            logger.info(f"Loading vector store...")
            
            try:
                vectorstore = FAISS.load_local(
                    store_path,
                    self.embeddings,
                    allow_dangerous_deserialization=True
                )
            except TypeError:
                vectorstore = FAISS.load_local(store_path, self.embeddings)
            
            logger.info(f"Searching for: {query_text[:50]}...")
            
            relevant_docs = vectorstore.similarity_search(query_text, k=k)
            
            if not relevant_docs:
                return {
                    'success': False,
                    'error': 'No relevant documents found',
                    'answer': None,
                    'source_documents': []
                }
            
            logger.info(f"✓ Found {len(relevant_docs)} relevant documents")
            
            context = "\n\n---\n\n".join([doc.page_content for doc in relevant_docs])
            
            prompt = f"""You are a legal AI assistant with expertise in Indian law. Based on the legal knowledge provided below, answer the user's question accurately and professionally.

Legal Knowledge Base:
{context}

User Question: {query_text}

Instructions:
- Provide a clear, accurate answer based on the legal knowledge above
- Reference specific provisions or clauses when applicable
- Be professional and precise
- Focus on Indian legal context

Answer:"""

            logger.info("Generating answer with LLM...")
            response = self.llm.invoke(prompt)
            
            return {
                'success': True,
                'answer': response.content,
                'source_documents': [doc.page_content for doc in relevant_docs],
                'metadata': {
                    'sources_count': len(relevant_docs),
                    'llm_provider': 'groq' if settings.USE_GROQ else 'gemini'
                }
            }
            
        except Exception as e:
            logger.error(f"RAG query error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'answer': None,
                'source_documents': []
            }
