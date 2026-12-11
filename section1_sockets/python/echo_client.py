# echo_client.py - client TCP, equivalent de client.c
# usage : python echo_client.py 127.0.0.1 5000
import socket, sys

ip, port = sys.argv[1], int(sys.argv[2])
try:
    s = socket.create_connection((ip, port))      # socket() + connect()
except ConnectionRefusedError as e:
    sys.exit(f"Connexion refusee : {e}")
print(f"Connexion a {ip}:{port}, mon port ephemere : {s.getsockname()[1]}")

with s:
    while True:
        msg = input("Message a envoyer : ")       # lit toute la ligne, espaces compris
        s.sendall(msg.encode("utf-8"))
        rep = s.recv(255)
        if not rep:
            print("Le serveur a ferme la connexion")
            break
        print(f"<serveur {ip}> : {rep.decode('utf-8', errors='replace')}")
        if msg == "quit":
            break