# CSR Validation Form Generator - Quick Start Development Guide

## Project Setup (Day 1)

### 1. Initialize Project Structure
```bash
mkdir csr-validator && cd csr-validator

# Backend (FastAPI)
mkdir backend && cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install fastapi uvicorn pandas openpyxl python-docx docxtpl rapidfuzz python-multipart

# Frontend (Next.js)
cd .. && npx create-next-app@latest frontend --typescript --tailwind --app
cd frontend
npm install @radix-ui/react-select @radix-ui/react-alert-dialog lucide-react
npx shadcn-ui@latest init
```

### 2. Backend Core Implementation

#### `backend/main.py` - FastAPI Application
```python
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Optional
import pandas as pd
from rapidfuzz import fuzz
import io
import uuid
from datetime import datetime

app = FastAPI(title="CSR Validation Form Generator")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo (replace with database)
uploaded_files = {}
processing_sessions = {}

@app.post("/api/upload")
async def upload_excel(file: UploadFile = File(...)):
    """Upload and parse Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(400, "Only Excel files are allowed")
    
    # Read file
    contents = await file.read()
    excel_file = io.BytesIO(contents)
    
    # Parse sheets
    xl = pd.ExcelFile(excel_file)
    upload_id = str(uuid.uuid4())
    
    sheets_info = []
    for sheet_name in xl.sheet_names:
        df = pd.read_excel(excel_file, sheet_name=sheet_name)
        sheets_info.append({
            "name": sheet_name,
            "row_count": len(df),
            "columns": list(df.columns)
        })
        
        # Store dataframe
        if upload_id not in uploaded_files:
            uploaded_files[upload_id] = {}
        uploaded_files[upload_id][sheet_name] = df
    
    return {
        "upload_id": upload_id,
        "filename": file.filename,
        "sheets": sheets_info
    }

@app.post("/api/fuzzy-match/{upload_id}")
async def fuzzy_match_columns(upload_id: str, sheet_names: List[str]):
    """Perform fuzzy matching on selected sheets"""
    if upload_id not in uploaded_files:
        raise HTTPException(404, "Upload not found")
    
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
    
    return {"mappings": results}

@app.post("/api/generate")
async def generate_forms(request: dict):
    """Generate validation forms"""
    upload_id = request['upload_id']
    selected_sheets = request['selected_sheets']
    verified_mappings = request['mappings']
    config = request['config']
    
    if upload_id not in uploaded_files:
        raise HTTPException(404, "Upload not found")
    
    results = []
    summary = {"pass": 0, "fail": 0, "pending": 0}
    
    for sheet_name in selected_sheets:
        df = uploaded_files[upload_id][sheet_name]
        
        # Apply mappings
        mapping = verified_mappings[sheet_name]
        df_mapped = apply_column_mappings(df, mapping)
        
        # Filter to Pass only
        filtered_result = filter_pass_only(df_mapped)
        pass_df = filtered_result['data']
        summary['pass'] += filtered_result['summary']['pass']
        summary['fail'] += filtered_result['summary']['fail']
        summary['pending'] += filtered_result['summary']['pending']
        
        # Group by validator
        if 'validator_name' in pass_df.columns:
            for validator, group in pass_df.groupby('validator_name'):
                # Generate form
                form_id = generate_validation_form(
                    validator=validator,
                    sheet=sheet_name,
                    items=group.to_dict('records'),
                    config=config
                )
                
                results.append({
                    'form_id': form_id,
                    'filename': f"{config['protocol']}_{config['project']}_{sheet_name}_{validator}.docx",
                    'validator': validator,
                    'sheet': sheet_name,
                    'row_count': len(group)
                })
    
    return {
        "forms": results,
        "summary": summary
    }
```

