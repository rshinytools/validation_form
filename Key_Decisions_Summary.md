# CSR Validation Form Generator - Key Decisions Summary

## Simplified Requirements Based on Your Clarifications

### ✅ What Makes This Project Simpler

1. **No Multiple Validators per Program**
   - One validator per program/dataset only
   - Eliminates complex splitting logic
   - Cleaner grouping implementation

2. **Clear Status Filtering**
   - Generate forms ONLY for "Pass" status
   - Show Failed/Pending counts for information only
   - No ambiguity about what to include

3. **Fixed Document Structure**
   - Same template for all sheet types (SDTM, ADaM, TFLs)
   - Fixed signature roles (no customization needed)
   - Standard risk level (High) and validation method (Double programming)

4. **Simple Access Model**
   - Open frontend - anyone can upload
   - No complex authentication required
   - Just track statistics for records

5. **Low Volume**
   - 3-4 concurrent users
   - 100-1000 rows typical
   - Once or twice per week usage
   - No need for complex scaling

### 📋 Workflow Summary

```mermaid
graph TD
    A[Upload Excel] --> B[Select Sheets to Process]
    B --> C[Enter 4 Path Configurations]
    C --> D[System Fuzzy Matches Columns]
    D --> E[User Verifies ALL Mappings]
    E --> F[Filter to Pass Status Only]
    F --> G[Group by Validator per Sheet]
    G --> H[Generate DOCX Forms]
    H --> I[Download Individual Files]
    I --> J[Show Failed/Pending Summary]
```

### 🔑 Key Business Rules

| Rule | Decision |
|------|----------|
| **Column Mapping** | Fuzzy match + mandatory user verification |
| **Status Filter** | Only "Pass" items in forms |
| **Grouping** | One form per validator per sheet |
| **Task Name** | Sheet name (SDTM, ADaM, or TFLs) |
| **Date Format** | DD-MMM-YYYY (e.g., 09-SEP-2025) |
| **File Naming** | `{Protocol}_{Project}_{Task}_{Validator}.docx` |
| **Risk Level** | Default "High" unless mapped from Excel |
| **Validation Method** | Default "Double programming" |
| **Deviation ID** | Extract from comments field (optional) |
| **Path Entry** | Manual entry during upload (no validation) |

### 🎯 MVP Features (Week 1-2)

**Core Features:**
- ✅ Excel upload with multi-sheet support
- ✅ Sheet selection interface
- ✅ Manual path configuration (4 paths)
- ✅ Fuzzy matching with confidence scores
- ✅ Mandatory mapping verification by user
- ✅ Filter to Pass status only
- ✅ Group by validator per sheet
- ✅ Generate DOCX with proper template
- ✅ Show Failed/Pending counts
- ✅ Individual file downloads

**Not Needed for MVP:**
- ❌ Complex authentication
- ❌ Multi-tenant isolation
- ❌ Path validation
- ❌ ZIP bundling (nice to have)
- ❌ Advanced admin panel
- ❌ Real-time collaboration

### 📊 Statistics to Track

Simple statistics only:
- Number of uploads per day
- Forms generated per day
- Unique validators processed
- Pass/Fail/Pending distribution
- Average processing time

### 🏗️ Technical Simplifications

1. **Frontend**: Simple wizard flow, no complex state management
2. **Backend**: FastAPI with in-memory processing for MVP
3. **Database**: PostgreSQL for records, but not critical for MVP
4. **Deployment**: Simple Docker Compose, no Kubernetes needed
5. **Storage**: Local filesystem for files (S3 optional later)

### ⚡ Performance Requirements

Given the low volume:
- **Processing**: < 30 seconds for 1000 rows
- **Concurrent Users**: Support 3-4 users
- **Storage**: ~50GB should last years
- **Backup**: Daily database backup sufficient

### 🚀 Implementation Priority

**Week 1: Core Functionality**
```
Day 1-2: Project setup + Excel parsing
Day 3: Fuzzy matching engine
Day 4: Mapping verification UI
Day 5: Status filtering + grouping
```

**Week 2: Form Generation**
```
Day 1-2: DOCX template creation
Day 3: Form generation logic
Day 4: Summary statistics
Day 5: Testing + refinement
```

**Week 3: Polish (If Time)**
```
- Database persistence
- Mapping templates
- Statistics dashboard
- Docker deployment
```

### 💡 Key Insights from Clarifications

1. **Simpler than expected**: No multiple validators, fixed template, low volume
2. **Focus on accuracy**: Fuzzy matching + mandatory verification is key
3. **Clear filtering**: Pass-only generation removes ambiguity
4. **User-friendly**: Show Failed/Pending counts for transparency
5. **Standard format**: DD-MMM-YYYY dates, fixed risk level

### ✨ What Makes This Project Successful

1. **Saves Time**: Eliminates manual form creation
2. **Reduces Errors**: Consistent formatting and grouping
3. **Clear Workflow**: User knows exactly what to verify
4. **Transparent**: Shows what's included/excluded
5. **DocuSign Ready**: Optimized for single signature per validator

### 🎯 Success Criteria

- ✅ Fuzzy matching works with >90% accuracy
- ✅ User must verify all mappings (no assumptions)
- ✅ Only Pass items appear in forms
- ✅ Clear summary of Failed/Pending items
- ✅ One signature per validator per sheet
- ✅ Files ready for DocuSign upload

### 📝 Final Notes

This project is actually quite straightforward given your clarifications:
- No complex business logic
- Clear filtering rules
- Simple grouping strategy
- Fixed document format
- Low volume requirements

The key to success is:
1. **Accurate fuzzy matching** with user verification
2. **Clear status filtering** (Pass only)
3. **Proper grouping** (by validator per sheet)
4. **Professional output** (DocuSign-ready DOCX)

With these clarifications, this can be built as a focused, efficient tool that solves a specific problem well.
