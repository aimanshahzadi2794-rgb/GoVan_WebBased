"""Optional SMTP delivery for organization verification and manager activation.

No token or message body is logged. Missing configuration is a distinct result,
so callers never report a successful delivery when no provider is configured.
"""
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
import secrets
import logging
import os
import smtplib
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeliveryResult:
    status: str
    configured: bool


def _delivery_configuration(kind: str):
    link_var = {
        "organization_verification": "GOVAN_ORG_VERIFICATION_URL",
        "fleet_manager_activation": "GOVAN_MANAGER_ACTIVATION_URL",
        "password_reset": "GOVAN_DRIVER_VERIFICATION_URL",
        "guardian_enrollment": "GOVAN_DRIVER_VERIFICATION_URL",  # Both links open the public PWA.
        "driver_email_verification": "GOVAN_DRIVER_VERIFICATION_URL",
    }[kind]
    host = os.getenv("GOVAN_SMTP_HOST", "").strip()
    sender = os.getenv("GOVAN_SMTP_FROM", "").strip()
    link_base = os.getenv(link_var, "").strip()
    username = os.getenv("GOVAN_SMTP_USERNAME", "").strip()
    password = os.getenv("GOVAN_SMTP_PASSWORD", "")
    configured = bool(host and sender and link_base)
    if bool(username) != bool(password):
        configured = False
    return configured, host, sender, link_base, username, password


def email_delivery_configured(kind: str) -> bool:
    return _delivery_configuration(kind)[0]


def _token_link(base: str, reference: str, token: str, token_parameter: str = "token") -> str:
    parsed = urlsplit(base)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.update({"reference": reference, token_parameter: token})
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))


def send_action_link(
    *, kind: str, recipient: str, reference: str, token: str, contact_name: str
) -> DeliveryResult:
    configured, host, sender, link_base, username, password = _delivery_configuration(kind)
    outbox_dir = os.getenv("GOVAN_DEV_EMAIL_OUTBOX_DIR", "").strip()
    use_dev_outbox = (
        not configured and os.getenv("GOVAN_ENV", "development").strip().lower() == "development"
        and bool(outbox_dir) and bool(link_base)
    )
    if not configured and not use_dev_outbox:
        return DeliveryResult(status="not_configured", configured=False)

    if kind == "organization_verification":
        subject = "Verify your GoVan organization application email"
        intro = "Verify this email address to access updates about your organization application."
    elif kind == "fleet_manager_activation":
        subject = "Activate your GoVan Fleet Manager account"
        intro = "Set your password using this one-time activation link. The account cannot sign in before activation."
    elif kind == "password_reset":
        subject = "Reset your GoVan password"
        intro = "Use this link to choose a new password for your account."
    elif kind == "guardian_enrollment":
        subject = "Create your GoVan guardian account"
        intro = "Confirm your email and choose your password to create an independent guardian account."
    elif kind == "driver_email_verification":
        subject = "Verify your GoVan driver account"
        intro = "Verify this email address to continue driver onboarding. Verification does not approve your driver profile."
    else:
        raise ValueError("Unsupported secure email action")

    link = _token_link(link_base, reference, token, {"driver_email_verification": "driver_token", "guardian_enrollment": "guardian_token", "password_reset": "reset_token"}.get(kind, "token"))
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Hello {contact_name},\n\n{intro}\n\n{link}\n\n"
        "This link expires and can only be used once. If you did not request it, ignore this email."
    )

    if use_dev_outbox:
        try:
            target = Path(outbox_dir).expanduser()
            target.mkdir(parents=True, exist_ok=True)
            outbox_file = target / f"{kind}-{secrets.token_hex(12)}.eml"
            with outbox_file.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(f"To: {recipient}\nSubject: {subject}\n\n{message.get_content()}")
            return DeliveryResult(status="development_outbox", configured=True)
        except Exception:
            logger.warning("Development email outbox write failed; action_type=%s", kind)
            return DeliveryResult(status="failed", configured=True)

    try:
        port = int(os.getenv("GOVAN_SMTP_PORT", "587"))
        use_ssl = os.getenv("GOVAN_SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes", "on"}
        starttls = os.getenv("GOVAN_SMTP_STARTTLS", "true").strip().lower() in {"1", "true", "yes", "on"}
        smtp_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
        with smtp_class(host, port, timeout=10) as smtp:
            if not use_ssl and starttls:
                smtp.starttls()
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    except Exception:
        # Deliberately omit exception text and recipient to avoid leaking SMTP
        # credentials, activation links, tokens, or addresses into logs.
        logger.warning("Secure email delivery failed; action_type=%s", kind)
        return DeliveryResult(status="failed", configured=True)

    return DeliveryResult(status="sent", configured=True)
