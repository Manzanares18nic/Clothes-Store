"""Limitador de frecuencia compartido por los endpoints públicos y de acceso."""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
