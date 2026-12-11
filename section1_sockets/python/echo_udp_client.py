# echo_udp_client.py
import socket, sys
ip, port = sys.argv[1], int(sys.argv[2])
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(2.0)                      # ne jamais attendre indefiniment
    while True:
        msg = input("Message a envoyer : ")
        s.sendto(msg.encode("utf-8"), (ip, port))
        try:
            data, adr = s.recvfrom(255)
            print(f"<{adr[0]}:{adr[1]}> : {data.decode('utf-8', errors='replace')}")
        except socket.timeout:
            print("Pas de reponse en 2 s")
        except ConnectionResetError:
            print("ICMP Port Unreachable : aucun serveur sur ce port")
        if msg == "quit":
            break