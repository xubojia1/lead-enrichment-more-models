# Industry Classification Script

This script adds two new columns ("Specific Industry" and "Industry Category") to your CSV file using OpenRouter API.

## 🚀 Railway Deployment

**Ready for Railway deployment!** This project can be deployed to Railway through GitHub to process CSV files in the cloud. You can deploy multiple instances simultaneously to process different CSV files in parallel.

📖 **See [RAILWAY_DEPLOYMENT.md](./RAILWAY_DEPLOYMENT.md) for complete deployment instructions.**

### ✨ New: Web Interface!

**No more CLI or volumes needed!** The app now includes a beautiful web interface where you can:
- 📁 Upload CSV files directly through your browser
- ⚙️ Configure API keys and settings via web form
- 📊 Monitor processing progress in real-time
- 📥 Download processed files when complete

Just deploy to Railway and visit your app URL - everything is handled through the web interface!

### Quick Deployment Steps:
1. Push code to GitHub
2. Connect Railway to your GitHub repo
3. Deploy! No environment variables needed - configure everything via web UI
4. Visit your Railway URL and start uploading files

For multiple CSV files, create multiple Railway services - each with its own web interface.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. The script is configured with:
   - API Key: Already set in the script
   - Input file: `leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv`
   - Output file: `leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv`
   - Model: `openai/gpt-4o-mini` (cost-effective)

## Usage

Run the script:
```bash
python3 add_industry_columns.py
```

## Features

- ✅ Detailed console logging showing progress for each row
- ✅ Cost tracking per row and total cost
- ✅ Token usage tracking
- ✅ Automatic checkpoint saves every N rows
- ✅ Error handling for failed API calls
- ✅ Cost estimation for larger datasets

## Cost Calculation

The script calculates costs based on:
- Input tokens: $0.15 per 1M tokens
- Output tokens: $0.60 per 1M tokens

These rates are for `gpt-4o-mini`. If you use a different model, update the rates in the script.

**Note:** OpenRouter may include actual pricing in API response headers (`X-OpenRouter-Cost`) or response body. The script tries to use these if available, otherwise falls back to calculated rates.

## Output

The script provides:
- Real-time progress updates
- Cost per row
- Running totals (total cost, average cost per row)
- Token usage statistics
- Final summary with cost estimates for larger datasets

## Configuration

You can modify these variables in the script:
- `MODEL`: Change the AI model (affects cost and quality)
- `REQUEST_DELAY_SECONDS`: Delay between API calls (rate limiting)
- `SAVE_EVERY_N_ROWS`: How often to save checkpoints
- `INPUT_CSV`: Input file path
- `OUTPUT_CSV`: Output file path

## Example Output

```
📊 Row 1/10
   Company: Universal Pictures International Entertainment
   Description length: 523 chars
   🔍 Getting Specific Industry...
   ✅ Specific Industry: Media & Entertainment
      Tokens: 245 prompt + 12 completion = 257 total
      Cost: $0.000041
   🔍 Getting Industry Category...
   ✅ Industry Category: Media, Broadcasting & Publishing
      Tokens: 892 prompt + 8 completion = 900 total
      Cost: $0.000138
   💰 Row Cost: $0.000179
   📈 Running Totals:
      Total Cost: $0.000179
      Average Cost per Row: $0.000179
```
