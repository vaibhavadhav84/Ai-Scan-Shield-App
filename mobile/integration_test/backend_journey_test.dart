import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:scan_shield/core/api.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('configured backend scan lifecycle', (tester) async {
    // Dedicated integration account created and deleted during the journey.
    final api = Api();
    await api.initialize();
    final email =
        'integration-${DateTime.now().millisecondsSinceEpoch}@example.com';
    // Never replace an existing user's secure session on a physical device.
    expect(api.access == null && api.refresh == null, isTrue);
    const password = 'integration-password-strong';
    await api.request(
      'POST',
      '/auth/register',
      data: {'email': email, 'password': password},
    );
    await api.login(email, password);
    try {
      final restored = Api();
      await restored.initialize();
      expect((await restored.get('/users/me'))['email'] == email, isTrue);
      final scan = await api.scan({
        'channel': 'sms',
        'content':
            'Send your OTP immediately or your bank account will be blocked.',
      });
      expect(scan['risk_level'], 'High Risk');
      final history = await api.get('/scans');
      expect(
        (history['items'] as List).any((s) => s['id'] == scan['id']),
        true,
      );
      await api.request(
        'PUT',
        '/scans/${scan['id']}/feedback',
        data: {'verdict': 'correct'},
      );
      await api.request(
        'POST',
        '/reports',
        data: {'scan_id': scan['id'], 'category': 'credentials'},
      );
      final alerts = (await api.get('/alerts'))['items'] as List;
      final alert = alerts.singleWhere((a) => a['scan_id'] == scan['id']);
      expect(alert['read'], false);
      await api.request('PATCH', '/alerts/${alert['id']}/read');
      final export = await api.get('/users/me/export');
      expect(export['alerts'].single['read'], true);
      expect(export['feedback'].single['verdict'], 'correct');
      expect(export['reports'].single['category'], 'credentials');
      await api.deleteScan(scan['id']);
      expect((await api.get('/scans'))['total'], 0);
      final imported = await api.request(
        'POST',
        '/scans/email-file',
        data: FormData.fromMap({
          'file': MultipartFile.fromBytes(
            utf8.encode(
              'From: sender@example.com\r\nSubject: Meeting\r\n\r\nMeeting at noon.',
            ),
            filename: 'fixture.eml',
          ),
        }),
      );
      expect(imported['channel'], 'email');
      for (final entry in {
        'url': 'https://example.invalid/meeting',
        'call': 'Caller asked me to share my password immediately.',
        'voice': 'Your appointment is tomorrow at noon.',
      }.entries) {
        final result = await api.scan({
          'channel': entry.key,
          'content': entry.value,
        });
        expect(result['channel'], entry.key);
        expect(result['score'], inInclusiveRange(0, 100));
      }
      final saved = await api.get('/scans', allowCache: true);
      expect(saved['total'], 4);
      expect(
        jsonEncode(saved).contains('Your appointment is tomorrow'),
        isFalse,
      );
    } finally {
      await api.request('DELETE', '/users/me', data: {'password': password});
      await api.clearSession();
      final cleared = Api();
      await cleared.initialize();
      expect(cleared.access == null && cleared.refresh == null, isTrue);
    }
  });
}
