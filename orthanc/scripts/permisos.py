import orthanc

def filtro(uri, **request):
    orthanc.LogWarning(
        "Filtro PACS: metodo={} | campos={}".format(
            request.get("method"),
            list(request.keys())
        )
    )
    return True

orthanc.RegisterIncomingHttpRequestFilter(filtro)
orthanc.LogWarning("Filtro PACS cargado correctamente")
