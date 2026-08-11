import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Target, ArrowRight } from 'lucide-react';
import { getProfile, hiddenRoles } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { cn } from '../lib/utils';

// Differs from Discover (/discover): that page needs skills passed in via
// navigation state from a just-run analysis. This page pulls straight from
// the user's saved profile, so it works as a standalone destination.
export default function CareerMatches() {
  const navigate = useNavigate();
  const userId    = localStorage.getItem('user_id');

  const [skills,  setSkills]  = useState(null);
  const [roles,   setRoles]   = useState(null);
  const [error,   setError]   = useState('');

  useEffect(() => {
    if (!userId) { navigate('/login'); return; }
    getProfile(userId)
      .then(r => {
        const profileSkills = r.data.skills || [];
        setSkills(profileSkills);
        if (profileSkills.length === 0) { setRoles([]); return; }
        return hiddenRoles({ skills: profileSkills, target_role: r.data.target_role || 'Software Developers' })
          .then(res => setRoles(res.data.roles));
      })
      .catch(() => setError('Could not load career matches'));
  }, [navigate, userId]);

  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (roles === null) return <div className="spinner" style={{ marginTop: 80 }} />;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Target size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Career Matches</h1>
          <p className="text-sm text-muted-foreground">Roles that best fit your saved skill profile</p>
        </div>
      </div>

      {skills?.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center">
            <p className="mb-4 text-sm text-muted-foreground">No saved skill profile yet — upload a resume or run a skill-gap analysis first.</p>
            <Button onClick={() => navigate('/analyze')}>Start New Analysis</Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-3">
          {roles.map((r, i) => (
            <Card key={r.role} className="transition-colors hover:border-primary/40">
              <CardContent className="flex items-center gap-5 p-4">
                <div className={cn(
                  'flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full text-sm font-bold',
                  i === 0 ? 'bg-primary text-primary-foreground' : i === 1 ? 'bg-success text-success-foreground' : 'bg-muted text-muted-foreground'
                )}>
                  #{i + 1}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium text-foreground">{r.role}</p>
                  <p className="text-xs text-muted-foreground">{r.matched_skills_count} of your skills match · {r.role_total_skills} total required</p>
                </div>
                <div className="flex-shrink-0 text-right">
                  <div className={cn('font-[\'DM_Serif_Display\'] text-xl', r.score > 40 ? 'text-success' : r.score > 25 ? 'text-warning-foreground' : 'text-muted-foreground')}>
                    {r.score.toFixed(1)}%
                  </div>
                  <div className="text-[11px] text-muted-foreground">match score</div>
                </div>
                <Button
                  variant="secondary" size="sm" className="flex-shrink-0"
                  onClick={() => navigate('/analysis', { state: { skills, role: r.role } })}
                >
                  Analyse <ArrowRight size={13} />
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </motion.div>
  );
}
