import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { LineChart, ArrowLeft } from 'lucide-react';
import { getSkillRoi } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { cn, getLastQuery } from '../lib/utils';

export default function SkillROI() {
  const { state: routeState } = useLocation();
  const navigate   = useNavigate();
  const [state]    = useState(() => (routeState?.skills && routeState?.role) ? routeState : getLastQuery());
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  useEffect(() => {
    if (!state?.skills || !state?.role) { navigate('/'); return; }
    getSkillRoi({ skills: state.skills, target_role: state.role })
      .then(r => setData(r.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not calculate skill ROI'))
      .finally(() => setLoading(false));
  }, [navigate, state]);

  if (loading) return (
    <div className="py-24 text-center">
      <div className="spinner" />
      <p className="mt-4 text-sm text-muted-foreground">Calculating skill ROI...</p>
    </div>
  );
  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (!data) return null;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <LineChart size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Skill ROI</h1>
          <p className="text-sm text-muted-foreground">
            Which skill to learn next for <strong className="text-foreground">{data.target_role}</strong> — ranked by match-score gain
          </p>
        </div>
      </div>

      <Card className="mb-6 border-primary/30 bg-primary/5">
        <CardContent className="p-5 text-center">
          <p className="mb-1 text-xs font-semibold text-muted-foreground">CURRENT MATCH</p>
          <p className="font-['DM_Serif_Display'] text-4xl text-primary">{data.current_score.toFixed(1)}%</p>
        </CardContent>
      </Card>

      <div className="space-y-3">
        {data.roi_skills?.map((s, i) => {
          const prevScore = i === 0 ? data.current_score : data.roi_skills[i - 1].score_after_learning;
          const gain = s.score_after_learning - prevScore;
          return (
            <Card key={s.skill}>
              <CardContent className="p-4">
                <div className="mb-2 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <span className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">
                      {i + 1}
                    </span>
                    <span className="font-medium text-foreground">{s.skill}</span>
                  </div>
                  <div className="flex-shrink-0 text-right">
                    <p className="text-sm font-semibold text-success">+{gain.toFixed(1)}pt</p>
                    <p className="text-[11px] text-muted-foreground">importance {typeof s.importance === 'number' ? s.importance.toFixed(2) : s.importance}/5</p>
                  </div>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                  <div
                    className={cn('h-full rounded-full bg-success transition-all')}
                    style={{ width: `${Math.min(s.score_after_learning, 100)}%` }}
                  />
                </div>
                <p className="mt-1 text-[11px] text-muted-foreground">Match score after learning: {s.score_after_learning.toFixed(1)}%</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Button variant="secondary" className="mt-6" onClick={() => navigate(-1)}>
        <ArrowLeft size={15} /> Back
      </Button>
    </motion.div>
  );
}
