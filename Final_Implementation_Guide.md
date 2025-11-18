# CSR Validation Form Generator - Final Implementation Guide

## Executive Summary
Web application for generating CSR validation forms from Excel tracking files. The system uses fuzzy matching with user verification, generates forms only for "Pass" status items, and groups by validator to minimize signature requirements.

## Core Business Rules (Clarified)

### 1. Upload & Sheet Selection
- User uploads Excel file with multiple sheets (SDTM, ADaM, TFLs)
- User selects which sheets to process (can select multiple)
- Each sheet generates separate validation forms
- Task name = Sheet name

### 2. Column Mapping Workflow
```javascript
// User flow for column mapping
1. System performs fuzzy matching automatically
2. Shows confidence scores for each mapping
3. User MUST verify/confirm all mappings before proceeding
4. Save mapping as template for future use
```

### 3. Status Filtering Rules
- **Generate forms**: Only for rows with "Pass" status
- **Post-generation summary**: Show count of Failed and Pending items
- **Status normalization**: PASS, Pass, pass → "Pass"

### 4. Path Configuration
During upload, user manually enters:
- Final Output folder path
- Final Program folder path  
- Validation Output folder path
- Validation Program folder path
No validation of path existence required.

### 5. Document Generation Rules
- **One form per validator per sheet**
- **File naming**: `{Protocol}_{Project}_{Task}_{Validator}.docx`
- **Risk Level**: Default "High" unless mapped from Excel column
- **Validation Method**: Default "Double programming"
- **Date format**: DD-MMM-YYYY (e.g., 09-SEP-2025)
- **Deviation #**: Extract from comment field (optional)

## Technical Architecture (Simplified)

### Frontend Flow
```typescript
interface UploadFlow {
  steps: [
    "Upload Excel",
    "Select Sheets", 
    "Enter Paths",
    "Verify Mappings",
    "Review & Generate",
    "Download Forms"
  ]
}
```

### Backend Processing Pipeline
```python
class ValidationFormProcessor:
    def process(self, upload: UploadedFile) -> GenerationResult:
        # 1. Parse Excel and extract sheets
        sheets = self.parse_excel(upload)
        
        # 2. User selects sheets to process
        selected_sheets = user.select_sheets(sheets)
        
        # 3. User enters path configuration
        paths = user.enter_paths()
        
        # 4. Fuzzy match columns for each sheet
        for sheet in selected_sheets:
            mappings = self.fuzzy_match_columns(sheet)
            # User MUST verify these mappings
            verified_mappings = user.verify_mappings(mappings)
        
        # 5. Filter to Pass status only
        pass_items = self.filter_pass_status(data)
        
        # 6. Group by validator per sheet
        grouped = self.group_by_validator_and_sheet(pass_items)
        
        # 7. Generate DOCX for each group
        forms = self.generate_forms(grouped, paths)
        
        # 8. Return forms + summary
        return {
            'forms': forms,
            'summary': {
                'generated': len(pass_items),
                'failed': count_failed,
                'pending': count_pending
            }
        }
```

## Database Schema (Simplified)

```sql
-- Core tables only (no complex RBAC needed)
CREATE TABLE uploads (
    id UUID PRIMARY KEY,
    filename VARCHAR(255),
    upload_date TIMESTAMP,
    sheet_names JSONB,
    total_rows INTEGER,
    pass_count INTEGER,
    fail_count INTEGER,
    pending_count INTEGER
);

CREATE TABLE mapping_templates (
    id UUID PRIMARY KEY,
    name VARCHAR(100),
    mappings JSONB,
    created_date TIMESTAMP,
    usage_count INTEGER DEFAULT 0
);

CREATE TABLE generated_forms (
    id UUID PRIMARY KEY,
    upload_id UUID REFERENCES uploads(id),
    validator_name VARCHAR(100),
    sheet_name VARCHAR(100),
    filename VARCHAR(255),
    row_count INTEGER,
    generated_date TIMESTAMP
);

-- Statistics tracking
CREATE TABLE statistics (
    id UUID PRIMARY KEY,
    date DATE,
    uploads_count INTEGER,
    forms_generated INTEGER,
    unique_validators INTEGER,
    avg_processing_time_ms INTEGER
);
```

## UI Components

