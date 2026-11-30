"""
Secure Email OTP Verification Service for ScholarAI.
Integrates cryptographically secure 6-digit OTP generation, SHA-256 salted hashing,
constant-time comparison, single-use invalidation, 5-minute validity, and 60-second cooldowns.
"""
import secrets
import hashlib
import hmac
import logging
from datetime import datetime, timedelta
from typing import Tuple, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from .. import models
from .email_service import send_otp_verification_email

logger = logging.getLogger("ScholarAI.OTPService")

OTP_VALIDITY_MINUTES = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
MAX_VERIFICATION_ATTEMPTS = 5
MAX_HOURLY_REQUESTS_PER_IP = 10


def generate_secure_otp() -> str:
    """Generate a cryptographically secure 6-digit OTP string."""
    code = secrets.randbelow(900000) + 100000
    return str(code)


def hash_otp(email: str, otp: str) -> str:
    """Generate SHA-256 cryptographic digest salted with normalized recipient email."""
    salt = email.lower().strip()
    data = f"{salt}:{otp.strip()}".encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def check_resend_cooldown(db: Session, email: str) -> Tuple[bool, int]:
    """
    Check if the user must wait before requesting another OTP.
    Returns: (is_allowed, remaining_cooldown_seconds)
    """
    email_clean = email.lower().strip()
    latest_otp = (
        db.query(models.EmailOTP)
        .filter(models.EmailOTP.email == email_clean)
        .order_by(desc(models.EmailOTP.id))
        .first()
    )

    if not latest_otp or not latest_otp.created_at:
        return True, 0

    elapsed = (datetime.utcnow() - latest_otp.created_at).total_seconds()
    if elapsed < OTP_RESEND_COOLDOWN_SECONDS:
        remaining = int(OTP_RESEND_COOLDOWN_SECONDS - elapsed)
        return False, max(1, remaining)

    return True, 0


def check_rate_limit(db: Session, email: str, ip_address: Optional[str] = None) -> bool:
    """
    Prevent abuse by limiting OTP requests from the same email or IP within the last 10 minutes.
    """
    ten_minutes_ago = datetime.utcnow() - timedelta(minutes=10)
    email_clean = email.lower().strip()

    email_count = (
        db.query(models.EmailOTP)
        .filter(models.EmailOTP.email == email_clean, models.EmailOTP.created_at >= ten_minutes_ago)
        .count()
    )
    if email_count >= 5:
        logger.warning(f"[OTPService] Rate limit exceeded for email: {email_clean}")
        return False

    if ip_address:
        ip_count = (
            db.query(models.EmailOTP)
            .filter(models.EmailOTP.ip_address == ip_address, models.EmailOTP.created_at >= ten_minutes_ago)
            .count()
        )
        if ip_count >= MAX_HOURLY_REQUESTS_PER_IP:
            logger.warning(f"[OTPService] Rate limit exceeded for IP: {ip_address}")
            return False

    return True


