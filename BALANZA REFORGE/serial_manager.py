#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import queue
import threading
from typing import Callable, List
from utils import ts

try:
    import serial  # type: ignore
    import serial.tools.list_ports as list_ports  # type: ignore
except Exception:
    serial = None
    list_ports = None


class SerialManager:
    def __init__(self, log_cb: Callable[[str], None]):
        self._ser = None
        self._rx_thread = None
        self._rx_queue = queue.Queue()
        self._running = False
        self.log_cb = log_cb

    @staticmethod
    def available_ports() -> List[str]:
        if list_ports is None:
            return []
        return [p.device for p in list_ports.comports()]

    def connect(self, port: str, baud: int = 9600, parity: str = 'N', stopbits: int = 1, bytesize: int = 8, timeout: float = 0.3) -> bool:
        if serial is None:
            self.log_cb(f"[{ts()}] pyserial no está instalado.")
            return False
        if self._ser and self._ser.is_open:
            self.disconnect()
        parity_map = {'N': serial.PARITY_NONE, 'E': serial.PARITY_EVEN, 'O': serial.PARITY_ODD}
        try:
            self._ser = serial.Serial(
                port=port,
                baudrate=baud,
                parity=parity_map.get(parity, serial.PARITY_NONE),
                stopbits=serial.STOPBITS_ONE if stopbits == 1 else serial.STOPBITS_TWO,
                bytesize=serial.EIGHTBITS if bytesize == 8 else serial.SEVENBITS,
                timeout=timeout,
                write_timeout=1.0,
            )
            self._running = True
            self._rx_thread = threading.Thread(target=self._reader, daemon=True)
            self._rx_thread.start()
            self.log_cb(f"[{ts()}] conectado a {port} @ {baud} bps, paridad {parity}.")
            return True
        except Exception as e:
            self.log_cb(f"[{ts()}] error conectando: {e}")
            return False

    def disconnect(self):
        self._running = False
        try:
            if self._ser and self._ser.is_open:
                self._ser.close()
                self.log_cb(f"[{ts()}] desconectado.")
        except Exception as e:
            self.log_cb(f"[{ts()}] error al desconectar: {e}")
        self._ser = None

    def _reader(self):
        if not self._ser:
            return
        while self._running and self._ser and self._ser.is_open:
            try:
                data = self._ser.read_until(b"\n")
                if data:
                    self._rx_queue.put(data)
            except Exception:
                pass

    def write(self, payload: bytes):
        if not self._ser or not self._ser.is_open:
            self.log_cb(f"[{ts()}] no conectado.")
            return
        try:
            self._ser.write(payload)
        except Exception as e:
            self.log_cb(f"[{ts()}] error enviando: {e}")

    def read_nowait(self) -> List[bytes]:
        items: List[bytes] = []
        try:
            while True:
                items.append(self._rx_queue.get_nowait())
        except queue.Empty:
            pass
        return items


