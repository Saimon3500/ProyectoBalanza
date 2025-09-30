#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Tuple


class BaseProtocol:
    """Interfaz simple para adaptar protocolos"""

    def build_read_param(self, pid: str) -> bytes:
        raise NotImplementedError

    def build_write_param(self, pid: str, value: str) -> bytes:
        raise NotImplementedError

    def build_zero(self) -> bytes:
        return b"ZERO\r\n"

    def build_span(self, valor_ref: float) -> bytes:
        return f"SPAN {valor_ref}\r\n".encode()

    def build_read_weight(self) -> bytes:
        return b"W?\r\n"

    def parse_line(self, raw: bytes) -> Tuple[str, str]:
        """Devuelve (tipo, contenido). Tipos: 'param','ok','err','peso','info'"""
        try:
            s = raw.decode(errors='ignore').strip()
        except Exception:
            return ("", "")
        if not s:
            return ("", "")
        if s.lower().startswith("err"):
            return ("err", s)
        if s.lower() == "ok":
            return ("ok", s)
        if s.lower().startswith("w="):
            return ("peso", s[2:])
        if "=" in s and s[0].lower() == 'p':
            return ("param", s)
        return ("info", s)


class EGTAsciiDemoProtocol(BaseProtocol):
    """Demostración: comandos tipo 'p001?' y 'p001=valor' finalizados con CRLF"""

    def build_read_param(self, pid: str) -> bytes:
        return f"{pid}?\r\n".encode()

    def build_write_param(self, pid: str, value: str) -> bytes:
        return f"{pid}={value}\r\n".encode()


