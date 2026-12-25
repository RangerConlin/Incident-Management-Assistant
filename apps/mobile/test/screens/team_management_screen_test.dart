import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ics_mobile_app/models/home_nav_args.dart';
import 'package:ics_mobile_app/screens/team_management_screen.dart';
import 'package:ics_mobile_app/services/sarapp_api_client.dart';

SarAppApiClient _client(Future<http.Response> Function(http.Request) handler) =>
    SarAppApiClient(
      httpClient: MockClient(handler),
      baseUrl: 'https://test.local',
    );

void main() {
  testWidgets(
    'staff with no team assignment sees an empty state, not a raw error',
    (tester) async {
      var calledApi = false;
      const args = HomeNavArgs(
        incidentId: 'INC-1',
        incidentName: 'Search',
        teamId: '',
        teamName: '',
        session: {'person_id': 'P-7'},
      );

      await tester.pumpWidget(
        MaterialApp(
          home: TeamManagementScreen(
            args: args,
            apiClient: _client((request) async {
              calledApi = true;
              return http.Response('not found', 404);
            }),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('No team assigned yet'), findsOneWidget);
      expect(find.textContaining('Unable to find team'), findsNothing);
      expect(find.byType(TabBar), findsNothing);
      expect(calledApi, isFalse);
    },
  );

  testWidgets(
    'command staff with no field team sees the org chart instead',
    (tester) async {
      const args = HomeNavArgs(
        incidentId: 'INC-1',
        incidentName: 'Search',
        teamId: '',
        teamName: '',
        session: {'person_record': 42},
        staffAssignments: [
          {'position_id': 1, 'title': 'Operations Section Chief'},
        ],
      );

      final client = _client((request) async {
        final path = request.url.path;
        if (path.endsWith('/org/positions')) {
          return http.Response(
            jsonEncode([
              {'position_id': 1, 'title': 'Operations Section Chief'},
              {'position_id': 2, 'title': 'Safety Officer'},
              {'position_id': 3, 'title': 'Liaison Officer'},
            ]),
            200,
          );
        }
        if (path.endsWith('/org/assignments')) {
          return http.Response(
            jsonEncode([
              {
                'position_id': 1,
                'person_record': 42,
                'person_name': 'Capt Jane Smith',
                'assignment_type': 'primary',
              },
              {
                'position_id': 2,
                'person_record': 7,
                'person_name': 'Lt Sam Lee',
                'assignment_type': 'primary',
              },
            ]),
            200,
          );
        }
        return http.Response('not found', 404);
      });

      await tester.pumpWidget(
        MaterialApp(home: TeamManagementScreen(args: args, apiClient: client)),
      );
      await tester.pumpAndSettle();

      expect(find.text('Command Staff'), findsOneWidget);
      expect(find.text('Operations Section Chief'), findsOneWidget);
      expect(find.text('Capt Jane Smith'), findsOneWidget);
      expect(find.text('Safety Officer'), findsOneWidget);
      expect(find.text('Lt Sam Lee'), findsOneWidget);
      // Liaison Officer has no active assignment, so it's left out.
      expect(find.text('Liaison Officer'), findsNothing);
      expect(find.text('No team assigned yet'), findsNothing);
    },
  );
}
