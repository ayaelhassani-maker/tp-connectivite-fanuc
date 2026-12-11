# chat_multi.py - serveur de chat multi-clients (selectors), meme protocole que chat.py
# lancement : python chat_multi.py 5000
import itertools, json, selectors, socket, sys

sel = selectors.DefaultSelector()
clients = {}     # socket -> {"nom": "ip:port", "tampon": b""}
routage = {}     # id donne par le serveur -> (socket de l'emetteur, id d'origine)
numeros = itertools.count(1)

def envoyer(sock, objet):
    ligne = json.dumps(objet, ensure_ascii=False) + "\n"
    try:
        sock.sendall(ligne.encode("utf-8"))
    except OSError:
        pass                      # client parti : nettoye a sa prochaine lecture

def accepter(ecoute):
    sock, (ip, port) = ecoute.accept()
    sock.setblocking(True)
    clients[sock] = {"nom": f"{ip}:{port}", "tampon": b""}
    sel.register(sock, selectors.EVENT_READ, lire)
    print(f"+ {ip}:{port} connecte ({len(clients)} client(s))")

def fermer(sock):
    nom = clients.pop(sock)["nom"]
    sel.unregister(sock)
    try:
        sock.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    sock.close()
    print(f"- {nom} deconnecte ({len(clients)} client(s))")

def lire(sock):
    try:
        bloc = sock.recv(4096)
    except OSError:
        bloc = b""
    if not bloc:
        fermer(sock)
        return
    c = clients[sock]
    c["tampon"] += bloc
    while b"\n" in c["tampon"]:
        ligne, c["tampon"] = c["tampon"].split(b"\n", 1)
        traiter(sock, json.loads(ligne.decode("utf-8")))

def traiter(sock, m):
    nom = clients[sock]["nom"]
    if m["type"] == "MSG":
        autres = [s for s in clients if s is not sock]
        print(f"MSG {m['id']} de {nom} -> {len(autres)} destinataire(s) : {m['texte']}")
        if not autres:
            envoyer(sock, {"type": "ACK", "id": m["id"], "texte": "aucun autre client connecte"})
        for dest in autres:
            n = next(numeros)
            routage[n] = (sock, m["id"])
            envoyer(dest, {"type": "MSG", "id": n, "texte": f"[{nom}] {m['texte']}"})
    elif m["type"] == "ACK":
        emetteur, id_origine = routage.pop(m["id"], (None, None))
        if emetteur in clients:
            envoyer(emetteur, {"type": "ACK", "id": id_origine, "texte": f"Reçu par {nom}"})
            print(f"ACK {m['id']} de {nom} -> renvoye a {clients[emetteur]['nom']} (id {id_origine})")

ecoute = socket.create_server(("", int(sys.argv[1])))
ecoute.setblocking(False)
sel.register(ecoute, selectors.EVENT_READ, accepter)
print("Serveur multi-clients en attente...")
try:
    while True:
        for cle, _ in sel.select(timeout=1):   # timeout : Ctrl+C reste possible
            cle.data(cle.fileobj)
except KeyboardInterrupt:
    pass
finally:
    for s in list(clients):
        fermer(s)
    ecoute.close()