import React from 'react';
import ReactDOM from 'react-dom/client';
import { QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import { queryClient } from './lib/api';
import { initGUILogger } from './lib/gui-logger';
import './index.css';

// Initialize GUI browser logger to capture all console, network, error logs
initGUILogger({
  captureConsole: true,
  captureErrors: true,
  captureNetwork: true,
  captureCSP: true,
  batchSize: 10,
  batchIntervalMs: 5000,
});

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter
        future={{
          v7_startTransition: true,
          v7_relativeSplatPath: true,
        }}
      >
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);
