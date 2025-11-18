from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Dict, List, Optional
from pydantic import BaseModel
import pandas as pd
import io
import uuid
from datetime import datetime
import os
import logging
import hashlib
import time

# Import custom modules
from mapping_engine import MappingEngine, apply_column_mappings, filter_pass_only
from form_generator import generate_validation_form
from database import init_db_pool, close_db_pool
import db_operations
from custom_swagger import get_custom_swagger_ui_html

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CSR Validation Form Generator",
    description="Generate pharmaceutical validation forms from Excel tracking files",
    version="1.0.0",
    docs_url=None,  # Disable default docs
    redoc_url="/redoc",
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for current session
uploaded_files: Dict[str, Dict] = {}
generated_forms: Dict[str, Dict] = {}

# Ensure required directories exist
os.makedirs("uploads", exist_ok=True)
os.makedirs("exports", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Mount static files for custom Swagger UI styling
app.mount("/static", StaticFiles(directory="static"), name="static")


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize database connection pool on startup"""
    try:
        init_db_pool(min_conn=2, max_conn=10)
        logger.info("Application started successfully")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connections on shutdown"""
    close_db_pool()
    logger.info("Application shutdown complete")


# Pydantic models for request/response
class ProcessRequest(BaseModel):
    upload_id: str
    selected_sheets: List[str]
    mappings: Dict[str, Dict]
    config: Dict


class SheetInfo(BaseModel):
    name: str
    row_count: int
    columns: List[str]


class UploadResponse(BaseModel):
    upload_id: str
    filename: str
    sheets: List[SheetInfo]


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """Custom Swagger UI with dark theme"""
    return get_custom_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - API Documentation"
    )


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "CSR Validation Form Generator",
        "version": "1.0.0"
    }


@app.post("/api/upload", response_model=UploadResponse)
async def upload_excel(file: UploadFile = File(...)):
    """
    Upload and parse Excel file
    Returns upload_id and sheet information
    """
    try:
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls')):
            raise HTTPException(
                status_code=400,
                detail="Only Excel files (.xlsx, .xls) are allowed"
            )

        # Read file contents
        contents = await file.read()
        excel_file = io.BytesIO(contents)

        # Calculate file hash for duplicate detection
        file_hash = hashlib.md5(contents).hexdigest()

        # Generate unique upload ID
        upload_id = str(uuid.uuid4())

        # Parse Excel file
        xl = pd.ExcelFile(excel_file)
        sheets_info = []

        # Initialize storage for this upload
        uploaded_files[upload_id] = {
            'filename': file.filename,
            'file_hash': file_hash
        }

        for sheet_name in xl.sheet_names:
            df = pd.read_excel(excel_file, sheet_name=sheet_name)

            sheets_info.append({
                "name": sheet_name,
                "row_count": len(df),
                "columns": list(df.columns)
            })

            # Store dataframe in memory
            uploaded_files[upload_id][sheet_name] = df

        logger.info(f"File uploaded: {file.filename}, upload_id: {upload_id}, sheets: {len(sheets_info)}")

        return {
            "upload_id": upload_id,
            "filename": file.filename,
            "sheets": sheets_info
        }

    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@app.post("/api/fuzzy-match/{upload_id}")
async def fuzzy_match_columns(upload_id: str, sheet_names: List[str]):
    """
    Perform fuzzy matching on selected sheets
    Returns suggested column mappings with confidence scores
    """
    try:
        if upload_id not in uploaded_files:
            raise HTTPException(status_code=404, detail="Upload not found")

        mapping_engine = MappingEngine()
        results = {}

        for sheet_name in sheet_names:
            if sheet_name not in uploaded_files[upload_id]:
                continue

            df = uploaded_files[upload_id][sheet_name]
            sheet_mappings = {}

            for column in df.columns:
                mapping = mapping_engine.fuzzy_match(column)
                sheet_mappings[column] = mapping

            results[sheet_name] = sheet_mappings

        logger.info(f"Fuzzy matching completed for upload_id: {upload_id}, sheets: {len(results)}")

        return {"mappings": results}

    except Exception as e:
        logger.error(f"Error in fuzzy matching: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error in fuzzy matching: {str(e)}")


