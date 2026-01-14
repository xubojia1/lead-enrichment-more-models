#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to add "Specific Industry" and "Industry Category" columns to CSV
using OpenRouter API with cost tracking and detailed progress logging.
"""

import pandas as pd
import requests
import time
import json
import os
import csv
from datetime import datetime, timedelta
from typing import Tuple, Optional, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Models configuration file
MODELS_CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'models_config.json')

# ==============================
# CONFIGURATION
# ==============================

# Configuration - can be overridden by environment variables or function parameters
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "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")
MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")  # Cost-effective model, can be changed
INPUT_CSV = os.getenv("INPUT_CSV", "leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv")
OUTPUT_CSV = os.getenv("OUTPUT_CSV", "leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success)_with_industries.csv")
ERROR_LOG = os.getenv("ERROR_LOG", "processing_errors.log")  # Log file for errors
REQUEST_DELAY_SECONDS = float(os.getenv("REQUEST_DELAY_SECONDS", "0.5"))  # Rate limiting
SAVE_EVERY_N_ROWS = int(os.getenv("SAVE_EVERY_N_ROWS", "25"))  # Save checkpoint every N rows
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"  # Debug mode
TEST_MODE = os.getenv("TEST_MODE", "False").lower() == "true"  # Test mode
TEST_ROWS = int(os.getenv("TEST_ROWS", "10"))  # Number of rows to process in test mode
RESUME_MODE = os.getenv("RESUME_MODE", "True").lower() == "true"  # Resume mode
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "5"))  # Number of concurrent API requests (5-10 recommended for speed)

# Module-level flag for debug printing
_debug_printed = False

# Cache for model pricing
_model_pricing_cache = {}


def load_model_pricing(model_id: str) -> Tuple[float, float]:
    """
    Load pricing for a specific model from models_config.json.
    Returns (input_cost_per_1m, output_cost_per_1m) tuple.
    Falls back to default pricing if model not found.
    """
    global _model_pricing_cache
    
    # Check cache first
    if model_id in _model_pricing_cache:
        return _model_pricing_cache[model_id]
    
    # Load models config
    if os.path.exists(MODELS_CONFIG_FILE):
        try:
            with open(MODELS_CONFIG_FILE, 'r') as f:
                models_config = json.load(f)
                for model in models_config.get("models", []):
                    if model.get("id") == model_id:
                        pricing = model.get("pricing", {})
                        input_cost = pricing.get("input_per_1m", 0.15)
                        output_cost = pricing.get("output_per_1m", 0.60)
                        _model_pricing_cache[model_id] = (input_cost, output_cost)
                        return input_cost, output_cost
        except Exception as e:
            print(f"    ⚠️  Warning: Could not load model pricing: {e}")
    
    # Default fallback pricing (GPT-4o Mini)
    default_pricing = (0.15, 0.60)
    _model_pricing_cache[model_id] = default_pricing
    return default_pricing

# Industry categories list for the prompt
INDUSTRY_CATEGORIES = """Accounting & Bookkeeping
Banking & Credit Unions
Financial Services
Investment Banking & Private Equity
Venture Capital & Startups
Insurance
Legal Services & Law Firms
Consulting & Management Consulting
Real Estate
Property Management
Mortgage & Title Services
Construction
General Contracting
Architecture & Planning
Engineering
Building Materials & Supplies
Home Improvement & Remodeling
Roofing
Flooring
Painting
Landscaping
Lawn Care
Plumbing
HVAC
Electrical Services
Property Maintenance & Cleaning Services
Interior Design & Home Decor
Manufacturing
Industrial Equipment & Machinery
Aerospace & Aviation
Chemicals & Plastics
Metals, Mining & Fabrication
Oil, Gas & Energy
Renewables & Environmental Services
Utilities & Waste Management
Wholesale & Distribution
Retail
E-Commerce
Apparel, Fashion & Textiles
Furniture, Home Goods & Appliances
Food & Beverage Production
Restaurants, Bars & Cafes
Grocery & Supermarkets
Beauty, Cosmetics & Personal Care
Jewelry, Luxury & Accessories
Sporting Goods, Outdoors & Recreation
Information Technology & Services
Computer Hardware & Electronics
Software & SaaS
Cybersecurity
Telecommunications & Wireless
Internet & Online Media
E-Learning & Education Technology
Artificial Intelligence, Data & Automation
Web Design, Hosting & Digital Infrastructure
Gaming, Animation & Virtual Reality
Marketing & Advertising
Public Relations & Communications
Market Research & Analytics
Design, Branding & Creative Agencies
Photography & Videography
Media, Broadcasting & Publishing
Printing & Packaging
Events, Trade Shows & Promotions
Arts, Culture & Entertainment
Music, Film & Performing Arts
Hospitals & Health Care Systems
Medical Practices
Mental Health & Counseling
Physical Therapy & Rehabilitation
Fitness, Wellness & Nutrition
Pharmaceuticals & Biotechnology
Medical Devices & Equipment
Alternative Medicine & Holistic Care
Veterinary & Animal Health
Senior Care, Nursing Homes & Assisted Living
K-12 Education
Higher Education & Universities
Tutoring, Training & Certification
Nonprofit & Charitable Organizations
Religious Institutions
Civic, Community & Social Services
Government Administration
Public Safety, Fire & Law Enforcement
Military & Defense
International Affairs & Embassies
Logistics, Supply Chain & Warehousing
Trucking, Freight & Shipping
Airlines, Aviation & Aerospace
Automotive Services
Public Transit, Taxi & Ride-Sharing
Maritime, Ports & Shipbuilding
Travel Agencies & Tour Operators
Hospitality, Hotels & Resorts
Restaurants & Catering
Entertainment Venues, Theaters & Recreation
Agriculture & Farming
Food Production & Processing
Fisheries, Ranching & Livestock
Forestry, Paper & Wood Products
Environmental Consulting & Sustainability
Waste & Recycling Services
Landscaping & Outdoor Services
Staffing, Recruiting & HR Services
Security, Investigations & Safety
Small Business"""

# ==============================
# PROMPT TEMPLATES
# ==============================

SPECIFIC_INDUSTRY_PROMPT = """Take the company's overview {company_description} and find what's their specific industry. 

