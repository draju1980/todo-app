import type { AppProps } from 'next/app';
import { useEffect } from 'react';
import '../styles/globals.css';

export default function App({ Component, pageProps }: AppProps) {
  useEffect(() => {
    // Register service worker for PWA support
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').then((registration) => {
        console.log('Service Worker registered:', registration);
      }).catch((err) => {
        console.log('Service Worker registration failed:', err);
      });
    }

    // Check for viewport issues on iOS
    const viewport = document.querySelector('meta[name="viewport"]');
    if (viewport) {
      // Prevent iOS from zooming on input focus
      let scale = 1;
      document.addEventListener('touchstart', function (event) {
        if (event.touches.length > 1) {
          event.preventDefault();
        }
      }, false);
    }

    // Prevent body scroll on mobile
    const preventScroll = (e: Event) => {
      if ((e.target as HTMLElement).closest('input, textarea, [contenteditable]')) {
        return;
      }
    };

    document.addEventListener('touchmove', preventScroll, false);

    return () => {
      document.removeEventListener('touchmove', preventScroll, false);
    };
  }, []);

  return <Component {...pageProps} />;
}
