# echo_serveur.py - serveur d'echo TCP, equivalent de serveur.c
# usage : python echo_serveur.py 5000
import socket, sys

port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as ecoute:
    ecoute.bind(("", port))               # "" = INADDR_ANY
    ecoute.listen(5)
    print(f"Attente connexion client sur le port {port}")
    cnx, (ip, port_cli) = ecoute.accept()
    with cnx:
        print(f"Client {ip}:{port_cli} connecte")
        while True:
            data = cnx.recv(255)
            if not data:                  # b"" : le client a ferme
                print("Fermeture par le client")
                break
            print(f"<{ip}:{port_cli}> recv = {len(data)} octet(s) : {data!r}")
            cnx.sendall(data)
            if data == b"quit":
                break