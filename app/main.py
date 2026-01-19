from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
import aiofiles
import os
import logging
from pathlib import Path
import uuid
from typing import List, Optional
from app.ocr import ocr_processor
from app.extractor import field_extractor
from app.ast_extractor import ast_extractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="OCR Form Filler - AST Extractor")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    file_ext = file.filename.split('.')[-1] if file.filename else 'jpg'
    file_path = UPLOAD_DIR / f"{file_id}.{file_ext}"

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    try:
        ocr_results = ocr_processor.get_text_with_boxes(str(file_path))
        extracted_fields = field_extractor.extract_from_ocr_results(ocr_results)

        return {
            "status": "success",
            "file_id": file_id,
            "ocr_results": ocr_results,
            "extracted_fields": extracted_fields,
            "full_text": ocr_processor.get_full_text(str(file_path))
        }
    except Exception as e:
        logger.error(f"Upload error: {str(e)}", exc_info=True)
        return {"status": "error", "message": str(e)}

@app.post("/extract")
async def extract_custom_fields(data: dict):
    full_text = data.get("full_text", "")
    custom_fields = {}

    for field_name, keyword in data.get("custom_fields", {}).items():
        value = field_extractor.extract_custom_field(full_text, keyword)
        if value:
            custom_fields[field_name] = value

    return {"custom_fields": custom_fields}

@app.delete("/cleanup/{file_id}")
async def cleanup_file(file_id: str):
    for file_path in UPLOAD_DIR.glob(f"{file_id}.*"):
        file_path.unlink()
    return {"status": "success"}

@app.post("/extract_ast")
async def extract_ast(file: UploadFile = File(...), format: str = "json"):
    """단일 이미지에서 AST 결과 추출"""
    file_id = str(uuid.uuid4())
    file_ext = file.filename.split('.')[-1] if file.filename else 'jpg'
    file_path = UPLOAD_DIR / f"{file_id}.{file_ext}"

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    try:
        logger.info(f"Processing AST extraction for file: {file_id}")
        ocr_results = ocr_processor.get_text_with_boxes(str(file_path))
        ast_result = ast_extractor.extract_from_ocr_results(ocr_results)

        if format.lower() == "csv":
            csv_data = ast_extractor.to_csv(ast_result)
            return {
                "status": "success",
                "format": "csv",
                "data": csv_data,
                "file_id": file_id,
                "extraction_logs": ast_extractor.get_extraction_logs()
            }
        else:
            json_data = ast_extractor.to_json(ast_result)
            return {
                "status": "success",
                "format": "json",
                "data": json_data,
                "file_id": file_id
            }
    except Exception as e:
        logger.error(f"AST extraction error: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "message": str(e),
            "extraction_logs": ast_extractor.get_extraction_logs()
        }

@app.post("/extract_ast_batch")
async def extract_ast_batch(files: List[UploadFile] = File(...), format: str = "json"):
    """여러 이미지에서 AST 결과 일괄 추출 (배치 처리)"""
    results = []
    errors = []

    for idx, file in enumerate(files):
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if file.filename else 'jpg'
        file_path = UPLOAD_DIR / f"{file_id}.{file_ext}"

        try:
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)

            logger.info(f"Batch processing file {idx + 1}/{len(files)}: {file.filename}")
            ocr_results = ocr_processor.get_text_with_boxes(str(file_path))
            ast_result = ast_extractor.extract_from_ocr_results(ocr_results)

            if format.lower() == "csv":
                data = ast_extractor.to_csv(ast_result)
            else:
                data = ast_extractor.to_json(ast_result)

            results.append({
                "file_id": file_id,
                "filename": file.filename,
                "status": "success",
                "data": data,
                "extraction_logs": ast_extractor.get_extraction_logs()
            })

        except Exception as e:
            logger.error(f"Batch extraction error for {file.filename}: {str(e)}", exc_info=True)
            errors.append({
                "filename": file.filename,
                "error": str(e),
                "extraction_logs": ast_extractor.get_extraction_logs()
            })

    return {
        "status": "completed",
        "total": len(files),
        "successful": len(results),
        "failed": len(errors),
        "format": format,
        "results": results,
        "errors": errors
    }

@app.get("/extraction_logs/{file_id}")
async def get_extraction_logs(file_id: str):
    """특정 추출 작업의 로그 조회"""
    return {
        "file_id": file_id,
        "logs": ast_extractor.get_extraction_logs()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
