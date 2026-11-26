import sqlite3
from datetime import date, datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Sistema Digital de Órdenes de Mantenimiento",
    page_icon="🔧",
    layout="wide",
)

DB_PATH = "mantenimiento.db"
TECNICOS = [
    "Sin asignar",
    "Carlos Méndez (Mecánica)",
    "Ana López (Eléctrica)",
    "Jorge Ramírez (Hidráulica/Neumática)",
    "Luis Torres (Mantenimiento General)",
]
ESTADOS = ["Pendiente", "En Proceso", "Completado", "Cancelado"]
PRIORIDADES = ["Baja", "Media", "Alta", "Crítica"]


def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ordenes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_ot TEXT UNIQUE,
            fecha_reporte TEXT,
            equipo TEXT,
            area TEXT,
            descripcion_falla TEXT,
            prioridad TEXT,
            tecnico_asignado TEXT,
            fecha_programada TEXT,
            estado TEXT,
            observaciones TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS materiales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            orden_id INTEGER,
            descripcion TEXT,
            cantidad REAL,
            costo_unitario REAL,
            subtotal REAL,
            FOREIGN KEY (orden_id) REFERENCES ordenes(id)
        )
        """
    )
    conn.commit()

    # Precargar datos de ejemplo solo si la base está vacía
    cur.execute("SELECT COUNT(*) FROM ordenes")
    if cur.fetchone()[0] == 0:
        ejemplos = [
            (
                "OT-0001",
                "2026-11-20",
                "Compresor de Aire #2",
                "Planta Producción",
                "Fuga de presión en válvula de descarga y vibración excesiva.",
                "Alta",
                "Carlos Méndez (Mecánica)",
                "2026-11-22",
                "Completado",
                "Se reemplazó válvula y se ajustaron pernos de base.",
            ),
            (
                "OT-0002",
                "2026-11-23",
                "Banda Transportadora B1",
                "Empaque",
                "Motor se detiene por sobrecarga térmica cada 20 minutos.",
                "Crítica",
                "Ana López (Eléctrica)",
                "2026-11-26",
                "En Proceso",
                "Revisión de relé térmico y rodamientos del motor.",
            ),
            (
                "OT-0003",
                "2026-11-25",
                "Montacargas Eléctrico #1",
                "Bodega Central",
                "Fuga leve de aceite en pistón de elevación.",
                "Media",
                "Sin asignar",
                "2026-11-28",
                "Pendiente",
                "",
            ),
        ]
        cur.executemany(
            """
            INSERT INTO ordenes (
                codigo_ot, fecha_reporte, equipo, area, descripcion_falla,
                prioridad, tecnico_asignado, fecha_programada, estado, observaciones
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ejemplos,
        )
        materiales_ejemplo = [
            (1, "Válvula de descarga 1/2 pulg", 1, 45.00, 45.00),
            (1, "Kit de empaques y sellos", 1, 18.50, 18.50),
            (2, "Relé térmico 12-18A", 1, 32.00, 32.00),
        ]
        cur.executemany(
            """
            INSERT INTO materiales (orden_id, descripcion, cantidad, costo_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?)
            """,
            materiales_ejemplo,
        )
        conn.commit()
    conn.close()


def generar_codigo_ot():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT MAX(id) FROM ordenes")
    max_id = cur.fetchone()[0] or 0
    conn.close()
    return f"OT-{max_id + 1:04d}"


