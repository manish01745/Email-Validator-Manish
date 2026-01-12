from flask import Blueprint, jsonify, request
from app.models import db, User, ApiLog
from app.services.validator import EmailValidator
import traceback

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')
validator = EmailValidator()

@api_bp.route('/validate', methods=['GET', 'POST'])
def api_validate():
    """
    Production API Endpoint for Email Validation
    
    Methods: GET, POST
    
    Parameters:
        - api_key (required): Your API key
        - email (required): Email address to validate
    
    Returns:
        JSON response with validation results
    """
    try:
        # Support both GET and POST
        if request.method == 'POST':
            data = request.get_json() or {}
            api_key = data.get('api_key') or request.args.get('api_key')
            email = data.get('email') or request.args.get('email')
        else:
            api_key = request.args.get('api_key')
            email = request.args.get('email')
        
        # Validate API Key
        if not api_key:
            return jsonify({
                "success": False,
                "error": "Missing api_key parameter",
                "message": "API key is required for authentication"
            }), 401
        
        # Validate Email Parameter
        if not email:
            return jsonify({
                "success": False,
                "error": "Missing email parameter",
                "message": "Email address is required"
            }), 400
        
        # Check API Key
        user = User.query.filter_by(api_key=api_key).first()
        if not user:
            return jsonify({
                "success": False,
                "error": "Invalid API Key",
                "message": "The provided API key is not valid"
            }), 403
        
        # Check Account Status
        if not user.is_active:
            return jsonify({
                "success": False,
                "error": "Account Deactivated",
                "message": "Your account has been deactivated. Please contact support."
            }), 403
        
        # Execute Email Validation
        result = validator.validate(email)
        
        # Log API Call
        try:
            log = ApiLog(
                user_id=user.id,
                email_checked=result.get('email', email),
                status=result.get('status', 'UNKNOWN'),
                checks=result
            )
            db.session.add(log)
            
            # Update user stats
            user.total_validations += 1
            db.session.commit()
        except Exception as log_error:
            # Don't fail the request if logging fails
            db.session.rollback()
            print(f"[API] Logging error: {log_error}")
        
        # Return Success Response
        return jsonify({
            "success": True,
            "data": {
                "email": result.get('email'),
                "status": result.get('final_status'),  # deliverable/undeliverable/risky
                "validation_status": result.get('status'),  # VALID/INVALID/RISKY
                "reason": result.get('reason'),
                "score": result.get('score', 0),
                "checks": {
                    "syntax": result.get('checks', {}).get('syntax', False),
                    "domain": result.get('checks', {}).get('domain', False),
                    "mx_records": result.get('checks', {}).get('mx', False),
                    "smtp": result.get('checks', {}).get('smtp', False),
                    "disposable": result.get('checks', {}).get('disposable', False),
                    "role_based": result.get('checks', {}).get('role_based', False)
                }
            }
        }), 200
        
    except Exception as e:
        # Log unexpected errors
        error_trace = traceback.format_exc()
        print(f"[API] Unexpected error: {e}")
        print(error_trace)
        
        return jsonify({
            "success": False,
            "error": "Internal Server Error",
            "message": "An unexpected error occurred during validation"
        }), 500


@api_bp.route('/health', methods=['GET'])
def api_health():
    """Health check endpoint"""
    return jsonify({
        "success": True,
        "status": "healthy",
        "service": "Email Validator API",
        "version": "1.0"
    }), 200
