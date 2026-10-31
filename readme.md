Os comandos ESP-IDF devem ser executados a partir de `firmware/` (ou com `-C firmware`).

```powershell
cd firmware
idf.py build
```

`idf.py build` compila o código C e gera os ficheiros binários executáveis.

`idf.py flash`: envia e grava os binários compilados na memória da placa através da ligação USB.

`idf.py monitor`: inicia a leitura da porta série para veres os resultados do teu `printf` em tempo real. Para fechar, usa `Ctrl+]`.

---

`idf.py build flash monitor`: executa os três passos anteriores de forma consecutiva.

---

`idf.py clean`: elimina os binários do teu código atual, mas mantém as bibliotecas de base compiladas.

`idf.py fullclean`: elimina a pasta `build` e limpa os artefactos de compilação.

---

`idf.py set-target esp32c5`: define o modelo exato do chip. Só é necessário correr uma vez ao iniciar um projeto novo.

`idf.py menuconfig`: abre a interface visual no terminal para configurar os periféricos e as funcionalidades do Wi-Fi CSI.

## Estrutura do firmware

```text
firmware/
├── CMakeLists.txt
├── sdkconfig
├── components/               # Componentes ESP-IDF adicionais
└── main/
    ├── main.c                # Inicialização e coordenação
    ├── csi_config.h          # Canal, fila e parâmetros da telemetria
    ├── tasks/
    │   ├── csi_capture.c/.h  # Callback e captura CSI
    │   ├── csi_packet.h      # Formato partilhado dos pacotes CSI
    │   └── telemetry.c/.h    # Tarefa de saída CSI pela UART
    └── model/                # Reservado para o modelo TinyML
```

Os módulos de captura e telemetria têm interfaces `.h` separadas das
implementações `.c`. As tarefas de filtragem e inferência podem ser adicionadas
quando a sua lógica estiver definida; a captura e a telemetria já comunicam
através de uma fila FreeRTOS criada em `main.c`.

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

Por omissão, cada imagem agrupa 1000 pacotes CSI. Para escolher outra quantidade
de pacotes por imagem, usa `--interval`:

```powershell
python heatmap/heatmap.py --interval 500
```

As imagens são guardadas numa pasta que inclui a geração e o intervalo usado,
para que execuções com intervalos diferentes não substituam imagens anteriores:

```text
heatmap/imgs/{seq}/{pacotes_por_imagem}_packets/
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
        └── {pacotes_por_imagem}_packets/
```

## Labeled serial captures

Run from the project root:

```powershell
python ml_pipeline/data_collection.py/serial_collector.py --label fall --output dataset/raw/fall/queda_ensaio_01.csv
```

`--label` and `--output` are optional. The default label is `empty room`. When
`--output` is omitted, the collector creates
`dataset/raw/<label>/test<seq>_<timestamp>.csv`. The sequence is stored in the
project-root `generation.txt` file. For example:

```powershell
python ml_pipeline/data_collection.py/serial_collector.py --label fall
```