def cargar_ordenes():
    conn = get_conn()
    query = """
        SELECT
            o.id,
            o.codigo_ot AS "Código OT",
            o.fecha_reporte AS "Fecha Reporte",
            o.equipo AS "Equipo",
            o.area AS "Área",
            o.descripcion_falla AS "Falla Reportada",
            o.prioridad AS "Prioridad",
            o.tecnico_asignado AS "Técnico Asignado",
            o.fecha_programada AS "Fecha Programada",
            o.estado AS "Estado",
            COALESCE(SUM(m.subtotal), 0) AS "Costo Total ($)",
            o.observaciones AS "Observaciones"
        FROM ordenes o
        LEFT JOIN materiales m ON o.id = m.orden_id
        GROUP BY o.id
        ORDER BY o.id DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def cargar_materiales(orden_id=None):
    conn = get_conn()
    if orden_id:
        df = pd.read_sql_query(
            """
            SELECT id, descripcion AS "Material / Repuesto",
                   cantidad AS "Cantidad",
                   costo_unitario AS "Costo Unitario ($)",
                   subtotal AS "Subtotal ($)"
            FROM materiales
            WHERE orden_id = ?
            """,
            conn,
            params=(orden_id,),
        )
    else:
        df = pd.read_sql_query(
            """
            SELECT o.codigo_ot AS "Código OT", o.equipo AS "Equipo",
                   m.descripcion AS "Material / Repuesto",
                   m.cantidad AS "Cantidad",
                   m.costo_unitario AS "Costo Unitario ($)",
                   m.subtotal AS "Subtotal ($)"
            FROM materiales m
            JOIN ordenes o ON m.orden_id = o.id
            ORDER BY m.id DESC
            """,
            conn,
        )
    conn.close()
    return df


init_db()

st.title("🔧 Sistema Digital de Órdenes de Trabajo de Mantenimiento")
st.caption("Gestión integral de reportes de fallas, asignación de técnicos, programación, materiales y seguimiento.")

df_ordenes = cargar_ordenes()

# Navegación por módulos (cubre los 5 requisitos de la tarea)
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 1. Seguimiento y KPIs",
        "📝 2. Registrar Falla",
        "👷 3. Asignar y Programar",
        "💰 4. Materiales y Costos",
    ]
)

# --- TAB 1: SEGUIMIENTO DE PENDIENTES Y COMPLETADOS ---
with tab1:
    total_ot = len(df_ordenes)
    pendientes = len(df_ordenes[df_ordenes["Estado"] == "Pendiente"])
    en_proceso = len(df_ordenes[df_ordenes["Estado"] == "En Proceso"])
    completadas = len(df_ordenes[df_ordenes["Estado"] == "Completado"])
    costo_global = df_ordenes["Costo Total ($)"].sum()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Órdenes", total_ot)
    c2.metric("Pendientes", pendientes)
    c3.metric("En Proceso", en_proceso)
    c4.metric("Completadas", completadas)
    c5.metric("Costo Acumulado", f"${costo_global:,.2f}")

    st.divider()

    col_f1, col_f2, col_f3 = st.columns(3)
    filtro_estado = col_f1.multiselect("Filtrar por Estado", ESTADOS, default=ESTADOS)
    filtro_prioridad = col_f2.multiselect("Filtrar por Prioridad", PRIORIDADES, default=PRIORIDADES)
    filtro_tecnico = col_f3.selectbox("Filtrar por Técnico", ["Todos"] + TECNICOS)

    df_filtrado = df_ordenes[
        (df_ordenes["Estado"].isin(filtro_estado))
        & (df_ordenes["Prioridad"].isin(filtro_prioridad))
    ]
    if filtro_tecnico != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Técnico Asignado"] == filtro_tecnico]

    st.subheader("Listado de Órdenes de Trabajo")
    st.dataframe(
        df_filtrado.drop(columns=["id"]),
        use_container_width=True,
        hide_index=True,
    )

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.subheader("Órdenes por Estado")
        if not df_ordenes.empty:
            st.bar_chart(df_ordenes["Estado"].value_counts())
    with col_g2:
        st.subheader("Costo por Equipo ($)")
        if not df_ordenes.empty:
            costos_equipo = df_ordenes.groupby("Equipo")["Costo Total ($)"].sum()
            st.bar_chart(costos_equipo)

    csv_data = df_filtrado.drop(columns=["id"]).to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ Exportar listado filtrado a CSV (Excel)",
        data=csv_data,
        file_name=f"ordenes_mantenimiento_{date.today()}.csv",
        mime="text/csv",
    )

# --- TAB 2: REGISTRAR REPORTES DE FALLAS ---
with tab2:
    st.subheader("Nuevo Reporte de Falla")
    with st.form("form_nueva_ot", clear_on_submit=True):
        col1, col2 = st.columns(2)
        equipo = col1.text_input("Equipo / Activo *", placeholder="Ej. Compresor de Aire #2")
        area = col2.text_input("Área / Ubicación *", placeholder="Ej. Planta Producción")
        prioridad = col1.selectbox("Prioridad", PRIORIDADES, index=1)
        fecha_prog = col2.date_input("Fecha tentativa de intervención", value=date.today())
        tecnico = col1.selectbox("Técnico asignado (opcional)", TECNICOS)
        descripcion = st.text_area("Descripción detallada de la falla *", height=100)

        enviado = st.form_submit_button("Guardar Orden de Trabajo", type="primary")
        if enviado:
            if not equipo.strip() or not area.strip() or not descripcion.strip():
                st.error("Por favor completa los campos obligatorios (*).")
            else:
                codigo = generar_codigo_ot()
                conn = get_conn()
                conn.execute(
                    """
                    INSERT INTO ordenes (
                        codigo_ot, fecha_reporte, equipo, area, descripcion_falla,
                        prioridad, tecnico_asignado, fecha_programada, estado, observaciones
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        codigo,
                        date.today().isoformat(),
                        equipo.strip(),
                        area.strip(),
                        descripcion.strip(),
                        prioridad,
                        tecnico,
                        fecha_prog.isoformat(),
                        "Pendiente",
                        "",
                    ),
                )
                conn.commit()
                conn.close()
                st.success(f"Orden {codigo} registrada correctamente.")
                st.rerun()

