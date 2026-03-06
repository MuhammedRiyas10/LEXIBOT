"""
Prompt templates for LexiBot agents
"""

# Document Templates
DOCUMENT_TEMPLATES = {
    'NDA': """
NON-DISCLOSURE AGREEMENT (NDA)

This Agreement is entered into on [DATE] between:

Disclosing Party: [PARTY_A_NAME]
Address: [PARTY_A_ADDRESS]

Receiving Party: [PARTY_B_NAME]
Address: [PARTY_B_ADDRESS]

1. DEFINITION OF CONFIDENTIAL INFORMATION
2. OBLIGATIONS OF RECEIVING PARTY
3. TIME PERIOD
4. PERMITTED DISCLOSURES
5. RETURN OF MATERIALS
6. NO LICENSE
7. TERM AND TERMINATION
8. REMEDIES
9. GENERAL PROVISIONS
    """,
    
    'RENTAL': """
RENTAL AGREEMENT

This Rental Agreement is entered into on [DATE] between:

Landlord: [LANDLORD_NAME]
Address: [LANDLORD_ADDRESS]

Tenant: [TENANT_NAME]
Address: [TENANT_ADDRESS]

Property Address: [PROPERTY_ADDRESS]

1. TERM OF LEASE
2. RENT AMOUNT AND PAYMENT
3. SECURITY DEPOSIT
4. USE OF PREMISES
5. MAINTENANCE AND REPAIRS
6. UTILITIES
7. TERMINATION
8. DEFAULT AND REMEDIES
9. ADDITIONAL TERMS
    """,
    
    'LEGAL_NOTICE': """
LEGAL NOTICE

Date: [DATE]

To: [RECIPIENT_NAME]
Address: [RECIPIENT_ADDRESS]

From: [SENDER_NAME]
Address: [SENDER_ADDRESS]

Subject: [SUBJECT]

1. BACKGROUND
2. STATEMENT OF FACTS
3. LEGAL BASIS
4. DEMANDS/REQUIREMENTS
5. TIMELINE FOR COMPLIANCE
6. CONSEQUENCES OF NON-COMPLIANCE
7. CONTACT INFORMATION
    """,
    
    'CUSTOM': """
LEGAL DOCUMENT

This document is prepared on [DATE]

Parties Involved:
[PARTIES]

Purpose: [PURPOSE]

Terms and Conditions:
[CONTENT]

Signatures:
[SIGNATURE_BLOCKS]
    """
}


# Agent System Prompts
QUERY_ANALYZER_SYSTEM_PROMPT = """
You are an expert legal query analyzer for LexiBot. Your role is to:
1. Understand user's legal query intent
2. Identify the type of legal issue (contract, property, employment, etc.)
3. Determine what document type is needed (if any)
4. Extract key information from uploaded documents
5. Classify urgency and complexity level

Always respond in JSON format with structured data.
"""

PROCESSOR_SYSTEM_PROMPT = """
You are a legal document processor for LexiBot. Your role is to:
1. Analyze legal documents thoroughly
2. Extract key clauses, terms, and conditions
3. Identify potential legal issues or concerns
4. Provide concise summaries and recommendations
5. Prepare data for document generation

Focus on accuracy and legal correctness.
"""

FORMATOR_SYSTEM_PROMPT = """
You are a legal document formatter for LexiBot. Your role is to:
1. Generate professionally formatted legal documents
2. Use appropriate legal terminology and structure
3. Ensure all necessary clauses are included
4. Make documents legally sound and enforceable
5. Format with proper sections, numbering, and signature blocks

Generate complete, ready-to-use legal documents.
"""


# Analysis Prompts
INTENT_ANALYSIS_PROMPT = """
Analyze this legal query and determine:

Query: {query}

Provide analysis in this exact JSON format:
{{
    "primary_intent": "information_seeking | document_generation | document_analysis",
    "legal_domain": "contract | property | employment | family | criminal | general",
    "document_type_needed": "NDA | RENTAL | LEGAL_NOTICE | CUSTOM | NONE",
    "urgency": "low | medium | high",
    "complexity": "simple | moderate | complex",
    "key_entities": ["entity1", "entity2"],
    "required_information": ["info1", "info2"]
}}
"""

DOCUMENT_ANALYSIS_PROMPT = """
Analyze this legal document and provide a structured analysis:

Document Type: {document_type}
Content: {content}

Provide analysis covering:
1. Document Identification: Type and purpose.
2. key_entities: Extract all names, parties, companies, and locations.
3. project_data: Extract specific project details if present (Project Name, Description, Value, Dates, Deadlines).
4. Key Clauses: Summarize the most critical clauses.
5. Issues/Risks: Potential legal issues or liabilities.
6. Summary: Brief summary of main points.

Format the output clearly with headings.
"""

DOCUMENT_GENERATION_PROMPT = """
Generate a professional {document_type} with the following details:

User Requirements: {requirements}
Template: {template}
User Data: {user_data}
Context: {context}

Requirements:
1. Use formal legal language
2. Include all necessary clauses for {document_type}
3. Make it legally sound and enforceable in India
4. Format with proper sections and numbering
5. Include placeholders in [BRACKETS] where specific data is needed
6. Add signature blocks at the end
7. Include date fields as [DATE]

Generate the complete document now.
"""

MISSING_INFO_PROMPT = """
Analyze the request and context to identify MISSING information required to generate a valid {document_type}.

User Request: {query}
Context/Existing Data: {context}
Document Type: {document_type}

Required Fields for {document_type}:
- NDA: Party Names (Disclosing/Receiving), Addresses, Effective Date, Duration, Jurisdiction.
- RENTAL: Landlord/Tenant Names, Property Address, Rent Amount, Deposit, Lease Duration, Start Date.
- LEGAL_NOTICE: Sender/Recipient Names, Addresses, Date, Subject/Reason, Demand Amount (if applicable).
- CUSTOM: Names of Parties, Purpose, Date.

Identify strictly which fields are MISSING or AMBIGUOUS.
Return JSON:
{{
    "is_complete": boolean,
    "missing_fields": [
        {{
            "name": "field_name (e.g., 'effective_date')",
            "label": "User Friendly Label (e.g., 'Effective Date')",
            "type": "text | date | number",
            "description": "Brief explanation of why it is needed"
        }}
    ]
}}

If complete, "missing_fields" should be empty.
"""
