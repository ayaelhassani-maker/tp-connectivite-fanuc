# TP Connectivité industrielle : des sockets TCP au pilotage d'un robot FANUC

**Auteures :** Aya EL HASSANI, Doha EL OURAGLI  
**Module :** Connectivité industrielle, L. Nehaoua, Université d'Évry Paris-Saclay  
**Date :** décembre 2026

Ce dépôt réunit les programmes, les mesures, le flux Node-RED, les vidéos de démonstration et le guide technique du TP.

**Guide complet (166 pages) :** [`Guide_TP_Connectivite_FANUC.pdf`](Guide_TP_Connectivite_FANUC.pdf)
Membre du binôme | Partie technique | Partie rédaction |
| --- | --- | --- |
| Aya EL HASSANI | Programmes C et Python (partie II) et essais Wireshark ; ROBOGUIDE, configuration du contrôleur et programmes KAREL ; client Python et IHM Tkinter ; essais sur la station réelle ; captures et vidéos ; dépôt GitHub | Partie III : chapitres 9 à 14 et chapitre 16 (station réelle) |
| Doha EL OURAGLI | Supervision Node-RED (flux, tableau de bord, détection des coupures, CSV) ; exploitation des mesures et comparaison simulation / station réelle ; README du dépôt | Avant-propos, parties I et II (chapitres 1 à 8), chapitre 15 (Node-RED), fiche de compétences, annexes et glossaire ; mise en forme et relecture |




- **Section 1 :** communication par sockets (TCP et UDP, en C puis en Python), jusqu'à un chat avec acquittement applicatif.
- **Section 2 :** pilotage d'un robot **FANUC ER-4iA** (contrôleur R-30iB Mate Plus) par socket TCP. Le côté robot est écrit en KAREL, avec l'option *User Socket Messaging*. Les programmes ont été mis au point sous ROBOGUIDE V9.10.

---

## Vidéos de démonstration

Les vidéos sont dans la page **Releases** du dépôt.

| Vidéo | Release | Contenu |
|---|---|---|
| `demo_ihm_robot.mp4` | v1.0 | Simulation ROBOGUIDE : pilotage des 6 axes depuis l'IHM Tkinter, position mesurée en direct, vitesse, refus d'une consigne hors limites |
| `demo_nodered.mp4` | v1.1 | Simulation ROBOGUIDE : tableau de bord Node-RED (commandes, journal, jauges, courbe des axes, alertes) |
| `demo_robot_reel.mp4` | v1.1 | Robot ER-4iA réel de la station, piloté depuis le PC par le câble Ethernet |

---

## Architecture

```mermaid
flowchart LR
    subgraph PC
        IHM["ihm_robot.py (Tkinter)<br/>client_move.py<br/>Node-RED"]
        REC["rec_mes.py<br/>(CSV)"]
        SRVPC["echo_serveur.py<br/>port 5000"]
    end
    subgraph Robot["Contrôleur FANUC (ROBOGUIDE ou station réelle)"]
        MOVE["SRV_MOVE (KAREL)<br/>balise S3: port 59002"]
        MES["SRV_MES (KAREL)<br/>balise S4: port 59003"]
        CLI["CLI_ETAT (KAREL)<br/>balise C2:"]
        TP["MOVE_PR / MOVE_PL<br/>(programmes TP)"]
    end
    IHM -- "requêtes numérotées" --> MOVE
    MOVE -- "OK / ERR" --> IHM
    MOVE -- "PR[1], PR[2] + CALL_PROG" --> TP
    MES -- "MES ... toutes les 100 ms" --> IHM
    MES -- "MES ..." --> REC
    CLI -- "ETAT ..." --> SRVPC
```

- **Commande :** SRV_MOVE vérifie la consigne. Il la compare aux butées, qu'il lit dans `$PARAM_GROUP[1].$LOWERLIMS/$UPPERLIMS` avec une marge de 1°. Il l'écrit ensuite dans un registre de position, puis appelle un programme TP (`J PR[1] R[1]% FINE` ou `L PR[2] R[2]mm/sec FINE`) qui fait le mouvement.
- **Mesures :** SRV_MES est une tâche parallèle, lancée par `RUN_TASK` et déclarée `%NOLOCKGROUP`. Elle envoie la position toutes les 100 ms, y compris pendant les mouvements.
- **Robot client :** CLI_ETAT inverse les rôles. Le robot se connecte au serveur Python du PC.

## Protocole applicatif (port 59002)

Chaque message est une ligne ASCII terminée par `\n`. La requête est numérotée, et la réponse reprend ce numéro. Elle n'est envoyée **qu'après l'exécution** de la commande, en un seul segment TCP.