### 1. Upload Wizard
```typescript
const UploadWizard = () => {
  const [step, setStep] = useState(1);
  const [data, setData] = useState({
    file: null,
    selectedSheets: [],
    paths: {
      finalOutput: '',
      finalProgram: '',
      validationOutput: '',
      validationProgram: ''
    },
    mappings: {},
    protocol: '',
    project: ''
  });

  return (
    <Stepper activeStep={step}>
      <Step label="Upload Excel">
        <FileUpload 
          accept=".xlsx,.xls"
          onUpload={(file) => processFile(file)}
        />
      </Step>
      
      <Step label="Select Sheets">
        <SheetSelector
          sheets={data.sheets}
          onSelect={(sheets) => setData({...data, selectedSheets: sheets})}
        />
      </Step>
      
      <Step label="Enter Paths">
        <PathConfiguration
          paths={data.paths}
          onChange={(paths) => setData({...data, paths})}
        />
      </Step>
      
      <Step label="Verify Mappings">
        <MappingVerification
          mappings={data.mappings}
          onVerify={(verified) => setData({...data, mappings: verified})}
          showConfidenceScores={true}
          requireConfirmation={true}
        />
      </Step>
      
      <Step label="Generate">
        <GenerationSummary
          passCount={data.passCount}
          failCount={data.failCount}
          pendingCount={data.pendingCount}
        />
        <Button onClick={generateForms}>Generate Forms</Button>
      </Step>
    </Stepper>
  );
};
```

### 2. Mapping Verification Component
```typescript
const MappingVerification = ({ mappings, onVerify }) => {
  return (
    <div className="space-y-4">
      <Alert>
        <AlertDescription>
          Please verify the column mappings below. The system has automatically 
          matched columns using fuzzy matching. Adjust any incorrect mappings.
        </AlertDescription>
      </Alert>
      
      {Object.entries(mappings).map(([original, suggested]) => (
        <div key={original} className="grid grid-cols-3 gap-4 p-4 border rounded">
          <div className="font-medium">{original}</div>
          
          <Select 
            defaultValue={suggested.canonical}
            onValueChange={(value) => updateMapping(original, value)}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="program_name">Program Name</SelectItem>
              <SelectItem value="output_name">Output Name</SelectItem>
              <SelectItem value="validator_name">Validator</SelectItem>
              <SelectItem value="validation_status">Status</SelectItem>
              <SelectItem value="validation_date">Date</SelectItem>
              <SelectItem value="skip">Skip this column</SelectItem>
            </SelectContent>
          </Select>
          
          <ConfidenceIndicator score={suggested.confidence} />
        </div>
      ))}
      
      <Button onClick={() => onVerify(mappings)} className="w-full">
        Confirm All Mappings
      </Button>
    </div>
  );
};
```

### 3. Generation Summary
```typescript
const GenerationSummary = ({ passCount, failCount, pendingCount }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Generation Summary</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          <div className="flex justify-between">
            <span>✅ Pass (will be generated):</span>
            <Badge variant="success">{passCount}</Badge>
          </div>
          <div className="flex justify-between">
            <span>❌ Fail (excluded):</span>
            <Badge variant="destructive">{failCount}</Badge>
          </div>
          <div className="flex justify-between">
            <span>⏳ Pending (excluded):</span>
            <Badge variant="secondary">{pendingCount}</Badge>
          </div>
        </div>
        
        {(failCount > 0 || pendingCount > 0) && (
          <Alert className="mt-4">
            <AlertDescription>
              Note: Only items with "Pass" status will be included in the validation forms.
              Failed and pending items are shown for your information only.
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  );
};
```

## Core Processing Logic

