import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { forgotPassword } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { ErrorText } from '../components/ui/feedback';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const submit = async () => {
    setError('');
    try {
      await forgotPassword(email);
      setMessage('If an account exists for that email, a reset link has been sent.');
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not request a reset link.');
    }
  };
  return <div className="flex min-h-screen items-center justify-center p-6">
    <Card className="w-full max-w-md"><CardContent className="space-y-4 p-6">
      <div><h1 className="text-2xl font-semibold">Reset your password</h1><p className="text-sm text-muted-foreground">We will email you a link that expires in 30 minutes.</p></div>
      <input type="email" placeholder="you@email.com" value={email} onChange={e => setEmail(e.target.value)} />
      {error && <ErrorText>{error}</ErrorText>}
      {message && <p className="text-sm text-success">{message}</p>}
      <Button className="w-full" disabled={!email} onClick={submit}>Send reset link</Button>
      <p className="text-center text-sm"><Link className="text-primary hover:underline" to="/login">Back to login</Link></p>
    </CardContent></Card>
  </div>;
}
