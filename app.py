#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask web app with frontend for CSV upload and configuration.
Processes CSV files using OpenRouter API to add industry classifications.
"""

import os
import json
import threading
import shutil
from datetime import datetime
from flask import Flask, jsonify, request, render_template, send_file, redirect, url_for, flash
from werkzeug.utils import secure_filename
from add_industry_columns import process_csv_file

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')

# Configuration for large file uploads (300MB+)
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1GB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['PROCESSED_FOLDER'] = 'processed'
# Optimize for large file uploads
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Don't cache uploaded files

UPLOAD_FOLDER = 'uploads'
PROCESSED_FOLDER = 'processed'
CONFIG_FILE = 'config.json'
MODELS_CONFIG_FILE = 'models_config.json'
ALLOWED_EXTENSIONS = {'csv'}

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

# Global state
processing_status = {
    "status": "idle",  # idle, processing, completed, error
    "message": "Ready to process",
    "progress": 0,
    "total_rows": 0,
    "processed_rows": 0,
    "error_rows": 0,
    "total_cost": 0.0,
    "start_time": None,
    "end_time": None,
    "input_file": None,
    "output_file": None,
    "current_row": 0,
    "current_company": "",
    "elapsed_time": "",
    "eta": "",
    "avg_cost_per_row": 0.0,
    "total_tokens": 0,
    "success_rate": 0.0,
    "total_time_seconds": 0,
    "duration_str": ""
}

processing_thread = None
current_config = {}
stop_processing_flag = threading.Event()  # Flag to signal processing to stop


def load_config():
    """Load configuration from file."""
    global current_config
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                current_config = json.load(f)
        except:
            current_config = {}
    else:
            current_config = {
            "openrouter_api_key": os.getenv("OPENROUTER_API_KEY", ""),
            "model": os.getenv("MODEL", "openai/gpt-4o-mini"),
            "request_delay_seconds": float(os.getenv("REQUEST_DELAY_SECONDS", "0.3")),  # Reduced default for speed
            "save_every_n_rows": int(os.getenv("SAVE_EVERY_N_ROWS", "25")),
            "resume_mode": os.getenv("RESUME_MODE", "True").lower() == "true",
            "test_mode": os.getenv("TEST_MODE", "False").lower() == "true",
            "test_rows": int(os.getenv("TEST_ROWS", "10")),
            "max_workers": int(os.getenv("MAX_WORKERS", "5"))  # Parallel processing workers
        }
    return current_config


def save_config(config):
    """Save configuration to file."""
    global current_config
    current_config = config
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def load_models_config():
    """Load models configuration from file, sorted by cost-effectiveness."""
    if os.path.exists(MODELS_CONFIG_FILE):
        try:
            with open(MODELS_CONFIG_FILE, 'r') as f:
                config = json.load(f)
                models = config.get("models", [])
                
                # Sort by estimated cost per 1K rows (assuming ~500 input + ~50 output tokens per row)
                # This gives a good approximation of cost-effectiveness
                def estimate_cost_per_1k(model):
                    pricing = model.get("pricing", {})
                    input_price = pricing.get("input_per_1m", 0.15)
                    output_price = pricing.get("output_per_1m", 0.60)
                    # Estimate: 500 input tokens + 50 output tokens per row
                    cost_per_1k = ((500 * 1000 / 1_000_000) * input_price) + ((50 * 1000 / 1_000_000) * output_price)
                    return cost_per_1k
                
                models.sort(key=estimate_cost_per_1k)
                config["models"] = models
                return config
        except Exception as e:
            print(f"Error loading models config: {e}")
            return {"models": []}
    return {"models": []}


def get_model_info(model_id):
    """Get pricing and info for a specific model."""
    models_config = load_models_config()
    for model in models_config.get("models", []):
        if model.get("id") == model_id:
            return model
    return None


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def update_status(**kwargs):
    """Update processing status."""
    global processing_status
    processing_status.update(kwargs)


def run_processing(input_file, output_file, config):
    """Run the CSV processing in a background thread."""
    global processing_status, stop_processing_flag
    
    try:
        # Clear stop flag at start
        stop_processing_flag.clear()
        # Ensure status is set to processing (in case it wasn't set properly)
        processing_status["status"] = "processing"
        processing_status["message"] = f"Processing {os.path.basename(input_file)}..."
        processing_status["start_time"] = datetime.now().isoformat()
        processing_status["input_file"] = input_file
        processing_status["output_file"] = output_file
        processing_status["current_row"] = 0
        processing_status["current_company"] = ""
        processing_status["elapsed_time"] = ""
        processing_status["eta"] = ""
        processing_status["progress"] = 0
        processing_status["total_rows"] = 0
        processing_status["processed_rows"] = 0
        processing_status["error_rows"] = 0
        processing_status["total_cost"] = 0.0
        processing_status["end_time"] = None
        
        # Call the processing function with configuration and status callback
        result = process_csv_file(
            input_csv=input_file,
            output_csv=output_file,
            api_key=config.get("openrouter_api_key", ""),
            model=config.get("model", "openai/gpt-4o-mini"),
            request_delay=config.get("request_delay_seconds", 0.3),  # Reduced default delay for speed
            save_every_n=config.get("save_every_n_rows", 25),
            test_mode=config.get("test_mode", False),
            test_rows=config.get("test_rows", 10),
            resume_mode=config.get("resume_mode", True),
            status_callback=update_status,
            max_workers=config.get("max_workers", 5),  # Parallel processing workers
            stop_flag=stop_processing_flag  # Pass stop flag for graceful shutdown
        )
        
        # Check if processing was stopped
        if stop_processing_flag.is_set():
            processing_status["status"] = "stopped"
            processing_status["message"] = "Processing was stopped by user."
            processing_status["end_time"] = datetime.now().isoformat()
            flash('Processing stopped successfully', 'info')
            return
        
        if result["success"]:
            processing_status["status"] = "completed"
            processing_status["message"] = f"Processing completed successfully!"
            processing_status["progress"] = 100
            processing_status["total_rows"] = result.get("total_rows", 0)
            processing_status["processed_rows"] = result.get("processed_rows", 0)
            processing_status["error_rows"] = result.get("error_rows", 0)
            processing_status["total_cost"] = result.get("total_cost", 0.0)
            processing_status["end_time"] = datetime.now().isoformat()
            processing_status["total_time_seconds"] = result.get("total_time_seconds", 0)
            processing_status["duration_str"] = result.get("duration_str", "0s")
            # Ensure output_file is set for download
            if not processing_status.get("output_file"):
                processing_status["output_file"] = output_file
            if processing_status["processed_rows"] > 0:
                processing_status["success_rate"] = ((processing_status["processed_rows"] - processing_status["error_rows"]) / processing_status["processed_rows"] * 100)
        else:
            processing_status["status"] = "error"
            processing_status["message"] = result.get("error", "Unknown error occurred")
            
    except KeyboardInterrupt:
        processing_status["status"] = "error"
        processing_status["message"] = "Processing interrupted by user"
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        processing_status["status"] = "error"
        processing_status["message"] = f"Error: {str(e)}"
        print(f"Processing error: {error_trace}")


@app.route('/')
def index():
    """Main page with upload and configuration form."""
    config = load_config()
    models_config = load_models_config()
    return render_template('index.html', config=config, status=processing_status, models_config=models_config)


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload with support for large files (300MB+)."""
    global processing_thread, processing_status
    
    # Check if this is an AJAX request
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        if 'file' not in request.files:
            if is_ajax:
                return jsonify({"success": False, "error": "No file selected"}), 400
            flash('No file selected', 'error')
            return redirect(url_for('index'))
        
        file = request.files['file']
        if file.filename == '':
            if is_ajax:
                return jsonify({"success": False, "error": "No file selected"}), 400
            flash('No file selected', 'error')
            return redirect(url_for('index'))
        
        if not allowed_file(file.filename):
            if is_ajax:
                return jsonify({"success": False, "error": "Invalid file type. Please upload a CSV file."}), 400
            flash('Invalid file type. Please upload a CSV file.', 'error')
            return redirect(url_for('index'))
        
        # Check if processing is running
        thread_alive = processing_thread.is_alive() if processing_thread else False
        if thread_alive:
            if is_ajax:
                return jsonify({"success": False, "error": "Cannot upload new file while processing is in progress. Please wait or reset status."}), 400
            flash('Cannot upload new file while processing is in progress. Please wait or reset status.', 'error')
            return redirect(url_for('index'))
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        # Check available disk space before saving (rough estimate)
        # This is optional - if it fails, we'll still try to save and catch errors
        try:
            free_space = shutil.disk_usage(UPLOAD_FOLDER).free
            # Get content length if available
            content_length = request.content_length
            if content_length and content_length > free_space:
                if is_ajax:
                    return jsonify({
                        "success": False,
                        "error": f"Insufficient disk space. Available: {free_space / (1024**3):.2f} GB, Required: {content_length / (1024**3):.2f} GB"
                    }), 507  # 507 Insufficient Storage
                raise Exception(f"Insufficient disk space. Available: {free_space / (1024**3):.2f} GB, Required: {content_length / (1024**3):.2f} GB")
        except (OSError, AttributeError, Exception) as space_check_error:
            # If disk space check fails (e.g., on some systems), just log and continue
            # We'll catch actual save errors later
            if 'Insufficient disk space' in str(space_check_error):
                if is_ajax:
                    return jsonify({"success": False, "error": str(space_check_error)}), 507
                raise space_check_error
            # Ignore other errors in space check - not critical
            print(f"Disk space check warning (non-critical): {space_check_error}")
        
        # For large files, save in chunks to avoid memory issues and prevent slowdowns
        # Optimized buffered writing to prevent speed drops during upload
        try:
            # Use chunked writing with optimized buffering
            # Larger buffer and less frequent flushes prevent I/O bottlenecks
            chunk_size = 2 * 1024 * 1024  # 2MB chunks for better throughput
            flush_interval = 50 * 1024 * 1024  # Flush every 50MB (less frequent = faster)
            total_size = 0
            
            # Use buffered file writing with larger buffer to reduce system calls
            # This prevents the slowdown that happens around 40-50% when disk I/O becomes a bottleneck
            with open(filepath, 'wb', buffering=8*1024*1024) as f:  # 8MB buffer
                last_progress_log = 0
                while True:
                    try:
                        chunk = file.stream.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        total_size += len(chunk)
                        
                        # Log progress every 10% to help debug (but don't flush)
                        if total_size - last_progress_log >= (request.content_length or 0) * 0.1:
                            print(f"Upload progress: {total_size / (1024*1024):.1f} MB written")
                            last_progress_log = total_size
                        
                        # Flush less frequently to avoid I/O bottlenecks
                        # Only flush every 50MB instead of every 10MB to maintain speed
                        if total_size >= flush_interval and total_size % flush_interval < chunk_size:
                            f.flush()
                            # Don't call fsync during upload - it's too slow
                            # We'll sync at the end
                    except Exception as chunk_error:
                        # If we get an error during chunk reading/writing, clean up and report
                        print(f"Error during chunk processing at {total_size / (1024*1024):.1f} MB: {chunk_error}")
                        raise Exception(f"Upload failed at {total_size / (1024*1024):.1f} MB: {str(chunk_error)}") from chunk_error
            
            # Final sync only at the end to ensure data integrity
            # This is much faster than syncing during upload
            try:
                with open(filepath, 'ab') as f:
                    f.flush()
                    os.fsync(f.fileno())
            except (OSError, AttributeError):
                # fsync may not be available on all systems - that's OK
                pass
                
        except IOError as io_error:
            # Handle disk I/O errors
            error_msg = f"Failed to save file: {str(io_error)}"
            if 'No space left' in str(io_error) or 'disk full' in str(io_error).lower():
                error_msg = "Disk is full. Please free up space and try again."
            elif 'Permission denied' in str(io_error):
                error_msg = "Permission denied. Check folder permissions."
            elif 'Broken pipe' in str(io_error) or 'Connection reset' in str(io_error):
                error_msg = "Connection lost during upload. Please try again."
            # Clean up partial file
            if 'filepath' in locals() and os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except:
                    pass
            if is_ajax:
                return jsonify({"success": False, "error": error_msg}), 500
            raise Exception(error_msg) from io_error
        except Exception as save_error:
            # Clean up partial file if it exists
            if 'filepath' in locals() and os.path.exists(filepath):
                try:
                    file_size = os.path.getsize(filepath)
                    print(f"Cleaning up partial file: {filepath} ({file_size / (1024*1024):.1f} MB)")
                    os.remove(filepath)
                except Exception as cleanup_err:
                    print(f"Error during cleanup: {cleanup_err}")
            
            error_msg = f"Failed to save file: {str(save_error)}"
            print(f"Upload save error: {error_msg}")
            print(f"Error type: {type(save_error).__name__}")
            
            if is_ajax:
                return jsonify({"success": False, "error": error_msg}), 500
            raise Exception(error_msg) from save_error
        
        # Verify file was saved correctly
        if not os.path.exists(filepath):
            error_msg = "File was not saved. Please try again."
            if is_ajax:
                return jsonify({"success": False, "error": error_msg}), 500
            raise Exception(error_msg)
        
        # Check file size
        try:
            file_size = os.path.getsize(filepath)
            if file_size == 0:
                try:
                    os.remove(filepath)
                except:
                    pass
                error_msg = "Uploaded file is empty. Please check your file and try again."
                if is_ajax:
                    return jsonify({"success": False, "error": error_msg}), 400
                raise Exception(error_msg)
            file_size_mb = file_size / (1024 * 1024)
        except OSError as size_error:
            error_msg = f"Failed to verify file size: {str(size_error)}"
            if is_ajax:
                return jsonify({"success": False, "error": error_msg}), 500
            raise Exception(error_msg) from size_error
        
        # Generate output filename
        base_name = os.path.splitext(filename)[0]
        output_filename = f"{base_name}_with_industries.csv"
        output_filepath = os.path.join(PROCESSED_FOLDER, output_filename)
        
        # Reset status for new file upload
        processing_status = {
            "status": "idle",
            "message": "File uploaded. Ready to process.",
            "progress": 0,
            "total_rows": 0,
            "processed_rows": 0,
            "error_rows": 0,
            "total_cost": 0.0,
            "start_time": None,
            "end_time": None,
            "input_file": filepath,
            "output_file": output_filepath,
            "current_row": 0,
            "current_company": "",
            "elapsed_time": "",
            "eta": "",
            "avg_cost_per_row": 0.0,
            "total_tokens": 0,
            "success_rate": 0.0
        }
        
        if is_ajax:
            return jsonify({
                "success": True,
                "message": f"File uploaded successfully: {filename} ({file_size_mb:.2f} MB)",
                "filename": filename,
                "file_size_mb": file_size_mb
            })
        
        flash(f'File uploaded successfully: {filename} ({file_size_mb:.2f} MB)', 'success')
        return redirect(url_for('index'))
        
    except Exception as e:
        import traceback
        error_msg = str(e)
        error_details = traceback.format_exc()
        
        # Clean up partial file if upload failed
        try:
            if 'filepath' in locals() and os.path.exists(filepath):
                file_size_check = os.path.getsize(filepath)
                # If file is suspiciously small or upload was interrupted, remove it
                if file_size_check == 0 or (hasattr(request, 'content_length') and request.content_length and file_size_check < request.content_length * 0.9):
                    try:
                        os.remove(filepath)
                        print(f"Removed incomplete file: {filepath}")
                    except:
                        pass
        except Exception as cleanup_error:
            print(f"Error during cleanup: {cleanup_error}")
        
        # Log the full error for debugging
        print(f"Upload error: {error_msg}")
        print(f"Error details: {error_details}")
        
        # Provide user-friendly error messages
        if '413' in str(e) or 'Request Entity Too Large' in str(e):
            error_msg = 'File too large. Maximum file size is 1GB. Please split your file or use a smaller file.'
        elif 'Insufficient disk space' in str(e) or 'No space left' in str(e) or 'disk full' in str(e).lower():
            error_msg = 'Disk is full. Please free up space on the server and try again.'
        elif 'Permission denied' in str(e):
            error_msg = 'Permission denied. Please check server folder permissions.'
        elif 'empty' in str(e).lower():
            error_msg = 'Uploaded file is empty. Please check your file and try again.'
        elif 'connection' in str(e).lower() or 'timeout' in str(e).lower():
            error_msg = 'Connection error during upload. Please check your internet connection and try again.'
        elif not error_msg or error_msg == 'Error uploading file: ':
            error_msg = f'Upload failed: {str(e)}. Please try again or contact support if the problem persists.'
        
        # Always return JSON for AJAX requests, even if error_msg is empty
        if is_ajax:
            if not error_msg or len(error_msg.strip()) == 0:
                error_msg = 'An unexpected error occurred during upload. Please try again.'
            return jsonify({"success": False, "error": error_msg}), 500
        
        flash(error_msg, 'error')
        return redirect(url_for('index'))


