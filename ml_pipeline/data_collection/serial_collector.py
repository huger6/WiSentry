import argparse
import csv
import re
import time
from datetime import datetime
from pathlib import Path

import serial


PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / 'dataset' / 'raw'
GENERATION_FILE = PROJECT_DIR / 'generation.txt'
DEFAULT_PORT = 'COM19'
DEFAULT_BAUD_RATE = 921600


def parse_args():
    parser = argparse.ArgumentParser(
        description='Captura dados CSI do ESP32 para um ficheiro CSV de teste.'
    )
    parser.add_argument(
        '--port',
        default=DEFAULT_PORT,
        help='Porta COM do ESP32 (por exemplo, COM18).',
    )
    parser.add_argument(
        '--baud-rate',
        type=int,
        default=DEFAULT_BAUD_RATE,
        help='Taxa de transmissão UART do ESP32.',
    )
    parser.add_argument(
        '--label',
        default='empty_room',
        help='Capture label (default: empty_room).',
    )
    parser.add_argument(
        '--output',
        type=Path,
        help='CSV output path (default: dataset/raw/<label>/test<seq>_<timestamp>.csv).',
    )
    return parser.parse_args()


def get_next_generation():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        current_generation = int(
            GENERATION_FILE.read_text(encoding='utf-8-sig').strip()
        )
    except FileNotFoundError:
        current_generation = 0
    except ValueError as exc:
        raise ValueError(
            f"O ficheiro de geração '{GENERATION_FILE}' não contém um número válido."
        ) from exc

    generations_in_data = []
    pattern = re.compile(r'^test(\d+)_.*\.csv$')
    for path in DATA_DIR.rglob('*.csv') if DATA_DIR.exists() else ():
        match = pattern.match(path.name)
        if match:
            generations_in_data.append(int(match.group(1)))

    next_generation = max(current_generation, max(generations_in_data, default=0)) + 1
    GENERATION_FILE.write_text(f'{next_generation}\n', encoding='utf-8')
    return next_generation


def open_serial_port(port, baud_rate):
    serial_port = serial.Serial()
    serial_port.port = port
    serial_port.baudrate = baud_rate
    serial_port.dtr = False
    serial_port.rts = False
    serial_port.open()
    return serial_port


def main():
    args = parse_args()
    generation = get_next_generation()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output_path = args.output or (
        DATA_DIR / args.label / f'test{generation}_{timestamp}.csv'
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(
        f'A iniciar captura para {output_path}... '
        '(Pressiona Ctrl+C para parar)'
    )
    print(
        'Se não aparecerem dados, clica no botão RST da placa. '
        'O script vai aguardar e reconectar automaticamente.'
    )

    with output_path.open(mode='w', newline='', encoding='utf-8') as output_file:
        writer = csv.writer(output_file)

        while True:
            serial_port = None
            try:
                serial_port = open_serial_port(args.port, args.baud_rate)
                print(f'\n[LIGADO] A escutar a {args.port}...')

                while True:
                    line = serial_port.readline()
                    if not line:
                        continue

                    text = line.decode('utf-8', errors='ignore').strip()
                    if text.startswith('CSI'):
                        fields = text.split(',')
                        if fields[0] == 'CSI' and len(fields) >= 4:
                            # New firmware sends CSI,<ESP32 timestamp_us>,<channel>,IQ...
                            # The packet width parity distinguishes legacy rows that
                            # contain CSI,<channel>,IQ... without a device timestamp.
                            has_device_timestamp = (
                                len(fields) >= 5
                                and (len(fields) - 3) % 2 == 0
                                and fields[1].isdigit()
                            )
                            if has_device_timestamp:
                                writer.writerow(fields)
                            elif (len(fields) - 2) % 2 == 0:
                                received_at = datetime.now().isoformat(timespec='microseconds')
                                writer.writerow([fields[0], received_at, *fields[1:]])
                        output_file.flush()
                        print('.', end='', flush=True)

            except serial.SerialException:
                print(
                    '\n[AGUARDANDO] A porta COM desapareceu. '
                    'A aguardar que o ESP32 reinicie...'
                )
                time.sleep(2)

            except KeyboardInterrupt:
                print('\n\n[FIM] Gravação terminada com sucesso. Ficheiro guardado!')
                break

            except Exception as exc:
                print(f'\n[ERRO] Ocorreu um problema: {exc}')
                time.sleep(2)

            finally:
                if serial_port is not None and serial_port.is_open:
                    serial_port.close()


if __name__ == '__main__':
    main()
