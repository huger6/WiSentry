import csv
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import matplotlib.pyplot as plt

NOME_FICHEIRO = 'queda_teste4.csv'
PASTA_IMAGENS = Path('imgs/4')
INTERVALO_IMAGEM_SEGUNDOS = 1

print(f"A processar dados offline de {NOME_FICHEIRO}...")

try:
    if INTERVALO_IMAGEM_SEGUNDOS <= 0:
        raise ValueError('INTERVALO_IMAGEM_SEGUNDOS deve ser maior que zero.')

    registos = []

    with open(NOME_FICHEIRO, mode='r', newline='') as ficheiro:
        leitor = csv.reader(ficheiro)

        for linha in leitor:
            if len(linha) < 4 or linha[0].strip() != 'CSI':
                continue

            try:
                timestamp = datetime.fromisoformat(linha[1].strip())
            except ValueError:
                continue

            # O logger pode receber a mensagem do watchdog sem uma nova linha.
            # O marcador também pode estar colado ao último valor CSI.
            valores = ','.join(linha[3:]).split('E (', 1)[0].split(',')
            dados_float = []
            for valor in valores:
                valor = valor.strip()
                if not valor:
                    continue
                try:
                    dados_float.append(float(valor))
                except ValueError:
                    # Descarta apenas o campo corrompido e o restante da linha.
                    break

            if dados_float:
                registos.append((timestamp, dados_float))

    if not registos:
        raise ValueError(f"Nenhum registo CSI válido foi encontrado em '{NOME_FICHEIRO}'.")

    # A ordem do ficheiro de entrada pode não ser a ordem de receção.
    registos.sort(key=lambda registo: registo[0])
    primeiro_timestamp = registos[0][0]
    registos_por_intervalo = {}
    for timestamp, dados_float in registos:
        tempo_decorrido = (timestamp - primeiro_timestamp).total_seconds()
        indice_intervalo = int(tempo_decorrido // INTERVALO_IMAGEM_SEGUNDOS)
        registos_por_intervalo.setdefault(indice_intervalo, []).append(dados_float)

    PASTA_IMAGENS.mkdir(parents=True, exist_ok=True)

    for indice_intervalo, registos in sorted(registos_por_intervalo.items()):
        # Os registos podem ter comprimentos diferentes (por exemplo, devido à
        # largura de banda). Preenche as posições ausentes para formar uma matriz.
        maior_registo = max(len(registo) for registo in registos)
        matriz_final = np.full((maior_registo, len(registos)), np.nan)
        for indice, registo in enumerate(registos):
            matriz_final[:len(registo), indice] = registo

        fig, ax = plt.subplots(figsize=(12, 6))

        # origin='lower' garante que a subportadora 1 fica na base.
        imagem = ax.imshow(matriz_final, aspect='auto', cmap='jet', origin='lower')
        inicio_timestamp = primeiro_timestamp + timedelta(
            seconds=indice_intervalo * INTERVALO_IMAGEM_SEGUNDOS
        )
        ax.set_title(
            f'Espectrograma CSI - {inicio_timestamp.isoformat(timespec="microseconds")}',
            fontsize=14,
        )
        ax.set_ylabel('Índice da Subportadora', fontsize=12)
        ax.set_xlabel('Tempo (Número do Pacote)', fontsize=12)
        fig.colorbar(imagem, ax=ax, label='Amplitude')
        fig.tight_layout()

        timestamp_nome = inicio_timestamp.strftime('%Y%m%d_%H%M%S_%f')
        caminho_imagem = PASTA_IMAGENS / f'csi_heatmap_{timestamp_nome}.png'
        fig.savefig(caminho_imagem, dpi=100)
        plt.close(fig)
        print(f"Imagem guardada: {caminho_imagem}")

    print(
        f"Foram geradas {len(registos_por_intervalo)} imagens em "
        f"'{PASTA_IMAGENS}'."
    )

except FileNotFoundError:
    print(f"Erro: O ficheiro '{NOME_FICHEIRO}' não foi encontrado na pasta atual.")
except ValueError as e:
    print(f"Erro: {e}")