import pandas as pd
import os
import logging
import time
from datetime import datetime
from app.models import db, ValidationJob, User
from app.services.validator import EmailValidator
from app.services.job_logger import create_job_log_file, log_to_file, log_section, log_completion, log_error

def setup_job_logger(job_id, logs_folder):
    """
    Setup a dedicated logger for this specific job.
    Creates a separate log file: logs/job_<id>_<timestamp>.log
    """
    # Create logs folder if not exists
    if not os.path.exists(logs_folder):
        os.makedirs(logs_folder, exist_ok=True)
    
    # Create unique log file for this job
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = f"job_{job_id}_{timestamp}.log"
    log_filepath = os.path.join(logs_folder, log_filename)
    
    # Create logger
    job_logger = logging.getLogger(f'job_{job_id}')
    job_logger.setLevel(logging.INFO)
    job_logger.handlers = []  # Clear any existing handlers
    
    # File handler
    file_handler = logging.FileHandler(log_filepath, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter('%(asctime)s - [Job %(name)s] - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    job_logger.addHandler(file_handler)
    job_logger.addHandler(console_handler)
    
    return job_logger, log_filepath

def process_chunk(chunk_df, validator, email_col, log_filepath=None, start_index=1):
    """
    Helper to process a dataframe chunk.
    Returns the chunk with added validation columns.
    """
    # Extract emails for validation
    emails_raw = chunk_df[email_col].tolist()
    
    # Pre-clean for validator (handle NaN/None)
    emails_to_validate = [str(x).strip() if pd.notna(x) else "" for x in emails_raw]
    
    # Use parallel validation from validator service
    # validate_bulk uses ThreadPoolExecutor internally which is MUCH faster than sequential
    results = validator.validate_bulk(emails_to_validate)
    
    # Prepare result columns
    validation_data = []
    
    valid_count = 0
    risky_count = 0
    invalid_count = 0
    
    for idx, res in enumerate(results):
        status = res.get('status', 'INVALID')
        email = res.get('email', '')
        reason = res.get('reason', 'unknown')
        score = res.get('score', 0)
        
        # Count by status
        if status == 'VALID':
            valid_count += 1
        elif status == 'RISKY':
            risky_count += 1
        else:
            invalid_count += 1
        
        # Log each email validation (detailed)
        if log_filepath:
            checks = res.get('checks', {})
            current_idx = start_index + idx
            log_msg = f"[{current_idx}] {email} -> {status} | Reason: {reason} | Score: {score}% | "
            log_msg += f"Syntax: {checks.get('syntax', False)} | MX: {checks.get('mx', False)} | "
            log_msg += f"SMTP: {checks.get('smtp', False)} | Disposable: {checks.get('disposable', False)}"
            log_to_file(log_filepath, log_msg, "INFO")
            
        flat_res = {
            'email_checked': email, # Show user what we validated
            'validation_status': status,
            'validation_details': res.get('final_status', 'undeliverable'),
            'validation_reason': reason,
            'is_valid_syntax': res.get('checks', {}).get('syntax', False),
            'is_valid_mx': res.get('checks', {}).get('mx', False),
            'is_valid_smtp': res.get('checks', {}).get('smtp', False),
            'is_disposable': res.get('checks', {}).get('disposable', False),
            'score': score
        }
        validation_data.append(flat_res)
        
    # Create DF from validation results and merge horizontally
    # We must ensure index alignment, so we use the chunk's index
    validation_df = pd.DataFrame(validation_data, index=chunk_df.index)
    
    # Combine original data with validation data
    processed_chunk = pd.concat([chunk_df, validation_df], axis=1)
    
    return processed_chunk, valid_count, risky_count, invalid_count

def process_file_thread(app, job_id, filepath):
    """
    Background thread function to process the uploaded file.
    Optimized for Large Files with Better Error Handling and Progress Tracking.
    Creates a dedicated log file for each job.
    """
    with app.app_context():
        # Late import to avoid circular dependencies and ensure availability
        from app.models import db, ValidationJob, User
        
        validator = None
        job = None
        user = None
        log_filepath = None
        job_start_time = time.time()
        
        try:
            # Create dedicated log file for this job
            logs_folder = app.config.get('LOGS_FOLDER', os.path.join(os.path.dirname(filepath), '..', 'logs'))
            log_filepath = create_job_log_file(job_id, logs_folder)
            log_to_file(log_filepath, f"Log file created: {log_filepath}", "INFO")
            
            log_section(log_filepath, f"VALIDATION JOB STARTED - Job ID: {job_id}")
            
            # Initialize validator FIRST
            log_to_file(log_filepath, "Initializing email validator...", "INFO")
            validator = EmailValidator()
            log_to_file(log_filepath, "Validator initialized successfully", "INFO")
            
            # Get job and user from database
            log_to_file(log_filepath, "Fetching job details from database...", "INFO")
            job = ValidationJob.query.get(job_id)
            if not job:
                raise ValueError(f"Job {job_id} not found in database")
            log_to_file(log_filepath, f"Job found - Filename: {job.filename}", "INFO")
            
            user = User.query.get(job.user_id)
            if not user:
                raise ValueError(f"User {job.user_id} not found")
            log_to_file(log_filepath, f"User: {user.username} (ID: {user.id})", "INFO")
            
            log_to_file(log_filepath, f"Processing file: {os.path.basename(filepath)}", "INFO")
            
            # Verify input file exists
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"File not found: {filepath}")
            log_to_file(log_filepath, f"[OK] Input file verified: {filepath}", "INFO")
            
            # Get file size for logging
            file_size_bytes = os.path.getsize(filepath)
            file_size_mb = file_size_bytes / (1024 * 1024)
            
            # Prepare Output Path
            results_folder = app.config['RESULTS_FOLDER']
            if not os.path.exists(results_folder):
                os.makedirs(results_folder, exist_ok=True)
                print(f"[Job {job_id}] Created results folder: {results_folder}")
                
            result_filename = f"validated_{job.id}_{os.path.basename(filepath)}"
            result_path = os.path.join(results_folder, result_filename)
            
            # Determine processing mode based on extension
            is_csv = filepath.lower().endswith('.csv')
            print(f"[Job {job_id}] File type: {'CSV' if is_csv else 'Excel'}")
            
            total_emails_processed = 0
            total_valid = 0
            total_risky = 0
            total_invalid = 0
            
            # Identify Email Column (Robust Content Analysis)
            email_col = None
            try:
                print(f"[Job {job_id}] Analyzing file to identify email column...")
                # Read sample with index_col=False to prevent column shifting
                if is_csv:
                    preview_df = pd.read_csv(filepath, nrows=50, index_col=False, encoding='utf-8', on_bad_lines='skip')
                else:
                    preview_df = pd.read_excel(filepath, nrows=50)
                
                print(f"[Job {job_id}] Preview loaded. Columns: {list(preview_df.columns)}")
                
                best_col = None
                max_matches = 0
                
                # Scan all columns for email-like content
                for col in preview_df.columns:
                    try:
                        sample_data = preview_df[col].astype(str).tolist()
                        # Simple heuristic: contains '@' and length > 5
                        matches = sum(1 for x in sample_data if '@' in x and len(x) > 5)
                        
                        if matches > max_matches:
                            max_matches = matches
                            best_col = col
                    except Exception as col_err:
                        print(f"[Job {job_id}] Error checking column '{col}': {col_err}")
                        continue
                        
                if best_col:
                    email_col = best_col
                    log_msg = f"[Job {job_id}] Email column identified: '{email_col}' ({max_matches}/50 email matches)"
                else:
                    # Fallback to first column
                    email_col = preview_df.columns[0]
                    log_msg = f"[Job {job_id}] No clear email column found. Using first column: '{email_col}'"
                
                print(log_msg)
                logging.info(log_msg)
                
            except Exception as e:
                # Fallback to default
                logging.error(f"[Job {job_id}] Column identification error: {e}")
                email_col = 'Email'
                print(f"[Job {job_id}] Using fallback column name: '{email_col}'")

            # Process Loop with Better Error Handling
            try:
                if is_csv:
                    # REDUCED chunk size for better memory management and progress tracking
                    chunk_size = 100
                    log_to_file(log_filepath, f"Processing CSV in chunks of {chunk_size} rows...", "INFO")
                    
                    reader = pd.read_csv(filepath, chunksize=chunk_size, index_col=False, 
                                       encoding='utf-8', on_bad_lines='skip')
                    
                    first_chunk = True
                    chunk_count = 0
                    
                    for chunk in reader:
                        # Check if job was cancelled
                        try:
                            db.session.expire_all()
                            job_check = ValidationJob.query.get(job_id)
                            if job_check and job_check.status == 'cancelled':
                                log_to_file(log_filepath, "Job cancelled by user. Stopping processing...", "WARNING")
                                return  # Exit the processing function
                        except Exception:
                            pass  # Continue processing if check fails
                        
                        chunk_count += 1
                        chunk_start_time = time.time()
                        
                        log_to_file(log_filepath, f"Processing chunk {chunk_count} ({len(chunk)} rows)...", "INFO")
                        
                        try:
                            processed_chunk, v, r, i = process_chunk(chunk, validator, email_col, log_filepath, start_index=total_emails_processed + 1)
                            
                            total_valid += v
                            total_risky += r
                            total_invalid += i
                            total_emails_processed += len(chunk)
                            
                            log_to_file(log_filepath, f"Chunk {chunk_count} Summary: Valid={v}, Risky={r}, Invalid={i}", "INFO")
                            log_to_file(log_filepath, "-" * 80, "INFO")
                            
                            # Append to CSV
                            mode = 'w' if first_chunk else 'a'
                            header = first_chunk
                            processed_chunk.to_csv(result_path, mode=mode, header=header, 
                                                 index=False, encoding='utf-8')
                            
                            chunk_time = time.time() - chunk_start_time
                            # Log chunk completion (maybe not every chunk to avoid spam if small files, but okay for debug)
                            
                            first_chunk = False
                            
                            # Update database every 1000 rows to show progress
                            if total_emails_processed % 1000 == 0:
                                try:
                                    with app.app_context():
                                        db.session.expire_all()
                                        job = ValidationJob.query.get(job_id)
                                        job.total_emails = total_emails_processed
                                        job.valid_count = total_valid
                                        job.risky_count = total_risky
                                        job.invalid_count = total_invalid
                                        db.session.commit()
                                        log_to_file(log_filepath, "Database updated with progress", "INFO")
                                except Exception as db_err:
                                    log_to_file(log_filepath, f"Warning: Could not update progress: {db_err}", "WARNING")
                                    # Don't rollback/stop here, just continue
                        
                        except Exception as chunk_err:
                            log_to_file(log_filepath, f"ERROR processing chunk {chunk_count}: {chunk_err}", "ERROR")
                            # Continue with next chunk instead of failing completely
                            continue


                else:
                    # Excel Processing
                    log_to_file(log_filepath, "Loading Excel file...", "INFO")
                    df = pd.read_excel(filepath)
                    df.columns = [str(c).strip() for c in df.columns]
                    
                    log_to_file(log_filepath, f"Excel loaded. Total rows: {len(df)}", "INFO")
                    
                    # Process in batches even for Excel
                    batch_size = 100
                    total_rows = len(df)
                    processed_parts = [] # Collect parts to concat later
                    
                    for start_idx in range(0, total_rows, batch_size):
                        # Check if job was cancelled
                        try:
                            db.session.expire_all()
                            job_check = ValidationJob.query.get(job_id)
                            if job_check and job_check.status == 'cancelled':
                                log_to_file(log_filepath, "Job cancelled by user. Stopping processing...", "WARNING")
                                return  # Exit the processing function
                        except Exception:
                            pass  # Continue processing if check fails
                        
                        end_idx = min(start_idx + batch_size, total_rows)
                        batch = df.iloc[start_idx:end_idx]
                        
                        log_to_file(log_filepath, f"Processing Excel batch {start_idx}-{end_idx}...", "INFO")
                        
                        processed_batch, v, r, i = process_chunk(batch, validator, email_col, log_filepath, start_index=start_idx + 1)
                        
                        processed_parts.append(processed_batch)
                        
                        total_valid += v
                        total_risky += r
                        total_invalid += i
                        total_emails_processed = end_idx
                        
                        log_to_file(log_filepath, f"Batch {start_idx}-{end_idx} Summary: Valid={v}, Risky={r}, Invalid={i}", "INFO")
                        log_to_file(log_filepath, "-" * 80, "INFO")
                        
                        # Update database regularly
                        if total_emails_processed % 1000 == 0:
                            try:
                                with app.app_context():
                                    db.session.expire_all()
                                    job = ValidationJob.query.get(job_id)
                                    job.total_emails = total_emails_processed
                                    job.valid_count = total_valid
                                    job.risky_count = total_risky
                                    job.invalid_count = total_invalid
                                    db.session.commit()
                            except Exception:
                                pass # Don't stop processing for db update failure

                    
                    # Combine all parts
                    log_to_file(log_filepath, "Combining processed batches...", "INFO")
                    final_df = pd.concat(processed_parts, ignore_index=True)
                    
                    # Write final result
                    log_to_file(log_filepath, "Saving Excel result...", "INFO")
                    final_df.to_excel(result_path, index=False)
                    log_to_file(log_filepath, "Excel result saved.", "INFO")

            except Exception as proc_err:
                import traceback
                error_detail = traceback.format_exc()
                raise RuntimeError(f"Processing error: {str(proc_err)}\n{error_detail}")
            
            # Final Completion Updates
            log_section(log_filepath, "FINALIZING JOB")
            log_to_file(log_filepath, "Updating database with final results...", "INFO")
            
            # Refresh database objects
            db.session.expire_all()
            job = ValidationJob.query.get(job_id)
            user = User.query.get(job.user_id)
            
            if not job or not user:
                raise ValueError("Job or User disappeared during processing")
            
            job.status = 'completed'
            job.total_emails = total_emails_processed
            job.valid_count = total_valid
            job.risky_count = total_risky
            job.invalid_count = total_invalid
            job.result_file = result_filename
            
            user.total_validations += total_emails_processed
            
            db.session.commit()
            log_to_file(log_filepath, "Database updated successfully", "INFO")
            
            # Calculate total duration
            job_duration = time.time() - job_start_time
            
            # Log completion summary
            log_completion(log_filepath, total_emails_processed, total_valid, total_risky, total_invalid, job_duration)
            log_to_file(log_filepath, f"Result file: {result_filename}", "INFO")
            log_to_file(log_filepath, f"Log file: {os.path.basename(log_filepath)}", "INFO")

        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            
            # 1. Try to Log error to file (don't let this stop DB update)
            try:
                if log_filepath:
                    log_error(log_filepath, str(e), error_traceback)
                else:
                    print(f"[Job {job_id}] FAILED: {str(e)}")
                    print(error_traceback)
            except Exception as log_err:
                print(f"[Job {job_id}] CRITICAL: Could not log error to file: {log_err}")

            # 2. Update job status to failed (PRIORITY)
            try:
                # Create a fresh app context for the error handling to ensure DB connection is alive
                with app.app_context():
                    db.session.rollback() # Rollback any pending transaction
                    job = ValidationJob.query.get(job_id)
                    if job:
                        job.status = 'failed'
                        # Clean error message for DB
                        clean_error = str(e).encode('ascii', 'ignore').decode('ascii')
                        job.result_file = f"Error: {clean_error[:200]}"
                        
                        job.invalid_count = total_invalid # Save whatever we counted so far
                        job.valid_count = total_valid
                        job.risky_count = total_risky
                        job.total_emails = total_emails_processed
                        
                        db.session.commit()
                        
                        # Try to log the db update success
                        try:
                            if log_filepath:
                                log_to_file(log_filepath, "Job marked as failed in database", "ERROR")
                        except:
                            pass
            except Exception as db_err:
                print(f"[Job {job_id}] CRITICAL DATABASE ERROR: Could not update job status: {db_err}")
