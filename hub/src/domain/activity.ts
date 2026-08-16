import type { PluginSummary } from '../types';

export type ActivityItem = {
  id: string;
  kind: 'operation' | 'run';
  title: string;
  message: string;
  details: string[];
  tone: 'info' | 'success' | 'error';
  pluginId?: string;
  outputPath?: string | null;
};

export type RecentRow = {
  file: string;
  status: 'Completed' | 'Failed' | 'Needs review';
  output: string;
};

export function nowLabel() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function basename(path: string) {
  const parts = path.split(/[\\/]/).filter(Boolean);
  return parts[parts.length - 1] ?? path;
}

export function recentRowsForPlugin(plugin: PluginSummary, activity: ActivityItem[]): RecentRow[] {
  const fromActivity = activity
    .filter((item) => item.pluginId === plugin.id && item.kind === 'run')
    .slice(0, 2)
    .map((item) => {
      const inputPath = item.details.find((detail) => detail !== item.outputPath && /[\\/]/.test(detail));
      return {
        file: inputPath ? basename(inputPath) : item.title.replace(/^\[[^\]]+\]\s*/, ''),
        status: item.tone === 'error' ? 'Failed' as const : 'Completed' as const,
        output: item.outputPath ?? item.message,
      };
    });

  if (fromActivity.length > 0) return fromActivity;

  if (plugin.lastError) {
    return [{ file: plugin.name, status: 'Needs review', output: plugin.lastError }];
  }

  if (plugin.lastOutputPath) {
    return [{ file: plugin.name, status: 'Completed', output: plugin.lastOutputPath }];
  }

  return [];
}
