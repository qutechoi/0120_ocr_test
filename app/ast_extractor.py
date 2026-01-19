import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AntibioticResult:
    antibiotic: str
    interpretation: str  # S, I, R or empty

@dataclass
class ASTResult:
    organism: str
    results: List[AntibioticResult]
    errors: List[str] = field(default_factory=list)

@dataclass
class ExtractionLog:
    field: str
    status: str  # "success", "failed", "partial"
    message: str
    raw_text: Optional[str] = None

class ASTExtractor:
    def __init__(self):
        # VITEK 장비에서 사용되는 균종명 패턴 (약어 포함)
        self.organism_patterns = [
            # Escherichia coli
            (r'(?i)Esch\.?\s*coli', 'Esch.coli'),
            (r'(?i)E\.?\s*coli', 'E.coli'),
            (r'(?i)Escherichia\s+coli', 'Escherichia coli'),
            # Klebsiella pneumoniae
            (r'(?i)Kleb\.?\s*pneumoniae', 'Kleb.pneumoniae'),
            (r'(?i)K\.?\s*pneumoniae', 'K.pneumoniae'),
            (r'(?i)Klebsiella\s+pneumoniae', 'Klebsiella pneumoniae'),
            # Staphylococcus aureus
            (r'(?i)Staph\.?\s*aureus', 'Staph.aureus'),
            (r'(?i)S\.?\s*aureus', 'S.aureus'),
            (r'(?i)Staphylococcus\s+aureus', 'Staphylococcus aureus'),
            # Pseudomonas aeruginosa
            (r'(?i)Pseudo\.?\s*aeruginosa', 'Pseudo.aeruginosa'),
            (r'(?i)P\.?\s*aeruginosa', 'P.aeruginosa'),
            (r'(?i)Pseudomonas\s+aeruginosa', 'Pseudomonas aeruginosa'),
            # Enterococcus faecalis/faecium
            (r'(?i)Enterococcus\s+faecalis', 'Enterococcus faecalis'),
            (r'(?i)Enterococcus\s+faecium', 'Enterococcus faecium'),
            (r'(?i)E\.?\s*faecalis', 'E.faecalis'),
            (r'(?i)E\.?\s*faecium', 'E.faecium'),
            # Acinetobacter baumannii
            (r'(?i)Acinetobacter\s+baumannii', 'Acinetobacter baumannii'),
            (r'(?i)A\.?\s*baumannii', 'A.baumannii'),
            # Proteus mirabilis
            (r'(?i)Proteus\s+mirabilis', 'Proteus mirabilis'),
            (r'(?i)P\.?\s*mirabilis', 'P.mirabilis'),
            # Serratia marcescens
            (r'(?i)Serratia\s+marcescens', 'Serratia marcescens'),
            (r'(?i)S\.?\s*marcescens', 'S.marcescens'),
            # Enterobacter cloacae
            (r'(?i)Enterobacter\s+cloacae', 'Enterobacter cloacae'),
            (r'(?i)E\.?\s*cloacae', 'E.cloacae'),
            # Citrobacter freundii
            (r'(?i)Citrobacter\s+freundii', 'Citrobacter freundii'),
            (r'(?i)C\.?\s*freundii', 'C.freundii'),
            # Streptococcus
            (r'(?i)Streptococcus\s+pneumoniae', 'Streptococcus pneumoniae'),
            (r'(?i)Strep\.?\s*pneumoniae', 'Strep.pneumoniae'),
            # MRSA
            (r'(?i)MRSA', 'MRSA'),
            (r'(?i)MSSA', 'MSSA'),
        ]

        # 항생제 목록 (복합제 포함, 슬래시 유지)
        self.antibiotic_list = [
            # Penicillins
            'Ampicillin', 'Amoxicillin', 'Penicillin', 'Piperacillin',
            'Oxacillin', 'Nafcillin', 'Ticarcillin',
            # Beta-lactam combinations
            'Amoxicillin/Clavulanic Acid', 'Amoxicillin/Clavulanate',
            'Ampicillin/Sulbactam', 'Piperacillin/Tazobactam',
            'Ticarcillin/Clavulanic Acid', 'Ticarcillin/Clavulanate',
            # Cephalosporins - 1st gen
            'Cefazolin', 'Cephalothin', 'Cephalexin',
            # Cephalosporins - 2nd gen
            'Cefuroxime', 'Cefoxitin', 'Cefaclor', 'Cefotetan',
            # Cephalosporins - 3rd gen
            'Cefotaxime', 'Ceftazidime', 'Ceftriaxone', 'Cefixime', 'Cefpodoxime',
            # Cephalosporins - 4th gen
            'Cefepime',
            # Cephalosporins - 5th gen
            'Ceftaroline', 'Ceftobiprole',
            # Cephalosporin combinations
            'Ceftazidime/Avibactam', 'Ceftolozane/Tazobactam',
            # Carbapenems
            'Imipenem', 'Meropenem', 'Ertapenem', 'Doripenem',
            # Monobactams
            'Aztreonam',
            # Fluoroquinolones
            'Ciprofloxacin', 'Levofloxacin', 'Moxifloxacin', 'Ofloxacin',
            'Norfloxacin', 'Gatifloxacin', 'Gemifloxacin',
            # Aminoglycosides
            'Gentamicin', 'Amikacin', 'Tobramycin', 'Streptomycin',
            'Kanamycin', 'Netilmicin',
            # Tetracyclines
            'Tetracycline', 'Doxycycline', 'Minocycline', 'Tigecycline',
            # Macrolides
            'Erythromycin', 'Azithromycin', 'Clarithromycin',
            # Lincosamides
            'Clindamycin',
            # Glycopeptides
            'Vancomycin', 'Teicoplanin',
            # Oxazolidinones
            'Linezolid', 'Tedizolid',
            # Lipopeptides
            'Daptomycin',
            # Sulfonamides/Trimethoprim
            'Trimethoprim/Sulfamethoxazole', 'Trimethoprim', 'Sulfamethoxazole',
            'Co-trimoxazole', 'TMP/SMX',
            # Nitrofurans
            'Nitrofurantoin',
            # Polymyxins
            'Colistin', 'Polymyxin B',
            # Others
            'Chloramphenicol', 'Rifampin', 'Rifampicin', 'Fosfomycin',
            'Metronidazole', 'Quinupristin/Dalfopristin', 'Fusidic Acid',
        ]

        # 항생제 약어 매핑
        self.antibiotic_abbreviations = {
            'AMP': 'Ampicillin',
            'AMX': 'Amoxicillin',
            'AMC': 'Amoxicillin/Clavulanic Acid',
            'SAM': 'Ampicillin/Sulbactam',
            'TZP': 'Piperacillin/Tazobactam',
            'PIP': 'Piperacillin',
            'CZO': 'Cefazolin',
            'CFZ': 'Cefazolin',
            'CXM': 'Cefuroxime',
            'FOX': 'Cefoxitin',
            'CTX': 'Cefotaxime',
            'CAZ': 'Ceftazidime',
            'CRO': 'Ceftriaxone',
            'FEP': 'Cefepime',
            'IPM': 'Imipenem',
            'MEM': 'Meropenem',
            'ETP': 'Ertapenem',
            'ATM': 'Aztreonam',
            'CIP': 'Ciprofloxacin',
            'LVX': 'Levofloxacin',
            'MXF': 'Moxifloxacin',
            'GEN': 'Gentamicin',
            'AMK': 'Amikacin',
            'TOB': 'Tobramycin',
            'TET': 'Tetracycline',
            'DOX': 'Doxycycline',
            'MIN': 'Minocycline',
            'TGC': 'Tigecycline',
            'ERY': 'Erythromycin',
            'AZM': 'Azithromycin',
            'CLI': 'Clindamycin',
            'VAN': 'Vancomycin',
            'LNZ': 'Linezolid',
            'DAP': 'Daptomycin',
            'SXT': 'Trimethoprim/Sulfamethoxazole',
            'NIT': 'Nitrofurantoin',
            'NIF': 'Nitrofurantoin',
            'COL': 'Colistin',
            'CHL': 'Chloramphenicol',
            'RIF': 'Rifampin',
            'FOS': 'Fosfomycin',
        }

        self.valid_interpretations = {'S', 'I', 'R'}
        self.extraction_logs: List[ExtractionLog] = []

    def extract_from_ocr_results(self, ocr_results: List[dict]) -> ASTResult:
        """OCR 결과에서 AST 데이터 추출"""
        self.extraction_logs = []
        errors = []

        try:
            # 1. Organism 추출
            organism = self._extract_organism(ocr_results)
            if not organism:
                error_msg = "Organism not found in OCR results"
                logger.warning(error_msg)
                errors.append(error_msg)
                self.extraction_logs.append(ExtractionLog(
                    field="organism",
                    status="failed",
                    message=error_msg,
                    raw_text=self._get_full_text(ocr_results)[:200]
                ))
            else:
                self.extraction_logs.append(ExtractionLog(
                    field="organism",
                    status="success",
                    message=f"Found organism: {organism}"
                ))

            # 2. 항생제 결과 추출 (다중 컬럼 지원)
            antibiotic_results = self._extract_antibiotics(ocr_results)

            if not antibiotic_results:
                error_msg = "No antibiotic results found"
                logger.warning(error_msg)
                errors.append(error_msg)
                self.extraction_logs.append(ExtractionLog(
                    field="antibiotics",
                    status="failed",
                    message=error_msg
                ))
            else:
                self.extraction_logs.append(ExtractionLog(
                    field="antibiotics",
                    status="success",
                    message=f"Found {len(antibiotic_results)} antibiotic results"
                ))

            logger.info(f"Extraction complete: organism={organism}, antibiotics={len(antibiotic_results)}")

            return ASTResult(
                organism=organism or "",
                results=antibiotic_results,
                errors=errors
            )

        except Exception as e:
            error_msg = f"Critical error in AST extraction: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self.extraction_logs.append(ExtractionLog(
                field="extraction",
                status="failed",
                message=error_msg
            ))
            return ASTResult(organism="", results=[], errors=[error_msg])

    def _get_full_text(self, ocr_results: List[dict]) -> str:
        """OCR 결과에서 전체 텍스트 추출"""
        return ' '.join([item.get('text', '') for item in ocr_results])

    def _extract_organism(self, ocr_results: List[dict]) -> Optional[str]:
        """균종명 추출"""
        try:
            # 개별 텍스트 블록에서 검색
            for item in ocr_results:
                text = item.get('text', '').strip()
                for pattern, normalized in self.organism_patterns:
                    if re.search(pattern, text):
                        logger.info(f"Found organism: {text} -> normalized: {normalized}")
                        return text  # 원본 텍스트 반환

            # 전체 텍스트에서 검색
            full_text = self._get_full_text(ocr_results)
            for pattern, normalized in self.organism_patterns:
                match = re.search(pattern, full_text)
                if match:
                    logger.info(f"Found organism in full text: {match.group(0)}")
                    return match.group(0)

            return None

        except Exception as e:
            logger.error(f"Error extracting organism: {str(e)}", exc_info=True)
            return None

    def _extract_antibiotics(self, ocr_results: List[dict]) -> List[AntibioticResult]:
        """항생제 결과 추출 (행 기반 우선)"""
        try:
            # Y 좌표로 정렬
            sorted_results = self._sort_by_position(ocr_results)

            # 결과 저장 (항생제명 -> AntibioticResult)
            results_map: Dict[str, AntibioticResult] = {}

            # 1차: 행 기반 추출 (같은 행에서 Antibiotic-MIC-INT 순서)
            row_results = self._extract_from_rows(sorted_results)
            for result in row_results:
                if result.antibiotic not in results_map:
                    results_map[result.antibiotic] = result
                    logger.info(f"Row extraction: {result.antibiotic} -> {result.interpretation or 'N/A'}")
                elif result.interpretation and not results_map[result.antibiotic].interpretation:
                    # 기존에 INT가 없었으면 업데이트
                    results_map[result.antibiotic] = result
                    logger.info(f"Updated INT for {result.antibiotic}: {result.interpretation}")

            # 2차: 컬럼 기반 추출 (행 기반에서 못 찾은 것 보충)
            columns = self._group_by_columns(sorted_results)
            logger.info(f"Detected {len(columns)} columns")

            for col_idx, col_items in enumerate(columns):
                col_results = self._extract_from_column(col_items, col_idx)
                for result in col_results:
                    if result.antibiotic not in results_map:
                        results_map[result.antibiotic] = result
                    elif result.interpretation and not results_map[result.antibiotic].interpretation:
                        # 기존에 INT가 없었으면 업데이트
                        results_map[result.antibiotic] = result
                        logger.info(f"Column {col_idx} updated INT for {result.antibiotic}: {result.interpretation}")

            return list(results_map.values())

        except Exception as e:
            logger.error(f"Error extracting antibiotics: {str(e)}", exc_info=True)
            return []

    def _sort_by_position(self, ocr_results: List[dict]) -> List[dict]:
        """Y 좌표 기준으로 정렬"""
        def get_y_center(item):
            bbox = item.get('bbox', [])
            if bbox and len(bbox) >= 4:
                return (bbox[0].get('y', 0) + bbox[2].get('y', 0)) / 2
            return 0

        return sorted(ocr_results, key=get_y_center)

    def _group_by_columns(self, ocr_results: List[dict], num_columns: int = 3) -> List[List[dict]]:
        """X 좌표 기준으로 컬럼 그룹화"""
        if not ocr_results:
            return []

        # X 좌표 수집
        x_centers = []
        for item in ocr_results:
            bbox = item.get('bbox', [])
            if bbox and len(bbox) >= 4:
                center_x = (bbox[0].get('x', 0) + bbox[1].get('x', 0)) / 2
                x_centers.append((center_x, item))

        if not x_centers:
            return [ocr_results]

        # X 범위 계산
        min_x = min(x for x, _ in x_centers)
        max_x = max(x for x, _ in x_centers)

        if max_x == min_x:
            return [ocr_results]

        # 컬럼 너비 계산
        col_width = (max_x - min_x) / num_columns

        columns = [[] for _ in range(num_columns)]

        for x, item in x_centers:
            col_idx = min(int((x - min_x) / col_width), num_columns - 1)
            columns[col_idx].append(item)

        # 빈 컬럼 제거
        columns = [col for col in columns if col]

        # 각 컬럼 내에서 Y 좌표로 정렬
        for col in columns:
            col.sort(key=lambda item: self._get_y_center(item))

        return columns

    def _get_y_center(self, item: dict) -> float:
        """아이템의 Y 중심 좌표 반환"""
        bbox = item.get('bbox', [])
        if bbox and len(bbox) >= 4:
            return (bbox[0].get('y', 0) + bbox[2].get('y', 0)) / 2
        return 0

    def _get_x_center(self, item: dict) -> float:
        """아이템의 X 중심 좌표 반환"""
        bbox = item.get('bbox', [])
        if bbox and len(bbox) >= 4:
            return (bbox[0].get('x', 0) + bbox[1].get('x', 0)) / 2
        return 0

    def _extract_from_column(self, items: List[dict], col_idx: int) -> List[AntibioticResult]:
        """단일 컬럼에서 항생제-해석 쌍 추출"""
        results = []

        for i, item in enumerate(items):
            text = item.get('text', '').strip()

            # 항생제명 확인
            antibiotic = self._match_antibiotic(text)
            if antibiotic:
                # 다음 아이템에서 해석 찾기
                interpretation = self._find_interpretation_nearby(items, i)

                results.append(AntibioticResult(
                    antibiotic=antibiotic,
                    interpretation=interpretation or ""
                ))
                logger.info(f"Column {col_idx}: {antibiotic} -> {interpretation or 'N/A'}")

        return results

    def _extract_from_rows(self, ocr_results: List[dict]) -> List[AntibioticResult]:
        """같은 행에서 항생제-해석 쌍 추출"""
        results = []

        # Y 좌표로 행 그룹화
        rows = self._group_by_rows(ocr_results)
        logger.info(f"Grouped into {len(rows)} rows")

        for row_idx, row in enumerate(rows):
            # 행 내에서 X 좌표로 정렬
            row.sort(key=lambda item: self._get_x_center(item))

            # 행 내용 로깅
            row_texts = [item.get('text', '').strip() for item in row]
            logger.debug(f"Row {row_idx}: {row_texts}")

            # 항생제와 해석 쌍 찾기
            for i, item in enumerate(row):
                text = item.get('text', '').strip()
                antibiotic = self._match_antibiotic(text)

                if antibiotic:
                    # 같은 행 전체에서 해석 찾기 (MIC 값 건너뛰기)
                    interpretation = None
                    remaining_texts = [row[j].get('text', '').strip() for j in range(i + 1, len(row))]
                    logger.info(f"Looking for INT after '{antibiotic}': {remaining_texts}")

                    for j in range(i + 1, len(row)):
                        next_text = row[j].get('text', '').strip()
                        # S, I, R 단독 또는 포함 여부 확인
                        extracted_int = self._extract_interpretation_from_text(next_text)
                        if extracted_int:
                            interpretation = extracted_int
                            logger.info(f"Found INT '{interpretation}' for '{antibiotic}'")
                            break

                    if not interpretation:
                        logger.warning(f"No INT found for '{antibiotic}'")

                    results.append(AntibioticResult(
                        antibiotic=antibiotic,
                        interpretation=interpretation or ""
                    ))

        return results

    def _extract_interpretation_from_text(self, text: str) -> Optional[str]:
        """텍스트에서 해석(S/I/R) 추출"""
        original_text = text
        text = text.strip().upper()

        # 정확히 S, I, R인 경우
        if text in self.valid_interpretations:
            return text

        # 단일 문자인 경우
        if len(text) == 1:
            if text in self.valid_interpretations:
                return text
            # OCR 오인식 보정: 5->S, 1->I 등
            ocr_corrections = {'5': 'S', '1': 'I', '|': 'I', 'L': 'I'}
            if text in ocr_corrections:
                corrected = ocr_corrections[text]
                logger.debug(f"OCR correction: '{original_text}' -> '{corrected}'")
                return corrected

        # 공백이나 다른 문자와 함께 있는 경우 (예: "S ", " R")
        for interp in self.valid_interpretations:
            if text == interp or text.startswith(interp + ' ') or text.endswith(' ' + interp):
                return interp

        # MIC 값과 함께 있는 경우 (예: "<=2 S", "S<=2", ">4R")
        for interp in self.valid_interpretations:
            # 끝에 S/I/R이 있는 경우
            if text.endswith(interp):
                return interp
            # 시작에 S/I/R이 있는 경우
            if text.startswith(interp) and len(text) > 1 and not text[1].isalpha():
                return interp

        # 괄호 안의 해석 (예: "(S)", "[R]")
        import re
        match = re.search(r'[\(\[]([SIR])[\)\]]', text)
        if match:
            return match.group(1)

        return None

    def _group_by_rows(self, ocr_results: List[dict], threshold: float = 25) -> List[List[dict]]:
        """Y 좌표 기준으로 행 그룹화"""
        if not ocr_results:
            return []

        sorted_items = sorted(ocr_results, key=self._get_y_center)
        rows = []
        current_row = [sorted_items[0]]
        current_y = self._get_y_center(sorted_items[0])

        for item in sorted_items[1:]:
            item_y = self._get_y_center(item)
            if abs(item_y - current_y) <= threshold:
                current_row.append(item)
            else:
                rows.append(current_row)
                current_row = [item]
                current_y = item_y

        if current_row:
            rows.append(current_row)

        return rows

    def _match_antibiotic(self, text: str) -> Optional[str]:
        """텍스트에서 항생제명 매칭"""
        text_clean = text.strip()
        text_upper = text_clean.upper()

        # 약어 매칭
        if text_upper in self.antibiotic_abbreviations:
            return self.antibiotic_abbreviations[text_upper]

        # 전체 이름 매칭 (대소문자 무시)
        text_lower = text_clean.lower()
        for antibiotic in self.antibiotic_list:
            if antibiotic.lower() in text_lower or text_lower in antibiotic.lower():
                # 슬래시 포함 항생제 처리
                if '/' in antibiotic:
                    # 복합제 이름이 부분적으로 매칭되는 경우
                    parts = antibiotic.lower().split('/')
                    if any(part in text_lower for part in parts):
                        return antibiotic
                elif len(text_clean) >= 3:  # 최소 3글자 이상
                    return antibiotic

        # 슬래시가 포함된 텍스트 직접 처리
        if '/' in text_clean:
            return text_clean

        return None

    def _find_interpretation_nearby(self, items: List[dict], idx: int,
                                     search_range: int = 5) -> Optional[str]:
        """주변에서 해석(S/I/R) 찾기"""
        # 아래쪽 검색 (MIC 값 건너뛰고 INT 찾기)
        for i in range(idx + 1, min(len(items), idx + search_range + 1)):
            text = items[i].get('text', '').strip().upper()
            extracted = self._extract_interpretation_from_text(text)
            if extracted:
                return extracted

        # 위쪽 검색
        for i in range(idx - 1, max(-1, idx - search_range - 1), -1):
            text = items[i].get('text', '').strip().upper()
            extracted = self._extract_interpretation_from_text(text)
            if extracted:
                return extracted

        return None

    def _is_interpretation(self, text: str) -> bool:
        """해석 값인지 확인"""
        return text.strip().upper() in self.valid_interpretations

    def get_extraction_logs(self) -> List[dict]:
        """추출 로그 반환"""
        return [
            {
                "field": log.field,
                "status": log.status,
                "message": log.message,
                "raw_text": log.raw_text
            }
            for log in self.extraction_logs
        ]

    def to_json(self, result: ASTResult) -> dict:
        """JSON 형식으로 변환"""
        return {
            "organism": result.organism,
            "results": [
                {
                    "antibiotic": r.antibiotic,
                    "interpretation": r.interpretation if r.interpretation else None
                }
                for r in result.results
            ],
            "errors": result.errors if result.errors else None,
            "extraction_logs": self.get_extraction_logs()
        }

    def to_csv(self, result: ASTResult) -> str:
        """CSV 형식으로 변환 (슬래시 유지)"""
        lines = ["organism,antibiotic,interpretation"]

        for r in result.results:
            # CSV에서 쉼표 처리를 위해 따옴표로 감싸기
            organism = f'"{result.organism}"' if ',' in result.organism else result.organism
            antibiotic = f'"{r.antibiotic}"' if ',' in r.antibiotic or '/' in r.antibiotic else r.antibiotic
            interpretation = r.interpretation if r.interpretation else ""

            lines.append(f"{organism},{antibiotic},{interpretation}")

        return '\n'.join(lines)


# 싱글톤 인스턴스
ast_extractor = ASTExtractor()
