"""Envío de correos de recuperación mediante Gmail SMTP."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)


def construir_enlace_recuperacion(token: str) -> str:
    """Arma el enlace de un solo uso que recibe la administradora."""
    base = settings.app_base_url.rstrip("/")
    return f"{base}/admin/restablecer?token={token}"


def construir_correo_recuperacion(destino: str, enlace: str) -> EmailMessage:
    """Construye el mensaje de recuperación sin depender del servidor SMTP."""
    remitente = settings.smtp_from or settings.smtp_user or "no-reply@localhost"
    mensaje = EmailMessage()
    mensaje["Subject"] = "Recuperar contraseña - Pulpería Ciber Villa Holanda"
    mensaje["From"] = remitente
    mensaje["To"] = destino
    mensaje.set_content(
        "Hola,\n\n"
        "Recibimos una solicitud para restablecer la contraseña del panel de "
        "Pulpería Ciber Villa Holanda.\n\n"
        f"Abrí este enlace para crear una contraseña nueva:\n{enlace}\n\n"
        f"El enlace vence en {settings.recovery_token_minutes} minutos y solo "
        "se puede usar una vez.\n\n"
        "Si no pediste este cambio, ignorá este correo. Tu contraseña actual "
        "sigue funcionando.\n\n"
        "Pulpería Ciber Villa Holanda"
    )
    return mensaje


def enviar_correo_recuperacion(destino: str, token: str) -> bool:
    """Envía el enlace por Gmail SMTP. Devuelve False si el correo no está configurado."""
    enlace = construir_enlace_recuperacion(token)
    mensaje = construir_correo_recuperacion(destino, enlace)

    if not settings.smtp_user or not settings.smtp_password:
        logger.warning(
            "SMTP sin configurar: no se envió el correo de recuperación a %s",
            destino,
        )
        return False

    try:
        with smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=20
        ) as servidor:
            servidor.starttls()
            servidor.login(settings.smtp_user, settings.smtp_password)
            servidor.send_message(mensaje)
    except (OSError, smtplib.SMTPException):
        logger.exception("No se pudo enviar el correo de recuperación")
        return False

    return True
