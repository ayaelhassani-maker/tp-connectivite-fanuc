// client.c — client TCP (WinSock)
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
    char echoString[BUFSIZE], buffer[BUFSIZE] = "";

    // Creer une socket TCP
    SOCKET sock = socket(AF_INET, SOCK_STREAM, 0);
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

    // Etablir une connexion vers le serveur
    if (connect(sock, (struct sockaddr *) &Struc_Adr_serveur, sizeof(Struc_Adr_serveur)) == SOCKET_ERROR) {
        printf("erreur connect : %d\n", WSAGetLastError());
        exit(1);
    }
    printf("Connexion a %s sur le port %d\n",
           inet_ntoa(Struc_Adr_serveur.sin_addr), ntohs(Struc_Adr_serveur.sin_port));
         // Q44 : deux envois successifs, sans attendre de reponse
   // send(sock, "ABC", 3, 0);
    //send(sock, "DEF", 3, 0);

    // Envoyer des messages au serveur jusqu'a "quit"
    while (strcmp(buffer, "quit") != 0) {
        memset(echoString, 0, BUFSIZE);
        printf("Message a envoyer : ");
        scanf("%255s", echoString);                          // lire un mot au clavier

        int n = send(sock, echoString, strlen(echoString), 0);
        if (n == SOCKET_ERROR)
            printf("erreur send\n");

        n = recv(sock, buffer, BUFSIZE - 1, 0);               // attendre la reponse (bloquant)
        if (n <= 0)                                           // erreur ou connexion fermee
            break;
        buffer[n] = '\0';
        printf("<serveur %s> : %s\n\n", inet_ntoa(Struc_Adr_serveur.sin_addr), buffer);
    }

    closesocket(sock);
    WSACleanup();
    return 0;
}
