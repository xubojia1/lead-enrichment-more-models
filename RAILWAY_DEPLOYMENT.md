# Railway Deployment Guide

## Quick Start

Railway makes deployment super easy! Here's how to deploy your industry classification script.

## Step 1: Install Railway CLI

```bash
# macOS
brew install railway

# Or download from https://railway.app/cli
```

## Step 2: Login to Railway

```bash
railway login
```

## Step 3: Initialize Project

```bash
cd /Users/rasimaliyev/Downloads/lead_testing
railway init
```

Select "Empty Project" when prompted.

## Step 4: Set Environment Variables

Set your OpenRouter API key as an environment variable (more secure):

```bash
railway variables set OPENROUTER_API_KEY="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"
```

Optional variables:
```bash
railway variables set MODEL="openai/gpt-4o-mini"
railway variables set INPUT_CSV="leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv"
railway variables set OUTPUT_CSV="leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv"
```

## Step 5: Upload CSV Files

Railway needs access to your CSV files. You have two options:

### Option A: Upload via Railway Dashboard (Recommended)
1. Go to your Railway project dashboard
2. Click on "Variables" tab
3. Upload your CSV files as "Volumes" or use Railway's file storage

### Option B: Use Railway Volumes
```bash
# Create a volume for your data
railway volume create data

# The CSV files will be accessible in the volume
```

### Option C: Use GitHub and include CSVs in repo
If your CSV files are small enough, you can commit them to git and Railway will deploy them.

## Step 6: Deploy

```bash
railway up
```

This will:
- Build your project
- Install dependencies from `requirements.txt`
- Start the script using the `Procfile`

## Step 7: Monitor Progress

### View Logs
```bash
railway logs
```

### Or in Railway Dashboard
- Go to your project
- Click on the service
- View "Logs" tab for real-time output

### Check Progress Remotely
The script creates `processing_errors.log` and outputs to console. You can check:
```bash
railway logs --tail
```

## Important Notes for Railway

### 1. File Persistence
Railway's filesystem is **ephemeral** - files are lost when the service restarts. However:
- ✅ The script saves checkpoints every 25 rows
- ✅ You can download the output file from Railway dashboard
- ✅ Consider using Railway Volumes for persistent storage

### 2. Long-Running Processes
Railway supports long-running processes, but:
- The service will restart if it crashes
- Use `RESUME_MODE = True` (already enabled) to continue from checkpoints
- Monitor logs to ensure it's running

### 3. Cost
- Railway offers a free tier with $5 credit
- After that: ~$0.000463/GB-hour for compute
- Estimated cost: ~$0.50-1.00 for 5 hours of processing
- **Total with API costs: ~$2.25-2.75**

### 4. Download Results
Once processing completes:
```bash
# Download the output file
railway run cat "leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv" > output.csv

# Or use Railway dashboard to download files
```

## Alternative: Use Railway with GitHub

1. Push your code to GitHub
2. Connect Railway to your GitHub repo
3. Railway will auto-deploy on every push
4. Set environment variables in Railway dashboard

## Troubleshooting

### Script stops unexpectedly
- Check logs: `railway logs`
- Check error log: The script creates `processing_errors.log`
- Railway may restart the service - the script will resume automatically

### Out of memory
- Upgrade Railway service plan
- Or process in smaller batches (use `TEST_MODE`)

### Files not found
- Make sure CSV files are uploaded/accessible
- Check file paths match environment variables
- Use absolute paths if needed

## Resume Capability

The script automatically resumes from the last checkpoint:
- Checks for existing output file
- Finds last processed row
- Continues from there
- No data loss!

## Monitoring Commands

```bash
# View live logs
railway logs --tail

# Check service status
railway status

# View environment variables
railway variables

# Connect to service shell (if needed)
railway shell
```

## Estimated Timeline

- Processing time: ~5 hours for 10,606 rows
- Railway will keep the service running
- You can disconnect - it runs in the cloud!
