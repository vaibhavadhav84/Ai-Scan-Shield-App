import 'dart:io';

import 'package:path/path.dart' as path;

/// Run before the first screen mounts. A killed process cannot run dispose().
Future<void> purgeInterruptedRecordings(Directory cache) async {
  final recording = RegExp(r'^scan-shield-[0-9]{13}\.wav$');
  await for (final entry in cache.list(followLinks: false)) {
    if (entry is File && recording.hasMatch(path.basename(entry.path))) {
      try {
        await entry.delete();
      } on PathNotFoundException {
        // The OS can evict cache files while we enumerate them.
      }
    }
  }
}
