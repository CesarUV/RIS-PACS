import sys
import requests
import urllib3
import numpy as np
import pydicom
from almacenamiento_dicom import guardar_derivado

from io import BytesIO
from email import policy
from email.parser import BytesParser

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTreeWidget, QTreeWidgetItem,
    QMessageBox, QSplitter, QSlider
)

urllib3.disable_warnings(
    urllib3.exceptions.InsecureRequestWarning
)


class Investigador(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Research PACS V2")
        self.resize(1350, 850)

        self.instancias = []
        self.indice = 0
        self.original = None
        self.procesada = None
        self.dataset = None
        self.study_uid = None
        self.series_uid = None

        layout = QVBoxLayout(self)

        titulo = QLabel("Research PACS")
        titulo.setObjectName("titulo")
        layout.addWidget(titulo)

        layout.addWidget(QLabel(
            "Entorno independiente de investigación médica"
        ))

        conexion = QHBoxLayout()

        self.servidor = QLineEdit(
            "https://127.0.0.1/dicom-web"
        )

        self.usuario = QLineEdit("admin")
        self.usuario.setMaximumWidth(150)

        self.password = QLineEdit()
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password.setPlaceholderText("Contraseña")

        conexion.addWidget(QLabel("Servidor:"))
        conexion.addWidget(self.servidor)
        conexion.addWidget(QLabel("Usuario:"))
        conexion.addWidget(self.usuario)
        conexion.addWidget(self.password)

        boton = QPushButton("Conectar")
        boton.clicked.connect(self.consultar)
        conexion.addWidget(boton)

        layout.addLayout(conexion)

        self.estado = QLabel("Estado: Sin conexión")
        layout.addWidget(self.estado)

        panel = QSplitter(Qt.Orientation.Horizontal)

        izquierda = QWidget()
        izq = QVBoxLayout(izquierda)

        self.buscar = QLineEdit()
        self.buscar.setPlaceholderText("Buscar paciente...")
        self.buscar.returnPressed.connect(self.consultar)

        izq.addWidget(self.buscar)

        boton_buscar = QPushButton("Buscar estudios")
        boton_buscar.clicked.connect(self.consultar)
        izq.addWidget(boton_buscar)

        self.arbol = QTreeWidget()
        self.arbol.setHeaderLabels(["Estudios y series"])
        self.arbol.itemDoubleClicked.connect(
            self.seleccionar
        )

        izq.addWidget(self.arbol)

        panel.addWidget(izquierda)

        derecha = QWidget()
        der = QVBoxLayout(derecha)

        self.info = QLabel(
            "Selecciona una serie para visualizar sus imágenes"
        )
        self.info.setWordWrap(True)
        der.addWidget(self.info)

        imagenes = QHBoxLayout()

        original_layout = QVBoxLayout()
        original_layout.addWidget(QLabel("IMAGEN ORIGINAL"))

        self.vista_original = QLabel("Sin imagen")
        self.preparar_visor(self.vista_original)
        original_layout.addWidget(self.vista_original)

        procesada_layout = QVBoxLayout()
        procesada_layout.addWidget(QLabel("IMAGEN PROCESADA"))

        self.vista_procesada = QLabel("Sin procesamiento")
        self.preparar_visor(self.vista_procesada)
        procesada_layout.addWidget(self.vista_procesada)

        imagenes.addLayout(original_layout)
        imagenes.addLayout(procesada_layout)

        der.addLayout(imagenes)

        navegacion = QHBoxLayout()

        anterior = QPushButton("Anterior")
        anterior.clicked.connect(lambda: self.navegar(-1))

        siguiente = QPushButton("Siguiente")
        siguiente.clicked.connect(lambda: self.navegar(1))

        self.contador = QLabel("Imagen 0 de 0")
        self.contador.setAlignment(Qt.AlignmentFlag.AlignCenter)

        navegacion.addWidget(anterior)
        navegacion.addWidget(self.contador)
        navegacion.addWidget(siguiente)

        der.addLayout(navegacion)

        self.intensidad_texto = QLabel("Intensidad: 150 %")
        der.addWidget(self.intensidad_texto)

        self.intensidad = QSlider(Qt.Orientation.Horizontal)
        self.intensidad.setRange(50, 200)
        self.intensidad.setValue(150)

        self.intensidad.valueChanged.connect(
            lambda valor: self.intensidad_texto.setText(
                f"Intensidad: {valor} %"
            )
        )

        der.addWidget(self.intensidad)

        procesar = QPushButton("Procesar imagen")
        procesar.clicked.connect(self.procesar)
        der.addWidget(procesar)

        guardar = QPushButton("Guardar resultado en PACS")
        guardar.clicked.connect(self.guardar_resultado)
        der.addWidget(guardar)

        self.resultado = QLabel(
            "Procesamiento experimental. Sin uso diagnóstico."
        )
        self.resultado.setWordWrap(True)
        der.addWidget(self.resultado)

        panel.addWidget(derecha)
        panel.setSizes([350, 1000])

        layout.addWidget(panel)

        self.setStyleSheet("""
            QWidget {
                background: #f1f5f9;
                color: #1e293b;
                font-size: 14px;
            }

            QLabel#titulo {
                font-size: 30px;
                font-weight: bold;
                color: #164e63;
                padding: 10px;
            }

            QLineEdit {
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 9px;
            }

            QPushButton {
                background: #0e7490;
                color: white;
                border-radius: 6px;
                padding: 10px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #155e75;
            }

            QTreeWidget {
                background: white;
                border: 1px solid #cbd5e1;
            }

            QHeaderView::section {
                background: #164e63;
                color: white;
                padding: 8px;
            }
        """)

    def preparar_visor(self, visor):
        visor.setMinimumSize(300, 300)
        visor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        visor.setStyleSheet(
            "background: #000000; color: white;"
        )

    def valor(self, datos, tag, defecto=""):
        valores = datos.get(tag, {}).get("Value", [])

        if not valores:
            return defecto

        valor = valores[0]

        if isinstance(valor, dict):
            return valor.get("Alphabetic", defecto)

        return str(valor)

    def solicitar(self, ruta, accept, params=None):

        url = self.servidor.text().strip().rstrip("/")

        respuesta = requests.get(
            url + ruta,
            auth=(
                self.usuario.text(),
                self.password.text()
            ),
            headers={"Accept": accept},
            params=params,
            verify=False,
            timeout=30
        )

        respuesta.raise_for_status()
        return respuesta

    def error(self, error):
        self.estado.setText("Estado: Error en la operación")
        QMessageBox.warning(self, "Error", str(error))

    def limpiar_imagenes(self):
        self.original = None
        self.procesada = None
        self.dataset = None
        self.vista_original.clear()
        self.vista_original.setText("Sin imagen")
        self.vista_procesada.clear()
        self.vista_procesada.setText("Sin procesamiento")
        self.resultado.setText(
            "Procesamiento experimental. Sin uso diagnóstico."
        )

    def consultar(self):

        try:
            self.arbol.clear()
            self.limpiar_imagenes()
            self.instancias = []
            self.contador.setText("Imagen 0 de 0")

            self.estado.setText("Consultando estudios...")
            QApplication.processEvents()

            filtro = self.buscar.text().strip()

            params = {}

            if filtro:
                params["PatientName"] = "*" + filtro + "*"

            estudios = self.solicitar(
                "/studies",
                "application/dicom+json",
                params
            ).json()

            for estudio in estudios:

                paciente = self.valor(
                    estudio, "00100010", "Sin nombre"
                )

                uid = self.valor(estudio, "0020000D")

                fecha = self.valor(estudio, "00080020")

                modalidad = self.valor(estudio, "00080061")

                nodo = QTreeWidgetItem([
                    f"{paciente} | {modalidad} | {fecha}"
                ])

                nodo.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    ("estudio", uid)
                )

                self.arbol.addTopLevelItem(nodo)

            self.estado.setText(
                f"Conectado | {len(estudios)} estudios encontrados"
            )

        except Exception as error:
            self.error(error)

    def seleccionar(self, item, columna):

        datos = item.data(0, Qt.ItemDataRole.UserRole)

        if not datos:
            return

        try:

            if datos[0] == "estudio":

                study_uid = datos[1]

                series = self.solicitar(
                    f"/studies/{study_uid}/series",
                    "application/dicom+json"
                ).json()

                item.takeChildren()

                for serie in series:

                    descripcion = self.valor(
                        serie, "0008103E", "Sin descripción"
                    )

                    series_uid = self.valor(
                        serie, "0020000E"
                    )

                    cantidad = self.valor(
                        serie, "00201209", "?"
                    )

                    hijo = QTreeWidgetItem([
                        f"{descripcion} ({cantidad} instancias)"
                    ])

                    hijo.setData(
                        0,
                        Qt.ItemDataRole.UserRole,
                        ("serie", study_uid, series_uid)
                    )

                    item.addChild(hijo)

                item.setExpanded(True)

            elif datos[0] == "serie":

                self.study_uid = datos[1]
                self.series_uid = datos[2]

                self.limpiar_imagenes()
                self.instancias = []

                ruta = (
                    f"/studies/{self.study_uid}"
                    f"/series/{self.series_uid}/instances"
                )

                instancias = self.solicitar(
                    ruta,
                    "application/dicom+json"
                ).json()

                def numero_instancia(datos):
                    try:
                        return int(self.valor(
                            datos, "00200013", "0"
                        ))
                    except ValueError:
                        return 0

                instancias.sort(key=numero_instancia)

                self.instancias = [
                    self.valor(i, "00080018")
                    for i in instancias
                ]

                self.indice = 0
                self.cargar_imagen()

        except Exception as error:
            self.error(error)

    def cargar_imagen(self):

        self.limpiar_imagenes()

        if not self.instancias:
            return

        uid = self.instancias[self.indice]

        ruta = (
            f"/studies/{self.study_uid}"
            f"/series/{self.series_uid}"
            f"/instances/{uid}"
        )

        self.estado.setText("Recuperando imagen...")
        QApplication.processEvents()

        respuesta = self.solicitar(
            ruta,
            'multipart/related; type="application/dicom"; '
            'transfer-syntax=*'
        )

        encabezado = (
            "Content-Type: "
            + respuesta.headers["Content-Type"]
            + "\r\nMIME-Version: 1.0\r\n\r\n"
        ).encode()

        mensaje = BytesParser(
            policy=policy.default
        ).parsebytes(encabezado + respuesta.content)

        dicom = None

        for parte in mensaje.iter_parts():

            if parte.get_content_type() == "application/dicom":
                dicom = parte.get_payload(decode=True)
                break

        if dicom is None:
            raise RuntimeError("No se recibió un objeto DICOM")

        self.dataset = pydicom.dcmread(BytesIO(dicom))
        pixeles = self.dataset.pixel_array

        if (
            pixeles.ndim != 2
            or self.dataset.SamplesPerPixel != 1
        ):
            raise RuntimeError(
                "Esta versión admite imágenes monocromáticas "
                "de un solo cuadro."
            )

        self.original = pixeles.copy()

        self.minimo = float(self.original.min())
        self.maximo = float(self.original.max())

        self.mostrar(
            self.original,
            self.vista_original
        )

        self.contador.setText(
            f"Imagen {self.indice + 1} de {len(self.instancias)}"
        )

        self.info.setText(
            f"Paciente: {self.dataset.get('PatientName', '')} | "
            f"Serie: {self.dataset.get('SeriesDescription', '')} | "
            f"Dimensiones: {self.dataset.Rows} x "
            f"{self.dataset.Columns}"
        )

        self.estado.setText(
            "Imagen recuperada correctamente mediante WADO-RS"
        )

    def mostrar(self, pixeles, visor):

        rango = max(self.maximo - self.minimo, 1)

        imagen = np.clip(
            (pixeles.astype(np.float64) - self.minimo)
            * 255 / rango,
            0,
            255
        ).astype(np.uint8)

        if self.dataset.PhotometricInterpretation == "MONOCHROME1":
            imagen = 255 - imagen

        imagen = np.ascontiguousarray(imagen)

        alto, ancho = imagen.shape

        qimage = QImage(
            imagen.data,
            ancho,
            alto,
            imagen.strides[0],
            QImage.Format.Format_Grayscale8
        ).copy()

        pixmap = QPixmap.fromImage(qimage)

        visor.setPixmap(
            pixmap.scaled(
                400,
                400,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    def navegar(self, cambio):

        if not self.instancias:
            return

        nuevo = self.indice + cambio

        if 0 <= nuevo < len(self.instancias):

            self.indice = nuevo

            try:
                self.cargar_imagen()
            except Exception as error:
                self.error(error)

    def procesar(self):

        if self.original is None:

            QMessageBox.information(
                self,
                "Información",
                "Primero debes seleccionar una imagen."
            )
            return

        self.intensidad_aplicada = self.intensidad.value()
        factor = self.intensidad_aplicada / 100
        bits = int(self.dataset.BitsStored)

        if self.dataset.PixelRepresentation == 0:
            minimo = 0
            maximo = (2 ** bits) - 1
        else:
            minimo = -(2 ** (bits - 1))
            maximo = (2 ** (bits - 1)) - 1

        self.procesada = np.clip(
            self.original.astype(np.float64) * factor,
            minimo,
            maximo
        ).astype(self.original.dtype)

        self.mostrar(
            self.procesada,
            self.vista_procesada
        )

        modificados = np.count_nonzero(
            self.original != self.procesada
        )

        self.resultado.setText(
            f"Procesamiento completado | "
            f"Píxeles modificados: {modificados} | "
            "Resultado en memoria, sin guardar en el PACS."
        )



    def guardar_resultado(self):

        if self.procesada is None:
            QMessageBox.information(
                self,
                "Información",
                "Primero debes procesar una imagen."
            )
            return

        confirmar = QMessageBox.question(
            self,
            "Guardar resultado",
            "Se creará una nueva imagen derivada en Orthanc. "
            "La imagen original no será sobrescrita. "
            "¿Deseas continuar?"
        )

        if confirmar != QMessageBox.StandardButton.Yes:
            return

        try:
            self.estado.setText(
                "Enviando resultado mediante STOW-RS..."
            )

            resultado = guardar_derivado(
                self.servidor.text().strip(),
                self.usuario.text(),
                self.password.text(),
                self.dataset,
                self.procesada,
                self.intensidad_aplicada
            )

            self.estado.setText(
                "Resultado almacenado y verificado en Orthanc"
            )

            self.resultado.setText(
                "STOW-RS exitoso | HTTP: "
                + str(resultado["http"])
            )

            QMessageBox.information(
                self,
                "Almacenamiento exitoso",
                "La imagen derivada fue almacenada "
                "y localizada mediante DICOMweb."
            )

        except Exception as error:
            self.error(error)


app = QApplication(sys.argv)

ventana = Investigador()
ventana.show()

sys.exit(app.exec())
