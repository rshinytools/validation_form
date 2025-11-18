# CSR Validation Form Generator - CLAUDE.md

## Project Overview
Build a web application that reads CSR (Clinical Study Report) Excel tracking files and generates professional validation forms (DOCX) for SAS/R double-programming validation. The system must handle column header variance, support multi-sheet selection, and create grouped forms for validators to sign once.

## Key Business Requirements

### Core Functionality
1. **Excel Ingestion**: Read multi-sheet workbooks with varying column names
2. **Smart Mapping**: Auto-detect and map columns using fuzzy matching
3. **Form Generation**: Create DOCX validation forms grouped by validator
4. **DocuSign Ready**: Generate forms suitable for manual DocuSign upload

### Critical Features
- **Multi-sheet support**: SDTM, ADaM, TFLs sheets with different structures
- **Grouping**: One form per validator per task (they sign once)
- **Header variance**: Handle "Programs" vs "Program Name", "Validation programmer" vs "Validator"
- **Status normalization**: Convert PASS/pass/Pass to consistent format

## Technical Stack

### Frontend
- **Next.js 14** with App Router
- **TypeScript** for type safety
- **Tailwind CSS** + shadcn/ui for elegant UI
- **React Hook Form** + Zod for validation

### Backend
- **FastAPI** (Python 3.11)
- **Pandas** for Excel processing
- **python-docx** / **docxtpl** for DOCX generation
- **RapidFuzz** for fuzzy string matching

### Infrastructure
- **PostgreSQL** for production data
- **Docker** for containerization
- **Nginx** for reverse proxy
- **S3-compatible storage** for files

## Implementation Plan

### Phase 1: Core Infrastructure (Week 1)
```bash
# Project structure
csr-validator/
├── frontend/           # Next.js app
├── backend/           # FastAPI app
├── docker/           # Docker configs
├── docs/            # Documentation
└── tests/          # Test suites
```

**Tasks:**
1. Set up Next.js + FastAPI scaffold
2. Configure Docker development environment
3. Set up PostgreSQL + migrations
4. Implement authentication (NextAuth + JWT)

### Phase 2: Excel Processing Engine (Week 1-2)
```python
# Core mapping engine
class MappingEngine:
    def __init__(self):
        self.synonyms = {
            'program': ['Programs', 'Program Name', 'Program'],
            'validator': ['Validation programmer', 'Validator', 'QC Programmer'],
            'status': ['Validation Status', 'QC Status', 'Status']
        }
    
    def auto_map(self, headers: List[str]) -> Dict[str, str]:
        """Fuzzy match headers to canonical fields"""
        pass
```

**Tasks:**
1. Build Excel reader with multi-sheet support
2. Implement fuzzy matching algorithm
3. Create mapping templates system
4. Build column profiling (detect .sas files, dates, etc.)

### Phase 3: Document Generation (Week 2)
```python
# DOCX template structure
template_context = {
    'protocol_no': 'AK112-301',
    'project': 'CSR',
    'task': 'TFLs',
    'risk_level': 'High',  # High/Moderate/Low
    'validation_method': 'Double programming',
    'items': [
        {
            'output_name': 'f-14-2-1-1d-pfs-km-iaitt-itt.rtf',
            'program_name': 'f-14-2-1-1d-pfs-km-iaitt-itt.sas',
            'validator_name': 'Amulya',
            'validation_status': 'Pass'  # Pass/Fail
        }
    ]
}
```

**Tasks:**
1. Create DOCX template with proper structure
2. Implement grouping logic (per validator per task)
3. Build status checkbox rendering (☒ Pass / ☐ Fail)
4. Add signature blocks

### Phase 4: Frontend UI (Week 2-3)
```typescript
// Key UI components
- UploadWizard: Multi-step upload process
- MappingEditor: Visual column mapping
- ValidationPreview: Review before generation
- DocumentManager: Download generated files
```

**Tasks:**
1. Build upload wizard with drag-drop
2. Create mapping interface with confidence scores
3. Implement preview with filters
4. Add download manager with ZIP support

### Phase 5: Admin Panel (Week 3)
```typescript
// Admin features
- Dashboard: KPIs and metrics
- AuditLog: Track all actions
- Templates: Manage mapping templates
- Users: RBAC management
```

**Tasks:**
1. Build admin dashboard
2. Implement audit logging
3. Create template management
4. Add user/role management

## Key Implementation Details

