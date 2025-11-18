# CSR Validation Form Generator – Refined Implementation Spec

## Executive Summary
Build a specialized web application for pharmaceutical CSR (Clinical Study Report) validation that transforms Excel tracking files into professional DOCX validation forms. The system addresses the critical pain point of manual form creation while ensuring compliance with double-programming validation standards.

## Problem Statement
Current manual process involves:
- Copying data from Excel trackers with inconsistent column names
- Creating individual Word documents for each validator
- Ensuring proper grouping so validators sign once
- Maintaining consistency across multiple sheets (SDTM, ADaM, TFLs)

## Solution Architecture

### Core Value Propositions
1. **Intelligent Mapping**: Auto-detect columns despite naming variations
2. **Efficient Grouping**: One signature per validator per task
3. **Professional Output**: DocuSign-ready DOCX forms
4. **Audit Trail**: Complete tracking of all operations

## Refined Data Model

### Observed Column Variations (from samples)
```yaml
Program Files:
  - "Programs"
  - "Program Name"
  - "Validation Programs"
  - "Validation Program Name"

Output Files:
  - "Output"
  - "Output Name"  
  - "Validation Output"
  - "Validation Output Name"

Validators:
  - "Validation programmer"
  - "Validator"
  - "QC Programmer"
  - "Product programmer"

Status:
  - "Validation Status"
  - "QC Status"
  - "Product Status"

Dates:
  - "Validation complete date"
  - "QC complete date"
  - "QC date"
  - "Product Target Complete Date"
```

### Canonical Schema
```typescript
interface ValidationItem {
  // Core identifiers
  task: string;              // Sheet name or type (SDTM/ADaM/TFLs)
  order: number;             // Row sequence
  
  // Artifact details
  domain?: string;           // For SDTM/ADaM
  tfl_no?: string;          // For TFLs (e.g., "Table 14.1.1.1")
  description?: string;      // Table Title or Description
  
  // Program files
  program_name: string;      // Primary program
  output_name: string;       // Primary output
  validation_program_name?: string;
  validation_output_name?: string;
  
  // People
  product_programmer?: string;
  validator_name: string;
  qc_programmer?: string;
  
  // Status & Dates
  validation_status: 'Pass' | 'Fail' | 'Pending';
  validation_date?: Date;
  qc_status?: 'PASS' | 'FAIL' | 'Pending';
  qc_date?: Date;
  
  // Comments
  validation_comments?: string;
  qc_comments?: string;
  deviation_id?: string;     // Extracted from comments
}
```

## Enhanced Mapping Engine

### Three-Tier Mapping Strategy
```python
class EnhancedMappingEngine:
    def __init__(self):
        self.mapping_tiers = {
            'tier1_exact': {
                'Programs': 'program_name',
                'Output': 'output_name',
                'Validation Programs': 'validation_program_name',
                'Validation Output': 'validation_output_name'
            },
            'tier2_patterns': [
                (r'.*[Pp]rogram.*', 'program_name'),
                (r'.*[Oo]utput.*', 'output_name'),
                (r'.*[Vv]alidator.*', 'validator_name'),
                (r'.*[Vv]alidation.*[Ss]tatus.*', 'validation_status')
            ],
            'tier3_fuzzy': {
                'threshold': 0.85,
                'synonyms': {
                    'validator': ['programmer', 'QC', 'reviewer'],
                    'status': ['complete', 'result', 'outcome']
                }
            }
        }
    
    def profile_column(self, series: pd.Series) -> Dict:
        """Analyze column content to assist mapping"""
        profile = {
            'has_sas_files': series.str.contains(r'\.sas$', na=False).any(),
            'has_rtf_files': series.str.contains(r'\.rtf$', na=False).any(),
            'has_sas7bdat': series.str.contains(r'\.sas7bdat$', na=False).any(),
            'has_dates': pd.to_datetime(series, errors='coerce').notna().any(),
            'has_pass_fail': series.str.upper().isin(['PASS', 'FAIL']).any(),
            'looks_like_names': self._detect_names(series),
            'unique_ratio': series.nunique() / len(series)
        }
        return profile
    
    def smart_map(self, df: pd.DataFrame) -> Dict:
        """Multi-strategy mapping with confidence scores"""
        mappings = {}
        
        for column in df.columns:
            # Skip if already mapped
            if column in ['Order', 'LP', 'Section', 'Category']:
                continue
            
            # Tier 1: Exact match
            if mapping := self.mapping_tiers['tier1_exact'].get(column):
                mappings[column] = {
                    'canonical': mapping,
                    'confidence': 1.0,
                    'method': 'exact'
                }
                continue
            
            # Tier 2: Pattern matching
            for pattern, canonical in self.mapping_tiers['tier2_patterns']:
                if re.match(pattern, column):
                    mappings[column] = {
                        'canonical': canonical,
                        'confidence': 0.9,
                        'method': 'pattern'
                    }
                    break
            
            # Tier 3: Content profiling + fuzzy
            if column not in mappings:
                profile = self.profile_column(df[column])
                mappings[column] = self.infer_from_content(column, profile)
        
        return mappings
```

