# client_move.py - commande articulaire du robot via S3: (port 59002)
# commandes : pos | posc | movj a1..a6 | jrel axe delta | movl x y z w p r | speed pct | bye | stop
import itertools, socket, sys, time

IP = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 59002
numeros = itertools.count(1)

with socket.create_connection((IP, PORT), timeout=5) as s:
    s.settimeout(60)                      # un mouvement peut durer plusieurs secondes
    f = s.makefile("rb")
    print(f"Connecte a {IP}:{PORT}. Commandes : pos | posc | movj a1..a6 | jrel axe delta | movl x y z w p r | speed pct | bye | stop")
    while True:
        texte = input("> ").strip()
        if not texte:
            continue
        n = next(numeros)
        t0 = time.perf_counter()
        s.sendall(f"{n} {texte.upper()}\n".encode("ascii", errors="replace"))
        rep = f.readline().decode("ascii", errors="replace").strip()
        dt = (time.perf_counter() - t0) * 1000
        if not rep:
            print("[!] le robot a ferme la connexion")
            break
        if rep.split()[0] != str(n):
            print(f"[!] reponse au message {rep.split()[0]}, attendue au {n}")
        print(f"< {rep}   ({dt:.0f} ms)")
        if texte.lower() in ("bye", "stop"):
            break
    s.shutdown(socket.SHUT_WR)