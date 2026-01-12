from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import db, User, ActivityLog
import hashlib
import secrets
from itsdangerous import URLSafeTimedSerializer
from flask import current_app

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_or_email = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter((User.username == username_or_email) | (User.email == username_or_email)).first()
        
        if user and user.password == hashlib.md5(password.encode()).hexdigest():
            if not user.is_active:
                flash("Your account has been deactivated by Admin.", "danger")
                return redirect(url_for('auth.login'))
                
            login_user(user)
            
            # LOG ACTIVITY
            log = ActivityLog(
                user_id=user.id,
                action='LOGIN',
                details='User logged in successfully',
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
            
            return redirect(url_for('main.user_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    # LOG ACTIVITY
    log = ActivityLog(
        user_id=current_user.id,
        action='LOGOUT',
        details='User logged out',
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    
    logout_user()
    return redirect(url_for('auth.login'))

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'warning')
            return redirect(url_for('auth.signup'))
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'warning')
            return redirect(url_for('auth.signup'))

        is_admin = (User.query.count() == 0)
        
        new_user = User(
            username=username, 
            email=email,
            password=hashlib.md5(password.encode()).hexdigest(),
            is_admin=is_admin,
            api_key=secrets.token_hex(16)
        )
        db.session.add(new_user)
        db.session.commit()
        
        # LOG ACTIVITY
        log = ActivityLog(
            user_id=new_user.id,
            action='SIGNUP',
            details='New account created',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
        
        flash('Account created! Please login.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('signup.html')

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if user:
            token = s.dumps(email, salt='password-reset-salt')
            link = url_for('auth.reset_password', token=token, _external=True)
            
            print(f"\n[MOCK EMAIL] Password Reset Link: {link}\n")
            flash('Password reset link has been sent to your email (Check Console).', 'info')
            return redirect(url_for('auth.login'))
        else:
            flash('Email not found.', 'danger')
            
    return render_template('forgot_password.html')

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=3600)
    except Exception:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.reset_password', token=token))
            
        user = User.query.filter_by(email=email).first()
        if user:
            user.password = hashlib.md5(password.encode()).hexdigest()
            db.session.commit()
            flash('Your password has been updated! Please login.', 'success')
            return redirect(url_for('auth.login'))
            
    return render_template('reset_password.html')
