const button = document.getElementById("test-connection");
const result = document.getElementById("connection-result");

if (button && result) {

    button.addEventListener("click", async () => {

        button.disabled = true;
        result.hidden = false;
        result.className = "";
        result.textContent =
            "Comprobando conexión con el servidor RIS/PACS…";

        const controller = new AbortController();
        const timeout = setTimeout(
            () => controller.abort(), 15000
        );

        try {

            const response = await fetch(
                "/dicom-web/studies?limit=5",
                {
                    method: "GET",
                    credentials: "same-origin",
                    cache: "no-store",
                    redirect: "error",
                    headers: {
                        "Accept": "application/dicom+json"
                    },
                    signal: controller.signal
                }
            );

            if (response.status === 401) {

                result.className = "warning";
                result.textContent =
                    "Autenticación requerida.\n" +
                    "Comprueba tus credenciales de acceso.";

            } else if (response.status === 403) {

                result.className = "warning";
                result.textContent =
                    "Acceso no autorizado.\n" +
                    "Comprueba tu red institucional y permisos.";

            } else if (
                response.status === 200 ||
                response.status === 204
            ) {

                const studies = response.status === 204
                    ? []
                    : await response.json();

                if (!Array.isArray(studies)) {
                    throw new Error("Respuesta DICOMweb no válida");
                }

                result.className = "success";

                result.textContent =
                    "✓ Conexión establecida correctamente\n\n" +
                    "Servidor RIS/PACS: conectado\n" +
                    "API DICOMweb: disponible\n" +
                    "Servicio QIDO-RS: operativo\n" +
                    "Código HTTP: " + response.status + "\n" +
                    "Estudios obtenidos en la prueba: " +
                    studies.length + " (máximo 5)\n\n" +
                    "Tu navegador puede consultar el repositorio.";

            } else {

                result.className = "error";
                result.textContent =
                    "La consulta no se completó correctamente.\n" +
                    "Código HTTP: " + response.status;

            }

        } catch (error) {

            result.className = "error";
            result.textContent =
                "No se pudo completar la comprobación.\n" +
                "Revisa la conexión de red, el certificado " +
                "HTTPS o la disponibilidad del servidor.";

        } finally {

            clearTimeout(timeout);
            button.disabled = false;

        }

    });

}
