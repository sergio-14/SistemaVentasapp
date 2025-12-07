# ui/ui_components.py
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtCore import Qt

class ModernButton(QPushButton):
    """Botón personalizado con estilo moderno (para acciones CRUD y Seed)"""
    def __init__(self, text, parent=None, primary=False):
        super().__init__(text, parent)
        self.primary = primary
        self.setMinimumHeight(40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style()
    
    def _update_style(self):
        if self.primary:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 10px 20px;
                    font-weight: 600;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #2563eb;
                }
                QPushButton:pressed {
                    background-color: #1d4ed8;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #f3f4f6;
                    color: #374151;
                    border: 1px solid #e5e7eb;
                    border-radius: 8px;
                    padding: 10px 20px;
                    font-weight: 500;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #e5e7eb;
                    border-color: #d1d5db;
                }
                QPushButton:pressed {
                    background-color: #d1d5db;
                }
            """)

class SidebarButton(QPushButton):
    """Botón del menú lateral"""
    def __init__(self, text, icon_text="", parent=None):
        super().__init__(parent)
        self.setText(f"  {icon_text}  {text}")
        self.setMinimumHeight(50)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._is_active = False
        self._update_style()
    
    def set_active(self, active):
        self._is_active = active
        self.setChecked(active)
        self._update_style()
    
    def _update_style(self):
        if self._is_active:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 20px;
                    text-align: left;
                    font-weight: 600;
                    font-size: 15px;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #6b7280;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 20px;
                    text-align: left;
                    font-weight: 500;
                    font-size: 15px;
                }
                QPushButton:hover {
                    background-color: #f3f4f6;
                    color: #374151;
                }
            """)