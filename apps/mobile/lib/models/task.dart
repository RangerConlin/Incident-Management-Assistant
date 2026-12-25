import '../utils/json_parsing.dart';

/// A field task assigned to one or more teams for the current incident.
class Task {
  const Task({
    required this.id,
    required this.intId,
    required this.taskNumber,
    required this.title,
    required this.status,
    required this.priority,
    this.category,
    this.taskType,
    this.location,
    this.taskTeams = const [],
    this.activeTeamIds = const [],
  });

  final String id;
  final int? intId;
  final String taskNumber;
  final String title;
  final String status;
  final int priority;
  final String? category;
  final String? taskType;
  final String? location;
  final List<TaskTeamAssignment> taskTeams;
  final List<int> activeTeamIds;

  static const Map<int, String> priorityMap = {
    1: 'Low',
    2: 'Medium',
    3: 'High',
    4: 'Critical',
  };

  static const Map<String, int> _priorityByLabel = {
    'low': 1,
    'medium': 2,
    'high': 3,
    'critical': 4,
  };

  /// Parses `priority` from either shape the API sends: a numeric 1-4 (as
  /// used by `/operations/tasks-for-assignment`) or the resolved label
  /// string, e.g. "Medium" (as `/operations/tasks` — the endpoint this app's
  /// task list and detail screens use — returns the field exactly as
  /// stored). Parsing only the numeric shape left every task showing
  /// "Unknown" here.
  static int _parsePriority(dynamic raw) {
    final asInt = parseInt(raw);
    if (asInt != null && priorityMap.containsKey(asInt)) return asInt;
    final label = '$raw'.trim().toLowerCase();
    return _priorityByLabel[label] ?? 0;
  }

  String get priorityLabel => priorityMap[priority] ?? 'Unknown';

  String get typeLabel => taskType ?? category ?? '—';

  TaskTeamAssignment? assignmentFor(int? teamIntId) {
    if (teamIntId == null) return null;
    for (final assignment in taskTeams) {
      if (assignment.teamId == teamIntId) return assignment;
    }
    return null;
  }

  factory Task.fromJson(Map<String, dynamic> json) {
    return Task(
      id: '${json['id'] ?? json['_id'] ?? ''}',
      intId: parseInt(json['int_id']),
      taskNumber: '${json['task_id'] ?? json['int_id'] ?? json['id'] ?? '—'}',
      title: '${json['title'] ?? ''}',
      status: '${json['status'] ?? ''}',
      priority: _parsePriority(json['priority']),
      category: nullIfBlank(json['category']),
      taskType: nullIfBlank(json['task_type']),
      location: nullIfBlank(json['location']),
      taskTeams: ((json['task_teams'] as List?) ?? const [])
          .whereType<Map>()
          .map((e) => TaskTeamAssignment.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      activeTeamIds: ((json['active_team_ids'] as List?) ?? const [])
          .map(parseInt)
          .whereType<int>()
          .toList(),
    );
  }
}

class TaskTeamAssignment {
  const TaskTeamAssignment({
    required this.teamId,
    this.teamName,
    this.sortieId,
    this.timeAssigned,
    this.timeBriefed,
    this.timeEnroute,
    this.timeArrived,
    this.timeDiscovery,
    this.timeComplete,
    this.timeCleared,
  });

  final int teamId;
  final String? teamName;
  final String? sortieId;
  final DateTime? timeAssigned;
  final DateTime? timeBriefed;
  final DateTime? timeEnroute;
  final DateTime? timeArrived;
  final DateTime? timeDiscovery;
  final DateTime? timeComplete;
  final DateTime? timeCleared;

  factory TaskTeamAssignment.fromJson(Map<String, dynamic> json) {
    return TaskTeamAssignment(
      teamId: parseInt(json['team_id']) ?? -1,
      teamName: nullIfBlank(json['team_name']),
      sortieId: json['sortie_id']?.toString(),
      timeAssigned: parseDateTime(json['time_assigned']),
      timeBriefed: parseDateTime(json['time_briefed']),
      timeEnroute: parseDateTime(json['time_enroute']),
      timeArrived: parseDateTime(json['time_arrived']),
      timeDiscovery: parseDateTime(json['time_discovery']),
      timeComplete: parseDateTime(json['time_complete']),
      timeCleared: parseDateTime(json['time_cleared']),
    );
  }
}
