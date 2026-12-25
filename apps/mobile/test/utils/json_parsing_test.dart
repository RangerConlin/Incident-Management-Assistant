import 'package:flutter_test/flutter_test.dart';
import 'package:ics_mobile_app/utils/json_parsing.dart';

void main() {
  group('nullIfBlank', () {
    test('returns null for null, empty, and whitespace-only values', () {
      expect(nullIfBlank(null), isNull);
      expect(nullIfBlank(''), isNull);
      expect(nullIfBlank('   '), isNull);
    });

    test('trims and returns a non-blank string', () {
      expect(nullIfBlank('  Alice  '), 'Alice');
    });

    test('stringifies a non-string value instead of crashing', () {
      // Some API fields are typed inconsistently across endpoints (e.g. a
      // numeric team number from one router, a string from another) — this
      // must coerce rather than throw a cast error.
      expect(nullIfBlank(42), '42');
      expect(nullIfBlank(0), '0');
    });
  });

  group('parseInt', () {
    test('parses ints, nums, and numeric strings', () {
      expect(parseInt(null), isNull);
      expect(parseInt(5), 5);
      expect(parseInt(5.9), 5);
      expect(parseInt('7'), 7);
      expect(parseInt('not a number'), isNull);
    });
  });

  group('parseIntBool', () {
    test('treats 1/true/non-zero as true', () {
      expect(parseIntBool(null), isFalse);
      expect(parseIntBool(true), isTrue);
      expect(parseIntBool(1), isTrue);
      expect(parseIntBool(0), isFalse);
      expect(parseIntBool('1'), isTrue);
      expect(parseIntBool('true'), isTrue);
      expect(parseIntBool('0'), isFalse);
    });
  });

  group('parseDateTime', () {
    test('parses an ISO string and rejects blank/invalid values', () {
      expect(parseDateTime(null), isNull);
      expect(parseDateTime(''), isNull);
      expect(parseDateTime('not a date'), isNull);
      expect(parseDateTime('2026-01-02T03:04:05Z'), isNotNull);
    });
  });
}
