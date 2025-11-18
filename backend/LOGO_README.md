# Company Logo Instructions

## Adding Your Company Logo to Validation Forms

To add your company logo to the generated DOCX validation forms:

1. **Prepare your logo image:**
   - Format: PNG (recommended) or JPG
   - Recommended size: 200-300 pixels wide
   - Recommended aspect ratio: 3:1 or 4:1 (landscape)
   - Keep file size under 500KB for best performance

2. **Place the logo file:**
   - Copy your logo image to this folder: `backend/`
   - Rename it to: `logo.png`
   - Full path should be: `backend/logo.png`

3. **Example:**
   ```
   Validation_Form/
   ├── backend/
   │   ├── logo.png          ← Place your logo here
   │   ├── main.py
   │   ├── mapping_engine.py
   │   └── form_generator.py
   ```

4. **Rebuild Docker containers:**
   - Stop current containers: `.\cleanup.bat`
   - Start fresh: `.\start-dev.bat`

## What Happens:

- ✅ **If logo.png exists**: Your company logo will appear in the document header
- ⚠️ **If logo.png is missing**: The text "AetherClinical" will appear instead as a fallback

## Logo Placement:

The logo appears in the **header** of every DOCX validation form:
- **Left side**: Company logo
- **Right side**: "CSR VALIDATION FORM" title

The **footer** includes the generation timestamp and company name.

## Testing:

After adding your logo:
1. Upload an Excel file
2. Generate validation forms
3. Download and open a DOCX file
4. Check the header for your logo

---

**Note**: If you update the logo file, you must rebuild the Docker containers for the change to take effect.
