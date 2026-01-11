#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask web app wrapper for Railway deployment.
Processes CSV files using OpenRouter API to add industry classifications.
"""

import os
import threading
from datetime import datetime
from flask import Flask, jsonify
from add_industry_columns import process_csv_file

app = Flask(__name__)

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
    "end_time": None
}

processing_thread = None


def run_processing():
    """Run the CSV processing in a background thread."""
    global processing_status
    
    try:
        # Get configuration from environment variables
        input_csv = os.getenv("INPUT_CSV", "leads_part_012_OK_ONLY_MILLIONVERIFIER.COM (Success).csv")
        output_csv = os.getenv("OUTPUT_CSV", "")
        
        # Generate output filename if not provided
        if not output_csv:
            base_name = os.path.splitext(input_csv)[0]
            output_csv = f"{base_name}_with_industries.csv"
        
        processing_status["status"] = "processing"
        processing_status["message"] = f"Processing {input_csv}..."
        processing_status["start_time"] = datetime.now().isoformat()
        
        # Call the processing function
        result = process_csv_file(
            input_csv=input_csv,
            output_csv=output_csv
        )
        
        if result["success"]:
            processing_status["status"] = "completed"
            processing_status["message"] = f"Processing completed successfully!"
            processing_status["progress"] = 100
            processing_status["total_rows"] = result.get("total_rows", 0)
            processing_status["processed_rows"] = result.get("processed_rows", 0)
            processing_status["error_rows"] = result.get("error_rows", 0)
            processing_status["total_cost"] = result.get("total_cost", 0.0)
            processing_status["end_time"] = datetime.now().isoformat()
        else:
            processing_status["status"] = "error"
            processing_status["message"] = result.get("error", "Unknown error occurred")
            
    except Exception as e:
        processing_status["status"] = "error"
        processing_status["message"] = f"Error: {str(e)}"


@app.route('/')
def index():
    """Health check and status endpoint."""
    return jsonify({
        "service": "Industry Classification Processor",
        "status": processing_status["status"],
        "message": processing_status["message"],
        "details": processing_status
    })


@app.route('/status')
def status():
    """Get processing status."""
    return jsonify(processing_status)


@app.route('/start', methods=['POST'])
def start():
    """Start processing (if not already running)."""
    global processing_thread, processing_status
    
    if processing_status["status"] == "processing":
        return jsonify({
            "status": "error",
            "message": "Processing already in progress"
        }), 400
    
    if processing_thread and processing_thread.is_alive():
        return jsonify({
            "status": "error",
            "message": "Processing thread already running"
        }), 400
    
    # Reset status
    processing_status = {
        "status": "processing",
        "message": "Starting processing...",
        "progress": 0,
        "total_rows": 0,
        "processed_rows": 0,
        "error_rows": 0,
        "total_cost": 0.0,
        "start_time": None,
        "end_time": None
    }
    
    # Start processing in background thread
    processing_thread = threading.Thread(target=run_processing, daemon=True)
    processing_thread.start()
    
    return jsonify({
        "status": "success",
        "message": "Processing started"
    })


if __name__ == '__main__':
    # Auto-start processing when app starts (for Railway)
    port = int(os.getenv('PORT', 5000))
    
    # Start processing automatically
    print("🚀 Starting processing automatically...")
    processing_thread = threading.Thread(target=run_processing, daemon=True)
    processing_thread.start()
    
    # Start Flask app
    app.run(host='0.0.0.0', port=port, debug=False)