#### `backend/mapping_engine.py` - Fuzzy Matching
```python
from rapidfuzz import fuzz
from typing import Dict, Optional

class MappingEngine:
    def __init__(self):
        self.canonical_mappings = {
            'program_name': [
                'Programs', 'Program Name', 'Program', 
                'Product Programs', 'Product Program Name'
            ],
            'output_name': [
                'Output', 'Output Name', 'Product Output'
            ],
            'validation_program_name': [
                'Validation Programs', 'Validation Program Name',
                'Validation Program', 'Val Program'
            ],
            'validation_output_name': [
                'Validation Output', 'Validation Output Name',
                'Val Output'
            ],
            'validator_name': [
                'Validation programmer', 'Validator', 
                'QC Programmer', 'Validation Programmer Name'
            ],
            'validation_status': [
                'Validation Status', 'QC Status', 'Status',
                'Validation Result', 'Val Status'
            ],
            'validation_date': [
                'Validation complete date', 'QC complete date',
                'QC date', 'Validation Date', 'Val Date'
            ],
            'comments': [
                'Validation comments', 'QC comments', 
                'QC Comment', 'Comments', 'Notes'
            ]
        }
    
    def fuzzy_match(self, column_name: str) -> Dict:
        """Fuzzy match a column name to canonical field"""
        best_match = None
        best_score = 0
        matched_with = ""
        
        for canonical, variations in self.canonical_mappings.items():
            for variation in variations:
                # Calculate similarity score
                score = fuzz.ratio(column_name.lower(), variation.lower())
                
                if score > best_score:
                    best_score = score
                    best_match = canonical
                    matched_with = variation
        
        # Set threshold for accepting match
        if best_score < 60:
            best_match = None
            matched_with = ""
        
        return {
            'original': column_name,
            'canonical': best_match,
            'confidence': best_score / 100,
            'matched_with': matched_with,
            'requires_verification': True  # Always require verification
        }

def apply_column_mappings(df, mappings):
    """Rename columns based on verified mappings"""
    rename_dict = {}
    for original, mapping_info in mappings.items():
        if mapping_info.get('canonical'):
            rename_dict[original] = mapping_info['canonical']
    
    return df.rename(columns=rename_dict)

def filter_pass_only(df):
    """Filter dataframe to Pass status only"""
    summary = {"pass": 0, "fail": 0, "pending": 0}
    
    if 'validation_status' not in df.columns:
        return {"data": df, "summary": summary}
    
    # Normalize status values
    df['validation_status'] = df['validation_status'].fillna('PENDING')
    df['validation_status'] = df['validation_status'].str.upper().str.strip()
    
    # Count statuses
    status_counts = df['validation_status'].value_counts()
    
    # Filter to Pass only
    pass_df = df[df['validation_status'].isin(['PASS', 'PASSED'])].copy()
    
    summary['pass'] = len(pass_df)
    summary['fail'] = status_counts.get('FAIL', 0) + status_counts.get('FAILED', 0)
    summary['pending'] = len(df) - summary['pass'] - summary['fail']
    
    return {"data": pass_df, "summary": summary}
```

