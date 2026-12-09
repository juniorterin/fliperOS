#!/usr/bin/env python3
"""savestate-list.py < "mame -listxml" > savestate-supported.txt

Os jogos (sets) cujo driver diz savestate="supported" no -listxml, um por
linha, em ordem. O Matchmaker so lista e so abre party destes: o rollback do
patch 0002 salva e volta o estado a cada quadro, e um driver sem save state
cairia no lockstep (que online trava). Gerado no build do pacote com o
proprio binario (fliperos-groovymame e fliperos-hbgroovymame), para a lista
ser sempre a da mesma versao.
"""
import sys
import xml.etree.ElementTree as ET


def supported(stream):
    names = []
    events = ET.iterparse(stream, events=("start", "end"))
    _, root = next(events)
    for event, el in events:
        if event != "end" or el.tag not in ("machine", "game"):
            continue
        driver = el.find("driver")
        if (driver is not None and driver.get("savestate") == "supported"
                and el.get("runnable") != "no" and el.get("isdevice") != "yes" and el.get("isbios") != "yes"):
            names.append(el.get("name", "").lower())
        root.clear()
    return sorted(n for n in names if n)


def main():
    names = supported(sys.stdin.buffer)
    if not names:
        sys.exit("savestate-list: no game with savestate=\"supported\" in the XML")
    sys.stdout.write("".join(n + "\n" for n in names))


if __name__ == "__main__":
    main()
