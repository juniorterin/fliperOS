How to make the [Matchmaker](Matchmaker.md) connect two cabinets **directly** more often: IPv6 on the router, the party port, and a network cable. Nothing here is required: a match that finds no direct path still plays through the relay. Some routes are long, though (Brazil to Chile through the USA), and then a direct path, or a relay that is faster, makes the ping smaller.

Each player's card shows cable or Wi-Fi and the ping. In the game, the online bar shows the path: direct or through the relay.

## Is your internet behind CGNAT?

CGNAT (carrier-grade NAT) means your provider puts many customers behind one public IPv4 address. Your router gets an address of the provider's own network, and nobody outside can reach your cabinet over IPv4, even with a port opened on the router. When both players are behind CGNAT, a direct IPv4 path cannot be opened.

To check, open your router's page and look at the **WAN** (internet) IPv4 address:

| WAN address | What it means |
|---|---|
| `100.64.x.x` to `100.127.x.x` | CGNAT |
| `10.x.x.x`, `172.16.x.x` to `172.31.x.x`, `192.168.x.x` | CGNAT, or another router in front of yours |
| The same address a "what is my IP" site shows | A public address: opening the port works |

Many providers in Brazil and elsewhere (Claro/NET, Vivo, TIM, DIGI and others) use CGNAT on IPv4 and hand out **public IPv6** at the same time. IPv6 has no CGNAT: with it, the two cabinets can reach each other directly.

## Turn on IPv6

IPv6 must be on in the router, and the router must ask the provider for a **prefix** for your home network, not only an address for itself. When it works, the cabinet gets an address that starts with `2` (like `2804:...` or `2001:...`); an address that starts with `fd` or `fe80` is local only.

- **The provider's own router/modem:** look for **IPv6** in the WAN or internet settings and turn it on (mode "Dual stack", "IPv4 and IPv6" or "Native"). Turn on **DHCPv6** or **SLAAC/RA** for the LAN. Some providers turn IPv6 on only on request: ask their support for IPv6.
- **OpenWrt:** in **Network > Interfaces > wan6**, protocol **DHCPv6 client**, **Request IPv6-address** "try" and **Request IPv6-prefix of length** "Automatic". On **lan**, set **IPv6 assignment length** to 64 and, in **DHCP Server > IPv6 Settings**, put **RA-Service** and **DHCPv6-Service** on "server mode". Save and restart the wan6 interface.
- **Other routers (TP-Link, Mercusys, Intelbras, ASUS and others):** look for an **IPv6** page. Pick the connection type your provider uses (usually "Dynamic IP / DHCPv6" or "Auto"), turn on **Enable IPv6** and **Prefix delegation**, and on the LAN side "SLAAC" or "SLAAC + stateless DHCP".

With the modem in **bridge mode** and your own router behind it, set IPv6 on your router; with the modem as the router, set it on the modem.

## Open the party port

The Matchmaker always uses **UDP port 51888**. The cabinet asks the router to open it by itself (UPnP or NAT-PMP).

- Turn on **UPnP** (or NAT-PMP / PCP) on the router. On OpenWrt it is the **luci-app-upnp** package (**System > Software**).
- Or forward **UDP 51888** to the cabinet's IPv4 address by hand (give the cabinet a fixed address on the router's DHCP page first).
- With IPv6, a firewall that blocks incoming connections can also hold the direct path: allow **incoming UDP 51888** from the internet to the cabinet over IPv6. On OpenWrt: **Network > Firewall > Traffic Rules**, a rule from **wan** to **lan**, family **IPv6**, protocol **UDP**, destination port **51888**, action **accept**.

Behind CGNAT, opening the IPv4 port does nothing (the block is at the provider); IPv6 is the way.

## Use a network cable

Wi-Fi adds delay and hitches that rollback has to hide. A network cable from the cabinet to the router plays better, on the direct path and on the relay alike.

## Problems

- **NO WAY TO THE OTHER CABINET:** no direct path and no relay. Turn on IPv6 or UPnP and try again.
- **NEEDS THE ROM (NOT THROUGH THE RELAY):** a missing game is only copied over a direct path. Get the game on the cabinet, or make the path direct with IPv6.
- **The ping to a far player is high on the direct path:** the internet route of one provider may go a long way round. When the direct path is over 120 ms, the Matchmaker also measures the relay and keeps the faster one by itself.
- **The cabinet has no address starting with `2`:** the router is not getting a prefix from the provider. Check the steps above, restart the router, and ask the provider whether IPv6 is on for your line.

## How it works

Each match is a WireGuard tunnel between the cabinets. The Matchmaker tries the paths in this order: the same house (LAN), IPv6 when both have it, the port opened by UPnP/NAT-PMP, the public IPv4 address, and at last the relay (Cloudflare's). A slow direct path races the relay, and the faster one stays (`fliperos-setup/gui/fetunnel.py`). The cabinet's addresses come from `fliperos-setup/gui/fenat.py` (a global IPv6 address only, never `fd`/`fe80`), and the port is asked of the router by `fliperos-setup/gui/feportmap.py`.

See also: [Matchmaker](Matchmaker.md), [Party and net play](Net-play.md), [Latency](Latency.md).
