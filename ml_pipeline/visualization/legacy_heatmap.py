import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


HEATMAP_DIR = Path(__file__).resolve().parents[2] / 'docs' / 'heatmap'
DATA_DIR = HEATMAP_DIR / 'data'
IMAGES_DIR = HEATMAP_DIR / 'imgs'
GENERATION_FILE = HEATMAP_DIR / 'generation.txt'
DEFAULT_PACKETS_PER_IMAGE = 1000


def parse_args():
    parser = argparse.ArgumentParser(
        description='Gera heatmaps a partir da geração atual de dados CSI.'
    )
    parser.add_argument(
        '--generation',
        type=int,
        help='Geração a processar. Por omissão, usa a geração atual.',
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=DEFAULT_PACKETS_PER_IMAGE,
        help='Número de pacotes CSI agrupados em cada imagem (predefinição: 1000).',
    )
    return parser.parse_args()


def get_current_generation():
    try:
        generation = int(GENERATION_FILE.read_text(encoding='utf-8-sig').strip())
    except FileNotFoundError as exc:
        raise ValueError(
            f"O ficheiro de geração '{GENERATION_FILE}' não foi encontrado."
        ) from exc
    except ValueError as exc:
        raise ValueError(
            f"O ficheiro de geração '{GENERATION_FILE}' não contém um número válido."
        ) from exc

    if generation <= 0:
        raise ValueError('A geração atual deve ser maior que zero.')
    return generation


def read_records(input_path):
    records = []
    with input_path.open(mode='r', newline='', encoding='utf-8') as input_file:
        reader = csv.reader(input_file)

        for row in reader:
            if len(row) < 4 or row[0].strip() != 'CSI':
                continue

            try:
                timestamp = datetime.fromisoformat(row[1].strip())
                values_start = 3
            except ValueError:
                # Legacy captures contain channel followed directly by CSI bytes,
                # with no timestamp. Approximate 1 ms per packet in file order.
                try:
                    int(row[1].strip())
                except ValueError:
                    continue
                timestamp = datetime.fromtimestamp(input_path.stat().st_mtime)
                timestamp += timedelta(milliseconds=len(records))
                values_start = 2

            values = ','.join(row[values_start:]).split('E (', 1)[0].split(',')
            data = []
            for value in values:
                value = value.strip()
                if not value:
                    continue
                try:
                    data.append(float(value))
                except ValueError:
                    break

            if data:
                records.append((timestamp, data))

    return records


def generate_heatmaps(records, output_dir, packets_per_image):
    records.sort(key=lambda record: record[0])
    packet_groups = [
        records[index:index + packets_per_image]
        for index in range(0, len(records), packets_per_image)
    ]

    output_dir.mkdir(parents=True, exist_ok=True)

    for packet_group in packet_groups:
        interval_records = [data for _, data in packet_group]
        largest_record = max(len(record) for record in interval_records)
        matrix = np.full((largest_record, len(interval_records)), np.nan)
        for index, record in enumerate(interval_records):
            matrix[:len(record), index] = record

        figure, axis = plt.subplots(figsize=(12, 6))
        image = axis.imshow(matrix, aspect='auto', cmap='jet', origin='lower')
        start_timestamp = packet_group[0][0]
        axis.set_title(
            f'Espectrograma CSI - '
            f'{start_timestamp.isoformat(timespec="microseconds")}',
            fontsize=14,
        )
        axis.set_ylabel('Índice da Subportadora', fontsize=12)
        axis.set_xlabel('Tempo (Número do Pacote)', fontsize=12)
        figure.colorbar(image, ax=axis, label='Amplitude')
        figure.tight_layout()

        timestamp_name = start_timestamp.strftime('%Y%m%d_%H%M%S_%f')
        image_path = output_dir / f'csi_heatmap_{timestamp_name}.png'
        figure.savefig(image_path, dpi=100)
        plt.close(figure)
        print(f'Imagem guardada: {image_path}')

    return len(packet_groups)


def main():
    args = parse_args()
    if args.interval <= 0:
        raise ValueError('O número de pacotes por imagem deve ser maior que zero.')

    generation = (
        args.generation
        if args.generation is not None
        else get_current_generation()
    )
    input_path = DATA_DIR / f'test_data{generation}.csv'
    output_dir = IMAGES_DIR / str(generation) / f'{args.interval}_packets'

    print(f'A processar dados offline de {input_path}...')
    try:
        records = read_records(input_path)
        if not records:
            raise ValueError(f'Nenhum registo CSI válido foi encontrado em {input_path}.')

        image_count = generate_heatmaps(records, output_dir, args.interval)
        print(f'Foram geradas {image_count} imagens em {output_dir}.')
    except FileNotFoundError:
        print(f"Erro: O ficheiro '{input_path}' não foi encontrado.")
    except ValueError as exc:
        print(f'Erro: {exc}')


if __name__ == '__main__':
    main()
