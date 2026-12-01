"""Optional SMTP delivery for organization verification and manager activation.

No token or message body is logged. Missing configuration is a distinct result,
so callers never report a successful delivery when no provider is configured.
"""
from dataclasses import dataclass
from email.message import EmailMessage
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


def _token_link(base: str, reference: str, token: str) -> str:
    parsed = urlsplit(base)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.update({"reference": reference, "token": token})
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))


def send_action_link(
    *, kind: str, recipient: str, reference: str, token: str, contact_name: str
) -> DeliveryResult:
    configured, host, sender, link_base, username, password = _delivery_configuration(kind)
    if not configured:
        return DeliveryResult(status="not_configured", configured=False)

    if kind == "organization_verification":
        subject = "Verify your GoVan organization application email"
        intro = "Verify this email address to access updates about your organization application."
    elif kind == "fleet_manager_activation":
        subject = "Activate your GoVan Fleet Manager account"
        intro = "Set your password using this one-time activation link. The account cannot sign in before activation."
    else:
        raise ValueError("Unsupported secure email action")

    link = _token_link(link_base, reference, token)
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Hello {contact_name},\n\n{intro}\n\n{link}\n\n"
        "This link expires and can only be used once. If you did not request it, ignore this email."
    )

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
