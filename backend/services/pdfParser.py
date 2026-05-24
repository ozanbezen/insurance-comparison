"""
PDF Parser Service - Flask Version
Extracts structured data from PDF files and maps to known titles
"""

import os
import re
from PyPDF2 import PdfReader
from datetime import datetime

class PDFParserService:
    """PDF parsing and data extraction"""
    
    @staticmethod
    def load_valid_titles():
        """Load valid titles from config file"""
        try:
            titles_path = os.path.join(os.path.dirname(__file__), '../config/titles.txt')
            with open(titles_path, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f.readlines() if line.strip()]
        except Exception as e:
            print(f"Error loading titles.txt: {e}")
            return []
    
    @staticmethod
    def parse_policy_pdf(file_path, policy_name):
        """
        Parse PDF file and extract structured policy data
        
        Args:
            file_path: Path to PDF file
            policy_name: Policy identifier
            
        Returns:
            dict: { 'policyName': str, 'data': {...}, 'pageCount': int, ... }
        """
        try:
            # Validate file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"PDF file not found: {file_path}")
            
            # Read PDF
            pdf_reader = PdfReader(file_path)
            num_pages = len(pdf_reader.pages)
            
            # Extract text from all pages
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
            
            if not text.strip():
                raise ValueError("No text content extracted from PDF")
            
            # Parse data
            parsed_data = PDFParserService._extract_data_from_text(text)
            
            return {
                'policyName': policy_name,
                'data': parsed_data,
                'pageCount': num_pages,
                'extractedAt': datetime.utcnow().isoformat() + 'Z'
            }
        except Exception as e:
            raise Exception(f"Failed to parse PDF \"{policy_name}\": {str(e)}")
    
    @staticmethod
    def _extract_data_from_text(text):
        """
        Extract key-value pairs from PDF text
        Matches against known titles from titles.txt
        
        Args:
            text: Text extracted from PDF
            
        Returns:
            dict: Extracted data { title: value, ... }
        """
        valid_titles = PDFParserService.load_valid_titles()
        extracted_data = {}
        
        for title in valid_titles:
            # Try patterns to find corresponding value
            patterns = [
                rf"{re.escape(title)}[:\s]+([^\n]+)",
                rf"{re.escape(title)}\s+([^\n]+)"
            ]
            
            found = False
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match and match.group(1):
                    value = match.group(1).strip()
                    if value and len(value) < 500:
                        extracted_data[title] = value
                        found = True
                        break
            
            if not found:
                extracted_data[title] = 'N/A'
        
        return extracted_data
    
    @staticmethod
    def validate_parsed_policy(parsed_policy):
        """
        Validate parsed policy data
        
        Returns:
            dict: { 'valid': bool, 'errors': [], 'dataFieldCount': int }
        """
        errors = []
        
        if not parsed_policy.get('policyName') or not isinstance(parsed_policy.get('policyName'), str):
            errors.append('Invalid or missing policyName')
        
        if not parsed_policy.get('data') or not isinstance(parsed_policy.get('data'), dict):
            errors.append('Invalid or missing data object')
        
        if isinstance(parsed_policy.get('data'), dict) and len(parsed_policy['data']) == 0:
            errors.append('Parsed data is empty')
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'dataFieldCount': len(parsed_policy.get('data', {}))
        }
