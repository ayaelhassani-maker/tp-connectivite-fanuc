# chat.py - chat TCP avec acquittement applicatif (JSON Lines, UTF-8)
# serveur : python chat.py serveur 5000
# client  : python chat.py client 127.0.0.1 5000
import itertools, json, socket, sys, threading

class Liaison:
    """Une connexion TCP et le protocole MSG / ACK."""

    def __init__(self, sock):
        self.sock = sock
        self.ip, self.port = sock.getpeername()
        self.verrou = threading.Lock()          # deux fils ecrivent sur la socket
        self.numeros = itertools.count(1)
        self.ouverte = True

    def _envoyer(self, objet):
        ligne = json.dumps(objet, ensure_ascii=False) + "\n"
        with self.verrou:                       # une ligne part toujours entiere
            self.sock.sendall(ligne.encode("utf-8"))

    def envoyer_message(self, texte):
        self._envoyer({"type": "MSG", "id": next(self.numeros), "texte": texte})

    def boucle_reception(self):
        """Fil de reception : decoupe le flot en lignes, traite MSG et ACK."""
        tampon = b""
        while True:
            try:
                bloc = self.sock.recv(4096)
            except OSError as e:                # RST, cable arrache...
                if self.ouverte:
                    print(f"\n[!] Connexion rompue : {e}")
                break
            if not bloc:                        # FIN recu : fermeture propre
                if self.ouverte:
                    print(f"\n[!] {self.ip}:{self.port} a ferme la connexion (Entree pour quitter)")
                    try:
                        self.sock.shutdown(socket.SHUT_WR)   # on repond par notre FIN
                    except OSError:
                        pass
                break
            tampon += bloc
            while b"\n" in tampon:              # 0, 1 ou plusieurs messages complets
                ligne, tampon = tampon.split(b"\n", 1)
                self._traiter(json.loads(ligne.decode("utf-8")))
        self.ouverte = False

    def _traiter(self, m):
        if m["type"] == "MSG":
            print(f"\n<{self.ip}:{self.port}> {m['texte']}")
            self._envoyer({"type": "ACK", "id": m["id"],
                           "texte": f"Réception de l'adresse IP: {self.ip}, Port: {self.port}"})
        elif m["type"] == "ACK":               # un ACK n'est jamais acquitte
            print(f"\n[ack du message {m['id']}] {m['texte']}")

def dialoguer(sock):
    liaison = Liaison(sock)
    print(f"Connecte a {liaison.ip}:{liaison.port}. Tapez vos messages, /quit pour finir.")
    fil = threading.Thread(target=liaison.boucle_reception)   # pas daemon : on l'attend
    fil.start()
    try:
        while liaison.ouverte:
            texte = input()
            if texte == "/quit" or not liaison.ouverte:
                break
            liaison.envoyer_message(texte)
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        liaison.ouverte = False  

        try:
            sock.shutdown(socket.SHUT_WR)       # FIN : "je n'enverrai plus rien"
        except OSError:
            pass                                # deja fermee de l'autre cote
        fil.join(timeout=3)                     # attendre le FIN de l'autre cote
        sock.close()                            # liberer la socket en dernier

if __name__ == "__main__":
    if sys.argv[1] == "serveur":
        with socket.create_server(("", int(sys.argv[2]))) as ecoute:
            print("En attente d'un client...")
            sock, _ = ecoute.accept()
        dialoguer(sock)
    else:
        dialoguer(socket.create_connection((sys.argv[2], int(sys.argv[3]))))