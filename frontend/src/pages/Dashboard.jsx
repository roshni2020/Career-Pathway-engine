import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bookmark, FileCheck2, ListChecks, Plus, Target } from 'lucide-react';
import { getChecklist, getHistory, getProfile } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';

function SummaryCard({ icon: Icon, label, value, detail }) {
  return (
    <Card>
      <CardContent className="flex items-start gap-3 p-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/10 text-primary"><Icon size={18} /></div>
        <div className="min-w-0">
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="truncate text-xl font-semibold text-foreground">{value}</p>
          <p className="truncate text-xs text-muted-foreground">{detail}</p>
        </div>
      </CardContent>
    </Card>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const userId = localStorage.getItem('user_id');
  const userName = localStorage.getItem('name');
  const [profile, setProfile] = useState(null);
  const [analyses, setAnalyses] = useState([]);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!userId) {
      navigate('/login');
      return;
    }
    Promise.all([getProfile(userId), getHistory(userId)])
      .then(([profileResponse, historyResponse]) => {
        const savedProfile = profileResponse.data;
        setProfile(savedProfile);
        setAnalyses(historyResponse.data.analyses || []);
        if (savedProfile.target_role) {
          getChecklist(userId, savedProfile.target_role)
            .then(response => setProgress(response.data.progress))
            .catch(() => setProgress(null));
        }
      })
      .finally(() => setLoading(false));
  }, [navigate, userId]);

  if (loading) return <div className="spinner" style={{ marginTop: 80 }} />;

  const latest = analyses[0];
  const skillCount = profile?.skills?.length || 0;
  const profileDetail = profile?.source === 'resume_upload'
    ? profile.resume_filename || 'Uploaded résumé'
    : skillCount ? 'Entered manually' : 'No skills saved yet';

  return (
    <div className="mx-auto max-w-5xl p-8">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Welcome back, <span className="text-primary">{userName}</span></h1>
          <p className="mt-1 text-sm text-muted-foreground">Your latest saved career evidence at a glance.</p>
        </div>
        <Button onClick={() => navigate('/analyze')}><Plus size={16} /> New analysis</Button>
      </div>

      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <SummaryCard icon={FileCheck2} label="Saved skill profile" value={skillCount ? `${skillCount} skills` : 'Not started'} detail={profileDetail} />
        <SummaryCard icon={Target} label="Latest skill coverage" value={latest ? `${latest.match_score.toFixed(0)}%` : '—'} detail={latest?.target_role || 'Run an analysis'} />
        <SummaryCard icon={ListChecks} label="Learning progress" value={progress == null ? '—' : `${progress}%`} detail={profile?.target_role || 'No active target role'} />
      </div>

      <Card>
        <CardContent className="p-5">
          <div className="mb-4 flex items-center justify-between gap-3">
            <p className="flex items-center gap-2 text-sm font-semibold text-foreground"><Bookmark size={16} /> Recent analyses</p>
            {analyses.length > 0 && <Button variant="secondary" size="sm" onClick={() => navigate('/saved-analyses')}>View all</Button>}
          </div>
          {analyses.length === 0 ? (
            <div className="py-8 text-center">
              <p className="mb-4 text-sm text-muted-foreground">No analysis saved yet. Typed skills work—you do not need a résumé.</p>
              <Button onClick={() => navigate('/analyze')}>Start analysis</Button>
            </div>
          ) : (
            <div className="space-y-2">
              {analyses.slice(0, 3).map(analysis => (
                <button
                  key={analysis.id}
                  onClick={() => navigate('/analysis', { state: { skills: analysis.skills, role: analysis.target_role } })}
                  className="flex w-full items-center gap-3 rounded-md border border-border p-3 text-left hover:border-primary/40"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-foreground">{analysis.target_role}</p>
                    <p className="text-xs text-muted-foreground">{analysis.skills.length} skills · {new Date(analysis.created_at).toLocaleDateString()}</p>
                  </div>
                  <Badge>{analysis.match_score.toFixed(0)}% skill coverage</Badge>
                </button>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
