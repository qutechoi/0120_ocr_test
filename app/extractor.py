import re
from typing import Dict, List, Optional
from datetime import datetime

class FieldExtractor:
    def __init__(self):
        self.field_patterns = {
            'name': [
                r'(?i)(?:name\s*[:=]\s*)|name',
                r'(?i)(?:full\s*name\s*[:=]\s*)',
            ],
            'email': [
                r'[\w\.-]+@[\w\.-]+\.\w+',
                r'(?i)(?:email\s*[:=]\s*)|email',
            ],
            'phone': [
                r'\+?[\d\s\-\(\)]{10,}',
                r'(?i)(?:phone\s*[:=]\s*)|phone|mobile',
            ],
            'date': [
                r'\d{1,4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,4}',
                r'\d{1,2}\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}',
                r'(?i)(?:date\s*[:=]\s*)|date',
            ],
            'address': [
                r'(?i)(?:address\s*[:=]\s*)|address',
            ],
            'company': [
                r'(?i)(?:company\s*[:=]\s*)|company|organization',
            ],
            'id': [
                r'(?i)(?:id\s*[:=]\s*)|id|identification',
            ],
            'invoice': [
                r'(?i)(?:invoice\s*[:=]\s*)|invoice',
            ],
        }
    
    def extract_from_ocr_results(self, ocr_results: List[dict]) -> Dict[str, str]:
        extracted_fields = {}
        full_text = ' '.join([item['text'] for item in ocr_results])
        
        for field_name, patterns in self.field_patterns.items():
            value = self._extract_field(full_text, patterns, ocr_results)
            if value:
                extracted_fields[field_name] = value
        
        return extracted_fields
    
    def _extract_field(self, text: str, patterns: List[str], ocr_results: List[dict]) -> Optional[str]:
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                matched_text = match.group(0)
                value = self._clean_value(matched_text, pattern)
                if value:
                    return value
        
        return None
    
    def _clean_value(self, value: str, pattern: str) -> Optional[str]:
        if 'email' in pattern.lower():
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', value)
            if email_match:
                return email_match.group(0)
        
        elif 'date' in pattern.lower():
            date_match = re.search(r'\d{1,4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,4}', value)
            if date_match:
                return date_match.group(0)
        
        elif 'phone' in pattern.lower():
            phone_match = re.search(r'\+?[\d\s\-\(\)]{10,}', value)
            if phone_match:
                return phone_match.group(0)
        
        return value.strip()
    
    def extract_custom_field(self, text: str, keyword: str) -> Optional[str]:
        pattern = re.compile(rf'(?i)(?:{re.escape(keyword)}\s*[:=]\s*)(.*?)(?=\n|$)', re.MULTILINE)
        match = pattern.search(text)
        
        if match:
            return match.group(1).strip()
        
        return None

field_extractor = FieldExtractor()
