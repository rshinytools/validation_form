from database import get_db_cursor
import uuid
from datetime import datetime
from typing import Dict, List, Optional
import logging
import json

logger = logging.getLogger(__name__)


def create_upload_record(filename: str, file_hash: str, config: dict, sheets: list) -> str:
    """
    Create an upload record in the database
    Returns upload_id
    """
    upload_id = str(uuid.uuid4())

    with get_db_cursor() as cursor:
        cursor.execute("""
            INSERT INTO uploads (
                id, filename, file_hash, upload_date,
                protocol_no, project_name,
                final_output_path, final_program_path,
                validation_output_path, validation_program_path,
                sheets_processed
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            upload_id,
            filename,
            file_hash,
            datetime.now(),
            config.get('protocol', ''),
            config.get('project', ''),
            config.get('paths', {}).get('finalOutput', ''),
            config.get('paths', {}).get('finalProgram', ''),
            config.get('paths', {}).get('validationOutput', ''),
            config.get('paths', {}).get('validationProgram', ''),
            [sheet['name'] for sheet in sheets]
        ))

    logger.info(f"Created upload record: {upload_id}")
    return upload_id


def update_upload_statistics(upload_id: str, stats: dict):
    """
    Update upload record with processing statistics
    """
    with get_db_cursor() as cursor:
        cursor.execute("""
            UPDATE uploads SET
                total_rows = %s,
                pass_count = %s,
                fail_count = %s,
                pending_count = %s,
                processing_time_ms = %s
            WHERE id = %s
        """, (
            stats.get('total_rows', 0),
            stats.get('pass', 0),
            stats.get('fail', 0),
            stats.get('pending', 0),
            stats.get('processing_time_ms', 0),
            upload_id
        ))

    logger.info(f"Updated upload statistics: {upload_id}")


def create_generated_form_record(
    upload_id: str,
    sheet_name: str,
    validator_name: str,
    filename: str,
    file_path: str,
    row_count: int,
    file_size_bytes: int
) -> str:
    """
    Create a generated form record in the database
    Returns form_id
    """
    form_id = str(uuid.uuid4())

    with get_db_cursor() as cursor:
        cursor.execute("""
            INSERT INTO generated_forms (
                id, upload_id, sheet_name, validator_name,
                filename, file_path, row_count, file_size_bytes,
                generation_date
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            form_id,
            upload_id,
            sheet_name,
            validator_name,
            filename,
            file_path,
            row_count,
            file_size_bytes,
            datetime.now()
        ))

    logger.info(f"Created form record: {form_id} - {filename}")
    return form_id


def increment_download_count(form_id: str):
    """
    Increment download counter for a form
    """
    with get_db_cursor() as cursor:
        cursor.execute("""
            UPDATE generated_forms SET
                download_count = download_count + 1,
                last_downloaded = %s
            WHERE id = %s
        """, (datetime.now(), form_id))

    logger.info(f"Incremented download count: {form_id}")


def get_recent_uploads(limit: int = 20) -> List[Dict]:
    """
    Get recent upload history
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                u.id,
                u.filename,
                u.protocol_no,
                u.project_name,
                u.upload_date,
                u.total_rows,
                u.pass_count,
                u.fail_count,
                u.pending_count,
                COUNT(DISTINCT f.id) as forms_generated
            FROM uploads u
            LEFT JOIN generated_forms f ON f.upload_id = u.id
            GROUP BY u.id
            ORDER BY u.upload_date DESC
            LIMIT %s
        """, (limit,))

        return cursor.fetchall()


def get_upload_details(upload_id: str) -> Optional[Dict]:
    """
    Get detailed information about an upload
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                id, filename, upload_date, protocol_no, project_name,
                total_rows, pass_count, fail_count, pending_count,
                sheets_processed, processing_time_ms
            FROM uploads
            WHERE id = %s
        """, (upload_id,))

        return cursor.fetchone()


def get_forms_by_upload(upload_id: str) -> List[Dict]:
    """
    Get all generated forms for an upload
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                id, sheet_name, validator_name, filename,
                file_path, row_count, generation_date,
                download_count, last_downloaded
            FROM generated_forms
            WHERE upload_id = %s
            ORDER BY sheet_name, validator_name
        """, (upload_id,))

        return cursor.fetchall()


def get_form_details(form_id: str) -> Optional[Dict]:
    """
    Get details about a specific form
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                f.id, f.upload_id, f.sheet_name, f.validator_name,
                f.filename, f.file_path, f.row_count, f.generation_date,
                f.download_count, f.last_downloaded,
                u.protocol_no, u.project_name
            FROM generated_forms f
            JOIN uploads u ON u.id = f.upload_id
            WHERE f.id = %s
        """, (form_id,))

        return cursor.fetchone()


def get_statistics() -> Dict:
    """
    Get overall statistics
    """
    with get_db_cursor(commit=False) as cursor:
        # Total uploads
        cursor.execute("SELECT COUNT(*) as count FROM uploads")
        total_uploads = cursor.fetchone()['count']

        # Total forms
        cursor.execute("SELECT COUNT(*) as count FROM generated_forms")
        total_forms = cursor.fetchone()['count']

        # This week's activity
        cursor.execute("""
            SELECT
                COUNT(*) as uploads,
                SUM(total_rows) as total_rows,
                SUM(pass_count) as pass_count
            FROM uploads
            WHERE upload_date > CURRENT_DATE - INTERVAL '7 days'
        """)
        week_stats = cursor.fetchone()

        # Top validators
        cursor.execute("""
            SELECT
                validator_name,
                COUNT(*) as form_count,
                SUM(row_count) as total_items
            FROM generated_forms
            WHERE generation_date > CURRENT_DATE - INTERVAL '30 days'
            GROUP BY validator_name
            ORDER BY form_count DESC
            LIMIT 10
        """)
        top_validators = cursor.fetchall()

        return {
            'total_uploads': total_uploads,
            'total_forms': total_forms,
            'this_week': {
                'uploads': week_stats['uploads'] or 0,
                'total_rows': week_stats['total_rows'] or 0,
                'pass_count': week_stats['pass_count'] or 0
            },
            'top_validators': top_validators
        }


def get_validator_workload() -> List[Dict]:
    """
    Get validator workload for the past 30 days
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                validator_name,
                COUNT(*) as total_forms,
                SUM(row_count) as total_rows,
                MAX(generation_date) as last_activity,
                COUNT(DISTINCT upload_id) as unique_projects
            FROM generated_forms
            WHERE generation_date > CURRENT_TIMESTAMP - INTERVAL '30 days'
            GROUP BY validator_name
            ORDER BY total_forms DESC
        """)

        return cursor.fetchall()


def get_protocol_summary() -> List[Dict]:
    """
    Get summary by protocol
    """
    with get_db_cursor(commit=False) as cursor:
        cursor.execute("""
            SELECT
                protocol_no,
                project_name,
                COUNT(DISTINCT id) as upload_count,
                SUM(pass_count) as total_pass,
                SUM(fail_count) as total_fail,
                SUM(pending_count) as total_pending,
                MAX(upload_date) as last_updated
            FROM uploads
            WHERE protocol_no IS NOT NULL AND protocol_no != ''
            GROUP BY protocol_no, project_name
            ORDER BY last_updated DESC
        """)

        return cursor.fetchall()
