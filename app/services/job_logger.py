# Job Logging Utility
# This file provides a simple logging wrapper for validation jobs

import os
import logging
from datetime import datetime

def create_job_log_file(job_id, logs_folder):
    """
    Create a dedicated log file for a specific job.
    Returns the log file path.
    """
    # Create logs folder if not exists
    if not os.path.exists(logs_folder):
        os.makedirs(logs_folder, exist_ok=True)
    
    # Create unique log file for this job
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = f"job_{job_id}_{timestamp}.log"
    log_filepath = os.path.join(logs_folder, log_filename)
    
    # Write header
    with open(log_filepath, 'w', encoding='utf-8') as f:
        f.write("="*100 + "\n")
        f.write(f"EMAIL VALIDATION JOB LOG - Job ID: {job_id}\n")
        f.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*100 + "\n\n")
    
    return log_filepath

def log_to_file(log_filepath, message, level="INFO"):
    """
    Append a message to the log file with timestamp.
    Also prints to console.
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    # Write to file
    try:
        with open(log_filepath, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    except Exception as e:
        print(f"Warning: Could not write to log file: {e}")
    
    # Also print to console
    print(f"[{level}] {message}")

def log_section(log_filepath, title):
    """Log a section header"""
    separator = "-" * 80
    log_to_file(log_filepath, separator, "INFO")
    log_to_file(log_filepath, title, "INFO")
    log_to_file(log_filepath, separator, "INFO")

def log_completion(log_filepath, total, valid, risky, invalid, duration):
    """Log job completion summary"""
    log_to_file(log_filepath, "="*100, "INFO")
    log_to_file(log_filepath, "JOB COMPLETED SUCCESSFULLY!", "SUCCESS")
    log_to_file(log_filepath, "="*100, "INFO")
    log_to_file(log_filepath, f"Total Emails Processed: {total}", "INFO")
    log_to_file(log_filepath, f"Valid: {valid} ({valid/total*100:.1f}%)" if total > 0 else "Valid: 0", "INFO")
    log_to_file(log_filepath, f"Risky: {risky} ({risky/total*100:.1f}%)" if total > 0 else "Risky: 0", "INFO")
    log_to_file(log_filepath, f"Invalid: {invalid} ({invalid/total*100:.1f}%)" if total > 0 else "Invalid: 0", "INFO")
    log_to_file(log_filepath, f"Total Duration: {duration:.2f} seconds ({duration/60:.1f} minutes)", "INFO")
    log_to_file(log_filepath, "="*100, "INFO")

def log_error(log_filepath, error_message, traceback_str=None):
    """Log an error with optional traceback"""
    log_to_file(log_filepath, "="*100, "ERROR")
    log_to_file(log_filepath, "JOB FAILED!", "ERROR")
    log_to_file(log_filepath, "="*100, "ERROR")
    log_to_file(log_filepath, f"Error: {error_message}", "ERROR")
    if traceback_str:
        log_to_file(log_filepath, "Traceback:", "ERROR")
        for line in traceback_str.split('\n'):
            if line.strip():
                log_to_file(log_filepath, f"  {line}", "ERROR")
    log_to_file(log_filepath, "="*100, "ERROR")
