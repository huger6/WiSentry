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

## Comandos base

Os comandos seguintes devem ser executados a partir da raiz do projeto:

### 1. Preparar o ambiente Python

```powershell
python -m pip install -r requirements.txt
```

### 2. Capturar uma nova geração de dados

```powershell
python heatmap/logger.py --port COM18 --baud-rate 115200
```

O logger fica a capturar dados até ser interrompido com `Ctrl+C`. A cada nova
execução, a sequência é incrementada em `heatmap/generation.txt` e é criado
automaticamente um novo ficheiro:

```text
heatmap/data/test_data{seq}.csv
```

Se a porta série usada for diferente, substitui `COM18` pela porta correta.
Também é possível omitir os argumentos, usando os valores por omissão:

```powershell
python heatmap/logger.py
```

### 3. Gerar os heatmaps da geração atual

```powershell
python heatmap/heatmap.py
```

O script lê a sequência atual de `heatmap/generation.txt`, processa o ficheiro
`heatmap/data/test_data{seq}.csv` e guarda as imagens em:

```text
heatmap/imgs/{seq}/
```

Para definir explicitamente o intervalo de agrupamento dos dados, em segundos:

```powershell
python heatmap/heatmap.py --interval 1
```

As imagens são guardadas numa pasta que inclui a geração e o intervalo usado,
para que execuções com intervalos diferentes não substituam imagens anteriores:

```text
heatmap/imgs/{seq}/{segundos_por_imagem}/
```

Para regenerar os heatmaps de uma geração anterior:

```powershell
python heatmap/heatmap.py --generation 1
```

### Fluxo normal completo

Em cada novo teste, executa:

```powershell
python heatmap/logger.py --port COM18 --baud-rate 115200
```

Depois de terminares a captura com `Ctrl+C`, executa:

```powershell
python heatmap/heatmap.py
```

### Estrutura gerada

A pasta [heatmap/](C:/Users/hugoa/Desktop/LEI-SE-Project/heatmap) contém o logger,
o gerador de heatmaps, os dados de teste e as imagens geradas:

```text
heatmap/
├── logger.py
├── heatmap.py
├── generation.txt
├── data/
│   └── test_data{seq}.csv
└── imgs/
    └── {seq}/
        └── {segundos_por_imagem}/
```