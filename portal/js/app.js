const host = window.location.hostname;

const services = {
    orthanc: `https://${host}/ui/app/`,
    gnuhealth: `https://${host}:8443/`,
    dicomweb: `https://${host}/dicom-web/studies`,
    investigacion: `https://${host}/ui/investigacion/`
};

document.querySelectorAll("[data-service]").forEach(element => {
    const service = element.dataset.service;

    if (services[service]) {
        element.href = services[service];
        element.target = "_blank";
        element.rel = "noopener noreferrer";
    }
});