#### `backend/form_generator.py` - DOCX Generation
```python
from docxtpl import DocxTemplate
from datetime import datetime
import re
import os

def generate_validation_form(validator: str, sheet: str, items: list, config: dict) -> str:
    """Generate a validation form for a specific validator"""
    
    # Create template if it doesn't exist
    ensure_template_exists()
    
    # Load template
    template = DocxTemplate('templates/validation_form.docx')
    
    # Format dates
    for item in items:
        if 'validation_date' in item and item['validation_date']:
            item['validation_date'] = format_date_pharmaceutical(item['validation_date'])
    
    # Prepare context
    context = {
        'protocol_no': config['protocol'],
        'project': config['project'],
        'task': sheet,
        
        # Paths
        'final_output_path': config['paths']['finalOutput'],
        'final_program_path': config['paths']['finalProgram'],
        'validation_output_path': config['paths']['validationOutput'],
        'validation_program_path': config['paths']['validationProgram'],
        
        # Risk and method (defaults)
        'risk_high_check': '☒',
        'risk_moderate_check': '☐',
        'risk_low_check': '☐',
        'method_double_check': '☒',
        'method_review_check': '☐',
        
        # Items
        'items': [
            {
                'no': idx + 1,
                'output_name': item.get('output_name', ''),
                'program_name': item.get('program_name', ''),
                'validation_output': item.get('validation_output_name', ''),
                'validation_program': item.get('validation_program_name', ''),
                'validator_print': validator,
                'initial_date': '',  # Left blank for signature
                'pass_check': '☒',  # All items are Pass
                'fail_check': '☐',
                'deviation': extract_deviation(item.get('comments', ''))
            }
            for idx, item in enumerate(items)
        ]
    }
    
    # Render template
    template.render(context)
    
    # Generate filename
    filename = sanitize_filename(
        f"{config['protocol']}_{config['project']}_{sheet}_{validator}.docx"
    )
    
    # Save file
    output_path = f"exports/{filename}"
    os.makedirs("exports", exist_ok=True)
    template.save(output_path)
    
    # Return form ID (in production, save to database)
    form_id = str(uuid.uuid4())
    # Store mapping of form_id to file path
    
    return form_id

def format_date_pharmaceutical(date_value) -> str:
    """Format date as DD-MMM-YYYY"""
    try:
        if isinstance(date_value, str):
            dt = datetime.strptime(date_value, '%Y-%m-%d')
        else:
            dt = date_value
        
        return dt.strftime('%d-%b-%Y').upper()
    except:
        return str(date_value)

def extract_deviation(comment: str) -> str:
    """Extract deviation ID from comment if present"""
    if not comment:
        return ''
    
    # Look for patterns like DEV-001, DEV001, etc.
    patterns = [
        r'DEV[-\s]?\d+',
        r'DEVIATION[-\s]?\d+',
        r'#\d+'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, comment, re.IGNORECASE)
        if match:
            return match.group()
    
    return ''

def sanitize_filename(filename: str) -> str:
    """Remove special characters from filename"""
    return re.sub(r'[<>:"/\\|?*]', '_', filename)

def ensure_template_exists():
    """Create a basic template if none exists"""
    os.makedirs("templates", exist_ok=True)
    # In production, copy actual template file
    # For now, you would upload your actual template
```

### 3. Frontend Implementation

#### `frontend/app/page.tsx` - Main Upload Page
```tsx
'use client';

import { useState } from 'react';
import { UploadWizard } from '@/components/upload-wizard';
import { Card } from '@/components/ui/card';

export default function HomePage() {
  return (
    <div className="container mx-auto py-8">
      <h1 className="text-3xl font-bold mb-8">
        CSR Validation Form Generator
      </h1>
      <UploadWizard />
    </div>
  );
}
```

