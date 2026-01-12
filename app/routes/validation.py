from flask import Blueprint, request, jsonify, flash, redirect, url_for, send_file, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.models import db, ValidationJob, ApiLog, ActivityLog
from app.services.validator import EmailValidator
from app.services.background_tasks import process_file_thread
import os
import threading

validation_bp = Blueprint('validation', __name__, url_prefix='/validate')
validator = EmailValidator()

@validation_bp.route('/single', methods=['POST'])
@login_required
def validate_single():
    email = request.form.get('email')
    result = validator.validate(email)
    
    # Save specific single validation to History/Logs
    api_log = ApiLog(
        user_id=current_user.id,
        email_checked=email,
        status=result['status'],
        checks=result
    )
    db.session.add(api_log)
    
    # Also log High Level Activity
    act_log = ActivityLog(
        user_id=current_user.id,
        action='SINGLE_CHECK',
        details=f'Validated {email} - {result["status"]}',
        ip_address=request.remote_addr
    )
    db.session.add(act_log)
    
    current_user.total_validations += 1
    db.session.commit()
    
    return jsonify({
        "success": True,
        "data": result
    })

@validation_bp.route('/bulk', methods=['POST'])
@login_required
def validate_bulk():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('main.bulk_validation_page'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('main.bulk_validation_page'))

    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get description from form
        description = request.form.get('description', '').strip()
        
        new_job = ValidationJob(
            user_id=current_user.id,
            filename=filename,
            description=description if description else None,
            status='processing'
        )
        db.session.add(new_job)
        
        # LOG ACTIVITY
        log = ActivityLog(
            user_id=current_user.id,
            action='BULK_UPLOAD',
            details=f'Started bulk validation for {filename}',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        
        db.session.commit()
        
        # Start Thread
        t = threading.Thread(target=process_file_thread, args=(current_app._get_current_object(), new_job.id, filepath))
        t.start()
        
        flash('File uploaded! Validation started in background.', 'info')
        return redirect(url_for('main.history_page'))

@validation_bp.route('/download/<filename>')
@login_required
def download_result(filename):
    # LOG ACTIVITY
    log = ActivityLog(
        user_id=current_user.id,
        action='DOWNLOAD_RESULT',
        details=f'Downloaded result file: {filename}',
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    
    return send_file(os.path.join(current_app.config['RESULTS_FOLDER'], filename), as_attachment=True)

@validation_bp.route('/download_original/<filename>')
@login_required
def download_file(filename):
    # Serve original uploaded file
    return send_file(os.path.join(current_app.config['UPLOAD_FOLDER'], filename), as_attachment=True)
