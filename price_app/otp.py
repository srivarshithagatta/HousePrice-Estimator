
# import secrets
# from datetime import timedelta

# from django.conf import settings
# from django.contrib.auth.hashers import make_password, check_password
# from django.core.mail import send_mail
# from django.utils import timezone

# from .models import EmailOTP


# OTP_EXPIRY_MINUTES = 5
# OTP_RESEND_SECONDS = 60
# MAX_OTP_ATTEMPTS = 5


# def generate_otp():
#     return f"{secrets.randbelow(1000000):06d}"


# def send_otp_email(user, email, purpose):

#     email = email.strip().lower()
#     now = timezone.now()

#     latest_otp = EmailOTP.objects.filter(
#         email=email,
#         purpose=purpose,
#         verified=False
#     ).order_by('-created_at').first()

#     if latest_otp:
#         elapsed = (now - latest_otp.last_sent_at).total_seconds()

#         if elapsed < OTP_RESEND_SECONDS:
#             remaining = int(OTP_RESEND_SECONDS - elapsed)
#             raise ValueError(
#                 f"Please wait {remaining} seconds before requesting another OTP."
#             )

#     otp = generate_otp()

#     EmailOTP.objects.filter(
#         email=email,
#         purpose=purpose,
#         verified=False
#     ).delete()

#     otp_record = EmailOTP.objects.create(
#         user=user,
#         email=email,
#         purpose=purpose,
#         otp_hash=make_password(otp),
#         expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
#         last_sent_at=now
#     )

#     try:
#         send_mail(
#             subject="House Price Predictor - Email Verification",
#             message=(
#                 f"Your verification code is {otp}.\n\n"
#                 f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
#                 "Do not share this code with anyone."
#             ),
#             from_email=settings.DEFAULT_FROM_EMAIL,
#             recipient_list=[email],
#             fail_silently=False
#         )

#     except Exception:
#         otp_record.delete()
#         raise

#     return otp_record


# def verify_otp(email, purpose, entered_otp):

#     email = email.strip().lower()

#     otp_record = EmailOTP.objects.filter(
#         email=email,
#         purpose=purpose,
#         verified=False
#     ).order_by('-created_at').first()

#     if not otp_record:
#         return False, "No active OTP found. Please request a new OTP."

#     if otp_record.expires_at <= timezone.now():
#         otp_record.delete()
#         return False, "OTP expired. Please request a new OTP."

#     if otp_record.attempts >= MAX_OTP_ATTEMPTS:
#         otp_record.delete()
#         return False, "Maximum attempts exceeded. Request a new OTP."

#     if not check_password(entered_otp, otp_record.otp_hash):
#         otp_record.attempts += 1
#         otp_record.save(update_fields=['attempts'])

#         remaining = MAX_OTP_ATTEMPTS - otp_record.attempts

#         return False, f"Incorrect OTP. {remaining} attempts remaining."

#     otp_record.verified = True
#     otp_record.save(update_fields=['verified'])

#     return True, "Email verified successfully."

import secrets
import requests
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone

from .models import EmailOTP


OTP_EXPIRY_MINUTES = 5
OTP_RESEND_SECONDS = 60
MAX_OTP_ATTEMPTS = 5


def generate_otp():
    return f"{secrets.randbelow(1000000):06d}"


def send_otp_email(user, email, purpose):

    email = email.strip().lower()
    now = timezone.now()

    latest_otp = EmailOTP.objects.filter(
        email=email,
        purpose=purpose,
        verified=False
    ).order_by('-created_at').first()

    if latest_otp:
        elapsed = (now - latest_otp.last_sent_at).total_seconds()

        if elapsed < OTP_RESEND_SECONDS:
            remaining = int(OTP_RESEND_SECONDS - elapsed)
            raise ValueError(
                f"Please wait {remaining} seconds before requesting another OTP."
            )

    otp = generate_otp()

    EmailOTP.objects.filter(
        email=email,
        purpose=purpose,
        verified=False
    ).delete()

    otp_record = EmailOTP.objects.create(
        user=user,
        email=email,
        purpose=purpose,
        otp_hash=make_password(otp),
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
        last_sent_at=now
    )

    try:
        api_key = settings.BREVO_API_KEY
        sender_email = settings.BREVO_SENDER_EMAIL

        if not api_key or not sender_email:
            raise ValueError("Brevo email configuration is missing.")

        url = "https://api.brevo.com/v3/smtp/email"

        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        }

        payload = {
            "sender": {
                "name": "House Price Estimator",
                "email": sender_email
            },
            "to": [
                {"email": email}
            ],
            "subject": "House Price Predictor - Email Verification",
            "textContent": (
                f"Your verification code is {otp}.\n\n"
                f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
                "Do not share this code with anyone."
            )
        }

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=20
        )

        response.raise_for_status()
        print("BREVO STATUS:", response.status_code)
        print("BREVO RESPONSE:", response.text)

    except Exception as e:
        print("BREVO EMAIL ERROR:", repr(e))
        otp_record.delete()
        raise

    return otp_record


def verify_otp(email, purpose, entered_otp):

    email = email.strip().lower()

    otp_record = EmailOTP.objects.filter(
        email=email,
        purpose=purpose,
        verified=False
    ).order_by('-created_at').first()

    if not otp_record:
        return False, "No active OTP found. Please request a new OTP."

    if otp_record.expires_at <= timezone.now():
        otp_record.delete()
        return False, "OTP expired. Please request a new OTP."

    if otp_record.attempts >= MAX_OTP_ATTEMPTS:
        otp_record.delete()
        return False, "Maximum attempts exceeded. Request a new OTP."

    if not check_password(entered_otp, otp_record.otp_hash):
        otp_record.attempts += 1
        otp_record.save(update_fields=['attempts'])

        remaining = MAX_OTP_ATTEMPTS - otp_record.attempts

        return False, f"Incorrect OTP. {remaining} attempts remaining."

    otp_record.verified = True
    otp_record.save(update_fields=['verified'])

    return True, "Email verified successfully."