@app.route('/config', methods=['POST'])
def save_configuration():
    """Save configuration."""
    config = {
        "openrouter_api_key": request.form.get('openrouter_api_key', ''),
        "model": request.form.get('model', 'openai/gpt-4o-mini'),
        "request_delay_seconds": float(request.form.get('request_delay_seconds', '0.5')),
        "save_every_n_rows": int(request.form.get('save_every_n_rows', '25')),
        "resume_mode": request.form.get('resume_mode') == 'on',
        "test_mode": request.form.get('test_mode') == 'on',
        "test_rows": int(request.form.get('test_rows', '10')),
        "max_workers": int(request.form.get('max_workers', '5'))  # Parallel processing workers
    }
    
    save_config(config)
    flash('Configuration saved successfully!', 'success')
    return redirect(url_for('index'))


@app.route('/start', methods=['POST'])
def start_processing():
    """Start processing."""
    global processing_thread, processing_status
    
    # Check if processing is actually running (only block if thread is alive)
    thread_alive = processing_thread.is_alive() if processing_thread else False
    
    if thread_alive:
        flash('Processing already in progress. Please wait for it to complete.', 'error')
        return redirect(url_for('index'))
    
    # Check if file is uploaded
    input_file = processing_status.get("input_file")
    if not input_file or not os.path.exists(input_file):
        flash('Please upload a CSV file first', 'error')
        return redirect(url_for('index'))
    
    # Check if API key is configured
    config = load_config()
    if not config.get("openrouter_api_key"):
        flash('Please configure OpenRouter API key first', 'error')
        return redirect(url_for('index'))
    
    # Always reset status when starting (regardless of previous state: completed, error, etc.)
    # This ensures we start fresh even if status was "completed" from previous run
    
    # Generate new output filename (always create fresh output for new processing)
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    output_filename = f"{base_name}_with_industries.csv"
    output_file = os.path.join(PROCESSED_FOLDER, output_filename)
    
    # IMPORTANT: Completely reset status dictionary for new processing
    # This clears any "completed" or other status from previous runs
    processing_status.clear()
    processing_status.update({
        "status": "processing",
        "message": "Starting processing...",
        "progress": 0,
        "total_rows": 0,
        "processed_rows": 0,
        "error_rows": 0,
        "total_cost": 0.0,
        "start_time": datetime.now().isoformat(),
        "end_time": None,
        "input_file": input_file,
        "output_file": output_file,
        "current_row": 0,
        "current_company": "",
        "elapsed_time": "",
        "eta": "",
        "avg_cost_per_row": 0.0,
        "total_tokens": 0,
        "success_rate": 0.0
    })
    
    # Start processing in background thread
    processing_thread = threading.Thread(
        target=run_processing,
        args=(processing_status["input_file"], output_file, config),
        daemon=True
    )
    processing_thread.start()
    
    flash('Processing started!', 'success')
    return redirect(url_for('index'))


