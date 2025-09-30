#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Punto de entrada de la aplicación.
Módulos: utils, models, serial_manager, protocols, storage, ui_app
"""

from ui_app import create_app


def main():
    app = create_app()
    app.mainloop()


if __name__ == "__main__":
    main()


