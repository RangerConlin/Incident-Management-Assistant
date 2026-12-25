import 'package:flutter/material.dart';

import '../models/home_nav_args.dart';
import '../models/team_location.dart';
import '../services/sarapp_api_client.dart';
import '../utils/external_navigation.dart';
import '../widgets/app_drawer.dart';

class _NavTarget {
  const _NavTarget({
    required this.label,
    required this.category,
    required this.latitude,
    required this.longitude,
    this.isMine = false,
  });

  final String label;
  final String category;
  final double latitude;
  final double longitude;
  final bool isMine;

  String get coordinates =>
      '${latitude.toStringAsFixed(5)}, ${longitude.toStringAsFixed(5)}';
}

/// Quick GPS coordinate access to the incident command post, named
/// facilities, and currently reporting teams — backed by the incident
/// profile, facilities, and team-locations endpoints already used
/// elsewhere in the app (`MapScreen`, `MedicalPlanScreen`'s ICP lookup).
class NavigationToolsScreen extends StatefulWidget {
  const NavigationToolsScreen({super.key, required this.args, this.apiClient});

  final HomeNavArgs args;
  final SarAppApiClient? apiClient;

  @override
  State<NavigationToolsScreen> createState() => _NavigationToolsScreenState();
}

class _NavigationToolsScreenState extends State<NavigationToolsScreen> {
  late final SarAppApiClient _apiClient = widget.apiClient ?? SarAppApiClient();
  late final bool _ownsApiClient = widget.apiClient == null;

  List<_NavTarget> _targets = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    if (_ownsApiClient) _apiClient.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        _apiClient.fetchIncidentProfile(widget.args.incidentId),
        _apiClient.fetchFacilities(widget.args.incidentId),
        _apiClient.fetchTeamLocations(widget.args.incidentId),
      ]);
      if (!mounted) return;
      final profile = results[0] as Map<String, dynamic>;
      final facilities = (results[1] as List<dynamic>)
          .whereType<Map>()
          .map((row) => Map<String, dynamic>.from(row))
          .toList();
      final teamLocations = results[2] as List<TeamLocation>;

      final targets = <_NavTarget>[];
      final icpLat = _asDouble(profile['latitude']);
      final icpLon = _asDouble(profile['longitude']);
      if (icpLat != null && icpLon != null) {
        targets.add(
          _NavTarget(
            label: 'Incident Command Post',
            category: 'ICP',
            latitude: icpLat,
            longitude: icpLon,
          ),
        );
      }
      for (final location in teamLocations) {
        targets.add(
          _NavTarget(
            label: location.displayName,
            category: 'Team',
            latitude: location.latitude,
            longitude: location.longitude,
            isMine:
                widget.args.teamId.isNotEmpty &&
                location.teamId == widget.args.teamId,
          ),
        );
      }
      for (final facility in facilities) {
        final lat = _asDouble(facility['latitude']);
        final lon = _asDouble(facility['longitude']);
        if (lat == null || lon == null) continue;
        targets.add(
          _NavTarget(
            label: '${facility['name'] ?? 'Facility'}',
            category: _facilityTypeLabel('${facility['facility_type'] ?? ''}'),
            latitude: lat,
            longitude: lon,
          ),
        );
      }

      setState(() {
        _targets = targets;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Unable to load navigation targets.';
        _loading = false;
      });
    }
  }

  static double? _asDouble(dynamic value) {
    if (value == null) return null;
    if (value is num) return value.toDouble();
    return double.tryParse('$value');
  }

  static String _facilityTypeLabel(String raw) {
    if (raw.trim().isEmpty) return 'Facility';
    return raw
        .split('_')
        .where((part) => part.isNotEmpty)
        .map((part) => part[0].toUpperCase() + part.substring(1))
        .join(' ');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Navigation Tools'),
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      drawer: AppDrawer(args: widget.args),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _error != null
                  ? ListView(
                      children: [
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Card(
                            color: Theme.of(context).colorScheme.errorContainer,
                            child: Padding(
                              padding: const EdgeInsets.all(12),
                              child: Text(_error!),
                            ),
                          ),
                        ),
                      ],
                    )
                  : _targets.isEmpty
                  ? ListView(
                      children: const [
                        Padding(
                          padding: EdgeInsets.all(32),
                          child: Text(
                            'No navigation targets are available yet for '
                            'this incident — the ICP, team locations, and '
                            'facilities all need coordinates set first.',
                            textAlign: TextAlign.center,
                          ),
                        ),
                      ],
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.all(12),
                      itemCount: _targets.length,
                      separatorBuilder: (_, _) => const Divider(height: 1),
                      itemBuilder: (context, index) {
                        final target = _targets[index];
                        return ListTile(
                          tileColor: target.isMine
                              ? Theme.of(context).colorScheme.primaryContainer
                              : null,
                          leading: const Icon(Icons.near_me_outlined),
                          title: Text(target.label),
                          subtitle: Text(
                            '${target.category} • ${target.coordinates}',
                          ),
                          trailing: IconButton(
                            icon: const Icon(Icons.map_outlined),
                            tooltip: 'Open in map app',
                            onPressed: () => launchNavigationToCoordinates(
                              context,
                              target.latitude,
                              target.longitude,
                              target.label,
                            ),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
