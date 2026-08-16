import type { PluginSummary } from '../types';

export type CategoryId = 'all' | 'images' | 'audio' | 'metadata' | 'other';

export const categoryFilters: Array<{ id: CategoryId; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'images', label: 'Images' },
  { id: 'audio', label: 'Audio' },
  { id: 'metadata', label: 'Metadata' },
];

export function formatTargets(targets: string[]) {
  return targets
    .map((target) =>
      target
        .replace('image/', '.')
        .replace('video/', '.')
        .replace('audio/', '.')
        .replace('text/plain', '.txt'),
    )
    .join(', ');
}

export function categoryForPlugin(plugin: PluginSummary): Exclude<CategoryId, 'all'> {
  const id = plugin.id.toLowerCase();
  const targets = plugin.targets.join(' ').toLowerCase();

  if (id.includes('echo') || id.includes('metadata')) return 'metadata';
  if (id.includes('audio') || targets.includes('audio/') || targets.includes('video/')) return 'audio';
  if (id.includes('image') || id.includes('rmbg') || targets.includes('image/')) return 'images';
  if (targets.includes('text/')) return 'metadata';
  return 'other';
}

export function categoryLabel(category: Exclude<CategoryId, 'all'>) {
  if (category === 'images') return 'Image tools';
  if (category === 'audio') return 'Audio';
  if (category === 'metadata') return 'Metadata';
  return 'Other tools';
}

export function pluginStatusLabel(plugin: PluginSummary) {
  if (plugin.registered) return 'Enabled';
  if (plugin.environmentState === 'missing') return 'Setup on first run';
  if (plugin.environmentState === 'setupPending') return 'Setup pending';
  return 'Not enabled';
}

export function environmentLabel(plugin: PluginSummary) {
  if (plugin.environmentType === 'system') return 'Ready locally';
  if (plugin.environmentState === 'ready') return 'Ready locally';
  if (plugin.environmentState === 'setupPending') return 'Setup pending';
  if (plugin.environmentState === 'missing') return 'Setup on first run';
  return 'Unknown state';
}
