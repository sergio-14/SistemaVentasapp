# inventory_manager.py

from collections import deque
from typing import Dict
from datetime import datetime

# Asume que DBManager está disponible
from database.db_manager import DBManager 

class GestionProductosQueue:
    """Gestiona una cola (Queue) de productos que necesitan reposición (FIFO)."""

    def __init__(self, db_manager: DBManager):
        self.db = db_manager
        # Inicializa la cola usando deque para operaciones eficientes de encolado/desencolado
        # Almacenará diccionarios con la información del producto.
        self.productos_criticos: deque[Dict] = deque() 
        # Límite bajo de stock para activar la alerta
        self.LIMITE_STOCK_CRITICO = 5 
        print(f"📦 Gestor de Productos inicializado. Límite Crítico: {self.LIMITE_STOCK_CRITICO}")

    def verificar_stock_y_encolar(self):
        """
        Busca productos con stock igual o menor al límite crítico.
        Los añade a la cola si no están ya en ella.
        """
        # 1. Obtener los productos críticos de la base de datos
        query = "SELECT id_producto, nombre, stock_actual FROM Productos WHERE stock_actual <= ?"
        productos_bajos = self.db.fetch_data(query, (self.LIMITE_STOCK_CRITICO,))

        # 2. Identificar qué productos ya están en la cola para evitar duplicados
        productos_en_cola_ids = {p['id_producto'] for p in self.productos_criticos}
        productos_nuevos_encolados = 0

        for id_prod, nombre, stock in productos_bajos:
            if id_prod not in productos_en_cola_ids:
                producto_info = {
                    'id_producto': id_prod,
                    'nombre': nombre,
                    'stock': stock,
                    'fecha_deteccion': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                # Añadir a la cola por la derecha (append)
                self.productos_criticos.append(producto_info)
                productos_nuevos_encolados += 1
                
        print(f"✅ Verificación de stock completada. Productos en cola: {len(self.productos_criticos)} (Nuevos: {productos_nuevos_encolados})")
        return productos_nuevos_encolados

    def procesar_reposicion(self, cantidad_a_reponer=10):
        """
        Saca el producto más antiguo (FIFO) de la cola y simula su reposición.
        Actualiza el stock en la base de datos.
        """
        if not self.productos_criticos:
            return "La cola de reposición está vacía."

        # Sacar el primer producto (FIFO: First In, First Out)
        producto_a_reponer = self.productos_criticos.popleft()
        id_prod = producto_a_reponer['id_producto']
        nombre = producto_a_reponer['nombre']
        
        # Lógica de reposición: Aumentar el stock en la base de datos
        self.db.execute_query(
            "UPDATE Productos SET stock_actual = stock_actual + ? WHERE id_producto = ?",
            (cantidad_a_reponer, id_prod)
        )
        
        # Retornar mensaje de éxito
        return f"🚨 Reposición procesada (FIFO): {nombre}. Se agregaron {cantidad_a_reponer} unidades. Nuevo stock actualizado en DB."

    def obtener_cola_info(self):
        """Devuelve una copia de la cola para ser mostrada en la UI."""
        return list(self.productos_criticos)