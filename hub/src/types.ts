export type PluginSummary = {
  id: string;
  name: string;
  version: string;
  description?: string | null;
  environmentType: string;
  environmentState: 'ready' | 'missing' | 'setupPending' | 'unknown';
  registered: boolean;
  contextMenuLabel: string;
  targets: string[];
  path: string;
  hasGui: boolean;
  lastRunAt?: string | null;
  lastOutputPath?: string | null;
  lastError?: string | null;
};

export type OperationResult = {
  title: string;
  message: string;
  details: string[];
};

export type HubContext = {
  pluginsRoot: string;
  cliPath: string;
  pluginCount: number;
};

export type OverlayPayload = {
  phase: 'starting' | 'running' | 'success' | 'error';
  pluginId: string;
  filePath: string;
  progress: number;
  status: string;
  detail?: string | null;
  outputPath?: string | null;
};
