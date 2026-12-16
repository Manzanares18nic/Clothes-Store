"""Valores de respaldo y semilla inicial para configuración y FAQ."""

from typing import Any

TALLAS_VALIDAS = ("S", "M", "L", "XL")
SEXOS_VALIDOS = ("mujer", "hombre", "niño", "niña", "unisex")
ESTADOS_PRENDA = ("disponible", "apartada", "vendida")
ESTADOS_APARTADO = (
    "pendiente",
    "confirmada",
    "recogida",
    "vencida",
    "cancelada",
    "no_llego",
)
ORIGENES_APARTADO = ("wa", "qr", "directo", "desconocido")
TIPOS_EVENTO_PUBLICO = ("ver_prenda", "pedir_whatsapp", "faq_abierta")
ORIGENES_EVENTO_PUBLICO = ("wa", "qr", "directo")

DEFAULT_HORARIO: dict[str, dict[str, str]] = {
    "lunes": {"abre": "08:00", "cierra": "21:30"},
    "martes": {"abre": "08:00", "cierra": "21:30"},
    "miercoles": {"abre": "08:00", "cierra": "21:30"},
    "jueves": {"abre": "08:00", "cierra": "21:30"},
    "viernes": {"abre": "08:00", "cierra": "21:30"},
    "sabado": {"abre": "08:00", "cierra": "21:30"},
    "domingo": {"abre": "10:00", "cierra": "21:00"},
}

DEFAULT_CONFIG: dict[str, Any] = {
    "apartado_horas": 4,
    "horario": DEFAULT_HORARIO,
    "anticipo_requerido_general": False,
    "texto_politica_devoluciones": (
        "Solo si tiene un defecto. Revisamos la prenda dentro de 48 horas, sin uso."
    ),
    "telefono_whatsapp": "50586352230",
    "direccion": (
        "Del colegio El Buen Pastor, 75 varas al norte, Villa Holanda, Masaya, Nicaragua"
    ),
}

DEFAULT_FAQS: list[dict[str, Any]] = [
    {
        "id": "00000000-0000-4000-8000-000000000001",
        "orden": 1,
        "pregunta": "¿Cuánto cuesta una prenda?",
        "respuesta": (
            "El precio de cada prenda aparece en el catálogo, en córdobas. "
            "Si tenés dudas sobre alguna, escribinos por WhatsApp."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000002",
        "orden": 2,
        "pregunta": "¿Tienen esta prenda en otra talla?",
        "respuesta": (
            "Cada prenda aparece con su talla. Si buscás otra talla, "
            "escribinos por WhatsApp y te avisamos si llegó."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000003",
        "orden": 3,
        "pregunta": "¿Cómo funciona el apartado?",
        "respuesta": (
            "Si te interesa una prenda, escribinos por WhatsApp. Confirmamos que siga "
            "disponible y la apartamos a tu nombre por 4 horas. Si no llegás en ese tiempo, "
            "la prenda vuelve a estar disponible para otra persona. El plazo no pasa la hora "
            "de cierre del local. Algunos clientes pueden "
            "necesitar dejar un anticipo; si es tu caso, te lo indicamos al confirmar."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000004",
        "orden": 4,
        "pregunta": "¿Cómo recojo mi apartado?",
        "respuesta": (
            "Llegás a la pulpería dentro del plazo, decís tu nombre y te entregamos "
            "la prenda al pagar en efectivo."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000005",
        "orden": 5,
        "pregunta": "¿A qué hora abren?",
        "respuesta": (
            "De lunes a sábado, de 8:00 a. m. a 9:30 p. m. "
            "Los domingos, de 10:00 a. m. a 9:00 p. m."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000006",
        "orden": 6,
        "pregunta": "¿Hacen envíos a domicilio?",
        "respuesta": "No. Todo se recoge en el local.",
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000007",
        "orden": 7,
        "pregunta": "¿Cómo se paga?",
        "respuesta": (
            "Se paga en efectivo. Si el apartado requiere anticipo, se abona el 50% "
            "al confirmarlo y el resto al recoger la prenda."
        ),
        "activa": True,
    },
    {
        "id": "00000000-0000-4000-8000-000000000008",
        "orden": 8,
        "pregunta": "¿Puedo devolver una prenda?",
        "respuesta": "Solo si tiene un defecto. Revisamos la prenda dentro de 48 horas, sin uso.",
        "activa": False,
    },
    {
        "id": "00000000-0000-4000-8000-000000000009",
        "orden": 9,
        "pregunta": "¿Dónde están ubicados?",
        "respuesta": "Estamos del colegio El Buen Pastor, 75 varas al norte, en Villa Holanda, Masaya.",
        "activa": True,
    },
]
