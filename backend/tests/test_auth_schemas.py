import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RecuperarRequest, RestablecerRequest


def test_login_normaliza_correo() -> None:
    datos = LoginRequest(correo="  Admin@Example.COM ", password="clave")

    assert datos.correo == "admin@example.com"


@pytest.mark.parametrize(
    "correo",
    ["sin-arroba", "a@b", "a@@b.com", "@example.com", "a@.com", "a@b."],
)
def test_correos_invalidos_se_rechazan(correo: str) -> None:
    with pytest.raises(ValidationError):
        RecuperarRequest(correo=correo)


def test_password_corta_de_restablecimiento_se_rechaza() -> None:
    with pytest.raises(ValidationError):
        RestablecerRequest(token="x" * 20, password="corta")
