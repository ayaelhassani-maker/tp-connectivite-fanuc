# client_robot.py - client du serveur d'echo KAREL (S3:, port 59002)
# usage : python client_robot.py [ip] [port]
import socket, sys, time

IP = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 59002

with socket.create_connection((IP, PORT), timeout=5) as s:
    print(f"Connecte a {IP}:{PORT}. Message puis Entree (stop = arreter le serveur, ligne vide = quitter).")
    f = s.makefile("rb")
    while True:
        texte = input("> ")
        if not texte:
            break
        t0 = time.perf_counter()
        s.sendall(texte.encode("ascii", errors="replace") + b"\n")
        rep = f.readline()
        dt = (time.perf_counter() - t0) * 1000
        if not rep:
            print("[!] le robot a ferme la connexion")
            break
        print(f"< {rep.decode('ascii', errors='replace').rstrip()}   ({dt:.1f} ms)")
        if texte == "stop":
            break
    s.shutdown(socket.SHUT_WR)