### Fuzzy Matching Engine
```python
from rapidfuzz import fuzz
import pandas as pd

class MappingEngine:
    def __init__(self):
        self.canonical_fields = {
            'program_name': ['Programs', 'Program Name', 'Program'],
            'output_name': ['Output', 'Output Name'],
            'validation_program_name': ['Validation Programs', 'Validation Program Name'],
            'validation_output_name': ['Validation Output', 'Validation Output Name'],
            'validator_name': ['Validation programmer', 'Validator', 'QC Programmer'],
            'validation_status': ['Validation Status', 'QC Status', 'Status'],
            'validation_date': ['Validation complete date', 'QC complete date', 'QC date'],
            'comments': ['Validation comments', 'QC comments', 'QC Comment']
        }
    
    def fuzzy_match(self, column_name: str) -> dict:
        """Match column with confidence score"""
        best_match = None
        best_score = 0
        
        for canonical, variations in self.canonical_fields.items():
            for variation in variations:
                score = fuzz.ratio(column_name.lower(), variation.lower())
                if score > best_score:
                    best_score = score
                    best_match = canonical
        
        return {
            'canonical': best_match if best_score > 60 else None,
            'confidence': best_score / 100,
            'requires_verification': True  # Always require user verification
        }
```

### Status Filter
```python
def filter_and_summarize(df: pd.DataFrame, status_column: str) -> dict:
    """Filter to Pass only and provide summary"""
    # Normalize status values
    df[status_column] = df[status_column].str.upper().str.strip()
    
    # Count by status
    status_counts = df[status_column].value_counts()
    
    # Filter to Pass only
    pass_df = df[df[status_column].isin(['PASS', 'PASSED'])]
    
    return {
        'pass_data': pass_df,
        'summary': {
            'pass': len(pass_df),
            'fail': status_counts.get('FAIL', 0) + status_counts.get('FAILED', 0),
            'pending': len(df) - len(pass_df) - (status_counts.get('FAIL', 0) + status_counts.get('FAILED', 0))
        }
    }
```

### Date Formatting
```python
from datetime import datetime
import pandas as pd

def format_date_pharmaceutical(date_value) -> str:
    """Convert any date to DD-MMM-YYYY format"""
    if pd.isna(date_value):
        return ''
    
    try:
        # Parse the date
        if isinstance(date_value, str):
            dt = pd.to_datetime(date_value)
        else:
            dt = date_value
        
        # Format as DD-MMM-YYYY
        return dt.strftime('%d-%b-%Y').upper()
    except:
        # Log warning about invalid date format
        logger.warning(f"Invalid date format: {date_value}")
        return str(date_value)  # Return as-is if parsing fails
```

### Document Generation
```python
from docxtpl import DocxTemplate
import os

class FormGenerator:
    def generate_validation_form(self, 
                                validator: str,
                                sheet: str,
                                items: list,
                                config: dict) -> bytes:
        """Generate a single validation form"""
        
        # Load template
        template = DocxTemplate('templates/validation_form.docx')
        
        # Prepare context
        context = {
            'protocol_no': config['protocol'],
            'project': config['project'],
            'task': sheet,  # Task = Sheet name
            'paths': config['paths'],
            'risk_level': 'High',  # Default unless mapped
            'validation_method': 'Double programming',
            
            # Checkboxes
            'risk_high': '☒',
            'risk_moderate': '☐',
            'risk_low': '☐',
            'method_double': '☒',
            'method_review': '☐',
            
            # Items for this validator
            'items': [
                {
                    'no': idx + 1,
                    'output_name': item['output_name'],
                    'program_name': item['program_name'],
                    'validation_output': item.get('validation_output_name', ''),
                    'validation_program': item.get('validation_program_name', ''),
                    'validator_print': validator,
                    'initial_date': '',  # Left blank for signature
                    'status_pass': '☒',  # All items are Pass
                    'status_fail': '☐',
                    'deviation': item.get('comments', '')  # From comments field
                }
                for idx, item in enumerate(items)
            ]
        }
        
        # Render template
        template.render(context)
        
        # Generate filename
        filename = self.sanitize_filename(
            f"{config['protocol']}_{config['project']}_{sheet}_{validator}.docx"
        )
        
        # Save to bytes
        from io import BytesIO
        output = BytesIO()
        template.save(output)
        output.seek(0)
        
        return output.getvalue(), filename
    
    def sanitize_filename(self, filename: str) -> str:
        """Remove special characters from filename"""
        import re
        # Replace special characters with underscore
        return re.sub(r'[<>:"/\\|?*]', '_', filename)
```

## API Endpoints (Simplified)

