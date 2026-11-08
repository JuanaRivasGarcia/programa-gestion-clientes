# Importamos módulos propios
from modelos import Cliente, Cita, Dolencia
from datetime import datetime

# Importamos módulos
import json
from pathlib import Path
import sqlite3


class RepositorioClientes:
    def __init__(self, carpeta="."):  # carpeta actual
        self.carpeta = carpeta
        Path(self.carpeta).mkdir(exist_ok=True)  # crea la carpeta si no existe
        ruta_bd = Path(self.carpeta) / "clientes.db"
        #Construir la ruta y conectar
        self.conexion = sqlite3.connect(ruta_bd)
        self.conexion.execute('PRAGMA foreign_keys = ON')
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
        self._guardar_dolencias(cliente_id, cliente.dolencias)
        self._guardar_citas(cliente_id, cliente.citas)
        self.conexion.commit()
        
    def _insertar_cliente(self, cliente):
        return self.conexion.execute("INSERT INTO clientes(nombre, nacimiento) VALUES (?, ?)",
            (cliente.nombre, cliente.nacimiento.strftime("%Y-%m-%d"))).lastrowid
        #lastrowid --> Devuelve el id que se ha creado automáticamente

    def _guardar_dolencias(self, cliente_id, dolencias):
        for dolencia in dolencias:
            dolencia_id = self.conexion.execute("INSERT INTO dolencias(cliente_id, descripcion, inicio, estado, resolucion) VALUES (?,?,?,?,?)",
            (cliente_id, dolencia.descripcion, dolencia.inicio.strftime("%Y-%m-%d"), dolencia.estado, dolencia.resolucion)).lastrowid
            self._guardar_observaciones(dolencia_id, dolencia.observaciones)

    def _guardar_observaciones(self, dolencia_id, observaciones):
        for obs in observaciones:
            self.conexion.execute("INSERT INTO observaciones(dolencia_id, fecha, texto) VALUES (?,?,?)",
            (dolencia_id, obs["fecha"], obs["texto"]))
            

    def _guardar_citas(self, cliente_id, citas):
        for cita in citas:
            self.conexion.execute("INSERT INTO citas(cliente_id, fecha_cita, anotacion) VALUES (?, ?, ?)",
            (cliente_id, cita.fecha_cita.strftime("%Y-%m-%d"), cita.anotacion))

                     
    def cargar(self, id_cliente):
        """Carga un cliente desde la base de datos"""
        #fetchone() devuelve una sola fila o None si no encuentra nada
        fila = self.conexion.execute("SELECT id, nombre, nacimiento FROM clientes WHERE id = ?", (id_cliente,)).fetchone()
        if fila is None:
            return None

        dolencias = self._cargar_dolencias(id_cliente)
        citas = self._cargar_citas(id_cliente)
        return Cliente(
                id_cliente = fila[0],
                nombre = fila[1],
                nacimiento = datetime.strptime(fila[2], "%Y-%m-%d").strftime("%d/%m/%Y"),
                dolencias = self._cargar_dolencias(id_cliente),
                citas = self._cargar_citas(id_cliente)
            )
        
    def _cargar_citas(self, cliente_id):
        '''Devuelve una lista de objetos Cita'''
        filas = self.conexion.execute("SELECT fecha_cita, anotacion FROM citas WHERE cliente_id = ?", (cliente_id,)).fetchall()
        citas = []
        for fila in filas:
            fecha_cita = datetime.strptime(fila[0], "%Y-%m-%d").strftime("%d/%m/%Y")
            citas.append(Cita(fecha_cita = fecha_cita, 
                              anotacion = fila[1]))
        return citas

    def _cargar_dolencias(self, cliente_id):
        '''Devuelve una lista de objetos Dolencia'''
        filas = self.conexion.execute("SELECT id, descripcion, inicio, estado, resolucion FROM dolencias WHERE cliente_id = ?", (cliente_id,)).fetchall()
        dolencias = []
        for fila in filas:
            dolencia_id = fila[0]
            inicio = datetime.strptime(fila[2], "%Y-%m-%d").strftime("%d/%m/%Y")
            observaciones = self._cargar_observaciones(dolencia_id)
            dolencias.append(Dolencia(descripcion = fila[1], 
                            inicio = inicio, 
                            estado = fila[3], 
                            resolucion = fila[4],
                            observaciones = observaciones)
                            )
        return dolencias

    def _cargar_observaciones(self, cliente_id):
        '''Devuelve una lista con las observaciones'''
                                                                                                    # Ponemos ',' para convertir en tupla
        filas = self.conexion.execute("SELECT fecha, texto FROM observaciones WHERE dolencia_id = ?", (cliente_id,)).fetchall()
        observaciones = []
        for fila in filas:
            observaciones.append({
                            "fecha": fila[0], 
                            "texto": fila[1]
            })
        return observaciones
 
    def listar_clientes(self):
        """Devuelve una lista de dict con id y nombre del cliente"""
        clientes = []
        # .glob para buscar archivos con el patrón "Cliente_*.json"
        for archivo in Path(self.carpeta).glob("Cliente_*.json"):
            try:
                with open(archivo, "r", encoding="utf-8") as file:
                    datos = json.load(file)
                clientes.append(
                    {
                        "id_cliente": datos["id_cliente"],
                        "nombre": datos["nombre"],
                    }
                )
            except (json.JSONDecodeError, TypeError, ValueError, KeyError):
                continue
        return clientes

    def existe_cliente(self, id_cliente):
        """Devuelve True si ya hay un cliente con dicho ID"""
        nombre_archivo = f"{self.carpeta}/Cliente_{id_cliente}.json"
        return Path(nombre_archivo).exists()  # ¿hay un archivo real en esa ruta?


