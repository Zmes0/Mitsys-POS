import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
from PIL import Image, ImageTk
import os
from tkcalendar import DateEntry
import pandas as pd
from io import BytesIO

# ==================== BASE DE DATOS ====================
class Database:
    def __init__(self):
        self.conn = sqlite3.connect('mitsys_pos.db')
        self.cursor = self.conn.cursor()
        self.crear_tablas()
    
    def crear_tablas(self):
        # Tabla de Productos
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio_unitario REAL NOT NULL,
                costo REAL,
                unidad_medida TEXT,
                cantidad_stock REAL DEFAULT 0,
                stock_minimo REAL DEFAULT 0,
                gestion_stock INTEGER DEFAULT 0,
                imagen BLOB
            )
        ''')
        
        # Tabla de Ingredientes (Materia Prima)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Ingredientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                costo_unitario REAL NOT NULL,
                unidad_almacen TEXT NOT NULL,
                cantidad_stock REAL DEFAULT 0,
                gestion_stock INTEGER DEFAULT 0
            )
        ''')
        
        # Tabla de Recetas (vincula productos con ingredientes)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Recetas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_producto INTEGER,
                id_ingrediente INTEGER,
                cantidad_requerida REAL,
                unidad_porcionamiento TEXT,
                FOREIGN KEY (id_producto) REFERENCES Productos(id),
                FOREIGN KEY (id_ingrediente) REFERENCES Ingredientes(id)
            )
        ''')
        
        # Tabla de Ventas
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                id_producto INTEGER,
                producto TEXT,
                cantidad REAL,
                precio_unitario REAL,
                total REAL,
                metodo_pago TEXT,
                mesa TEXT,
                FOREIGN KEY (id_producto) REFERENCES Productos(id)
            )
        ''')
        
        # Tabla de Cortes
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Cortes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                dinero_caja REAL,
                corte_final REAL,
                corte_esperado REAL,
                retiros REAL DEFAULT 0,
                diferencia REAL,
                estado TEXT,
                ganancias REAL
            )
        ''')
        
        # Tabla de Configuración (para dinero en caja inicial)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS Configuracion (
                clave TEXT PRIMARY KEY,
                valor TEXT
            )
        ''')
        
        self.conn.commit()
    
    def cerrar(self):
        self.conn.close()

# ==================== VENTANA DE BIENVENIDA ====================
class VentanaBienvenida:
    def __init__(self, root):
        self.root = root
        self.root.title("Mitsy's POS")
        self.root.geometry("800x500")
        self.centrar_ventana(800, 500)
        self.root.configure(bg='#2c3e50')
        
        # Logo y texto
        frame = tk.Frame(self.root, bg='#2c3e50')
        frame.place(relx=0.5, rely=0.5, anchor='center')
        
        tk.Label(frame, text="Welcome to", font=('Arial', 24), 
                bg='#2c3e50', fg='white').pack(pady=10)
        tk.Label(frame, text="Mitsy's Point of Sale", font=('Arial', 36, 'bold'), 
                bg='#2c3e50', fg='#3498db').pack(pady=10)
        tk.Label(frame, text="By Sebas and Paola", font=('Arial', 18), 
                bg='#2c3e50', fg='#95a5a6').pack(pady=10)
        
        # Cerrar después de 2.5 segundos
        self.root.after(2500, self.siguiente_ventana)
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def siguiente_ventana(self):
        self.root.destroy()
        verificar_dinero_inicial()

# ==================== INGRESO DE DINERO EN CAJA ====================
class VentanaDineroCaja:
    def __init__(self, root, callback):
        self.root = root
        self.callback = callback
        self.root.title("Ingresa el dinero en caja")
        self.root.geometry("500x600")
        self.centrar_ventana(500, 600)
        self.root.configure(bg='#ecf0f1')
        
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#ecf0f1')
        main_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(main_frame, text="Ingresa el dinero en caja", 
                font=('Arial', 20, 'bold'), bg='#ecf0f1').pack(pady=20)
        
        # Frame para billetes y monedas
        content_frame = tk.Frame(main_frame, bg='white', relief='solid', borderwidth=1)
        content_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Billetes
        tk.Label(content_frame, text="Billetes", font=('Arial', 14, 'bold'), 
                bg='white').grid(row=0, column=0, columnspan=2, pady=10)
        
        self.billetes = {}
        denominaciones_billetes = [500, 200, 100, 50, 20]
        for i, denom in enumerate(denominaciones_billetes):
            tk.Label(content_frame, text=f"${denom}", font=('Arial', 12), 
                    bg='white').grid(row=i+1, column=0, padx=20, pady=5, sticky='e')
            entry = tk.Entry(content_frame, width=10, font=('Arial', 12))
            entry.insert(0, "0")
            entry.grid(row=i+1, column=1, padx=20, pady=5)
            self.billetes[denom] = entry
        
        # Monedas
        tk.Label(content_frame, text="Monedas", font=('Arial', 14, 'bold'), 
                bg='white').grid(row=6, column=0, columnspan=2, pady=10)
        
        self.monedas = {}
        denominaciones_monedas = [10, 5, 2, 1]
        for i, denom in enumerate(denominaciones_monedas):
            tk.Label(content_frame, text=f"${denom}", font=('Arial', 12), 
                    bg='white').grid(row=i+7, column=0, padx=20, pady=5, sticky='e')
            entry = tk.Entry(content_frame, width=10, font=('Arial', 12))
            entry.insert(0, "0")
            entry.grid(row=i+7, column=1, padx=20, pady=5)
            self.monedas[denom] = entry
        
        # Total
        self.label_total = tk.Label(main_frame, text="Dinero en caja: $0.00", 
                                    font=('Arial', 16, 'bold'), bg='#ecf0f1')
        self.label_total.pack(pady=10)
        
        # Botón aceptar
        tk.Button(main_frame, text="Aceptar", font=('Arial', 14), 
                 bg='#3498db', fg='white', command=self.aceptar,
                 width=15, height=2).pack(pady=10)
        
        # Actualizar total al cambiar valores
        for entry in list(self.billetes.values()) + list(self.monedas.values()):
            entry.bind('<KeyRelease>', lambda e: self.actualizar_total())
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def actualizar_total(self):
        total = 0
        try:
            for denom, entry in self.billetes.items():
                total += denom * float(entry.get() or 0)
            for denom, entry in self.monedas.items():
                total += denom * float(entry.get() or 0)
            self.label_total.config(text=f"Dinero en caja: ${total:,.2f}")
        except:
            pass
    
    def aceptar(self):
        total = 0
        try:
            for denom, entry in self.billetes.items():
                total += denom * float(entry.get() or 0)
            for denom, entry in self.monedas.items():
                total += denom * float(entry.get() or 0)
        except:
            messagebox.showerror("Error", "Ingresa valores numéricos válidos")
            return
        
        # Guardar en base de datos
        db = Database()
        db.cursor.execute("INSERT OR REPLACE INTO Configuracion VALUES (?, ?)",
                         ('dinero_caja_inicial', str(total)))
        db.cursor.execute("INSERT OR REPLACE INTO Configuracion VALUES (?, ?)",
                         ('fecha_ultimo_ingreso', datetime.now().strftime('%Y-%m-%d')))
        db.conn.commit()
        db.cerrar()
        
        self.root.destroy()
        self.callback()

