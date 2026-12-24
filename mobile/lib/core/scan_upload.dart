import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';

/// Bound actual bytes even when the picker cannot report a reliable size.
Future<Uint8List> readScanUpload(PlatformFile file, int limit) async {
  final uri = file.uri;
  if (!{'file', 'content', 'blob'}.contains(uri.scheme) ||
      (uri.scheme == 'file' &&
          uri.host.isNotEmpty &&
          uri.host != 'localhost')) {
    throw StateError('Choose a local file');
  }
  if ((file.lengthSync() ?? 0) > limit) throw StateError('File too large');
  final bytes = BytesBuilder();
  await for (final chunk in file.readAsByteStream()) {
    if (chunk.length > limit - bytes.length) throw StateError('File too large');
    bytes.add(chunk);
  }
  return bytes.takeBytes();
}
