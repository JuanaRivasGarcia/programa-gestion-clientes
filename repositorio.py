# Importamos módulos propios
from modelos import Cliente, Cita, Dolencia
from datetime import datetime

# Importamos módulos
from pathlib import Path
import sqlite3


class RepositorioClientes:
    def __init__(self, carpeta="."):  # carpeta actual
        self.carpeta = carpeta
        Path(self.carpeta).mkdir(exist_ok=True)  # crea la carpeta si no existe
        ruta_bd = Path(self.carpeta) / "clientes.db"
        # Construir la ruta y conectar
        self.conexion = sqlite3.connect(ruta_bd)
        self.conexion.execute("PRAGMA foreign_keys = ON")
        self.conexion.executescript("""
            CREATE TABLE IF NOT EXISTS clientes(
	            id INTEGER PRIMARY KEY,
	            nombre TEXT NOT NULL,
	            nacimiento TEXT)
            ;

            CREATE TABLE IF NOT EXISTS dolencias(
                id INTEGER PRIMARY KEY,
                cliente_id INTEGER NOT NULL,
                descripcion TEXT,
                inicio TEXT,
                estado TEXT,
                resolucion TEXT,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS citas(
                id INTEGER PRIMARY KEY,
                cliente_id INTEGER NOT NULL,
                fecha_cita TEXT NOT NULL,
                anotacion TEXT,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS observaciones(
                id INTEGER PRIMARY KEY,
                dolencia_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                texto TEXT,
                FOREIGN KEY (dolencia_id) REFERENCES dolencias(id)
            );
                    
            """)

    def guardar(self, cliente: Cliente):
        """Guarda los datos del cliente en la base de datos"""
        cliente_id = self._insertar_cliente(cliente)
        cliente.id_cliente = cliente_id # Cliente se guarda el id
        self._guardar_dolencias(cliente_id, cliente.dolencias)
        self._guardar_citas(cliente_id, cliente.citas)
        self.conexion.commit()

    def _insertar_cliente(self, cliente):
        return self.conexion.execute(
            "INSERT INTO clientes(nombre, nacimiento) VALUES (?, ?)",
            (cliente.nombre, cliente.nacimiento.strftime("%Y-%m-%d")),
        ).lastrowid
        # lastrowid --> Devuelve el id que se ha creado automáticamente

    def _guardar_dolencias(self, cliente_id, dolencias):
        for dolencia in dolencias:
            dolencia_id = self.conexion.execute(
                "INSERT INTO dolencias(cliente_id, descripcion, inicio, estado, resolucion) VALUES (?,?,?,?,?)",
                (
                    cliente_id,
                    dolencia.descripcion,
                    dolencia.inicio.strftime("%Y-%m-%d"),
                    dolencia.estado,
                    dolencia.resolucion,
                ),
            ).lastrowid
            self._guardar_observaciones(dolencia_id, dolencia.observaciones)

    def _guardar_observaciones(self, dolencia_id, observaciones):
        for obs in observaciones:
            self.conexion.execute(
                "INSERT INTO observaciones(dolencia_id, fecha, texto) VALUES (?,?,?)",
                (dolencia_id, obs["fecha"], obs["texto"]),
            )

    def _guardar_citas(self, cliente_id, citas):
        for cita in citas:
            self.conexion.execute(
                "INSERT INTO citas(cliente_id, fecha_cita, anotacion) VALUES (?, ?, ?)",
                (cliente_id, cita.fecha_cita.strftime("%Y-%m-%d"), cita.anotacion),
            )

    def agregar_cita(self, cliente_id, cita):
        '''Añade una nueva cita al cliente'''
        self.conexion.execute("INSERT INTO citas(cliente_id, fecha_cita, anotacion) VALUES (?,?,?)",
                              (cliente_id, cita.fecha_cita.strftime("%Y-%m-%d"), cita.anotacion))
        self.conexion.commit()

    def cargar(self, id_cliente):
        """Carga un cliente desde la base de datos"""
        # fetchone() devuelve una sola fila o None si no encuentra nada
        fila = self.conexion.execute(
            "SELECT id, nombre, nacimiento FROM clientes WHERE id = ?", (id_cliente,)
        ).fetchone()
        if fila is None:
            return None

        dolencias = self._cargar_dolencias(id_cliente)
        citas = self._cargar_citas(id_cliente)
        return Cliente(
            id_cliente=fila[0],
            nombre=fila[1],
            nacimiento=datetime.strptime(fila[2], "%Y-%m-%d").strftime("%d/%m/%Y"),
            dolencias=dolencias,
            citas=citas,
        )

    def _cargar_citas(self, cliente_id):
        """Devuelve una lista de objetos Cita"""
        filas = self.conexion.execute(
            "SELECT fecha_cita, anotacion FROM citas WHERE cliente_id = ?",
            (cliente_id,),
        ).fetchall()
        citas = []
        for fila in filas:
            fecha_cita = datetime.strptime(fila[0], "%Y-%m-%d").strftime("%d/%m/%Y")
            citas.append(Cita(fecha_cita=fecha_cita, anotacion=fila[1]))
        return citas

    def _cargar_dolencias(self, cliente_id):
        """Devuelve una lista de objetos Dolencia"""
        filas = self.conexion.execute(
            "SELECT id, descripcion, inicio, estado, resolucion FROM dolencias WHERE cliente_id = ?",
            (cliente_id,),
        ).fetchall()
        dolencias = []
        for fila in filas:
            dolencia_id = fila[0]
            inicio = datetime.strptime(fila[2], "%Y-%m-%d").strftime("%d/%m/%Y")
            observaciones = self._cargar_observaciones(dolencia_id)
            dolencias.append(
                Dolencia(
                    descripcion=fila[1],
                    inicio=inicio,
                    estado=fila[3],
                    resolucion=fila[4],
                    observaciones=observaciones,
                )
            )
        return dolencias

    def _cargar_observaciones(self, dolencia_id):
        """Devuelve una lista con las observaciones"""

        filas = self.conexion.execute(
            "SELECT fecha, texto FROM observaciones WHERE dolencia_id = ?",
            (dolencia_id,),
        ).fetchall()  # La ',' hace tupla
        observaciones = []
        for fila in filas:
            observaciones.append({"fecha": fila[0], "texto": fila[1]})
        return observaciones

    def listar_clientes(self):
        """Devuelve una lista de dict de clientes con nombre y id"""
        filas = self.conexion.execute(
            "SELECT nombre, id FROM clientes ORDER BY nombre"
        ).fetchall()
        clientes = []
        for fila in filas:
            clientes.append({"nombre": fila[0], "id_cliente": fila[1]})
        return clientes

    def existe_cliente(self, id_cliente):
        """Devuelve True si ya hay un cliente con dicho ID"""
        fila = self.conexion.execute(
            "SELECT id FROM clientes WHERE id = ?", (id_cliente,)
        ).fetchone()
        return fila is not None
