import 'package:flutter/material.dart';

import '../models/home_nav_args.dart';
import '../services/sarapp_api_client.dart';
import '../widgets/app_drawer.dart';

/// Field resources reference library viewer: SOPs, training guides, maps —
/// backed by `GET /api/master/reference-library/documents`, a master-level
/// catalog shared across all incidents.
class ReferenceLibraryScreen extends StatefulWidget {
  const ReferenceLibraryScreen({super.key, required this.args, this.apiClient});

  final HomeNavArgs args;
  final SarAppApiClient? apiClient;

  @override
  State<ReferenceLibraryScreen> createState() => _ReferenceLibraryScreenState();
}

class _ReferenceLibraryScreenState extends State<ReferenceLibraryScreen> {
  late final SarAppApiClient _apiClient = widget.apiClient ?? SarAppApiClient();
  late final bool _ownsApiClient = widget.apiClient == null;

  List<Map<String, dynamic>> _documents = const [];
  bool _loading = true;
  String? _error;
  String _query = '';
  String _categoryFilter = 'All';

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
      final rows = await _apiClient.fetchReferenceDocuments();
      if (!mounted) return;
      setState(() {
        _documents = rows
            .whereType<Map>()
            .map((row) => Map<String, dynamic>.from(row))
            .toList();
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Unable to load the reference library.';
        _loading = false;
      });
    }
  }

  List<String> get _categories {
    final found = _documents
        .map((doc) => '${doc['category'] ?? ''}'.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList()
      ..sort();
    return ['All', ...found];
  }

  List<Map<String, dynamic>> get _filtered {
    final query = _query.trim().toLowerCase();
    return _documents.where((doc) {
      if (_categoryFilter != 'All' &&
          '${doc['category'] ?? ''}'.trim() != _categoryFilter) {
        return false;
      }
      if (query.isEmpty) return true;
      final haystack = [
        doc['title'],
        doc['description'],
        doc['agency'],
        doc['jurisdiction'],
        ...((doc['tags'] is List) ? doc['tags'] as List : const []),
      ].map((v) => '$v'.toLowerCase()).join(' ');
      return haystack.contains(query);
    }).toList();
  }

  void _showDetail(Map<String, dynamic> doc) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) => _ReferenceDocDetailSheet(doc: doc),
    );
  }

  @override
  Widget build(BuildContext context) {
    final results = _filtered;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Reference Library'),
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
              child: Column(
                children: [
                  if (_error != null)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                      child: Card(
                        color: Theme.of(context).colorScheme.errorContainer,
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Text(_error!),
                        ),
                      ),
                    ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
                    child: TextField(
                      decoration: const InputDecoration(
                        prefixIcon: Icon(Icons.search),
                        hintText: 'Search title, agency, or tags',
                        border: OutlineInputBorder(),
                        isDense: true,
                      ),
                      onChanged: (value) => setState(() => _query = value),
                    ),
                  ),
                  SizedBox(
                    height: 40,
                    child: ListView(
                      scrollDirection: Axis.horizontal,
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      children: [
                        for (final category in _categories)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: ChoiceChip(
                              label: Text(category),
                              selected: _categoryFilter == category,
                              onSelected: (_) =>
                                  setState(() => _categoryFilter = category),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 4),
                  Expanded(
                    child: results.isEmpty
                        ? ListView(
                            children: const [
                              Padding(
                                padding: EdgeInsets.all(32),
                                child: Text(
                                  'No reference documents match this search.',
                                  textAlign: TextAlign.center,
                                ),
                              ),
                            ],
                          )
                        : ListView.separated(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 12),
                            itemCount: results.length,
                            separatorBuilder: (_, _) =>
                                const Divider(height: 1),
                            itemBuilder: (context, index) {
                              final doc = results[index];
                              final subtitleParts = [
                                '${doc['category'] ?? ''}',
                                '${doc['agency'] ?? ''}',
                              ].where((v) => v.trim().isNotEmpty).join(' • ');
                              return ListTile(
                                leading: const Icon(Icons.description_outlined),
                                title: Text('${doc['title'] ?? 'Untitled document'}'),
                                subtitle: subtitleParts.isEmpty
                                    ? null
                                    : Text(subtitleParts),
                                trailing: const Icon(Icons.chevron_right),
                                onTap: () => _showDetail(doc),
                              );
                            },
                          ),
                  ),
                ],
              ),
            ),
    );
  }
}

/// Full metadata for a reference document. The library has no file-download
/// endpoint yet (documents are stored as a path on the server's local disk,
/// not served over HTTP), so this shows everything the catalog knows about
/// the document rather than opening its content.
class _ReferenceDocDetailSheet extends StatelessWidget {
  const _ReferenceDocDetailSheet({required this.doc});

  final Map<String, dynamic> doc;

  static String _text(dynamic value) => '${value ?? ''}'.trim();

  static List<String> _stringList(dynamic value) {
    if (value is! List) return const [];
    return value.map((e) => '$e'.trim()).where((e) => e.isNotEmpty).toList();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final title = _text(doc['title']);
    final category = _text(doc['category']);
    final subcategory = _text(doc['subcategory']);
    final description = _text(doc['description']);
    final agency = _text(doc['agency']);
    final jurisdiction = _text(doc['jurisdiction']);
    final version = _text(doc['version']);
    final fileExt = _text(doc['file_ext']);
    final tags = _stringList(doc['tags']);

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                title.isEmpty ? 'Untitled document' : title,
                style: theme.textTheme.titleLarge,
              ),
              if (category.isNotEmpty || subcategory.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(
                  [category, subcategory].where((v) => v.isNotEmpty).join(' · '),
                  style: theme.textTheme.labelLarge?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
              if (description.isNotEmpty) ...[
                const SizedBox(height: 14),
                Text(description),
              ],
              if (agency.isNotEmpty) ...[
                const SizedBox(height: 10),
                _DetailRow(label: 'Agency', value: agency),
              ],
              if (jurisdiction.isNotEmpty) ...[
                const SizedBox(height: 6),
                _DetailRow(label: 'Jurisdiction', value: jurisdiction),
              ],
              if (version.isNotEmpty) ...[
                const SizedBox(height: 6),
                _DetailRow(label: 'Version', value: version),
              ],
              if (fileExt.isNotEmpty) ...[
                const SizedBox(height: 6),
                _DetailRow(label: 'File type', value: fileExt.toUpperCase()),
              ],
              if (tags.isNotEmpty) ...[
                const SizedBox(height: 14),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final tag in tags) Chip(label: Text(tag)),
                  ],
                ),
              ],
              const SizedBox(height: 14),
              Text(
                'Opening this document from the mobile app is not available yet.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 96,
          child: Text(
            label,
            style: theme.textTheme.labelLarge?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
        ),
        Expanded(child: Text(value)),
      ],
    );
  }
}
