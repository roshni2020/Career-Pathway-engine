import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { resetPassword } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { ErrorText } from '../components/ui/feedback';

export default function ResetPassword() {
  const [params] = useSearchParams();
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const submit = async () => {
    setError('');
    try {
      await resetPassword(params.get('token'), password);
      setMessage('Password updated. You can now log in.');
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not reset password.');
    }
  };
  return <div className="flex min-h-screen items-center justify-center p-6">
    <Card className="w-full max-w-md"><CardContent className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Choose a new password</h1>
      <input type="password" minLength={8} placeholder="At least 8 characters" value={password} onChange={e => setPassword(e.target.value)} />
      {error && <ErrorText>{error}</ErrorText>}
      {message && <p className="text-sm text-success">{message}</p>}
      <Button className="w-full" disabled={password.length < 8 || !params.get('token')} onClick={submit}>Update password</Button>
      <p className="text-center text-sm"><Link className="text-primary hover:underline" to="/login">Back to login</Link></p>
    </CardContent></Card>
  </div>;
}
