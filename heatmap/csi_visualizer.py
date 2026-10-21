import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import serial
import time
import math
import csv
import os                      # <-- NOVO: Para criar pastas
from datetime import datetime

# ================= CONFIGURAÇÕES =================
SIMULACAO = True         # Coloca False quando tiveres o ESP32 ligado
PORTA_SERIAL = 'COM3'    # Altera para a tua porta
BAUD_RATE = 115200
SUBCARRIER_COUNT = 64
JANELA_TEMPO = 100
INTERVALO_IMAGEM_SEG = 2 # <-- NOVO: Gravar imagem a cada 2 segundos
# =================================================

# 1. Criar a pasta para as imagens (se não existir)
PASTA_IMAGENS = 'imagens_csi'
os.makedirs(PASTA_IMAGENS, exist_ok=True)

# 2. Configurar o ficheiro CSV
ficheiro_csv = open('historico_quedas.csv', 'a', newline='')
escritor_csv = csv.writer(ficheiro_csv)
cabecalho = ["Timestamp"] + [f"Sub_{i+1}" for i in range(SUBCARRIER_COUNT)]
escritor_csv.writerow(cabecalho)

# 3. Inicializar a matriz e o Gráfico
csi_matrix = np.zeros((SUBCARRIER_COUNT, JANELA_TEMPO))
fig, ax = plt.subplots(figsize=(10, 6))
ax.set_title("Mapa de Calor CSI Wi-Fi em Tempo Real", fontsize=14)
ax.set_xlabel("Tempo (Pacotes Wi-Fi)", fontsize=12)
ax.set_ylabel("Subportadoras (Frequências)", fontsize=12)
cax = ax.imshow(csi_matrix, aspect='auto', cmap='jet', vmin=-3, vmax=3, origin='lower')
fig.colorbar(cax, label="Amplitude Normalizada")

# Variáveis globais
pacote_count = 0
ser = None
ultimo_save_imagem = time.time()  # <-- NOVO: Regista o tempo de arranque

if not SIMULACAO:
    try:
        ser = serial.Serial(PORTA_SERIAL, BAUD_RATE, timeout=0.1)
        print(f"Ligado à porta {PORTA_SERIAL}")
    except Exception as e:
        print(f"Erro a abrir porta serial: {e}")
        exit()

def get_csi_data():
    """ Obtém os dados da Simulação ou do ESP32 """
    global pacote_count
    
    if SIMULACAO:
        pacote_count += 1
        tempo_sim = pacote_count * 0.1
        base_channel = np.sin(np.linspace(0, 3, SUBCARRIER_COUNT)) 
        
        if pacote_count < 50:
            ruido = np.random.normal(0, 0.2, SUBCARRIER_COUNT)
            return base_channel + ruido
        elif pacote_count < 120:
            ruido = np.random.normal(0, 0.3, SUBCARRIER_COUNT)
            onda_movimento = np.sin(tempo_sim * 2) * np.sin(np.linspace(0, 10, SUBCARRIER_COUNT))
            return base_channel + onda_movimento * 1.5 + ruido
        elif pacote_count < 140:
            explosao_ruido = np.random.normal(0, 2.5, SUBCARRIER_COUNT) 
            return base_channel + explosao_ruido
        else:
            if pacote_count > 200: 
                pacote_count = 0 
            ruido = np.random.normal(0, 0.1, SUBCARRIER_COUNT)
            novo_base_channel = np.sin(np.linspace(0.5, 3.5, SUBCARRIER_COUNT))
            return novo_base_channel + ruido
    else:
        if ser and ser.in_waiting > 0:
            linha = ser.readline().decode('utf-8').strip()
            try:
                valores = np.array([float(x) for x in linha.split(',')])
                if len(valores) == SUBCARRIER_COUNT:
                    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                    escritor_csv.writerow([agora] + valores.tolist())
                    ficheiro_csv.flush()
                    return valores
            except ValueError:
                pass
        return None

def update_plot(frame):
    """ Atualiza o gráfico e guarda a imagem de X em X segundos """
    global csi_matrix, ultimo_save_imagem
    
    new_data = get_csi_data()
    
    if new_data is not None:
        # Atualiza os dados visuais
        csi_matrix[:, :-1] = csi_matrix[:, 1:]
        csi_matrix[:, -1] = new_data
        cax.set_array(csi_matrix)
        
    # --- NOVO: Lógica de gravação da imagem ---
    tempo_atual = time.time()
    if tempo_atual - ultimo_save_imagem >= INTERVALO_IMAGEM_SEG:
        # Cria um nome de ficheiro com a data e hora exatas
        timestamp_img = datetime.now().strftime("%Hh%Mm%Ss")
        nome_ficheiro = f"{PASTA_IMAGENS}/csi_heatmap_{timestamp_img}.png"
        
        # Guarda a imagem atual sem fechar a janela (dpi=100 para ser rápido)
        plt.savefig(nome_ficheiro, dpi=100)
        print(f"[{timestamp_img}] Imagem guardada: {nome_ficheiro}")
        
        # Reinicia o temporizador
        ultimo_save_imagem = tempo_atual
    # ------------------------------------------
        
    return [cax]

ani = animation.FuncAnimation(fig, update_plot, interval=50, blit=True)

print(f"A iniciar... As imagens serão guardadas na pasta '{PASTA_IMAGENS}' a cada {INTERVALO_IMAGEM_SEG} segundos.")
plt.show()

if ser:
    ser.close()