// Pessoas a quem ligar quando há um alerta. Ficam só neste telemóvel.

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

class Contact {
  const Contact({required this.name, required this.phone});

  final String name;
  final String phone;

  Map<String, dynamic> toJson() => {'name': name, 'phone': phone};

  static Contact? fromJson(Object? json) => switch (json) {
    {'name': final String name, 'phone': final String phone} => Contact(
      name: name,
      phone: phone,
    ),
    _ => null,
  };

  /// Um número de telefone, com ou sem espaços e indicativo.
  static bool isPhone(String text) =>
      RegExp(r'^\+?[0-9 ()-]{3,20}$').hasMatch(text.trim()) &&
      RegExp(r'[0-9]').allMatches(text).length >= 3;
}

class ContactRepository {
  const ContactRepository();

  static const _storageKey = 'wisentry_contacts';

  Future<List<Contact>> load() async {
    final preferences = await SharedPreferences.getInstance();
    final contacts = <Contact>[];
    for (final item in preferences.getStringList(_storageKey) ?? <String>[]) {
      try {
        final contact = Contact.fromJson(jsonDecode(item));
        if (contact != null) contacts.add(contact);
      } on FormatException {
        // Um item estragado não deve esconder os outros.
      }
    }
    return contacts;
  }

  Future<void> save(List<Contact> contacts) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setStringList(_storageKey, [
      for (final item in contacts) jsonEncode(item.toJson()),
    ]);
  }
}
