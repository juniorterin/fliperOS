# A porta do tunel da party aberta no roteador de casa (fetunnel): com ela
# mapeada, o outro gabinete chega direto, mesmo quando o NAT de um dos dois
# troca a porta a cada destino (o "simetrico", em que o STUN nao basta). Sem
# relay desde 2026-12-09: este e o jeito de mais casas jogarem direto.
#
# Dois protocolos, so com a biblioteca padrao:
# - NAT-PMP (RFC 6886; a Apple, e muitos roteadores com o PCP o aceitam):
#   UDP 5351 no gateway, uma pergunta e uma resposta.
# - UPnP IGD (a maioria dos roteadores de casa, quando o UPnP esta ligado):
#   o SSDP acha o roteador, o XML dele diz onde pedir, e o SOAP AddPortMapping
#   abre a porta.
# Os dois ficam com prazo (LEASE): um gabinete que cai nao deixa a porta
# aberta para sempre; close() a fecha antes.

import ipaddress
import re
import socket
import struct
import urllib.parse
import urllib.request

NATPMP_PORT = 5351
SSDP = ("239.255.255.250", 1900)
LEASE = 3600                    # segundos; o tunel de uma party nao dura mais que isso sem renovar
TIMEOUT = 1.0
DESCRIPTION = "FliperOS Matchmaker"
IGD_SERVICES = ("urn:schemas-upnp-org:service:WANIPConnection:2", "urn:schemas-upnp-org:service:WANIPConnection:1",
                "urn:schemas-upnp-org:service:WANPPPConnection:1")


def default_gateway(route="/proc/net/route"):
    """O IPv4 do gateway da rota padrao, ou None."""
    try:
        with open(route) as f:
            next(f)
            for line in f:
                fields = line.split()
                if len(fields) >= 3 and fields[1] == "00000000" and int(fields[3], 16) & 2:
                    return socket.inet_ntoa(struct.pack("<L", int(fields[2], 16)))
    except (OSError, ValueError, StopIteration):
        pass
    return None


