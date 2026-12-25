import '../utils/json_parsing.dart';

/// A single task narrative log entry (`GET/POST .../incidents/{id}/narratives`).
///
/// The backend document has no category/entry-type field today — only a
/// `critical` flag — so any category shown in the UI is a client-side
/// presentation heuristic, not stored data (see `narrative_category.dart`).
class NarrativeEntry {
  const NarrativeEntry({
    required this.id,
    required this.taskId,
    required this.timestamp,
    required this.narrative,
    required this.enteredBy,
    this.teamNum,
    this.critical = false,
  });

  final String id;
  final int taskId;
  final DateTime timestamp;
  final String narrative;
  final String enteredBy;
  final String? teamNum;
  final bool critical;

  factory NarrativeEntry.fromJson(Map<String, dynamic> json) {
    // `entered_by` is the raw person_record id; the API resolves it to a
    // name in `entered_by_display` (see task_narratives.py's
    // `_attach_entered_by_display`). Fall back to the raw id only if the
    // server couldn't resolve a name.
    final displayName = nullIfBlank(json['entered_by_display']);
    return NarrativeEntry(
      id: '${json['id'] ?? json['_id'] ?? ''}',
      taskId: parseInt(json['task_id']) ?? -1,
      timestamp: parseDateTime(json['timestamp']) ?? DateTime.fromMillisecondsSinceEpoch(0),
      narrative: '${json['narrative'] ?? ''}',
      enteredBy: displayName ?? '${json['entered_by'] ?? ''}',
      teamNum: nullIfBlank(json['team_num']),
      critical: parseIntBool(json['critical']),
    );
  }
}
