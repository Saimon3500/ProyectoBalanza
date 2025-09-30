#!/usr/bin/env python3

# # -*- coding: utf-8 -*-

import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict

from utils import safe_int, ts
from models import Param, EJEMPLO_PARAMETROS, Producto
from serial_manager import SerialManager
from protocols import BaseProtocol, EGTAsciiDemoProtocol
from storage import (
    guardar_productos,
    cargar_productos,
    exportar_parametros,
    importar_parametros,
    exportar_mapa_parametros,
    importar_mapa_parametros,
)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("configurador egt")
        self.geometry("1100x700")
        self.minsize(950, 600)

        self.protocol_engine: BaseProtocol = EGTAsciiDemoProtocol()
        self.serial_mgr = SerialManager(self._log)
        self.after(100, self._poll_serial)

        self.params: Dict[str, Param] = {p.pid: p for p in EJEMPLO_PARAMETROS}

        # Inicializar productos
        self.productos: Dict[str, Producto] = cargar_productos()

        self._build_ui()

    # ---------- ui ----------
    def _build_ui(self):
        # barra superior conexión
        top = ttk.Frame(self)
        top.pack(fill=tk.X, padx=10, pady=8)

        ttk.Label(top, text="puerto:").pack(side=tk.LEFT)
        self.cbo_port = ttk.Combobox(top, width=12, values=self._refresh_ports())
        self.cbo_port.pack(side=tk.LEFT, padx=5)

        ttk.Label(top, text="baud:").pack(side=tk.LEFT)
        self.cbo_baud = ttk.Combobox(top, width=8, values=["1200","2400","4800","9600","19200","38400","57600","115200"])
        self.cbo_baud.set("9600")
        self.cbo_baud.pack(side=tk.LEFT, padx=5)

        ttk.Label(top, text="paridad:").pack(side=tk.LEFT)
        self.cbo_par = ttk.Combobox(top, width=4, values=["N","E","O"]) ; self.cbo_par.set("N")
        self.cbo_par.pack(side=tk.LEFT, padx=5)

        ttk.Label(top, text="stop bits:").pack(side=tk.LEFT)
        self.cbo_stop = ttk.Combobox(top, width=4, values=["1","2"]) ; self.cbo_stop.set("1")
        self.cbo_stop.pack(side=tk.LEFT, padx=5)

        self.btn_conn = ttk.Button(top, text="conectar", command=self._on_connect)
        self.btn_conn.pack(side=tk.LEFT, padx=8)
        ttk.Button(top, text="refrescar puertos", command=self._on_refresh_ports).pack(side=tk.LEFT)

        self.status_var = tk.StringVar(value="listo.")
        ttk.Label(top, textvariable=self.status_var, foreground="#444").pack(side=tk.RIGHT)

        # pestañas
        nb = ttk.Notebook(self)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,10))

        self.tab_monitor = ttk.Frame(nb)
        self.tab_params = ttk.Frame(nb)
        self.tab_cal = ttk.Frame(nb)
        self.tab_backup = ttk.Frame(nb)
        self.tab_console = ttk.Frame(nb)
        self.tab_productos = ttk.Frame(nb)

        nb.add(self.tab_monitor, text="monitor")
        nb.add(self.tab_params, text="parámetros")
        nb.add(self.tab_cal, text="calibración")
        nb.add(self.tab_backup, text="backup/restore")
        nb.add(self.tab_console, text="terminal")
        nb.add(self.tab_productos, text="Productos")

        self._build_monitor()
        self._build_params()
        self._build_cal()
        self._build_backup()
        self._build_console()
        self._build_productos()

        # log inferior
        frm_log = ttk.Frame(self)
        frm_log.pack(fill=tk.BOTH, expand=False, padx=10, pady=(0,10))
        ttk.Label(frm_log, text="log").pack(anchor=tk.W)
        self.txt_log = tk.Text(frm_log, height=8)
        self.txt_log.pack(fill=tk.BOTH, expand=True)

    def _build_monitor(self):
        frm = self.tab_monitor
        big = ttk.Label(frm, text="—.—", font=("Consolas", 48))
        big.pack(pady=20)
        self.lbl_weight = big

        controls = ttk.Frame(frm)
        controls.pack(pady=10)
        ttk.Button(controls, text="leer peso", command=self._read_weight).grid(row=0, column=0, padx=5)
        ttk.Button(controls, text="cero", command=self._do_zero).grid(row=0, column=1, padx=5)

    def _build_params(self):
        frm = self.tab_params
        left = ttk.Frame(frm)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0,10), pady=5)

        ttk.Label(left, text="buscar:").pack(anchor=tk.W)
        self.var_search = tk.StringVar()
        ent = ttk.Entry(left, textvariable=self.var_search)
        ent.pack(fill=tk.X)
        ent.bind('<KeyRelease>', lambda e: self._filter_params())

        self.tree = ttk.Treeview(left, columns=("pid","valor"), show='headings', height=22)
        self.tree.heading("pid", text="id")
        self.tree.heading("valor", text="valor")
        self.tree.column("pid", width=80)
        self.tree.column("valor", width=100)
        self.tree.pack(fill=tk.BOTH, expand=True, pady=5)
        self.tree.bind('<<TreeviewSelect>>', self._on_param_select)

        btns = ttk.Frame(left)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="leer seleccionado", command=self._read_selected).pack(side=tk.LEFT, padx=3)
        ttk.Button(btns, text="escribir seleccionado", command=self._write_selected).pack(side=tk.LEFT, padx=3)
        ttk.Button(btns, text="leer todo", command=self._read_all).pack(side=tk.LEFT, padx=3)

        # panel detalle
        right = ttk.LabelFrame(frm, text="detalle")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=5)

        self.det_vars: Dict[str, tk.Variable] = {
            "pid": tk.StringVar(),
            "nombre": tk.StringVar(),
            "tipo": tk.StringVar(),
            "categoria": tk.StringVar(),
            "valor": tk.StringVar(),
            "descripcion": tk.StringVar(),
        }

        grid = ttk.Frame(right)
        grid.pack(fill=tk.X, padx=10, pady=10)

        r = 0
        for label, key in [("id", "pid"),("nombre","nombre"),("tipo","tipo"),("categoría","categoria"),("valor","valor")]:
            ttk.Label(grid, text=f"{label}:").grid(row=r, column=0, sticky=tk.W, pady=3)
            ttk.Entry(grid, textvariable=self.det_vars[key]).grid(row=r, column=1, sticky=tk.EW, pady=3)
            r += 1
        grid.columnconfigure(1, weight=1)

        ttk.Label(right, text="descripción:").pack(anchor=tk.W, padx=10)
        self.txt_desc = tk.Text(right, height=6)
        self.txt_desc.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,10))

        self._reload_tree()

    def _build_cal(self):
        frm = ttk.Frame(self.tab_cal)
        frm.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(frm, text="valor de referencia (span):").grid(row=0, column=0, sticky=tk.W)
        self.var_span = tk.StringVar(value="20.0")
        ttk.Entry(frm, textvariable=self.var_span, width=12).grid(row=0, column=1, sticky=tk.W)
        ttk.Button(frm, text="aplicar span", command=self._do_span).grid(row=0, column=2, padx=5)
        ttk.Button(frm, text="poner a cero", command=self._do_zero).grid(row=0, column=3, padx=5)

        ttk.Label(frm, text="ayuda: coloca el peso patrón y pulsa 'aplicar span'.").grid(row=1, column=0, columnspan=4, sticky=tk.W, pady=6)

    def _build_backup(self):
        frm = ttk.Frame(self.tab_backup)
        frm.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(frm, text="exportar parámetros a json", command=self._export_params).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm, text="importar y escribir json", command=self._import_and_write).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm, text="guardar mapa de parámetros…", command=self._save_param_map).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm, text="cargar mapa de parámetros…", command=self._load_param_map).pack(side=tk.LEFT, padx=5)

    def _build_console(self):
        frm = self.tab_console
        top = ttk.Frame(frm)
        top.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(top, text="comando:").pack(side=tk.LEFT)
        self.var_cmd = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.var_cmd)
        ent.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ent.bind('<Return>', lambda e: self._send_raw())
        ttk.Button(top, text="enviar", command=self._send_raw).pack(side=tk.LEFT)

        self.txt_console = tk.Text(frm, height=18)
        self.txt_console.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,10))

    def _build_productos(self):
        frm = self.tab_productos
        top_controls = ttk.Frame(frm)
        top_controls.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(top_controls, text="Nuevo Producto", command=self._nuevo_producto).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_controls, text="Editar", command=self._editar_producto).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_controls, text="Eliminar", command=self._eliminar_producto).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_controls, text="Exportar CSV", command=self._exportar_productos).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_controls, text="Importar CSV", command=self._importar_productos).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_controls, text="Leer Peso Actual", command=self._asignar_peso_actual).pack(side=tk.LEFT, padx=5)

        # Búsqueda
        search_frame = ttk.Frame(frm)
        search_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT)
        self.var_search_producto = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.var_search_producto, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind('<KeyRelease>', lambda e: self._filtrar_productos())
        ttk.Button(search_frame, text="Filtrar", command=self._filtrar_productos).pack(side=tk.LEFT, padx=5)

        # Treeview para productos
        columns = ("codigo", "nombre", "categoria", "peso")
        self.tree_productos = ttk.Treeview(frm, columns=columns, show='headings', height=20)
        self.tree_productos.heading("codigo", text="Código")
        self.tree_productos.heading("nombre", text="Nombre")
        self.tree_productos.heading("categoria", text="Categoría")
        self.tree_productos.heading("peso", text="Peso Neto (kg)")

        self.tree_productos.column("codigo", width=100)
        self.tree_productos.column("nombre", width=200)
        self.tree_productos.column("categoria", width=150)
        self.tree_productos.column("peso", width=100)

        scrollbar = ttk.Scrollbar(frm, orient=tk.VERTICAL, command=self.tree_productos.yview)
        self.tree_productos.configure(yscrollcommand=scrollbar.set)

        self.tree_productos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=10)

        # Cargar productos
        self._actualizar_tree_productos()

    # ---------- acciones ----------
    def _on_refresh_ports(self):
        self.cbo_port["values"] = self._refresh_ports()

    def _actualizar_tree_productos(self):
        self.tree_productos.delete(*self.tree_productos.get_children())
        for producto in sorted(self.productos.values(), key=lambda x: x.codigo):
            self.tree_productos.insert('', tk.END, values=(
                producto.codigo,
                producto.nombre,
                producto.categoria,
                f"{producto.peso_neto:.3f}"
            ))

    def _filtrar_productos(self):
        filtro = self.var_search_producto.get().lower()
        self.tree_productos.delete(*self.tree_productos.get_children())

        for producto in self.productos.values():
            if (filtro in producto.codigo.lower() or
                filtro in producto.nombre.lower() or
                filtro in producto.categoria.lower()):
                self.tree_productos.insert('', tk.END, values=(
                    producto.codigo,
                    producto.nombre,
                    producto.categoria,
                    f"{producto.peso_neto:.3f}"
                ))

    def _nuevo_producto(self):
        self._mostrar_dialogo_producto()

    def _editar_producto(self):
        seleccion = self.tree_productos.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un producto para editar")
            return
        item = self.tree_productos.item(seleccion[0])
        codigo = str(item['values'][0])  # Convertir a cadena
        producto = self.productos.get(codigo)

        if producto:
            self._mostrar_dialogo_producto(producto)

    def _mostrar_dialogo_producto(self, producto=None):
        dialogo = tk.Toplevel(self)
        dialogo.title("Nuevo Producto" if not producto else "Editar Producto")
        dialogo.geometry("400x300")

        # Guardar el código original si es edición
        codigo_original = producto.codigo if producto else None

        # Variables del formulario
        var_codigo = tk.StringVar(value=producto.codigo if producto else "")
        var_nombre = tk.StringVar(value=producto.nombre if producto else "")
        var_categoria = tk.StringVar(value=producto.categoria if producto else "")
        var_peso = tk.StringVar(value=str(producto.peso_neto) if producto else "0.0")
        var_desc = tk.StringVar(value=producto.descripcion if producto else "")

        # Formulario
        ttk.Label(dialogo, text="Código:").pack(pady=5)
        ttk.Entry(dialogo, textvariable=var_codigo).pack(pady=5, padx=20, fill=tk.X)

        ttk.Label(dialogo, text="Nombre:").pack(pady=5)
        ttk.Entry(dialogo, textvariable=var_nombre).pack(pady=5, padx=20, fill=tk.X)

        ttk.Label(dialogo, text="Categoría:").pack(pady=5)
        ttk.Entry(dialogo, textvariable=var_categoria).pack(pady=5, padx=20, fill=tk.X)

        ttk.Label(dialogo, text="Peso Neto (kg):").pack(pady=5)
        ttk.Entry(dialogo, textvariable=var_peso).pack(pady=5, padx=20, fill=tk.X)

        ttk.Label(dialogo, text="Descripción:").pack(pady=5)
        ttk.Entry(dialogo, textvariable=var_desc).pack(pady=5, padx=20, fill=tk.X)

        def guardar():
            try:
                codigo_nuevo = var_codigo.get().strip()
                if not codigo_nuevo:
                    messagebox.showerror("Error", "El código no puede estar vacío")
                    return
                    
                # Si es alta o si renombró y el nuevo código ya existe -> error
                if (codigo_original is None or codigo_nuevo != codigo_original) and codigo_nuevo in self.productos:
                    messagebox.showerror("Error", f"Ya existe un producto con código {codigo_nuevo}")
                    return

                nuevo_producto = Producto(
                    codigo=codigo_nuevo,
                    nombre=var_nombre.get().strip(),
                    categoria=var_categoria.get().strip(),
                    peso_neto=float(var_peso.get()),
                    descripcion=var_desc.get().strip()
                )

                # Si está editando y cambió el código, elimina la clave vieja
                if codigo_original and codigo_nuevo != codigo_original:
                    self.productos.pop(codigo_original, None)

                self.productos[codigo_nuevo] = nuevo_producto
                guardar_productos(self.productos)
                self._actualizar_tree_productos()
                dialogo.destroy()

            except ValueError:
                messagebox.showerror("Error", "El peso debe ser un número válido")

        ttk.Button(dialogo, text="Guardar", command=guardar).pack(pady=10)
        ttk.Button(dialogo, text="Cancelar", command=dialogo.destroy).pack(pady=5)

    def _eliminar_producto(self):
        try:
            seleccion = self.tree_productos.selection()
            if not seleccion:
                messagebox.showwarning("Advertencia", "Seleccione un producto para eliminar")
                return

            # Procesar todos los elementos seleccionados
            codigos_a_eliminar = []
            for item_id in seleccion:
                item_data = self.tree_productos.item(item_id)
                
                # Verificar que tenemos datos válidos
                if not item_data or 'values' not in item_data or not item_data['values']:
                    messagebox.showerror("Error", "No se pudieron obtener los datos del producto")
                    continue
                    
                codigo = str(item_data['values'][0])  # Convertir a cadena
                
                # Verificar que el producto existe
                if codigo not in self.productos:
                    messagebox.showerror("Error", f"Producto {codigo} no encontrado en memoria")
                    continue
                    
                codigos_a_eliminar.append(codigo)

            if not codigos_a_eliminar:
                messagebox.showwarning("Advertencia", "No hay productos válidos para eliminar")
                return

            # Confirmar eliminación
            if len(codigos_a_eliminar) == 1:
                producto = self.productos[codigos_a_eliminar[0]]
                mensaje = f"¿Está seguro de eliminar el producto?\n\nCódigo: {producto.codigo}\nNombre: {producto.nombre}\nCategoría: {producto.categoria}"
            else:
                mensaje = f"¿Está seguro de eliminar {len(codigos_a_eliminar)} productos?"
                
            confirmacion = messagebox.askyesno("Confirmar eliminación", mensaje)
            
            if confirmacion:
                eliminados = 0
                for codigo in codigos_a_eliminar:
                    # Usar pop() en lugar de del para evitar KeyError
                    if self.productos.pop(codigo, None) is not None:
                        eliminados += 1
                
                if eliminados > 0:
                    # Guardar cambios
                    guardar_productos(self.productos)
                    
                    # Actualizar la vista
                    self._actualizar_tree_productos()
                    
                    # Mostrar mensaje de éxito
                    self._log(f"[{ts()}] {eliminados} producto(s) eliminado(s) correctamente")
                    messagebox.showinfo("Éxito", f"{eliminados} producto(s) eliminado(s) correctamente")
                else:
                    messagebox.showwarning("Advertencia", "No se eliminó ningún producto")
                
        except Exception as e:
            messagebox.showerror("Error", f"Error al eliminar producto: {str(e)}")
            self._log(f"[{ts()}] ERROR eliminando producto: {str(e)}")
            
    def _exportar_productos(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return

        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write("Código,Nombre,Categoría,Peso Neto,Descripción\n")
                for producto in self.productos.values():
                    f.write(f'"{producto.codigo}","{producto.nombre}","{producto.categoria}",{producto.peso_neto},"{producto.descripcion}"\n')
            self._log(f"[{ts()}] Productos exportados a {path}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar: {e}")

    def _importar_productos(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return

        try:
            with open(path, 'r', encoding='utf-8') as f:
                lineas = f.readlines()[1:]  # Saltar encabezado

                for linea in lineas:
                    datos = linea.strip().split(',')
                    if len(datos) >= 4:
                        producto = Producto(
                            codigo=datos[0].strip('"'),
                            nombre=datos[1].strip('"'),
                            categoria=datos[2].strip('"'),
                            peso_neto=float(datos[3]),
                            descripcion=datos[4].strip('"') if len(datos) > 4 else ""
                        )
                        self.productos[producto.codigo] = producto

            guardar_productos(self.productos)
            self._actualizar_tree_productos()
            self._log(f"[{ts()}] Productos importados desde {path}")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo importar: {e}")

    def _asignar_peso_actual(self):
        seleccion = self.tree_productos.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un producto primero")
            return

        # Leer peso de la balanza
        self._read_weight()
        # Esperar un momento para que llegue la respuesta
        self.after(1000, lambda: self._procesar_peso_para_producto(seleccion[0]))

    def _procesar_peso_para_producto(self, item_id):
        try:
            peso_texto = self.lbl_weight.cget("text")
            peso = float(peso_texto)

            item = self.tree_productos.item(item_id)
            codigo = str(item['values'][0])  # Convertir a cadena

            if codigo in self.productos:
                self.productos[codigo].peso_neto = peso
                guardar_productos(self.productos)
                self._actualizar_tree_productos()
                self._log(f"[{ts()}] Peso {peso} kg asignado a producto {codigo}")

        except ValueError:
            messagebox.showerror("Error", "No se pudo obtener un peso válido de la balanza")

    def _refresh_ports(self) -> 'list[str]':
        try:
            return SerialManager.available_ports()
        except Exception:
            return []

    def _on_connect(self):
        if self.btn_conn["text"] == "conectar":
            port = self.cbo_port.get().strip()
            baud = safe_int(self.cbo_baud.get(), 9600)
            par = self.cbo_par.get() or 'N'
            stop = safe_int(self.cbo_stop.get(), 1)
            ok = self.serial_mgr.connect(port, baud, par, stop)
            if ok:
                self.btn_conn["text"] = "desconectar"
                self.status_var.set(f"conectado a {port}")
        else:
            self.serial_mgr.disconnect()
            self.btn_conn["text"] = "conectar"
            self.status_var.set("desconectado")

    def _poll_serial(self):
        for raw in self.serial_mgr.read_nowait():
            tipo, body = self.protocol_engine.parse_line(raw)
            # consola
            self._append_console(f"< {raw.decode(errors='ignore').strip()}")
            # router
            if tipo == "peso":
                try:
                    self.lbl_weight.config(text=str(float(body)))
                except Exception:
                    self.lbl_weight.config(text=str(body))
            elif tipo == "param":
                # ej: p001=3
                try:
                    pid, val = body.split("=", 1)
                    if pid in self.params:
                        self.params[pid].valor = val
                        self._update_tree_value(pid, val)
                except Exception:
                    pass
            elif tipo == "err":
                self._log(f"[{ts()}] error: {body}")
            elif tipo == "ok":
                self._log(f"[{ts()}] ok")
            else:
                self._log(f"[{ts()}] {body}")
        self.after(80, self._poll_serial)

    def _append_console(self, line: str):
        self.txt_console.insert(tk.END, line + "\n")
        self.txt_console.see(tk.END)

    def _send_raw(self):
        cmd = self.var_cmd.get().strip()
        if not cmd:
            return
        payload = (cmd + "\r\n").encode()
        self.serial_mgr.write(payload)
        self._append_console("> " + cmd)
        self.var_cmd.set("")

    def _read_weight(self):
        self.serial_mgr.write(self.protocol_engine.build_read_weight())

    def _do_zero(self):
        self.serial_mgr.write(self.protocol_engine.build_zero())

    def _do_span(self):
        try:
            ref = float(self.var_span.get())
        except Exception:
            messagebox.showerror("error", "valor de referencia inválido")
            return
        self.serial_mgr.write(self.protocol_engine.build_span(ref))

    def _log(self, text: str):
        self.txt_log.insert(tk.END, text + "\n")
        self.txt_log.see(tk.END)

    # ----- parámetros -----
    def _reload_tree(self):
        self.tree.delete(*self.tree.get_children())
        filtro = (self.var_search.get() or "").lower()
        for p in sorted(self.params.values(), key=lambda x: (x.categoria, x.pid)):
            if filtro and not (filtro in p.pid.lower() or   filtro in p.nombre.lower() or filtro in p.categoria.lower()):
                continue
            self.tree.insert('', tk.END, iid=p.pid, values=(p.pid, p.valor if p.valor is not None else ""))

    def _filter_params(self):
        self._reload_tree()

    def _on_param_select(self, *_):
        sel = self.tree.selection()
        if not sel:
            return
        pid = sel[0]
        p = self.params[pid]
        self.det_vars["pid"].set(p.pid)
        self.det_vars["nombre"].set(p.nombre)
        self.det_vars["tipo"].set(p.tipo)
        self.det_vars["categoria"].set(p.categoria)
        self.det_vars["valor"].set(p.valor if p.valor is not None else "")
        self.txt_desc.delete("1.0", tk.END)
        self.txt_desc.insert("1.0", p.descripcion)

    def _update_tree_value(self, pid: str, val: str):
        if self.tree.exists(pid):
            self.tree.set(pid, column="valor", value=val)
        # si es el seleccionado, actualiza también el panel
        sel = self.tree.selection()
        if sel and sel[0] == pid:
            self.det_vars["valor"].set(val)

    def _read_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        pid = sel[0]
        self.serial_mgr.write(self.protocol_engine.build_read_param(pid))

    def _write_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        pid = sel[0]
        val = self.det_vars["valor"].get().strip()
        # validación básica
        p = self.params[pid]
        if p.tipo in ("int","float"):
            try:
                _ = float(val) if p.tipo == "float" else int(val)
            except Exception:
                messagebox.showerror("error", "valor numérico inválido")
                return
            if p.minimo is not None and float(val) < p.minimo:
                messagebox.showerror("error", f"valor mínimo: {p.minimo}")
                return
            if p.maximo is not None and float(val) > p.maximo:
                messagebox.showerror("error", f"valor máximo: {p.maximo}")
                return
        if p.tipo == "enum" and p.opciones and val not in p.opciones:
            messagebox.showerror("error", f"debe ser uno de: {', '.join(p.opciones)}")
            return
        if p.tipo == "bool":
            if val.lower() in ("1","true","sí","si","on"): val = "1"
            elif val.lower() in ("0","false","no","off"): val = "0"
            else:
                messagebox.showerror("error", "usar 1/0 o true/false")
                return
        self.serial_mgr.write(self.protocol_engine.build_write_param(pid, val))

    def _read_all(self):
        for pid in self.params.keys():
            self.serial_mgr.write(self.protocol_engine.build_read_param(pid))
            time.sleep(0.02)

    # ----- backup/restore -----
    def _export_params(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("json","*.json")])
        if not path:
            return
        exportar_parametros(self.params, path)
        self._log(f"[{ts()}] exportado a {path}")

    def _import_and_write(self):
        path = filedialog.askopenfilename(filetypes=[("json","*.json")])
        if not path:
            return
        try:
            data = importar_parametros(path)
        except Exception as e:
            messagebox.showerror("error", f"no se pudo leer json: {e}")
            return
        # escribir con confirmación
        if not messagebox.askyesno("confirmar", f"escribir {len(data)} parámetros en el equipo?"):
            return
        for pid, val in data.items():
            if pid in self.params and val is not None:
                self.serial_mgr.write(self.protocol_engine.build_write_param(pid, str(val)))
                time.sleep(0.02)
        self._log(f"[{ts()}] escritura masiva finalizada")

    def _save_param_map(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("json","*.json")])
        if not path:
            return
        exportar_mapa_parametros(self.params, path)
        self._log(f"[{ts()}] mapa de parámetros guardado en {path}")

    def _load_param_map(self):
        path = filedialog.askopenfilename(filetypes=[("json","*.json")])
        if not path:
            return
        try:
            new_params = importar_mapa_parametros(path)
        except Exception as e:
            messagebox.showerror("error", f"no se pudo cargar: {e}")
            return
        self.params = new_params
        self._reload_tree()
        self._log(f"[{ts()}] mapa de parámetros cargado ({len(self.params)} items)")
    def _debug_productos(self):
        print("=== DEBUG: Estado actual ===")
        print(f"Productos en memoria: {len(self.productos)}")
        for codigo, producto in self.productos.items():
            print(f"  {codigo}: {producto.nombre}")
        
        print(f"Items en treeview: {len(self.tree_productos.get_children())}")
        for item in self.tree_productos.get_children():
            data = self.tree_productos.item(item)
            print(f"  Tree item: {data['values']}")

def create_app() -> App:
    return App()


