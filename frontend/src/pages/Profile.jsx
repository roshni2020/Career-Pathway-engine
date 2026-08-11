import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Sparkles, Bookmark, ListChecks, ArrowRight } from 'lucide-react';
import { getProfile } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';

export default function Profile() {
  const navigate = useNavigate();
  const userId    = localStorage.getItem('user_id');
  const userName  = localStorage.getItem('name');

  const [profile, setProfile] = useState(null);
  const [error,   setError]   = useState('');

  useEffect(() => {
    if (!userId) { navigate('/login'); return; }
    getProfile(userId)
      .then(r => setProfile(r.data))
      .catch(() => setError('Could not load profile'));
  }, [navigate, userId]);

  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (!profile) return <div className="spinner" style={{ marginTop: 80 }} />;

  const hasSkills = profile.skills?.length > 0;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-4">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-xl font-bold text-primary">
          {userName?.[0]?.toUpperCase() || 'U'}
        </div>
        <div>
          <h1 className="text-2xl font-semibold text-foreground">{userName}</h1>
          <p className="text-sm text-muted-foreground">Career profile</p>
        </div>
      </div>

      <Card className="mb-6">
        <CardContent className="p-5">
          <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-foreground">
            <Sparkles size={15} /> Latest skill profile
          </p>
          {hasSkills ? (
            <>
              <p className="mb-3 text-xs text-muted-foreground">
                {profile.source === 'resume_upload' ? 'From your uploaded resume' : 'Manually entered'}
                {profile.resume_filename && <> · <strong className="text-foreground">{profile.resume_filename}</strong></>}
                {profile.target_role && <> · last analysed against <strong className="text-foreground">{profile.target_role}</strong></>}
                {profile.created_at && <> · {new Date(profile.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</>}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {profile.skills.map(s => <Badge key={s} variant="muted">{s}</Badge>)}
              </div>
              {(profile.education_level || profile.years_experience != null || profile.seniority_level) && (
                <div className="mt-5 grid grid-cols-1 gap-3 border-t border-border pt-4 sm:grid-cols-3">
                  <div><p className="text-xs text-muted-foreground">Education level</p><p className="text-sm font-medium text-foreground">{profile.education_level || 'Not identified'}</p></div>
                  <div><p className="text-xs text-muted-foreground">Experience</p><p className="text-sm font-medium text-foreground">{profile.years_experience ?? 0} years</p></div>
                  <div><p className="text-xs text-muted-foreground">Seniority</p><p className="text-sm font-medium text-foreground">{profile.seniority_level || 'Not identified'}</p></div>
                </div>
              )}
              {profile.education?.length > 0 && (
                <div className="mt-3 text-xs text-muted-foreground">
                  {profile.education.map(item => <p key={item}>{item}</p>)}
                </div>
              )}
            </>
          ) : (
            <div>
              <p className="mb-3 text-sm text-muted-foreground">No skill profile saved yet — upload a resume or run a skill-gap analysis.</p>
              <Button size="sm" onClick={() => navigate('/analyze')}>Get started</Button>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Card className="cursor-pointer transition-colors hover:border-primary/40" onClick={() => navigate('/saved-analyses')}>
          <CardContent className="flex items-center gap-3 p-5">
            <Bookmark size={18} className="text-primary" />
            <div className="flex-1">
              <p className="text-sm font-medium text-foreground">Saved Analyses</p>
              <p className="text-xs text-muted-foreground">Every skill-gap run you've saved</p>
            </div>
            <ArrowRight size={15} className="text-muted-foreground" />
          </CardContent>
        </Card>

        <Card className="cursor-pointer transition-colors hover:border-primary/40" onClick={() => navigate('/dashboard')}>
          <CardContent className="flex items-center gap-3 p-5">
            <ListChecks size={18} className="text-primary" />
            <div className="flex-1">
              <p className="text-sm font-medium text-foreground">Progress & Checklist</p>
              <p className="text-xs text-muted-foreground">Track skills as you learn them</p>
            </div>
            <ArrowRight size={15} className="text-muted-foreground" />
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