## Document Generation Enhancements

### Template Structure (from observed samples)
```python
class ValidationFormGenerator:
    def __init__(self):
        self.template_structure = {
            'header': {
                'protocol_no': 'AK112-301',
                'project': 'CSR',
                'task': 'TFLs',  # or SDTM, ADaM
                'paths': {
                    'final_output': 'F:\\AK112_SMT112\\AK112-301\\FINAL_CSR\\Output',
                    'final_program': 'F:\\AK112_SMT112\\AK112-301\\FINAL_CSR\\Programs',
                    'validation_output': 'F:\\AK112_SMT112\\AK112-301\\FINAL_CSR\\Validation\\V_data',
                    'validation_program': 'F:\\AK112_SMT112\\AK112-301\\FINAL_CSR\\Validation\\v_Programs'
                }
            },
            'risk_validation': {
                'risk_level': ['High', 'Moderate', 'Low'],
                'validation_method': ['Double programming', 'Code review']
            },
            'table_columns': [
                'No.',
                'Output Name',
                'Program Name', 
                'Validation Output',
                'Validation Program Name',
                'Validator (Print)',
                'Initial/Date',
                'Validation Status',
                'Deviation # (if Any)'
            ],
            'signatures': [
                'Lead Study Statistical Programmer',
                'Statistician/Project Analyst',
                'Program Validator'
            ]
        }
    
    def generate_grouped_forms(self, items: List[Dict], settings: Dict) -> List[bytes]:
        """Generate one form per validator per task"""
        grouped = self.group_by_validator_and_task(items)
        forms = []
        
        for group_key, group_items in grouped.items():
            validator, task = group_key.split('_', 1)
            
            context = {
                **settings,
                'task': task,
                'items': group_items,
                'validator_name': validator,
                'generation_date': datetime.now().strftime('%d-%b-%Y')
            }
            
            forms.append(self.render_docx(context))
        
        return forms
    
    def render_status_checkboxes(self, status: str) -> Dict:
        """Render checkbox glyphs for Pass/Fail status"""
        normalized = status.upper() if status else 'PENDING'
        
        return {
            'pass_box': '☒' if normalized in ['PASS', 'PASSED'] else '☐',
            'fail_box': '☒' if normalized in ['FAIL', 'FAILED'] else '☐'
        }
```

## API Refinements

### Upload Response with Smart Suggestions
```json
POST /api/upload
Response:
{
  "workbook_id": "uuid",
  "sheets": [
    {
      "name": "TFLs",
      "row_count": 16,
      "detected_type": "Tables_Figures_Listings",
      "mapping_suggestions": {
        "TFL NO": {
          "canonical": "tfl_number",
          "confidence": 0.95,
          "reason": "exact_match"
        },
        "Validation programmer": {
          "canonical": "validator_name", 
          "confidence": 0.92,
          "reason": "synonym_match",
          "alternatives": ["qc_programmer", "reviewer_name"]
        },
        "Programs": {
          "canonical": "program_name",
          "confidence": 1.0,
          "reason": "content_profile",
          "profile": {
            "all_sas_files": true,
            "sample": ["t-14-1-1-1-disp-scr.sas"]
          }
        }
      }
    }
  ]
}
```

