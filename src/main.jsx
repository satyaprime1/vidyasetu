import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { ThemeProvider } from './context/ThemeContext';
import { registerServiceWorker } from './offline/registerServiceWorker';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ThemeProvider>
      <App />
    </ThemeProvider>
  </React.StrictMode>
);

registerServiceWorker({
  onReady: () => {
    window.dispatchEvent(new CustomEvent('vs:sw-ready'));
  },
  onUpdate: (registration) => {
    window.dispatchEvent(new CustomEvent('vs:sw-update', { detail: { registration } }));
  },
});
