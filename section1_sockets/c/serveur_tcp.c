// serveur.c — serveur d'echo TCP (WinSock)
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

    // Creer une socket TCP
    SOCKET sock_serveur = socket(AF_INET, SOCK_STREAM, 0);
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

    // Ecoute : file d'attente de 5 demandes de connexion
    if (listen(sock_serveur, 5) == SOCKET_ERROR)
        printf("erreur listen\n");
    printf("Attente connexion client\n");

    // Accepter la demande de connexion d'un client (bloquant)
    int addressLength = sizeof(Struc_Adr_client);
    SOCKET sock_client = accept(sock_serveur, (struct sockaddr *) &Struc_Adr_client, &addressLength);
    if (sock_client == INVALID_SOCKET)
        printf("erreur accept\n");
    printf("client connecte avec socket %d de %s:%d\n", (int) sock_client,
           inet_ntoa(Struc_Adr_client.sin_addr), ntohs(Struc_Adr_client.sin_port));

    // Reception et renvoi (echo) jusqu'a "quit"
    while (strcmp(buffer, "quit") != 0) {
        int n = recv(sock_client, buffer, BUFSIZE - 1, 0);   // bloquant
        if (n <= 0)                                           // erreur ou client deconnecte
            break;
        buffer[n] = '\0';
        printf("<%s> : %s\n", inet_ntoa(Struc_Adr_client.sin_addr), buffer);
        Sleep(100);

        n = send(sock_client, buffer, n, 0);                  // renvoyer les n octets recus
        if (n == SOCKET_ERROR)
            printf("erreur send\n");
    }

    closesocket(sock_client);
    closesocket(sock_serveur);
    WSACleanup();
    return 0;
}