### Validation Rules Engine
```python
class ValidationRules:
    def __init__(self):
        self.rules = {
            'required_fields': [
                'program_name',
                'output_name', 
                'validator_name'
            ],
            'status_values': {
                'valid': ['Pass', 'Fail', 'PASS', 'FAIL', 'Pending'],
                'normalize_to': {'PASS': 'Pass', 'FAIL': 'Fail'}
            },
            'file_extensions': {
                'programs': ['.sas', '.R', '.r'],
                'outputs': ['.rtf', '.pdf', '.docx', '.sas7bdat', '.xlsx']
            }
        }
    
    def validate_row(self, row: Dict) -> Dict:
        """Validate and normalize a single row"""
        errors = []
        warnings = []
        
        # Check required fields
        for field in self.rules['required_fields']:
            if not row.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate file extensions
        if prog := row.get('program_name'):
            if not any(prog.endswith(ext) for ext in self.rules['file_extensions']['programs']):
                warnings.append(f"Unusual program extension: {prog}")
        
        # Normalize status
        if status := row.get('validation_status'):
            if normalized := self.rules['status_values']['normalize_to'].get(status.upper()):
                row['validation_status'] = normalized
        
        return {
            'row': row,
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
```

## Frontend Components

### Mapping Wizard Component
```typescript
interface MappingWizardProps {
  sheets: SheetInfo[];
  suggestions: MappingSuggestions;
  onComplete: (mappings: ConfirmedMappings) => void;
}

const MappingWizard: React.FC<MappingWizardProps> = ({ sheets, suggestions, onComplete }) => {
  const [currentSheet, setCurrentSheet] = useState(0);
  const [mappings, setMappings] = useState<Map<string, ColumnMapping>>(new Map());
  
  const renderConfidenceIndicator = (confidence: number) => {
    if (confidence >= 0.95) return <Badge variant="success">High Confidence</Badge>;
    if (confidence >= 0.85) return <Badge variant="warning">Medium Confidence</Badge>;
    return <Badge variant="danger">Low Confidence - Review Required</Badge>;
  };
  
  const renderMappingRow = (column: string, suggestion: Suggestion) => (
    <div className="grid grid-cols-4 gap-4 p-4 border-b">
      <div className="font-medium">{column}</div>
      <Select
        defaultValue={suggestion.canonical}
        onValueChange={(value) => updateMapping(column, value)}
      >
        <SelectTrigger>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {CANONICAL_FIELDS.map(field => (
            <SelectItem key={field} value={field}>
              {formatFieldName(field)}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {renderConfidenceIndicator(suggestion.confidence)}
      <div className="text-sm text-gray-600">
        {suggestion.reason === 'content_profile' && (
          <span>Detected: {suggestion.profile.description}</span>
        )}
      </div>
    </div>
  );
  
  return (
    <Card className="w-full max-w-4xl">
      <CardHeader>
        <CardTitle>Column Mapping - {sheets[currentSheet].name}</CardTitle>
        <Progress value={(currentSheet + 1) / sheets.length * 100} />
      </CardHeader>
      <CardContent>
        {Object.entries(suggestions[sheets[currentSheet].name]).map(([col, sug]) => 
          renderMappingRow(col, sug)
        )}
      </CardContent>
      <CardFooter className="flex justify-between">
        <Button 
          variant="outline" 
          onClick={() => setCurrentSheet(Math.max(0, currentSheet - 1))}
          disabled={currentSheet === 0}
        >
          Previous
        </Button>
        <Button 
          onClick={() => {
            if (currentSheet === sheets.length - 1) {
              onComplete(mappings);
            } else {
              setCurrentSheet(currentSheet + 1);
            }
          }}
        >
          {currentSheet === sheets.length - 1 ? 'Complete' : 'Next Sheet'}
        </Button>
      </CardFooter>
    </Card>
  );
};
```

