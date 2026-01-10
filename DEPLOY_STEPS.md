# Railway Deployment Steps

## Option 1: Deploy via Railway Dashboard (Easiest)

### Step 1: Create GitHub Repository (if needed)

```bash
cd /Users/rasimaliyev/Downloads/lead_testing

# Initialize git (if not already)
git init

# Create .gitignore
cat > .gitignore << EOF
*.csv
*.log
__pycache__/
*.pyc
.env
.DS_Store
processing_errors.log
processing_output.log
EOF

# Add files
git add add_industry_columns.py requirements.txt railway.json Procfile .railwayignore RAILWAY_DEPLOYMENT.md README.md

# Commit
git commit -m "Initial commit - Industry classification script"

# Create repo on GitHub and push
# (Go to github.com, create new repo, then:)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git branch -M main
git push -u origin main
```

### Step 2: Connect Railway to GitHub

1. Go to https://railway.app
2. Click "New Project"
3. Select "Deploy from GitHub repo"
4. Choose your repository
5. Railway will auto-detect the project

### Step 3: Set Environment Variables

In Railway Dashboard:
1. Click on your project
2. Go to "Variables" tab
3. Add these variables:

```
OPENROUTER_API_KEY = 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
```

Optional (defaults are fine):
```
MODEL = openai/gpt-4o-mini
INPUT_CSV = leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv
OUTPUT_CSV = leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv
```

### Step 4: Upload CSV File

**Important:** Railway's filesystem is ephemeral, but you can:

**Option A: Use Railway Volumes (Recommended)**
1. In Railway Dashboard → Your Project
2. Click "New" → "Volume"
3. Name it "data"
4. Mount it to `/data` path
5. Upload your CSV file to the volume

**Option B: Include CSV in Git (if under 100MB)**
- Remove `*.csv` from `.railwayignore`
- Add CSV to git
- Push to GitHub

**Option C: Use Railway's file storage**
- Upload via Railway dashboard
- Update INPUT_CSV path if needed

### Step 5: Deploy

Railway will automatically deploy when you connect the repo. Or:
1. Go to "Deployments" tab
2. Click "Redeploy" if needed

### Step 6: Monitor

1. Go to "Logs" tab in Railway dashboard
2. Watch real-time output
3. The script will process all rows and save checkpoints

---

## Option 2: Deploy via Railway CLI

### Step 1: Install Railway CLI

```bash
# macOS
brew install railway

# Or download from https://railway.app/cli
```

### Step 2: Login

```bash
railway login
```

### Step 3: Initialize Project

```bash
cd /Users/rasimaliyev/Downloads/lead_testing
railway init
```

Select "Empty Project"

### Step 4: Set Environment Variables

```bash
railway variables set OPENROUTER_API_KEY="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"
```

### Step 5: Upload CSV File

Create a volume and upload:
```bash
# Create volume
railway volume create data

# Or upload via Railway dashboard
```

### Step 6: Deploy

```bash
railway up
```

### Step 7: Monitor

```bash
railway logs --tail
```

---

## Important Notes

1. **CSV File Size**: Your CSV is 80MB. Railway free tier has limits. Consider:
   - Using Railway Volumes (persistent storage)
   - Or upgrading to paid plan if needed

2. **Resume Capability**: The script will resume from row 97 automatically when it finds the existing output file

3. **Download Results**: Once complete, download the output CSV from Railway dashboard

4. **Cost**: 
   - Railway: ~$0.50-1.00 (5 hours processing)
   - API: ~$1.75
   - Total: ~$2.25-2.75

## Troubleshooting

- **File not found**: Make sure CSV is uploaded to Railway volume or included in deployment
- **Script stops**: Check logs in Railway dashboard
- **Out of memory**: Upgrade Railway service plan