@app.post("/api/generate")
async def generate_forms(request: ProcessRequest):
    """
    Generate validation forms from uploaded data
    Returns list of generated forms with download links
    """
    start_time = time.time()

    try:
        upload_id = request.upload_id

        if upload_id not in uploaded_files:
            raise HTTPException(status_code=404, detail="Upload not found")

        results = []
        summary = {"pass": 0, "fail": 0, "pending": 0}
        total_rows = 0

        # Create upload record in database
        sheets_info = [{"name": name} for name in request.selected_sheets]
        db_upload_id = db_operations.create_upload_record(
            filename=uploaded_files[upload_id].get('filename', 'unknown.xlsx'),
            file_hash=uploaded_files[upload_id].get('file_hash', ''),
            config=request.config,
            sheets=sheets_info
        )

        for sheet_name in request.selected_sheets:
            if sheet_name not in uploaded_files[upload_id]:
                continue

            df = uploaded_files[upload_id][sheet_name]
            total_rows += len(df)

            # Apply verified mappings
            mapping = request.mappings.get(sheet_name, {})
            df_mapped = apply_column_mappings(df, mapping)

            # Filter to Pass only and get summary
            filtered_result = filter_pass_only(df_mapped)
            pass_df = filtered_result['data']

            # Update summary counts
            summary['pass'] += filtered_result['summary']['pass']
            summary['fail'] += filtered_result['summary']['fail']
            summary['pending'] += filtered_result['summary']['pending']

            # Group by validator
            if 'validator_name' in pass_df.columns and len(pass_df) > 0:
                # Handle cases where validator_name might be NaN
                pass_df = pass_df[pass_df['validator_name'].notna()]

                for validator, group in pass_df.groupby('validator_name'):
                    # Generate form
                    form_id, filename = generate_validation_form(
                        validator=str(validator),
                        sheet=sheet_name,
                        items=group.to_dict('records'),
                        config=request.config
                    )

                    file_path = os.path.join("exports", filename)
                    file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0

                    # Save form to database
                    db_form_id = db_operations.create_generated_form_record(
                        upload_id=db_upload_id,
                        sheet_name=sheet_name,
                        validator_name=str(validator),
                        filename=filename,
                        file_path=file_path,
                        row_count=len(group),
                        file_size_bytes=file_size
                    )

                    # Store form info in memory (for current session)
                    generated_forms[form_id] = {
                        'db_id': db_form_id,
                        'filename': filename,
                        'validator': str(validator),
                        'sheet': sheet_name,
                        'row_count': len(group),
                        'generated_at': datetime.now().isoformat()
                    }

                    results.append({
                        'form_id': form_id,
                        'filename': filename,
                        'validator': str(validator),
                        'sheet': sheet_name,
                        'row_count': len(group)
                    })

        # Update upload statistics
        processing_time_ms = int((time.time() - start_time) * 1000)
        db_operations.update_upload_statistics(
            upload_id=db_upload_id,
            stats={
                'total_rows': total_rows,
                'pass': summary['pass'],
                'fail': summary['fail'],
                'pending': summary['pending'],
                'processing_time_ms': processing_time_ms
            }
        )

        logger.info(f"Generated {len(results)} forms for upload_id: {upload_id} in {processing_time_ms}ms")

        return {
            "forms": results,
            "summary": summary
        }

    except Exception as e:
        logger.error(f"Error generating forms: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating forms: {str(e)}")


@app.get("/api/download/{form_id}")
async def download_form(form_id: str):
    """
    Download generated validation form
    """
    try:
        if form_id not in generated_forms:
            raise HTTPException(status_code=404, detail="Form not found")

        form_info = generated_forms[form_id]
        filename = form_info['filename']
        file_path = os.path.join("exports", filename)

        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found on disk")

        return FileResponse(
            path=file_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=filename
        )

    except Exception as e:
        logger.error(f"Error downloading form: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error downloading form: {str(e)}")


@app.get("/api/statistics")
async def get_statistics():
    """
    Get comprehensive usage statistics from database
    """
    try:
        stats = db_operations.get_statistics()
        return stats
    except Exception as e:
        logger.error(f"Error fetching statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching statistics: {str(e)}")


# ============================================
# ADMIN ENDPOINTS
# ============================================

@app.get("/api/admin/uploads")
async def get_upload_history(limit: int = 20):
    """
    Get recent upload history
    """
    try:
        uploads = db_operations.get_recent_uploads(limit=limit)
        return {"uploads": uploads}
    except Exception as e:
        logger.error(f"Error fetching upload history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching upload history: {str(e)}")


@app.get("/api/admin/uploads/{upload_id}")
async def get_upload_detail(upload_id: str):
    """
    Get detailed information about a specific upload
    """
    try:
        upload = db_operations.get_upload_details(upload_id)
        if not upload:
            raise HTTPException(status_code=404, detail="Upload not found")

        forms = db_operations.get_forms_by_upload(upload_id)

        return {
            "upload": upload,
            "forms": forms
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching upload details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching upload details: {str(e)}")


@app.get("/api/admin/forms/{form_id}")
async def get_form_detail(form_id: str):
    """
    Get detailed information about a specific form
    """
    try:
        form = db_operations.get_form_details(form_id)
        if not form:
            raise HTTPException(status_code=404, detail="Form not found")

        return {"form": form}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching form details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching form details: {str(e)}")


@app.get("/api/admin/forms/{form_id}/download")
async def download_form_by_id(form_id: str):
    """
    Download a form by database ID (for admin panel re-downloads)
    """
    try:
        form = db_operations.get_form_details(form_id)
        if not form:
            raise HTTPException(status_code=404, detail="Form not found")

        file_path = form['file_path']
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found on disk")

        # Track download
        db_operations.increment_download_count(form_id)

        return FileResponse(
            path=file_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=form['filename']
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading form: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error downloading form: {str(e)}")


@app.get("/api/admin/validators")
async def get_validator_workload():
    """
    Get validator workload statistics
    """
    try:
        workload = db_operations.get_validator_workload()
        return {"validators": workload}
    except Exception as e:
        logger.error(f"Error fetching validator workload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching validator workload: {str(e)}")


@app.get("/api/admin/protocols")
async def get_protocol_summary():
    """
    Get summary by protocol
    """
    try:
        protocols = db_operations.get_protocol_summary()
        return {"protocols": protocols}
    except Exception as e:
        logger.error(f"Error fetching protocol summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching protocol summary: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