## Deployment Configuration

### Production Docker Setup
```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libreoffice \
    pandoc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Run with gunicorn
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]
```

### Environment Configuration
```yaml
# .env.production
# Database
DATABASE_URL=postgresql://user:pass@db:5432/csr_validator
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Security
JWT_SECRET_KEY=<generate-secure-key>
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
CORS_ORIGINS=https://your-domain.com

# Storage
S3_ENDPOINT=https://s3.amazonaws.com
S3_BUCKET=csr-validator-files
S3_ACCESS_KEY=<access-key>
S3_SECRET_KEY=<secret-key>

# Features
MAX_FILE_SIZE_MB=50
ALLOWED_EXTENSIONS=.xlsx,.xls
ENABLE_AUDIT_LOG=true
ENABLE_METRICS=true

# Document Generation
DOCX_TEMPLATE_PATH=/app/templates/validation_form.docx
BATCH_SIZE_LIMIT=100
GENERATION_TIMEOUT_SECONDS=300
```

## Performance Optimizations

### Excel Processing
```python
class OptimizedExcelProcessor:
    def __init__(self):
        self.chunk_size = 1000
        
    def process_large_file(self, filepath: str) -> Generator:
        """Process Excel file in chunks"""
        with pd.ExcelFile(filepath) as xl:
            for sheet_name in xl.sheet_names:
                # Read in chunks
                for chunk in pd.read_excel(
                    xl, 
                    sheet_name=sheet_name,
                    chunksize=self.chunk_size
                ):
                    yield self.process_chunk(chunk, sheet_name)
    
    def parallel_sheet_processing(self, filepath: str) -> Dict:
        """Process multiple sheets in parallel"""
        from concurrent.futures import ThreadPoolExecutor
        
        with pd.ExcelFile(filepath) as xl:
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {
                    executor.submit(self.process_sheet, xl, sheet): sheet
                    for sheet in xl.sheet_names
                }
                
                results = {}
                for future in concurrent.futures.as_completed(futures):
                    sheet = futures[future]
                    results[sheet] = future.result()
                
                return results
```

### Caching Strategy
```python
class CacheManager:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.ttl = 3600  # 1 hour
    
    def cache_mapping_template(self, template_id: str, mapping: Dict):
        """Cache frequently used mapping templates"""
        key = f"mapping_template:{template_id}"
        self.redis.setex(key, self.ttl, json.dumps(mapping))
    
    def cache_processed_workbook(self, workbook_id: str, data: Dict):
        """Cache processed workbook data"""
        key = f"workbook:{workbook_id}"
        self.redis.setex(key, self.ttl, pickle.dumps(data))
```

## Monitoring & Observability

### Key Metrics
```python
# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge

# Counters
uploads_total = Counter('csr_uploads_total', 'Total number of file uploads')
forms_generated = Counter('csr_forms_generated', 'Total forms generated')
mapping_errors = Counter('csr_mapping_errors', 'Mapping errors encountered')

# Histograms
processing_duration = Histogram('csr_processing_seconds', 'Excel processing time')
generation_duration = Histogram('csr_generation_seconds', 'Form generation time')

# Gauges
active_sessions = Gauge('csr_active_sessions', 'Current active user sessions')
queue_size = Gauge('csr_queue_size', 'Document generation queue size')
```

### Structured Logging
```python
import structlog

logger = structlog.get_logger()

class AuditLogger:
    def log_upload(self, user_id: str, file_info: Dict):
        logger.info(
            "file_uploaded",
            user_id=user_id,
            filename=file_info['name'],
            size_bytes=file_info['size'],
            sheet_count=len(file_info['sheets']),
            correlation_id=generate_correlation_id()
        )
    
    def log_generation(self, export_id: str, stats: Dict):
        logger.info(
            "forms_generated",
            export_id=export_id,
            form_count=stats['form_count'],
            total_rows=stats['total_rows'],
            validators=stats['unique_validators'],
            duration_ms=stats['duration_ms']
        )
```

