# Multi-CSV Deployment Guide

This guide shows how to deploy the same codebase multiple times to process different CSV files simultaneously on Railway.

## Setup GitHub Repository

### Step 1: Initialize Git Repository

```bash
cd /Users/rasimaliyev/Downloads/lead_testing

# Initialize git (if not already done)
git init

# Add all files
git add add_industry_columns.py requirements.txt railway.json Procfile .railwayignore .gitignore RAILWAY_DEPLOYMENT.md README.md DEPLOY_STEPS.md MULTI_DEPLOYMENT_GUIDE.md

# Commit
git commit -m "Initial commit - Multi-CSV industry classification script"
```

### Step 2: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `industry-classification` (or your preferred name)
3. Make it **Private** (recommended since it contains API keys in code)
4. Click "Create repository"

### Step 3: Push to GitHub

```bash
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/industry-classification.git

# Push to GitHub
git branch -M main
git push -u origin main
```

## Deploy Multiple Instances on Railway

### For Each CSV File:

#### Instance 1: First CSV File

1. **Go to Railway Dashboard**
   - https://railway.app
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository

2. **Set Environment Variables**
   - Go to "Variables" tab
   - Add:
     ```
     OPENROUTER_API_KEY = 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
     INPUT_CSV = leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv
     OUTPUT_CSV = leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv
     ```

3. **Create Volume and Upload CSV**
   - Click "New" → "Volume"
   - Name: `data-csv1` (or descriptive name)
   - Mount path: `/data`
   - Upload your first CSV file to this volume

4. **Deploy**
   - Railway will auto-deploy
   - Monitor in "Logs" tab

#### Instance 2: Second CSV File

1. **Create New Project**
   - Railway Dashboard → "New Project"
   - Select "Deploy from GitHub repo"
   - Choose the **same repository**

2. **Set Environment Variables** (Different CSV!)
   ```
   OPENROUTER_API_KEY = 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
   INPUT_CSV = your_second_file.csv
   OUTPUT_CSV = your_second_file_with_industries.csv
   ```

3. **Create Volume for Second CSV**
   - Name: `data-csv2`
   - Mount path: `/data`
   - Upload your second CSV file

4. **Deploy**

#### Repeat for Additional CSVs

Each deployment is independent and can run simultaneously!

## Environment Variables Reference

For each deployment, set these variables:

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `OPENROUTER_API_KEY` | ✅ Yes | Your OpenRouter API key | `sk-or-v1-...` |
| `INPUT_CSV` | ✅ Yes | Name of your input CSV file | `my_file.csv` |
| `OUTPUT_CSV` | ⚠️ Optional | Output filename (auto-generated if not set) | `my_file_with_industries.csv` |
| `MODEL` | ⚠️ Optional | AI model to use (default: gpt-4o-mini) | `openai/gpt-4o-mini` |
| `RAILWAY_VOLUME_MOUNT_PATH` | ⚠️ Optional | Volume mount path (default: /data) | `/data` |

## Important Notes

1. **Each Deployment is Independent**
   - Different environment variables
   - Different volumes
   - Different logs
   - Can run simultaneously

2. **Volume Management**
   - Each CSV needs its own volume
   - Name volumes descriptively: `data-csv1`, `data-csv2`, etc.
   - Mount all to `/data` (script handles it)

3. **Cost Management**
   - Each instance runs independently
   - Cost = (Railway compute × instances) + (API calls × instances)
   - Monitor usage in Railway dashboard

4. **Monitoring Multiple Instances**
   - Each project has its own "Logs" tab
   - Name your projects descriptively: "CSV-1", "CSV-2", etc.
   - Check each project's logs separately

5. **Downloading Results**
   - Each deployment produces its own output CSV
   - Download from each project's volume or logs

## Quick Checklist for Each Deployment

- [ ] Create new Railway project from GitHub repo
- [ ] Set `OPENROUTER_API_KEY` environment variable
- [ ] Set `INPUT_CSV` environment variable (your CSV filename)
- [ ] Set `OUTPUT_CSV` environment variable (optional)
- [ ] Create volume with descriptive name
- [ ] Upload CSV file to volume
- [ ] Mount volume to `/data`
- [ ] Deploy and monitor logs

## Example: Deploying 3 CSVs Simultaneously

```bash
# CSV 1: leads_part_001.csv
Railway Project: "Industry-Classification-CSV1"
Volume: data-csv1
INPUT_CSV: leads_part_001.csv
OUTPUT_CSV: leads_part_001_with_industries.csv

# CSV 2: leads_part_002.csv  
Railway Project: "Industry-Classification-CSV2"
Volume: data-csv2
INPUT_CSV: leads_part_002.csv
OUTPUT_CSV: leads_part_002_with_industries.csv

# CSV 3: leads_part_003.csv
Railway Project: "Industry-Classification-CSV3"
Volume: data-csv3
INPUT_CSV: leads_part_003.csv
OUTPUT_CSV: leads_part_003_with_industries.csv
```

All three will run simultaneously! 🚀
