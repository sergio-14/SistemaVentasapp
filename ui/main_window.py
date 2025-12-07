# ui/main_window.py (Controller/View)

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QMessageBox, QSizePolicy, QHeaderView,
    QDialog, QFormLayout, QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox,
    QTextEdit, QDialogButtonBox, QFrame
)

from typing import List, Dict
from PyQt6.QtCore import (
    Qt, 
    QBuffer, 
    QIODevice,
    QByteArray
)
from PyQt6.QtGui import QPixmap 

from datetime import datetime
from ui.inventory_manager import GestionProductosQueue
from ui.optimization_manager import ProductOptimizer

# Importar las clases de los nuevos archivos
from database.db_manager import DBManager
from ui.ui_components import ModernButton, SidebarButton
from ui.dialogs import DetalleVentaDialog
from analysis.forecaster import SalesForecaster 

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Gestión de Ventas")
        self.setGeometry(100, 100, 1400, 800)

        # 1. DB: Inicialización y conexión (SOLO UNA VEZ)
        self.db_manager = DBManager('database/ventas_data.db')
        connected = self.db_manager.connect()
        
        # 2. Inicializar el Forecaster (DEBE ser después de DBManager)
        self.forecaster = SalesForecaster(self.db_manager) 

        
        self.gestor_reposicion = GestionProductosQueue(self.db_manager)
        self.optimizador = ProductOptimizer(self.db_manager)
        
        # 3. Inicializar variables de estado
        self.current_view = None
        self.sidebar_buttons = []
        self.search_bar_widget = None 

        # 4. Construir la interfaz
        # AQUI se crean self.btn_forecast y self.status_label
        self._build_ui()
        
        # 5. Conectar la señal del botón (DEBE ser después de _build_ui)
        # Ahora que self.btn_forecast existe, podemos conectarlo.
        self.btn_forecast.clicked.connect(self.show_forecast_dialog) 

        # 6. Finalizar
        self.status_label.setText("● Conectado" if connected else "● Desconectado")
        self.show_ventas()

    def _build_ui(self):
        # ... (La construcción de la UI se mantiene igual) ...
        # Widget central
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # === SIDEBAR ===
        sidebar = QWidget()
        sidebar.setFixedWidth(280)
        sidebar.setStyleSheet("""
            QWidget {
                background-color: white;
                border-right: 1px solid #e5e7eb;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 30, 20, 20)
        sidebar_layout.setSpacing(10)

        # Logo/Título
        logo_label = QLabel("📊 Sistema Ventas")
        logo_label.setStyleSheet("""
            font-size: 22px;
            font-weight: 700;
            color: #1f2937;
            padding: 10px 0;
            margin-bottom: 20px;
        """)
        sidebar_layout.addWidget(logo_label)

        # Separador
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #e5e7eb;")
        sidebar_layout.addWidget(separator)
        sidebar_layout.addSpacing(10)

        # Botones de navegación (USANDO SidebarButton de ui_components)
        self.btn_ventas = SidebarButton("Ventas", "💰")
        self.btn_productos = SidebarButton("Productos", "📦")
        
        self.btn_productos.clicked.connect(self.show_inventory_dialog) # Conectar al nuevo método

        self.btn_optimizacion = SidebarButton("📊 Optimización", icon_text="🏆")
        self.btn_optimizacion.clicked.connect(self.show_optimization_dialog) 
        
        
        self.btn_tiendas = SidebarButton("Tiendas", "🏪")
        self.btn_tipos = SidebarButton("Tipos de Producto", "🏷️")
        self.btn_clientes = SidebarButton("Clientes", "🧑") 

        self.sidebar_buttons = [self.btn_ventas, self.btn_productos, self.btn_tiendas, self.btn_tipos, self.btn_clientes]

        self.btn_ventas.clicked.connect(lambda: self.show_ventas())
        self.btn_productos.clicked.connect(lambda: self.show_productos())
        self.btn_tiendas.clicked.connect(lambda: self.show_tiendas())
        self.btn_tipos.clicked.connect(lambda: self.show_tipos())
        self.btn_clientes.clicked.connect(lambda: self.show_clientes()) 

        sidebar_layout.addWidget(self.btn_ventas)
        sidebar_layout.addWidget(self.btn_productos)
        sidebar_layout.addWidget(self.btn_optimizacion)
        sidebar_layout.addWidget(self.btn_tiendas)
        sidebar_layout.addWidget(self.btn_tipos)
        sidebar_layout.addWidget(self.btn_clientes) 
        sidebar_layout.addSpacing(20)

        # Separador
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.Shape.HLine)
        separator2.setStyleSheet("background-color: #e5e7eb;")
        sidebar_layout.addWidget(separator2)
        sidebar_layout.addSpacing(10)

        # Botón seed (USANDO ModernButton de ui_components)
        self.btn_seed = ModernButton("🌱 Datos Semilla", primary=False)
        self.btn_seed.clicked.connect(self.run_seed)
        sidebar_layout.addWidget(self.btn_seed)

        # Botón de PRONÓSTICO (USANDO ModernButton de ui_components)
        self.btn_forecast = ModernButton("📈 Pronóstico (Análisis)", primary=True)
        sidebar_layout.addWidget(self.btn_forecast)

        # NOTA: show_forecast_dialog se ha movido fuera de este método.

        sidebar_layout.addStretch()

        # Estado de conexión
        self.status_label = QLabel("● Desconectado")
        self.status_label.setStyleSheet("""
            color: #10b981;
            font-size: 13px;
            font-weight: 600;
            padding: 10px;
            background-color: #f0fdf4;
            border-radius: 6px;
        """)
        sidebar_layout.addWidget(self.status_label)

        main_layout.addWidget(sidebar)

        # === ÁREA PRINCIPAL ===
        content_area = QWidget()
        content_area.setStyleSheet("background-color: #f9fafb;")
        self.content_layout = QVBoxLayout(content_area) 
        self.content_layout.setContentsMargins(30, 30, 30, 30)
        self.content_layout.setSpacing(20)

        # Header con título y botones de acción
        header_layout = QHBoxLayout()
        self.title_label = QLabel("Ventas")
        self.title_label.setStyleSheet("""
            font-size: 28px;
            font-weight: 700;
            color: #111827;
        """)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()

        # Botones de acción (CRUD) (USANDO ModernButton de ui_components)
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(10)

        self.btn_add = ModernButton("+ Agregar", primary=True)
        self.btn_add.clicked.connect(self.add_record)
        
        self.btn_edit = ModernButton("✏️ Editar", primary=False)
        self.btn_edit.clicked.connect(self.edit_record)
        
        self.btn_delete = ModernButton("🗑️ Eliminar", primary=False)
        self.btn_delete.clicked.connect(self.delete_record)

        actions_layout.addWidget(self.btn_add)
        actions_layout.addWidget(self.btn_edit)
        actions_layout.addWidget(self.btn_delete)

        header_layout.addLayout(actions_layout)
        self.content_layout.addLayout(header_layout)

        # Área de Búsqueda 
        self.search_bar_widget = QWidget()
        self.search_bar_widget.setLayout(QHBoxLayout())
        self.search_bar_widget.layout().setContentsMargins(0, 0, 0, 0)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por Tienda o Cliente...")
        self.search_input.setMinimumHeight(40)
        self.search_input.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 1px solid #d1d5db;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        self.search_input.returnPressed.connect(self._run_ventas_search)
        self.search_button = ModernButton("🔍 Buscar", primary=False)
        self.search_button.clicked.connect(self._run_ventas_search)
        self.search_bar_widget.layout().addWidget(self.search_input)
        self.search_bar_widget.layout().addWidget(self.search_button)
        self.content_layout.addWidget(self.search_bar_widget)
        self.search_bar_widget.hide() 

        # Tabla principal con estilo moderno
        self.table = QTableWidget()
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                gridline-color: #f3f4f6;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #dbeafe;
                color: #1e40af;
            }
            QHeaderView::section {
                background-color: #f9fafb;
                color: #374151;
                padding: 12px;
                border: none;
                border-bottom: 2px solid #e5e7eb;
                font-weight: 600;
                font-size: 13px;
            }
        """)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.on_row_selected)
        self.table.setAlternatingRowColors(True)
        self.content_layout.addWidget(self.table) 
        
        main_layout.addWidget(content_area)



    def show_inventory_dialog(self):
        """Muestra el estado de la cola de productos críticos y permite procesar reposición."""
        
        # Diálogo Básico
        dialog = QDialog(self)
        dialog.setWindowTitle("📦 Gestión de Reposición (Cola FIFO)")
        dialog.setMinimumSize(700, 450)
        main_layout = QVBoxLayout(dialog)
        
        # 1. Botón para verificar stock (y llenar la cola)
        verify_btn = ModernButton("🔍 Verificar Stock y Encolar Críticos", primary=True)
        verify_btn.clicked.connect(lambda: self._llenar_cola_y_actualizar(dialog))
        main_layout.addWidget(verify_btn)

        # 2. Tabla para mostrar la Cola
        title_label = QLabel("Productos Pendientes de Reposición (FIFO)")
        title_label.setStyleSheet("font-weight: 600; font-size: 15px;")
        main_layout.addWidget(title_label)
        
        self.queue_table = QTableWidget()
        self._setup_queue_table(self.queue_table)
        main_layout.addWidget(self.queue_table)
        
        # 3. Botón para procesar (desencolar)
        process_btn = ModernButton("➡️ Procesar Siguiente Reposición (FIFO)", primary=False)
        process_btn.clicked.connect(lambda: self._procesar_cola_y_actualizar(dialog))
        main_layout.addWidget(process_btn)
        
        # 4. Cargar datos iniciales
        self._populate_queue_table()
        
        dialog.exec()

    def _setup_queue_table(self, table_widget: QTableWidget):
        """Configura los encabezados de la tabla de la cola."""
        table_widget.setColumnCount(4)
        headers = ["ID Producto", "Nombre", "Stock Actual", "Fecha Detección"]
        table_widget.setHorizontalHeaderLabels(headers)
        header = table_widget.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

    def _populate_queue_table(self):
        """Llena la tabla con el contenido actual de la cola."""
        self.queue_table.clearContents()
        cola_data = self.gestor_reposicion.obtener_cola_info()
        self.queue_table.setRowCount(len(cola_data))
        
        for r, item in enumerate(cola_data):
            self.queue_table.setItem(r, 0, QTableWidgetItem(str(item['id_producto'])))
            self.queue_table.setItem(r, 1, QTableWidgetItem(item['nombre']))
            self.queue_table.setItem(r, 2, QTableWidgetItem(str(item['stock'])))
            self.queue_table.setItem(r, 3, QTableWidgetItem(item['fecha_deteccion']))
        
        if not cola_data:
            self.queue_table.setRowCount(1)
            self.queue_table.setItem(0, 1, QTableWidgetItem("Cola vacía. No hay productos críticos."))

    def _llenar_cola_y_actualizar(self, dialog):
        """Maneja el llenado de la cola y actualiza la UI."""
        nuevos = self.gestor_reposicion.verificar_stock_y_encolar()
        self._populate_queue_table()
        if nuevos > 0:
            QMessageBox.information(dialog, "Stock Verificado", f"Se agregaron {nuevos} nuevos productos a la cola de reposición.")
        else:
            QMessageBox.information(dialog, "Stock Verificado", "No se encontraron nuevos productos críticos o la cola ya contiene todos.")

    def _procesar_cola_y_actualizar(self, dialog):
        """Maneja el procesamiento de la cola y actualiza la UI."""
        mensaje = self.gestor_reposicion.procesar_reposicion()
        self._populate_queue_table()
        
        if "La cola de reposición está vacía" in mensaje:
            QMessageBox.warning(dialog, "Reposición", mensaje)
        else:
            QMessageBox.information(dialog, "Reposición Exitosa", mensaje)

    # -----------------------
    # Análisis y Forecast
    # -----------------------

    def show_optimization_dialog(self):
        """Muestra la clasificación de productos por ingresos (Optimización)."""
        
        top_n = 10 # Mostrar el Top 10
        productos_optimizados = self.optimizador.get_top_n_products(top_n)

        dialog = QDialog(self)
        dialog.setWindowTitle(f"🏆 Top {top_n} Productos por Ingreso (Optimización)")
        dialog.setMinimumSize(800, 600)
        main_layout = QVBoxLayout(dialog)
        
        title_label = QLabel(f"Clasificación Optimizada por Ingreso Total (Top {top_n})")
        title_label.setStyleSheet("font-weight: 700; font-size: 18px; color: #1f2937; margin-bottom: 10px;")
        main_layout.addWidget(title_label)
        
        # 1. Crear Tabla
        table = QTableWidget()
        self._setup_optimization_table(table, productos_optimizados)
        main_layout.addWidget(table)
        
        # 2. Agregar botón de cierre
        close_btn = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_btn.rejected.connect(dialog.reject)
        main_layout.addWidget(close_btn)

        dialog.exec()



    def _setup_optimization_table(self, table_widget: QTableWidget, data: List[Dict]):
        """Configura y llena la tabla de optimización."""
        
        headers = ["Rank", "ID Producto", "Nombre", "Ingreso Total ($)", "Cant. Vendida", "Stock Actual"]
        table_widget.setColumnCount(len(headers))
        table_widget.setRowCount(len(data))
        table_widget.setHorizontalHeaderLabels(headers)
        
        for r, item in enumerate(data):
            table_widget.setItem(r, 0, QTableWidgetItem(str(r + 1)))
            table_widget.setItem(r, 1, QTableWidgetItem(str(item['id_producto'])))
            table_widget.setItem(r, 2, QTableWidgetItem(item['nombre']))
            table_widget.setItem(r, 3, QTableWidgetItem(f"{item['ingreso_total']:.2f}"))
            table_widget.setItem(r, 4, QTableWidgetItem(str(item['cantidad_vendida'])))
            table_widget.setItem(r, 5, QTableWidgetItem(str(item['stock_actual'])))
            
        header = table_widget.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        if not data:
            QMessageBox.information(self, "Optimización", "No hay datos de ventas para clasificar productos.")

    def show_forecast_dialog(self):
        """Muestra la ventana de diálogo con la gráfica de pronóstico y el resumen."""

        # 1. Obtener los datos binarios de la gráfica y el resumen
        forecast_result = self.forecaster.plot_and_forecast_regression(days_to_forecast=30)
        
        if forecast_result is None:
            QMessageBox.information(self, "Análisis", "No hay suficientes datos de ventas para generar la gráfica.")
            return

        image_data = forecast_result['image_data']
        
        # 2. Crear el diálogo modal
        dialog = QDialog(self)
        dialog.setWindowTitle("📈 Pronóstico de Ventas por Regresión Lineal")
        dialog.setMinimumSize(1100, 800) # Aumentar un poco el tamaño
        main_layout = QVBoxLayout(dialog)

        # === 3. RESUMEN DE LA TENDENCIA (NUEVO) ===
        summary_widget = QWidget()
        summary_layout = QVBoxLayout(summary_widget)
        
        # A. Análisis de Tendencia (Usando la pendiente)
        tendencia_label = QLabel(f" Tendencia de Consumo: <b>{forecast_result['tendencia']}</b>")
        tendencia_label.setStyleSheet("font-size: 16px; margin-bottom: 5px;")
        summary_layout.addWidget(tendencia_label)
        
        # B. Pronóstico Porcentual
        signo = "+" if forecast_result['porcentaje_cambio'] >= 0 else ""
        porcentaje_color = "#10b981" if forecast_result['porcentaje_cambio'] >= 0 else "#ef4444"
        
        pronostico_text = (
            f"Se pronostica que para la fecha <b>{forecast_result['fecha_final_pronostico']}</b>, "
            f"las ventas serán de aproximadamente <b>Bs.{forecast_result['valor_pronosticado']:.2f}</b>, "
            f"lo que representa un cambio del <b style='color: {porcentaje_color};'>{signo}{forecast_result['porcentaje_cambio']:.2f}%</b> "
            f"respecto al promedio de ventas reciente."
        )
        
        pronostico_label = QLabel(pronostico_text)
        pronostico_label.setWordWrap(True)
        pronostico_label.setStyleSheet("font-size: 15px; background-color: #f3f4f6; padding: 10px; border-radius: 8px;")
        summary_layout.addWidget(pronostico_label)

        main_layout.addWidget(summary_widget)
        
        # === 4. GRÁFICO ===
        pixmap = QPixmap()
        byte_array = QByteArray(image_data) 
        pixmap.loadFromData(byte_array, b"PNG") 
        image_label = QLabel()
        image_label.setPixmap(pixmap)
        image_label.setScaledContents(True) 

        main_layout.addWidget(image_label)
        
        # 5. Botón de cierre
        close_btn = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_btn.rejected.connect(dialog.reject)
        main_layout.addWidget(close_btn)

        dialog.exec()
    # -----------------------
    # Eventos y Helpers
    # -----------------------
    
    def _set_active_sidebar(self, active_button):
        """Marca el botón activo en el sidebar y oculta/muestra elementos específicos"""
        for btn in self.sidebar_buttons:
            btn.set_active(btn == active_button)

        if hasattr(self, 'search_bar_widget'):
            is_ventas_view = (active_button == self.btn_ventas)
            self.search_bar_widget.setVisible(is_ventas_view)
        
        self.table.clearSelection()

    def on_row_selected(self):
        pass 
    
    def show_detalle_dialog(self, venta_id: int):
        """Muestra el diálogo modal con el detalle de la venta (USANDO DetalleVentaDialog)"""
        # Se pasa la instancia de db_manager para que el diálogo pueda cargar sus datos.
        dialog = DetalleVentaDialog(venta_id, self.db_manager, self)
        dialog.exec()

    def _populate_table(self, table_widget: QTableWidget, rows, headers):
        """Helper genérico para poblar la tabla (para tiendas, productos, tipos, clientes)"""
        table_widget.clear()
        table_widget.setColumnCount(len(headers))
        table_widget.setRowCount(len(rows))
        table_widget.setHorizontalHeaderLabels(headers)

        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                if isinstance(value, float):
                    text = f"{value:.2f}"
                elif value is None:
                    text = ""
                else:
                    text = str(value)
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
                table_widget.setItem(r, c, item)

        header = table_widget.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_widget.resizeRowsToContents()

    def _populate_ventas_table(self, table_widget: QTableWidget, rows, headers):
        """Helper específico para poblar la tabla de ventas (con botón de detalle)"""
        table_widget.clear()
        table_widget.setColumnCount(len(headers))
        table_widget.setRowCount(len(rows))
        table_widget.setHorizontalHeaderLabels(headers)

        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                if isinstance(value, float):
                    text = f"{value:.2f}"
                elif value is None:
                    text = "N/A" 
                else:
                    text = str(value)
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
                table_widget.setItem(r, c, item)
                
            venta_id = row[0] 
            btn = ModernButton("Ver Detalle", primary=False)
            btn.setMinimumWidth(100)
            btn.clicked.connect(lambda _, vid=venta_id: self.show_detalle_dialog(vid))
            
            table_widget.setCellWidget(r, len(headers) - 1, btn)

        header = table_widget.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(len(headers) - 1, QHeaderView.ResizeMode.ResizeToContents)
        table_widget.resizeRowsToContents()

    def closeEvent(self, event):
        try:
            self.db_manager.close()
        except Exception:
            pass
        event.accept()

    # -----------------------
    # VISTAS (show_*)
    # -----------------------

    def show_clientes(self):
        self.current_view = 'clientes'
        self._set_active_sidebar(self.btn_clientes)
        self.title_label.setText("🧑 Clientes")
        rows = self.db_manager.fetch_data("SELECT id_cliente, nombre, contacto FROM Clientes ORDER BY id_cliente")
        headers = ["ID", "Nombre", "Contacto"]
        self._populate_table(self.table, rows, headers)
    
    def _get_ventas_query(self, search_term=""):
        query = (
            "SELECT v.id_venta, v.fecha_hora, t.nombre AS tienda, c.nombre AS cliente, v.total "
            "FROM Ventas v JOIN Tiendas t ON v.id_tienda = t.id_tienda "
            "LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente " 
        )
        params = []
        if search_term:
            query += " WHERE t.nombre LIKE ? OR c.nombre LIKE ?"
            params = [f"%{search_term}%", f"%{search_term}%"]
        
        query += " ORDER BY v.fecha_hora DESC"
        return query, params

    def _run_ventas_search(self):
        self.show_ventas(search_term=self.search_input.text().strip())

    def show_ventas(self, search_term=""):
        self.current_view = 'ventas'
        self._set_active_sidebar(self.btn_ventas)
        self.title_label.setText("💰 Ventas")
        
        query, params = self._get_ventas_query(search_term)
        rows = self.db_manager.fetch_data(query, tuple(params))
        headers = ["ID", "Fecha/Hora", "Tienda", "Cliente", "Total ($)", "Detalle"] 
        self.search_input.setText(search_term) 

        self._populate_ventas_table(self.table, rows, headers)
        
    def show_tiendas(self):
        self.current_view = 'tiendas'
        self._set_active_sidebar(self.btn_tiendas)
        self.title_label.setText("🏪 Tiendas")
        rows = self.db_manager.fetch_data("SELECT id_tienda, nombre, direccion FROM Tiendas ORDER BY id_tienda")
        headers = ["ID", "Nombre", "Dirección"]
        self._populate_table(self.table, rows, headers)

    def show_productos(self):
        self.current_view = 'productos'
        self._set_active_sidebar(self.btn_productos)
        self.title_label.setText("📦 Productos")
        rows = self.db_manager.fetch_data(
            "SELECT p.id_producto, p.nombre, p.descripcion, IFNULL(tp.nombre, 'Sin tipo') as tipo, "
            "p.costo, p.precio_venta, p.stock_actual "
            "FROM Productos p LEFT JOIN TipoProducto tp ON p.tipo_id = tp.id_tipo "
            "ORDER BY p.id_producto"
        )
        headers = ["ID", "Nombre", "Descripción", "Tipo", "Costo", "Precio", "Stock"]
        self._populate_table(self.table, rows, headers)

    def show_tipos(self):
        self.current_view = 'tipos'
        self._set_active_sidebar(self.btn_tipos)
        self.title_label.setText("🏷️ Tipos de Producto")
        rows = self.db_manager.fetch_data("SELECT id_tipo, nombre FROM TipoProducto ORDER BY id_tipo")
        headers = ["ID", "Nombre"]
        self._populate_table(self.table, rows, headers)
    
    # -----------------------
    # CRUD Methods
    # -----------------------

    def run_seed(self):
        reply = QMessageBox.question(
            self, 
            "Confirmar", 
            "¿Desea insertar datos de prueba en la base de datos?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db_manager.seed_data()
                QMessageBox.information(self, "Éxito", "Datos semilla insertados correctamente.")
                self.refresh_current_view()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error al insertar datos: {str(e)}")

    def refresh_current_view(self):
        """Refresca la vista actual"""
        if self.current_view == 'productos':
            self.show_productos()
        elif self.current_view == 'tiendas':
            self.show_tiendas()
        elif self.current_view == 'tipos':
            self.show_tipos()
        elif self.current_view == 'clientes': 
            self.show_clientes()
        else:
            self.show_ventas()

    def add_record(self):
        if self.current_view == 'tiendas':
            self._add_tienda()
        elif self.current_view == 'productos':
            self._add_producto()
        elif self.current_view == 'tipos':
            self._add_tipo()
        elif self.current_view == 'clientes': 
            self._add_cliente()
        elif self.current_view == 'ventas':
            self._add_venta()

    def edit_record(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Advertencia", "Seleccione un registro para editar.")
            return
        
        row = selected[0].row()
        record_id = int(self.table.item(row, 0).text())

        if self.current_view == 'tiendas':
            self._edit_tienda(record_id, row)
        elif self.current_view == 'productos':
            self._edit_producto(record_id, row)
        elif self.current_view == 'tipos':
            self._edit_tipo(record_id, row)
        elif self.current_view == 'clientes': 
            self._edit_cliente(record_id, row)
        elif self.current_view == 'ventas':
            QMessageBox.information(self, "Info", "La edición de ventas no está disponible por integridad de datos.")

    def delete_record(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Advertencia", "Seleccione un registro para eliminar.")
            return
        
        row = selected[0].row()
        record_id = int(self.table.item(row, 0).text())

        reply = QMessageBox.question(
            self, 
            "Confirmar eliminación", 
            "¿Está seguro de eliminar este registro?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.current_view == 'tiendas':
                self._delete_tienda(record_id)
            elif self.current_view == 'productos':
                self._delete_producto(record_id)
            elif self.current_view == 'tipos':
                self._delete_tipo(record_id)
            elif self.current_view == 'clientes': 
                self._delete_cliente(record_id)
            elif self.current_view == 'ventas':
                self._delete_venta(record_id)

    def _add_cliente(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Cliente")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit()
        contacto_input = QLineEdit()

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Contacto (Email/Tel):", contacto_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            contacto = contacto_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query(
                "INSERT INTO Clientes (nombre, contacto) VALUES (?, ?)",
                (nombre, contacto)
            )
            if result:
                QMessageBox.information(self, "Éxito", "Cliente agregado correctamente.")
                self.show_clientes()
            else:
                QMessageBox.critical(self, "Error", "No se pudo agregar el cliente.")

    def _edit_cliente(self, cliente_id, row):
        nombre_actual = self.table.item(row, 1).text()
        contacto_actual = self.table.item(row, 2).text()

        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Cliente")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit(nombre_actual)
        contacto_input = QLineEdit(contacto_actual)

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Contacto (Email/Tel):", contacto_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            contacto = contacto_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query(
                "UPDATE Clientes SET nombre = ?, contacto = ? WHERE id_cliente = ?",
                (nombre, contacto, cliente_id)
            )
            if result is not None:
                QMessageBox.information(self, "Éxito", "Cliente actualizado correctamente.")
                self.show_clientes()
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar el cliente.")

    def _delete_cliente(self, cliente_id):
        result = self.db_manager.execute_query("DELETE FROM Clientes WHERE id_cliente = ?", (cliente_id,))
        if result is not None:
            QMessageBox.information(self, "Éxito", "Cliente eliminado correctamente.")
            self.show_clientes()
        else:
            QMessageBox.critical(self, "Error", "No se pudo eliminar el cliente. Puede tener ventas asociadas.")
    
    def _add_tienda(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Tienda")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit()
        direccion_input = QLineEdit()

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Dirección:", direccion_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            direccion = direccion_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query(
                "INSERT INTO Tiendas (nombre, direccion) VALUES (?, ?)",
                (nombre, direccion)
            )
            if result:
                QMessageBox.information(self, "Éxito", "Tienda agregada correctamente.")
                self.show_tiendas()
            else:
                QMessageBox.critical(self, "Error", "No se pudo agregar la tienda.")

    def _edit_tienda(self, tienda_id, row):
        nombre_actual = self.table.item(row, 1).text()
        direccion_actual = self.table.item(row, 2).text()

        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Tienda")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit(nombre_actual)
        direccion_input = QLineEdit(direccion_actual)

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Dirección:", direccion_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            direccion = direccion_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query(
                "UPDATE Tiendas SET nombre = ?, direccion = ? WHERE id_tienda = ?",
                (nombre, direccion, tienda_id)
            )
            if result is not None:
                QMessageBox.information(self, "Éxito", "Tienda actualizada correctamente.")
                self.show_tiendas()
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar la tienda.")

    def _delete_tienda(self, tienda_id):
        result = self.db_manager.execute_query("DELETE FROM Tiendas WHERE id_tienda = ?", (tienda_id,))
        if result is not None:
            QMessageBox.information(self, "Éxito", "Tienda eliminada correctamente.")
            self.show_tiendas()
        else:
            QMessageBox.critical(self, "Error", "No se pudo eliminar la tienda. Puede tener ventas asociadas.")

    def _add_tipo(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Tipo de Producto")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit()
        layout.addRow("Nombre:", nombre_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query("INSERT INTO TipoProducto (nombre) VALUES (?)", (nombre,))
            if result:
                QMessageBox.information(self, "Éxito", "Tipo agregado correctamente.")
                self.show_tipos()
            else:
                QMessageBox.critical(self, "Error", "No se pudo agregar el tipo.")


    def _edit_tipo(self, tipo_id, row):
        nombre_actual = self.table.item(row, 1).text()

        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Tipo de Producto")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit(nombre_actual)
        layout.addRow("Nombre:", nombre_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            
            if not nombre:
                QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
                return
            
            result = self.db_manager.execute_query(
                "UPDATE TipoProducto SET nombre = ? WHERE id_tipo = ?",
                (nombre, tipo_id)
            )
            if result is not None:
                QMessageBox.information(self, "Éxito", "Tipo actualizado correctamente.")
                self.show_tipos()
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar el tipo.")

    def _delete_tipo(self, tipo_id):
        result = self.db_manager.execute_query("DELETE FROM TipoProducto WHERE id_tipo = ?", (tipo_id,))
        if result is not None:
            QMessageBox.information(self, "Éxito", "Tipo eliminado correctamente.")
            self.show_tipos()
        else:
            QMessageBox.critical(self, "Error", "No se pudo eliminar el tipo. Puede tener productos asociados.")

    def _add_producto(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Producto")
        dialog.setMinimumWidth(500)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit()
        descripcion_input = QTextEdit()
        descripcion_input.setMaximumHeight(80)
        
        tipo_combo = QComboBox()
        tipo_combo.addItem("Sin tipo", None)
        tipos = self.db_manager.fetch_data("SELECT id_tipo, nombre FROM TipoProducto ORDER BY nombre")
        for tipo in tipos:
            tipo_combo.addItem(tipo[1], tipo[0])

        costo_input = QDoubleSpinBox()
        costo_input.setRange(0, 999999)
        costo_input.setDecimals(2)
        costo_input.setPrefix("$ ")
        costo_input.setValue(0.0) 

        precio_input = QDoubleSpinBox()
        precio_input.setRange(0, 999999)
        precio_input.setDecimals(2)
        precio_input.setPrefix("$ ")
        precio_input.setValue(0.0) 

        stock_input = QSpinBox()
        stock_input.setRange(0, 999999)
        stock_input.setValue(0) 

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Descripción:", descripcion_input)
        layout.addRow("Tipo:", tipo_combo)
        layout.addRow("Costo:", costo_input)
        layout.addRow("Precio Venta:", precio_input)
        layout.addRow("Stock:", stock_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            descripcion = descripcion_input.toPlainText().strip()
            tipo_id = tipo_combo.currentData()
            costo = costo_input.value()
            precio = precio_input.value()
            stock = stock_input.value()
            
            if not nombre or precio <= 0:
                QMessageBox.warning(self, "Error", "El nombre y precio son obligatorios.")
                return
            
            result = self.db_manager.execute_query(
                "INSERT INTO Productos (nombre, descripcion, costo, precio_venta, stock_actual, tipo_id) VALUES (?, ?, ?, ?, ?, ?)",
                (nombre, descripcion, costo, precio, stock, tipo_id)
            )
            if result:
                QMessageBox.information(self, "Éxito", "Producto agregado correctamente.")
                self.show_productos()
            else:
                QMessageBox.critical(self, "Error", "No se pudo agregar el producto.")

    def _edit_producto(self, producto_id, row):
        nombre_actual = self.table.item(row, 1).text()
        descripcion_actual = self.table.item(row, 2).text()
        tipo_actual = self.table.item(row, 3).text()
        costo_actual = float(self.table.item(row, 4).text())
        precio_actual = float(self.table.item(row, 5).text())
        stock_actual = int(self.table.item(row, 6).text())

        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Producto")
        dialog.setMinimumWidth(500)
        layout = QFormLayout(dialog)

        nombre_input = QLineEdit(nombre_actual)
        descripcion_input = QTextEdit()
        descripcion_input.setPlainText(descripcion_actual)
        descripcion_input.setMaximumHeight(80)
        
        tipo_combo = QComboBox()
        tipo_combo.addItem("Sin tipo", None)
        tipos = self.db_manager.fetch_data("SELECT id_tipo, nombre FROM TipoProducto ORDER BY nombre")
        current_index = 0
        for i, tipo in enumerate(tipos):
            tipo_combo.addItem(tipo[1], tipo[0])
            if tipo[1] == tipo_actual:
                current_index = i + 1
        tipo_combo.setCurrentIndex(current_index)


        costo_input = QDoubleSpinBox()
        costo_input.setRange(0, 999999)
        costo_input.setDecimals(2)
        costo_input.setPrefix("$ ")
        costo_input.setValue(costo_actual)

        precio_input = QDoubleSpinBox()
        precio_input.setRange(0, 999999)
        precio_input.setDecimals(2)
        precio_input.setPrefix("$ ")
        precio_input.setValue(precio_actual)

        stock_input = QSpinBox()
        stock_input.setRange(0, 999999)
        stock_input.setValue(stock_actual)

        layout.addRow("Nombre:", nombre_input)
        layout.addRow("Descripción:", descripcion_input)
        layout.addRow("Tipo:", tipo_combo)
        layout.addRow("Costo:", costo_input)
        layout.addRow("Precio Venta:", precio_input)
        layout.addRow("Stock:", stock_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            nombre = nombre_input.text().strip()
            descripcion = descripcion_input.toPlainText().strip()
            tipo_id = tipo_combo.currentData()
            costo = costo_input.value()
            precio = precio_input.value()
            stock = stock_input.value()
            
            if not nombre or precio <= 0:
                QMessageBox.warning(self, "Error", "El nombre y precio son obligatorios.")
                return
            
            result = self.db_manager.execute_query(
                "UPDATE Productos SET nombre = ?, descripcion = ?, costo = ?, precio_venta = ?, stock_actual = ?, tipo_id = ? WHERE id_producto = ?",
                (nombre, descripcion, costo, precio, stock, tipo_id, producto_id)
            )
            if result is not None:
                QMessageBox.information(self, "Éxito", "Producto actualizado correctamente.")
                self.show_productos()
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar el producto.")

    def _delete_producto(self, producto_id):
        result = self.db_manager.execute_query("DELETE FROM Productos WHERE id_producto = ?", (producto_id,))
        if result is not None:
            QMessageBox.information(self, "Éxito", "Producto eliminado correctamente.")
            self.show_productos()
        else:
            QMessageBox.critical(self, "Error", "No se pudo eliminar el producto. Puede tener ventas asociadas.")

    def _add_venta(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Venta")
        dialog.setMinimumWidth(600)
        dialog.setMinimumHeight(600) 
        layout = QVBoxLayout(dialog)

        form_layout = QFormLayout()
        
        tienda_combo = QComboBox()
        tiendas = self.db_manager.fetch_data("SELECT id_tienda, nombre FROM Tiendas ORDER BY nombre")
        if not tiendas:
            QMessageBox.critical(self, "Error", "No hay tiendas registradas. Agregue una tienda primero.")
            return

        for tienda in tiendas:
            tienda_combo.addItem(tienda[1], tienda[0])

        cliente_combo = QComboBox() 
        clientes = self.db_manager.fetch_data("SELECT id_cliente, nombre FROM Clientes ORDER BY nombre")
        if not clientes:
            QMessageBox.critical(self, "Error", "No hay clientes registrados. Agregue un cliente primero.")
            return

        for cliente in clientes:
            cliente_combo.addItem(cliente[1], cliente[0])

        form_layout.addRow("Tienda:", tienda_combo)
        form_layout.addRow("Cliente:", cliente_combo) 
        layout.addLayout(form_layout)

        productos_label = QLabel("Productos de la venta:")
        productos_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(productos_label)

        productos_table = QTableWidget()
        productos_table.setColumnCount(4)
        productos_table.setHorizontalHeaderLabels(["Producto", "Precio", "Cantidad", "Subtotal"])
        productos_table.horizontalHeader().setStretchLastSection(True)
        productos_table.verticalHeader().setVisible(False)
        layout.addWidget(productos_table)

        btn_layout = QHBoxLayout()
        btn_add_prod = ModernButton("+ Agregar Producto", primary=False)
        btn_remove_prod = ModernButton("- Quitar Producto", primary=False)
        btn_layout.addWidget(btn_add_prod)
        btn_layout.addWidget(btn_remove_prod)
        layout.addLayout(btn_layout)

        total_label = QLabel("Total: $0.00")
        total_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-top: 10px;")
        layout.addWidget(total_label)

        def calcular_total():
            total = 0.0
            for row in range(productos_table.rowCount()):
                subtotal_item = productos_table.item(row, 3)
                if subtotal_item:
                    try:
                        # Limpiar el texto para obtener el float
                        subtotal = float(subtotal_item.text().replace('$', '').replace(',', ''))
                        total += subtotal
                    except ValueError:
                        print("Error al parsear subtotal en fila.")
                        total_label.setText("Total: ERROR")
                        return
            total_label.setText(f"Total: ${total:.2f}")

        def agregar_producto():
            prod_dialog = QDialog(dialog)
            prod_dialog.setWindowTitle("Seleccionar Producto")
            prod_layout = QFormLayout(prod_dialog)

            prod_combo = QComboBox()
            productos = self.db_manager.fetch_data(
                "SELECT id_producto, nombre, precio_venta, stock_actual FROM Productos WHERE stock_actual > 0 ORDER BY nombre"
            )
            if not productos:
                QMessageBox.warning(dialog, "Info", "No hay productos en stock para vender.")
                return

            for prod in productos:
                prod_combo.addItem(f"{prod[1]} (Stock: {prod[3]}) - ${prod[2]:.2f}", prod)

            cantidad_spin = QSpinBox()
            cantidad_spin.setRange(1, 9999)
            cantidad_spin.setValue(1)

            prod_layout.addRow("Producto:", prod_combo)
            prod_layout.addRow("Cantidad:", cantidad_spin)

            prod_buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            prod_buttons.accepted.connect(prod_dialog.accept)
            prod_buttons.rejected.connect(prod_dialog.reject)
            prod_layout.addRow(prod_buttons)

            if prod_dialog.exec() == QDialog.DialogCode.Accepted:
                producto = prod_combo.currentData()
                cantidad = cantidad_spin.value()
                
                if cantidad > producto[3]:
                    QMessageBox.warning(dialog, "Error", f"Stock insuficiente. Disponible: {producto[3]}")
                    return

                precio = producto[2]
                subtotal = precio * cantidad

                row = productos_table.rowCount()
                productos_table.insertRow(row)
                productos_table.setItem(row, 0, QTableWidgetItem(producto[1]))
                productos_table.setItem(row, 1, QTableWidgetItem(f"{precio:.2f}")) # Sin $ para facilitar el uso
                productos_table.setItem(row, 2, QTableWidgetItem(str(cantidad)))
                productos_table.setItem(row, 3, QTableWidgetItem(f"{subtotal:.2f}")) # Sin $
                
                productos_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, producto[0])
                productos_table.item(row, 1).setData(Qt.ItemDataRole.UserRole, precio) 
                
                calcular_total()

        def quitar_producto():
            current_row = productos_table.currentRow()
            if current_row >= 0:
                productos_table.removeRow(current_row)
                calcular_total()

        btn_add_prod.clicked.connect(agregar_producto)
        btn_remove_prod.clicked.connect(quitar_producto)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            if productos_table.rowCount() == 0:
                QMessageBox.warning(self, "Error", "Debe agregar al menos un producto.")
                return

            tienda_id = tienda_combo.currentData()
            cliente_id = cliente_combo.currentData() 
            total = 0.0
            
            # Recalcular el total basado en los items de la tabla
            for row in range(productos_table.rowCount()):
                try:
                    subtotal = float(productos_table.item(row, 3).text())
                    total += subtotal
                except ValueError:
                    QMessageBox.critical(self, "Error", "Error al procesar los subtotales de la venta.")
                    return


            fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            venta_id = self.db_manager.execute_query(
                "INSERT INTO Ventas (fecha_hora, id_tienda, id_cliente, total) VALUES (?, ?, ?, ?)",
                (fecha_hora, tienda_id, cliente_id, total)
            )

            if venta_id:
                for row in range(productos_table.rowCount()):
                    producto_id = productos_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
                    cantidad = int(productos_table.item(row, 2).text())
                    # Usar el precio almacenado en UserRole para precisión
                    precio = productos_table.item(row, 1).data(Qt.ItemDataRole.UserRole) 
                    
                    self.db_manager.execute_query(
                        "INSERT INTO DetalleVenta (id_venta, id_producto, cantidad, precio_unitario_venta) VALUES (?, ?, ?, ?)",
                        (venta_id, producto_id, cantidad, precio)
                    )

                    self.db_manager.execute_query(
                        "UPDATE Productos SET stock_actual = stock_actual - ? WHERE id_producto = ?",
                        (cantidad, producto_id)
                    )

                QMessageBox.information(self, "Éxito", f"Venta creada correctamente. ID: {venta_id}")
                self.show_ventas()
            else:
                QMessageBox.critical(self, "Error", "No se pudo crear la venta.")

    def _delete_venta(self, venta_id):
        detalles = self.db_manager.fetch_data(
            "SELECT id_producto, cantidad FROM DetalleVenta WHERE id_venta = ?",
            (venta_id,)
        )

        self.db_manager.execute_query("DELETE FROM DetalleVenta WHERE id_venta = ?", (venta_id,))
        
        result = self.db_manager.execute_query("DELETE FROM Ventas WHERE id_venta = ?", (venta_id,))
        
        if result is not None:
            for detalle in detalles:
                self.db_manager.execute_query(
                    "UPDATE Productos SET stock_actual = stock_actual + ? WHERE id_producto = ?",
                    (detalle[1], detalle[0])
                )
            
            QMessageBox.information(self, "Éxito", "Venta eliminada y stock restaurado.")
            self.show_ventas()
        else:
            QMessageBox.critical(self, "Error", "No se pudo eliminar la venta.")