#### `frontend/components/upload-wizard.tsx`
```tsx
'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { FileUpload } from './file-upload';
import { SheetSelector } from './sheet-selector';
import { PathConfiguration } from './path-configuration';
import { MappingVerification } from './mapping-verification';
import { GenerationSummary } from './generation-summary';

const STEPS = [
  'Upload Excel',
  'Select Sheets',
  'Configure Paths',
  'Verify Mappings',
  'Generate Forms'
];

export function UploadWizard() {
  const [currentStep, setCurrentStep] = useState(0);
  const [data, setData] = useState({
    uploadId: '',
    filename: '',
    sheets: [],
    selectedSheets: [],
    paths: {
      finalOutput: '',
      finalProgram: '',
      validationOutput: '',
      validationProgram: ''
    },
    protocol: '',
    project: '',
    mappings: {},
    summary: { pass: 0, fail: 0, pending: 0 }
  });

  const handleFileUpload = async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch('http://localhost:8000/api/upload', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();
    setData(prev => ({
      ...prev,
      uploadId: result.upload_id,
      filename: result.filename,
      sheets: result.sheets
    }));
    setCurrentStep(1);
  };

  const handleSheetSelection = async (selected: string[]) => {
    setData(prev => ({ ...prev, selectedSheets: selected }));
    
    // Get fuzzy matching suggestions
    const response = await fetch(
      `http://localhost:8000/api/fuzzy-match/${data.uploadId}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(selected)
      }
    );
    
    const result = await response.json();
    setData(prev => ({ ...prev, mappings: result.mappings }));
    setCurrentStep(2);
  };

  const handlePathConfiguration = (paths: any, protocol: string, project: string) => {
    setData(prev => ({ ...prev, paths, protocol, project }));
    setCurrentStep(3);
  };

  const handleMappingVerification = (verifiedMappings: any) => {
    setData(prev => ({ ...prev, mappings: verifiedMappings }));
    setCurrentStep(4);
  };

  const handleGeneration = async () => {
    const response = await fetch('http://localhost:8000/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        upload_id: data.uploadId,
        selected_sheets: data.selectedSheets,
        mappings: data.mappings,
        config: {
          protocol: data.protocol,
          project: data.project,
          paths: data.paths
        }
      })
    });

    const result = await response.json();
    setData(prev => ({ 
      ...prev, 
      forms: result.forms,
      summary: result.summary 
    }));
  };

  return (
    <Card className="w-full max-w-4xl mx-auto">
      <CardHeader>
        <CardTitle>{STEPS[currentStep]}</CardTitle>
        <Progress value={(currentStep + 1) / STEPS.length * 100} />
      </CardHeader>
      
      <CardContent>
        {currentStep === 0 && (
          <FileUpload onUpload={handleFileUpload} />
        )}
        
        {currentStep === 1 && (
          <SheetSelector
            sheets={data.sheets}
            onSelect={handleSheetSelection}
          />
        )}
        
        {currentStep === 2 && (
          <PathConfiguration
            onConfigure={handlePathConfiguration}
          />
        )}
        
        {currentStep === 3 && (
          <MappingVerification
            mappings={data.mappings}
            onVerify={handleMappingVerification}
          />
        )}
        
        {currentStep === 4 && (
          <GenerationSummary
            summary={data.summary}
            forms={data.forms}
            onGenerate={handleGeneration}
          />
        )}
      </CardContent>
    </Card>
  );
}
```

#### `frontend/components/mapping-verification.tsx`
```tsx
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';

const CANONICAL_FIELDS = [
  { value: 'program_name', label: 'Program Name' },
  { value: 'output_name', label: 'Output Name' },
  { value: 'validation_program_name', label: 'Validation Program' },
  { value: 'validation_output_name', label: 'Validation Output' },
  { value: 'validator_name', label: 'Validator Name' },
  { value: 'validation_status', label: 'Validation Status' },
  { value: 'validation_date', label: 'Validation Date' },
  { value: 'comments', label: 'Comments' },
  { value: 'skip', label: 'Skip this column' }
];

interface MappingVerificationProps {
  mappings: any;
  onVerify: (mappings: any) => void;
}