# ==================== MENÚ PRINCIPAL ====================
class MenuPrincipal:
    def __init__(self, root):
        self.root = root
        self.root.title("Mitsy's POS - Menú Principal")
        self.root.geometry("900x600")
        self.centrar_ventana(900, 600)
        self.root.configure(bg='#ecf0f1')
        
        # Título
        tk.Label(self.root, text="Mitsy's POS", font=('Arial', 32, 'bold'),
                bg='#ecf0f1', fg='#2c3e50').pack(pady=30)
        
        # Frame de botones
        button_frame = tk.Frame(self.root, bg='#ecf0f1')
        button_frame.pack(expand=True)
        
        botones = [
            ("Punto de Venta", self.punto_venta),
            ("Productos", self.productos),
            ("Historial de Ventas", self.historial_ventas),
            ("Cortes", self.cortes),
            ("Recetas", self.recetas),
            ("Ingredientes", self.ingredientes)
        ]
        
        # Crear botones en grid 2x3
        for i, (texto, comando) in enumerate(botones):
            btn = tk.Button(button_frame, text=texto, font=('Arial', 16),
                          bg='#3498db', fg='white', width=20, height=3,
                          command=comando, relief='flat')
            btn.grid(row=i//2, column=i%2, padx=20, pady=15)
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def punto_venta(self):
        messagebox.showinfo("Info", "Módulo Punto de Venta - Próximamente en Parte 2")
    
    def productos(self):
        self.root.withdraw()
        nueva = tk.Toplevel()
        VentanaProductos(nueva, self.root)
    
    def historial_ventas(self):
        messagebox.showinfo("Info", "Módulo Historial - Próximamente en Parte 3")
    
    def cortes(self):
        messagebox.showinfo("Info", "Módulo Cortes - Próximamente en Parte 3")
    
    def recetas(self):
        self.root.withdraw()
        nueva = tk.Toplevel()
        VentanaRecetas(nueva, self.root)
    
    def ingredientes(self):
        self.root.withdraw()
        nueva = tk.Toplevel()
        VentanaIngredientes(nueva, self.root)

# ==================== VENTANA PRODUCTOS ====================
class VentanaProductos:
    def __init__(self, root, parent):
        self.root = root
        self.parent = parent
        self.root.title("Productos")
        self.root.geometry("1200x700")
        self.centrar_ventana(1200, 700)
        self.root.configure(bg='#ecf0f1')
        self.root.protocol("WM_DELETE_WINDOW", self.volver)
        
        # Variables
        self.gestion_stock_global = tk.BooleanVar(value=False)
        self.productos_seleccionados = []
        
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Título
        tk.Label(main_frame, text="Productos", font=('Arial', 24, 'bold'),
                bg='#ecf0f1').pack(pady=10)
        
        # Barra de búsqueda
        search_frame = tk.Frame(main_frame, bg='#ecf0f1')
        search_frame.pack(fill='x', pady=10)
        
        tk.Label(search_frame, text="Buscar:", font=('Arial', 12),
                bg='#ecf0f1').pack(side='left', padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.cargar_productos())
        tk.Entry(search_frame, textvariable=self.search_var, font=('Arial', 12),
                width=40).pack(side='left', padx=5)
        
        # Tabla de productos
        table_frame = tk.Frame(main_frame, bg='white')
        table_frame.pack(fill='both', expand=True, pady=10)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side='right', fill='y')
        
        # Treeview
        columnas = ('ID', 'Producto', 'Precio Unit.', 'Costo', 'Ganancia', 
                   'U. Medida', 'Stock Est.', 'Stock Min.', 'Gestión Stock')
        self.tree = ttk.Treeview(table_frame, columns=columnas, show='headings',
                                yscrollcommand=scrollbar.set, selectmode='extended')
        scrollbar.config(command=self.tree.yview)
        
        # Configurar columnas
        anchos = [50, 200, 100, 100, 100, 100, 100, 100, 120]
        for col, ancho in zip(columnas, anchos):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=ancho, anchor='center')
        
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        
        # Frame de botones
        button_frame = tk.Frame(main_frame, bg='#ecf0f1')
        button_frame.pack(fill='x', pady=10)
        
        # Botones de acción
        botones = [
            ("Regresar", self.volver, '#95a5a6'),
            ("Editar", self.editar_producto, '#f39c12'),
            ("Borrar", self.borrar_producto, '#e74c3c'),
            ("Añadir", self.anadir_producto, '#27ae60'),
            ("Importar Excel", self.importar_excel, '#3498db'),
            ("Exportar Excel", self.exportar_excel, '#3498db'),
            ("Registrar Compra", self.registrar_compra, '#9b59b6')
        ]
        
        for texto, comando, color in botones:
            tk.Button(button_frame, text=texto, font=('Arial', 11),
                     bg=color, fg='white', command=comando,
                     width=15, height=2).pack(side='left', padx=5)
        
        # Switch de gestión de stock global
        switch_frame = tk.Frame(button_frame, bg='#ecf0f1')
        switch_frame.pack(side='right', padx=10)
        tk.Label(switch_frame, text="Gestión Stock Global:", font=('Arial', 11),
                bg='#ecf0f1').pack(side='left', padx=5)
        tk.Checkbutton(switch_frame, variable=self.gestion_stock_global,
                      font=('Arial', 11), bg='#ecf0f1').pack(side='left')
        
        self.cargar_productos()
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def cargar_productos(self):
        # Limpiar tabla
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Cargar desde BD
        db = Database()
        busqueda = f"%{self.search_var.get().lower()}%"
        db.cursor.execute('''
            SELECT id, nombre, precio_unitario, costo, unidad_medida, 
                   cantidad_stock, stock_minimo, gestion_stock
            FROM Productos
            WHERE LOWER(nombre) LIKE ?
            ORDER BY id
        ''', (busqueda,))
        
        productos = db.cursor.fetchall()
        db.cerrar()
        
        for prod in productos:
            id_prod, nombre, precio, costo, unidad, stock, stock_min, gestion = prod
            ganancia = precio - (costo or 0)
            stock_est = self.calcular_stock_estimado(id_prod) if gestion else stock
            gestion_texto = "Sí" if gestion else "No"
            
            # Insertar en tabla
            item = self.tree.insert('', 'end', values=(
                id_prod, nombre, f"${precio:,.2f}", f"${costo or 0:,.2f}",
                f"${ganancia:,.2f}", unidad or 'Pza', f"{stock_est:,.2f}",
                f"{stock_min:,.2f}", gestion_texto
            ))
            
            # Color rojo si stock bajo
            if gestion and stock_est < stock_min:
                self.tree.item(item, tags=('bajo',))
        
        self.tree.tag_configure('bajo', background='#ffcccc')
    
    def calcular_stock_estimado(self, id_producto):
        """Calcula el stock estimado basado en ingredientes disponibles"""
        db = Database()
        
        # Obtener recetas del producto
        db.cursor.execute('''
            SELECT id_ingrediente, cantidad_requerida
            FROM Recetas
            WHERE id_producto = ?
        ''', (id_producto,))
        
        recetas = db.cursor.fetchall()
        
        if not recetas:
            # Si no tiene recetas, devolver stock directo
            db.cursor.execute('SELECT cantidad_stock FROM Productos WHERE id = ?', (id_producto,))
            result = db.cursor.fetchone()
            db.cerrar()
            return result[0] if result else 0
        
        # Calcular capacidad por cada ingrediente
        capacidades = []
        for id_ing, cant_req in recetas:
            db.cursor.execute('''
                SELECT cantidad_stock FROM Ingredientes WHERE id = ?
            ''', (id_ing,))
            result = db.cursor.fetchone()
            if result and cant_req > 0:
                stock_ingrediente = result[0]
                capacidad = stock_ingrediente / cant_req
                capacidades.append(capacidad)
        
        db.cerrar()
        
        # El cuello de botella es el mínimo
        return int(min(capacidades)) if capacidades else 0
    
    def on_select(self, event):
        self.productos_seleccionados = self.tree.selection()
    
    def anadir_producto(self):
        DialogoProducto(self.root, None, self.cargar_productos)
    
    def editar_producto(self):
        if not self.productos_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona un producto")
            return
        
        # Solo editar el primero si hay múltiples seleccionados
        item = self.productos_seleccionados[0]
        valores = self.tree.item(item)['values']
        id_producto = valores[0]
        
        DialogoProducto(self.root, id_producto, self.cargar_productos)
    
    def borrar_producto(self):
        if not self.productos_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona al menos un producto")
            return
        
        if not messagebox.askyesno("Confirmar", 
                                   f"¿Borrar {len(self.productos_seleccionados)} producto(s)?"):
            return
        
        db = Database()
        for item in self.productos_seleccionados:
            id_producto = self.tree.item(item)['values'][0]
            # Borrar recetas asociadas
            db.cursor.execute('DELETE FROM Recetas WHERE id_producto = ?', (id_producto,))
            # Borrar producto
            db.cursor.execute('DELETE FROM Productos WHERE id = ?', (id_producto,))
        
        db.conn.commit()
        db.cerrar()
        self.cargar_productos()
        messagebox.showinfo("Éxito", "Producto(s) eliminado(s)")
    
    def registrar_compra(self):
        if not self.productos_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona un producto")
            return
        
        item = self.productos_seleccionados[0]
        valores = self.tree.item(item)['values']
        id_producto = valores[0]
        nombre_producto = valores[1]
        
        # Diálogo simple para cantidad
        dialog = tk.Toplevel(self.root)
        dialog.title("Registrar Compra")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        x = (dialog.winfo_screenwidth() // 2) - 150
        y = (dialog.winfo_screenheight() // 2) - 75
        dialog.geometry(f'300x150+{x}+{y}')
        
        tk.Label(dialog, text=f"Producto: {nombre_producto}", 
                font=('Arial', 12)).pack(pady=10)
        tk.Label(dialog, text="Cantidad comprada:", 
                font=('Arial', 11)).pack(pady=5)
        
        cantidad_entry = tk.Entry(dialog, font=('Arial', 12), width=15)
        cantidad_entry.pack(pady=5)
        cantidad_entry.focus()
        
        def guardar():
            try:
                cantidad = float(cantidad_entry.get())
                if cantidad <= 0:
                    raise ValueError
                
                db = Database()
                db.cursor.execute('''
                    UPDATE Productos 
                    SET cantidad_stock = cantidad_stock + ?
                    WHERE id = ?
                ''', (cantidad, id_producto))
                db.conn.commit()
                db.cerrar()
                
                dialog.destroy()
                self.cargar_productos()
                messagebox.showinfo("Éxito", "Compra registrada")
            except:
                messagebox.showerror("Error", "Cantidad inválida")
        
        tk.Button(dialog, text="Guardar", command=guardar, 
                 bg='#27ae60', fg='white', width=10).pack(pady=10)
    
    def importar_excel(self):
        archivo = filedialog.askopenfilename(
            title="Seleccionar archivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        
        if not archivo:
            return
        
        try:
            df = pd.read_excel(archivo)
            db = Database()
            
            for _, row in df.iterrows():
                db.cursor.execute('''
                    INSERT INTO Productos (nombre, precio_unitario, costo, 
                                         unidad_medida, cantidad_stock, stock_minimo, gestion_stock)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (row.get('nombre', ''), row.get('precio_unitario', 0),
                     row.get('costo', 0), row.get('unidad_medida', 'Pza'),
                     row.get('cantidad_stock', 0), row.get('stock_minimo', 0),
                     1 if row.get('gestion_stock', 'No') == 'Sí' else 0))
            
            db.conn.commit()
            db.cerrar()
            self.cargar_productos()
            messagebox.showinfo("Éxito", "Productos importados")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {str(e)}")
    
    def exportar_excel(self):
        archivo = filedialog.asksaveasfilename(
            title="Guardar como",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")]
        )
        
        if not archivo:
            return
        
        try:
            db = Database()
            db.cursor.execute('''
                SELECT nombre, precio_unitario, costo, unidad_medida, 
                       cantidad_stock, stock_minimo, 
                       CASE WHEN gestion_stock = 1 THEN 'Sí' ELSE 'No' END
                FROM Productos
            ''')
            
            datos = db.cursor.fetchall()
            db.cerrar()
            
            df = pd.DataFrame(datos, columns=[
                'nombre', 'precio_unitario', 'costo', 'unidad_medida',
                'cantidad_stock', 'stock_minimo', 'gestion_stock'
            ])
            
            df.to_excel(archivo, index=False)
            messagebox.showinfo("Éxito", "Productos exportados")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {str(e)}")
    
    def volver(self):
        self.root.destroy()
        self.parent.deiconify()

# ==================== DIÁLOGO PRODUCTO ====================
class DialogoProducto:
    def __init__(self, parent, id_producto, callback):
        self.parent = parent
        self.id_producto = id_producto
        self.callback = callback
        self.ingredientes_seleccionados = []  # [(id_ingrediente, cantidad, unidad)]
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Editar Producto" if id_producto else "Añadir Producto")
        self.dialog.geometry("600x700")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        x = (self.dialog.winfo_screenwidth() // 2) - 300
        y = (self.dialog.winfo_screenheight() // 2) - 350
        self.dialog.geometry(f'600x700+{x}+{y}')
        
        # Frame principal
        main_frame = tk.Frame(self.dialog, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Cargar datos si es edición
        if id_producto:
            db = Database()
            db.cursor.execute('''
                SELECT nombre, precio_unitario, costo, unidad_medida, 
                       cantidad_stock, stock_minimo, gestion_stock
                FROM Productos WHERE id = ?
            ''', (id_producto,))
            datos = db.cursor.fetchone()
            
            # Cargar recetas
            db.cursor.execute('''
                SELECT id_ingrediente, cantidad_requerida, unidad_porcionamiento
                FROM Recetas WHERE id_producto = ?
            ''', (id_producto,))
            self.ingredientes_seleccionados = list(db.cursor.fetchall())
            
            db.cerrar()
        else:
            datos = ('', 0, 0, 'Pza', 0, 0, 0)
        
        # Campos
        tk.Label(main_frame, text="ID:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=0, column=0, sticky='e', padx=5, pady=5)
        tk.Label(main_frame, text=str(id_producto) if id_producto else "Auto", 
                font=('Arial', 11), bg='#ecf0f1').grid(row=0, column=1, sticky='w', padx=5)
        
        tk.Label(main_frame, text="Nombre:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=1, column=0, sticky='e', padx=5, pady=5)
        self.nombre_entry = tk.Entry(main_frame, font=('Arial', 11), width=30)
        self.nombre_entry.insert(0, datos[0])
        self.nombre_entry.grid(row=1, column=1, columnspan=2, sticky='w', padx=5, pady=5)
        
        tk.Label(main_frame, text="Precio Unitario:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=2, column=0, sticky='e', padx=5, pady=5)
        self.precio_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.precio_entry.insert(0, str(datos[1]))
        self.precio_entry.grid(row=2, column=1, sticky='w', padx=5, pady=5)
        
        tk.Label(main_frame, text="Costo:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=3, column=0, sticky='e', padx=5, pady=5)
        self.costo_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.costo_entry.insert(0, str(datos[2]))
        self.costo_entry.grid(row=3, column=1, sticky='w', padx=5, pady=5)
        tk.Button(main_frame, text="Calcular Auto", font=('Arial', 9),
                 command=self.calcular_costo_auto, bg='#95a5a6', fg='white').grid(row=3, column=2, padx=5)
        
        # Unidad de medida
        tk.Label(main_frame, text="U. Medida:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=4, column=0, sticky='e', padx=5, pady=5)
        self.unidad_var = tk.StringVar(value=datos[3])
        unidad_frame = tk.Frame(main_frame, bg='#ecf0f1')
        unidad_frame.grid(row=4, column=1, columnspan=2, sticky='w', padx=5)
        for unidad in ['Pza', 'Kg', 'L']:
            tk.Radiobutton(unidad_frame, text=unidad, variable=self.unidad_var,
                          value=unidad, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        
        tk.Label(main_frame, text="Stock Mínimo:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=5, column=0, sticky='e', padx=5, pady=5)
        self.stock_min_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.stock_min_entry.insert(0, str(datos[5]))
        self.stock_min_entry.grid(row=5, column=1, sticky='w', padx=5, pady=5)
        
        # Gestión de inventario
        tk.Label(main_frame, text="Gestionar inventario:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=6, column=0, sticky='e', padx=5, pady=5)
        self.gestion_var = tk.BooleanVar(value=bool(datos[6]))
        gestion_frame = tk.Frame(main_frame, bg='#ecf0f1')
        gestion_frame.grid(row=6, column=1, columnspan=2, sticky='w', padx=5)
        tk.Radiobutton(gestion_frame, text="Sí", variable=self.gestion_var,
                      value=True, font=('Arial', 10), bg='#ecf0f1',
                      command=self.toggle_ingredientes).pack(side='left', padx=5)
        tk.Radiobutton(gestion_frame, text="No", variable=self.gestion_var,
                      value=False, font=('Arial', 10), bg='#ecf0f1',
                      command=self.toggle_ingredientes).pack(side='left', padx=5)
        
        # Botón añadir ingrediente (solo si gestión = Sí)
        self.btn_anadir_ing = tk.Button(main_frame, text="Añadir Ingrediente", 
                                        font=('Arial', 11), bg='#9b59b6', fg='white',
                                        command=self.anadir_ingrediente, width=20)
        self.btn_anadir_ing.grid(row=7, column=0, columnspan=3, pady=10)
        
        # Lista de ingredientes
        tk.Label(main_frame, text="Ingredientes de la receta:", font=('Arial', 11, 'bold'),
                bg='#ecf0f1').grid(row=8, column=0, columnspan=3, pady=5)
        
        self.ingredientes_listbox = tk.Listbox(main_frame, height=8, font=('Arial', 10))
        self.ingredientes_listbox.grid(row=9, column=0, columnspan=3, sticky='ew', padx=5, pady=5)
        
        tk.Button(main_frame, text="Quitar Ingrediente", font=('Arial', 10),
                 bg='#e74c3c', fg='white', command=self.quitar_ingrediente).grid(row=10, column=0, columnspan=3, pady=5)
        
        # Botones
        btn_frame = tk.Frame(main_frame, bg='#ecf0f1')
        btn_frame.grid(row=11, column=0, columnspan=3, pady=20)
        
        tk.Button(btn_frame, text="Aceptar", font=('Arial', 12), bg='#27ae60',
                 fg='white', command=self.guardar, width=12, height=2).pack(side='left', padx=10)
        tk.Button(btn_frame, text="Cancelar", font=('Arial', 12), bg='#95a5a6',
                 fg='white', command=self.dialog.destroy, width=12, height=2).pack(side='left', padx=10)
        
        self.toggle_ingredientes()
        self.actualizar_lista_ingredientes()
    
    def toggle_ingredientes(self):
        """Muestra/oculta el botón de añadir ingredientes según gestión"""
        if self.gestion_var.get():
            self.btn_anadir_ing.config(state='normal')
        else:
            self.btn_anadir_ing.config(state='disabled')
    
    def calcular_costo_auto(self):
        """Calcula el costo basado en los ingredientes de la receta"""
        if not self.ingredientes_seleccionados:
            messagebox.showwarning("Advertencia", "No hay ingredientes en la receta")
            return
        
        db = Database()
        costo_total = 0
        
        for id_ing, cantidad, unidad in self.ingredientes_seleccionados:
            db.cursor.execute('SELECT costo_unitario FROM Ingredientes WHERE id = ?', (id_ing,))
            result = db.cursor.fetchone()
            if result:
                costo_total += result[0] * cantidad
        
        db.cerrar()
        
        self.costo_entry.delete(0, 'end')
        self.costo_entry.insert(0, f"{costo_total:.2f}")
        messagebox.showinfo("Costo calculado", f"Costo: ${costo_total:,.2f}")
    
    def anadir_ingrediente(self):
        """Abre diálogo para añadir ingrediente a la receta"""
        DialogoAnadirIngrediente(self.dialog, self.ingredientes_seleccionados, 
                                self.actualizar_lista_ingredientes)
    
    def quitar_ingrediente(self):
        """Quita ingrediente seleccionado de la lista"""
        seleccion = self.ingredientes_listbox.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Selecciona un ingrediente")
            return
        
        idx = seleccion[0]
        self.ingredientes_seleccionados.pop(idx)
        self.actualizar_lista_ingredientes()
    
    def actualizar_lista_ingredientes(self):
        """Actualiza la visualización de ingredientes"""
        self.ingredientes_listbox.delete(0, 'end')
        
        db = Database()
        for id_ing, cantidad, unidad in self.ingredientes_seleccionados:
            db.cursor.execute('SELECT nombre FROM Ingredientes WHERE id = ?', (id_ing,))
            result = db.cursor.fetchone()
            if result:
                nombre = result[0]
                self.ingredientes_listbox.insert('end', 
                    f"{nombre} - {cantidad} {unidad}")
        db.cerrar()
    
    def guardar(self):
        """Guarda el producto en la base de datos"""
        try:
            nombre = self.nombre_entry.get().strip()
            precio = float(self.precio_entry.get())
            costo = float(self.costo_entry.get())
            stock_min = float(self.stock_min_entry.get())
            
            if not nombre:
                raise ValueError("El nombre es requerido")
            
            db = Database()
            
            if self.id_producto:
                # Actualizar
                db.cursor.execute('''
                    UPDATE Productos 
                    SET nombre = ?, precio_unitario = ?, costo = ?,
                        unidad_medida = ?, stock_minimo = ?, gestion_stock = ?
                    WHERE id = ?
                ''', (nombre, precio, costo, self.unidad_var.get(), stock_min,
                     1 if self.gestion_var.get() else 0, self.id_producto))
                
                # Borrar recetas antiguas
                db.cursor.execute('DELETE FROM Recetas WHERE id_producto = ?', 
                                (self.id_producto,))
                id_producto = self.id_producto
            else:
                # Insertar nuevo
                db.cursor.execute('''
                    INSERT INTO Productos (nombre, precio_unitario, costo, 
                                         unidad_medida, stock_minimo, gestion_stock)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (nombre, precio, costo, self.unidad_var.get(), stock_min,
                     1 if self.gestion_var.get() else 0))
                id_producto = db.cursor.lastrowid
            
            # Guardar recetas
            for id_ing, cantidad, unidad in self.ingredientes_seleccionados:
                db.cursor.execute('''
                    INSERT INTO Recetas (id_producto, id_ingrediente, 
                                       cantidad_requerida, unidad_porcionamiento)
                    VALUES (?, ?, ?, ?)
                ''', (id_producto, id_ing, cantidad, unidad))
            
            db.conn.commit()
            db.cerrar()
            
            self.dialog.destroy()
            self.callback()
            messagebox.showinfo("Éxito", "Producto guardado")
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {str(e)}")

# ==================== DIÁLOGO AÑADIR INGREDIENTE A RECETA ====================
class DialogoAnadirIngrediente:
    def __init__(self, parent, lista_ingredientes, callback):
        self.parent = parent
        self.lista_ingredientes = lista_ingredientes
        self.callback = callback
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Añadir Ingrediente")
        self.dialog.geometry("400x250")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        x = (self.dialog.winfo_screenwidth() // 2) - 200
        y = (self.dialog.winfo_screenheight() // 2) - 125
        self.dialog.geometry(f'400x250+{x}+{y}')
        
        main_frame = tk.Frame(self.dialog, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Ingrediente
        tk.Label(main_frame, text="Ingrediente:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=0, column=0, sticky='e', padx=5, pady=10)
        
        self.ingrediente_var = tk.StringVar()
        self.ingrediente_combo = ttk.Combobox(main_frame, textvariable=self.ingrediente_var,
                                             font=('Arial', 11), width=25, state='readonly')
        self.ingrediente_combo.grid(row=0, column=1, padx=5, pady=10)
        
        # Cargar ingredientes
        db = Database()
        db.cursor.execute('SELECT id, nombre FROM Ingredientes ORDER BY nombre')
        self.ingredientes = db.cursor.fetchall()
        db.cerrar()
        
        self.ingrediente_combo['values'] = [nombre for _, nombre in self.ingredientes]
        if self.ingredientes:
            self.ingrediente_combo.current(0)
        
        # Cantidad requerida
        tk.Label(main_frame, text="Cantidad requerida:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=1, column=0, sticky='e', padx=5, pady=10)
        self.cantidad_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.cantidad_entry.grid(row=1, column=1, sticky='w', padx=5, pady=10)
        
        # Unidad de porcionamiento
        tk.Label(main_frame, text="Unidad Porcionamiento:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=2, column=0, sticky='e', padx=5, pady=10)
        
        self.unidad_var = tk.StringVar(value='Kg')
        unidad_frame = tk.Frame(main_frame, bg='#ecf0f1')
        unidad_frame.grid(row=2, column=1, sticky='w', padx=5, pady=10)
        
        for unidad in ['Pza', 'Kg', 'L']:
            tk.Radiobutton(unidad_frame, text=unidad, variable=self.unidad_var,
                          value=unidad, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        
        # Botones
        btn_frame = tk.Frame(main_frame, bg='#ecf0f1')
        btn_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="Aceptar", font=('Arial', 11), bg='#27ae60',
                 fg='white', command=self.aceptar, width=10).pack(side='left', padx=10)
        tk.Button(btn_frame, text="Cancelar", font=('Arial', 11), bg='#95a5a6',
                 fg='white', command=self.dialog.destroy, width=10).pack(side='left', padx=10)
    
    def aceptar(self):
        try:
            idx = self.ingrediente_combo.current()
            if idx < 0:
                raise ValueError("Selecciona un ingrediente")
            
            id_ingrediente = self.ingredientes[idx][0]
            cantidad = float(self.cantidad_entry.get())
            
            if cantidad <= 0:
                raise ValueError("La cantidad debe ser mayor a 0")
            
            # Verificar que no esté duplicado
            if any(id_ing == id_ingrediente for id_ing, _, _ in self.lista_ingredientes):
                messagebox.showwarning("Advertencia", "Este ingrediente ya está en la receta")
                return
            
            self.lista_ingredientes.append((id_ingrediente, cantidad, self.unidad_var.get()))
            self.dialog.destroy()
            self.callback()
        except ValueError as e:
            messagebox.showerror("Error", str(e))

# ==================== VENTANA INGREDIENTES ====================
class VentanaIngredientes:
    def __init__(self, root, parent):
        self.root = root
        self.parent = parent
        self.root.title("Materia Prima - Ingredientes")
        self.root.geometry("1200x700")
        self.centrar_ventana(1200, 700)
        self.root.configure(bg='#ecf0f1')
        self.root.protocol("WM_DELETE_WINDOW", self.volver)
        
        self.ingredientes_seleccionados = []
        
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Título
        tk.Label(main_frame, text="Materia Prima", font=('Arial', 24, 'bold'),
                bg='#ecf0f1').pack(pady=10)
        
        # Barra de búsqueda
        search_frame = tk.Frame(main_frame, bg='#ecf0f1')
        search_frame.pack(fill='x', pady=10)
        
        tk.Label(search_frame, text="Buscar:", font=('Arial', 12),
                bg='#ecf0f1').pack(side='left', padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.cargar_ingredientes())
        tk.Entry(search_frame, textvariable=self.search_var, font=('Arial', 12),
                width=40).pack(side='left', padx=5)
        tk.Button(search_frame, text="Limpiar Filtro", font=('Arial', 10),
                 bg='#95a5a6', fg='white', command=self.limpiar_filtro).pack(side='left', padx=5)
        
        # Tabla de ingredientes
        table_frame = tk.Frame(main_frame, bg='white')
        table_frame.pack(fill='both', expand=True, pady=10)
        
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side='right', fill='y')
        
        columnas = ('ID', 'Ingrediente', 'Unidad Almacén', 'Costo Unitario', 
                   'Cantidad en Stock', 'Gestión Stock')
        self.tree = ttk.Treeview(table_frame, columns=columnas, show='headings',
                                yscrollcommand=scrollbar.set, selectmode='extended')
        scrollbar.config(command=self.tree.yview)
        
        anchos = [80, 250, 150, 150, 150, 150]
        for col, ancho in zip(columnas, anchos):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=ancho, anchor='center')
        
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        
        # Frame de botones
        button_frame = tk.Frame(main_frame, bg='#ecf0f1')
        button_frame.pack(fill='x', pady=10)
        
        botones = [
            ("Regresar", self.volver, '#95a5a6'),
            ("Modificar", self.modificar_ingrediente, '#f39c12'),
            ("Borrar", self.borrar_ingrediente, '#e74c3c'),
            ("Añadir", self.anadir_ingrediente, '#27ae60'),
            ("Importar Excel", self.importar_excel, '#3498db'),
            ("Exportar Excel", self.exportar_excel, '#3498db'),
            ("Registrar Compra", self.registrar_compra, '#9b59b6')
        ]
        
        for texto, comando, color in botones:
            tk.Button(button_frame, text=texto, font=('Arial', 11),
                     bg=color, fg='white', command=comando,
                     width=15, height=2).pack(side='left', padx=5)
        
        self.cargar_ingredientes()
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def limpiar_filtro(self):
        self.search_var.set('')
    
    def cargar_ingredientes(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        db = Database()
        busqueda = f"%{self.search_var.get().lower()}%"
        db.cursor.execute('''
            SELECT id, nombre, unidad_almacen, costo_unitario, 
                   cantidad_stock, gestion_stock
            FROM Ingredientes
            WHERE LOWER(nombre) LIKE ?
            ORDER BY id
        ''', (busqueda,))
        
        ingredientes = db.cursor.fetchall()
        db.cerrar()
        
        for ing in ingredientes:
            id_ing, nombre, unidad, costo, stock, gestion = ing
            gestion_texto = "Sí" if gestion else "No"
            
            self.tree.insert('', 'end', values=(
                id_ing, nombre, unidad, f"${costo:,.2f}",
                f"{stock:,.2f}", gestion_texto
            ))
    
    def on_select(self, event):
        self.ingredientes_seleccionados = self.tree.selection()
    
    def anadir_ingrediente(self):
        DialogoIngrediente(self.root, None, self.cargar_ingredientes)
    
    def modificar_ingrediente(self):
        if not self.ingredientes_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona un ingrediente")
            return
        
        item = self.ingredientes_seleccionados[0]
        id_ingrediente = self.tree.item(item)['values'][0]
        DialogoIngrediente(self.root, id_ingrediente, self.cargar_ingredientes)
    
    def borrar_ingrediente(self):
        if not self.ingredientes_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona al menos un ingrediente")
            return
        
        if not messagebox.askyesno("Confirmar", 
                                   f"¿Borrar {len(self.ingredientes_seleccionados)} ingrediente(s)?"):
            return
        
        db = Database()
        for item in self.ingredientes_seleccionados:
            id_ingrediente = self.tree.item(item)['values'][0]
            # Borrar recetas asociadas
            db.cursor.execute('DELETE FROM Recetas WHERE id_ingrediente = ?', (id_ingrediente,))
            # Borrar ingrediente
            db.cursor.execute('DELETE FROM Ingredientes WHERE id = ?', (id_ingrediente,))
        
        db.conn.commit()
        db.cerrar()
        self.cargar_ingredientes()
        messagebox.showinfo("Éxito", "Ingrediente(s) eliminado(s)")
    
    def registrar_compra(self):
        if not self.ingredientes_seleccionados:
            messagebox.showwarning("Advertencia", "Selecciona un ingrediente")
            return
        
        item = self.ingredientes_seleccionados[0]
        valores = self.tree.item(item)['values']
        id_ingrediente = valores[0]
        nombre_ingrediente = valores[1]
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Registrar Compra")
        dialog.geometry("350x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        x = (dialog.winfo_screenwidth() // 2) - 175
        y = (dialog.winfo_screenheight() // 2) - 75
        dialog.geometry(f'350x150+{x}+{y}')
        
        tk.Label(dialog, text=f"Ingrediente: {nombre_ingrediente}", 
                font=('Arial', 12)).pack(pady=10)
        tk.Label(dialog, text="Cantidad comprada:", 
                font=('Arial', 11)).pack(pady=5)
        
        cantidad_entry = tk.Entry(dialog, font=('Arial', 12), width=15)
        cantidad_entry.pack(pady=5)
        cantidad_entry.focus()
        
        def guardar():
            try:
                cantidad = float(cantidad_entry.get())
                if cantidad <= 0:
                    raise ValueError
                
                db = Database()
                db.cursor.execute('''
                    UPDATE Ingredientes 
                    SET cantidad_stock = cantidad_stock + ?
                    WHERE id = ?
                ''', (cantidad, id_ingrediente))
                db.conn.commit()
                db.cerrar()
                
                dialog.destroy()
                self.cargar_ingredientes()
                messagebox.showinfo("Éxito", "Compra registrada")
            except:
                messagebox.showerror("Error", "Cantidad inválida")
        
        tk.Button(dialog, text="Guardar", command=guardar, 
                 bg='#27ae60', fg='white', width=10).pack(pady=10)
    
    def importar_excel(self):
        archivo = filedialog.askopenfilename(
            title="Seleccionar archivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        
        if not archivo:
            return
        
        try:
            df = pd.read_excel(archivo)
            db = Database()
            
            for _, row in df.iterrows():
                db.cursor.execute('''
                    INSERT INTO Ingredientes (nombre, costo_unitario, unidad_almacen,
                                            cantidad_stock, gestion_stock)
                    VALUES (?, ?, ?, ?, ?)
                ''', (row.get('nombre', ''), row.get('costo_unitario', 0),
                     row.get('unidad_almacen', 'Kg'), row.get('cantidad_stock', 0),
                     1 if row.get('gestion_stock', 'No') == 'Sí' else 0))
            
            db.conn.commit()
            db.cerrar()
            self.cargar_ingredientes()
            messagebox.showinfo("Éxito", "Ingredientes importados")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {str(e)}")
    
    def exportar_excel(self):
        archivo = filedialog.asksaveasfilename(
            title="Guardar como",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")]
        )
        
        if not archivo:
            return
        
        try:
            db = Database()
            db.cursor.execute('''
                SELECT nombre, unidad_almacen, costo_unitario, cantidad_stock,
                       CASE WHEN gestion_stock = 1 THEN 'Sí' ELSE 'No' END
                FROM Ingredientes
            ''')
            
            datos = db.cursor.fetchall()
            db.cerrar()
            
            df = pd.DataFrame(datos, columns=[
                'nombre', 'unidad_almacen', 'costo_unitario', 
                'cantidad_stock', 'gestion_stock'
            ])
            
            df.to_excel(archivo, index=False)
            messagebox.showinfo("Éxito", "Ingredientes exportados")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {str(e)}")
    
    def volver(self):
        self.root.destroy()
        self.parent.deiconify()

# ==================== DIÁLOGO INGREDIENTE ====================
class DialogoIngrediente:
    def __init__(self, parent, id_ingrediente, callback):
        self.parent = parent
        self.id_ingrediente = id_ingrediente
        self.callback = callback
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Modificar Ingrediente" if id_ingrediente else "Agregar Ingrediente")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        x = (self.dialog.winfo_screenwidth() // 2) - 250
        y = (self.dialog.winfo_screenheight() // 2) - 200
        self.dialog.geometry(f'500x400+{x}+{y}')
        
        main_frame = tk.Frame(self.dialog, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Cargar datos si es edición
        if id_ingrediente:
            db = Database()
            db.cursor.execute('''
                SELECT nombre, costo_unitario, unidad_almacen, 
                       cantidad_stock, gestion_stock
                FROM Ingredientes WHERE id = ?
            ''', (id_ingrediente,))
            datos = db.cursor.fetchone()
            db.cerrar()
        else:
            datos = ('', 0, 'Kg', 0, 0)
        
        # Campos
        tk.Label(main_frame, text="ID:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=0, column=0, sticky='e', padx=5, pady=10)
        tk.Label(main_frame, text=str(id_ingrediente) if id_ingrediente else "Auto", 
                font=('Arial', 11), bg='#ecf0f1').grid(row=0, column=1, sticky='w', padx=5)
        
        tk.Label(main_frame, text="Nombre:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=1, column=0, sticky='e', padx=5, pady=10)
        self.nombre_entry = tk.Entry(main_frame, font=('Arial', 11), width=30)
        self.nombre_entry.insert(0, datos[0])
        self.nombre_entry.grid(row=1, column=1, columnspan=2, sticky='w', padx=5)
        
        tk.Label(main_frame, text="Costo Unitario:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=2, column=0, sticky='e', padx=5, pady=10)
        self.costo_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.costo_entry.insert(0, str(datos[1]))
        self.costo_entry.grid(row=2, column=1, sticky='w', padx=5)
        
        # Unidad de almacén
        tk.Label(main_frame, text="U. Almacén:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=3, column=0, sticky='e', padx=5, pady=10)
        self.unidad_var = tk.StringVar(value=datos[2])
        unidad_frame = tk.Frame(main_frame, bg='#ecf0f1')
        unidad_frame.grid(row=3, column=1, columnspan=2, sticky='w', padx=5)
        for unidad in ['Pza', 'Kg', 'L']:
            tk.Radiobutton(unidad_frame, text=unidad, variable=self.unidad_var,
                          value=unidad, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        
        tk.Label(main_frame, text="Cantidad en Stock:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=4, column=0, sticky='e', padx=5, pady=10)
        self.stock_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.stock_entry.insert(0, str(datos[3]))
        self.stock_entry.grid(row=4, column=1, sticky='w', padx=5)
        
        # Gestión de stock
        tk.Label(main_frame, text="Gestión en stock:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=5, column=0, sticky='e', padx=5, pady=10)
        self.gestion_var = tk.BooleanVar(value=bool(datos[4]))
        gestion_frame = tk.Frame(main_frame, bg='#ecf0f1')
        gestion_frame.grid(row=5, column=1, columnspan=2, sticky='w', padx=5)
        tk.Radiobutton(gestion_frame, text="Sí", variable=self.gestion_var,
                      value=True, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        tk.Radiobutton(gestion_frame, text="No", variable=self.gestion_var,
                      value=False, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        
        # Botones
        btn_frame = tk.Frame(main_frame, bg='#ecf0f1')
        btn_frame.grid(row=6, column=0, columnspan=3, pady=30)
        
        tk.Button(btn_frame, text="Aceptar", font=('Arial', 12), bg='#27ae60',
                 fg='white', command=self.guardar, width=12, height=2).pack(side='left', padx=10)
        tk.Button(btn_frame, text="Cancelar", font=('Arial', 12), bg='#95a5a6',
                 fg='white', command=self.dialog.destroy, width=12, height=2).pack(side='left', padx=10)
    
    def guardar(self):
        try:
            nombre = self.nombre_entry.get().strip()
            costo = float(self.costo_entry.get())
            stock = float(self.stock_entry.get())
            
            if not nombre:
                raise ValueError("El nombre es requerido")
            if costo < 0 or stock < 0:
                raise ValueError("Los valores deben ser positivos")
            
            db = Database()
            
            if self.id_ingrediente:
                db.cursor.execute('''
                    UPDATE Ingredientes 
                    SET nombre = ?, costo_unitario = ?, unidad_almacen = ?,
                        cantidad_stock = ?, gestion_stock = ?
                    WHERE id = ?
                ''', (nombre, costo, self.unidad_var.get(), stock,
                     1 if self.gestion_var.get() else 0, self.id_ingrediente))
            else:
                db.cursor.execute('''
                    INSERT INTO Ingredientes (nombre, costo_unitario, unidad_almacen,
                                            cantidad_stock, gestion_stock)
                    VALUES (?, ?, ?, ?, ?)
                ''', (nombre, costo, self.unidad_var.get(), stock,
                     1 if self.gestion_var.get() else 0))
            
            db.conn.commit()
            db.cerrar()
            
            self.dialog.destroy()
            self.callback()
            messagebox.showinfo("Éxito", "Ingrediente guardado")
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {str(e)}")

# ==================== VENTANA RECETAS ====================
class VentanaRecetas:
    def __init__(self, root, parent):
        self.root = root
        self.parent = parent
        self.root.title("Recetas")
        self.root.geometry("1200x700")
        self.centrar_ventana(1200, 700)
        self.root.configure(bg='#ecf0f1')
        self.root.protocol("WM_DELETE_WINDOW", self.volver)
        
        self.recetas_seleccionadas = []
        
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Título
        tk.Label(main_frame, text="Recetas", font=('Arial', 24, 'bold'),
                bg='#ecf0f1').pack(pady=10)
        
        # Barra de búsqueda
        search_frame = tk.Frame(main_frame, bg='#ecf0f1')
        search_frame.pack(fill='x', pady=10)
        
        tk.Label(search_frame, text="Buscar:", font=('Arial', 12),
                bg='#ecf0f1').pack(side='left', padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.cargar_recetas())
        tk.Entry(search_frame, textvariable=self.search_var, font=('Arial', 12),
                width=40).pack(side='left', padx=5)
        tk.Button(search_frame, text="Limpiar Filtro", font=('Arial', 10),
                 bg='#95a5a6', fg='white', command=self.limpiar_filtro).pack(side='left', padx=5)
        
        # Tabla de recetas
        table_frame = tk.Frame(main_frame, bg='white')
        table_frame.pack(fill='both', expand=True, pady=10)
        
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side='right', fill='y')
        
        columnas = ('ID Receta', 'Producto', 'Ingrediente', 'Cantidad Requerida', 
                   'Unidad Porcionamiento')
        self.tree = ttk.Treeview(table_frame, columns=columnas, show='headings',
                                yscrollcommand=scrollbar.set, selectmode='extended')
        scrollbar.config(command=self.tree.yview)
        
        anchos = [100, 250, 250, 180, 180]
        for col, ancho in zip(columnas, anchos):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=ancho, anchor='center')
        
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        
        # Frame de botones
        button_frame = tk.Frame(main_frame, bg='#ecf0f1')
        button_frame.pack(fill='x', pady=10)
        
        botones = [
            ("Regresar", self.volver, '#95a5a6'),
            ("Modificar", self.modificar_receta, '#f39c12'),
            ("Borrar", self.borrar_receta, '#e74c3c'),
            ("Añadir", self.anadir_receta, '#27ae60'),
            ("Importar Excel", self.importar_excel, '#3498db'),
            ("Exportar Excel", self.exportar_excel, '#3498db')
        ]
        
        for texto, comando, color in botones:
            tk.Button(button_frame, text=texto, font=('Arial', 11),
                     bg=color, fg='white', command=comando,
                     width=15, height=2).pack(side='left', padx=5)
        
        self.cargar_recetas()
    
    def centrar_ventana(self, ancho, alto):
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f'{ancho}x{alto}+{x}+{y}')
    
    def limpiar_filtro(self):
        self.search_var.set('')
    
    def cargar_recetas(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        db = Database()
        busqueda = f"%{self.search_var.get().lower()}%"
        db.cursor.execute('''
            SELECT r.id, p.nombre, i.nombre, r.cantidad_requerida, r.unidad_porcionamiento
            FROM Recetas r
            JOIN Productos p ON r.id_producto = p.id
            JOIN Ingredientes i ON r.id_ingrediente = i.id
            WHERE LOWER(p.nombre) LIKE ? OR LOWER(i.nombre) LIKE ?
            ORDER BY r.id
        ''', (busqueda, busqueda))
        
        recetas = db.cursor.fetchall()
        db.cerrar()
        
        for receta in recetas:
            id_rec, producto, ingrediente, cantidad, unidad = receta
            self.tree.insert('', 'end', values=(
                id_rec, producto, ingrediente, f"{cantidad:,.2f}", unidad
            ))
    
    def on_select(self, event):
        self.recetas_seleccionadas = self.tree.selection()
    
    def anadir_receta(self):
        DialogoReceta(self.root, None, self.cargar_recetas)
    
    def modificar_receta(self):
        if not self.recetas_seleccionadas:
            messagebox.showwarning("Advertencia", "Selecciona una receta")
            return
        
        item = self.recetas_seleccionadas[0]
        id_receta = self.tree.item(item)['values'][0]
        DialogoReceta(self.root, id_receta, self.cargar_recetas)
    
    def borrar_receta(self):
        if not self.recetas_seleccionadas:
            messagebox.showwarning("Advertencia", "Selecciona al menos una receta")
            return
        
        if not messagebox.askyesno("Confirmar", 
                                   f"¿Borrar {len(self.recetas_seleccionadas)} receta(s)?"):
            return
        
        db = Database()
        for item in self.recetas_seleccionadas:
            id_receta = self.tree.item(item)['values'][0]
            db.cursor.execute('DELETE FROM Recetas WHERE id = ?', (id_receta,))
        
        db.conn.commit()
        db.cerrar()
        self.cargar_recetas()
        messagebox.showinfo("Éxito", "Receta(s) eliminada(s)")
    
    def importar_excel(self):
        archivo = filedialog.askopenfilename(
            title="Seleccionar archivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        
        if not archivo:
            return
        
        try:
            df = pd.read_excel(archivo)
            db = Database()
            
            for _, row in df.iterrows():
                db.cursor.execute('''
                    INSERT INTO Recetas (id_producto, id_ingrediente, 
                                       cantidad_requerida, unidad_porcionamiento)
                    VALUES (?, ?, ?, ?)
                ''', (row.get('id_producto', 0), row.get('id_ingrediente', 0),
                     row.get('cantidad_requerida', 0), row.get('unidad_porcionamiento', 'Kg')))
            
            db.conn.commit()
            db.cerrar()
            self.cargar_recetas()
            messagebox.showinfo("Éxito", "Recetas importadas")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {str(e)}")
    
    def exportar_excel(self):
        archivo = filedialog.asksaveasfilename(
            title="Guardar como",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")]
        )
        
        if not archivo:
            return
        
        try:
            db = Database()
            db.cursor.execute('''
                SELECT r.id, p.nombre, i.nombre, r.cantidad_requerida, r.unidad_porcionamiento
                FROM Recetas r
                JOIN Productos p ON r.id_producto = p.id
                JOIN Ingredientes i ON r.id_ingrediente = i.id
            ''')
            
            datos = db.cursor.fetchall()
            db.cerrar()
            
            df = pd.DataFrame(datos, columns=[
                'id_receta', 'producto', 'ingrediente', 
                'cantidad_requerida', 'unidad_porcionamiento'
            ])
            
            df.to_excel(archivo, index=False)
            messagebox.showinfo("Éxito", "Recetas exportadas")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {str(e)}")
    
    def volver(self):
        self.root.destroy()
        self.parent.deiconify()

# ==================== DIÁLOGO RECETA ====================
class DialogoReceta:
    def __init__(self, parent, id_receta, callback):
        self.parent = parent
        self.id_receta = id_receta
        self.callback = callback
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Modificar Receta" if id_receta else "Agregar Receta")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        x = (self.dialog.winfo_screenwidth() // 2) - 250
        y = (self.dialog.winfo_screenheight() // 2) - 200
        self.dialog.geometry(f'500x400+{x}+{y}')
        
        main_frame = tk.Frame(self.dialog, bg='#ecf0f1')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Cargar datos si es edición
        if id_receta:
            db = Database()
            db.cursor.execute('''
                SELECT id_producto, id_ingrediente, cantidad_requerida, unidad_porcionamiento
                FROM Recetas WHERE id = ?
            ''', (id_receta,))
            datos = db.cursor.fetchone()
            db.cerrar()
        else:
            datos = (None, None, 0, 'Kg')
        
        # ID
        tk.Label(main_frame, text="ID Receta:", font=('Arial', 11), 
                bg='#ecf0f1').grid(row=0, column=0, sticky='e', padx=5, pady=10)
        tk.Label(main_frame, text=str(id_receta) if id_receta else "Auto", 
                font=('Arial', 11), bg='#ecf0f1').grid(row=0, column=1, sticky='w', padx=5)
        
        # Producto
        tk.Label(main_frame, text="Producto:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=1, column=0, sticky='e', padx=5, pady=10)
        
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(main_frame, textvariable=self.producto_var,
                                          font=('Arial', 11), width=25, state='readonly')
        self.producto_combo.grid(row=1, column=1, columnspan=2, sticky='w', padx=5)
        
        # Cargar productos
        db = Database()
        db.cursor.execute('SELECT id, nombre FROM Productos ORDER BY nombre')
        self.productos = db.cursor.fetchall()
        
        self.producto_combo['values'] = [nombre for _, nombre in self.productos]
        if datos[0]:
            for i, (id_p, _) in enumerate(self.productos):
                if id_p == datos[0]:
                    self.producto_combo.current(i)
                    break
        elif self.productos:
            self.producto_combo.current(0)
        
        # Ingrediente
        tk.Label(main_frame, text="Ingrediente:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=2, column=0, sticky='e', padx=5, pady=10)
        
        self.ingrediente_var = tk.StringVar()
        self.ingrediente_combo = ttk.Combobox(main_frame, textvariable=self.ingrediente_var,
                                             font=('Arial', 11), width=25, state='readonly')
        self.ingrediente_combo.grid(row=2, column=1, columnspan=2, sticky='w', padx=5)
        
        # Cargar ingredientes
        db.cursor.execute('SELECT id, nombre FROM Ingredientes ORDER BY nombre')
        self.ingredientes = db.cursor.fetchall()
        db.cerrar()
        
        self.ingrediente_combo['values'] = [nombre for _, nombre in self.ingredientes]
        if datos[1]:
            for i, (id_i, _) in enumerate(self.ingredientes):
                if id_i == datos[1]:
                    self.ingrediente_combo.current(i)
                    break
        elif self.ingredientes:
            self.ingrediente_combo.current(0)
        
        # Cantidad requerida
        tk.Label(main_frame, text="Cantidad Requerida:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=3, column=0, sticky='e', padx=5, pady=10)
        self.cantidad_entry = tk.Entry(main_frame, font=('Arial', 11), width=15)
        self.cantidad_entry.insert(0, str(datos[2]))
        self.cantidad_entry.grid(row=3, column=1, sticky='w', padx=5)
        
        # Unidad de porcionamiento
        tk.Label(main_frame, text="Unidad Porcionamiento:", font=('Arial', 11),
                bg='#ecf0f1').grid(row=4, column=0, sticky='e', padx=5, pady=10)
        
        self.unidad_var = tk.StringVar(value=datos[3])
        unidad_frame = tk.Frame(main_frame, bg='#ecf0f1')
        unidad_frame.grid(row=4, column=1, columnspan=2, sticky='w', padx=5)
        
        for unidad in ['Pza', 'Kg', 'L']:
            tk.Radiobutton(unidad_frame, text=unidad, variable=self.unidad_var,
                          value=unidad, font=('Arial', 10), bg='#ecf0f1').pack(side='left', padx=5)
        
        # Botones
        btn_frame = tk.Frame(main_frame, bg='#ecf0f1')
        btn_frame.grid(row=5, column=0, columnspan=3, pady=30)
        
        tk.Button(btn_frame, text="Aceptar", font=('Arial', 12), bg='#27ae60',
                 fg='white', command=self.guardar, width=12, height=2).pack(side='left', padx=10)
        tk.Button(btn_frame, text="Cancelar", font=('Arial', 12), bg='#95a5a6',
                 fg='white', command=self.dialog.destroy, width=12, height=2).pack(side='left', padx=10)
    
    def guardar(self):
        try:
            idx_producto = self.producto_combo.current()
            idx_ingrediente = self.ingrediente_combo.current()
            cantidad = float(self.cantidad_entry.get())
            
            if idx_producto < 0 or idx_ingrediente < 0:
                raise ValueError("Selecciona producto e ingrediente")
            if cantidad <= 0:
                raise ValueError("La cantidad debe ser mayor a 0")
            
            id_producto = self.productos[idx_producto][0]
            id_ingrediente = self.ingredientes[idx_ingrediente][0]
            
            db = Database()
            
            if self.id_receta:
                db.cursor.execute('''
                    UPDATE Recetas 
                    SET id_producto = ?, id_ingrediente = ?, 
                        cantidad_requerida = ?, unidad_porcionamiento = ?
                    WHERE id = ?
                ''', (id_producto, id_ingrediente, cantidad, 
                     self.unidad_var.get(), self.id_receta))
            else:
                db.cursor.execute('''
                    INSERT INTO Recetas (id_producto, id_ingrediente, 
                                       cantidad_requerida, unidad_porcionamiento)
                    VALUES (?, ?, ?, ?)
                ''', (id_producto, id_ingrediente, cantidad, self.unidad_var.get()))
            
            db.conn.commit()
            db.cerrar()
            
            self.dialog.destroy()
            self.callback()
            messagebox.showinfo("Éxito", "Receta guardada")
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {str(e)}")

# ==================== FUNCIONES PRINCIPALES ====================
def verificar_dinero_inicial():
    """Verifica si ya se ingresó el dinero en caja hoy"""
    db = Database()
    db.cursor.execute("SELECT valor FROM Configuracion WHERE clave = 'fecha_ultimo_ingreso'")
    result = db.cursor.fetchone()
    db.cerrar()
    
    fecha_hoy = datetime.now().strftime('%Y-%m-%d')
    
    if not result or result[0] != fecha_hoy:
        # Pedir dinero en caja
        root = tk.Tk()
        VentanaDineroCaja(root, abrir_menu_principal)
        root.mainloop()
    else:
        # Ir directo al menú
        abrir_menu_principal()

def abrir_menu_principal():
    """Abre el menú principal"""
    root = tk.Tk()
    MenuPrincipal(root)
    root.mainloop()

# ==================== MAIN ====================
if __name__ == "__main__":
    # Inicializar base de datos
    db = Database()
    db.cerrar()
    
    # Ventana de bienvenida
    root = tk.Tk()
    VentanaBienvenida(root)
    root.mainloop()