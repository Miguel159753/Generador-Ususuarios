import sqlite3
import random
import csv
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor

# ------------------ SINGLETON DB ------------------
class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance.crear_tabla()
        return cls._instance

    def crear_tabla(self):
        conn = sqlite3.connect("usuarios.db")
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT,
            apellido TEXT,
            edad INTEGER,
            documento TEXT UNIQUE,
            ciudad TEXT,
            pais TEXT,
            idioma TEXT
        )
        """)
        conn.commit()
        conn.close()

    def guardar(self, usuario):
        try:
            conn = sqlite3.connect("usuarios.db")
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO usuarios(nombre, apellido, edad, documento, ciudad, pais, idioma)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, usuario.to_tuple())
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print("Error al guardar:", e)
            return False

    def obtener_todos(self):
        conn = sqlite3.connect("usuarios.db")
        datos = conn.cursor().execute("SELECT * FROM usuarios").fetchall()
        conn.close()
        return datos


# ---------------------ABSTRACCIÓN ------------------
class Persona(ABC):
    def __init__(self, nombre, edad, ciudad, pais):
        self._nombre = nombre
        self._edad = edad
        self._ciudad = ciudad
        self._pais = pais

    @abstractmethod
    def generar_documento(self):
        pass

    @abstractmethod
    def to_tuple(self):
        pass


# ------------------ STRATEGY ------------------
class DocumentoStrategy(ABC):
    @abstractmethod
    def generar(self, edad):
        pass


class DocumentoEmpresa(DocumentoStrategy):
    def generar(self, edad):
        return "9" + str(random.randint(10000000, 9999999999))


class DocumentoMenor(DocumentoStrategy):
    def generar(self, edad):
        return str(random.randint(11000000, 19999999))


class DocumentoAdulto(DocumentoStrategy):
    def generar(self, edad):
        longitud = random.randint(9, 11)
        return str(random.randint(10**(longitud - 1), 10**longitud - 1))


# ------------------ HERENCIA + POLIMORFISMO ------------------
class PersonaNatural(Persona):
    def __init__(self, nombre, apellido, edad, ciudad, pais):
        super().__init__(nombre, edad, ciudad, pais)
        self._apellido = apellido

    def generar_documento(self):
        if self._edad < 18:
            return DocumentoMenor().generar(self._edad)
        return DocumentoAdulto().generar(self._edad)

    def generar_documento_unico(self):
        db = Database()
        while True:
            doc = self.generar_documento()
            existentes = [u[4] for u in db.obtener_todos()]
            if doc not in existentes:
                return doc

    def to_tuple(self):
        idioma = "Español" if self._pais == "Colombia" else "Inglés"
        return (
            self._nombre,
            self._apellido,
            self._edad,
            self.generar_documento_unico(),
            self._ciudad,
            self._pais,
            idioma
        )


class Empresa(Persona):
    def __init__(self, nombre, edad, ciudad, pais):
        super().__init__(nombre, edad, ciudad, pais)

    def generar_documento(self):
        return DocumentoEmpresa().generar(self._edad)

    def generar_documento_unico(self):
        db = Database()
        while True:
            doc = self.generar_documento()
            existentes = [u[4] for u in db.obtener_todos()]
            if doc not in existentes:
                return doc

    def to_tuple(self):
        idioma = "Español" if self._pais == "Colombia" else "Inglés"
        return (
            self._nombre,
            "",
            self._edad,
            self.generar_documento_unico(),
            self._ciudad,
            self._pais,
            idioma
        )


# ------------------ FACTORY ------------------
class UsuarioFactory:
    nombres = ["Juan", "Maria", "Carlos", "Ana"]
    apellidos = ["Gomez", "Perez", "Lopez"]
    ciudades = ["Bogotá", "Cali", "Medellín"]
    paises = ["Colombia", "USA", "Francia"]

    @staticmethod
    def crear():
        es_empresa = random.choice([True, False])
        nombre = random.choice(UsuarioFactory.nombres)
        edad = random.randint(11, 79)
        ciudad = random.choice(UsuarioFactory.ciudades)
        pais = random.choice(UsuarioFactory.paises)

        if es_empresa:
            return Empresa(nombre, edad, ciudad, pais)
        else:
            apellido = random.choice(UsuarioFactory.apellidos)
            return PersonaNatural(nombre, apellido, edad, ciudad, pais)


# ------------------ GENERADOR ------------------
class GeneradorUsuarios:
    def __init__(self):
        self.db = Database()

    def generar(self, cantidad):
        usuarios = []

        def crear_guardar():
            user = UsuarioFactory.crear()
            if self.db.guardar(user):
                return user.to_tuple()
            return None

        with ThreadPoolExecutor() as executor:
            resultados = executor.map(lambda _: crear_guardar(), range(cantidad))

        for r in resultados:
            if r:
                usuarios.append(r)

        return usuarios


# ------------------ CSV ------------------
def exportar_csv(datos):
    with open("usuarios.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Nombre", "Apellido", "Edad", "Documento", "Ciudad", "Pais", "Idioma"])
        writer.writerows(datos)


# ------------------ MAIN ------------------
if __name__ == "__main__":
    cantidad = int(input("Cantidad de registros: "))

    generador = GeneradorUsuarios()
    datos = generador.generar(cantidad)

    exportar_csv(datos)

    db = Database()
    print(f"Registros en DB: {len(db.obtener_todos())}")
    print("Proceso completado correctamente.")