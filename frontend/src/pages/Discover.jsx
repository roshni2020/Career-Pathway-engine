import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Compass, ArrowRight } from 'lucide-react';
import { hiddenRoles, predictRoleFamily } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { cn, getLastQuery } from '../lib/utils';

export default function Discover() {
  const { state: routeState } = useLocation();
  const navigate   = useNavigate();
  const [state]    = useState(() => routeState?.skills?.length ? routeState : getLastQuery());
  const [data,     setData]     = useState(null);
  const [families, setFamilies] = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');

  useEffect(() => {
    if (!state?.skills?.length) { navigate('/'); return; }

    hiddenRoles({ skills: state.skills, target_role: 'Software Developers' })
      .then(r => setData(r.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not discover roles'))
      .finally(() => setLoading(false));

    predictRoleFamily({ skills: state.skills })
      .then(r => setFamilies(r.data.predictions))
      .catch(() => setFamilies([]));
  }, [navigate, state]);

  if (loading) return <div className="spinner" style={{ marginTop: 80 }} />;
  if (error)   return <p className="p-10 text-danger">{error}</p>;
  if (!data)   return null;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Compass size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Hidden Roles</h1>
          <p className="text-sm text-muted-foreground">Roles that best match your current skills — opportunities you might not have considered</p>
        </div>
      </div>

      {families?.length > 0 && (
        <div className="mb-8">
          <p className="mb-3 text-sm font-medium text-foreground">Career families our ML model predicts fit you best</p>
          <div className="grid gap-2 sm:grid-cols-3">
            {families.map(f => (
              <Card key={f.role_family}>
                <CardContent className="p-3">
                  <p className="truncate text-sm font-medium text-foreground">{f.role_family}</p>
                  <p className="text-xs text-muted-foreground">{(f.probability * 100).toFixed(0)}% confidence</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      <div className="grid gap-3">
        {data.roles.map((r, i) => (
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
                <p className="text-xs text-muted-foreground">
                  {r.matched_skills_count} of your skills match · {r.role_total_skills} total required
                </p>
              </div>

              <div className="flex-shrink-0 text-right">
                <div className={cn('font-[\'DM_Serif_Display\'] text-xl', r.score > 40 ? 'text-success' : r.score > 25 ? 'text-warning-foreground' : 'text-muted-foreground')}>
                  {r.score.toFixed(1)}%
                </div>
                <div className="text-[11px] text-muted-foreground">match score</div>
              </div>

              <Button
                variant="secondary" size="sm" className="flex-shrink-0"
                onClick={() => navigate('/analysis', { state: { skills: state.skills, role: r.role } })}
              >
                Analyse <ArrowRight size={13} />
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <Button variant="secondary" className="mt-6" onClick={() => navigate(-1)}>← Back</Button>
    </motion.div>
  );
}
