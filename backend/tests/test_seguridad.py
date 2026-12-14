from app.servicios import seguridad
from app.servicios.correo import (
    construir_correo_recuperacion,
    construir_enlace_recuperacion,
)


def test_hash_y_verificacion_de_password() -> None:
    """El hash Argon2id valida la contraseña correcta y rechaza la incorrecta."""
    hash_generado = seguridad.hash_password("clave-segura-123")

    assert hash_generado.startswith("$argon2id$")
    assert hash_generado != "clave-segura-123"
    assert seguridad.verify_password(hash_generado, "clave-segura-123") is True
    assert seguridad.verify_password(hash_generado, "otra-clave") is False
    assert seguridad.verify_password("hash-invalido", "clave-segura-123") is False


def test_tokens_son_aleatorios_y_se_guardan_hasheados() -> None:
    """Los tokens en claro nunca se almacenan: solo su SHA-256."""
    token_uno = seguridad.generar_token()
    token_dos = seguridad.generar_token()
    hash_uno = seguridad.hash_token(token_uno)

    assert token_uno != token_dos
    assert len(token_uno) >= 32
    assert len(hash_uno) == 64
    assert hash_uno != token_uno
    assert hash_uno == seguridad.hash_token(token_uno)


def test_enlace_de_recuperacion_incluye_token() -> None:
    """El enlace apunta al panel y lleva el token como parámetro."""
    enlace = construir_enlace_recuperacion("token-de-prueba")

    assert enlace.startswith("http")
    assert "/admin/restablecer?token=token-de-prueba" in enlace


def test_correo_de_recuperacion_tiene_destinatario_y_enlace() -> None:
    """El mensaje contiene lo necesario para que la administradora continúe."""
    enlace = construir_enlace_recuperacion("abc123")
    mensaje = construir_correo_recuperacion("admin@example.com", enlace)
    cuerpo = mensaje.get_content()

    assert mensaje["To"] == "admin@example.com"
    assert "Recuperar contraseña" in mensaje["Subject"]
    assert enlace in cuerpo
    assert "solo se puede usar una vez" in cuerpo
