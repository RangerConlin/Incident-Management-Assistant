import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

/// Opens the device's external navigation/maps app for a free-text location
/// query (e.g. a task's `location` field, which has no structured
/// coordinates). Tries the `geo:` intent first, then falls back to a Google
/// Maps search URL, matching the pattern already used for coordinate-based
/// navigation in `MapScreen`.
Future<void> launchNavigationQuery(BuildContext context, String query) async {
  final encoded = Uri.encodeComponent(query);
  final geoUri = Uri.parse('geo:0,0?q=$encoded');
  final webUri = Uri.parse(
    'https://www.google.com/maps/search/?api=1&query=$encoded',
  );

  if (await canLaunchUrl(geoUri)) {
    await launchUrl(geoUri, mode: LaunchMode.externalApplication);
    return;
  }
  if (await canLaunchUrl(webUri)) {
    await launchUrl(webUri, mode: LaunchMode.externalApplication);
    return;
  }
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(content: Text('No navigation app is available.')),
  );
}

/// Opens the device's external navigation/maps app for a known
/// latitude/longitude, matching the pattern already used in `MapScreen`.
Future<void> launchNavigationToCoordinates(
  BuildContext context,
  double latitude,
  double longitude,
  String label,
) async {
  final encodedLabel = Uri.encodeComponent(label);
  final geoUri = Uri.parse(
    'geo:$latitude,$longitude?q=$latitude,$longitude($encodedLabel)',
  );
  final webUri = Uri.parse(
    'https://www.google.com/maps/search/?api=1&query=$latitude,$longitude',
  );

  if (await canLaunchUrl(geoUri)) {
    await launchUrl(geoUri, mode: LaunchMode.externalApplication);
    return;
  }
  if (await canLaunchUrl(webUri)) {
    await launchUrl(webUri, mode: LaunchMode.externalApplication);
    return;
  }
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(content: Text('No navigation app is available.')),
  );
}