def local_ip_to(host):
    """O IPv4 deste gabinete na rede do roteador (o que sai para ele)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((host, 9))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def public_ipv4(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.version == 4 and a.is_global


# ── NAT-PMP ──
def natpmp_ask(gateway, request, size, timeout=TIMEOUT, tries=2, sock=None):
    s = sock or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(timeout)
        for _ in range(tries):
            s.sendto(request, (gateway, NATPMP_PORT))
            try:
                data, src = s.recvfrom(64)
            except socket.timeout:
                continue
            if src[0] == gateway and len(data) >= size:
                return data
        return None
    finally:
        if sock is None:
            s.close()


def natpmp_map(gateway, port, lease=LEASE, ask=natpmp_ask):
    """(ip publico, porta publica) da porta UDP mapeada, ou None."""
    data = ask(gateway, struct.pack("!BBH", 0, 0, 0), 12)
    if data is None or len(data) < 12:
        return None
    version, op, result = struct.unpack("!BBH", data[:4])
    if version != 0 or op != 128 or result != 0:
        return None
    ip = socket.inet_ntoa(data[8:12])
    if not public_ipv4(ip):
        return None                 # o roteador atras de outro NAT (o da operadora): a porta nao chega
    data = ask(gateway, struct.pack("!BBHHHI", 0, 1, 0, port, port, lease), 16)
    if data is None or len(data) < 16:
        return None
    version, op, result, _epoch, inner, outer, _life = struct.unpack("!BBHIHHI", data[:16])
    if version != 0 or op != 129 or result != 0 or inner != port or not outer:
        return None
    return ip, outer


def natpmp_unmap(gateway, port, ask=natpmp_ask):
    ask(gateway, struct.pack("!BBHHHI", 0, 1, 0, port, 0, 0), 16, tries=1)


# ── UPnP IGD ──
def ssdp_find(timeout=TIMEOUT, sock=None):
    """O LOCATION (o XML) do roteador que responde ao SSDP, ou None."""
    s = sock or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    msg = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\n"
           "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n").encode()
    try:
        s.settimeout(timeout)
        s.sendto(msg, SSDP)
        while True:
            try:
                data, _ = s.recvfrom(2048)
            except socket.timeout:
                return None
            m = re.search(rb"(?im)^location:\s*(\S+)", data)
            if m:
                return m.group(1).decode("ascii", "replace")
    except OSError:
        return None
    finally:
        if sock is None:
            s.close()


def igd_control(location, fetch=None):
    """(url de controle, servico) do WANIPConnection/WANPPPConnection, ou None."""
    fetch = fetch or (lambda url: urllib.request.urlopen(url, timeout=2).read(65536))
    try:
        xml = fetch(location).decode("utf-8", "replace")
    except (OSError, ValueError):
        return None
    for service in IGD_SERVICES:
        i = xml.find("<serviceType>%s</serviceType>" % service)
        if i < 0:
            continue
        end = xml.find("</service>", i)
        m = re.search(r"<controlURL>\s*([^<]+?)\s*</controlURL>", xml[i:end if end > 0 else None])
        if m:
            return urllib.parse.urljoin(location, m.group(1)), service
    return None


def soap(url, service, action, args, post=None):
    """O corpo da resposta do SOAP (texto), ou None num erro."""
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:%s xmlns:u="%s">%s</u:%s>'
            '</s:Body></s:Envelope>') % (action, service, "".join("<%s>%s</%s>" % (k, v, k) for k, v in args),
                                         action)
    headers = {"Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": '"%s#%s"' % (service, action)}
    if post is not None:
        return post(url, body, headers)
    req = urllib.request.Request(url, body.encode(), headers)
    try:
        return urllib.request.urlopen(req, timeout=2).read(65536).decode("utf-8", "replace")
    except (OSError, ValueError):
        return None


def igd_map(port, lan_ip, find=ssdp_find, fetch=None, post=None, lease=LEASE):
    """(ip publico, porta, (url, servico)) da porta mapeada no roteador, ou None."""
    location = find()
    found = igd_control(location, fetch) if location else None
    if found is None:
        return None
    url, service = found
    out = soap(url, service, "GetExternalIPAddress", (), post)
    m = re.search(r"<NewExternalIPAddress>\s*([^<\s]+)\s*<", out or "")
    if not m or not public_ipv4(m.group(1)):
        return None
    args = (("NewRemoteHost", ""), ("NewExternalPort", port), ("NewProtocol", "UDP"), ("NewInternalPort", port),
            ("NewInternalClient", lan_ip), ("NewEnabled", 1), ("NewPortMappingDescription", DESCRIPTION),
            ("NewLeaseDuration", lease))
    reply = soap(url, service, "AddPortMapping", args, post)
    if reply is None or "Fault" in reply:
        return None
    return m.group(1), port, (url, service)


def igd_unmap(port, where, post=None):
    url, service = where
    soap(url, service, "DeletePortMapping", (("NewRemoteHost", ""), ("NewExternalPort", port),
                                             ("NewProtocol", "UDP")), post)


class PortMap:
    """open(port): a porta UDP aberta no roteador (NAT-PMP, senao UPnP);
    devolve [ip publico, porta] ou None. close() a fecha."""

    def __init__(self, gateway=default_gateway, natpmp=natpmp_map, igd=igd_map, local=local_ip_to,
                 natpmp_close=natpmp_unmap, igd_close=igd_unmap):
        self.gateway, self.natpmp, self.igd, self.local = gateway, natpmp, igd, local
        self.natpmp_close, self.igd_close = natpmp_close, igd_close
        self.undo = None

    def open(self, port):
        gw = self.gateway()
        if not gw:
            return None
        try:
            got = self.natpmp(gw, port)
        except OSError:
            got = None
        if got:
            self.undo = lambda: self.natpmp_close(gw, port)
            return [got[0], got[1]]
        lan = self.local(gw)
        if not lan:
            return None
        try:
            got = self.igd(port, lan)
        except OSError:
            got = None
        if got:
            where = got[2]
            self.undo = lambda: self.igd_close(port, where)
            return [got[0], got[1]]
        return None

    def close(self):
        undo, self.undo = self.undo, None
        if undo is not None:
            try:
                undo()
            except OSError:
                pass