@app.route('/status')
def status():
    """Get processing status (JSON API)."""
    global processing_thread
    
    # Check if processing thread is still alive
    thread_alive = processing_thread.is_alive() if processing_thread else False
    
    if processing_status["status"] == "processing" or processing_status["status"] == "stopping":
        if not thread_alive:
            # Thread died - check if it was stopped or crashed
            if processing_status["status"] == "stopping":
                processing_status["status"] = "stopped"
                processing_status["message"] = "Processing stopped successfully."
            else:
                processing_status["status"] = "error"
                processing_status["message"] = "Processing thread stopped unexpectedly. The app may have crashed or restarted."
            thread_alive = False
    
    # Ensure output_file is included in status
    status_response = processing_status.copy()
    # Check if output file exists
    if status_response.get("output_file") and os.path.exists(status_response["output_file"]):
        status_response["file_exists"] = True
    else:
        status_response["file_exists"] = False
    
    # Add thread status
    status_response["thread_alive"] = thread_alive
    
    return jsonify(status_response)


@app.route('/stop', methods=['POST'])
def stop_processing():
    """Stop current processing."""
    global processing_thread, stop_processing_flag, processing_status
    
    thread_alive = processing_thread.is_alive() if processing_thread else False
    
    if not thread_alive:
        flash('No processing is currently running', 'info')
        return redirect(url_for('index'))
    
    # Set stop flag
    stop_processing_flag.set()
    
    # Update status
    processing_status["status"] = "stopping"
    processing_status["message"] = "Stopping processing... Please wait."
    
    flash('Stop signal sent. Processing will stop after current batch completes.', 'info')
    return redirect(url_for('index'))


