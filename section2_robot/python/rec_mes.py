# rec_mes.py - enregistre le flux de mesures du robot (balise S4:, port 59003)
# usage : python rec_mes.py [ip] [port]      Ctrl+C pour arreter
# ligne recue : MES n t_ms j1 j2 j3 j4 j5 j6 x y z w p r
import csv, socket, statistics, sys, time

IP = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 59003
FICHIER = time.strftime("mesures_%Y%m%d_%H%M%S.csv")

per_pc, per_robot = [], []          # periodes mesurees (ms)
prec = None                         # (t_pc, n, t_robot, j1) du message precedent
perdus = 0

with socket.create_connection((IP, PORT), timeout=5) as s, open(FICHIER, "w", newline="") as fc:
    s.settimeout(5)                 # plus de 5 s sans mesure : on considere le robot muet
    f = s.makefile("rb")
    w = csv.writer(fc, delimiter=";")
    w.writerow(["t_pc_s", "n", "t_robot_ms", "j1", "j2", "j3", "j4", "j5", "j6",
                "x", "y", "z", "w", "p", "r", "v_j1_deg_s"])
    print(f"Connecte a {IP}:{PORT}. Enregistrement dans {FICHIER}. Ctrl+C pour arreter.")
    t0 = time.perf_counter()
    try:
        while True:
            ligne = f.readline()
            if not ligne:
                print("[!] le robot a ferme la connexion")
                break
            t = time.perf_counter() - t0
            champs = ligne.decode("ascii", errors="replace").split()
            if len(champs) != 15 or champs[0] != "MES":
                print("[?] ligne ignoree :", ligne)
                continue
            n, t_rob = int(champs[1]), int(champs[2])
            val = [float(x) for x in champs[3:]]
            v1 = ""
            if prec:
                per_pc.append((t - prec[0]) * 1000)
                dt_rob = t_rob - prec[2]
                per_robot.append(dt_rob)
                if dt_rob > 0:
                    v1 = round((val[0] - prec[3]) / (dt_rob / 1000), 2)   # vitesse J1 estimee
                if n != prec[1] + 1:
                    perdus += n - prec[1] - 1
                    print(f"[!] numeros {prec[1]} -> {n} : message(s) manquant(s)")
            w.writerow([round(t, 4), n, t_rob, *val, v1])
            prec = (t, n, t_rob, val[0])
            if n % 10 == 0:
                print(f"n={n:5d}  J1={val[0]:8.2f} deg  z={val[8]:8.2f} mm  vJ1={v1} deg/s")
    except KeyboardInterrupt:
        print("\nArret demande.")
    except TimeoutError:
        print("\n[!] plus aucune mesure depuis 5 s")

if per_pc:
    print(f"{len(per_pc) + 1} messages recus, {perdus} manquant(s), fichier {FICHIER}")
    for nom, p in (("cote PC   ", per_pc), ("cote robot", per_robot)):
        print(f"Periode {nom} : moyenne {statistics.mean(p):6.1f} ms  min {min(p):6.1f}  "
              f"max {max(p):6.1f}  ecart-type {statistics.pstdev(p):5.1f}")