export function MappingVerification({ mappings, onVerify }: MappingVerificationProps) {
  const [verifiedMappings, setVerifiedMappings] = useState(mappings);

  const updateMapping = (sheet: string, column: string, value: string) => {
    setVerifiedMappings(prev => ({
      ...prev,
      [sheet]: {
        ...prev[sheet],
        [column]: {
          ...prev[sheet][column],
          canonical: value === 'skip' ? null : value,
          verified: true
        }
      }
    }));
  };

  const getConfidenceBadge = (confidence: number) => {
    if (confidence >= 0.9) return <Badge className="bg-green-500">High</Badge>;
    if (confidence >= 0.7) return <Badge className="bg-yellow-500">Medium</Badge>;
    return <Badge className="bg-red-500">Low - Review Required</Badge>;
  };

  return (
    <div className="space-y-6">
      <Alert>
        <AlertDescription>
          Please verify all column mappings below. The system has automatically 
          matched columns using fuzzy matching. Adjust any incorrect mappings before proceeding.
        </AlertDescription>
      </Alert>

      {Object.entries(verifiedMappings).map(([sheet, sheetMappings]: [string, any]) => (
        <div key={sheet} className="space-y-4">
          <h3 className="font-semibold text-lg">Sheet: {sheet}</h3>
          
          {Object.entries(sheetMappings).map(([column, mapping]: [string, any]) => (
            <div key={column} className="grid grid-cols-3 gap-4 p-4 border rounded-lg">
              <div>
                <div className="font-medium">{column}</div>
                <div className="text-sm text-gray-500">
                  {mapping.matched_with && `Matched with: ${mapping.matched_with}`}
                </div>
              </div>
              
              <Select
                defaultValue={mapping.canonical || 'skip'}
                onValueChange={(value) => updateMapping(sheet, column, value)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CANONICAL_FIELDS.map(field => (
                    <SelectItem key={field.value} value={field.value}>
                      {field.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              
              <div className="flex items-center justify-end">
                {getConfidenceBadge(mapping.confidence)}
              </div>
            </div>
          ))}
        </div>
      ))}

      <Button 
        onClick={() => onVerify(verifiedMappings)} 
        className="w-full"
        size="lg"
      >
        Confirm All Mappings
      </Button>
    </div>
  );
}
```

### 4. Create Word Template

Create a basic template structure at `backend/templates/validation_form.docx`:

```
Protocol No: {{ protocol_no }}    Project: {{ project }}    Task: {{ task }}

Final Product:
  Output folder path: {{ final_output_path }}
  Program folder path: {{ final_program_path }}

Validation:
  Output folder path: {{ validation_output_path }}
  Program folder path: {{ validation_program_path }}

Risk level: {{ risk_high_check }} High  {{ risk_moderate_check }} Moderate  {{ risk_low_check }} Low

Validation Method: {{ method_review_check }} Code review  {{ method_double_check }} Double programming

[TABLE]
No. | Output Name | Program Name | Validation Output | Validation Program Name | Validator (Print) | Initial/Date | Validation Status | Deviation #

{% for item in items %}
{{ item.no }} | {{ item.output_name }} | {{ item.program_name }} | {{ item.validation_output }} | {{ item.validation_program }} | {{ item.validator_print }} | {{ item.initial_date }} | {{ item.pass_check }} Pass {{ item.fail_check }} Fail | {{ item.deviation }}
{% endfor %}

Signatures:
Lead Study Statistical Programmer: _______________________  Date: __________

Statistician/Project Analyst: _______________________  Date: __________

Program Validator: _______________________  Date: __________
```

## Running the Application

### Start Backend
```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
uvicorn main:app --reload --port 8000
```

### Start Frontend
```bash
cd frontend
npm run dev
```

Visit http://localhost:3000 to use the application.

## Testing the Application

### Test Data Structure
Create a test Excel file with sheets named SDTM, ADaM, and TFLs with columns matching your sample data:
- Programs
- Output
- Validation Programs
- Validation Output
- Validation programmer
- Validation Status (with values: Pass, Fail, Pending)

### Test Flow
1. Upload the Excel file
2. Select all sheets
3. Enter sample paths
4. Verify the fuzzy matching worked correctly
5. Adjust any incorrect mappings
6. Generate forms
7. Check that only "Pass" items are included
8. Verify the summary shows correct counts

## Next Development Steps

### Priority 1 (Essential)
- [ ] Add database persistence (PostgreSQL)
- [ ] Implement proper error handling
- [ ] Add loading states in UI
- [ ] Create actual Word template matching your format

### Priority 2 (Important)
- [ ] Add mapping template save/load
- [ ] Implement batch download as ZIP
- [ ] Add statistics tracking
- [ ] Create admin dashboard

### Priority 3 (Nice to Have)
- [ ] Add progress indicators for large files
- [ ] Implement caching for performance
- [ ] Add export history view
- [ ] Create user documentation

## Common Issues & Solutions

### Issue: Fuzzy matching not accurate
**Solution**: Adjust threshold in `MappingEngine` (currently 60%)

### Issue: Date formatting errors
**Solution**: Add more date format patterns to `format_date_pharmaceutical()`

### Issue: Special characters in filenames
**Solution**: `sanitize_filename()` function handles this

### Issue: Large files timeout
**Solution**: Implement chunked processing for files >500 rows

## Support Resources

- FastAPI Docs: https://fastapi.tiangolo.com/
- Next.js Docs: https://nextjs.org/docs
- python-docx: https://python-docx.readthedocs.io/
- docxtpl: https://docxtpl.readthedocs.io/
