# database/db_manager.py
import sqlite3
import os
import random
from datetime import datetime, timedelta

class DBManager:
    """Clase para manejar la conexión a la base de datos y generar seed data.
       Ahora incluye TipoProducto, Clientes y actualiza stock al generar ventas.
    """

    def __init__(self, db_name='database/ventas_data.db'):
        self.db_name = db_name
        self.connection = None
        self.cursor = None

    def connect(self):
        """Establece la conexión a la base de datos y crea tablas si es necesario."""
        try:
            os.makedirs(os.path.dirname(self.db_name), exist_ok=True)
            self.connection = sqlite3.connect(self.db_name)
            self.cursor = self.connection.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON;")
            self.create_tables()
            return True
        except sqlite3.Error as e:
            print(f"❌ Error crítico al conectar con SQLite: {e}")
            return False

    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None
            self.cursor = None

    def create_tables(self):
        """Crea las tablas (incluye Clientes, TipoProducto y relaciones)."""
        sql_commands = """
        CREATE TABLE IF NOT EXISTS Tiendas (
            id_tienda INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            direccion TEXT
        );

        CREATE TABLE IF NOT EXISTS Clientes (
            id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            contacto TEXT
        );

        CREATE TABLE IF NOT EXISTS TipoProducto (
            id_tipo INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Productos (
            id_producto INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT,
            costo REAL,
            precio_venta REAL NOT NULL,
            stock_actual INTEGER DEFAULT 0,
            tipo_id INTEGER NULL,
            FOREIGN KEY (tipo_id) REFERENCES TipoProducto(id_tipo)
        );

        CREATE TABLE IF NOT EXISTS Ventas (
            id_venta INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_hora TEXT NOT NULL,
            id_tienda INTEGER NOT NULL,
            id_cliente INTEGER NULL, -- Usamos NULL y ALTER TABLE para compatibilidad
            total REAL NOT NULL,
            FOREIGN KEY (id_tienda) REFERENCES Tiendas(id_tienda),
            FOREIGN KEY (id_cliente) REFERENCES Clientes(id_cliente)
        );

        CREATE TABLE IF NOT EXISTS DetalleVenta (
            id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
            id_venta INTEGER NOT NULL,
            id_producto INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario_venta REAL NOT NULL,
            FOREIGN KEY (id_venta) REFERENCES Ventas(id_venta),
            FOREIGN KEY (id_producto) REFERENCES Productos(id_producto)
        );
        """
        try:
            self.cursor.executescript(sql_commands)
            self.connection.commit()
            print("✅ Tablas verificadas/creadas exitosamente.")

            # Migration: Ensure id_cliente exists in Ventas for existing databases
            self.cursor.execute("PRAGMA table_info(Ventas);")
            columns = [col[1] for col in self.cursor.fetchall()]
            if 'id_cliente' not in columns:
                print("🛠️ Agregando columna 'id_cliente' a la tabla 'Ventas'.")
                # Lo hacemos nullable para no romper datos semilla anteriores
                self.cursor.execute("ALTER TABLE Ventas ADD COLUMN id_cliente INTEGER REFERENCES Clientes(id_cliente);")
                self.connection.commit()

        except sqlite3.Error as e:
            print(f"❌ Error al crear las tablas: {e}")

    # utilidades
    def execute_query(self, query, params=()):
        """Ejecuta INSERT/UPDATE/DELETE y retorna lastrowid (o None si falla)."""
        if not self.connection:
            return None
        try:
            self.cursor.execute(query, params)
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error:
            return None

    def fetch_data(self, query, params=()):
        if not self.connection:
            return []
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            print(f"❌ Error al obtener datos: {e}")
            return []

    # ----------------------------------------------------
    # SEED
    # ----------------------------------------------------
    def seed_data(self):
        """Inserta seed: Tiendas, Clientes, TipoProducto, Productos y Ventas, actualizando stock."""
        # Evitar duplicado: si hay tiendas => asumimos seed ya aplicado
        try:
            cnt = self.fetch_data("SELECT COUNT(*) FROM Tiendas")[0][0]
            if cnt > 0:
                print("🔔 Datos semilla ya existen. Omitiendo la inserción.")
                return
        except Exception:
            pass

        print("🧬 Generando datos semilla (40 días de ventas)...")

        # 1) Tiendas (2)
        tiendas = [
            ("Central", "Av. Principal 123"),
            ("Sucursal Norte", "Calle Norte 45")
        ]
        tienda_ids = []
        for t in tiendas:
            tid = self.execute_query("INSERT INTO Tiendas (nombre, direccion) VALUES (?, ?)", t)
            if tid:
                tienda_ids.append(tid)

        # 2) Clientes (4)
        clientes = [
            ("Juan Pérez", "juan.perez@email.com"),
            ("Maria López", "+56912345678"),
            ("Andrés Soto", "andres_soto@web.cl"),
            ("Elena Rojas", "elena_rojas@corp.com")
        ]
        cliente_ids = []
        for c in clientes:
            cid = self.execute_query("INSERT INTO Clientes (nombre, contacto) VALUES (?, ?)", c)
            if cid:
                cliente_ids.append(cid)

        # 3) Tipos de producto
        tipos = ["Electrónica", "Periféricos", "Cables", "Audio"]
        tipo_ids = []
        for tp in tipos:
            tid = self.execute_query("INSERT INTO TipoProducto (nombre) VALUES (?)", (tp,))
            if tid:
                tipo_ids.append(tid)

        # 4) Productos (6) asociados a un tipo y con stock inicial
        # Formato: (nombre, descripcion, costo, precio_venta, stock_actual, tipo_index)
        productos_info = [
            ("Laptop Económica", '15" 8GB RAM, 256GB SSD', 300.00, 450.00, 50, 0),   # Electrónica
            ("Monitor 27\" IPS", "27 pulgadas 1440p", 180.00, 300.00, 60, 0),         # Electrónica
            ("Teclado Mecánico", "Switches azules, retroiluminado", 40.00, 80.00, 120, 1), # Periféricos
            ("Mouse Inalámbrico", "1600 DPI, 2.4GHz", 10.00, 30.00, 200, 1),         # Periféricos
            ("Cable HDMI Premium 2m", "Alta velocidad", 3.00, 15.00, 300, 2),        # Cables
            ("Auriculares Gaming", "Micrófono, cancelación", 25.00, 70.00, 80, 3)   # Audio
        ]
        producto_ids = []
        for p in productos_info:
            tipo_index = p[5]
            tipo_id = tipo_ids[tipo_index] if tipo_index < len(tipo_ids) else None
            pid = self.execute_query(
                "INSERT INTO Productos (nombre, descripcion, costo, precio_venta, stock_actual, tipo_id) VALUES (?, ?, ?, ?, ?, ?)",
                (p[0], p[1], p[2], p[3], p[4], tipo_id)
            )
            if pid:
                producto_ids.append(pid)

        # 5) Ventas y DetalleVenta para 40 días (respetando stock)
        base_date = datetime.now()
        NUM_DAYS = 40
        ventas_totales = 0
        detalles_totales = 0

        for day_offset in range(NUM_DAYS):
            fecha = base_date - timedelta(days=day_offset)
            # cada día 1-3 ventas
            num_sales_per_day = random.randint(1, 3)
            for _ in range(num_sales_per_day):
                tienda_id = random.choice(tienda_ids)
                cliente_id = random.choice(cliente_ids) # Seleccionamos un cliente
                venta_id = self.execute_query(
                    "INSERT INTO Ventas (fecha_hora, id_tienda, id_cliente, total) VALUES (?, ?, ?, ?)", # Actualizada la consulta
                    (fecha.strftime("%Y-%m-%d %H:%M:%S"), tienda_id, cliente_id, 0.0)
                )
                if not venta_id:
                    continue

                ventas_totales += 1
                # detalles: 1-3 productos distintos preferentemente con stock
                num_details = random.randint(1, 3)
                # elegimos candidatos que tengan stock > 0
                available_rows = self.fetch_data("SELECT id_producto, stock_actual FROM Productos WHERE stock_actual > 0")
                if not available_rows:
                    # no hay stock en ningún producto, borrar venta (o dejar total 0)
                    # opcional: eliminamos la venta creada para no dejar ventas vacías
                    self.execute_query("DELETE FROM Ventas WHERE id_venta = ?", (venta_id,))
                    ventas_totales -= 1
                    continue

                available_ids = [row[0] for row in available_rows]
                chosen = random.sample(available_ids, k=min(num_details, len(available_ids)))
                total_venta = 0.0

                for producto_id in chosen:
                    # obtener stock actual del producto desde BD
                    row = self.fetch_data("SELECT stock_actual, precio_venta FROM Productos WHERE id_producto = ?", (producto_id,))
                    if not row:
                        continue
                    stock_actual, precio_unitario = row[0]
                    if stock_actual <= 0:
                        continue

                    cantidad = random.randint(1, 4)
                    # no vender más que el stock disponible
                    if cantidad > stock_actual:
                        cantidad = stock_actual

                    # si cantidad es 0 después del ajuste, saltar
                    if cantidad <= 0:
                        continue

                    subtotal = cantidad * precio_unitario
                    total_venta += subtotal

                    det_id = self.execute_query(
                        "INSERT INTO DetalleVenta (id_venta, id_producto, cantidad, precio_unitario_venta) VALUES (?, ?, ?, ?)",
                        (venta_id, producto_id, cantidad, precio_unitario)
                    )
                    if det_id:
                        detalles_totales += 1
                        # actualizar stock en la tabla Productos
                        new_stock = stock_actual - cantidad
                        self.execute_query("UPDATE Productos SET stock_actual = ? WHERE id_producto = ?", (new_stock, producto_id))

                # Si total_venta es 0 (por ejemplo todos los productos elegidos tenían 0 stock), eliminar la venta
                if total_venta <= 0:
                    self.execute_query("DELETE FROM DetalleVenta WHERE id_venta = ?", (venta_id,))
                    self.execute_query("DELETE FROM Ventas WHERE id_venta = ?", (venta_id,))
                    ventas_totales -= 1
                else:
                    # actualizar total de la venta
                    self.execute_query("UPDATE Ventas SET total = ? WHERE id_venta = ?", (round(total_venta, 2), venta_id))

        print(f"✅ Seed completado: {ventas_totales} ventas creadas y {detalles_totales} detalles insertados.")
        print(f"Tiendas: {len(tienda_ids)}, Clientes: {len(cliente_ids)}, Productos: {len(producto_ids)}, Tipos: {len(tipo_ids)}")

# ----------------------------------------------------
# EJECUCIÓN
# ----------------------------------------------------
if __name__ == "__main__":
    db_path = 'database/ventas_data.db'
    db = DBManager(db_path)
    print("Iniciando conexión...")
    if db.connect():
        db.seed_data()
        print("\n--- Conteo final de registros ---")
        print("Tiendas:", db.fetch_data("SELECT COUNT(*) FROM Tiendas")[0][0])
        print("Tipos de Producto:", db.fetch_data("SELECT COUNT(*) FROM TipoProducto")[0][0])
        print("Productos:", db.fetch_data("SELECT COUNT(*) FROM Productos")[0][0])
        print("Ventas:", db.fetch_data("SELECT COUNT(*) FROM Ventas")[0][0])
        print("DetalleVenta:", db.fetch_data("SELECT COUNT(*) FROM DetalleVenta")[0][0])
    db.close()
    print("Proceso finalizado.")