# --- TAB 3: ASIGNAR TÉCNICOS, PROGRAMAR FECHAS Y ACTUALIZAR ESTADO ---
with tab3:
    st.subheader("Asignación de Técnicos, Programación y Seguimiento")
    if df_ordenes.empty:
        st.info("No hay órdenes registradas.")
    else:
        opciones_ot = {
            f"{row['Código OT']} - {row['Equipo']} ({row['Estado']})": int(row["id"])
            for _, row in df_ordenes.iterrows()
        }
        seleccion = st.selectbox("Selecciona una Orden de Trabajo", list(opciones_ot.keys()))
        ot_id = opciones_ot[seleccion]
        fila = df_ordenes[df_ordenes["id"] == ot_id].iloc[0]

        with st.form("form_editar_ot"):
            st.markdown(f"**Falla reportada:** {fila['Falla Reportada']}")
            c1, c2, c3 = st.columns(3)
            idx_tec = TECNICOS.index(fila["Técnico Asignado"]) if fila["Técnico Asignado"] in TECNICOS else 0
            nuevo_tecnico = c1.selectbox("Técnico Responsable", TECNICOS, index=idx_tec)

            fecha_actual = datetime.strptime(fila["Fecha Programada"], "%Y-%m-%d").date()
            nueva_fecha = c2.date_input("Fecha Programada de Intervención", value=fecha_actual)

            idx_est = ESTADOS.index(fila["Estado"]) if fila["Estado"] in ESTADOS else 0
            nuevo_estado = c3.selectbox("Estado del Trabajo", ESTADOS, index=idx_est)

            nuevas_obs = st.text_area("Bitácora / Observaciones Técnicas", value=fila["Observaciones"] or "")

            if st.form_submit_button("Actualizar Orden", type="primary"):
                conn = get_conn()
                conn.execute(
                    """
                    UPDATE ordenes
                    SET tecnico_asignado = ?, fecha_programada = ?, estado = ?, observaciones = ?
                    WHERE id = ?
                    """,
                    (nuevo_tecnico, nueva_fecha.isoformat(), nuevo_estado, nuevas_obs.strip(), ot_id),
                )
                conn.commit()
                conn.close()
                st.success(f"Orden {fila['Código OT']} actualizada.")
                st.rerun()

# --- TAB 4: CONTROL DE MATERIALES Y COSTOS ---
with tab4:
    st.subheader("Registro de Materiales, Repuestos y Costos por Orden")
    if df_ordenes.empty:
        st.info("Registra primero una orden de trabajo.")
    else:
        opciones_mat = {
            f"{row['Código OT']} - {row['Equipo']}": int(row["id"])
            for _, row in df_ordenes.iterrows()
        }
        sel_mat = st.selectbox("Orden de Trabajo a cargar costos", list(opciones_mat.keys()))
        ot_mat_id = opciones_mat[sel_mat]

        with st.form("form_material", clear_on_submit=True):
            cm1, cm2, cm3 = st.columns([3, 1, 1])
            desc_mat = cm1.text_input("Descripción del material o repuesto *")
            cant_mat = cm2.number_input("Cantidad", min_value=0.1, value=1.0, step=1.0)
            costo_mat = cm3.number_input("Costo Unitario ($)", min_value=0.0, value=10.0, step=0.5)

            if st.form_submit_button("Agregar Material", type="primary"):
                if not desc_mat.strip():
                    st.error("Ingresa la descripción del material.")
                else:
                    subtotal = round(cant_mat * costo_mat, 2)
                    conn = get_conn()
                    conn.execute(
                        """
                        INSERT INTO materiales (orden_id, descripcion, cantidad, costo_unitario, subtotal)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (ot_mat_id, desc_mat.strip(), cant_mat, costo_mat, subtotal),
                    )
                    conn.commit()
                    conn.close()
                    st.success(f"Material agregado (${subtotal:,.2f}).")
                    st.rerun()

        df_mat_ot = cargar_materiales(ot_mat_id)
        st.markdown("**Materiales cargados a esta orden:**")
        if df_mat_ot.empty:
            st.caption("Sin materiales registrados todavía.")
        else:
            st.dataframe(df_mat_ot.drop(columns=["id"]), use_container_width=True, hide_index=True)
            st.info(f"**Costo total de materiales para esta orden:** ${df_mat_ot['Subtotal ($)'].sum():,.2f}")

        st.divider()
        st.markdown("**Historial general de materiales y costos:**")
        st.dataframe(cargar_materiales(), use_container_width=True, hide_index=True)