Keep it specific but also accurate. if you don't know the specific and accurate industry, the go a bit broader and more generic.

Keep it 2-5 words.

Make sure to use their own words and term and the way they present themselves."""

INDUSTRY_CATEGORY_PROMPT = """Review the company's overview carefully {company_description}, then assign it to the single most relevant category from the list below.

Consider all options before making your selection and choose the one that best fits the company's primary business focus.

{industry_categories}

**The output should be just the exact industry from the list above, nothing besides it."""

COMBINED_INDUSTRY_PROMPT = """Analyze the company's overview: {company_description}

Provide both:
1. Specific Industry: A specific 2-5 word industry classification (use the company's own words/terms when possible)
2. Industry Category: The single most relevant category from this list:

{industry_categories}

**Output Format (JSON only, no other text):**
{{
  "specific_industry": "exact 2-5 word industry",
  "industry_category": "exact category from the list above"
}}

Return ONLY valid JSON, nothing else."""

# ==============================
# API FUNCTIONS
# ==============================

def call_openrouter_api(prompt: str, api_key: str, model: str) -> Tuple[Optional[str], dict, Optional[float]]:
    """
    Call OpenRouter API and return response content, usage info, and cost.
    
    Returns:
        (content, usage_dict, cost)
    """
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com",  # Optional but recommended
        "X-Title": "Industry Classification"  # Optional but recommended
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3,  # Lower temperature for more consistent results
        "max_tokens": 100  # Should be enough for our use case
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        
        data = response.json()
        
        # Debug: Print first API response to verify pricing structure
        global _debug_printed
        if DEBUG_MODE and not _debug_printed:
            print("    🔍 DEBUG: First API Response Structure:")
            print(f"    Response keys: {list(data.keys())}")
            if "usage" in data:
                print(f"    Usage: {json.dumps(data['usage'], indent=6)}")
            print(f"    Response headers (relevant):")
            relevant_headers = {k: v for k, v in response.headers.items() 
                              if 'openrouter' in k.lower() or 'cost' in k.lower() or 'x-' in k.lower()}
            for k, v in relevant_headers.items():
                print(f"      {k}: {v}")
            _debug_printed = True
        
        # Extract content
        content = data["choices"][0]["message"]["content"].strip()
        
        # Extract usage information
        usage = data.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        
        # Get cost from API response (most accurate)
        # OpenRouter includes cost directly in the usage object
        cost = usage.get("cost", None)
        
        # If cost not in usage, try response headers
        if cost is None and hasattr(response, 'headers'):
            cost_header = response.headers.get('X-OpenRouter-Cost', None)
            if cost_header:
                try:
                    cost = float(cost_header)
                except:
                    pass
        
        # Fallback: calculate based on model-specific rates if cost not provided
        if cost is None:
            input_cost_per_1m, output_cost_per_1m = load_model_pricing(model)
            
            cost = (
                (prompt_tokens / 1_000_000) * input_cost_per_1m +
                (completion_tokens / 1_000_000) * output_cost_per_1m
            )
        
        usage_info = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens
        }
        
        return content, usage_info, cost
        
    except requests.exceptions.RequestException as e:
        print(f"    ❌ API Error: {e}")
        return None, {}, None
    except KeyError as e:
        print(f"    ❌ Response parsing error: {e}")
        print(f"    Response: {json.dumps(data, indent=2)}")
        return None, {}, None
    except Exception as e:
        print(f"    ❌ Unexpected error: {e}")
        return None, {}, None


def get_specific_industry(company_description: str, api_key: str, model: str) -> Tuple[Optional[str], dict, Optional[float]]:
    """Get specific industry classification."""
    prompt = SPECIFIC_INDUSTRY_PROMPT.format(company_description=company_description or "")
    return call_openrouter_api(prompt, api_key, model)


def get_industry_category(company_description: str, api_key: str, model: str) -> Tuple[Optional[str], dict, Optional[float]]:
    """Get industry category classification."""
    prompt = INDUSTRY_CATEGORY_PROMPT.format(
        company_description=company_description or "",
        industry_categories=INDUSTRY_CATEGORIES
    )
    return call_openrouter_api(prompt, api_key, model)


def get_combined_industries(company_description: str, api_key: str, model: str) -> Tuple[Optional[str], Optional[str], dict, Optional[float]]:
    """
    Get both Specific Industry and Industry Category in a single API call.
    Returns: (specific_industry, industry_category, usage_dict, cost)
    """
    prompt = COMBINED_INDUSTRY_PROMPT.format(
        company_description=company_description or "",
        industry_categories=INDUSTRY_CATEGORIES
    )
    
    # Call API with JSON response format
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com",
        "X-Title": "Industry Classification"
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3,
        "max_tokens": 200,  # Increased for JSON response
        "response_format": {"type": "json_object"}  # Request JSON format
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        
        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        
        # Parse JSON response
        try:
            # Try to extract JSON from response (might have markdown code blocks)
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            
            result = json.loads(content)
            specific_industry = result.get("specific_industry", "").strip()
            industry_category = result.get("industry_category", "").strip()
            
            # Extract usage and cost
            usage = data.get("usage", {})
            cost = usage.get("cost", None)
            
            if cost is None:
                # Calculate cost using model-specific pricing
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                input_cost_per_1m, output_cost_per_1m = load_model_pricing(model)
                cost = (
                    (prompt_tokens / 1_000_000) * input_cost_per_1m +
                    (completion_tokens / 1_000_000) * output_cost_per_1m
                )
            
            usage_info = {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)
            }
            
            return specific_industry, industry_category, usage_info, cost
            
        except json.JSONDecodeError as e:
            print(f"    ⚠️  Failed to parse JSON response: {e}")
            print(f"    Response content: {content[:200]}")
            return None, None, {}, None
            
    except requests.exceptions.RequestException as e:
        print(f"    ❌ API Error: {e}")
        return None, None, {}, None
    except Exception as e:
        print(f"    ❌ Unexpected error: {e}")
        return None, None, {}, None


# ==============================
# MAIN PROCESSING
# ==============================

def log_error(message: str, row_num: int = None, error_type: str = "ERROR"):
    """Log error to both console and error log file."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_msg = f"[{timestamp}] [{error_type}]"
    if row_num:
        log_msg += f" Row {row_num}:"
    log_msg += f" {message}"
    
    print(f"   ⚠️  {log_msg}")
    
    try:
        with open(ERROR_LOG, 'a', encoding='utf-8') as f:
            f.write(log_msg + '\n')
    except Exception as e:
        print(f"   ⚠️  Could not write to error log: {e}")




def process_csv_file(
    input_csv=None,
    output_csv=None,
    api_key=None,
    model=None,
    error_log=None,
    request_delay=None,
    save_every_n=None,
    test_mode=None,
    test_rows=None,
    resume_mode=None,
    status_callback=None,
    max_workers=None,
    stop_flag=None
):
    """
    Process CSV file to add industry classifications.
    
    Returns:
        dict: {
            "success": bool,
            "total_rows": int,
            "processed_rows": int,
            "error_rows": int,
            "total_cost": float,
            "error": str (if failed)
        }
    """
    # Use provided parameters or fall back to module-level defaults
    input_file = input_csv or INPUT_CSV
    output_file = output_csv or OUTPUT_CSV
    api_key_val = api_key or OPENROUTER_API_KEY
    model_val = model or MODEL
    error_log_val = error_log or ERROR_LOG
    request_delay_val = request_delay if request_delay is not None else REQUEST_DELAY_SECONDS
    save_every_n_val = save_every_n if save_every_n is not None else SAVE_EVERY_N_ROWS
    test_mode_val = test_mode if test_mode is not None else TEST_MODE
    test_rows_val = test_rows if test_rows is not None else TEST_ROWS
    resume_mode_val = resume_mode if resume_mode is not None else RESUME_MODE
    max_workers_val = max_workers if max_workers is not None else MAX_WORKERS
    
    # Thread-safe counters
    processed_rows_lock = threading.Lock()
    total_cost_lock = threading.Lock()
    total_prompt_tokens_lock = threading.Lock()
    total_completion_tokens_lock = threading.Lock()
    
    # Generate output filename if not provided
    if not output_file:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}_with_industries.csv"
    
    print("=" * 80)
    print("INDUSTRY CLASSIFICATION PROCESSOR")
    print("=" * 80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Input file: {input_file}")
    print(f"Output file: {output_file}")
    print(f"Model: {model_val}")
    if test_mode_val:
        print(f"🧪 TEST MODE: Processing only first {test_rows_val} rows")
    if resume_mode_val:
        print(f"🔄 RESUME MODE: Will resume from existing output if found")
    print("=" * 80)
    print()
    
    try:
        # Initialize error log
        if os.path.exists(error_log_val):
            print(f"📝 Appending to existing error log: {error_log_val}")
        else:
            with open(error_log_val, 'w', encoding='utf-8') as f:
                f.write(f"Error log started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            print(f"📝 Created error log: {error_log_val}")
        print()
        
        # Load CSV - optimized for large files (300MB+) with error handling
        print(f"📂 Loading CSV file: {input_file}")
        try:
            # Get file size for reporting
            file_size = os.path.getsize(input_file)
            file_size_mb = file_size / (1024 * 1024)
            print(f"   File size: {file_size_mb:.2f} MB")
            
            # CSV reading parameters for handling malformed rows
            csv_params = {
                'low_memory': False,
                'on_bad_lines': 'skip',  # Skip malformed rows (pandas 1.3+)
                'encoding': 'utf-8',
                'quoting': csv.QUOTE_MINIMAL,
                'escapechar': '\\',
                'doublequote': True,
                'skipinitialspace': True,
            }
            
            # Try pandas 1.3+ syntax first, fallback to older syntax
            try:
                # Test if on_bad_lines is supported (pandas 1.3+)
                test_read = pd.read_csv(input_file, nrows=1, **{k: v for k, v in csv_params.items() if k != 'on_bad_lines'})
                # If that works, use on_bad_lines
                csv_params_use = csv_params
            except TypeError:
                # Older pandas - use error_bad_lines instead
                csv_params_use = {k: v for k, v in csv_params.items() if k != 'on_bad_lines'}
                csv_params_use['error_bad_lines'] = False
                csv_params_use['warn_bad_lines'] = True
            
            # Use chunking for very large files to manage memory
            # For files > 500MB, we'll use chunked reading
            if file_size > 500 * 1024 * 1024:  # 500MB
                print("   ⚠️  Large file detected, using optimized loading...")
                print("   🔧 Using lenient CSV parsing to handle malformed rows...")
                # Read in chunks and combine (pandas handles this efficiently)
                chunk_list = []
                chunk_size = 100000  # Process 100k rows at a time
                skipped_rows = 0
                
                try:
                    for chunk_num, chunk in enumerate(pd.read_csv(input_file, chunksize=chunk_size, **csv_params_use)):
                        chunk_list.append(chunk)
                        if chunk_num % 10 == 0:
                            print(f"   📊 Loaded chunk {chunk_num + 1} ({len(chunk):,} rows)...")
                    
                    if chunk_list:
                        df = pd.concat(chunk_list, ignore_index=True)
                        print(f"   ✅ Loaded {len(df):,} rows in chunks")
                        if skipped_rows > 0:
                            print(f"   ⚠️  Skipped {skipped_rows:,} malformed rows")
                    else:
                        raise Exception("No valid rows found in CSV file")
                        
                except pd.errors.ParserError as pe:
                    # If still fails, try with even more lenient settings
                    print(f"   ⚠️  Parser error: {pe}")
                    print("   🔧 Retrying with more lenient settings...")
                    csv_params_use['sep'] = ','  # Explicit separator
                    csv_params_use['engine'] = 'python'  # Use Python engine (slower but more lenient)
                    chunk_list = []
                    for chunk in pd.read_csv(input_file, chunksize=chunk_size, **csv_params_use):
                        chunk_list.append(chunk)
                    df = pd.concat(chunk_list, ignore_index=True)
                    print(f"   ✅ Loaded {len(df):,} rows with Python engine")
            else:
                # Standard loading for smaller files
                print("   🔧 Using lenient CSV parsing to handle malformed rows...")
                try:
                    df = pd.read_csv(input_file, **csv_params_use)
                except pd.errors.ParserError:
                    # Retry with Python engine for more lenient parsing
                    print("   ⚠️  Retrying with Python engine (more lenient)...")
                    csv_params_use['engine'] = 'python'
                    csv_params_use['sep'] = ','
                    df = pd.read_csv(input_file, **csv_params_use)
            
            total_rows = len(df)
            print(f"✅ Loaded {total_rows:,} rows successfully")
            
            if total_rows == 0:
                error_msg = "CSV file appears to be empty or all rows were skipped due to parsing errors."
                print(f"❌ Error: {error_msg}")
                log_error(error_msg, error_type="FATAL")
                return {"success": False, "error": error_msg}
                
        except MemoryError:
            error_msg = "File too large to load into memory. Please split your CSV file into smaller chunks."
            print(f"❌ Error: {error_msg}")
            log_error(error_msg, error_type="FATAL")
            return {"success": False, "error": error_msg}
        except pd.errors.EmptyDataError:
            error_msg = "CSV file is empty or contains no valid data."
            print(f"❌ Error: {error_msg}")
            log_error(error_msg, error_type="FATAL")
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"Failed to load CSV: {e}"
            print(f"❌ Error loading CSV: {e}")
            print(f"   💡 Tip: Check if your CSV has consistent column counts and proper quoting.")
            log_error(error_msg, error_type="FATAL")
            return {"success": False, "error": error_msg}
        
        # Check if company_description column exists
        if "company_description" not in df.columns:
            error_msg = f"'company_description' column not found in CSV. Available columns: {', '.join(df.columns)}"
            print(f"❌ Error: {error_msg}")
            log_error("company_description column not found", error_type="FATAL")
            return {"success": False, "error": error_msg}
        
        # Initialize new columns
        if "Specific Industry" not in df.columns:
            df["Specific Industry"] = ""
        if "Industry Category" not in df.columns:
            df["Industry Category"] = ""
        
        # Check for resume
        start_idx = check_resume_with_file(df, output_file, resume_mode_val)
        
        # Apply test mode limit
        if test_mode_val:
            df = df.iloc[:test_rows_val].copy()
            total_rows = len(df)
            print(f"🧪 TEST MODE: Limited to {total_rows} rows")
            print()
        
        # Calculate rows to process
        rows_to_process = total_rows - start_idx
        print(f"📊 Processing {rows_to_process:,} rows (starting from row {start_idx + 1})")
        print()
        
        # Cost tracking
        total_cost = 0.0
        total_prompt_tokens = 0
        total_completion_tokens = 0
        processed_rows = 0
        error_rows = []
        
        # Update initial status
        if status_callback:
            status_callback(
                total_rows=total_rows,
                progress=0,
                current_row=0,
                message=f"Starting processing of {total_rows:,} rows..."
            )
        
        print()
        print("🚀 Starting processing...")
        print(f"⚡ Using {max_workers_val} parallel workers for faster processing")
        print("-" * 80)
        
        # Process each row
        start_time = datetime.now()
        last_checkpoint_time = start_time
        
        # Create function to process a single row (for parallel execution)
        def process_single_row(args):
            """Process a single row - designed for parallel execution."""
            idx, row_num, row_data, company_desc = args
            
            # Skip if company_description is empty
            if not company_desc or company_desc.lower() in ["nan", "none", ""]:
                return {
                    "idx": idx,
                    "row_num": row_num,
                    "specific_industry": "",
                    "industry_category": "",
                    "cost": 0.0,
                    "tokens": {"prompt": 0, "completion": 0, "total": 0},
                    "error": False,
                    "skipped": True
                }
            
            # Use combined API call (2x faster - gets both fields in one call)
            specific_industry, industry_category, usage_info, cost = get_combined_industries(
                company_desc, api_key_val, model_val
            )
            
            result = {
                "idx": idx,
                "row_num": row_num,
                "specific_industry": specific_industry or "ERROR",
                "industry_category": industry_category or "ERROR",
                "cost": cost or 0.0,
                "tokens": {
                    "prompt": usage_info.get("prompt_tokens", 0),
                    "completion": usage_info.get("completion_tokens", 0),
                    "total": usage_info.get("total_tokens", 0)
                },
                "error": not (specific_industry and industry_category),
                "skipped": False
            }
            
            # Small delay to respect rate limits
            if request_delay_val > 0:
                time.sleep(request_delay_val)
            
            return result
        
        # Prepare row data for parallel processing
        row_tasks = []
        for idx in range(start_idx, len(df)):
            row_num = idx + 1
            row = df.iloc[idx]
            company_description = str(row.get("company_description", "")).strip()
            row_tasks.append((idx, row_num, row, company_description))
        
        # Process rows in parallel using ThreadPoolExecutor
        completed_count = 0
        stop_requested = False
        
        with ThreadPoolExecutor(max_workers=max_workers_val) as executor:
            # Submit all tasks
            future_to_row = {executor.submit(process_single_row, task): task for task in row_tasks}
            
            # Process completed tasks as they finish
            for future in as_completed(future_to_row):
                # Check for stop signal
                if stop_flag and stop_flag.is_set():
                    stop_requested = True
                    print("\n⚠️  Stop signal received. Finishing current batch and stopping...")
                    # Cancel remaining futures
                    for f in future_to_row:
                        if not f.done():
                            f.cancel()
                    break
                task = future_to_row[future]
                idx, row_num, row_data, _ = task
                
                try:
                    result = future.result()
                    
                    # Update dataframe (thread-safe - each thread updates different rows)
                    df.at[result["idx"], "Specific Industry"] = result["specific_industry"]
                    df.at[result["idx"], "Industry Category"] = result["industry_category"]
                    
                    # Update counters (thread-safe)
                    with processed_rows_lock:
                        if not result["skipped"]:
                            processed_rows += 1
                            if result["error"]:
                                error_rows.append(result["row_num"])
                    
                    with total_cost_lock:
                        total_cost += result["cost"]
                    
                    with total_prompt_tokens_lock:
                        total_prompt_tokens += result["tokens"]["prompt"]
                    
                    with total_completion_tokens_lock:
                        total_completion_tokens += result["tokens"]["completion"]
                    
                    completed_count += 1
                    
                    # Calculate progress
                    elapsed = datetime.now() - start_time
                    progress_pct = (completed_count / rows_to_process * 100) if rows_to_process > 0 else 0
                    
                    if completed_count > 0:
                        avg_time_per_row = elapsed.total_seconds() / completed_count
                        remaining_rows = rows_to_process - completed_count
                        eta_seconds = avg_time_per_row * remaining_rows
                        eta = timedelta(seconds=int(eta_seconds))
                    else:
                        eta = timedelta(0)
                    
                    # Update status callback
                    if status_callback:
                        status_callback(
                            progress=progress_pct,
                            current_row=result["row_num"],
                            total_rows=total_rows,
                            current_company=row_data.get('company_name', 'N/A'),
                            elapsed_time=str(elapsed).split('.')[0],
                            eta=str(eta).split('.')[0],
                            processed_rows=processed_rows,
                            error_rows=len(error_rows),
                            total_cost=total_cost,
                            avg_cost_per_row=total_cost / processed_rows if processed_rows > 0 else 0,
                            total_tokens=total_prompt_tokens + total_completion_tokens,
                            success_rate=((processed_rows - len(error_rows)) / processed_rows * 100) if processed_rows > 0 else 0
                        )
                    
                    # Print progress (every 10 rows or first few)
                    if completed_count % 10 == 0 or completed_count <= 5:
                        print(f"✅ Completed {completed_count:,}/{rows_to_process:,} rows ({progress_pct:.1f}%) - Row {result['row_num']:,}")
                        if result["error"]:
                            print(f"   ⚠️  Error processing row {result['row_num']}")
                    
                    # Save checkpoint periodically
                    if completed_count % save_every_n_val == 0:
                        try:
                            checkpoint_start = datetime.now()
                            df.to_csv(output_file, index=False, mode='w')
                            checkpoint_time = (datetime.now() - checkpoint_start).total_seconds()
                            last_checkpoint_time = datetime.now()
                            print(f"   💾 Checkpoint saved at {completed_count:,} rows (took {checkpoint_time:.1f}s)")
                        except Exception as e:
                            log_error(f"Could not save checkpoint: {str(e)}", result["row_num"])
                    
                except Exception as e:
                    # Handle errors in parallel processing
                    log_error(f"Exception processing row {row_num}: {str(e)}", row_num)
                    df.at[idx, "Specific Industry"] = "ERROR"
                    df.at[idx, "Industry Category"] = "ERROR"
                    with processed_rows_lock:
                        error_rows.append(row_num)
                    completed_count += 1
            
            # If stopped, return early
            if stop_requested:
                print(f"\n⏹️  Processing stopped at {completed_count:,}/{rows_to_process:,} rows")
                print("💾 Saving partial results...")
                try:
                    df.to_csv(output_file, index=False, mode='w')
                    print(f"✅ Partial results saved to {output_file}")
                except Exception as e:
                    print(f"⚠️  Could not save partial results: {e}")
                
                return {
                    "success": False,
                    "error": "Processing stopped by user",
                    "total_rows": total_rows,
                    "processed_rows": processed_rows,
                    "error_rows": len(error_rows),
                    "total_cost": total_cost
                }
        
        # Final save - optimized for large files
        print()
        print("-" * 80)
        print("💾 Saving final results...")
        try:
            save_start = datetime.now()
            df.to_csv(output_file, index=False, mode='w')
            save_time = (datetime.now() - save_start).total_seconds()
            output_size = os.path.getsize(output_file) / (1024 * 1024)
            print(f"✅ Saved to: {output_file}")
            print(f"   Output file size: {output_size:.2f} MB (took {save_time:.1f}s)")
        except Exception as e:
            error_msg = f"Error saving file: {e}"
            print(f"❌ {error_msg}")
            return {"success": False, "error": error_msg}
        
        # Calculate total processing time
        end_time = datetime.now()
        total_duration = end_time - start_time
        total_seconds = total_duration.total_seconds()
        
        # Format duration nicely
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        
        if hours > 0:
            duration_str = f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            duration_str = f"{minutes}m {seconds}s"
        else:
            duration_str = f"{seconds}s"
        
        # Final summary
        print()
        print("=" * 80)
        print("PROCESSING COMPLETE")
        print("=" * 80)
        print(f"Start time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"End time: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Total Processing Time: {duration_str} ({total_seconds:.1f} seconds)")
        print(f"Total rows processed: {processed_rows}/{len(df)}")
        print(f"Rows with errors: {len(error_rows)}")
        if error_rows:
            print(f"Error rows: {error_rows}")
        print()
        print("💰 COST SUMMARY:")
        print(f"   Total Cost: ${total_cost:.6f}")
        avg_cost = total_cost / processed_rows if processed_rows > 0 else 0
        print(f"   Average Cost per Row: ${avg_cost:.6f}")
        if processed_rows > 0:
            print(f"   Estimated Cost for 1000 rows: ${(total_cost / processed_rows * 1000):.2f}")
            print(f"   Estimated Cost for 10000 rows: ${(total_cost / processed_rows * 10000):.2f}")
            print(f"   Estimated Cost for 100000 rows: ${(total_cost / processed_rows * 100000):.2f}")
        else:
            print("   No rows processed - cannot estimate costs")
        print()
        print("📊 TOKEN USAGE:")
        print(f"   Total Prompt Tokens: {total_prompt_tokens:,}")
        print(f"   Total Completion Tokens: {total_completion_tokens:,}")
        print(f"   Total Tokens: {total_prompt_tokens + total_completion_tokens:,}")
        avg_tokens = (total_prompt_tokens + total_completion_tokens) / processed_rows if processed_rows > 0 else 0
        print(f"   Average Tokens per Row: {avg_tokens:.0f}")
        print()
        print("⚡ PERFORMANCE:")
        if processed_rows > 0 and total_seconds > 0:
            rows_per_second = processed_rows / total_seconds
            rows_per_minute = rows_per_second * 60
            print(f"   Processing Speed: {rows_per_second:.2f} rows/second ({rows_per_minute:.1f} rows/minute)")
            avg_time_per_row = total_seconds / processed_rows
            print(f"   Average Time per Row: {avg_time_per_row:.2f} seconds")
        print("=" * 80)
        
        return {
            "success": True,
            "total_rows": total_rows,
            "processed_rows": processed_rows,
            "error_rows": len(error_rows),
            "total_cost": total_cost,
            "total_time_seconds": total_seconds,
            "duration_str": duration_str
        }
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(f"❌ {error_msg}")
        return {"success": False, "error": error_msg}


def check_resume_with_file(df: pd.DataFrame, output_file: str, resume_mode: bool) -> int:
    """Check if output file exists and return starting row index."""
    if not resume_mode or not os.path.exists(output_file):
        return 0
    
    try:
        print(f"📂 Found existing output file: {output_file}")
        # Use lenient CSV reading for resume mode too
        try:
            existing_df = pd.read_csv(output_file, low_memory=False, on_bad_lines='skip')
        except TypeError:
            # Older pandas version
            existing_df = pd.read_csv(output_file, low_memory=False, error_bad_lines=False, warn_bad_lines=True)
        
        # Check if columns exist
        if "Specific Industry" not in existing_df.columns or "Industry Category" not in existing_df.columns:
            print("   ⚠️  Output file exists but missing required columns. Starting from beginning.")
            return 0
        
        # Find last processed row (has non-empty values)
        last_processed = -1
        for idx in range(len(existing_df)):
            si = str(existing_df.at[idx, "Specific Industry"]).strip()
            ic = str(existing_df.at[idx, "Industry Category"]).strip()
            if si and si not in ["", "ERROR", "nan"] and ic and ic not in ["", "ERROR", "nan"]:
                last_processed = idx
        
        if last_processed >= 0:
            start_row = last_processed + 1
            print(f"   ✅ Found {last_processed + 1} already processed rows")
            print(f"   📍 Resuming from row {start_row + 1}")
            
            # Copy existing data
            if len(existing_df) == len(df):
                df["Specific Industry"] = existing_df["Specific Industry"]
                df["Industry Category"] = existing_df["Industry Category"]
            else:
                print("   ⚠️  Row count mismatch. Starting from beginning.")
                return 0
            
            return start_row
        else:
            print("   ⚠️  No processed rows found. Starting from beginning.")
            return 0
            
    except Exception as e:
        log_error(f"Error checking resume file: {e}", error_type="RESUME_ERROR")
        return 0


def main():
    """Main entry point for command-line usage."""
    result = process_csv_file()
    if not result["success"]:
        exit(1)


if __name__ == "__main__":
    main()
