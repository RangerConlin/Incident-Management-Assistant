import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ics_mobile_app/models/home_nav_args.dart';
import 'package:ics_mobile_app/screens/navigation_tools_screen.dart';
import 'package:ics_mobile_app/services/sarapp_api_client.dart';

SarAppApiClient _client({
  Map<String, dynamic> profile = const {},
  List<dynamic> facilities = const [],
  List<dynamic> teamLocations = const [],
}) => SarAppApiClient(
  httpClient: MockClient((request) async {
    final path = request.url.path;
    if (path.endsWith('/profile')) {
      return http.Response(jsonEncode(profile), 200);
    }
    if (path.endsWith('/facilities')) {
      return http.Response(jsonEncode(facilities), 200);
    }
    if (path.endsWith('/team-locations')) {
      return http.Response(jsonEncode(teamLocations), 200);
    }
    return http.Response('not found', 404);
  }),
  baseUrl: 'https://test.local',
);

void main() {
  testWidgets('shows live ICP, team, and facility targets, not samples', (
    tester,
  ) async {
    const args = HomeNavArgs(
      incidentId: 'INC-1',
      incidentName: 'Search',
      teamId: '4',
      teamName: 'Team 4',
      session: {'person_id': 'P-7'},
    );

    await tester.pumpWidget(
      MaterialApp(
        home: NavigationToolsScreen(
          args: args,
          apiClient: _client(
            profile: {'latitude': 38.95, 'longitude': -106.75},
            facilities: [
              {
                'name': 'Staging Area 1',
                'facility_type': 'staging_area',
                'latitude': 38.90,
                'longitude': -106.77,
              },
              {
                'name': 'No Coordinates Yet',
                'facility_type': 'other',
                'latitude': null,
                'longitude': null,
              },
            ],
            teamLocations: [
              {
                'team_id': '4',
                'team_name': 'GT-4 Alpha',
                'current_location_lat': 38.91,
                'current_location_lon': -106.76,
              },
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Incident Command Post'), findsOneWidget);
    expect(find.text('GT-4 Alpha'), findsOneWidget);
    expect(find.text('Staging Area 1'), findsOneWidget);
    expect(find.text('No Coordinates Yet'), findsNothing);
    expect(find.textContaining('Preview data'), findsNothing);
    expect(find.text('My Team (GT-4 Alpha)'), findsNothing);
  });

  testWidgets('shows an empty state when nothing has coordinates yet', (
    tester,
  ) async {
    const args = HomeNavArgs(
      incidentId: 'INC-1',
      incidentName: 'Search',
      teamId: '',
      teamName: '',
      session: {'person_id': 'P-7'},
    );

    await tester.pumpWidget(
      MaterialApp(home: NavigationToolsScreen(args: args, apiClient: _client())),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('No navigation targets'), findsOneWidget);
  });
}