### Column Mapping Algorithm
```python
def map_columns(self, headers: List[str]) -> Dict:
    """
    Smart column mapping with fallback strategy:
    1. Exact match
    2. Synonym lookup
    3. Fuzzy match (>85% confidence)
    4. Manual selection
    """
    mappings = {}
    
    for header in headers:
        # Try exact match
        canonical = self.find_exact_match(header)
        
        # Try synonym
        if not canonical:
            canonical = self.find_synonym(header)
        
        # Try fuzzy match
        if not canonical:
            canonical, confidence = self.fuzzy_match(header)
            if confidence < 0.85:
                canonical = None  # Require manual mapping
        
        mappings[header] = {
            'canonical': canonical,
            'confidence': confidence,
            'requires_confirmation': confidence < 0.95
        }
    
    return mappings
```

### Grouping Strategy
```python
def group_by_validator(self, items: List[Dict], task: str) -> Dict:
    """
    Group validation items by validator for single signature
    """
    groups = defaultdict(list)
    
    for item in items:
        validator = item.get('validator_name')
        if validator:
            groups[f"{validator}_{task}"].append(item)
    
    return groups
```

### DOCX Generation Pattern
```python
from docxtpl import DocxTemplate

def generate_validation_form(self, context: Dict) -> bytes:
    """Generate DOCX using template"""
    template = DocxTemplate('templates/validation_form.docx')
    
    # Render checkboxes
    context['risk_checkboxes'] = {
        'high': '☒' if context['risk_level'] == 'High' else '☐',
        'moderate': '☒' if context['risk_level'] == 'Moderate' else '☐',
        'low': '☒' if context['risk_level'] == 'Low' else '☐'
    }
    
    # Render status checkboxes for each item
    for item in context['items']:
        item['pass_check'] = '☒' if item['validation_status'] == 'Pass' else '☐'
        item['fail_check'] = '☒' if item['validation_status'] == 'Fail' else '☐'
    
    template.render(context)
    
    # Return as bytes for download
    output = BytesIO()
    template.save(output)
    return output.getvalue()
```

## API Endpoints

### Core Endpoints
```python
# Upload and processing
POST   /api/upload              # Upload Excel file
GET    /api/workbooks/{id}      # Get workbook details
POST   /api/workbooks/{id}/map  # Submit column mappings
GET    /api/workbooks/{id}/preview  # Preview normalized data
POST   /api/generate            # Generate validation forms
GET    /api/exports/{id}/download   # Download generated files

# Templates and settings
GET    /api/templates           # List mapping templates
POST   /api/templates           # Save mapping template
GET    /api/settings/project    # Get project settings
POST   /api/settings/project    # Save project settings
```

### Admin Endpoints
```python
# Admin only
GET    /api/admin/stats         # Dashboard statistics
GET    /api/admin/audit         # Audit log
GET    /api/admin/users         # User management
POST   /api/admin/users         # Create user
PATCH  /api/admin/users/{id}    # Update user/roles
```

## Database Schema

```sql
-- Core tables
CREATE TABLE workbooks (
    id UUID PRIMARY KEY,
    filename VARCHAR(255),
    file_hash VARCHAR(64),
    sheet_names JSONB,
    uploaded_by UUID REFERENCES users(id),
    uploaded_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE mappings (
    id UUID PRIMARY KEY,
    workbook_id UUID REFERENCES workbooks(id),
    sheet_name VARCHAR(100),
    column_mappings JSONB,
    confidence_scores JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE validation_items (
    id UUID PRIMARY KEY,
    workbook_id UUID REFERENCES workbooks(id),
    task VARCHAR(50),
    program_name VARCHAR(255),
    output_name VARCHAR(255),
    validator_name VARCHAR(100),
    validation_status VARCHAR(20),
    processed_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE exports (
    id UUID PRIMARY KEY,
    workbook_id UUID REFERENCES workbooks(id),
    file_count INTEGER,
    total_items INTEGER,
    grouping_mode VARCHAR(50),
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Admin tables
CREATE TABLE audit_log (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    action VARCHAR(50),
    resource_type VARCHAR(50),
    resource_id UUID,
    details JSONB,
    ip_address INET,
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Docker Setup

```yaml
# docker-compose.yml
version: '3.8'

services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://backend:8000
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/csr_validator
      - JWT_SECRET=${JWT_SECRET}
    volumes:
      - ./uploads:/app/uploads
      - ./exports:/app/exports
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=csr_validator
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on:
      - frontend
      - backend

volumes:
  postgres_data:
```

## Testing Strategy

### Unit Tests
```python
# Test mapping engine
def test_fuzzy_mapping():
    engine = MappingEngine()
    result = engine.map_column("Validation programmer")
    assert result['canonical'] == 'validator_name'
    assert result['confidence'] > 0.9

