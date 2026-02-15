import json
from datetime import datetime
from typing import Dict, List
from .base import KnowledgeBase

def load_sample_documents(knowledge_base: KnowledgeBase):
    """Load sample government documents into the knowledge base"""
    
    # Sample government document about tax filing
    tax_document = {
        "title": "Annual Tax Filing Guide",
        "department": "Revenue Department",
        "version": "1.0",
        "last_updated": "2024-01-01",
        "content": """
        ANNUAL TAX FILING GUIDE
        
        Who needs to file:
        - All citizens with annual income above ₹2.5 lakhs
        - All businesses regardless of income level
        
        Required documents:
        - PAN card
        - Bank statements
        - Investment proofs
        - Form 16 (salary earners)
        
        Important deadlines:
        - July 31st for regular taxpayers
        - October 31st for businesses requiring audit
        
        Steps to file:
        1. Gather all financial documents
        2. Calculate taxable income
        3. Apply applicable deductions
        4. Compute tax liability
        5. File online via e-filing portal
        6. Pay any outstanding tax
        7. Download acknowledgment
        
        Penalties for late filing:
        - Up to ₹5,000 for filing after due date
        - Higher penalties for significant delays
        """
    }
    
    # Sample document about passport renewal
    passport_document = {
        "title": "Passport Renewal Process",
        "department": "Ministry of External Affairs",
        "version": "1.0",
        "last_updated": "2024-01-01",
        "content": """
        PASSPORT RENEWAL PROCESS
        
        Eligibility:
        - Citizens with expiring/expired passports
        - Valid Indian citizenship
        
        Required documents:
        - Current/old passport
        - Address proof
        - Photo identity proof
        - Birth certificate or other citizenship proof
        - Passport-sized photographs
        
        Timeline:
        - Normal: 30 days
        - Tatkal: 1 week
        
        Fees:
        - Normal renewal: ₹1,500
        - Tatkal service: Additional ₹2,000
        
        Steps:
        1. Book appointment online
        2. Fill application form
        3. Submit documents at PSK
        4. Biometric enrollment
        5. Payment of fees
        6. Track application status
        7. Collect passport
        """
    }
    
    # Add documents to knowledge base
    knowledge_base.add_document(
        doc_id="tax_filing_guide",
        content=tax_document["content"],
        metadata={
            "title": tax_document["title"],
            "department": tax_document["department"],
            "version": tax_document["version"],
            "last_updated": tax_document["last_updated"],
            "document_type": "guide"
        }
    )
    
    knowledge_base.add_document(
        doc_id="passport_renewal",
        content=passport_document["content"],
        metadata={
            "title": passport_document["title"],
            "department": passport_document["department"],
            "version": passport_document["version"],
            "last_updated": passport_document["last_updated"],
            "document_type": "procedure"
        }
    )

# Initialize with sample documents
def initialize_knowledge_base():
    kb = KnowledgeBase()
    load_sample_documents(kb)
    return kb