def create_and_send_otp(
    db: Session,
    email: str,
    student_name: str = "Student",
    ip_address: Optional[str] = None
) -> Tuple[bool, str, int]:
    """
    Generates a secure 6-digit OTP, stores its cryptographic hash with a 5-minute expiry,
    and dispatches the OTP via Brevo Transactional Email.
    Returns: (success, message, cooldown_seconds)
    """
    email_clean = email.lower().strip()

    # 1. Enforce 60-second cooldown
    allowed, remaining = check_resend_cooldown(db, email_clean)
    if not allowed:
        return False, f"Please wait {remaining} seconds before requesting a new verification code.", remaining

    # 2. Enforce rate limiting
    if not check_rate_limit(db, email_clean, ip_address):
        return False, "Too many OTP requests. Please wait a few minutes before trying again.", 60

    # 3. Generate secure OTP & hash
    raw_otp = generate_secure_otp()
    otp_digest = hash_otp(email_clean, raw_otp)
    expires_at = datetime.utcnow() + timedelta(minutes=OTP_VALIDITY_MINUTES)

    # 4. Invalidate any prior active OTPs for this email to prevent multi-token replay
    db.query(models.EmailOTP).filter(
        models.EmailOTP.email == email_clean,
        models.EmailOTP.is_used == False
    ).update({"is_used": True}, synchronize_session=False)

    # 5. Persist record with hashed OTP
    otp_record = models.EmailOTP(
        email=email_clean,
        otp_hash=otp_digest,
        attempts=0,
        max_attempts=MAX_VERIFICATION_ATTEMPTS,
        is_used=False,
        expires_at=expires_at,
        created_at=datetime.utcnow(),
        ip_address=ip_address
    )
    db.add(otp_record)
    db.commit()
    db.refresh(otp_record)

    # 6. Dispatch email via Brevo API (Never log raw_otp)
    logger.info(f"[OTPService] Dispatching Brevo OTP email to {email_clean} (Expires in {OTP_VALIDITY_MINUTES}m)")
    dispatch_result = send_otp_verification_email(
        student_email=email_clean,
        otp_code=raw_otp,
        student_name=student_name
    )

    if not dispatch_result.get("success"):
        reason = dispatch_result.get("reason", "EMAIL_DELIVERY_FAILED")
        logger.error(f"[OTPService] Brevo dispatch failed for {email_clean}: {reason}")
        return False, "Unable to send verification email. Please verify your email configuration.", 0

    return True, f"A 6-digit verification code has been sent to {email_clean}. Valid for 5 minutes.", OTP_RESEND_COOLDOWN_SECONDS


def verify_otp_code(
    db: Session,
    email: str,
    candidate_otp: str
) -> Tuple[bool, str]:
    """
    Validates a submitted 6-digit OTP against the stored cryptographic hash.
    Enforces expiration, attempt limits, single-use invalidation, and constant-time comparison.
    On success: marks email as verified in both email_otps and users tables.
    Returns: (is_valid, message)
    """
    email_clean = email.lower().strip()
    candidate_clean = candidate_otp.strip()

    if len(candidate_clean) != 6 or not candidate_clean.isdigit():
        return False, "Verification code must be exactly 6 digits."

    # Look up the latest OTP for this email
    otp_record = (
        db.query(models.EmailOTP)
        .filter(models.EmailOTP.email == email_clean)
        .order_by(desc(models.EmailOTP.id))
        .first()
    )

    if not otp_record:
        return False, "No active verification code found for this email. Please request a new one."

    # Check if already used
    if otp_record.is_used:
        return False, "This verification code has already been used or invalidated. Please request a new code."

    # Check expiration
    if datetime.utcnow() > otp_record.expires_at:
        otp_record.is_used = True
        db.commit()
        return False, "This verification code has expired (valid for 5 minutes). Please request a new one."

    # Check max attempts limit
    if otp_record.attempts >= otp_record.max_attempts:
        otp_record.is_used = True
        db.commit()
        return False, "Maximum verification attempts exceeded. Please request a new verification code."

    # Compute candidate hash and compare using constant-time comparison
    candidate_hash = hash_otp(email_clean, candidate_clean)
    is_match = hmac.compare_digest(otp_record.otp_hash, candidate_hash)

    if not is_match:
        otp_record.attempts += 1
        remaining_attempts = max(0, otp_record.max_attempts - otp_record.attempts)
        if remaining_attempts == 0:
            otp_record.is_used = True
            db.commit()
            return False, "Maximum verification attempts exceeded. Please request a new code."

        db.commit()
        return False, f"Incorrect verification code. {remaining_attempts} attempt{'s' if remaining_attempts != 1 else ''} remaining."

    # Success: Mark OTP as used (single-use)
    otp_record.is_used = True

    # Mark User as email-verified
    user = db.query(models.User).filter(models.User.email == email_clean).first()
    if user:
        user.is_email_verified = True

    db.commit()
    logger.info(f"[OTPService] Successfully verified email address: {email_clean}")
    return True, "Email verified successfully! You may now log in to ScholarAI."

