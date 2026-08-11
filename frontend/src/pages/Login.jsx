import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { login, register, googleLogin } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { ErrorText } from '../components/ui/feedback';
import { Eye, EyeOff } from 'lucide-react';

const GOOGLE_CLIENT_ID = process.env.REACT_APP_GOOGLE_CLIENT_ID;

function GoogleSignInButton({ onCredential }) {
  const buttonRef = useRef();

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;

    const renderButton = () => {
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: (response) => onCredential(response.credential),
        error_callback: () => onCredential(null),
      });
      window.google.accounts.id.renderButton(buttonRef.current, {
        theme: 'outline', size: 'large', width: 320,
      });
    };

    if (window.google?.accounts?.id) {
      renderButton();
      return;
    }
    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.onload = renderButton;
    script.onerror = () => onCredential(null);
    document.body.appendChild(script);
  }, [onCredential]);

  if (!GOOGLE_CLIENT_ID) return null;
  return <div ref={buttonRef} className="flex justify-center" />;
}

export default function Login({ embedded = false }) {
  const navigate = useNavigate();
  const [isLogin,  setIsLogin]  = useState(true);
  const [name,     setName]     = useState('');
  const [email,    setEmail]    = useState('');
  const [password, setPassword] = useState('');
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const storeSession = useCallback((res) => {
    const { token, user_id, name: userName } = res.data;
    localStorage.setItem('token',   token);
    localStorage.setItem('user_id', user_id);
    localStorage.setItem('name',    userName);
    navigate('/dashboard');
  }, [navigate]);

  const handleGoogleCredential = useCallback(async (credential) => {
    setError('');
    if (!credential) {
      setError('Google sign-in could not start. Check network access and the authorized JavaScript origin in Google Cloud.');
      return;
    }
    try {
      storeSession(await googleLogin(credential));
    } catch (e) {
      setError(e.response?.data?.detail || 'Google sign-in failed');
    }
  }, [storeSession]);

  const handleSubmit = async () => {
    if (!email || !password) { setError('Please fill all fields'); return; }
    if (!isLogin && !name)   { setError('Please enter your name'); return; }

    setLoading(true); setError('');
    try {
      const fn = isLogin ? login : register;
      storeSession(await fn({ email, password, name }));
    } catch (e) {
      setError(e.response?.data?.detail || 'Something went wrong');
    }
    setLoading(false);
  };

  return (
    <div className={embedded ? '' : 'flex min-h-screen items-center justify-center p-6'}>
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-md">
        <div className={embedded ? 'mb-5 text-center' : 'mb-8 text-center'}>
          <h1 className="mb-2 font-['DM_Serif_Display'] text-3xl text-foreground">
            {isLogin ? 'Sign in to continue' : 'Create your free account'}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isLogin
              ? 'Access resume analysis, roadmaps, project evidence, and saved progress'
              : 'All EvidPath features are available after sign-up'}
          </p>
        </div>

        <Card>
          <CardContent className="space-y-4 p-6">
            {!isLogin && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-muted-foreground">YOUR NAME</label>
                <input placeholder="e.g. Roshni" value={name} onChange={e => setName(e.target.value)} />
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">EMAIL</label>
              <input type="email" placeholder="you@email.com" value={email} onChange={e => setEmail(e.target.value)} />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">PASSWORD</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && handleSubmit()}
                  className="pr-11"
                />
                <button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPassword(v => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground">
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
              {isLogin && <p className="mt-1.5 text-right text-xs"><a href="/forgot-password" className="text-primary hover:underline">Forgot password?</a></p>}
            </div>

            {error && <ErrorText>{error}</ErrorText>}

            <Button onClick={handleSubmit} disabled={loading} className="w-full">
              {loading ? 'Loading...' : isLogin ? 'Log In' : 'Create Account'}
            </Button>

            <p className="text-center text-sm text-muted-foreground">
              {isLogin ? "Don't have an account? " : 'Already have an account? '}
              <span onClick={() => { setIsLogin(!isLogin); setError(''); }} className="cursor-pointer text-primary hover:underline">
                {isLogin ? 'Sign up' : 'Log in'}
              </span>
            </p>

            {GOOGLE_CLIENT_ID && (
              <>
                <div className="flex items-center gap-3 text-xs text-muted-foreground">
                  <div className="h-px flex-1 bg-border" /> OR <div className="h-px flex-1 bg-border" />
                </div>
                <GoogleSignInButton onCredential={handleGoogleCredential} />
                <p className="text-center text-xs text-muted-foreground">Google signs you in or creates your account automatically.</p>
              </>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
