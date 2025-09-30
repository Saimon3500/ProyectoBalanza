#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from dataclasses import dataclass
from typing import Optional, List


@dataclass
class Param:
    pid: str
    nombre: str
    tipo: str = "int"  # int|float|str|bool|enum
    minimo: Optional[float] = None
    maximo: Optional[float] = None
    opciones: Optional[List[str]] = None
    categoria: str = "general"
    valor: Optional[str] = None
    descripcion: str = ""


# Un set mínimo de parámetros de ejemplo; reemplaza/expande con tu lista real
EJEMPLO_PARAMETROS: List[Param] = [
    Param("p001", "unidad de peso", "enum", opciones=["kg", "g", "lb", "oz"], categoria="básico"),
    Param("p002", "filtro digital", "int", minimo=0, maximo=9, categoria="básico"),
    Param("p003", "decimales", "int", minimo=0, maximo=4, categoria="básico"),
    Param("p010", "baudrate", "enum", opciones=["1200", "2400", "4800", "9600", "19200", "38400"], categoria="com"),
    Param("p011", "paridad", "enum", opciones=["N", "E", "O"], categoria="com"),
    Param("p100", "tara automática", "bool", categoria="funciones"),
]


@dataclass
class Producto:
    codigo: str
    nombre: str
    categoria: str
    peso_neto: float
    descripcion: str


