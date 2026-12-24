import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:scan_shield/core/recording_cache.dart';

void main() {
  test(
    'startup removes orphan recordings only, without following links',
    () async {
      final root = await Directory.systemTemp.createTemp('shield-test-');
      addTearDown(() => root.delete(recursive: true));
      final orphan = await File('${root.path}/scan-shield-1700000000000.wav')
          .create();
      final other = await File('${root.path}/scan-shield-example.wav').create();
      final link = await Link('${root.path}/scan-shield-1700000000001.wav')
          .create(other.path);
      final nested = await File(
        '${root.path}/other/scan-shield-1700000000002.wav',
      ).create(recursive: true);
      await purgeInterruptedRecordings(root);
      await purgeInterruptedRecordings(root);
      expect(await orphan.exists(), isFalse);
      expect(await other.exists(), isTrue);
      expect(await link.exists(), isTrue);
      expect(await nested.exists(), isTrue);
    },
    skip: Platform.isWindows,
  );
}
