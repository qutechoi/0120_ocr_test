# OCR AST Extractor

> **주의: 이 프로젝트는 테스트 및 개념 검증(PoC) 목적으로 제작된 미완성본입니다.**
> 프로덕션 환경에서의 사용은 권장하지 않습니다.

VITEK 등 의료 장비에서 출력된 AST(Antimicrobial Susceptibility Testing, 항생제 감수성 검사) 결과 이미지를 OCR로 분석하여 구조화된 데이터로 추출하는 웹 애플리케이션입니다.

## 주요 기능

- 이미지 업로드 (드래그 앤 드롭 지원)
- EasyOCR 기반 텍스트 추출
- AST 결과 자동 파싱
  - 균종명(Organism) 인식
  - 항생제명 인식 (100+ 항생제, 약어 지원)
  - 감수성 해석(S/I/R) 추출
- JSON/CSV 형식 출력
- 배치 처리 지원

## 기술 스택

| 영역 | 기술 |
|------|------|
| Backend | FastAPI 0.109.0 |
| OCR Engine | EasyOCR 1.7.1 |
| Image Processing | Pillow 10.2.0 |
| Template | Jinja2 |
| Async I/O | aiofiles |

## 설치

```bash
# 가상환경 생성 (권장)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 또는
venv\Scripts\activate  # Windows

# 의존성 설치
pip install -r requirements.txt
```

## 실행

```bash
python app/main.py
```

브라우저에서 http://localhost:8000 접속

## API 엔드포인트

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/` | 메인 페이지 |
| POST | `/upload` | 이미지 업로드 및 기본 OCR |
| POST | `/extract` | 커스텀 필드 추출 |
| POST | `/extract_ast` | 단일 이미지 AST 추출 |
| POST | `/extract_ast_batch` | 다중 이미지 배치 AST 추출 |
| GET | `/extraction_logs/{file_id}` | 추출 로그 조회 |
| DELETE | `/cleanup/{file_id}` | 업로드 파일 삭제 |

### AST 추출 예시

```bash
# 단일 이미지
curl -X POST -F "file=@sample.jpg" -F "format=json" http://localhost:8000/extract_ast

# 배치 처리
curl -X POST -F "files=@image1.jpg" -F "files=@image2.jpg" -F "format=csv" http://localhost:8000/extract_ast_batch
```

### 응답 예시

```json
{
  "status": "success",
  "format": "json",
  "data": {
    "organism": "Esch.coli",
    "results": [
      {"antibiotic": "Ampicillin", "interpretation": "S"},
      {"antibiotic": "Cefazolin", "interpretation": "S"},
      {"antibiotic": "Imipenem", "interpretation": "S"}
    ]
  }
}
```

## 프로젝트 구조

```
0120_ocr_test/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 엔트리 포인트
│   ├── ocr.py               # EasyOCR 래퍼
│   ├── extractor.py         # 일반 필드 추출 (이메일, 전화번호 등)
│   ├── ast_extractor.py     # AST 결과 추출 (핵심 모듈)
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── style.css
│       └── app.js
├── uploads/                  # 업로드 이미지 임시 저장
├── venv/                     # 가상환경
├── requirements.txt
├── sample.jpg                # 테스트용 샘플 이미지
└── README.md
```

## 지원 균종 (일부)

- Escherichia coli (E.coli)
- Klebsiella pneumoniae
- Staphylococcus aureus (MRSA/MSSA)
- Pseudomonas aeruginosa
- Enterococcus faecalis/faecium
- Acinetobacter baumannii
- 기타 20+ 균종

## 지원 항생제 (일부)

- Penicillins: Ampicillin, Amoxicillin, Piperacillin
- Cephalosporins: Cefazolin, Cefotaxime, Ceftazidime, Cefepime
- Carbapenems: Imipenem, Meropenem, Ertapenem
- Aminoglycosides: Gentamicin, Amikacin, Tobramycin
- Fluoroquinolones: Ciprofloxacin, Levofloxacin
- 기타 100+ 항생제 (약어 지원: AMP, GEN, CIP 등)

## 알려진 제한사항

- OCR 정확도는 이미지 품질에 크게 의존
- 복잡한 테이블 레이아웃에서 INT(해석) 추출 실패 가능
- 한글 균종명은 지원하지 않음
- GPU 미사용 시 처리 속도 저하

## 향후 개선 예정

- [ ] INT 추출 정확도 개선
- [ ] 다양한 AST 장비 포맷 지원
- [ ] 한글 균종명 지원
- [ ] 웹 UI 개선
- [ ] 결과 검증 및 수동 교정 기능

## 라이선스

테스트 목적으로 제작되었으며, 별도의 라이선스를 명시하지 않습니다.
