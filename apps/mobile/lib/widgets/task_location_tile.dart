import 'package:flutter/material.dart';

import '../utils/external_navigation.dart';

/// The task's free-text location field, shown verbatim — this app has no
/// structured coordinates/access-route/staging-area fields to split it
/// into, so it is deliberately displayed as-is. Styled prominently since
/// it's the most important piece of task info for the field team. Tapping
/// it opens the device's navigation app with the location as a search
/// query, since there are no coordinates to hand off directly.
class TaskLocationTile extends StatelessWidget {
  const TaskLocationTile({super.key, required this.location});

  final String? location;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final hasLocation = location != null && location!.trim().isNotEmpty;
    return Container(
      margin: const EdgeInsets.fromLTRB(12, 0, 12, 6),
      decoration: BoxDecoration(
        color: theme.colorScheme.primaryContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          onTap: hasLocation
              ? () => launchNavigationQuery(context, location!)
              : null,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.place,
                  size: 24,
                  color: theme.colorScheme.onPrimaryContainer,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    hasLocation ? location! : 'No location provided',
                    style: theme.textTheme.titleMedium?.copyWith(
                      color: theme.colorScheme.onPrimaryContainer,
                      fontWeight: FontWeight.w700,
                      fontStyle: hasLocation
                          ? FontStyle.normal
                          : FontStyle.italic,
                    ),
                  ),
                ),
                if (hasLocation)
                  Icon(
                    Icons.directions_outlined,
                    size: 20,
                    color: theme.colorScheme.onPrimaryContainer,
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
