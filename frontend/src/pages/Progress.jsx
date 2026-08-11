import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ListChecks, CheckCircle2, Circle } from 'lucide-react';
import { getAllChecklist, updateChecklist } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { cn } from '../lib/utils';

export default function Progress() {
  const navigate = useNavigate();
  const userId    = localStorage.getItem('user_id');

  const [items,   setItems]   = useState(null);
  const [error,   setError]   = useState('');

  useEffect(() => {
    if (!userId) { navigate('/login'); return; }
    getAllChecklist(userId)
      .then(r => setItems(r.data.items))
      .catch(() => setError('Could not load progress'));
  }, [navigate, userId]);

  const toggleItem = async (item) => {
    try {
      await updateChecklist({ user_id: parseInt(userId), skill: item.skill, target_role: item.target_role, completed: !item.completed });
      setItems(prev => prev.map(i =>
        i.skill === item.skill && i.target_role === item.target_role ? { ...i, completed: !item.completed } : i
      ));
    } catch (e) {}
  };

  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (!items) return <div className="spinner" style={{ marginTop: 80 }} />;

  const byRole = items.reduce((acc, item) => {
    (acc[item.target_role] ??= []).push(item);
    return acc;
  }, {});
  const completedTotal = items.filter(item => item.completed).length;
  const overallProgress = items.length ? Math.round(completedTotal / items.length * 100) : 0;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <ListChecks size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Progress</h1>
          <p className="text-sm text-muted-foreground">Your checklist across every role you've analysed</p>
        </div>
      </div>

      {items.length > 0 && (
        <Card className="mb-6 border-primary/30 bg-primary/5">
          <CardContent className="p-5">
            <div className="mb-2 flex justify-between text-sm">
              <span className="font-medium text-foreground">Overall learning progress</span>
              <span className="font-semibold text-primary">{completedTotal}/{items.length} · {overallProgress}%</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-muted">
              <div className="h-full rounded-full bg-primary" style={{ width: `${overallProgress}%` }} />
            </div>
          </CardContent>
        </Card>
      )}

      {Object.keys(byRole).length === 0 ? (
        <Card><CardContent className="p-10 text-center text-sm text-muted-foreground">No checklist items yet — run a skill-gap analysis to generate one.</CardContent></Card>
      ) : (
        <div className="space-y-6">
          {Object.entries(byRole).map(([role, roleItems]) => {
            const completed = roleItems.filter(i => i.completed).length;
            const pct = Math.round((completed / roleItems.length) * 100);
            return (
              <Card key={role}>
                <CardContent className="p-5">
                  <div className="mb-2 flex items-center justify-between">
                    <p className="text-sm font-semibold text-foreground">{role}</p>
                    <p className="text-sm font-medium text-primary">{completed}/{roleItems.length} · {pct}%</p>
                  </div>
                  <div className="mb-4 h-1.5 overflow-hidden rounded-full bg-muted">
                    <div
                      className={cn('h-full rounded-full transition-all', pct >= 70 ? 'bg-success' : pct >= 40 ? 'bg-warning' : 'bg-danger')}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="space-y-1">
                    {roleItems.map(item => (
                      <div
                        key={item.skill}
                        onClick={() => toggleItem(item)}
                        className="flex cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-sm transition-colors hover:bg-muted"
                      >
                        {item.completed ? <CheckCircle2 size={16} className="flex-shrink-0 text-success" /> : <Circle size={16} className="flex-shrink-0 text-muted-foreground" />}
                        <span className={cn(item.completed ? 'text-muted-foreground line-through' : 'text-foreground')}>{item.skill}</span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </motion.div>
  );
}
