# optimization_manager.py

from typing import List, Dict
from database.db_manager import DBManager 

class ProductOptimizer:
    """Clase para clasificar productos por rendimiento de ventas."""

    def __init__(self, db_manager: DBManager):
        self.db = db_manager

    def rank_products_by_revenue(self) -> List[Dict]:
        """
        Algoritmo de Optimización: Clasifica los productos por el ingreso total generado.
        
        La optimización se logra identificando los productos que maximizan la ganancia.
        """
        # Consulta SQL para calcular el ingreso total por producto
        query = """
        SELECT 
            p.id_producto,
            p.nombre,
            SUM(dv.cantidad * dv.precio_unitario_venta) AS Ingreso_Total,
            SUM(dv.cantidad) AS Cantidad_Vendida,
            p.stock_actual
        FROM Productos p
        JOIN DetalleVenta dv ON p.id_producto = dv.id_producto
        GROUP BY p.id_producto, p.nombre, p.stock_actual
        ORDER BY Ingreso_Total DESC; -- El algoritmo de Ranking (Sorting) ocurre en la DB
        """
        
        rows = self.db.fetch_data(query)
        
        # Convertir a una lista de diccionarios
        productos_ranking = []
        for id_prod, nombre, ingreso, cantidad, stock in rows:
            productos_ranking.append({
                'id_producto': id_prod,
                'nombre': nombre,
                'ingreso_total': round(ingreso, 2),
                'cantidad_vendida': cantidad,
                'stock_actual': stock
            })
            
        # ⚠️ Si tu DB no soporta ORDER BY, podrías aplicar el Sorting en Python:
        # productos_ranking.sort(key=lambda p: p['ingreso_total'], reverse=True)
        
        return productos_ranking

    def get_top_n_products(self, n: int = 5) -> List[Dict]:
        """
        Algoritmo de Búsqueda: Obtiene los N productos con mayor ingreso.
        
        Como la lista ya está ordenada (optimizada), la búsqueda es trivial
        (tomar los primeros N elementos).
        """
        ranking = self.rank_products_by_revenue()
        
        # Búsqueda Lineal implícita: Tomar los primeros N elementos de la lista optimizada
        return ranking[:n]