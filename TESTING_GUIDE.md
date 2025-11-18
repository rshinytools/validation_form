# Testing Guide - CSR Validation Form Generator

## Quick Start Testing

### Option 1: Test with Docker (Fastest)

```bash
# Navigate to project directory
cd C:\Users\amuly\OneDrive\AetherClinical\Validation_Form

# Start all services
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Test Locally

#### Start Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
python main.py
```
Backend runs on http://localhost:8000

#### Start Frontend (New Terminal)
```bash
cd frontend
npm install
npm run dev
```
Frontend runs on http://localhost:3000

## Creating Test Excel Files

### Sample Excel Structure

Create a test Excel file with these sheets:

#### Sheet 1: SDTM
| Programs | Output | Validation Programs | Validation Output | Validation programmer | Validation Status | Validation complete date | Validation comments |
|----------|--------|---------------------|-------------------|----------------------|-------------------|------------------------|---------------------|
| dm.sas | dm.sas7bdat | v_dm.sas | v_dm.sas7bdat | Amulya | Pass | 2024-01-15 | |
| ae.sas | ae.sas7bdat | v_ae.sas | v_ae.sas7bdat | Jayant | Pass | 2024-01-16 | |
| vs.sas | vs.sas7bdat | v_vs.sas | v_vs.sas7bdat | Amulya | Pass | 2024-01-17 | |

#### Sheet 2: ADaM
| Programs | Output | Validation Programs | Validation Output | Validation programmer | Validation Status | Validation complete date | Validation comments |
|----------|--------|---------------------|-------------------|----------------------|-------------------|------------------------|---------------------|
| adsl.sas | adsl.sas7bdat | v_adsl.sas | v_adsl.sas7bdat | Amulya | Pass | 2024-02-01 | |
| adae.sas | adae.sas7bdat | v_adae.sas | v_adae.sas7bdat | Jayant | Fail | 2024-02-02 | Issue with merge |
| adeff.sas | adeff.sas7bdat | v_adeff.sas | v_adeff.sas7bdat | Amulya | Pass | 2024-02-03 | |

#### Sheet 3: TFLs
| Programs | Output | Validation Programs | Validation Output | Validation programmer | Validation Status | Validation complete date | Validation comments |
|----------|--------|---------------------|-------------------|----------------------|-------------------|------------------------|---------------------|
| t-14-1-1.sas | t-14-1-1.rtf | v_t-14-1-1.sas | v_t-14-1-1.rtf | Amulya | Pass | 2024-03-01 | |
| t-14-1-2.sas | t-14-1-2.rtf | v_t-14-1-2.sas | v_t-14-1-2.rtf | Jayant | Pass | 2024-03-02 | |
| t-14-2-1.sas | t-14-2-1.rtf | v_t-14-2-1.sas | v_t-14-2-1.rtf | Amulya | Pending | | |

Save this as `test_tracking.xlsx`

## Testing Workflow

### Step 1: Upload Excel
1. Go to http://localhost:3000
2. Click file upload input
3. Select your `test_tracking.xlsx`
4. Wait for upload to complete

### Step 2: Select Sheets
1. You'll see all sheets from your Excel file
2. Check all sheets (SDTM, ADaM, TFLs)
3. Click "Continue"

### Step 3: Configure Paths
Enter the following test data:
- **Protocol No**: `AK112-301`
- **Project Name**: `CSR`
- **Final Output Path**: `F:\AK112_SMT112\AK112-301\FINAL_CSR\Output`
- **Final Program Path**: `F:\AK112_SMT112\AK112-301\FINAL_CSR\Programs`
- **Validation Output Path**: `F:\AK112_SMT112\AK112-301\FINAL_CSR\Validation\V_data`
- **Validation Program Path**: `F:\AK112_SMT112\AK112-301\FINAL_CSR\Validation\v_Programs`

Click "Continue"

### Step 4: Verify Mappings
1. Review column mappings for each sheet
2. Check confidence scores (should be high for standard columns)
3. Verify mappings are correct
4. Click "Confirm Mappings"

### Step 5: Generate Forms
1. Click "Generate Forms"
2. Wait for processing (should be quick for test data)
3. Review summary:
   - Pass count (items included in forms)
   - Fail count (excluded)
   - Pending count (excluded)
4. Download individual DOCX files

## Expected Results

### Forms Generated
Based on sample data above:
- **SDTM_Amulya.docx** - 2 items (dm.sas, vs.sas)
- **SDTM_Jayant.docx** - 1 item (ae.sas)
- **ADaM_Amulya.docx** - 2 items (adsl.sas, adeff.sas)
- **ADaM_Jayant.docx** - 0 items (status is Fail, excluded)
- **TFLs_Amulya.docx** - 1 item (t-14-1-1.sas, Pending excluded)
- **TFLs_Jayant.docx** - 1 item (t-14-1-2.sas)

### Summary Counts
- **Pass**: 6 items (included in forms)
- **Fail**: 1 item (excluded)
- **Pending**: 1 item (excluded)

## Verification Checklist

- [ ] Backend starts without errors
- [ ] Frontend loads successfully
- [ ] File upload works
- [ ] Sheet selection displays all sheets
- [ ] Column mappings show high confidence (>70%)
- [ ] Only "Pass" items appear in generated forms
- [ ] Forms grouped by validator
- [ ] DOCX files download successfully
- [ ] DOCX files open in Word
- [ ] Forms contain correct data
- [ ] Summary counts are accurate

## Testing API Directly

### Using Browser (FastAPI Docs)
Visit http://localhost:8000/docs for interactive API documentation

### Using curl

**Upload File**
```bash
curl -X POST "http://localhost:8000/api/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_tracking.xlsx"
```

**Get Statistics**
```bash
curl http://localhost:8000/api/statistics
```

## Common Issues & Solutions

### Backend Issues

**Port 8000 already in use**
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Find and kill the process using port 8000
```

**Module not found errors**
```bash
cd backend
pip install -r requirements.txt
```

**python-docx errors**
```bash
pip install --upgrade python-docx
```

### Frontend Issues

**Port 3000 already in use**
```bash
# Kill process on port 3000
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

**Module not found**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

**Can't connect to backend**
- Check backend is running on port 8000
- Check `NEXT_PUBLIC_API_URL` in `.env` or frontend code

### Docker Issues

**Container won't start**
```bash
docker-compose down
docker-compose up --build
```

**Can't access services**
```bash
# Check containers are running
docker-compose ps

# Check logs
docker-compose logs backend
docker-compose logs frontend
```

## Performance Testing

### Test with Large Files
1. Create Excel with 100+ rows
2. Upload and measure processing time
3. Should complete in < 30 seconds for 1000 rows

### Test Fuzzy Matching
1. Rename columns (e.g., "Programs" → "Program Name")
2. Upload and verify mapping still works
3. Check confidence scores

### Test Edge Cases
1. Empty sheets
2. Missing columns
3. Mixed case status values (PASS, Pass, pass)
4. Invalid dates
5. Special characters in file names

## Next Steps After Testing

1. **If testing succeeds**:
   - Application is ready for use
   - Can deploy to production
   - Create user documentation

2. **If issues found**:
   - Check error logs
   - Review API responses
   - Verify data format
   - Contact development team

## Support

For issues or questions:
1. Check logs: `backend\*.log` or `docker-compose logs`
2. Review API docs: http://localhost:8000/docs
3. Check this guide and README.md
4. Contact development team

---

**Happy Testing!**
