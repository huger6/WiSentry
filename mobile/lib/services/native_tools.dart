// O que só existe em Android: medir com a câmara e abrir o telefone (MainActivity.kt).

import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:permission_handler/permission_handler.dart';

/// Um passo da medição com a câmara (MeasureActivity.kt).
class MeasureStep {
  const MeasureStep.start(this.id, this.title, this.text)
    : kind = 'start',
      count = 1,
      again = null,
      optional = false,
      outline = false;

  const MeasureStep.floor(
    this.id,
    this.title,
    this.text, {
    this.count = 1,
    this.again,
    this.optional = false,
    this.outline = false,
  }) : kind = 'floor';

  const MeasureStep.ray(
    this.id,
    this.title,
    this.text, {
    this.count = 2,
    this.again,
    this.optional = false,
  }) : kind = 'ray',
       outline = false;

  final String id;
  final String kind;
  final String title;
  final String text;

  /// Texto para as marcas seguintes do mesmo passo.
  final String? again;
  final int count;
  final bool optional;
  final bool outline;

  Map<String, dynamic> toJson() => {
    'id': id,
    'kind': kind,
    'title': title,
    'text': text,
    if (again != null) 'again': again,
    'count': count,
    'optional': optional,
    'outline': outline,
  };
}

/// O que foi marcado em cada passo.
typedef MeasureMarks = Map<String, List<List<double>>>;

class MeasureException implements Exception {
  const MeasureException(this.message);

  final String message;

  @override
  String toString() => message;
}

class NativeTools {
  const NativeTools();

  static const _channel = MethodChannel('wisentry/native');

  /// O telemóvel consegue medir com a câmara (tem ARCore).
  Future<bool> get measureSupported async {
    try {
      return await _channel.invokeMethod<bool>('measureSupported') ?? false;
    } on PlatformException {
      return false;
    } on MissingPluginException {
      return false;
    }
  }

  /// Abre a câmara e devolve as marcas. Nulo se o utilizador saiu a meio.
  Future<MeasureMarks?> measure(List<MeasureStep> steps) async {
    if (!(await Permission.camera.request()).isGranted) {
      throw const MeasureException(
        'Sem permissão para a câmara. Pode escrever as medidas.',
      );
    }
    try {
      final text = await _channel.invokeMethod<String>(
        'measure',
        jsonEncode([for (final step in steps) step.toJson()]),
      );
      return text == null ? null : parseMarks(text);
    } on PlatformException catch (error) {
      throw MeasureException(error.message ?? 'A medição falhou.');
    }
  }

  static MeasureMarks parseMarks(String text) => {
    for (final entry in (jsonDecode(text) as Map<String, dynamic>).entries)
      entry.key: [
        for (final mark in entry.value as List<dynamic>)
          [
            for (final value in mark as List<dynamic>)
              (value as num).toDouble(),
          ],
      ],
  };

  /// Abre o telefone com o número já escrito. Não faz a chamada.
  Future<bool> dial(String number) async {
    try {
      return await _channel.invokeMethod<bool>('dial', number) ?? false;
    } on PlatformException {
      return false;
    } on MissingPluginException {
      return false;
    }
  }
}
