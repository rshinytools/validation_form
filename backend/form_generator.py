from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import datetime
import pandas as pd
import re
import os
import uuid
import logging

logger = logging.getLogger(__name__)


def add_table_border(table, **kwargs):
    """
    Add borders to table
    """
    tbl = table._element
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl.insert(0, tblPr)

    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '12')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), '2E5090')
        tblBorders.append(border)
    tblPr.append(tblBorders)


def shade_cell(cell, color):
    """
    Shade a table cell with specified color
    """
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), color)
    cell._element.get_or_add_tcPr().append(shading_elm)


def format_date_pharmaceutical(date_value) -> str:
    """
    Format date as DD-MMM-YYYY (pharmaceutical standard)
    Example: 09-SEP-2025
    """
    if pd.isna(date_value) or date_value is None or date_value == '':
        return ''

    try:
        # Parse the date
        if isinstance(date_value, str):
            dt = pd.to_datetime(date_value)
        else:
            dt = date_value

        # Format as DD-MMM-YYYY
        return dt.strftime('%d-%b-%Y').upper()
    except Exception as e:
        logger.warning(f"Invalid date format: {date_value}, error: {e}")
        return str(date_value)


def extract_deviation(comment: str) -> str:
    """
    Extract deviation ID from comment if present
    Looks for patterns like DEV-001, DEVIATION-001, #001
    """
    if not comment or pd.isna(comment):
        return ''

    comment_str = str(comment)

    # Look for patterns
    patterns = [
        r'DEV[-\s]?\d+',
        r'DEVIATION[-\s]?\d+',
        r'#\d+',
        r'DEV\d+'
    ]

    for pattern in patterns:
        match = re.search(pattern, comment_str, re.IGNORECASE)
        if match:
            return match.group()

    return ''


def sanitize_filename(filename: str) -> str:
    """
    Remove special characters from filename
    Replace invalid characters with underscore
    """
    # Replace special characters with underscore
    return re.sub(r'[<>:"/\\|?*]', '_', filename)


