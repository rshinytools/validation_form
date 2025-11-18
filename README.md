# CSR Validation Form Generator

A web application for generating pharmaceutical CSR (Clinical Study Report) validation forms from Excel tracking files. The system automatically detects column mappings using fuzzy matching and generates professional DOCX validation forms grouped by validator.

## 🚀 One-Step Setup (Recommended)

### Prerequisites
- **Docker Desktop** installed ([Download here](https://www.docker.com/products/docker-desktop))
- That's it! No other dependencies needed.

### Quick Start

#### For Development (with hot-reload)

**Windows:**
```bash
# Just double-click the file or run:
start-dev.bat
```

**Mac/Linux:**
```bash
./start-dev.sh
```

#### For Production

**Windows:**
```bash
# Just double-click the file or run:
start-prod.bat
```

**Mac/Linux:**
```bash
./start-prod.sh
```

### Stop Services

**Windows:**
```bash
stop.bat
```

**Mac/Linux:**
```bash
./stop.sh
```

### Access the Application

After starting (wait 30-60 seconds for services to be ready):

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

That's it! You're ready to use the application.

---

## Features

- **Multi-sheet Excel Support**: Process SDTM, ADaM, and TFLs sheets in a single upload
- **Intelligent Column Mapping**: Fuzzy matching with confidence scores handles varying column names
- **Smart Filtering**: Only "Pass" status items included in validation forms
- **Automatic Grouping**: One form per validator per task to minimize signature requirements
- **Professional Output**: DocuSign-ready DOCX forms with pharmaceutical formatting
- **Status Summary**: Clear breakdown of Pass/Fail/Pending items

## Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **Pandas** - Excel processing and data manipulation
- **RapidFuzz** - Fuzzy string matching for column detection
- **python-docx** - DOCX document generation

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first CSS framework
- **shadcn/ui** - Beautiful UI components

### Infrastructure
- **Docker & Docker Compose** - Containerization
- **PostgreSQL** - Database

## Project Structure

```
Validation_Form/
├── backend/                    # FastAPI backend
│   ├── main.py                # Main API application
│   ├── mapping_engine.py      # Fuzzy matching logic
│   ├── form_generator.py      # DOCX generation
│   ├── Dockerfile.dev         # Development Docker config
│   └── Dockerfile.prod        # Production Docker config
├── frontend/                   # Next.js frontend
│   ├── app/                   # Next.js app directory
│   │   ├── page.tsx          # Main upload wizard
│   │   ├── layout.tsx        # App layout
│   │   └── globals.css       # Global styles
│   ├── Dockerfile.dev         # Development Docker config
│   └── Dockerfile.prod        # Production Docker config
├── uploads/                    # Temporary Excel uploads
├── exports/                    # Generated DOCX files
├── templates/                  # DOCX templates
├── docker-compose.dev.yml     # Development Docker config
├── docker-compose.prod.yml    # Production Docker config
├── start-dev.bat/sh           # One-click development start
├── start-prod.bat/sh          # One-click production start
├── stop.bat/sh                # Stop all services
└── README.md                  # This file
```

## Usage Guide

### Step 1: Upload Excel File
- Upload an Excel file containing SDTM, ADaM, or TFLs tracking sheets
- Supported formats: `.xlsx`, `.xls`

### Step 2: Select Sheets
- Choose which sheets to process (SDTM, ADaM, TFLs)
- View row counts for each sheet

### Step 3: Configure Paths
- Enter Protocol Number (e.g., AK112-301)
- Enter Project Name (e.g., CSR)
- Provide folder paths:
  - Final Output Path
  - Final Program Path
  - Validation Output Path
  - Validation Program Path

### Step 4: Verify Column Mappings
- Review automatic column mappings
- Check confidence scores
- Adjust mappings if needed

### Step 5: Generate & Download
- Click "Generate Forms"
- Review summary (Pass/Fail/Pending counts)
- Download individual DOCX files

## Excel File Format

### Expected Columns (variations supported)

#### Program Files
- `Programs` / `Program Name` / `Program`
- `Validation Programs` / `Validation Program Name`

#### Output Files
- `Output` / `Output Name`
- `Validation Output` / `Validation Output Name`

#### Validation Details
- `Validation programmer` / `Validator` / `QC Programmer`
- `Validation Status` / `QC Status` / `Status`
- `Validation complete date` / `QC complete date`
- `Validation comments` / `QC comments` / `Comments`

### Status Values
- **Pass**: PASS, Pass, pass, PASSED
- **Fail**: FAIL, Fail, fail, FAILED
- **Pending**: PENDING, Pending, pending, or empty

## Generated DOCX Format

Each validation form includes:
- Protocol Number and Project Name
- Task Type (SDTM/ADaM/TFLs)
- Final and Validation folder paths
- Risk Level (default: High)
- Validation Method (default: Double programming)
- Table with all validation items for that validator
- Signature blocks for:
  - Lead Study Statistical Programmer
  - Statistician/Project Analyst
  - Program Validator

## Development vs Production

### Development Mode (`start-dev.bat/sh`)
- Hot-reload enabled (code changes auto-refresh)
- Verbose logging
- Development-friendly error messages
- Database: postgres_data_dev volume
- Best for: Active development and testing

### Production Mode (`start-prod.bat/sh`)
- Optimized builds
- Auto-restart on failure
- Production-grade web servers (Gunicorn, standalone Next.js)
- Runs in background (detached mode)
- Database: postgres_data_prod volume
- Best for: Production deployment and stable usage

## Advanced: Manual Docker Commands

If you prefer manual control:

### Development
```bash
docker-compose -f docker-compose.dev.yml up --build
```

### Production
```bash
docker-compose -f docker-compose.prod.yml up --build -d
```

### View Logs
```bash
# Development
docker-compose -f docker-compose.dev.yml logs -f

# Production
docker-compose -f docker-compose.prod.yml logs -f
```

### Stop and Remove
```bash
# Development
docker-compose -f docker-compose.dev.yml down

# Production
docker-compose -f docker-compose.prod.yml down

# Remove volumes (delete database)
docker-compose -f docker-compose.dev.yml down -v
```

## Troubleshooting

### Services not starting

**Check Docker is running:**
```bash
docker --version
docker-compose --version
```

**View logs:**
```bash
# Development
docker-compose -f docker-compose.dev.yml logs

# Production
docker-compose -f docker-compose.prod.yml logs
```

### Port already in use

If ports 3000, 8000, or 5432 are already in use:

**Windows:**
```bash
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

**Mac/Linux:**
```bash
lsof -ti:3000 | xargs kill -9
```

### Reset everything

To completely reset (delete all data):
```bash
# Stop all services
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.prod.yml down -v

# Remove Docker images
docker system prune -a
```

## API Endpoints

### Upload Excel
```
POST /api/upload
Content-Type: multipart/form-data
Body: file (Excel file)
```

### Fuzzy Match Columns
```
POST /api/fuzzy-match/{upload_id}
Content-Type: application/json
Body: ["sheet1", "sheet2", ...]
```

### Generate Forms
```
POST /api/generate
Content-Type: application/json
Body: {
  upload_id, selected_sheets, mappings, config
}
```

### Download Form
```
GET /api/download/{form_id}
```

### Statistics
```
GET /api/statistics
```

## Key Features Explained

### Fuzzy Matching
The system uses RapidFuzz to match column names with 60% similarity threshold. Confidence scores help identify uncertain mappings.

### Status Filtering
- Only items with "Pass" status are included in generated forms
- Fail and Pending counts are shown for information
- Status values are normalized (case-insensitive)

### Grouping Strategy
Forms are grouped by:
1. Validator name
2. Sheet/Task type

This ensures each validator signs once per task.

### Date Formatting
Dates are formatted as `DD-MMM-YYYY` (e.g., 09-SEP-2025) per pharmaceutical standards.

### Deviation Extraction
The system automatically extracts deviation IDs from comments using patterns like:
- DEV-001
- DEVIATION-001
- #001

## Success Criteria

- ✅ Fuzzy matching accuracy > 90%
- ✅ Only "Pass" status items in forms
- ✅ Clear summary of Failed/Pending counts
- ✅ One signature per validator per sheet
- ✅ Processing time < 30 seconds for 1000 rows
- ✅ DocuSign-ready DOCX output

## Testing

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for comprehensive testing instructions and sample data.

## Database

PostgreSQL database is automatically initialized with the schema from `docs/database_schema.sql`.

To access the database:
```bash
docker exec -it validation_form-db-1 psql -U csr_user -d csr_validator
```

## Contributing

This is a private pharmaceutical validation tool. For questions or issues, contact the development team.

## License

Proprietary - AetherClinical

## Version

1.0.0 - Initial Release

---

**Need Help?**
1. Check logs: `docker-compose -f docker-compose.dev.yml logs -f`
2. Review API docs: http://localhost:8000/docs (when running)
3. See TESTING_GUIDE.md
4. Contact development team
