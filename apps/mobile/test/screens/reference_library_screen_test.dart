import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ics_mobile_app/models/home_nav_args.dart';
import 'package:ics_mobile_app/screens/reference_library_screen.dart';
import 'package:ics_mobile_app/services/sarapp_api_client.dart';

const _args = HomeNavArgs(
  incidentId: 'INC-1',
  incidentName: 'Search',
  teamId: '4',
  teamName: 'Team 4',
  session: {'person_id': 'P-7'},
);

SarAppApiClient _client(List<dynamic> documents) => SarAppApiClient(
  httpClient: MockClient((request) async {
    if (request.url.path.endsWith('/reference-library/documents')) {
      return http.Response(jsonEncode(documents), 200);
    }
    return http.Response('not found', 404);
  }),
  baseUrl: 'https://test.local',
);

void main() {
  testWidgets('loads real reference documents, not sample/preview data', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ReferenceLibraryScreen(
          args: _args,
          apiClient: _client([
            {
              'title': 'Live Hazmat SOP',
              'category': 'SOP',
              'agency': 'County Fire',
              'description': 'Procedures for hazardous materials response.',
              'tags': ['hazmat', 'sop'],
            },
          ]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Live Hazmat SOP'), findsOneWidget);
    expect(find.textContaining('Preview data'), findsNothing);
    expect(find.text('SAR Field Operations Guide'), findsNothing);
  });

  testWidgets('tapping a document shows its full metadata', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ReferenceLibraryScreen(
          args: _args,
          apiClient: _client([
            {
              'title': 'Live Hazmat SOP',
              'category': 'SOP',
              'agency': 'County Fire',
              'jurisdiction': 'County',
              'description': 'Procedures for hazardous materials response.',
              'tags': ['hazmat', 'sop'],
            },
          ]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Live Hazmat SOP'));
    await tester.pumpAndSettle();

    expect(
      find.text('Procedures for hazardous materials response.'),
      findsOneWidget,
    );
    expect(find.text('County Fire'), findsOneWidget);
    expect(find.text('County'), findsOneWidget);
    expect(find.text('hazmat'), findsOneWidget);
  });

  testWidgets('filters by search text', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ReferenceLibraryScreen(
          args: _args,
          apiClient: _client([
            {'title': 'Hazmat SOP', 'category': 'SOP'},
            {'title': 'Radio Protocol', 'category': 'SOP'},
          ]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Hazmat SOP'), findsOneWidget);
    expect(find.text('Radio Protocol'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'radio');
    await tester.pumpAndSettle();

    expect(find.text('Hazmat SOP'), findsNothing);
    expect(find.text('Radio Protocol'), findsOneWidget);
  });
}
