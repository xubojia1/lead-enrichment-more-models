# Frontend Web Interface Guide

## 🎉 New Feature: Web Interface!

You can now upload CSV files and configure settings directly through a web browser - no need for Railway volumes or CLI!

## How to Use

### 1. Access the Web Interface

After deploying to Railway, visit your Railway service URL (e.g., `https://your-app.up.railway.app`)

### 2. Upload CSV File

1. Click "Choose File" in the **Upload CSV File** section
2. Select your CSV file (must have a `company_description` column)
3. Click "Upload File"
4. The file will be stored and ready for processing

### 3. Configure Settings

In the **Configuration** section:

- **OpenRouter API Key** (Required): Enter your API key
- **AI Model**: Choose from available models
  - GPT-4o Mini (default, cost-effective)
  - GPT-4o (higher quality)
  - GPT-3.5 Turbo
  - Claude 3 Haiku
- **Request Delay**: Delay between API calls (default: 0.5 seconds)
- **Save Every N Rows**: How often to save checkpoints (default: 25)
- **Resume Mode**: Continue from existing output if available
- **Test Mode**: Process only first N rows for testing

Click **"Save Configuration"** to save your settings.

### 4. Start Processing

1. Make sure you've uploaded a CSV file
2. Make sure you've configured your API key
3. Click **"Start Processing"**

### 5. Monitor Progress

The **Processing Status** card shows:
- Current status (idle, processing, completed, error)
- Progress percentage (when processing)
- Total rows, processed rows, errors
- Total cost
- Download link (when completed)

The page auto-refreshes every 5 seconds while processing.

### 6. Download Results

When processing completes, click **"Download Processed File"** to get your CSV with industry classifications.

## Features

✅ **File Upload**: Upload CSV files directly through the browser  
✅ **Configuration Management**: Set API keys and settings via web form  
✅ **Real-time Status**: See processing progress in real-time  
✅ **Auto-refresh**: Page updates automatically during processing  
✅ **Download Results**: Download processed files directly  
✅ **Error Handling**: Clear error messages and validation  

## File Storage

- **Uploaded files**: Stored in `uploads/` folder
- **Processed files**: Stored in `processed/` folder
- **Configuration**: Saved in `config.json` (excluded from git)

## Large File Support

The application is optimized to handle large CSV files (300MB+):

- **Maximum file size**: 1GB per file
- **Memory optimization**: Files >500MB are loaded in chunks to manage memory
- **Progress tracking**: Real-time progress updates even for large files
- **Checkpoint saves**: Regular saves prevent data loss on large files

**Note for Railway deployment:**
- Railway free tier has memory limits (512MB-1GB RAM)
- For files >500MB, consider upgrading Railway plan or splitting files
- Processing time increases with file size (approximately 1-2 seconds per row)

## Security Notes

- API keys are stored locally in `config.json` (not committed to git)
- Files are stored on the Railway server
- Consider setting a `SECRET_KEY` environment variable for production

## Troubleshooting

**"Please upload a CSV file first"**
- Make sure you've uploaded a file before clicking "Start Processing"

**"Please configure OpenRouter API key first"**
- Enter your API key in the Configuration section and click "Save Configuration"

**File not downloading**
- Check that processing completed successfully
- Verify the file exists in the `processed/` folder

**Processing stuck**
- Check Railway logs for errors
- Verify your API key is correct
- Check that your CSV has a `company_description` column