```python
from fastapi import FastAPI, UploadFile, File
from typing import List, Dict

app = FastAPI()

@app.post("/api/upload")
async def upload_excel(file: UploadFile = File(...)):
    """Step 1: Upload and parse Excel"""
    sheets = parse_excel(file)
    return {
        "upload_id": generate_id(),
        "sheets": [
            {
                "name": sheet,
                "row_count": len(df),
                "columns": list(df.columns)
            }
            for sheet, df in sheets.items()
        ]
    }

@app.post("/api/process")
async def process_sheets(request: ProcessRequest):
    """Step 2-5: Process selected sheets with paths and mappings"""
    # User has selected sheets, entered paths, and verified mappings
    
    results = []
    for sheet in request.selected_sheets:
        # Apply verified mappings
        df = apply_mappings(sheet.data, request.mappings[sheet.name])
        
        # Filter and summarize
        filtered = filter_and_summarize(df, 'validation_status')
        
        # Group by validator
        groups = df.groupby('validator_name')
        
        # Generate forms
        for validator, items in groups:
            form_bytes, filename = generate_form(
                validator, 
                sheet.name,
                items.to_dict('records'),
                request.config
            )
            results.append({
                'filename': filename,
                'validator': validator,
                'sheet': sheet.name,
                'row_count': len(items)
            })
    
    return {
        "forms": results,
        "summary": {
            "total_forms": len(results),
            "pass_count": sum(r['pass'] for r in filtered['summary']),
            "fail_count": sum(r['fail'] for r in filtered['summary']),
            "pending_count": sum(r['pending'] for r in filtered['summary'])
        }
    }

@app.get("/api/download/{form_id}")
async def download_form(form_id: str):
    """Download generated form"""
    return FileResponse(
        path=f"exports/{form_id}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"{form_id}.docx"
    )

@app.get("/api/statistics")
async def get_statistics():
    """Get usage statistics"""
    return {
        "today": {
            "uploads": count_uploads_today(),
            "forms_generated": count_forms_today(),
            "unique_validators": count_unique_validators_today()
        },
        "this_week": {
            "uploads": count_uploads_week(),
            "forms_generated": count_forms_week(),
            "average_rows_per_form": avg_rows_per_form_week()
        }
    }
```

## Deployment (Simplified)

### Docker Compose
```yaml
version: '3.8'

services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    volumes:
      - ./frontend:/app
      - /app/node_modules

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/csr_validator
    volumes:
      - ./backend:/app
      - ./uploads:/app/uploads
      - ./exports:/app/exports
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=csr_validator
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  postgres_data:
```

### Production Requirements
- **Server**: 2 CPU, 4GB RAM minimum
- **Storage**: 50GB for uploads and generated forms
- **Concurrent users**: 3-4 (low volume)
- **Backup**: Daily database backup
- **Monitoring**: Basic health checks

## Testing Checklist

### Functional Tests
- [ ] Upload Excel with 3 sheets
- [ ] Select multiple sheets
- [ ] Enter path configuration
- [ ] Verify fuzzy matching works
- [ ] User can correct mappings
- [ ] Only Pass items included
- [ ] Summary shows Failed/Pending counts
- [ ] Forms grouped by validator
- [ ] Filename follows pattern
- [ ] Date formatted as DD-MMM-YYYY

### Edge Cases
- [ ] Empty sheets handled
- [ ] Missing columns handled
- [ ] Mixed case status values
- [ ] Invalid dates show warning
- [ ] Special characters in names
- [ ] Large files (1000+ rows)

## Project Timeline

### Week 1: Core Development
- Day 1-2: Set up project structure
- Day 3-4: Excel parsing and fuzzy matching
- Day 5: User verification interface

### Week 2: Form Generation
- Day 1-2: DOCX template creation
- Day 3-4: Grouping and filtering logic
- Day 5: Testing and refinement

### Week 3: Polish & Deploy
- Day 1-2: Statistics tracking
- Day 3: Docker setup
- Day 4-5: Testing and documentation

## Success Metrics
- ✅ Fuzzy matching accuracy > 90%
- ✅ User verification required for all mappings
- ✅ Only Pass items in generated forms
- ✅ Clear summary of Failed/Pending
- ✅ Forms ready for DocuSign
- ✅ Generation time < 30 seconds for 1000 rows

## Next Steps
1. Set up development environment
2. Create Excel parsing module with fuzzy matching
3. Build user verification interface
4. Implement DOCX generation with template
5. Add statistics tracking
6. Deploy with Docker
