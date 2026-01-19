import easyocr
from typing import List, Tuple
import numpy as np
from PIL import Image

class OCRProcessor:
    def __init__(self):
        self.reader = None
    
    def initialize(self, languages: List[str] = ['en'], use_gpu: bool = False):
        if self.reader is None:
            self.reader = easyocr.Reader(languages, gpu=use_gpu)
    
    def process_image(self, image_path: str) -> List[Tuple]:
        if self.reader is None:
            self.initialize()
        
        result = self.reader.readtext(image_path)
        return result
    
    def get_text_with_boxes(self, image_path: str) -> List[dict]:
        result = self.process_image(image_path)
        texts = []
        
        for item in result:
            bbox = item[0]
            text = item[1]
            confidence = item[2]
            
            bbox_points = []
            for point in bbox:
                bbox_points.append({
                    'x': int(point[0]),
                    'y': int(point[1])
                })
            
            texts.append({
                'text': text,
                'confidence': float(confidence),
                'bbox': bbox_points
            })
        
        return texts
    
    def get_full_text(self, image_path: str) -> str:
        result = self.process_image(image_path)
        full_text = '\n'.join([item[1] for item in result])
        return full_text

ocr_processor = OCRProcessor()
