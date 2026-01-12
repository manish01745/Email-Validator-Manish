from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, current_app, send_file, Response
from flask_login import login_required, current_user
from app.models import db, ValidationJob, User, ApiLog, ActivityLog
import secrets
import os
import pandas as pd
import hashlib
import io

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def home():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('main.admin_dashboard'))
        return redirect(url_for('main.user_dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def user_dashboard():
    recent_jobs = ValidationJob.query.filter_by(user_id=current_user.id).order_by(ValidationJob.created_at.desc()).limit(5).all()
    return render_template('dashboard.html', jobs=recent_jobs, user=current_user)

@main_bp.route('/single')
@login_required
def single_validation_page():
    return render_template('single.html')

@main_bp.route('/bulk')
@login_required
def bulk_validation_page():
    return render_template('bulk.html')

@main_bp.route('/api-access')
@login_required
def api_access_page():
    if current_user.is_admin:
        recent_logs = ApiLog.query.order_by(ApiLog.created_at.desc()).limit(50).all()
    else:
        recent_logs = ApiLog.query.filter_by(user_id=current_user.id).order_by(ApiLog.created_at.desc()).limit(50).all()
    return render_template('api.html', logs=recent_logs)

@main_bp.route('/generate-key', methods=['POST'])
@login_required
def generate_api_key():
    current_user.api_key = secrets.token_hex(16)
    
    # LOG ACTIVITY
    log = ActivityLog(
        user_id=current_user.id,
        action='API_KEY_GEN',
        details='Generated new API Key',
        ip_address=request.remote_addr
    )
    db.session.add(log)
    
    db.session.commit()
    flash('New API Key generated successfully.', 'success')
    return redirect(url_for('main.api_access_page'))

    return redirect(url_for('main.api_access_page'))

@main_bp.route('/profile')
@login_required
def profile_page():
    return render_template('profile.html')

@main_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    
    # Check existing (excluding self)
    existing = User.query.filter(
        ((User.username == username) | (User.email == email)) & (User.id != current_user.id)
    ).first()
    
    if existing:
        flash('Username or Email already taken.', 'warning')
        return redirect(url_for('main.profile_page'))
    
    current_user.username = username
    current_user.email = email
    
    if password:
        current_user.password = hashlib.md5(password.encode()).hexdigest()
        
    # Log
    log = ActivityLog(
        user_id=current_user.id, 
        action='PROFILE_UPDATE', 
        details='User updated profile details', 
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('main.profile_page'))

@main_bp.route('/history')
@login_required
def history_page():
    # Fetch Bulk Jobs
    my_jobs = ValidationJob.query.filter_by(user_id=current_user.id).order_by(ValidationJob.created_at.desc()).limit(100).all()
    
    # Fetch Single Validations (ApiLogs)
    my_singles = ApiLog.query.filter_by(user_id=current_user.id).order_by(ApiLog.created_at.desc()).limit(100).all()
    
    return render_template('history.html', jobs=my_jobs, single_logs=my_singles)

@main_bp.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
    users = User.query.all()
    all_jobs = ValidationJob.query.order_by(ValidationJob.created_at.desc()).limit(50).all()
    return render_template('admin_dashboard.html', users=users, jobs=all_jobs)

# USER MANAGEMENT ROUTES
@main_bp.route('/admin/users')
@login_required
def manage_users_page():
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
    users = User.query.all()
    return render_template('manage_users.html', users=users)

@main_bp.route('/admin/add_user', methods=['POST'])
@login_required
def add_user():
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
        
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    is_admin = request.form.get('is_admin') == 'on'
    
    if User.query.filter((User.username==username) | (User.email==email)).first():
        flash('Username or Email already exists.', 'warning')
        return redirect(url_for('main.manage_users_page'))
        
    new_user = User(
        username=username,
        email=email,
        password=hashlib.md5(password.encode()).hexdigest(),
        is_admin=is_admin,
        api_key=secrets.token_hex(16)
    )
    db.session.add(new_user)
    
    # Log
    log = ActivityLog(user_id=current_user.id, action='ADMIN_ACTION', 
                      details=f'Created user {username}', ip_address=request.remote_addr)
    db.session.add(log)
    
    db.session.commit()
    flash(f'User {username} created successfully.', 'success')
    return redirect(url_for('main.manage_users_page'))

@main_bp.route('/admin/edit_user', methods=['POST'])
@login_required
def edit_user():
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
        
    user_id = request.form.get('user_id')
    user = User.query.get_or_404(user_id)
    
    user.username = request.form.get('username')
    user.email = request.form.get('email')
    
    new_pass = request.form.get('password')
    if new_pass:
        user.password = hashlib.md5(new_pass.encode()).hexdigest()
        
    # Log
    log = ActivityLog(user_id=current_user.id, action='ADMIN_ACTION', 
                      details=f'Edited user {user.username}', ip_address=request.remote_addr)
    db.session.add(log)
        
    db.session.commit()
    flash(f'User {user.username} updated.', 'success')
    return redirect(url_for('main.manage_users_page'))

# LOGS ROUTE
@main_bp.route('/admin/activity_logs')
@login_required
def activity_logs_page():
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
    
    # Get Logs
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(200).all()
    return render_template('activity_logs.html', logs=logs)

@main_bp.route('/list/<int:job_id>')
@login_required
def list_details_page(job_id):
    job = ValidationJob.query.get(job_id)
    if not job:
        flash('Job not found. It may have been deleted.', 'danger')
        return redirect(url_for('main.history_page'))
        
    if job.user_id != current_user.id and not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
        
    # Read result file if exists
    emails_data = []
    
    # Stats now clearly separated
    stats = {
        'valid': 0, 
        'risky': 0,
        'invalid': 0,
        'reasons': {
            'invalid_format': 0, 'invalid_domain': 0, 'invalid_smtp': 0, 
            'rejected_email': 0, 'catch_all': 0, 'disposable': 0, 
            'timeout': 0, 'role_based': 0, 'other': 0
        }
    }
    
    # Filter Init
    current_filter = request.args.get('filter', 'all').lower()
    
    if job.result_file:
        filepath = os.path.join(current_app.config['RESULTS_FOLDER'], job.result_file)
        if os.path.exists(filepath):
            try:
                if filepath.endswith('.csv'):
                    df = pd.read_csv(filepath)
                else:
                    df = pd.read_excel(filepath)
                
                # Standardize Columns for Template Compatibility
                # 1. Status
                if 'validation_status' in df.columns:
                    df['status'] = df['validation_status']
                
                # 2. Reason
                if 'validation_reason' in df.columns:
                    df['reason'] = df['validation_reason']
                    
                # 3. Email (Try various common names)
                email_cols = ['Email', 'email_checked', 'EMAIL', 'e-mail', 'Contact Email']
                if 'email' not in df.columns:
                    found_email = False
                    for col in email_cols:
                        if col in df.columns:
                            df['email'] = df[col]
                            found_email = True
                            break
                    if not found_email and len(df.columns) > 0:
                        # Fallback: Use first column if it looks like email or just use first column
                        df['email'] = df.iloc[:, 0]
                
                # First pass: Calculate Stats (Always on full data)
                for _, row in df.iterrows():
                    # Check for 'validation_status' first, then 'status'
                    status_raw = row.get('validation_status')
                    if pd.isna(status_raw) or status_raw == '':
                         status_raw = row.get('status', '')
                    
                    status = str(status_raw).upper().strip()
                    
                    # Check for 'validation_reason' first, then 'reason'
                    reason_raw = row.get('validation_reason')
                    if pd.isna(reason_raw) or reason_raw == '':
                        reason_raw = row.get('reason', '')
                        
                    reason = str(reason_raw).lower().strip()
                    
                    if status == 'VALID':
                        stats['valid'] += 1
                    elif status == 'RISKY':
                        stats['risky'] += 1
                    else:
                        stats['invalid'] += 1
                        
                        if 'syntax' in reason or 'format' in reason: stats['reasons']['invalid_format'] += 1
                        elif 'mx' in reason or 'domain' in reason or 'no_mx' in reason: stats['reasons']['invalid_domain'] += 1
                        elif 'mailbox' in reason or 'not found' in reason or 'rejected' in reason: stats['reasons']['rejected_email'] += 1
                        elif 'smtp' in reason or 'connect' in reason: stats['reasons']['invalid_smtp'] += 1
                        elif 'disposable' in reason: stats['reasons']['disposable'] += 1
                        elif 'catch' in reason or 'catch_all' in reason: stats['reasons']['catch_all'] += 1
                        elif 'role' in reason: stats['reasons']['role_based'] += 1
                        elif 'timeout' in reason: stats['reasons']['timeout'] += 1
                        elif status != 'VALID': stats['reasons']['other'] += 1
                
                # Second pass: Filter Data for View
                if current_filter != 'all':
                    # Filter matching either validation_status or status
                    if 'validation_status' in df.columns:
                        df = df[df['validation_status'].astype(str).str.strip().str.upper() == current_filter.upper()]
                    elif 'status' in df.columns:
                        df = df[df['status'].astype(str).str.strip().str.upper() == current_filter.upper()]

                # Get displayed rows
                emails_data = df.to_dict('records')
            except Exception as e:
                print(f"Error reading file: {e}")
                
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 50
    total_records = len(emails_data)
    total_pages = (total_records + per_page - 1) // per_page
    
    start = (page - 1) * per_page
    end = start + per_page
    paginated_emails = emails_data[start:end]
    
    return render_template('list_details.html', job=job, emails=paginated_emails, stats=stats, 
                           current_page=page, total_pages=total_pages, total_records=total_records, current_filter=current_filter)

@main_bp.route('/download_filtered/<int:job_id>', methods=['GET'])
@login_required
def download_filtered(job_id):
    try:
        job = ValidationJob.query.get(job_id)
        if not job:
            flash('Job not found.', 'danger')
            return redirect(url_for('main.history_page'))

        if job.user_id != current_user.id and not current_user.is_admin:
            flash('Unauthorized access', 'danger')
            return redirect(url_for('main.user_dashboard'))

        filter_status = request.args.get('filter', 'all').lower()  # all, valid, risky, invalid

        if not job.result_file:
            flash("Result file not found.", "danger")
            return redirect(url_for('main.list_details_page', job_id=job.id))

        filepath = os.path.join(current_app.config['RESULTS_FOLDER'], job.result_file)
        if not os.path.exists(filepath):
            flash("Result file missing from server.", "danger")
            return redirect(url_for('main.list_details_page', job_id=job.id))

        # Load Data
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            df = pd.read_excel(filepath)

        # Apply Filter (case-insensitive comparison)
        if filter_status != 'all':
            if 'validation_status' in df.columns:
                df = df[df['validation_status'].astype(str).str.strip().str.lower() == filter_status]
            elif 'status' in df.columns:
                df = df[df['status'].astype(str).str.strip().str.lower() == filter_status]
        
        # Check if filtered data is empty
        if len(df) == 0:
            flash(f"No {filter_status} emails found in this job.", "warning")
            return redirect(url_for('main.list_details_page', job_id=job.id))

        # Export to CSV in memory
        output = io.StringIO()
        df.to_csv(output, index=False)
        csv_data = output.getvalue()

        # Create response filename
        output_filename = f"{filter_status}_{job.filename}" if filter_status != 'all' else f"full_{job.filename}"
        if not output_filename.endswith('.csv'):
            output_filename += '.csv'

        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename={output_filename}"}
        )

    except Exception as e:
        import traceback
        print(f"Error in download_filtered: {str(e)}")
        print(traceback.format_exc())
        flash(f"Error processing download: {str(e)}", "danger")
        return redirect(url_for('main.list_details_page', job_id=job_id))

@main_bp.route('/admin/toggle_user/<int:user_id>')
@login_required
def toggle_user(user_id):
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
    
    user = User.query.get(user_id)
    if user:
        if user == current_user:
            flash("You cannot deactivate yourself!", "warning")
        else:
            user.is_active = not user.is_active
            db.session.commit()
            status = "Activated" if user.is_active else "Deactivated"
            flash(f"User {user.username} has been {status}.", "success")
            
            # LOG
            log = ActivityLog(user_id=current_user.id, action='ADMIN_ACTION', 
                              details=f'{status} user {user.username}', ip_address=request.remote_addr)
            db.session.add(log)
            db.session.commit()
            
    return redirect(url_for('main.manage_users_page')) # Back to List

@main_bp.route('/admin/delete_user/<int:user_id>')
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        return redirect(url_for('main.user_dashboard'))
    
    user = User.query.get_or_404(user_id)
    if user == current_user:
         flash("You cannot delete yourself!", "danger")
    else:
        try:
            username = user.username
            db.session.delete(user)
            
            # LOG
            log = ActivityLog(user_id=current_user.id, action='ADMIN_ACTION', 
                              details=f'Deleted user {username}', ip_address=request.remote_addr)
            db.session.add(log)
            
            db.session.commit()
            flash(f"User {username} deleted successfully.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error deleting user: {e}", "danger")
            
    return redirect(url_for('main.manage_users_page')) # Back to List

@main_bp.route('/admin/delete_job/<int:job_id>')
@login_required
def delete_job(job_id):
    if not current_user.is_admin:
         return redirect(url_for('main.user_dashboard'))

    job = ValidationJob.query.get_or_404(job_id)
    
    try:
        # Upload file
        if job.filename:
            upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], job.filename)
            if os.path.exists(upload_path):
                os.remove(upload_path)
        
        # Result file
        if job.result_file:
            result_path = os.path.join(current_app.config['RESULTS_FOLDER'], job.result_file)
            if os.path.exists(result_path):
                os.remove(result_path)
                
        db.session.delete(job)
        
        # LOG
        log = ActivityLog(user_id=current_user.id, action='ADMIN_ACTION', 
                          details=f'Deleted Job {job_id}', ip_address=request.remote_addr)
        db.session.add(log)
        
        db.session.commit()
        flash("Job deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting job: {e}", "danger")

    return redirect(url_for('main.admin_dashboard'))

@main_bp.route('/cancel-job/<int:job_id>', methods=['POST'])
@login_required
def cancel_job(job_id):
    """Cancel a processing job"""
    try:
        job = ValidationJob.query.get(job_id)
        
        if not job:
            return jsonify({'success': False, 'error': 'Job not found'}), 404
        
        # Check permission
        if job.user_id != current_user.id and not current_user.is_admin:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        # Check if job is cancellable
        if job.status not in ['processing', 'pending']:
            return jsonify({'success': False, 'error': 'Job is not in a cancellable state'}), 400
        
        # Update job status to cancelled
        job.status = 'cancelled'
        
        # Log activity
        log = ActivityLog(
            user_id=current_user.id,
            action='JOB_CANCELLED',
            details=f'Cancelled job #{job_id}: {job.filename}',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Job cancelled successfully'})
        
    except Exception as e:
        db.session.rollback()
        print(f"Error cancelling job: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

