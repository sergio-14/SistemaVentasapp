# ui/dialogs.py
from PyQt6.QtWidgets import (
    QDialog, QTableWidget, QVBoxLayout, QLabel, QDialogButtonBox, 
    QHeaderView, QTableWidgetItem
)
from PyQt6.QtCore import Qt


class DetalleVentaDialog(QDialog):
    """Diálogo modal para mostrar el detalle de una venta con más espacio."""
    def __init__(self, venta_id, db_manager, parent=None):
        super().__init__(parent)
        self.venta_id = venta_id
        # Recibe el DBManager como dependencia para cargar los datos
        self.db_manager = db_manager 
        self.setWindowTitle(f"📋 Detalle de Venta #{venta_id}")
        self.setMinimumSize(800, 500)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel(f"Productos vendidos en la Venta #{venta_id}")
        title_label.setStyleSheet("font-weight: 700; font-size: 18px; color: #1f2937; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        self.table = QTableWidget()
        self._apply_table_style(self.table)
        
        self.load_details()
        
        layout.addWidget(self.table)
        
        # Botón de cerrar estándar
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply_table_style(self, table_widget):
        table_widget.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                gridline-color: #e5e7eb;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #dbeafe;
            }
            QHeaderView::section {
                background-color: #f3f4f6;
                color: #374151;
                padding: 10px;
                border: none;
                font-weight: 600;
                font-size: 13px;
            }
        """)
        table_widget.horizontalHeader().setStretchLastSection(True)
        table_widget.verticalHeader().setVisible(False)
        table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table_widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
    def load_details(self):
        # Esta consulta sigue utilizando el db_manager pasado
        rows = self.db_manager.fetch_data(
            "SELECT dv.id_detalle, p.nombre, dv.cantidad, dv.precio_unitario_venta, "
            "(dv.cantidad * dv.precio_unitario_venta) as subtotal "
            "FROM DetalleVenta dv JOIN Productos p ON dv.id_producto = p.id_producto "
            "WHERE dv.id_venta = ?",
            (self.venta_id,)
        )
        headers = ["ID Detalle", "Producto", "Cant.", "Precio Unit.", "Subtotal ($)"]
        
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setRowCount(len(rows))
        self.table.setHorizontalHeaderLabels(headers)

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
                self.table.setItem(r, c, item)

        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.resizeRowsToContents()