def generate_validation_form(validator: str, sheet: str, items: list, config: dict) -> tuple:
    """
    Generate a validation form for a specific validator with professional styling
    Returns (form_id, filename)
    """
    try:
        # Create new Word document
        doc = Document()

        # Set up page margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.75)
            section.left_margin = Inches(0.75)
            section.right_margin = Inches(0.75)

            # Add header with logo if available
            header = section.header
            header_table = header.add_table(rows=1, cols=2, width=Inches(7))

            # Logo cell (left)
            logo_cell = header_table.rows[0].cells[0]
            logo_path = 'logo.png'  # Place logo.png in backend folder
            if os.path.exists(logo_path):
                logo_para = logo_cell.paragraphs[0]
                run = logo_para.add_run()
                run.add_picture(logo_path, width=Inches(1.5))
            else:
                # Fallback to text logo
                logo_para = logo_cell.paragraphs[0]
                logo_run = logo_para.add_run('AetherClinical')
                logo_run.font.size = Pt(14)
                logo_run.font.bold = True
                logo_run.font.color.rgb = RGBColor(46, 80, 144)

            # Title cell (right)
            title_cell = header_table.rows[0].cells[1]
            title_para = title_cell.paragraphs[0]
            title_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            title_run = title_para.add_run('CSR VALIDATION FORM')
            title_run.font.size = Pt(16)
            title_run.font.bold = True
            title_run.font.color.rgb = RGBColor(46, 80, 144)

            # Add footer with generation date
            footer = section.footer
            footer_para = footer.paragraphs[0]
            footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            footer_run = footer_para.add_run(
                f'Generated: {datetime.now().strftime("%d-%b-%Y %I:%M %p")} | '
                f'AetherClinical Pharmaceutical Validation Suite'
            )
            footer_run.font.size = Pt(8)
            footer_run.font.color.rgb = RGBColor(128, 128, 128)

        # Add header information table with styling
        protocol = config.get('protocol', 'N/A')
        project = config.get('project', 'CSR')

        info_table = doc.add_table(rows=2, cols=3)
        info_table.style = 'Light Grid Accent 1'

        # Row 1
        cells = info_table.rows[0].cells
        shade_cell(cells[0], 'D6E4F5')
        shade_cell(cells[1], 'D6E4F5')
        shade_cell(cells[2], 'D6E4F5')

        cells[0].text = 'Protocol No'
        cells[1].text = 'Project'
        cells[2].text = 'Task'
        for cell in cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(46, 80, 144)

        # Row 2
        cells = info_table.rows[1].cells
        cells[0].text = protocol
        cells[1].text = project
        cells[2].text = sheet

        for cell in cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(11)

        doc.add_paragraph()  # Blank line

        # Add path configuration in styled table
        paths = config.get('paths', {})
        final_output = paths.get('finalOutput', '')
        final_program = paths.get('finalProgram', '')
        validation_output = paths.get('validationOutput', '')
        validation_program = paths.get('validationProgram', '')

        # Section header
        section_heading = doc.add_paragraph()
        section_run = section_heading.add_run('File Path Configuration')
        section_run.font.size = Pt(12)
        section_run.font.bold = True
        section_run.font.color.rgb = RGBColor(46, 80, 144)
        section_heading.paragraph_format.space_before = Pt(6)
        section_heading.paragraph_format.space_after = Pt(6)

        # Paths table
        path_table = doc.add_table(rows=5, cols=2)
        path_table.style = 'Light Grid Accent 1'

        # Headers
        path_headers = [
            ('Final Product Output Path', final_output),
            ('Final Product Program Path', final_program),
            ('Validation Output Path', validation_output),
            ('Validation Program Path', validation_program)
        ]

        for i, (label, value) in enumerate(path_headers):
            cells = path_table.rows[i].cells
            shade_cell(cells[0], 'F2F2F2')
            cells[0].text = label
            cells[1].text = value

            for paragraph in cells[0].paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.size = Pt(9)

            for paragraph in cells[1].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)
                    run.font.name = 'Consolas'

        doc.add_paragraph()  # Blank line

        # Validation Configuration section
        config_heading = doc.add_paragraph()
        config_run = config_heading.add_run('Validation Configuration')
        config_run.font.size = Pt(12)
        config_run.font.bold = True
        config_run.font.color.rgb = RGBColor(46, 80, 144)
        config_heading.paragraph_format.space_before = Pt(6)
        config_heading.paragraph_format.space_after = Pt(6)

        # Configuration options table
        config_table = doc.add_table(rows=2, cols=2)
        config_table.style = 'Light Grid Accent 1'

        cells = config_table.rows[0].cells
        shade_cell(cells[0], 'F2F2F2')
        shade_cell(cells[1], 'F2F2F2')
        cells[0].text = 'Risk Level'
        cells[1].text = '☒ High        ☐ Moderate        ☐ Low'

        cells = config_table.rows[1].cells
        shade_cell(cells[0], 'F2F2F2')
        cells[0].text = 'Validation Method'
        cells[1].text = '☐ Code Review        ☒ Double Programming'

        for row in config_table.rows:
            for paragraph in row.cells[0].paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.size = Pt(10)

        doc.add_paragraph()  # Blank line

        # Validation Items section header
        items_heading = doc.add_paragraph()
        items_run = items_heading.add_run('Validation Items')
        items_run.font.size = Pt(12)
        items_run.font.bold = True
        items_run.font.color.rgb = RGBColor(46, 80, 144)
        items_heading.paragraph_format.space_before = Pt(6)
        items_heading.paragraph_format.space_after = Pt(6)

        # Create validation items table (removed Initial/Date column)
        table = doc.add_table(rows=1, cols=8)
        table.style = 'Medium Grid 3 Accent 1'
        add_table_border(table)

        # Set header row with blue background
        header_cells = table.rows[0].cells
        headers = [
            'No.',
            'Output Name',
            'Program Name',
            'Validation Output',
            'Validation Program',
            'Validator',
            'Status',
            'Deviation #'
        ]

        for i, header in enumerate(headers):
            cell = header_cells[i]
            shade_cell(cell, '4472C4')  # Blue header
            cell.text = header
            # Make header bold and white
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    run.font.size = Pt(9)

        # Add data rows with alternating colors
        for idx, item in enumerate(items):
            row_cells = table.add_row().cells

            # Alternate row shading
            if idx % 2 == 0:
                for cell in row_cells:
                    shade_cell(cell, 'F2F2F2')

            # No.
            row_cells[0].text = str(idx + 1)
            row_cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Output Name
            row_cells[1].text = str(item.get('output_name', ''))

            # Program Name
            row_cells[2].text = str(item.get('program_name', ''))

            # Validation Output
            row_cells[3].text = str(item.get('validation_output_name', ''))

            # Validation Program Name
            row_cells[4].text = str(item.get('validation_program_name', ''))

            # Validator (Print)
            row_cells[5].text = validator

            # Validation Status (all Pass items)
            row_cells[6].text = '☒ Pass    ☐ Fail'
            row_cells[6].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Deviation # (extract from comments)
            comments = item.get('comments', '')
            deviation = extract_deviation(comments)
            row_cells[7].text = deviation
            row_cells[7].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Style all cells with proper black text color
            for cell in row_cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(9)
                        run.font.color.rgb = RGBColor(0, 0, 0)  # Explicitly set black text

        doc.add_paragraph()  # Blank line

        # Signature section with styled table
        sig_heading = doc.add_paragraph()
        sig_run = sig_heading.add_run('Approval Signatures')
        sig_run.font.size = Pt(12)
        sig_run.font.bold = True
        sig_run.font.color.rgb = RGBColor(46, 80, 144)
        sig_heading.paragraph_format.space_before = Pt(12)
        sig_heading.paragraph_format.space_after = Pt(6)

        sig_table = doc.add_table(rows=4, cols=3)
        sig_table.style = 'Light Grid Accent 1'

        # Header row
        header_cells = sig_table.rows[0].cells
        shade_cell(header_cells[0], 'D6E4F5')
        shade_cell(header_cells[1], 'D6E4F5')
        shade_cell(header_cells[2], 'D6E4F5')

        header_cells[0].text = 'Role'
        header_cells[1].text = 'Signature'
        header_cells[2].text = 'Date'

        for cell in header_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(46, 80, 144)

        # Signature rows
        roles = [
            'Lead Study Statistical Programmer',
            'Statistician/Project Analyst',
            'Program Validator'
        ]

        for i, role in enumerate(roles, start=1):
            cells = sig_table.rows[i].cells
            cells[0].text = role
            cells[1].text = ''  # Empty for signature
            cells[2].text = ''  # Empty for date

            for paragraph in cells[0].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

        # Generate filename
        filename = sanitize_filename(
            f"{protocol}_{project}_{sheet}_{validator}.docx"
        )

        # Save file
        output_path = os.path.join("exports", filename)
        doc.save(output_path)

        # Generate form ID
        form_id = str(uuid.uuid4())

        logger.info(f"Generated form: {filename}, form_id: {form_id}, items: {len(items)}")

        return form_id, filename

    except Exception as e:
        logger.error(f"Error generating form: {str(e)}")
        raise
