// client.c — client UDP (WinSock)
// usage : client <adresse IP du serveur> <port>        exemple : client 127.0.0.1 5000
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <winsock2.h>
#include <ws2tcpip.h>

#define BUFSIZE 256

int main(int argc, char *argv[]) {
    WSADATA WSAData;
    WSAStartup(MAKEWORD(2,2), &WSAData);        // initialisation de WinSock

    char *servIP = argv[1];                     // adresse IP du serveur
    unsigned int servPort = atoi(argv[2]);      // numero de port du serveur
    struct sockaddr_in Struc_Adr_serveur;
    struct sockaddr_in Struc_Adr_recu;
    char echoString[BUFSIZE], buffer[BUFSIZE] = "";

    // Creer une socket UDP
    SOCKET sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock == INVALID_SOCKET)
        printf("erreur socket\n");

    // Remplir la structure adresse du serveur
    memset(&Struc_Adr_serveur, 0, sizeof(Struc_Adr_serveur));
    Struc_Adr_serveur.sin_family      = AF_INET;
    Struc_Adr_serveur.sin_port        = htons(servPort);
    Struc_Adr_serveur.sin_addr.s_addr = inet_addr(servIP);
    if (Struc_Adr_serveur.sin_addr.s_addr == INADDR_NONE) {
        printf("adresse IP du serveur incorrecte\n");
        exit(1);
    }

        // Q44 : deux datagrammes successifs, sans attendre de reponse
   // sendto(sock, "ABC", 3, 0, (struct sockaddr *) &Struc_Adr_serveur, sizeof(Struc_Adr_serveur));
   // sendto(sock, "DEF", 3, 0, (struct sockaddr *) &Struc_Adr_serveur, sizeof(Struc_Adr_serveur));
    // Pas de connect() : chaque datagramme porte l'adresse du destinataire
    while (strcmp(buffer, "quit") != 0) {
        memset(echoString, 0, BUFSIZE);
        printf("Message a envoyer : ");
        scanf("%255s", echoString);                          // lire un mot au clavier

        int n = sendto(sock, echoString, strlen(echoString), 0,
                       (struct sockaddr *) &Struc_Adr_serveur, sizeof(Struc_Adr_serveur));
        if (n == SOCKET_ERROR)
            printf("erreur sendto\n");

        int addressLength = sizeof(Struc_Adr_recu);
        n = recvfrom(sock, buffer, BUFSIZE - 1, 0,                    // bloquant
                     (struct sockaddr *) &Struc_Adr_recu, &addressLength);
        if (n == SOCKET_ERROR) {
            printf("erreur recvfrom : %d\n", WSAGetLastError());
            break;
        }
        buffer[n] = '\0';
        printf("<%s:%d> : %s\n\n", inet_ntoa(Struc_Adr_recu.sin_addr),
               ntohs(Struc_Adr_recu.sin_port), buffer);
    }

    closesocket(sock);
    WSACleanup();
    return 0;
}