@app.route('/reset', methods=['POST'])
def reset_status():
    """Reset processing status and stop any active processing."""
    global processing_status, processing_thread, stop_processing_flag
    
    # Stop any active processing
    thread_alive = processing_thread.is_alive() if processing_thread else False
    if thread_alive:
        stop_processing_flag.set()
        # Wait a moment for thread to stop (but don't block too long)
        import time
        for _ in range(10):  # Wait up to 1 second
            if not processing_thread.is_alive():
                break
            time.sleep(0.1)
    
    # Clear stop flag for next run
    stop_processing_flag.clear()
    
    # Reset processing thread reference
    processing_thread = None
    
    # Check if user wants to clear uploaded file too (from query param)
    clear_file = request.args.get('clear_file', 'false').lower() == 'true'
    
    # Keep or clear the input file based on user preference
    input_file = processing_status.get("input_file")
    output_file = processing_status.get("output_file")
    
    # Optionally remove uploaded file if requested
    if clear_file and input_file and os.path.exists(input_file):
        try:
            os.remove(input_file)
            input_file = None
            flash('Uploaded file removed', 'info')
        except Exception as e:
            flash(f'Could not remove file: {str(e)}', 'warning')
    
    # Reset status
    processing_status = {
        "status": "idle",
        "message": "Ready to process" + (f" ({os.path.basename(input_file)})" if input_file else ". Upload a file to begin."),
        "progress": 0,
        "total_rows": 0,
        "processed_rows": 0,
        "error_rows": 0,
        "total_cost": 0.0,
        "start_time": None,
        "end_time": None,
        "input_file": input_file,  # Keep uploaded file unless cleared
        "output_file": output_file,  # Keep output path (will be regenerated on start)
        "current_row": 0,
        "current_company": "",
        "elapsed_time": "",
        "eta": "",
        "avg_cost_per_row": 0.0,
        "total_tokens": 0,
        "success_rate": 0.0
    }
    
    flash('Status reset successfully. You can now start processing again.', 'success')
    return redirect(url_for('index'))


