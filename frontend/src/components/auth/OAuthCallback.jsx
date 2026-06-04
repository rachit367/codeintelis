import React, { useEffect, useState } from 'react';
import { exchangeGoogleCode, exchangeGithubCode } from '../../services/api';
import Spinner from '@/components/ui/spinner';
import { Button } from '@/components/ui/button';

export default function OAuthCallback({ onAuth }) {
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    const state = params.get('state');
    const provider = localStorage.getItem('oauth_provider');
    const savedState = localStorage.getItem('oauth_state');

    localStorage.removeItem('oauth_state');
    localStorage.removeItem('oauth_provider');

    if (!code) {
      setError('No authorization code received');
      setLoading(false);
      return;
    }

    const exchangeState = savedState || state;
    const exchange =
      provider === 'github' ? exchangeGithubCode : exchangeGoogleCode;

    exchange(code, exchangeState)
      .then((data) => {
        localStorage.setItem('token', data.access_token);
        if (data.refresh_token)
          localStorage.setItem('refresh_token', data.refresh_token);
        window.history.replaceState({}, '', '/');
        setTimeout(() => onAuth(), 50);
      })
      .catch((err) => {
        setError(err.message || 'OAuth authentication failed');
        setLoading(false);
      });
  }, [onAuth]);

  return (
    <div className="bg-background flex min-h-svh flex-col items-center justify-center gap-4">
      {error ? (
        <>
          <p className="text-destructive text-sm">
            Authentication failed: {error}
          </p>
          <Button variant="outline" onClick={() => (window.location.href = '/')}>
            Back to Login
          </Button>
        </>
      ) : (
        <Spinner size="lg" text="Completing sign in…" />
      )}
    </div>
  );
}
