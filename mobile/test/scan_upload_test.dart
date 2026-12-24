import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:scan_shield/core/scan_upload.dart';

final class Fixture extends PlatformFile {
  Fixture(String source, [this.lengthHint]) : uri = Uri.parse(source);
  @override
  final Uri uri;
  final int? lengthHint;
  bool read = false;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);

  @override
  int? lengthSync() => lengthHint;

  @override
  Stream<Uint8List> readAsByteStream() async* {
    read = true;
    yield Uint8List.fromList([1, 2]);
    yield Uint8List.fromList([3]);
  }
}

void main() {
  test(
    'local picker accepts exactly the byte limit without a size hint',
    () async {
      expect(await readScanUpload(Fixture('content://picker/item'), 3), [
        1,
        2,
        3,
      ]);
    },
  );
  test('underreported size cannot bypass the streaming limit', () async {
    await expectLater(
      readScanUpload(Fixture('file:///example.wav', 1), 2),
      throwsStateError,
    );
  });
  test('remote or oversized selections are rejected before reading', () async {
    for (final file in [
      Fixture('https://example.invalid/data'),
      Fixture('file://remote/item'),
      Fixture('file:///example.eml', 4),
    ]) {
      await expectLater(readScanUpload(file, 3), throwsStateError);
      expect(file.read, isFalse);
    }
  });
}