@app.route('/download/<filename>')
def download_file(filename):
    """Download processed file."""
    try:
        # Decode filename in case it's URL encoded
        from urllib.parse import unquote
        filename = unquote(filename)
        filepath = os.path.join(PROCESSED_FOLDER, secure_filename(filename))
        
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True, download_name=filename)
        else:
            # Try to list available files for debugging
            available_files = []
            if os.path.exists(PROCESSED_FOLDER):
                available_files = [f for f in os.listdir(PROCESSED_FOLDER) if f.endswith('.csv')]
            
            error_msg = f'File not found: {filename}'
            if available_files:
                error_msg += f'. Available files: {", ".join(available_files)}'
            flash(error_msg, 'error')
            return redirect(url_for('index'))
    except Exception as e:
        flash(f'Error downloading file: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/files')
def list_files():
    """List uploaded and processed files."""
    uploaded_files = []
    processed_files = []
    
    if os.path.exists(UPLOAD_FOLDER):
        uploaded_files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.csv')]
    
    if os.path.exists(PROCESSED_FOLDER):
        processed_files = [f for f in os.listdir(PROCESSED_FOLDER) if f.endswith('.csv')]
    
    return jsonify({
        "uploaded": uploaded_files,
        "processed": processed_files
    })


@app.route('/api/models')
def get_models():
    """Get list of available models with pricing."""
    models_config = load_models_config()
    return jsonify(models_config)


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error."""
    # Check if this is an AJAX request
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    error_msg = 'File too large. Maximum file size is 1GB. For very large files (500MB+), consider splitting them into smaller chunks.'
    
    if is_ajax:
        return jsonify({"success": False, "error": error_msg}), 413
    
    flash(error_msg, 'error')
    return redirect(url_for('index'))


@app.errorhandler(500)
def internal_server_error(error):
    """Handle internal server errors - ensure JSON response for AJAX."""
    import traceback
    
    # Check if this is an AJAX request
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # Log the error with more details
    error_details = traceback.format_exc()
    print(f"Internal Server Error: {error}")
    print(f"Error details: {error_details}")
    print(f"Request method: {request.method}")
    print(f"Request path: {request.path}")
    if request.content_length:
        print(f"Content length: {request.content_length / (1024*1024):.1f} MB")
    
    # Provide more helpful error message
    error_msg = "Internal server error occurred during upload."
    if 'timeout' in str(error).lower() or 'timed out' in str(error).lower():
        error_msg = "Upload timeout. The file may be too large or the connection is too slow. Please try again or split the file into smaller chunks."
    elif 'memory' in str(error).lower():
        error_msg = "Out of memory. The file is too large to process. Please split it into smaller chunks."
    elif 'connection' in str(error).lower() or 'broken pipe' in str(error).lower():
        error_msg = "Connection lost during upload. Please try again."
    
    if is_ajax:
        # Return JSON for AJAX requests
        return jsonify({
            "success": False,
            "error": error_msg
        }), 500
    
    # For regular requests, use Flask's default error handling
    flash(error_msg, 'error')
    return redirect(url_for('index')), 500


if __name__ == '__main__':
    # Load initial config
    load_config()
    
    port = int(os.getenv('PORT', 5001))  # Changed default to 5001 to avoid macOS AirPlay conflict
    print(f"🚀 Starting Industry Classification Processor on http://localhost:{port}")
    print(f"📝 Open your browser and visit: http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)  # Enable debug mode for local testing
