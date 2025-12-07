# app.py
import sys
import os # Necesario para manejar directorios
from PyQt6.QtWidgets import QApplication
# Importa la ventana principal desde la carpeta ui
from ui.main_window import MainWindow 

if __name__ == '__main__':
    
    # 0. **Asegurar la estructura de archivos**
    # Verificar si el directorio 'database' existe y crearlo si no.
    # Esto es crucial para que DBManager pueda crear el archivo 'ventas_data.db'.
    if not os.path.exists('database'):
        print("Creando directorio: database/")
        os.makedirs('database')
        
    # 1. Crear la instancia de la aplicación PyQt6
    app = QApplication(sys.argv)
    
    # 2. Crear y mostrar la ventana principal
    # La clase MainWindow internamente llama a DBManager para conectarse y crear tablas.
    main_win = MainWindow()
    main_win.show()
    
    # 3. Iniciar el bucle de eventos de la aplicación
    sys.exit(app.exec())