# Test grouping
def test_validator_grouping():
    items = [
        {'validator_name': 'Amulya', 'program': 'test1.sas'},
        {'validator_name': 'Amulya', 'program': 'test2.sas'},
        {'validator_name': 'Jayant', 'program': 'test3.sas'}
    ]
    groups = group_by_validator(items, 'TFLs')
    assert len(groups['Amulya_TFLs']) == 2
    assert len(groups['Jayant_TFLs']) == 1
```

### Integration Tests
```python
# Test full workflow
async def test_complete_workflow():
    # Upload file
    response = await client.post("/api/upload", files={"file": excel_file})
    workbook_id = response.json()["id"]
    
    # Submit mappings
    mappings = {...}
    response = await client.post(f"/api/workbooks/{workbook_id}/map", json=mappings)
    
    # Generate forms
    response = await client.post("/api/generate", json={
        "workbook_id": workbook_id,
        "grouping": "per_validator"
    })
    export_id = response.json()["export_id"]
    
    # Download result
    response = await client.get(f"/api/exports/{export_id}/download")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
```

## Security Considerations

1. **File Upload Security**
   - Validate file types (only .xlsx, .xls)
   - Scan for malware
   - Limit file size (max 50MB)
   - Generate unique file names

2. **Authentication & Authorization**
   - JWT tokens with short expiry
   - HttpOnly cookies for tokens
   - RBAC with roles: Admin, Manager, User
   - Audit all actions

3. **Data Protection**
   - Encrypt sensitive data at rest
   - Use HTTPS for all communications
   - Regular backups
   - GDPR compliance for EU data

## Performance Optimization

1. **Excel Processing**
   - Stream large files instead of loading to memory
   - Process sheets in parallel
   - Cache parsed data

2. **Document Generation**
   - Generate documents asynchronously
   - Queue system for large batches
   - Template caching

3. **Frontend**
   - Virtual scrolling for large tables
   - Lazy loading for components
   - Optimistic updates

## Deployment Checklist

### Pre-deployment
- [ ] All tests passing
- [ ] Security scan completed
- [ ] Performance benchmarks met
- [ ] Documentation updated

### Deployment
- [ ] Database migrations run
- [ ] Environment variables configured
- [ ] SSL certificates installed
- [ ] Monitoring configured

### Post-deployment
- [ ] Health checks passing
- [ ] Logs streaming correctly
- [ ] Metrics being collected
- [ ] Backup system verified

## Questions to Clarify

1. **Multiple Validators per Cell**: How to handle cells with "Amulya, Jayant"?
   - Duplicate row for each validator?
   - Keep as single entry?

2. **Date Formats**: Preferred format for validation dates?
   - DD-MMM-YYYY (09-SEP-2025)
   - YYYY-MM-DD (2025-09-09)

3. **Status Filtering**: Include all rows or only completed validations?
   - All rows (including pending)
   - Only Pass/Fail status

4. **File Naming Convention**: Confirm naming pattern
   - `{protocol}_{project}_{task}_{validator}.docx`
   - Custom pattern?

5. **Deviation Tracking**: How to extract deviation IDs?
   - From specific column
   - Parse from comments (regex pattern)

6. **Access Control**: Single organization or multi-tenant?
   - All users see all data
   - Org-based isolation

## Next Steps

1. **Immediate Actions**
   - Set up development environment
   - Create project scaffold
   - Begin Excel processing module

2. **Week 1 Deliverables**
   - Working Excel upload and parsing
   - Basic column mapping interface
   - Initial DOCX template

3. **Week 2 Deliverables**  
   - Complete document generation
   - Frontend wizard flow
   - Preview functionality

4. **Week 3 Deliverables**
   - Admin panel
   - Production Docker setup
   - Complete testing suite

## Success Metrics

- **Accuracy**: 100% correct mapping for standard columns
- **Performance**: <5 seconds for 1000-row Excel processing
- **Reliability**: 99.9% uptime
- **User Satisfaction**: <3 clicks to generate forms
- **Compliance**: All forms DocuSign-ready

## Support & Maintenance

- **Monitoring**: Prometheus + Grafana dashboards
- **Logging**: Structured JSON logs with correlation IDs
- **Backups**: Daily automated backups with 30-day retention
- **Updates**: Monthly security patches, quarterly feature releases

## Contact & Resources

- **Documentation**: `/docs` folder with API specs
- **Support**: Internal ticketing system
- **Repository**: Private GitHub/GitLab repo
- **CI/CD**: GitHub Actions / GitLab CI pipeline
