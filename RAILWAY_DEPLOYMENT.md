# Railway Deployment Guide

This guide explains how to deploy the Industry Classification Processor to Railway through GitHub, allowing you to run multiple CSV files simultaneously by deploying multiple instances.

## Prerequisites

1. **GitHub Account** - You already have this ✅
2. **Railway Account** - Sign up at [railway.app](https://railway.app) (free tier available)
3. **CSV Files** - Your CSV files need to be accessible to the Railway instance

## Step-by-Step Deployment Instructions

### 1. Prepare Your Repository

1. **Push your code to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit - Railway deployment ready"
   git branch -M main
   git remote add origin <your-github-repo-url>
   git push -u origin main
   ```

### 2. Connect Railway to GitHub

1. **Go to Railway Dashboard:**
   - Visit [railway.app](https://railway.app)
   - Sign in with your GitHub account (recommended for easy integration)

2. **Create a New Project:**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Authorize Railway to access your GitHub repositories
   - Select your repository (`lead_testing`)

3. **Railway will automatically detect:**
   - Python project (from `requirements.txt`)
   - Web service (from `Procfile`)
   - It will start building automatically

### 3. Configure Environment Variables

For **each deployment instance**, you need to set these environment variables:

1. **Go to your Railway service → Variables tab**

2. **Add these required variables:**

   ```
   OPENROUTER_API_KEY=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
   INPUT_CSV=your_file_name.csv
   OUTPUT_CSV=your_file_name_with_industries.csv
   ```

3. **Optional variables (with defaults):**
   ```
   MODEL=openai/gpt-4o-mini
   REQUEST_DELAY_SECONDS=0.5
   SAVE_EVERY_N_ROWS=25
   RESUME_MODE=True
   TEST_MODE=False
   TEST_ROWS=10
   ERROR_LOG=processing_errors.log
   ```

### 4. Upload CSV Files to Railway

**Option A: Using Railway's Volume/Storage (Recommended for large files)**

1. In Railway dashboard, go to your service
2. Click "Settings" → "Volumes"
3. Create a new volume (e.g., `/data`)
4. Upload your CSV files to this volume
5. Update `INPUT_CSV` to point to `/data/your_file.csv`

**Option B: Using GitHub (For smaller files)**

1. Add your CSV files to the repository
2. Set `INPUT_CSV` to the relative path (e.g., `data/file1.csv`)

**Option C: Using External Storage (S3, etc.)**

1. Upload CSV files to cloud storage
2. Modify the script to download files first (requires additional code)

### 5. Deploy Multiple Instances (For Running Multiple CSV Files)

To run multiple CSV files simultaneously:

1. **Create a new service for each CSV file:**
   - In Railway project, click "New Service"
   - Select "GitHub Repo" → Choose the same repository
   - Railway will create a new service instance

2. **Configure each service with different CSV:**
   - Service 1: `INPUT_CSV=file1.csv`, `OUTPUT_CSV=file1_with_industries.csv`
   - Service 2: `INPUT_CSV=file2.csv`, `OUTPUT_CSV=file2_with_industries.csv`
   - Service 3: `INPUT_CSV=file3.csv`, `OUTPUT_CSV=file3_with_industries.csv`
   - etc.

3. **Each service will:**
   - Run independently
   - Process its own CSV file
   - Generate its own output file
   - Have its own logs and status

### 6. Monitor Processing

1. **View Logs:**
   - Click on your service in Railway dashboard
   - Go to "Deployments" → Click on the latest deployment
   - View "Logs" tab to see real-time processing

2. **Check Status:**
   - Visit your service URL: `https://your-service-name.up.railway.app`
   - Or use: `https://your-service-name.up.railway.app/status`
   - This shows processing progress and statistics

3. **Download Results:**
   - Once processing completes, download the output CSV from Railway volumes
   - Or access via Railway's file browser if using volumes

## Important Notes

### File Paths
- **Local paths:** Use relative paths like `data/file.csv`
- **Volume paths:** Use absolute paths like `/data/file.csv`
- **Output files:** Will be saved in the same directory as input (or specified path)

### Processing Behavior
- **Auto-start:** The app automatically starts processing when deployed
- **Resume mode:** Enabled by default - will resume from existing output file
- **Checkpoints:** Saves progress every 25 rows (configurable)
- **Long-running:** Railway supports long-running processes, but monitor usage

### Cost Considerations
- **Railway:** Free tier includes $5/month credit
- **OpenRouter API:** Pay per API call (see your API usage)
- **Multiple instances:** Each instance uses separate resources

### Best Practices

1. **Test First:**
   - Deploy one instance with `TEST_MODE=True` and `TEST_ROWS=10`
   - Verify it works before processing full files

2. **Monitor Resources:**
   - Check Railway dashboard for CPU/Memory usage
   - Large CSV files may need more resources

3. **Error Handling:**
   - Check logs regularly for errors
   - Errors are logged to `processing_errors.log`

4. **Backup:**
   - Download output files regularly
   - Railway volumes persist, but backups are recommended

## Troubleshooting

### Service Won't Start
- Check that `Procfile` exists and is correct
- Verify `requirements.txt` has all dependencies
- Check Railway logs for build errors

### CSV File Not Found
- Verify `INPUT_CSV` path is correct
- Check if file exists in Railway filesystem
- Use absolute paths for volumes: `/data/file.csv`

### Processing Stops
- Check Railway logs for errors
- Verify API key is valid
- Check if Railway service ran out of resources

### Multiple Instances Interfering
- Each service is isolated - no interference
- Use different `OUTPUT_CSV` names for each instance
- Each has its own environment variables

## Example: Deploying 3 CSV Files Simultaneously

1. **Create 3 services in Railway:**
   ```
   Service 1: csv-processor-1
   Service 2: csv-processor-2
   Service 3: csv-processor-3
   ```

2. **Configure Service 1:**
   ```
   INPUT_CSV=/data/leads_part_001.csv
   OUTPUT_CSV=/data/leads_part_001_with_industries.csv
   ```

3. **Configure Service 2:**
   ```
   INPUT_CSV=/data/leads_part_002.csv
   OUTPUT_CSV=/data/leads_part_002_with_industries.csv
   ```

4. **Configure Service 3:**
   ```
   INPUT_CSV=/data/leads_part_003.csv
   OUTPUT_CSV=/data/leads_part_003_with_industries.csv
   ```

5. **All 3 will process simultaneously!**

## Support

- **Railway Docs:** [docs.railway.app](https://docs.railway.app)
- **Railway Discord:** [discord.gg/railway](https://discord.gg/railway)
- **Check logs:** Always check Railway logs first for debugging
