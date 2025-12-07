# analysis/forecaster.py

import pandas as pd
import matplotlib.pyplot as plt
from io import BytesIO
from datetime import datetime, timedelta
import numpy as np
from sklearn.linear_model import LinearRegression # 🆕 Importación clave

# Importar DBManager para la conexión
from database.db_manager import DBManager 

class SalesForecaster:
    """Clase para realizar análisis de series de tiempo de ventas y pronósticos."""
    
    def __init__(self, db_manager: DBManager):
        self.db = db_manager

    def get_sales_data(self):
        """Extrae el total de ventas y la fecha/hora, agrupados por día."""
        rows = self.db.fetch_data("SELECT fecha_hora, total FROM Ventas ORDER BY fecha_hora")
        
        if not rows:
            return None

        df = pd.DataFrame(rows, columns=['Fecha', 'Total'])
        df['Fecha'] = pd.to_datetime(df['Fecha'])
        df.set_index('Fecha', inplace=True)
        
        # Agrupar las ventas por día
        sales_ts = df.resample('D').sum(numeric_only=True).fillna(0)
        return sales_ts

    def plot_and_forecast_regression(self, days_to_forecast=30):
        """
        Calcula la tendencia, entrena un modelo de Regresión Lineal, genera un pronóstico,
        y calcula el resumen de la tendencia y el cambio porcentual proyectado.
        """
        sales_ts = self.get_sales_data()
        
        if sales_ts is None or sales_ts.empty:
            return None

        # 1. PREPARACIÓN DE DATOS PARA REGRESIÓN
        sales_ts['Dias'] = np.arange(len(sales_ts))
        X = sales_ts[['Dias']].values 
        Y = sales_ts['Total'].values
        
        # 2. ENTRENAMIENTO DEL MODELO
        model = LinearRegression()
        model.fit(X, Y)
        
        # Coeficiente (Pendiente) para análisis de tendencia
        slope = model.coef_[0] # El valor de m en y = mx + b
        
        # 3. PREPARACIÓN DEL PRONÓSTICO
        last_day = sales_ts['Dias'].max()
        future_days = np.arange(last_day + 1, last_day + 1 + days_to_forecast).reshape(-1, 1)
        
        forecast_predictions = model.predict(future_days)
        last_date = sales_ts.index.max()
        future_dates = [last_date + timedelta(days=i) for i in range(1, days_to_forecast + 1)]
        forecast_series = pd.Series(forecast_predictions, index=future_dates)
        
        # Identificar la venta real promedio más reciente
        last_n_days = 7 # Promedio de los últimos 7 días de ventas reales
        if len(sales_ts) >= last_n_days:
            base_sales = sales_ts['Total'].tail(last_n_days).mean()
        else:
            base_sales = sales_ts['Total'].mean() # O el promedio general

        # Valor pronosticado al final del periodo
        final_forecast_value = forecast_series.iloc[-1]
        
        # 4. ANÁLISIS DE TENDENCIA Y PORCENTAJE
        
        # A. Tipo de Tendencia (Basado en la pendiente)
        if slope > 0.5: # Usamos un umbral pequeño para evitar ruido
            tendencia = "Alza (Crecimiento)"
            tendencia_color = "#10b981"
        elif slope < -0.5:
            tendencia = "Baja (Disminución)"
            tendencia_color = "#ef4444"
        else:
            tendencia = "Estable (Plana)"
            tendencia_color = "#f97316"

        # B. Porcentaje de Cambio (comparando el pronóstico final con la base real)
        if base_sales > 0:
            porcentaje_cambio = ((final_forecast_value - base_sales) / base_sales) * 100
        else:
            porcentaje_cambio = 0.0 # Evitar división por cero

        # 5. VISUALIZACIÓN (igual que antes)
        fig, ax = plt.subplots(figsize=(12, 7))
        sales_ts['Total'].plot(ax=ax, label='Ventas Históricas', color='#3b82f6', alpha=0.7, linewidth=2)
        forecast_series.plot(ax=ax, label=f'Pronóstico ({days_to_forecast} días)', color=tendencia_color, linestyle='--', linewidth=2)

        ax.set_title('Regresión Lineal: Ventas Históricas y Pronóstico', fontsize=16)
        ax.set_xlabel('Fecha', fontsize=12)
        ax.set_ylabel('Total de Ventas ($)', fontsize=12)
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()

        # 6. EXPORTAR LA GRÁFICA
        buf = BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig) 
        buf.seek(0)
        
        # 7. DEVOLVER RESULTADO COMPLETO
        return {
            'image_data': buf.read(),
            'tendencia': tendencia,
            'porcentaje_cambio': porcentaje_cambio,
            'fecha_final_pronostico': future_dates[-1].strftime('%d/%m/%Y'),
            'valor_pronosticado': final_forecast_value
        }