import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Bookmark, ArrowRight } from 'lucide-react';
import { getHistory, getProfile } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';

export default function SavedAnalyses() {
  const navigate = useNavigate();
  const userId    = localStorage.getItem('user_id');

  const [analyses, setAnalyses] = useState(null);
  const [profile,  setProfile]  = useState(null);
  const [error,    setError]    = useState('');

  useEffect(() => {
    if (!userId) { navigate('/login'); return; }
    Promise.all([getHistory(userId), getProfile(userId)])
      .then(([history, savedProfile]) => {
        setAnalyses(history.data.analyses);
        setProfile(savedProfile.data);
      })
      .catch(() => setError('Could not load saved analyses'));
  }, [navigate, userId]);

  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (!analyses) return <div className="spinner" style={{ marginTop: 80 }} />;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Bookmark size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Saved Analyses</h1>
          <p className="text-sm text-muted-foreground">Every skill-gap analysis you've run, most recent first</p>
        </div>
      </div>

      {profile?.skills?.length > 0 && (
        <Card className="mb-6 border-primary/30 bg-primary/5">
          <CardContent className="p-5">
            <p className="text-sm font-medium text-foreground">Current résumé profile</p>
            <p className="mt-1 text-xs text-muted-foreground">
              {profile.resume_filename || 'Saved skill profile'} · {profile.skills.length} skills
              {profile.target_role && <> · latest target: <strong>{profile.target_role}</strong></>}
            </p>
          </CardContent>
        </Card>
      )}

      {analyses.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center">
            <p className="mb-4 text-sm text-muted-foreground">No saved analyses yet — run a skill-gap analysis while logged in and it'll show up here.</p>
            <Button onClick={() => navigate('/analyze')}>Run an analysis</Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-3">
          {analyses.map(a => (
            <Card key={a.id} className="transition-colors hover:border-primary/40">
              <CardContent className="flex items-center gap-4 p-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium text-foreground">{a.target_role}</p>
                  <p className="text-xs text-muted-foreground">
                    {a.skills.length} skills · {new Date(a.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                  </p>
                </div>
                <Badge variant={a.match_score >= 70 ? 'success' : a.match_score >= 40 ? 'warning' : 'danger'}>
                  {a.match_score.toFixed(0)}%
                </Badge>
                <Button
                  variant="secondary" size="sm"
                  onClick={() => navigate('/analysis', { state: { skills: a.skills, role: a.target_role } })}
                >
                  View <ArrowRight size={13} />
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </motion.div>
  );
}
