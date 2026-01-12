# Railway Deployment Guide

This guide explains how to deploy the Industry Classification Processor to Railway through GitHub.

## Prerequisites

1. **GitHub Account** ✅
2. **Railway Account** - Sign up at [railway.app](https://railway.app) (free tier available)

## Step-by-Step Deployment Instructions

### 1. Push Code to GitHub

If you haven't already:

```bash
git add .
git commit -m "Add web interface for file upload and configuration"
git push
```

### 2. Connect Railway to GitHub

1. **Go to Railway Dashboard:**
   - Visit [railway.app](https://railway.app)
   - Sign in with your GitHub account

2. **Create a New Project:**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Authorize Railway to access your GitHub repositories
   - Select your repository (`lead-enrichment-py`)

3. **Railway will automatically:**
   - Detect Python project (from `requirements.txt`)
   - Detect web service (from `Procfile`)
   - Start building and deploying automatically

### 3. Access Your Web Interface

1. **Wait for deployment to complete** (usually 1-2 minutes)
2. **Get your Railway URL:**
   - Go to your service → Settings → Domains
   - Or use the default Railway URL shown in the dashboard
3. **Visit the URL** - You'll see the web interface!

### 4. Use the Web Interface

**No environment variables or CLI needed!** Everything is done through the browser:

1. **Upload CSV File:**
   - Click "Choose File" in the Upload section
   - Select your CSV file (must have `company_description` column)
   - Click "Upload File"

2. **Configure Settings:**
   - Enter your OpenRouter API Key
   - Adjust model, delays, and other settings as needed
   - Click "Save Configuration"

3. **Start Processing:**
   - Click "Start Processing"
   - Watch real-time progress in the status card
   - Progress updates automatically every second

4. **Download Results:**
   - When processing completes, click "Download Processed File"
   - Your CSV with industry classifications is ready!

## Deploying Multiple Instances

To process multiple CSV files simultaneously:

1. **Create multiple services** in the same Railway project:
   - Click "New Service" → "GitHub Repo"
   - Select the same repository
   - Each service gets its own URL and web interface

2. **Use each service independently:**
   - Upload different CSV files to each service
   - Configure settings separately
   - Process files in parallel

## Features

✅ **Web-based file upload** - No CLI or volumes needed  
✅ **Configuration via web form** - Set API keys and settings in browser  
✅ **Real-time progress** - See live updates as files process  
✅ **Auto-refresh** - Status updates automatically  
✅ **Download results** - Get processed files directly from browser  

## Troubleshooting

**Service won't start:**
- Check Railway logs for build errors
- Verify `Procfile` exists and is correct
- Check that `requirements.txt` has all dependencies

**File upload fails:**
- Verify file is CSV format
- Check file size (very large files may need more resources)
- Check Railway logs for errors

**Processing stops:**
- Check Railway logs for API errors
- Verify API key is correct
- Check that CSV has `company_description` column

**Need help?**
- Check Railway logs: Service → Deployments → Latest → Logs
- See [FRONTEND_GUIDE.md](./FRONTEND_GUIDE.md) for web interface details

## Cost Considerations

- **Railway:** Free tier includes $5/month credit
- **OpenRouter API:** Pay per API call (see your API usage)
- **Multiple instances:** Each service uses separate resources
