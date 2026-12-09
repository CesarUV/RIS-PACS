# RIS/PACS orientado a investigación

Proyecto de título de Ingeniería Civil Biomédica.
Universidad de Valparaíso.

## Descripción

Implementación de un sistema RIS/PACS para la gestión,
almacenamiento, consulta, recuperación y visualización
de imágenes médicas orientada a investigación.

## Tecnologías

- Orthanc 25.12.3
- GNU Health 5.0.6
- PostgreSQL 16
- Tryton 7.0.58
- OHIF
- Stone Web Viewer
- DICOMweb
- Nginx
- Docker Compose
- Python
- 3D Slicer

## Perfiles de acceso

- admin
- profesor
- investigador

Las contraseñas se generan durante la configuración local.
No se incluyen credenciales reales ni datos médicos.

## Configuración inicial

Ejecutar configurar.py con Python 3 para generar
las configuraciones locales y los certificados HTTPS.

## Estado de validación

- Construcción de GNU Health con caché: exitosa.
- Inicialización independiente de PostgreSQL: exitosa.
- Activación de los 10 módulos de GNU Health: exitosa.
- Validación sintáctica de Docker Compose: exitosa.
- Despliegue integral desde una instalación nueva: pendiente.

La guía de implementación detallará los procedimientos
de instalación, configuración, utilización y validación.

Sistema orientado a investigación, no validado para uso clínico.
