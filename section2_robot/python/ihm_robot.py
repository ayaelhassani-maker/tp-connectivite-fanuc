# ihm_robot.py - IHM de pilotage articulaire du robot FANUC (ER-4iA)
# Deux connexions TCP :
#   - commande : balise S3:, port 59002, serveur KAREL SRV_MOVE (requetes numerotees)
#   - mesures  : balise S4:, port 59003, tache KAREL SRV_MES (position toutes les 100 ms)
# Usage : python ihm_robot.py [ip]        (127.0.0.1 pour ROBOGUIDE)
# Bibliotheque standard uniquement (tkinter, socket, threading).
import queue, socket, sys, threading, time
import tkinter as tk
from tkinter import ttk

IP_DEFAUT = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT_CMD, PORT_MES = 59002, 59003

# Plages des curseurs (affichage seulement). Le robot verifie lui-meme les vraies
# butees ($PARAM_GROUP[1].$LOWERLIMS / $UPPERLIMS) et repond ERR 3 si on les depasse.
LIMITES = [(-170, 170), (-110, 110), (-180, 180), (-190, 190), (-120, 120), (-360, 360)]
DEPART = [0, 0, 0, 0, -90, 0]


class IHM:
    def __init__(self, racine):
        self.r = racine
        self.r.title("ER-4iA - Pilotage articulaire par socket TCP")
        self.evenements = queue.Queue()     # threads -> interface (tkinter n'est pas thread-safe)
        self.commandes = queue.Queue()      # interface -> thread de commande
        self.s_cmd = self.s_mes = None
        self.num = 0
        self.occupe = False
        self.construire()
        self.r.after(50, self.depiler)
        self.r.protocol("WM_DELETE_WINDOW", self.quitter)

    # ------------------------------------------------------------ interface
    def construire(self):
        police = ("Segoe UI", 11)
        self.r.option_add("*Font", police)
        haut = ttk.LabelFrame(self.r, text="Connexion", padding=8)
        haut.pack(fill="x", padx=10, pady=6)
        ttk.Label(haut, text="IP robot").pack(side="left")
        self.ip = tk.StringVar(value=IP_DEFAUT)
        ttk.Entry(haut, textvariable=self.ip, width=15).pack(side="left", padx=6)
        ttk.Label(haut, text=f"commande :{PORT_CMD}   mesures :{PORT_MES}").pack(side="left", padx=6)
        self.b_con = tk.Button(haut, text="Connecter", bg="#2e9e44", fg="white", width=12,
                               command=self.connecter)
        self.b_con.pack(side="left", padx=6)
        self.b_dec = tk.Button(haut, text="Deconnecter (BYE)", bg="#c62f3a", fg="white",
                               command=self.deconnecter, state="disabled")
        self.b_dec.pack(side="left")
        self.etat = ttk.Label(haut, text="Non connecte", foreground="gray")
        self.etat.pack(side="right")

        axes = ttk.LabelFrame(self.r, text="Axes (deg)", padding=8)
        axes.pack(fill="x", padx=10)
        self.pas = tk.DoubleVar(value=5.0)
        self.val, self.mes = [], []
        ttk.Label(axes, text="consigne a envoyer").grid(row=0, column=2)
        ttk.Label(axes, text="mesuree (S4)", foreground="#1f5fbf").grid(row=0, column=5)
        for i, (mn, mx) in enumerate(LIMITES):
            v = tk.DoubleVar(value=DEPART[i])
            self.val.append(v)
            ttk.Label(axes, text=f"J{i+1}", width=3).grid(row=i + 1, column=0)
            tk.Button(axes, text="-", width=3, bg="#f07a7a",
                      command=lambda k=i: self.decaler(k, -1)).grid(row=i + 1, column=1, padx=3)
            tk.Scale(axes, variable=v, from_=mn, to=mx, resolution=0.1, orient="horizontal",
                     length=420, showvalue=False).grid(row=i + 1, column=2)
            ttk.Entry(axes, textvariable=v, width=8, justify="right").grid(row=i + 1, column=3, padx=3)
            tk.Button(axes, text="+", width=3, bg="#4ccfb6",
                      command=lambda k=i: self.decaler(k, +1)).grid(row=i + 1, column=4, padx=3)
            m = ttk.Label(axes, text="---", width=10, anchor="e", foreground="#1f5fbf")
            m.grid(row=i + 1, column=5, padx=8)
            self.mes.append(m)
        ttk.Label(axes, text="pas des boutons +/- (deg)").grid(row=7, column=2, sticky="e", pady=4)
        ttk.Entry(axes, textvariable=self.pas, width=8, justify="right").grid(row=7, column=3)
        self.cart = ttk.Label(axes, text="x y z : ---", foreground="#1f5fbf")
        self.cart.grid(row=8, column=0, columnspan=6, sticky="w")

        act = ttk.Frame(self.r, padding=6)
        act.pack(fill="x", padx=10)
        ttk.Label(act, text="Vitesse %").pack(side="left")
        self.vit = tk.IntVar(value=20)
        tk.Scale(act, variable=self.vit, from_=1, to=100, orient="horizontal", length=140
                 ).pack(side="left")
        self.b_vit = tk.Button(act, text="Appliquer (SPEED)", command=self.vitesse)
        self.b_pos = tk.Button(act, text="Lire position (POS)", command=lambda: self.envoyer("POS"))
        self.b_dep = tk.Button(act, text="Position de depart", command=self.depart)
        self.b_go = tk.Button(act, text="ENVOYER (MOVJ)", bg="#1565c0", fg="white", width=16,
                              font=("Segoe UI", 12, "bold"), command=self.movj)
        self.boutons = [self.b_vit, self.b_pos, self.b_dep, self.b_go]
        for b in self.boutons:
            b.pack(side="left", padx=4)
            b.config(state="disabled")

        bas = ttk.LabelFrame(self.r, text="Journal  (-> envoye, <- recu, duree aller-retour)", padding=4)
        bas.pack(fill="both", expand=True, padx=10, pady=6)
        self.log = tk.Text(bas, height=12, font=("Consolas", 10))
        self.log.pack(fill="both", expand=True)
        self.log.tag_config("err", foreground="#c62f3a")
        self.log.tag_config("ok", foreground="#2e7d32")
        self.log.tag_config("info", foreground="gray")

    def ecrire(self, texte, style=None):
        self.log.insert("end", texte + "\n", style)
        self.log.see("end")

    def decaler(self, k, sens):
        mn, mx = LIMITES[k]
        try:
            nv = self.val[k].get() + sens * self.pas.get()
        except tk.TclError:
            return
        self.val[k].set(round(max(mn, min(mx, nv)), 1))

    def depart(self):
        for v, d in zip(self.val, DEPART):
            v.set(d)

    def activer(self, oui):
        for b in self.boutons:
            b.config(state="normal" if oui else "disabled")

    # ------------------------------------------------------------ actions
    def connecter(self):
        ip = self.ip.get().strip()
        try:
            self.s_cmd = socket.create_connection((ip, PORT_CMD), timeout=5)
        except OSError as e:
            self.ecrire(f"[!] connexion {ip}:{PORT_CMD} impossible : {e}", "err")
            return
        self.s_cmd.settimeout(60)            # un mouvement peut durer plusieurs secondes
        self.ecrire(f"Connecte a {ip}:{PORT_CMD} (commande)", "info")
        threading.Thread(target=self.boucle_cmd, args=(self.s_cmd,), daemon=True).start()
        threading.Thread(target=self.boucle_mes, args=(ip,), daemon=True).start()
        self.b_con.config(state="disabled")
        self.b_dec.config(state="normal")
        self.etat.config(text=f"Connecte a {ip}", foreground="#2e7d32")
        self.activer(True)
        self.envoyer("POS")                 # les curseurs partent de la position reelle

    def envoyer(self, texte):
        if self.s_cmd is None or self.occupe:
            return
        self.occupe = True
        self.activer(False)
        self.commandes.put(texte)

    def movj(self):
        try:
            a = [self.val[i].get() for i in range(6)]
        except tk.TclError:
            self.ecrire("[!] valeur non numerique dans une case", "err")
            return
        self.envoyer("MOVJ " + " ".join(f"{x:.1f}" for x in a))   # 6 consignes, 1 seul message

    def vitesse(self):
        self.envoyer(f"SPEED {self.vit.get()}")

    def deconnecter(self):
        if self.s_cmd is not None:
            self.commandes.put("BYE")
        self.b_dec.config(state="disabled")

    def quitter(self):
        self.deconnecter()
        self.r.after(300, self.r.destroy)

    # ------------------------------------------------------------ threads reseau
    def boucle_cmd(self, s):
        f = s.makefile("rb")
        while True:
            texte = self.commandes.get()
            self.num += 1
            n = self.num
            self.evenements.put(("env", n, texte))
            t0 = time.perf_counter()
            try:
                s.sendall(f"{n} {texte}\n".encode("ascii"))
                rep = f.readline().decode("ascii", errors="replace").strip()
            except OSError as e:
                rep = ""
                self.evenements.put(("info", f"[!] pas de reponse : {e}"))
            dt = (time.perf_counter() - t0) * 1000
            self.evenements.put(("rep", n, texte, rep, dt))
            if not rep or texte == "BYE":
                break
        try:
            s.shutdown(socket.SHUT_WR)
            s.close()
        except OSError:
            pass
        self.evenements.put(("fin",))

    def boucle_mes(self, ip):
        try:
            s = socket.create_connection((ip, PORT_MES), timeout=5)
        except OSError as e:
            self.evenements.put(("info", f"[!] mesures {ip}:{PORT_MES} indisponibles : {e}"))
            return
        self.s_mes = s
        self.evenements.put(("info", f"Connecte a {ip}:{PORT_MES} (mesures toutes les 100 ms)"))
        s.settimeout(5)
        f = s.makefile("rb")
        try:
            while True:
                ligne = f.readline()
                if not ligne:
                    break
                c = ligne.decode("ascii", errors="replace").split()
                if len(c) == 15 and c[0] == "MES":
                    self.evenements.put(("mes", [float(x) for x in c[3:]]))
        except (OSError, ValueError):
            pass
        s.close()
        self.s_mes = None

    # ------------------------------------------------------------ retour dans l'interface
    def depiler(self):
        try:
            while True:
                ev = self.evenements.get_nowait()
                if ev[0] == "rep":
                    self.reponse(*ev[1:])
                elif ev[0] == "env":
                    self.ecrire(f"-> {ev[1]} {ev[2]}      (en attente de la reponse du robot...)")
                elif ev[0] == "mes":
                    v = ev[1]
                    for i in range(6):
                        self.mes[i].config(text=f"{v[i]:8.2f}")
                    self.cart.config(text=f"x {v[6]:.1f}   y {v[7]:.1f}   z {v[8]:.1f} mm")
                elif ev[0] == "info":
                    self.ecrire(ev[1], "info")
                elif ev[0] == "fin":
                    self.fin_connexion()
        except queue.Empty:
            pass
        self.r.after(50, self.depiler)

    def reponse(self, n, texte, rep, dt):
        if not rep:
            self.ecrire("<- (connexion fermee par le robot)", "err")
            return
        c = rep.split()
        style = "ok" if len(c) > 1 and c[1] == "OK" else "err"
        if c[0] != str(n):
            self.ecrire(f"[!] reponse au message {c[0]}, attendue au {n}", "err")
        self.ecrire(f"<- {rep}   ({dt:.0f} ms)", style)
        if texte == "POS" and style == "ok" and len(c) == 8:
            for i in range(6):
                self.val[i].set(round(float(c[2 + i]), 1))
        self.occupe = False
        self.activer(True)

    def fin_connexion(self):
        if self.s_mes is not None:
            try:
                self.s_mes.close()
            except OSError:
                pass
        self.s_cmd = None
        self.occupe = False
        self.activer(False)
        self.b_con.config(state="normal")
        self.b_dec.config(state="disabled")
        self.etat.config(text="Deconnecte", foreground="gray")
        self.ecrire("Deconnecte.", "info")


if __name__ == "__main__":
    racine = tk.Tk()
    IHM(racine)
    racine.mainloop()