## Error Handling Patterns

### Graceful Degradation
```python
class ResilientProcessor:
    def process_with_fallbacks(self, data: Any) -> Result:
        """Multi-level fallback strategy"""
        strategies = [
            self.primary_processing,
            self.fallback_processing,
            self.minimal_processing
        ]
        
        for strategy in strategies:
            try:
                return strategy(data)
            except ProcessingError as e:
                logger.warning(f"Strategy {strategy.__name__} failed: {e}")
                continue
        
        # If all strategies fail, return partial result
        return Result(
            success=False,
            partial_data=self.extract_minimal_data(data),
            errors=["All processing strategies failed"]
        )
```

## Testing Enhancements

### Property-Based Testing
```python
from hypothesis import given, strategies as st

class TestMappingEngine:
    @given(
        headers=st.lists(
            st.text(min_size=1, max_size=50),
            min_size=5,
            max_size=30
        )
    )
    def test_mapping_always_returns_result(self, headers):
        """Property: mapping engine always returns a result"""
        engine = MappingEngine()
        result = engine.map_columns(headers)
        
        assert len(result) == len(headers)
        assert all('canonical' in v for v in result.values())
        assert all('confidence' in v for v in result.values())
```

### Golden File Testing
```python
class TestDocumentGeneration:
    def test_document_structure_stability(self):
        """Ensure document structure remains consistent"""
        context = load_fixture('standard_context.json')
        
        generator = ValidationFormGenerator()
        result = generator.generate(context)
        
        # Extract XML structure (ignore variable content)
        structure = extract_structure(result)
        golden = load_golden('expected_structure.xml')
        
        assert structure == golden, "Document structure changed unexpectedly"
```

## Migration Path

### Phase 1: MVP (Weeks 1-2)
- Basic upload and parsing
- Manual column mapping
- Simple DOCX generation
- Single-sheet support

### Phase 2: Enhanced (Weeks 3-4)
- Smart mapping with confidence scores
- Multi-sheet support
- Grouping by validator
- Basic admin panel

### Phase 3: Production (Weeks 5-6)
- Full audit logging
- Performance optimization
- Comprehensive testing
- Docker deployment

### Phase 4: Scale (Ongoing)
- Multi-tenant support
- Advanced analytics
- API for integration
- Automated testing pipeline

## Success Criteria

### Functional Requirements
- ✅ Handle all Excel formats from samples
- ✅ Map columns with >90% accuracy
- ✅ Generate valid DOCX files
- ✅ Support multi-sheet workbooks
- ✅ Group by validator correctly

### Non-Functional Requirements
- ⚡ Process 1000 rows in <5 seconds
- 🔒 Secure file handling
- 📊 Complete audit trail
- 🚀 99.9% uptime
- 📱 Responsive UI

## Clarifications Needed

Based on sample analysis:

1. **Path Configuration**: Should folder paths be:
   - User-configurable per project?
   - Stored in project templates?
   - Extracted from Excel metadata?

2. **Validator Assignment**: When multiple validators listed (e.g., "Amulya, Jayant"):
   - Create separate forms for each?
   - Keep combined in single form?

3. **Status Normalization**: Observed variations (PASS, Pass, pass):
   - Standardize to which format?
   - Preserve original in audit?

4. **Sheet Processing**: For multi-sheet workbooks:
   - Process all sheets by default?
   - Allow sheet selection?
   - Maintain sheet relationships?

5. **Deviation Tracking**: Extract deviation IDs from:
   - Dedicated column?
   - Comments field with regex?
   - Manual entry?

## Conclusion

This refined specification incorporates:
- Real-world data patterns from sample files
- Industry best practices for document generation
- Scalable architecture for enterprise use
- Comprehensive testing and monitoring

The system will significantly reduce manual effort while ensuring consistency and compliance in the CSR validation process.
