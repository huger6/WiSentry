import serial
import csv
import time
<<<<<<< HEAD
import os
import re

PORTA_COM = 'COM10'
BAUD_RATE = 115200
NOME_FICHEIRO = 'queda_teste1.csv'

def obter_proximo_ficheiro(nome_base):
    """Cria um nome novo com o próximo ID sem substituir capturas anteriores."""
    pasta = os.path.dirname(nome_base) or '.'
    nome, extensao = os.path.splitext(os.path.basename(nome_base))
    nome_sem_id = re.sub(r'\d+$', '', nome)
    padrao = re.compile(
        rf'^{re.escape(nome_sem_id)}(\d+){re.escape(extensao)}$'
    )

    ids_existentes = []
    for ficheiro in os.listdir(pasta):
        correspondencia = padrao.match(ficheiro)
        if correspondencia:
            ids_existentes.append(int(correspondencia.group(1)))

    proximo_id = max(ids_existentes, default=0) + 1
    return os.path.join(pasta, f'{nome_sem_id}{proximo_id}{extensao}')


nome_ficheiro = obter_proximo_ficheiro(NOME_FICHEIRO)

print(f"A iniciar captura para {nome_ficheiro}... (Pressiona Ctrl+C para parar)")
print("Se não aparecerem dados, clica no botão RST da placa. O script vai aguardar e reconectar automaticamente.")

# Abre o ficheiro uma única vez e mantém-no aberto
with open(nome_ficheiro, mode='w', newline='') as ficheiro:
=======

PORTA_COM = 'COM18'
BAUD_RATE = 115200
NOME_FICHEIRO = 'queda_teste1.csv'

print(f"A iniciar captura para {NOME_FICHEIRO}... (Pressiona Ctrl+C para parar)")
print("Se não aparecerem dados, clica no botão RST da placa. O script vai aguardar e reconectar automaticamente.")

# Abre o ficheiro uma única vez e mantém-no aberto
with open(NOME_FICHEIRO, mode='w', newline='') as ficheiro:
>>>>>>> cba3d97ec75a752ef6941668b858ba7d6a66a010
    escritor = csv.writer(ficheiro)
    
    while True:
        try:
            # Configuração passiva (evita bloquear o chip)
            porta_serie = serial.Serial()
            porta_serie.port = PORTA_COM
            porta_serie.baudrate = BAUD_RATE
            porta_serie.dtr = False
            porta_serie.rts = False
            
            # Tenta abrir a porta (falha se o ESP32 estiver a fazer reset)
            porta_serie.open()
            print(f"\n[LIGADO] A escutar a {PORTA_COM}...")
            
            # Ciclo infinito de leitura de dados
            while True:
                linha = porta_serie.readline().decode('utf-8', errors='ignore').strip()
                if linha.startswith("CSI"):
                    dados = linha.split(',')
                    escritor.writerow(dados)
<<<<<<< HEAD
                    ficheiro.flush()
=======
>>>>>>> cba3d97ec75a752ef6941668b858ba7d6a66a010
                    # Imprime um ponto no ecrã só para saberes que os dados estão a entrar
                    print(".", end="", flush=True) 

        except serial.SerialException:
            # Captura o erro exato de "Cabo desligado / Botão RST pressionado"
            print("\n[AGUARDANDO] A porta COM desapareceu. A aguardar que o ESP32 reinicie...")
            time.sleep(2) # Espera 2 segundos e volta ao topo do ciclo para tentar novamente
            
        except KeyboardInterrupt:
            # Apanha o teu Ctrl+C limpo
            print("\n\n[FIM] Gravação terminada com sucesso. Ficheiro guardado!")
            break # Sai do ciclo principal e fecha tudo
            
        except Exception as e:
            print(f"\n[ERRO] Ocorreu um problema: {e}")
            time.sleep(2)
            
        finally:
            # Garante que fecha a porta antes da próxima tentativa
            if 'porta_serie' in locals() and porta_serie.is_open:
                porta_serie.close()