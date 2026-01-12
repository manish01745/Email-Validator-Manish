import re
import dns.resolver
import smtplib
import socket
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Dict, List, Optional, Tuple, Set

# Import disposable email detector
try:
    from disposable_email_domains import blocklist
    DISPOSABLE_DOMAINS = set(blocklist)
except ImportError:
    # Fallback to manual list if library not installed (Safety Net)
    DISPOSABLE_DOMAINS = {
        'tempmail.com', 'throwawaymail.com', 'mailinator.com', 'guerrillamail.com',
        'yopmail.com', '10minutemail.com', 'sharklasers.com', 'getnada.com',
        'temp-mail.org', 'dispostable.com', 'maildrop.cc', 'trashmail.com',
        'fakeinbox.com', 'mohmal.com', 'mintemail.com', 'mailnull.com',
        'throwam.com', 'tempr.email', 'emailondeck.com', 'getairmail.com',
        'harakirimail.com', 'mytempemail.com', 'tempinbox.com', 'mailcatch.com',
        'burnermail.io', 'incognitomail.com', 'mailbox92.biz', 'spamgourmet.com',
        'anonymbox.com', 'deadaddress.com', 'mailexpire.com', 'mailforspam.com',
        'tempmail.net', 'throam.com', 'zeroe.ml', 'mailtemp.net',
        'tempmailaddress.com', 'tempmail.ninja', 'fakemailgenerator.com',
        'inboxbear.com', 'emailfake.com', 'mywrld.top', 'zetmail.com',
        'dubokutv.com', 'emlhub.com', 'emlpro.com', 'emltmp.com', 'tmail.ws',
        'tmpmail.org', 'tmpmail.net', 'tmpnator.live', 'tmpeml.info', 'tmpbox.net',
        'guerrillamailblock.com', 'grr.la', 'spam4.me', 'trbvm.com', 'vomoto.com',
        'dropmail.me', 'fakemail.net', 'throwaway.email', 'discard.email', 'mailsac.com'
    }

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==============================================================
# GLOBAL SCALABILITY CONFIG
# ==============================================================
# Single ThreadPool shared across the entire application.
# Lowered to 50 for System Stability on Windows.
GLOBAL_EXECUTOR = ThreadPoolExecutor(max_workers=50)

