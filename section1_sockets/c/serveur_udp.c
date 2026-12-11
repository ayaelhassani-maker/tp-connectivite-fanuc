// serveur.c — serveur d'echo UDP (WinSock)
// usage : serveur <port>        exemple : serveur 5000
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <winsock2.h>
#include <ws2tcpip.h>

#define BUFSIZE 256

int main(int argc, char *argv[]) {
    WSADATA WSAData;
    WSAStartup(MAKEWORD(2,2), &WSAData);        // initialisation de WinSock

    struct sockaddr_in Struc_Adr_serveur;
    struct sockaddr_in Struc_Adr_client;
    unsigned int servPort = atoi(argv[1]);      // numero de port du serveur
    char buffer[BUFSIZE] = "";

    // Creer une socket UDP
    SOCKET sock_serveur = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock_serveur == INVALID_SOCKET)
        printf("erreur socket\n");

    // Remplir la structure adresse du serveur : toutes les interfaces, port choisi
    memset(&Struc_Adr_serveur, 0, sizeof(Struc_Adr_serveur));
    Struc_Adr_serveur.sin_family      = AF_INET;
    Struc_Adr_serveur.sin_port        = htons(servPort);
    Struc_Adr_serveur.sin_addr.s_addr = htonl(INADDR_ANY);

    // Lier la socket a l'adresse et au port du serveur
    if (bind(sock_serveur, (struct sockaddr *) &Struc_Adr_serveur, sizeof(Struc_Adr_serveur)) == SOCKET_ERROR) {
        printf("erreur bind : %d\n", WSAGetLastError());
        exit(1);
    }
    printf("Attente de datagrammes sur le port %d\n", servPort);

    // Reception et renvoi (echo) jusqu'a "quit" : ni listen(), ni accept()
    while (strcmp(buffer, "quit") != 0) {
        int addressLength = sizeof(Struc_Adr_client);
        int n = recvfrom(sock_serveur, buffer, BUFSIZE - 1, 0,          // bloquant
                         (struct sockaddr *) &Struc_Adr_client, &addressLength);
        if (n == SOCKET_ERROR) {
            printf("erreur recvfrom : %d\n", WSAGetLastError());
            continue;
        }
        buffer[n] = '\0';
        printf("<%s:%d> : %s\n", inet_ntoa(Struc_Adr_client.sin_addr),
               ntohs(Struc_Adr_client.sin_port), buffer);

        // renvoyer le datagramme a son expediteur
        n = sendto(sock_serveur, buffer, n, 0, (struct sockaddr *) &Struc_Adr_client, addressLength);
        if (n == SOCKET_ERROR)
            printf("erreur sendto\n");
    }

    closesocket(sock_serveur);
    WSACleanup();
    return 0;
}
