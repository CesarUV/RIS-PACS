import sys
import requests
import urllib3

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView,
    QMessageBox
)

urllib3.disable_warnings(
    urllib3.exceptions.InsecureRequestWarning
)


class Investigador(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "Research PACS - Aplicación de investigación"
        )
        self.resize(1100, 650)

        layout = QVBoxLayout(self)

        titulo = QLabel("Research PACS")
        titulo.setObjectName("titulo")
        layout.addWidget(titulo)

        layout.addWidget(QLabel(
            "Aplicación independiente de investigación médica"
        ))

        layout.addWidget(QLabel("Servidor DICOMweb"))

        self.servidor = QLineEdit(
            "https://127.0.0.1/dicom-web"
        )
        layout.addWidget(self.servidor)

        credenciales = QHBoxLayout()

        self.usuario = QLineEdit("admin")
        self.password = QLineEdit()
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        credenciales.addWidget(QLabel("Usuario:"))
        credenciales.addWidget(self.usuario)
        credenciales.addWidget(QLabel("Contraseña:"))
        credenciales.addWidget(self.password)

        layout.addLayout(credenciales)

        self.conectar = QPushButton("Conectar al PACS")
        self.conectar.clicked.connect(self.consultar)
        layout.addWidget(self.conectar)

        self.estado = QLabel("Estado: Sin conexión")
        layout.addWidget(self.estado)

        self.tabla = QTableWidget(0, 6)

        self.tabla.setHorizontalHeaderLabels([
            "Paciente",
            "Descripción del estudio",
            "Fecha",
            "Modalidad",
            "Series",
            "Instancias"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla.setAlternatingRowColors(True)

        layout.addWidget(self.tabla)

        self.setStyleSheet("""
            QWidget {
                background-color: #f1f5f9;
                color: #1e293b;
                font-size: 14px;
            }

            QLabel#titulo {
                font-size: 30px;
                font-weight: bold;
                color: #164e63;
                padding: 12px;
            }

            QLineEdit {
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 10px;
            }

            QPushButton {
                background-color: #0e7490;
                color: white;
                padding: 12px;
                border-radius: 6px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #155e75;
            }

            QTableWidget {
                background: white;
                alternate-background-color: #f0f9ff;
                gridline-color: #e2e8f0;
            }

            QHeaderView::section {
                background: #164e63;
                color: white;
                padding: 10px;
            }
        """)

    def valor(self, estudio, tag):

        valores = estudio.get(tag, {}).get("Value", [])

        resultado = []

        for valor in valores:
            if isinstance(valor, dict):
                resultado.append(
                    valor.get("Alphabetic", "")
                )
            else:
                resultado.append(str(valor))

        return ", ".join(resultado)

    def consultar(self):

        url = self.servidor.text().strip().rstrip("/")

        self.estado.setText("Estado: Consultando PACS...")

        QApplication.processEvents()

        try:

            respuesta = requests.get(
                url + "/studies",
                auth=(
                    self.usuario.text(),
                    self.password.text()
                ),
                headers={
                    "Accept": "application/dicom+json"
                },
                verify=False,
                timeout=20
            )

            respuesta.raise_for_status()

            estudios = respuesta.json()

            self.tabla.setRowCount(len(estudios))

            tags = [
                "00100010",
                "00081030",
                "00080020",
                "00080061",
                "00201206",
                "00201208"
            ]

            for fila, estudio in enumerate(estudios):

                for columna, tag in enumerate(tags):

                    texto = self.valor(estudio, tag)

                    self.tabla.setItem(
                        fila,
                        columna,
                        QTableWidgetItem(texto)
                    )

            self.estado.setText(
                f"Estado: Conectado | "
                f"{len(estudios)} estudios encontrados"
            )

        except Exception as error:

            self.estado.setText("Estado: Error de conexión")

            QMessageBox.critical(
                self,
                "Error",
                str(error)
            )


app = QApplication(sys.argv)

ventana = Investigador()
ventana.show()

sys.exit(app.exec())
