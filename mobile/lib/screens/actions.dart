// O que abre a partir de mais do que um ecrã.

import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';

import '../models/alert.dart';
import '../services/app_controller.dart';
import 'alert_page.dart';
import 'phone_dialog.dart';
import 'receiver_page.dart';
import 'room_page.dart';
import 'setup/setup_page.dart';

Future<void> _open(BuildContext context, Widget page) =>
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

Future<void> openSetup(BuildContext context, AppController controller) async {
  await _open(context, SetupPage(controller: controller));
  // O recetor pode ter acabado de contactar a API.
  await controller.resume();
}

Future<void> openAlert(
  BuildContext context,
  AppController controller,
  Alert alert,
) => _open(
  context,
  AlertPage(controller: controller, eventId: alert.eventId, opened: alert),
);

Future<void> openReceiver(
  BuildContext context,
  AppController controller,
  Receiver receiver,
) => _open(
  context,
  ReceiverPage(controller: controller, deviceId: receiver.deviceId),
);

/// Pede o número de quem tem a app, para os outros cuidadores lhe poderem ligar.
Future<void> editPhone(BuildContext context, AppController controller) =>
    showDialog<void>(
      context: context,
      builder: (_) => PhoneDialog(controller: controller),
    );

Future<void> openRoom(
  BuildContext context,
  AppController controller,
  Receiver receiver,
) async {
  final saved = await openRoomPage(
    context,
    controller.roomStore(receiver.deviceId),
    title: receiver.roomName,
  );
  if (saved) controller.roomSaved(receiver.deviceId);
}

Future<void> openTodo(
  BuildContext context,
  AppController controller,
  Todo todo,
) async {
  switch (todo.kind) {
    case TodoKind.addReceiver || TodoKind.link:
      await openSetup(context, controller);
    case TodoKind.notifications:
      await openAppSettings();
    case TodoKind.connection:
      await controller.refresh();
    case TodoKind.offline || TodoKind.problem:
      await openReceiver(context, controller, todo.receiver!);
    case TodoKind.room:
      await openRoom(context, controller, todo.receiver!);
    case TodoKind.phone:
      await editPhone(context, controller);
  }
}

IconData todoIcon(TodoKind kind) => switch (kind) {
  TodoKind.addReceiver => Icons.add_circle_outline,
  TodoKind.notifications => Icons.notifications_off_outlined,
  TodoKind.connection => Icons.cloud_off,
  TodoKind.offline => Icons.sensors_off,
  TodoKind.problem => Icons.warning_amber,
  TodoKind.link => Icons.link_off,
  TodoKind.room => Icons.straighten,
  TodoKind.phone => Icons.phone_outlined,
};
