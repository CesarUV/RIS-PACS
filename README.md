# RIS/PACS orientado a investigación

**Implementación de un sistema RIS/PACS para la gestión de imágenes médicas orientada a investigación**  
Proyecto de título · Ingeniería Civil Biomédica · Universidad de Valparaíso

![Orthanc](https://img.shields.io/badge/Orthanc-25.12.3-176B87)
![GNU Health](https://img.shields.io/badge/GNU%20Health-5.0.6-176B87)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![DICOMweb](https://img.shields.io/badge/Estándar-DICOMweb-387C79)

## 1. Descripción y propósito

La gestión de imágenes médicas en investigación requiere mecanismos de almacenamiento organizado, búsqueda, recuperación y acceso desde herramientas de análisis, evitando depender exclusivamente del intercambio manual de archivos.

El proyecto implementa una plataforma RIS/PACS basada en tecnologías abiertas que combina la gestión de información radiológica (RIS) con un repositorio de imágenes DICOM (PACS), visualizadores web y una interfaz de integración mediante DICOMweb.

Su objetivo es facilitar la consulta, recuperación y procesamiento de imágenes desde aplicaciones externas, así como el retorno de resultados al repositorio, conservando las referencias a los estudios originales cuando corresponda.

## 2. Funcionalidades

- Almacenamiento persistente de estudios, series e instancias DICOM.
- Búsqueda por metadatos y organización mediante etiquetas.
- Gestión radiológica en GNU Health e integración mediante `health_orthanc`.
- Visualización mediante OHIF y Stone Web Viewer.
- Portal web de acceso a servicios y guía DICOMweb.
- Interfaz de investigación personalizada basada en Orthanc Explorer 2, con agrupación visual mediante carpetas y etiquetas.
- Consulta, recuperación y almacenamiento mediante QIDO-RS, WADO-RS y STOW-RS.
- Integración con clientes Python y 3D Slicer.
- Generación de derivados DICOM; la validación integral de almacenamiento y trazabilidad de los distintos tipos de derivados permanece pendiente.
- Autenticación, control de operaciones por perfil, restricciones de red y HTTPS.
- Despliegue mediante contenedores y configuración inicial parametrizable.

## 3. Arquitectura

```mermaid
flowchart TD
    U["Investigador / Profesor / Administrador"] -->|HTTPS| N["Nginx · Proxy inverso"]
    C["3D Slicer / Cliente Python"] <-->|DICOMweb sobre HTTPS| N
    N --> P["Portal y guía DICOMweb"]
    N --> O["Orthanc · PACS"]
    N --> G["GNU Health · RIS"]
    N --> E["Interfaz de investigación"]
    E --> O
    G <-->|health_orthanc| O
    G <--> DB[(PostgreSQL 16)]
    O --> S[(Almacenamiento DICOM)]
    O --- V["OHIF / Stone / Explorer 2"]
```

La arquitectura utiliza cuatro servicios Docker Compose. Los visualizadores se integran en Orthanc; Nginx sirve el portal y la interfaz de investigación. Los datos permanecen en directorios persistentes del servidor, fuera del repositorio Git.

| Componente | Versión o tecnología | Función |
| --- | --- | --- |
| Orthanc | 25.12.3 | PACS, repositorio DICOM y API |
| GNU Health | 5.0.6 | RIS e integración radiológica |
| Tryton | 7.0.58 | Plataforma de GNU Health |
| PostgreSQL | 16 | Base de datos del RIS |
| OHIF y Stone Web Viewer | Plugins de Orthanc | Visualización web |
| Orthanc Explorer 2 | Interfaz web personalizada | Gestión y organización de estudios |
| Nginx | stable-alpine | Proxy inverso, TLS y control de red |
| Docker Compose | v2 | Gestión de contenedores |
| Python | 3.12 en GNU Health | Configuración e integración |
| 3D Slicer | 5.12.4 en las pruebas | Procesamiento y segmentación |

## 4. Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| [compose.yaml](compose.yaml) | Configuración base de Orthanc |
| [compose.override.yaml](compose.override.yaml) | GNU Health, PostgreSQL, Nginx y red Docker |
| [configurar.py](configurar.py) | Generación de configuración, credenciales y certificados |
| [.env.example](.env.example) | Variables de referencia sin secretos |
| [orthanc/scripts/](orthanc/scripts/) | Filtro de acceso y scripts de prueba |
| [gnuhealth/docker/](gnuhealth/docker/) | Plantilla Tryton y parche de integración |
| [migracion-docker/gnuhealth/](migracion-docker/gnuhealth/) | Dockerfile, dependencias y cliente SAO |
| [nginx/conf.d/](nginx/conf.d/) | Plantillas del proxy inverso |
| [nginx/www/orthanc-investigacion/](nginx/www/orthanc-investigacion/) | Interfaz de investigación compilada |
| [portal/](portal/) | Portal y guía web DICOMweb |
| [desarrollo/orthanc-explorer-2/](desarrollo/orthanc-explorer-2/) | Componentes Vue modificados |
| [pruebas_dicomweb/](pruebas_dicomweb/) | Clientes experimentales y almacenamiento de derivados |

Las personalizaciones de Explorer 2 se realizaron sobre la revisión original `a40b5c57e9cf7ca7340ea3bfebb33f8c39ccaf8d`. Se incluye la interfaz compilada; reconstruirla requiere recuperar el proyecto original y aplicar las modificaciones. El procedimiento completo de reconstrucción está pendiente de documentación.

## 5. Requisitos e instalación

> **Estado de entrega:** se ha validado la generación de configuraciones, la construcción de GNU Health con caché y la inicialización independiente de su base de datos. El despliegue integral desde un clon nuevo permanece pendiente de validación. Los siguientes pasos constituyen una guía inicial.

### 5.1. Requisitos

- Linux (entorno utilizado: Ubuntu 24.04).
- Git, Docker Engine y Docker Compose v2.
- Python 3 y OpenSSL.
- Permisos para ejecutar Docker y ajustar propietarios de directorios.
- Dirección IPv4 del servidor y redes autorizadas.
- Espacio de almacenamiento acorde al volumen de imágenes.
- Puertos disponibles según Compose: 443, 8443, 9444, 8043, 4243, 55432 y 8000.

Utilizar un servidor nuevo o entorno aislado. No reutilizar directorios de datos ni ejecutar estos pasos sobre la instalación original. Comprobar conflictos de puertos y subredes antes de iniciar servicios.

### 5.2. Obtener y configurar el proyecto

```bash
git clone https://github.com/CesarUV/RIS-PACS.git
cd RIS-PACS
python3 configurar.py
```

El configurador solicita la IP LAN del servidor, las redes autorizadas en notación CIDR y una subred Docker privada. Genera `.env`, las configuraciones en `.runtime/` y un certificado TLS autofirmado. No inicia Docker ni sobrescribe una configuración existente.

Comprobar las rutas y las subredes Docker existentes:

```bash
ip -4 route
for red in $(docker network ls -q); do
    docker network inspect "$red" --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}} {{end}}'
done
```

### 5.3. Permisos y construcción de GNU Health

```bash
sudo chown 10001:10001 gnuhealth/docker/attach
sudo chmod 750 gnuhealth/docker/attach
sudo chgrp 10001 .runtime/gnuhealth/trytond.conf
chmod 640 .runtime/gnuhealth/trytond.conf

docker compose config --quiet
docker compose build gnuhealth
```

GNU Health utiliza el UID y GID 10001 dentro del contenedor. Los permisos permiten acceder a los adjuntos y a la configuración privada.

### 5.4. Inicialización de la base de datos (solo instalación nueva)

```bash
docker compose up -d --wait postgres-gnuhealth
docker compose run --rm --no-deps gnuhealth trytond-admin \
  -c /app/config/trytond.conf -d gnuhealth --all
docker compose run --rm --no-deps gnuhealth trytond-admin \
  -c /app/config/trytond.conf -d gnuhealth \
  -u health health_imaging health_orthanc --activate-dependencies
```

Durante la inicialización se solicita el correo y la contraseña del administrador de GNU Health. Esta cuenta es independiente del administrador de Orthanc.

En las pruebas se activaron diez módulos: `company`, `country`, `currency`, `health`, `health_imaging`, `health_orthanc`, `ir`, `party`, `product` y `res`.

### 5.5. Inicio de servicios

```bash
docker compose up -d
docker compose ps
```

Todavía debe configurarse el servidor Orthanc dentro de GNU Health en la nueva base de datos, verificar la sincronización y los enlaces a visualizadores, y completar las pruebas de acceso. Estos procedimientos se desarrollarán en la guía de implementación.

## 6. Acceso al sistema

Reemplazar `IP_SERVIDOR` por la dirección configurada.

| Servicio | Ruta |
| --- | --- |
| Portal | `https://IP_SERVIDOR/portal/` |
| Orthanc Explorer 2 | `https://IP_SERVIDOR/ui/app/` |
| Interfaz de investigación | `https://IP_SERVIDOR/ui/investigacion/` |
| GNU Health | `https://IP_SERVIDOR:8443/` |
| URL base DICOMweb | `https://IP_SERVIDOR/dicom-web` |
| Guía DICOMweb | `https://IP_SERVIDOR/portal/guia-dicomweb.html` |

Los accesos están sujetos a las redes autorizadas. Distribuir el certificado público `.runtime/nginx/ssl/orthanc.crt` por un canal confiable y verificarlo antes de incorporarlo a los clientes. Nunca distribuir la clave privada.

### Perfiles de Orthanc

| Usuario | Consulta y recuperación | Carga DICOM | Etiquetas y eliminación | Administración |
| --- | --- | --- | --- | --- |
| `investigador` | Sí | Sí | No | No |
| `profesor` | Sí | Sí | Sí, en rutas autorizadas | Restringida |
| `admin` | Sí | Sí | Sí | Completa |

La tabla resume el [filtro Lua activo](orthanc/scripts/permisos.lua). Los permisos se aplican a solicitudes HTTP y no constituyen aislamiento de pacientes o proyectos. GNU Health mantiene su propia autenticación. Verificar los permisos efectivos durante la instalación.

## 7. Interoperabilidad mediante DICOMweb

| Operación | Servicio | Método y ruta relativa a la URL base |
| --- | --- | --- |
| Buscar estudios | QIDO-RS | GET `/studies` |
| Buscar series | QIDO-RS | GET `/studies/{StudyInstanceUID}/series` |
| Recuperar una serie | WADO-RS | GET `/studies/{StudyInstanceUID}/series/{SeriesInstanceUID}` |
| Almacenar objetos DICOM | STOW-RS | POST `/studies` |

Ejemplo de consulta (curl solicita la contraseña de forma interactiva):

```bash
curl --cacert /ruta/al/orthanc.crt -u investigador \
  -H 'Accept: application/dicom+json' \
  'https://IP_SERVIDOR/dicom-web/studies'
```

Flujo previsto de investigación: **consultar → recuperar → visualizar y procesar → generar derivados → almacenar → verificar referencias DICOM**.

La carpeta [pruebas_dicomweb/](pruebas_dicomweb/) contiene clientes experimentales, incluido [investigador_v3.py](pruebas_dicomweb/investigador_v3.py), y funciones de almacenamiento en [almacenamiento_dicom.py](pruebas_dicomweb/almacenamiento_dicom.py). Requieren dependencias adicionales como requests, pydicom, NumPy y PySide6, y adaptación a la dirección y certificado del servidor.

## 8. Resultados y estado de validación

| Prueba | Resultado registrado |
| --- | --- |
| Consulta y recuperación DICOMweb | Exitosa en el sistema original |
| Recuperación de serie MR | 22 instancias |
| Recuperación de serie CT desde cliente externo | 150 instancias |
| Visualización en 3D Slicer | Exitosa |
| Generación y exportación DICOM SEG | Exitosa |
| Acceso desde red institucional de alumnos | Exitoso, sujeto a redes autorizadas |
| Configuración automática de entrega | Exitosa |
| Generación de certificado HTTPS | Exitosa |
| Validación sintáctica de Compose | Exitosa |
| Construcción de GNU Health con caché | Exitosa |
| Inicialización de base independiente | 10 módulos activados |
| Auditoría inicial con Gitleaks | Sin hallazgos en la revisión realizada |

Los resultados del sistema original y los de la copia de entrega corresponden a entornos distintos. Queda pendiente reproducir el despliegue completo desde un clon nuevo, validar los perfiles de extremo a extremo, confirmar la integración RIS/PACS sobre la nueva base de datos y completar la validación de almacenamiento y trazabilidad de derivados SEG/SR.

## 9. Seguridad y persistencia

- Las contraseñas reales, claves privadas, configuraciones locales y bases de datos están excluidas mediante [.gitignore](.gitignore). No se incluyen los estudios médicos utilizados en las pruebas.
- `orthanc/data/` conserva el repositorio DICOM; `gnuhealth/postgres-data/` almacena PostgreSQL; `gnuhealth/docker/attach/` conserva adjuntos.
- Estos directorios requieren respaldos independientes y control de acceso. GitHub no reemplaza un respaldo de datos.
- El acceso remoto o VPN requiere configuración y autorización institucional. No exponer los servicios directamente a Internet.
- Utilizar datos anonimizados o debidamente autorizados. Verificar políticas institucionales y controles de acceso antes de incorporar información real.

## 10. Documentación y trabajos futuros

La guía de implementación universitaria complementará este README con la descripción del problema, metodología, procedimientos detallados, resultados y anexos.

Se contempla completar la validación reproducible en un servidor nuevo, documentar mantenimiento y recuperación, verificar el almacenamiento de derivados, evaluar el almacenamiento NAS y habilitar acceso remoto autorizado según las condiciones institucionales.

## 11. Autoría y componentes de terceros

Proyecto académico de Ingeniería Civil Biomédica de la Universidad de Valparaíso. La solución integra software de terceros; las personalizaciones y scripts propios se distinguen de los componentes originales.

Consultar las licencias y avisos de copyright incluidos en los componentes distribuidos, en particular [SAO](migracion-docker/gnuhealth/sao/LICENSE). La revisión definitiva de licencias, atribuciones y condiciones de redistribución permanece pendiente. Este documento no establece una licencia general para el repositorio.

Documentación de referencia: [Orthanc](https://orthanc.uclouvain.be/book/), [GNU Health](https://www.gnuhealth.org/), [Tryton](https://docs.tryton.org/7.0/), [DICOM](https://www.dicomstandard.org/), [3D Slicer](https://www.slicer.org/) y [Docker](https://docs.docker.com/).

---

**Alcance:** plataforma orientada a investigación y desarrollo académico. No validada para uso clínico ni diagnóstico.
