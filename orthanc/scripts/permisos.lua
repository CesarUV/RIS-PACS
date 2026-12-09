function IncomingHttpRequestFilter(method, uri, ip, username, httpHeaders)

    if username == "admin" then
        return true
    end

    if username ~= "profesor" and username ~= "investigador" then
        return false
    end


    if method == "GET" then
        if uri == "/peers" or
           uri == "/modalities" or
           uri == "/dicom-web/servers" or
           string.sub(uri, 1, 17) == "/stone-webviewer/" or
           string.sub(uri, 1, 6) == "/ohif/" or
           string.sub(uri, 1, 11) == "/dicom-web/" then
            return true
        end
    end

    local recurso =
        uri == "/patients" or
        uri == "/studies" or
        uri == "/series" or
        uri == "/instances" or
        uri:match("^/patients/") or
        uri:match("^/studies/") or
        uri:match("^/series/") or
        uri:match("^/instances/")

    if method == "GET" then
        if recurso or
           uri == "/" or
           uri == "/system" or
           uri == "/statistics" or
           uri == "/plugins" or
           uri:match("^/plugins/") or
           uri:match("^/ui/") or
           uri:match("^/app/") or
           uri:match("^/ohif/") or
           uri:match("^/stone-webviewer/") or
           uri:match("^/dicom-web/") or
           uri == "/tools/labels" then
            return true
        end
    end

    if method == "POST" then
        if uri == "/instances" or
           uri == "/tools/find" or
           uri == "/tools/count-resources" or
           uri == "/tools/lookup" or
           uri == "/dicom-web/studies" or
           uri:match("^/dicom-web/studies/[%d.]+$") then
            return true
        end
    end

    if username == "profesor" then
        if method == "DELETE" then
            if uri:match("^/patients/[%x%-]+$") or
               uri:match("^/studies/[%x%-]+$") or
               uri:match("^/series/[%x%-]+$") or
               uri:match("^/instances/[%x%-]+$") then
                return true
            end
        end

        if method == "PUT" or method == "DELETE" then
            if recurso and uri:match("/labels/[^/]+$") then
                return true
            end
        end
    end

    print("ACCESO BLOQUEADO: " .. tostring(username) .. " | " .. tostring(method) .. " | " .. tostring(uri))
    return false
end
