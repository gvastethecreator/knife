import React, { lazy, Suspense } from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import { getWindowLabel, isTauriRuntime, overlayWindowLabel } from './lib/runtime';

const browserOverlayPreview = !isTauriRuntime()
  && new URLSearchParams(window.location.search).get('window') === overlayWindowLabel;
const RootView = lazy(() =>
  getWindowLabel() === overlayWindowLabel || browserOverlayPreview
    ? import('./views/OverlayToast')
    : import('./App'),
);

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Suspense fallback={null}>
      <RootView />
    </Suspense>
  </React.StrictMode>,
);
