# Quick Start - CSR Validation Form Generator

## 🚀 Get Started in 3 Steps

### Step 1: Install Docker Desktop
Download and install Docker Desktop (if not already installed):
- **Windows/Mac**: https://www.docker.com/products/docker-desktop
- **Linux**: https://docs.docker.com/engine/install/

### Step 2: Start the Application

**Windows Users:**
1. Navigate to the project folder
2. Double-click `start-dev.bat`
3. Wait 30-60 seconds

**Mac/Linux Users:**
1. Open Terminal
2. Navigate to the project folder:
   ```bash
   cd /path/to/Validation_Form
   ```
3. Run:
   ```bash
   ./start-dev.sh
   ```
4. Wait 30-60 seconds

### Step 3: Open Your Browser

Go to: **http://localhost:3000**

That's it! 🎉

---

## What You'll See

The application will guide you through 5 simple steps:

1. **Upload Excel** - Upload your tracking file (.xlsx or .xls)
2. **Select Sheets** - Choose which sheets to process (SDTM, ADaM, TFLs)
3. **Configure Paths** - Enter protocol, project, and folder paths
4. **Verify Mappings** - Review and confirm column mappings
5. **Generate & Download** - Generate and download your DOCX validation forms

---

## Need Help?

- **View API Documentation**: http://localhost:8000/docs
- **Check Logs**: Look at the terminal/command prompt window
- **Stop Services**: Run `stop.bat` (Windows) or `./stop.sh` (Mac/Linux)

For detailed instructions, see [README.md](README.md) or [TESTING_GUIDE.md](TESTING_GUIDE.md).

---

## Production Mode

For production deployment:
- **Windows**: Run `start-prod.bat`
- **Mac/Linux**: Run `./start-prod.sh`

Production mode includes:
- Optimized builds
- Auto-restart on failure
- Better performance
- Runs in background

---

## Troubleshooting

### Services won't start?
1. Make sure Docker Desktop is running
2. Check if ports 3000, 8000, or 5432 are already in use
3. Try running `stop.bat` or `./stop.sh` first, then start again

### Can't access the app?
Wait a full 60 seconds after starting - services need time to initialize.

### Still having issues?
Check the [README.md](README.md) for detailed troubleshooting steps.
