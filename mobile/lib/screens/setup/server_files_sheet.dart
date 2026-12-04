import 'dart:typed_data';

import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';

import '../../services/backend_api.dart';

/// Ficheiro escolhido na API ou no telemóvel: nome e conteúdo. Nulo se foi cancelado.
Future<(String, Uint8List)?> chooseServerFile(
  BuildContext context,
  BackendApi? api,
  ServerFileKind kind,
) async {
  if (api != null) {
    final choice = await showModalBottomSheet<_FileChoice>(
      context: context,
      showDragHandle: true,
      builder: (context) => _ServerFilesSheet(load: () => api.listFiles(kind)),
    );
    if (choice == null) return null;
    if (choice.file case final file?) {
      return (file.name, await api.downloadFile(file));
    }
  }
  final file = await openFile();
  return file == null ? null : (file.name, await file.readAsBytes());
}

/// O que o utilizador escolheu na lista. Sem [file], quer um ficheiro do telemóvel.
class _FileChoice {
  const _FileChoice([this.file]);

  final ServerFile? file;
}

class _ServerFilesSheet extends StatefulWidget {
  const _ServerFilesSheet({required this.load});

  final Future<List<ServerFile>> Function() load;

  @override
  State<_ServerFilesSheet> createState() => _ServerFilesSheetState();
}

class _ServerFilesSheetState extends State<_ServerFilesSheet> {
  late final _files = widget.load();

  @override
  Widget build(BuildContext context) => SafeArea(
    child: FutureBuilder<List<ServerFile>>(
      future: _files,
      builder: (context, snapshot) => ListView(
        shrinkWrap: true,
        children: [
          if (snapshot.hasError)
            ListTile(
              leading: const Icon(Icons.cloud_off),
              title: Text('${snapshot.error}'),
            )
          else if (!snapshot.hasData)
            const LinearProgressIndicator()
          else if (snapshot.data!.isEmpty)
            const ListTile(
              leading: Icon(Icons.cloud_outlined),
              title: Text('A API ainda não tem ficheiros.'),
            )
          else
            for (final file in snapshot.data!)
              ListTile(
                leading: const Icon(Icons.cloud_download_outlined),
                title: Text(file.name),
                subtitle: Text(
                  '${(file.size / 1024).round()} KB'
                  '${file.notes.isEmpty ? '' : ' · ${file.notes}'}',
                ),
                onTap: () => Navigator.of(context).pop(_FileChoice(file)),
              ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.folder_open),
            title: const Text('Escolher um ficheiro do telemóvel'),
            onTap: () => Navigator.of(context).pop(const _FileChoice()),
          ),
        ],
      ),
    ),
  );
}
