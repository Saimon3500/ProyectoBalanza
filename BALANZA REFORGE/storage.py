#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
from typing import Dict, List
from models import Producto, Param
from utils import ts


def guardar_productos(productos: Dict[str, Producto], archivo: str = "productos.json") -> None:
    try:
        data = [p.__dict__ for p in productos.values()]
        with open(archivo, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[{ts()}] Error guardando productos: {e}")


def cargar_productos(archivo: str = "productos.json") -> Dict[str, Producto]:
    productos: Dict[str, Producto] = {}
    try:
        if os.path.exists(archivo):
            with open(archivo, 'r', encoding='utf-8') as f:
                data = json.load(f)
                productos = {item['codigo']: Producto(**item) for item in data}
    except Exception as e:
        print(f"[{ts()}] Error cargando productos: {e}")
    return productos


def exportar_parametros(params: Dict[str, Param], ruta: str) -> None:
    data = {pid: p.valor for pid, p in params.items()}
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def importar_parametros(ruta: str) -> Dict[str, str]:
    with open(ruta, 'r', encoding='utf-8') as f:
        return json.load(f)


def exportar_mapa_parametros(params: Dict[str, Param], ruta: str) -> None:
    data = [p.__dict__ for p in params.values()]
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def importar_mapa_parametros(ruta: str) -> Dict[str, Param]:
    with open(ruta, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    return {item['pid']: Param(**item) for item in raw}


