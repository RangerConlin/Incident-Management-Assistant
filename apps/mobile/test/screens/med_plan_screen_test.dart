import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ics_mobile_app/models/home_nav_args.dart';
import 'package:ics_mobile_app/screens/med_plan_screen.dart';
import 'package:ics_mobile_app/services/sarapp_api_client.dart';

const _args = HomeNavArgs(
  incidentId: 'INC-1',
  incidentName: 'Search',
  teamId: '4',
  teamName: 'Team 4',
  session: {'person_id': 'P-7'},
);

SarAppApiClient _client({
  List<dynamic> hospitals = const [],
  String proceduresContent = '',
  Map<String, dynamic> signatures = const {},
}) {
  final mock = MockClient((request) async {
    final path = request.url.path;
    if (path.endsWith('/op-periods')) {
      return http.Response(jsonEncode([1]), 200);
    }
    if (path.endsWith('/hospitals')) {
      return http.Response(jsonEncode(hospitals), 200);
    }
    if (path.endsWith('/procedures')) {
      return http.Response(
        jsonEncode({'content': proceduresContent}),
        200,
      );
    }
    if (path.endsWith('/signatures')) {
      return http.Response(jsonEncode(signatures), 200);
    }
    if (path.contains('/medical/ics206/')) {
      return http.Response(jsonEncode([]), 200);
    }
    return http.Response('not found', 404);
  });
  return SarAppApiClient(httpClient: mock, baseUrl: 'https://test.local');
}

void main() {
  testWidgets(
    'an approved plan with no substantive content shows an explanatory notice',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: MedPlanScreen(
            args: _args,
            apiClient: _client(
              signatures: {
                'prepared_by': 'Med Lead',
                'approved_by': 'Safety Officer',
                'date': '2026-12-24',
              },
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.textContaining('no aid stations, hospitals, or procedures'),
        findsOneWidget,
      );
      expect(find.text('Approved By'), findsOneWidget);
      expect(find.text('Safety Officer'), findsOneWidget);
    },
  );

  testWidgets('a plan with real content does not show the notice', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: MedPlanScreen(
          args: _args,
          apiClient: _client(
            hospitals: [
              {'name': 'General Hospital', 'phone': '555-0100'},
            ],
            proceduresContent: 'Call ICP before transport.',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.textContaining('no aid stations, hospitals, or procedures'),
      findsNothing,
    );
    expect(find.text('General Hospital'), findsOneWidget);
    expect(find.text('Call ICP before transport.'), findsOneWidget);
  });
}
