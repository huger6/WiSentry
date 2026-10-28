idf.py build: Compila o teu código C e converte-o para ficheiros binários executáveis.

idf.py flash: Envia e grava os binários compilados na memória da placa através da ligação USB.

idf.py monitor: Inicia a leitura da porta série para veres os resultados do teu printf em tempo real. Lembra-te: para fechar este modo usa o atalho Ctrl + ].


---

idf.py build flash monitor: Executa os três passos anteriores de forma consecutiva. É o comando que irás utilizar na grande maioria do tempo.


---

idf.py clean: Elimina os binários do teu código atual, mas mantém as bibliotecas de base compiladas. A próxima compilação será rápida.

idf.py fullclean: Elimina toda a pasta build. O projeto regressa ao estado virgem. Usa obrigatoriamente este comando se o compilador encravar com erros estranhos ou logo após alterares variáveis no menuconfig.


---

idf.py set-target esp32c5: Define o modelo exato do chip. Só é necessário correr uma vez ao iniciar um projeto novo.

idf.py menuconfig: Abre a interface visual no terminal onde podes configurar os periféricos e ligar/desligar funcionalidades (como o motor Wi-Fi CSI).