import serial
import csv
from datetime import datetime
import os

# ================= CONFIGURAÇÕES =================
PORTA_SERIAL = 'COM3'    # Altera para a porta do teu ESP32
BAUD_RATE = 115200
NOME_FICHEIRO = 'dados_csi_puros.csv'
SUBCARRIER_COUNT = 64
# =================================================

# Verifica se o ficheiro já existe para decidir se escreve o cabeçalho
ficheiro_existe = os.path.isfile(NOME_FICHEIRO)

print(f"A tentar ligar à porta {PORTA_SERIAL}...")

try:
    # Abre a ligação ao ESP32
    ser = serial.Serial(PORTA_SERIAL, BAUD_RATE, timeout=1)
    print("Ligação estabelecida! A gravar dados... (Pressiona Ctrl+C para parar)")
    
    # Abre o ficheiro CSV em modo de adição ('a')
    with open(NOME_FICHEIRO, 'a', newline='') as ficheiro_csv:
        escritor_csv = csv.writer(ficheiro_csv)
        
        # Escreve o cabeçalho apenas se o ficheiro for novo
        if not ficheiro_existe:
            cabecalho = ["Timestamp"] + [f"Sub_{i+1}" for i in range(SUBCARRIER_COUNT)]
            escritor_csv.writerow(cabecalho)
            ficheiro_csv.flush()
            
        pacotes_gravados = 0
            
        # Ciclo infinito de escuta e gravação
        while True:
            if ser.in_waiting > 0:
                # Lê a linha enviada pelo ESP32
                linha = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Divide os valores pelas vírgulas
                valores = linha.split(',')
                
                # Confirma se o pacote está completo (64 valores)
                if len(valores) == SUBCARRIER_COUNT:
                    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                    
                    # Junta a hora com os 64 valores e grava na linha do Excel
                    linha_para_gravar = [agora] + valores
                    escritor_csv.writerow(linha_para_gravar)
                    ficheiro_csv.flush() # Obriga a guardar no disco imediatamente
                    
                    pacotes_gravados += 1
                    
                    # Imprime na consola a cada 100 pacotes para saberes que está vivo
                    if pacotes_gravados % 100 == 0:
                        print(f"[{agora}] {pacotes_gravados} pacotes gravados com sucesso...")

except KeyboardInterrupt:
    print("\nGravação interrompida pelo utilizador.")
except Exception as e:
    print(f"\nOcorreu um erro: {e}")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Porta serial fechada em segurança.")