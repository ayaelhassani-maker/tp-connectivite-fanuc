# echo_udp_serveur.py
import socket, sys
port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.bind(("", port))
    print(f"Attente de datagrammes sur le port {port}")
    while True:
        data, adr = s.recvfrom(255)        # adr = (ip, port) de l'expediteur
        print(f"<{adr[0]}:{adr[1]}> : {data!r}")
        s.sendto(data, adr)                # on repond a celui qui a ecrit
        if data == b"quit":
            break