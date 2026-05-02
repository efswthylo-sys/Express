import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
import re
import time

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Lavandería Master Pro v4.2", layout="wide", page_icon="🧺")

# --- GESTIÓN DE BASE DE DATOS (PATRÓN SINGLETON) ---
def ejecutar_query(query, params=(), commit=False, fetch=False):
    """Maneja de forma segura la apertura y cierre de conexiones."""
    with sqlite3.connect('sistema_lavanderia_v4.db', check_same_thread=False) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        if commit: conn.commit()
        if fetch: return cursor.fetchall()
        return cursor

# Inicialización (Solo ocurre una vez)
ejecutar_query('''CREATE TABLE IF NOT EXISTS lavadoras 
                  (id INTEGER PRIMARY KEY, serie TEXT UNIQUE, modelo TEXT, estado TEXT DEFAULT 'Disponible')''', commit=True)
ejecutar_query('''CREATE TABLE IF NOT EXISTS clientes 
                  (id INTEGER PRIMARY KEY, nombre TEXT, tel TEXT, lat REAL, lon REAL, notas TEXT)''', commit=True)
ejecutar_query('''CREATE TABLE IF NOT EXISTS alquileres_activos 
                  (id INTEGER PRIMARY KEY, id_cliente INTEGER, id_lavadora INTEGER, inicio DATETIME, fin DATETIME, repartidor_asig TEXT)''', commit=True)

# --- LÓGICA DE INTERFAZ ---
st.title("🧺 Panel de Control Operativo")

tab_mon, tab_desp, tab_inv = st.tabs(["⏱️ Monitor en Vivo", "🚚 Nuevo Despacho", "📦 Inventario"])

# --- TAB 1: MONITOR EN VIVO (EL CORAZÓN DEL NEGOCIO) ---
with tab_mon:
    # Query para obtener datos cruzados
    sql = '''SELECT a.id, c.nombre, c.tel, l.serie, a.fin, a.repartidor_asig, l.id as lav_id
             FROM alquileres_activos a 
             JOIN clientes c ON a.id_cliente = c.id 
             JOIN lavadoras l ON a.id_lavadora = l.id'''
    alquileres = pd.read_sql_query(sql, sqlite3.connect('sistema_lavanderia_v4.db'))

    if alquileres.empty:
        st.info("No hay servicios activos en este momento.")
    else:
        for _, serv in alquileres.iterrows():
            # Cálculo de tiempo restante
            f_fin = datetime.strptime(serv['fin'], "%Y-%m-%d %H:%M:%S.%f")
            tiempo_restante = f_fin - datetime.now()
            minutos_quedan = int(tiempo_restante.total_seconds() / 60)

            # Tarjeta de servicio
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                
                c1.markdown(f"**Cliente:** {serv['nombre']}\n\n**Equipo:** `{serv['serie']}`")
                
                if minutos_quedan > 0:
                    c2.metric("Tiempo", f"{minutos_quedan} min", help="Tiempo restante de uso")
                else:
                    c2.metric("VENCIDO", f"{abs(minutos_quedan)} min", delta_color="inverse")

                with c3:
                    if st.button("➕ +1h", key=f"add_{serv['id']}"):
                        nueva_f = f_fin + timedelta(hours=1)
                        ejecutar_query("UPDATE alquileres_activos SET fin=? WHERE id=?", (nueva_f, serv['id']), commit=True)
                        st.rerun()
                
                with c4:
                    if st.button("🏁 Finalizar", key=f"fin_{serv['id']}", type="primary"):
                        # Mover a historial y liberar lavadora
                        ejecutar_query("UPDATE lavadoras SET estado='Retornando' WHERE id=?", (serv['lav_id'],), commit=True)
                        ejecutar_query("DELETE FROM alquileres_activos WHERE id=?", (serv['id'],), commit=True)
                        st.toast(f"Servicio de {serv['nombre']} finalizado.")
                        time.sleep(1)
                        st.rerun()

# --- TAB 2: DESPACHO ---
with tab_desp:
    st.subheader("Registrar Salida de Equipo")
    # Formulario dinámico... (aquí iría el registro de clientes y asignación)
    st.caption("Selecciona un cliente registrado y una lavadora disponible para iniciar.")
