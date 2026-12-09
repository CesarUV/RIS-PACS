from copy import deepcopy
from io import BytesIO
from datetime import datetime
from uuid import uuid4

import numpy as np
import requests

from pydicom.dataset import Dataset
from pydicom.sequence import Sequence
from pydicom.uid import (
    generate_uid,
    ExplicitVRLittleEndian
)


def guardar_derivado(
    servidor,
    usuario,
    password,
    original,
    pixeles,
    intensidad
):

    if original.Modality != "MR":
        raise ValueError(
            "Esta prueba de almacenamiento está limitada "
            "a imágenes de resonancia magnética."
        )

    derivado = deepcopy(original)

    uid_original = str(original.SOPInstanceUID)
    clase_original = str(original.SOPClassUID)

    # Descomprimir la copia, no el original.
    if derivado.file_meta.TransferSyntaxUID.is_compressed:
        derivado.decompress(generate_instance_uid=False)

    # Incorporar los píxeles procesados.
    derivado.set_pixel_data(
        np.ascontiguousarray(pixeles),
        photometric_interpretation=(
            original.PhotometricInterpretation
        ),
        bits_stored=int(original.BitsStored),
        generate_instance_uid=False
    )

    # Identificadores nuevos.
    derivado.SeriesInstanceUID = generate_uid()
    derivado.SOPInstanceUID = generate_uid()

    derivado.file_meta.MediaStorageSOPInstanceUID = (
        derivado.SOPInstanceUID
    )

    derivado.file_meta.MediaStorageSOPClassUID = (
        derivado.SOPClassUID
    )

    derivado.file_meta.TransferSyntaxUID = (
        ExplicitVRLittleEndian
    )

    # Identificar el resultado como derivado.
    derivado.ImageType = [
        "DERIVED",
        "SECONDARY"
    ]

    derivado.SeriesDescription = (
        f"INVESTIGACION - Intensidad {intensidad}%"
    )

    derivado.SeriesNumber = 900
    derivado.InstanceNumber = 1

    derivado.DerivationDescription = (
        f"Procesamiento experimental de intensidad "
        f"al {intensidad} por ciento. "
        "Sin uso diagnostico."
    )

    # Referencia a la imagen original.
    referencia = Dataset()

    referencia.ReferencedSOPClassUID = clase_original
    referencia.ReferencedSOPInstanceUID = uid_original

    derivado.SourceImageSequence = Sequence([
        referencia
    ])

    ahora = datetime.now()

    derivado.ContentDate = ahora.strftime("%Y%m%d")
    derivado.ContentTime = ahora.strftime("%H%M%S")
    derivado.InstanceCreationDate = derivado.ContentDate
    derivado.InstanceCreationTime = derivado.ContentTime

    # Eliminar estadísticas anteriores si existen.
    for atributo in [
        "SmallestImagePixelValue",
        "LargestImagePixelValue",
        "PixelPaddingValue",
        "PixelPaddingRangeLimit"
    ]:
        if atributo in derivado:
            del derivado[atributo]

    # Generar el DICOM en memoria.
    buffer = BytesIO()

    derivado.save_as(
        buffer,
        enforce_file_format=True
    )

    contenido = buffer.getvalue()

    # Preparar la solicitud STOW-RS.
    boundary = uuid4().hex

    cuerpo = (
        f"--{boundary}\r\n"
        "Content-Type: application/dicom\r\n\r\n"
    ).encode()

    cuerpo += contenido

    cuerpo += (
        f"\r\n--{boundary}--\r\n"
    ).encode()

    servidor = servidor.rstrip("/")

    respuesta = requests.post(
        servidor + "/studies",
        auth=(usuario, password),
        headers={
            "Content-Type": (
                'multipart/related; '
                'type="application/dicom"; '
                f'boundary={boundary}'
            ),
            "Accept": "application/dicom+json"
        },
        data=cuerpo,
        verify=False,
        timeout=60
    )

    respuesta.raise_for_status()

    # Verificar el almacenamiento mediante QIDO-RS.
    ruta = (
        f"/studies/{derivado.StudyInstanceUID}"
        f"/series/{derivado.SeriesInstanceUID}"
        "/instances"
    )

    verificacion = requests.get(
        servidor + ruta,
        auth=(usuario, password),
        headers={
            "Accept": "application/dicom+json"
        },
        verify=False,
        timeout=30
    )

    verificacion.raise_for_status()

    encontrado = any(
        str(derivado.SOPInstanceUID) in
        instancia.get("00080018", {}).get("Value", [])
        for instancia in verificacion.json()
    )

    if not encontrado:
        raise RuntimeError(
            "El servidor respondió al envío, pero no "
            "se pudo confirmar la nueva instancia."
        )

    return {
        "http": respuesta.status_code,
        "estudio": str(derivado.StudyInstanceUID),
        "serie": str(derivado.SeriesInstanceUID),
        "instancia": str(derivado.SOPInstanceUID),
        "original": uid_original
    }