| Requête | Effet | Réponse |
|---|---|---|
| `<id> POS` | position articulaire | `<id> OK j1 j2 j3 j4 j5 j6` |
| `<id> POSC` | position cartésienne | `<id> OK x y z w p r` |
| `<id> MOVJ a1 a2 a3 a4 a5 a6` | mouvement articulaire absolu (6 axes, 1 message) | `<id> OK j1 … j6` |
| `<id> JREL axe delta` | mouvement relatif d'un axe | `<id> OK j1 … j6` |
| `<id> MOVL x y z w p r` | mouvement linéaire | `<id> OK x y z w p r` |
| `<id> SPEED pct` | vitesse (1 à 100 %) | `<id> OK SPEED pct` |
| `<id> BYE` | fin de connexion, le serveur attend un nouveau client | `<id> OK BYE` |
| `<id> STOP` | arrêt du serveur | `<id> OK STOP` |

Codes d'erreur (`<id> ERR code texte`) :

| Code | Signification |
|---|---|
| 1 | syntaxe incorrecte ou commande inconnue |
| 2 | axe invalide |
| 3 | hors limites |
| 4 | registre de position |
| 5 | point hors d'atteinte |
| 6 | vitesse invalide |

Messages de la tâche de mesure (port 59003) : `MES n t j1 … j6 x y z w p r`.
Messages du robot client : `ETAT n j1 … j6`.

## Contenu du dépôt

```
section1_sockets/
  c/          serveur et client TCP et UDP (WinSock, Code::Blocks)
  python/     écho TCP/UDP, chat avec acquittement (chat.py), chat multi-clients (chat_multi.py)
section2_robot/
  karel/      srv_echo.kl (étape 2), srv_move.kl (étape 3), srv_mes.kl (étape 4), cli_etat.kl (étape 4)
              anciennes_versions/  srv_move v1 et v2 (évolution du protocole)
  programmes_tp/  move_pr.ls, move_pl.ls (mouvements appelés par le KAREL)
  python/     client_robot.py (écho), client_move.py (commande en ligne),
              rec_mes.py (enregistrement des mesures), ihm_robot.py (IHM graphique)
  mesures/    fichiers CSV enregistrés sous ROBOGUIDE
flux_robot.json                    flux Node-RED exporté (tableau de bord Dashboard 2.0)
Guide_TP_Connectivite_FANUC.pdf    guide technique complet
```

## Mise en œuvre sous ROBOGUIDE

1. Cellule ER-4iA, contrôleur V9.10, options **KAREL (R632)** et **User Socket Msg (R648)**.
2. Sur le Teach Pendant, aller dans *MENU > Setup > Host Comm > Servers* :
   - **S3** : protocole SM, Startup State START, port 59002 ;
   - **S4** : protocole SM, Startup State START, port 59003.
3. Compiler et charger `srv_move.kl` et `srv_mes.kl`, ainsi que `move_pr.ls` et `move_pl.ls`.
4. Lancer **SRV_MOVE** (SELECT, puis SHIFT + FWD). Il démarre lui-même SRV_MES.
5. Sur le PC, lancer l'un de ces clients :
   ```
   python ihm_robot.py 127.0.0.1        # IHM graphique
   python client_move.py 127.0.0.1      # client en ligne de commande
   python rec_mes.py 127.0.0.1          # enregistrement des mesures en CSV
   ```

## Supervision avec Node-RED

1. Installer Node.js (LTS), puis `npm install -g --unsafe-perm node-red` et lancer `node-red`.
2. Dans l'éditeur (http://127.0.0.1:1880) : menu ☰ > *Gérer la palette* > *Installer* > `@flowfuse/node-red-dashboard`.
3. Menu ☰ > *Importer* > `flux_robot.json` > *Importer*, puis *Déployer*.
4. Tableau de bord : http://127.0.0.1:1880/dashboard/robot. Pour le robot réel, seule l'adresse IP change.

## Passage au robot réel

Les programmes compilés sous ROBOGUIDE ont été transférés sans modification sur le contrôleur R-30iB Mate Plus de la station, par FTP à travers le câble Ethernet du PC. Seule l'adresse IP change (`127.0.0.1` devient l'adresse du robot). Sur la station : ping de 2 ms en moyenne, requêtes sans mouvement en 12 à 24 ms, consigne hors limites refusée en 24 ms sans mouvement.

## Principaux résultats (simulation)

- Écho KAREL : aller-retour de **6 à 11 ms**.
- Consigne hors limites : refus en **5 à 11 ms**, sans aucun mouvement.
- Mouvements : réponse en **0,4 à 1,2 s**. Le `OK` arrive à la fin du mouvement, alors que l'ACK TCP arrive en moins d'une milliseconde.
- Mesures : **1767 messages, 0 perdu**. Période d'environ 100 ms côté robot. Vitesse de J1 à 20 % : **91,8 °/s**, soit 20 % des 460 °/s du constructeur.
- Coupure du client pendant un mouvement : le robot termine le mouvement, détecte la déconnexion (statut 2021), puis attend un nouveau client.
