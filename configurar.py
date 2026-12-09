#!/usr/bin/env python3
"""Preparacion local de una instalacion nueva del RIS/PACS (sin iniciar Docker)."""
import ipaddress
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
CONF = ROOT / 'nginx/conf.d'
PORTAL = ROOT / 'portal'
RUNTIME = ROOT / '.runtime'
ENV = ROOT / '.env'
IP_MARK = '@RIS_PACS_SERVER_IP@'
GW_MARK = '# @RIS_PACS_GATEWAY@'
NET_MARK = '# @RIS_PACS_ALLOWED_NETWORKS@'


def check_root():
    if ROOT.name == 'gnuhealth-orthanc-ohif' or ROOT == Path.home() / 'RIS_PACS/gnuhealth-orthanc-ohif':
        raise SystemExit('No ejecutar en el sistema original.')
    for p in ['compose.yaml', 'compose.override.yaml', 'portal/index.html',
              'gnuhealth/docker/config/trytond.conf.example']:
        if not (ROOT / p).is_file():
            raise SystemExit('Ejecutar desde la copia de entrega: falta ' + p)


def ipv4(value):
    address = ipaddress.IPv4Address(value)
    if address.is_loopback or address.is_unspecified or address.is_multicast or address.is_link_local or address == ipaddress.IPv4Address('255.255.255.255'):
        raise ValueError('Usar la IP unicast de la interfaz LAN del servidor, distinta de 127.0.0.1.')
    return address


def render_nginx(text, ip, gateway, allowed):
    def render_line(m):
        indent, marker = m.groups()
        values = [gateway] if marker == GW_MARK else allowed
        return '\n'.join(indent + 'allow ' + str(v) + ';' for v in values) or indent + '# Sin redes adicionales'
    text = text.replace(IP_MARK, str(ip))
    text = re.sub(r'^([ \t]*)(# @RIS_PACS_(?:GATEWAY|ALLOWED_NETWORKS)@)[ \t]*$', render_line, text, flags=re.M)
    if '@RIS_PACS_' in text:
        raise ValueError('Plantilla Nginx sin resolver.')
    return text


def configure():
    if ENV.exists() or ENV.is_symlink() or RUNTIME.exists() or RUNTIME.is_symlink():
        raise SystemExit('Ya existe .env o .runtime. No se sobrescriben contrasenas ni configuraciones.')
    if not shutil.which('openssl'):
        raise SystemExit('Instalar OpenSSL antes de continuar.')
    if not all(GW_MARK in (CONF / n).read_text() for n in ('orthanc.conf', 'gnuhealth.conf', 'investigacion.conf')):
        raise SystemExit('Las plantillas de Nginx no estan preparadas.')
    print('Configuracion local. No se iniciara Docker.')
    try:
        ip = ipv4(input('IP LAN del servidor: ').strip())
        allowed = [ipaddress.IPv4Network(s.strip(), strict=True) for s in input('Redes IPv4 autorizadas (CIDR, separadas por comas; vacio = ninguna adicional): ').split(',') if s.strip()]
        if any(n.prefixlen == 0 for n in allowed):
            raise ValueError('No se permite autorizar todo Internet.')
        subnet = ipaddress.IPv4Network(input('Subred Docker exclusiva [172.30.90.0/24]: ').strip() or '172.30.90.0/24', strict=True)
        if subnet.prefixlen < 16 or subnet.prefixlen > 28 or not any(subnet.subnet_of(ipaddress.IPv4Network(n)) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
            raise ValueError('Elegir una subred privada Docker entre /16 y /28.')
        if ip in subnet or any(subnet.overlaps(n) for n in allowed):
            raise ValueError('La subred Docker se superpone con la red de acceso.')
        gateway = subnet.network_address + 1
    except (ValueError, EOFError) as exc:
        raise SystemExit('Configuracion no valida: ' + str(exc))
    passwords = {k: secrets.token_hex(24) for k in ('ORTHANC_ADMIN_PASSWORD','ORTHANC_PROFESOR_PASSWORD','ORTHANC_INVESTIGADOR_PASSWORD','POSTGRES_PASSWORD')}
    variables = dict(passwords, RIS_PACS_SERVER_IP=str(ip), RIS_PACS_DOCKER_SUBNET=str(subnet), RIS_PACS_DOCKER_GATEWAY=str(gateway), COMPOSE_PROJECT_NAME='ris-pacs-investigacion-entrega', EXTERNAL_MEDIA_DIR='./dispositivos-externos')
    config = (ROOT / 'gnuhealth/docker/config/trytond.conf.example').read_text()
    if config.count('__POSTGRES_PASSWORD__') != 1:
        raise SystemExit('Plantilla GNU Health inesperada.')
    # El archivo montado debe ser legible por el UID 10001 del contenedor.
    # Su carpeta padre .runtime es privada (0700) en el host.
    old_umask = os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix='.runtime-', dir=ROOT) as tmp:
            stage = Path(tmp) / 'runtime'
            stage.mkdir(mode=0o700)
            confdir = stage / 'nginx/conf.d'
            ssl = stage / 'nginx/ssl'
            ghdir = stage / 'gnuhealth'
            for p in (confdir, ssl, ghdir):
                p.mkdir(parents=True)
            for source in CONF.glob('*.conf'):
                p = confdir / source.name
                p.write_text(render_nginx(source.read_text(), ip, gateway, allowed))
                p.chmod(0o644)
            shutil.copytree(PORTAL, stage / 'portal')
            guide = stage / 'portal/guia-dicomweb.html'
            guide.write_text(guide.read_text().replace(IP_MARK, str(ip)))
            for p in (stage / 'portal').rglob('*'):
                if not p.is_symlink():
                    p.chmod(0o755 if p.is_dir() else 0o644)
            (stage / 'portal').chmod(0o755)
            confdir.chmod(0o755)
            ssl.chmod(0o755)
            cfg = ghdir / 'trytond.conf'
            cfg.write_text(config.replace('__POSTGRES_PASSWORD__', passwords['POSTGRES_PASSWORD']))
            cfg.chmod(0o644)
            subprocess.run(['openssl','req','-x509','-newkey','rsa:3072','-sha256','-nodes','-days','365','-keyout',str(ssl/'orthanc.key'),'-out',str(ssl/'orthanc.crt'),'-subj',f'/CN={ip}','-addext',f'subjectAltName=IP:{ip},IP:127.0.0.1'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            (ssl/'orthanc.key').chmod(0o600)
            (ssl/'orthanc.crt').chmod(0o644)
            envtmp = Path(tmp) / 'env'
            envtmp.write_text(''.join(f'{k}={v}\n' for k,v in variables.items()))
            envtmp.chmod(0o600)
            stage.rename(RUNTIME)
            envtmp.rename(ENV)
        attach = ROOT / 'gnuhealth/docker/attach'
        attach.mkdir(exist_ok=True, mode=0o750)
        media = ROOT / 'dispositivos-externos'
        media.mkdir(exist_ok=True, mode=0o755)
        media.chmod(0o755)
    finally:
        os.umask(old_umask)
    print('OK: .env privado y configuraciones en .runtime/')
    print('OK: certificado HTTPS y guia web generados.')
    print('OK: contrasenas nuevas para admin, profesor, investigador y PostgreSQL (no se muestran).')
    print('Pendiente: comprobar que la subred Docker no colisione con otras redes, permisos de attach (UID 10001), inicializar GNU Health y probar en un entorno separado.')
    print('No se ha iniciado Docker.')



if __name__ == '__main__':
    check_root()
    configure()