class EmailValidator:
    """
    Advanced Production-grade Email Validator 
    With Global Shared ThreadPool for High Scalability
    """
    
    def __init__(self, timeout: int = 10):
        # Use Global Executor
        self.timeout = timeout
        self.executor = GLOBAL_EXECUTOR
        
        # Use library-based disposable detection (10,000+ domains)
        self.disposable_domains = DISPOSABLE_DOMAINS
        
        self.role_prefixes = {
            'admin', 'info', 'support', 'sales', 'contact', 'help', 'webmaster',
            'jobs', 'careers', 'marketing', 'noreply', 'no-reply', 'donotreply',
            'billing', 'hr', 'finance', 'accounts', 'legal', 'privacy', 'security',
            'postmaster', 'hostmaster', 'abuse', 'spam', 'service', 'team',
            'hello', 'welcome', 'feedback', 'enquiry', 'inquiry', 'press'
        }
        
        self.email_regex = re.compile(
            r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@'
            r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
            r'(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
        )
        
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = 5.0
        self.resolver.lifetime = 5.0 
        self.resolver.nameservers = ['8.8.8.8', '8.8.4.4', '1.1.1.1'] 
        
        self.test_email = 'verify@validator.local'

    def _normalize(self, email: str) -> Optional[str]:
        if not email or not isinstance(email, str):
            return None
        return email.strip().lower()

    @lru_cache(maxsize=8192)
    def _check_mx_records(self, domain: str) -> Tuple[Optional[List[str]], bool]:
        """Check MX records for domain with caching"""
        try:
            mx_records = self.resolver.resolve(domain, 'MX')
            if not mx_records:
                return None, False
            
            mx_hosts = [
                str(record.exchange).rstrip('.').lower()
                for record in sorted(mx_records, key=lambda r: r.preference)
            ]
            return mx_hosts, True
        except:
            return None, False

    def _is_trusted_provider(self, mx_host: str) -> bool:
        """
        Detect if MX belongs to a major provider that blocks residential IPs
        """
        mx_lower = mx_host.lower()
        trusted_patterns = [
            'google', 'gmail', 'googlemail', 'aspmx', 
            'outlook', 'microsoft', 'hotmail', 'protection.outlook',
            'yahoo', 'yahoodns', 'icloud', 'apple', 'me.com', 
            'protonmail', 'proton', 'zoho', 'zohomail',
            'pphosted', 'proofpoint', 'mimecast', 'barracuda', 'sendgrid'
        ]
        return any(pattern in mx_lower for pattern in trusted_patterns)

    def _smtp_verify(self, mx_host: str, email: str, timeout: int = 5) -> Tuple[str, str]:
        """Perform SMTP verification"""
        try:
            server = smtplib.SMTP(timeout=timeout)
            server.set_debuglevel(0)
            
            try:
                # 1. Connect
                code, _ = server.connect(mx_host, 25)
                if code != 220:
                    return 'error', f'smtp_connect_failed_{code}'
                
                # 2. HELO
                code, _ = server.ehlo(socket.getfqdn())
                if code != 250:
                    server.helo(socket.getfqdn())
                
                # 3. MAIL FROM
                code, _ = server.mail(self.test_email)
                if code != 250:
                    return 'error', f'smtp_mail_failed_{code}'
                
                # 4. RCPT TO
                code, _ = server.rcpt(email)
                
                # Interpret
                if code == 250: return 'valid', 'mailbox_exists'
                if code == 251: return 'valid', 'user_forwarded'
                if code == 550: return 'invalid', 'mailbox_not_found'
                if code == 551: return 'invalid', 'user_not_local'
                if code == 552: return 'invalid', 'storage_exceeded'
                if code == 553: return 'invalid', 'mailbox_name_invalid'
                if code == 554: return 'invalid', 'transaction_failed'
                
                return 'unknown', f'smtp_code_{code}'
                    
            finally:
                try: server.quit() 
                except: pass
                    
        except socket.timeout: return 'timeout', 'smtp_timeout'
        except Exception: return 'error', 'smtp_exception'

    def validate(self, email: str) -> Dict:
        """Production-grade validation with minimal response."""
        start_time = time.time()
        
        email_clean = self._normalize(email)
        
        # Internal state tracking (not exposed in API)
        internal_checks = {
            "syntax": False, "domain": False, "mx": False, "smtp": False,
            "disposable": False, "catch_all": False, "role_based": False
        }
        final_status = "undeliverable"
        internal_reason = None

        # 1. Syntax Check (Fail Fast)
        if not email_clean or not self.email_regex.match(email_clean):
            internal_reason = "invalid_syntax"
            logger.info(f"Validated {email_clean or email}: undeliverable (syntax) [{int((time.time()-start_time)*1000)}ms]")
            return {
                "email": email_clean or email,
                "final_status": "undeliverable",
                "status": "INVALID",  # Internal compatibility
                "checks": internal_checks,
                "reason": internal_reason
            }
        
        internal_checks['syntax'] = True
        
        try:
            local, domain = email_clean.rsplit('@', 1)
        except:
            internal_reason = "parse_error"
            logger.info(f"Validated {email_clean}: undeliverable (parse) [{int((time.time()-start_time)*1000)}ms]")
            return {
                "email": email_clean,
                "final_status": "undeliverable",
                "status": "INVALID",
                "checks": internal_checks,
                "reason": internal_reason
            }

        # 2. Disposable Check (Fail Fast)
        if domain in self.disposable_domains:
            internal_checks['domain'] = True
            internal_checks['disposable'] = True
            internal_reason = "disposable_domain"
            logger.info(f"Validated {email_clean}: undeliverable (disposable) [{int((time.time()-start_time)*1000)}ms]")
            return {
                "email": email_clean,
                "final_status": "undeliverable",
                "status": "RISKY",
                "checks": internal_checks,
                "reason": internal_reason
            }

        # 3. Role-Based Detection
        is_role_based = local in self.role_prefixes
        if is_role_based:
            internal_checks['role_based'] = True

        # 4. DNS/MX Check (Fail Fast)
        internal_checks['domain'] = True
        mx_hosts, mx_success = self._check_mx_records(domain)
        
        if not mx_success or not mx_hosts:
            internal_reason = "no_mx_records"
            logger.info(f"Validated {email_clean}: undeliverable (no MX) [{int((time.time()-start_time)*1000)}ms]")
            return {
                "email": email_clean,
                "final_status": "undeliverable",
                "status": "INVALID",
                "checks": internal_checks,
                "reason": internal_reason
            }
        
        internal_checks['mx'] = True

        # 5. SMTP Verification
        primary_mx = mx_hosts[0]
        is_trusted = self._is_trusted_provider(primary_mx)
        # Fast timeout for speed (3s instead of 5s)
        current_timeout = 3.0 if is_trusted else 5.0
        
        smtp_status, smtp_reason = self._smtp_verify(primary_mx, email_clean, current_timeout)
        
        # ─────────────────────────────────────────────────────────
        # FINAL STATUS MAPPING (Production-Grade)
        # ─────────────────────────────────────────────────────────
        
        if smtp_status == 'valid':
            internal_checks['smtp'] = True
            final_status = "deliverable"
            internal_reason = "mailbox_confirmed"
            db_status = "VALID"
        
        elif smtp_status == 'invalid':
            final_status = "undeliverable"
            internal_reason = smtp_reason
            db_status = "INVALID"
            
        # Trusted Provider Override (Google/Outlook often block verification)
        elif smtp_status in ['timeout', 'error'] and is_trusted:
            internal_checks['smtp'] = True
            final_status = "deliverable"
            internal_reason = "trusted_provider"
            db_status = "VALID"
            
        # Catch-all, Greylisting, Unknown SMTP responses
        else:
            final_status = "risky"
            internal_reason = smtp_reason
            db_status = "RISKY"

        elapsed_ms = int((time.time() - start_time) * 1000)
        logger.info(f"Validated {email_clean}: {final_status} ({internal_reason}) [{elapsed_ms}ms]")
        
        # Calculate Score
        score = 0
        if db_status == "VALID":
            score = 100
        elif db_status == "RISKY":
            score = 50
        else:
            score = 10
            
        return {
            "email": email_clean,
            "final_status": final_status,
            "status": db_status,  # For internal DB compatibility
            "checks": internal_checks,
            "reason": internal_reason,
            "score": score
        }

    def validate_bulk(self, emails):
        """Uses GLOBAL_EXECUTOR to prevent thread explosion"""
        # Safe Global Execution
        return list(self.executor.map(self.validate, emails))
