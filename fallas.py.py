import sqlite3
import random
from datetime import date, timedelta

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

EQUIPOS_AREAS = [
    ("Compresor de Aire #1", "Planta Producción"),
    ("Compresor de Aire #2", "Planta Producción"),
    ("Banda Transportadora B1", "Empaque"),
    ("Banda Transportadora B2", "Empaque"),
    ("Montacargas Eléctrico #1", "Bodega Central"),
    ("Montacargas Gas #2", "Bodega Central"),
    ("Torno CNC #3", "Maquinado"),
    ("Fresadora Industrial #1", "Maquinado"),
    ("Prensa Hidráulica 50T", "Estampado"),
    ("Caldera de Vapor #1", "Servicios Generales"),
    ("Generador Eléctrico 150kVA", "Subestación"),
    ("Chiller de Enfriamiento", "Planta Producción"),
    ("Selladora Automática #4", "Empaque"),
    ("Puente Grúa 5T", "Almacén de Materia Prima"),
    ("Bomba Centrífuga #2", "Tratamiento de Agua"),
]

FALLAS = [
    "Vibración anormal en eje principal durante operación continua.",
    "Fuga de aceite hidráulico en manguera de alta presión.",
    "Sobrecalentamiento en motor principal después de 1 hora de uso.",
    "Fallo intermitente en sensor fotoeléctrico de parada.",
    "Ruido metálico en caja reductora al arrancar con carga.",
    "Caída de presión en línea neumática secundaria.",
    "Disparo frecuente del breaker térmico en tablero de control.",
    "Desgaste excesivo en banda de transmisión principal.",
    "Fuga leve en sello mecánico de bomba.",
    "Error de lectura en manómetro digital de salida.",
    "Freno electromagnético no libera completamente.",
    "Holgura excesiva en rodamientos de polea tensora.",
]

MATERIALES_CATALOGO = [
    ("Rodamiento SKF 6205", 14.50),
    ("Sello mecánico 1 pulg", 28.00),
    ("Manguera hidráulica 3/8 alta presión", 35.00),
    ("Aceite hidráulico ISO 68 (Galón)", 22.00),
    ("Banda dentada industrial B-52", 19.75),
    ("Contactor trifásico 25A", 42.00),
    ("Sensor inductivo PNP 24V", 31.50),
    ("Kit de empaques y O-rings", 16.00),
    ("Filtro de aire industrial", 24.50),
    ("Breaker termomagnético 3x32A", 38.00),
    ("Grasa sintética de alta temperatura (Tubo)", 11.25),
    ("Válvula solenoide 24VDC", 54.00),
]

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Obtener el último ID para continuar la numeración OT-XXXX sin duplicar
cur.execute("SELECT MAX(id) FROM ordenes")
ultimo_id = cur.fetchone()[0] or 0

hoy = date.today()

for i in range(1, 21):
    nuevo_num = ultimo_id + i
    codigo_ot = f"OT-{nuevo_num:04d}"
    equipo, area = random.choice(EQUIPOS_AREAS)
    falla = random.choice(FALLAS)
    prioridad = random.choices(PRIORIDADES, weights=[2, 4, 3, 1])[0]
    estado = random.choices(ESTADOS, weights=[3, 3, 5, 1])[0]
    tecnico = "Sin asignar" if estado == "Pendiente" and random.random() < 0.4 else random.choice(TECNICOS[1:])

    fecha_rep = hoy - timedelta(days=random.randint(1, 25))
    fecha_prog = fecha_rep + timedelta(days=random.randint(1, 7))
    obs = "Intervención ejecutada y verificada en pruebas." if estado == "Completado" else (
        "En espera de repuesto o diagnóstico en curso." if estado == "En Proceso" else ""
    )

    cur.execute(
        """
        INSERT INTO ordenes (
            codigo_ot, fecha_reporte, equipo, area, descripcion_falla,
            prioridad, tecnico_asignado, fecha_programada, estado, observaciones
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            codigo_ot,
            fecha_rep.isoformat(),
            equipo,
            area,
            falla,
            prioridad,
            tecnico,
            fecha_prog.isoformat(),
            estado,
            obs,
        ),
    )
    orden_id = cur.lastrowid

    # Agregar entre 1 y 3 materiales a las órdenes completadas o en proceso
    if estado in ("Completado", "En Proceso"):
        for _ in range(random.randint(1, 3)):
            desc_mat, precio = random.choice(MATERIALES_CATALOGO)
            cantidad = random.randint(1, 3)
            subtotal = round(cantidad * precio, 2)
            cur.execute(
                """
                INSERT INTO materiales (orden_id, descripcion, cantidad, costo_unitario, subtotal)
                VALUES (?, ?, ?, ?, ?)
                """,
                (orden_id, desc_mat, cantidad, precio, subtotal),
            )

conn.commit()
conn.close()
print("Listo: se cargaron 20 órdenes de trabajo con sus materiales.")