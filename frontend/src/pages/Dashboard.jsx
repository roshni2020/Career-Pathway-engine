import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Upload, FileCheck2, Target, TrendingUp,
  ListChecks, Sparkles, ExternalLink, CheckCircle2, Circle,
} from 'lucide-react';
import {
  getSkillGap, uploadResume, getRoles, getProfile, getChecklist, updateChecklist,
  initChecklist, hiddenRoles, getSkillRoi, saveAnalysis,
} from '../api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { ErrorText, EmptyState } from '../components/ui/feedback';
import { cn, saveLastQuery } from '../lib/utils';

// Tailwind's JIT scanner needs literal class strings, not interpolated ones
// (`bg-${accent}/10` would never make it into the generated CSS) — so the
// accent variants are spelled out here instead of built dynamically.
const ACCENT_CLASSES = {
  primary: 'bg-primary/10 text-primary',
  success: 'bg-success/10 text-success',
  warning: 'bg-warning/15 text-warning-foreground',
  danger:  'bg-danger/10 text-danger',
};

function StatCard({ icon: Icon, label, value, sub, accent = 'primary' }) {
  return (
    <Card>
      <CardContent className="flex items-start gap-3 p-5">
        <div className={cn('flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg', ACCENT_CLASSES[accent])}>
          <Icon size={18} />
        </div>
        <div className="min-w-0">
          <p className="text-xs font-medium text-muted-foreground">{label}</p>
          <p className="truncate text-lg font-semibold text-foreground">{value}</p>
          {sub && <p className="truncate text-xs text-muted-foreground">{sub}</p>}
        </div>
      </CardContent>
    </Card>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const fileRef   = useRef();

  const userId   = localStorage.getItem('user_id');
  const userName = localStorage.getItem('name');

  const [skills,     setSkills]     = useState('');
  const [role,       setRole]       = useState('');
  const [roles,      setRoles]      = useState([]);
  const [gapData,    setGapData]    = useState(null);
  const [checklist,  setChecklist]  = useState([]);
  const [progress,   setProgress]   = useState(0);
  const [loading,    setLoading]    = useState(false);
  const [uploading,  setUploading]  = useState(false);
  const [parsed,     setParsed]     = useState(null);
  const [error,      setError]      = useState('');
  const [activeTab,  setActiveTab]  = useState('checklist');
  const [matches,    setMatches]    = useState(null);
  const [topSkill,   setTopSkill]   = useState(null);

  useEffect(() => {
    if (!userId) { navigate('/login'); return; }
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
    getProfile(userId).then(({ data }) => {
      if (!data.skills?.length) return;
      setSkills(data.skills.join(', '));
      setRole(data.target_role || '');
      setParsed({ skills: data.skills, resume_filename: data.resume_filename });
      if (data.target_role) getChecklist(userId, data.target_role).then(res => {
        setChecklist(res.data.items);
        setProgress(res.data.progress);
      }).catch(() => {});
    }).catch(() => {});
  }, [navigate, userId]);

  const loadChecklist = async (targetRole) => {
    try {
      const res = await getChecklist(userId, targetRole);
      setChecklist(res.data.items);
      setProgress(res.data.progress);
    } catch (e) {}
  };

  const loadInsights = async (skillList, targetRole) => {
    hiddenRoles({ skills: skillList, target_role: targetRole })
      .then(r => setMatches(r.data.roles?.slice(0, 4) || []))
      .catch(() => setMatches([]));
    getSkillRoi({ skills: skillList, target_role: targetRole })
      .then(r => setTopSkill(r.data.roi_skills?.[0] || null))
      .catch(() => setTopSkill(null));
  };

  const handleAnalyse = async () => {
    if (!skills.trim() || !role.trim()) {
      setError('Please enter skills and select a role'); return;
    }
    setLoading(true); setError('');
    const skillList = skills.split(',').map(s => s.trim()).filter(Boolean);

    try {
      const res = await getSkillGap({ skills: skillList, target_role: role, explain: false });
      setGapData(res.data);
      saveLastQuery(skillList, role);
      saveAnalysis({
        user_id: parseInt(userId), target_role: role, skills: skillList,
        match_score: res.data.match_score, result_json: res.data,
      }).catch(() => {});

      const missingSkills = res.data.missing_skills || [];
      await initChecklist({ user_id: parseInt(userId), target_role: role, skills: missingSkills });
      await loadChecklist(role);
      await loadInsights(skillList, role);
      setActiveTab('checklist');
    } catch (e) {
      setError(e.response?.data?.detail || 'Analysis failed');
    }
    setLoading(false);
  };

  const toggleItem = async (skill, currentStatus) => {
    try {
      await updateChecklist({ user_id: parseInt(userId), skill, target_role: role, completed: !currentStatus });
      const updated = checklist.map(item => item.skill === skill ? { ...item, completed: !currentStatus } : item);
      setChecklist(updated);
      const done = updated.filter(i => i.completed).length;
      setProgress(Math.round(done / updated.length * 100));
    } catch (e) {}
  };

  const handleFile = async (file) => {
    if (!file?.name.endsWith('.pdf')) { setError('PDF only'); return; }
    setUploading(true); setError('');
    try {
      const res = await uploadResume(file, role);
      setParsed(res.data);
      setSkills(res.data.skills.join(', '));
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not parse resume');
    }
    setUploading(false);
  };

  const completedCount = checklist.filter(i => i.completed).length;
  const totalCount     = checklist.length;

  return (
    <div className="mx-auto max-w-6xl p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="mb-1 text-2xl font-semibold text-foreground">
          Welcome back, <span className="text-primary">{userName}</span>
        </h1>
        <p className="text-sm text-muted-foreground">Here's where your career progress stands today</p>
      </div>

      {/* Top stat row — "immediately show" summary */}
      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard
          icon={FileCheck2}
          label="Profile"
          value={parsed ? `${parsed.skills.length} skills` : 'No resume yet'}
          sub={parsed ? 'Resume parsed' : 'Upload below'}
          accent="success"
        />
        <StatCard
          icon={Target}
          label="Target-role match"
          value={gapData ? `${gapData.match_score?.toFixed(0)}%` : '—'}
          sub={role || 'Run an analysis'}
          accent="primary"
        />
        <StatCard
          icon={TrendingUp}
          label="Learn next"
          value={topSkill?.skill || '—'}
          sub={topSkill ? `+${(topSkill.score_after_learning - (gapData?.match_score || 0)).toFixed(1)}pt match` : 'Run an analysis'}
          accent="warning"
        />
        <StatCard
          icon={ListChecks}
          label="Checklist progress"
          value={totalCount ? `${progress}%` : '—'}
          sub={totalCount ? `${completedCount}/${totalCount} skills` : 'No checklist yet'}
          accent="success"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left: upload + analyse */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Upload size={15} /> Upload resume or enter skills</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div
              onClick={() => fileRef.current.click()}
              className="cursor-pointer rounded-md border-2 border-dashed border-border p-5 text-center transition-colors hover:border-primary/50"
            >
              <input type="file" accept=".pdf" ref={fileRef} className="hidden" onChange={e => handleFile(e.target.files[0])} />
              {uploading
                ? <p className="text-sm text-muted-foreground">Parsing resume...</p>
                : <p className="text-sm text-muted-foreground">
                    <span className="font-medium text-primary">Click to upload</span> your CV (PDF)
                    {parsed && <span className="ml-2 inline-flex items-center gap-1 text-success"><CheckCircle2 size={13} /> {parsed.skills.length} skills extracted</span>}
                  </p>
              }
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">YOUR SKILLS (comma separated)</label>
              <input placeholder="Python, SQL, Docker, Machine Learning..." value={skills} onChange={e => setSkills(e.target.value)} />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">TARGET ROLE</label>
              <input list="dash-roles" placeholder="AI Engineer, ML Engineer, Data Scientist..." value={role} onChange={e => setRole(e.target.value)} />
              <datalist id="dash-roles">{roles.map(r => <option key={r} value={r} />)}</datalist>
            </div>

            {error && <ErrorText>{error}</ErrorText>}

            <Button onClick={handleAnalyse} disabled={loading} className="w-full">
              {loading ? 'Analysing...' : 'Analyse & generate checklist'}
            </Button>
          </CardContent>
        </Card>

        {/* Right: hidden-role career matches */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Sparkles size={15} /> Strongest career matches</CardTitle>
            <CardDescription>Based on your current skills</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {!matches && <p className="text-sm text-muted-foreground">Run an analysis to see your top-matching roles.</p>}
            {matches?.length === 0 && <EmptyState>No strong matches yet.</EmptyState>}
            {matches?.map((m, i) => (
              <div key={m.role} className="flex items-center justify-between rounded-md border border-border px-3 py-2">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-foreground">{i + 1}. {m.role}</p>
                  <p className="text-xs text-muted-foreground">{m.matched_skills_count} skills match</p>
                </div>
                <Badge variant={m.score > 40 ? 'success' : 'warning'}>{m.score.toFixed(0)}%</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Progress bar */}
      {checklist.length > 0 && (
        <Card className="my-6">
          <CardContent className="p-5">
            <div className="mb-2 flex items-center justify-between">
              <p className="text-sm font-medium text-foreground">Progress — <span className="text-primary">{role}</span></p>
              <p className="text-sm font-semibold text-primary">{completedCount}/{totalCount} skills · {progress}%</p>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-muted">
              <div
                className={cn('h-full rounded-full transition-all', progress >= 70 ? 'bg-success' : progress >= 40 ? 'bg-warning' : 'bg-danger')}
                style={{ width: `${progress}%` }}
              />
            </div>
            {progress === 100 && <p className="mt-2 text-sm text-success">You've completed all skills for {role}!</p>}
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      {gapData && (
        <>
          <div className="mb-4 flex gap-1 border-b border-border">
            {['checklist', 'gap', 'certifications'].map(t => (
              <button
                key={t}
                onClick={() => setActiveTab(t)}
                className={cn(
                  'border-b-2 px-4 py-2 text-sm capitalize transition-colors',
                  activeTab === t ? 'border-primary font-medium text-primary' : 'border-transparent text-muted-foreground'
                )}
              >
                {t === 'checklist' ? `Checklist (${completedCount}/${totalCount})` : t === 'gap' ? 'Skill Gap' : 'Certifications'}
              </button>
            ))}
          </div>

          {activeTab === 'checklist' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-2">
              <p className="mb-2 text-sm text-muted-foreground">Tick off skills as you learn them. Your progress saves automatically.</p>
              {checklist.length === 0
                ? <p className="text-sm text-muted-foreground">No checklist items yet. Run an analysis first.</p>
                : checklist.map(item => (
                  <div
                    key={item.skill}
                    onClick={() => toggleItem(item.skill, item.completed)}
                    className={cn(
                      'flex cursor-pointer items-center gap-3 rounded-md border px-4 py-3 transition-colors',
                      item.completed ? 'border-success/40 bg-success/5' : 'border-border bg-card'
                    )}
                  >
                    {item.completed ? <CheckCircle2 size={19} className="flex-shrink-0 text-success" /> : <Circle size={19} className="flex-shrink-0 text-muted-foreground" />}
                    <span className={cn('flex-1 text-sm', item.completed ? 'text-muted-foreground line-through' : 'text-foreground')}>{item.skill}</span>
                    {!item.completed && (
                      <Button
                        variant="secondary" size="sm"
                        onClick={e => { e.stopPropagation(); navigate('/courses', { state: { skills: [item.skill], role } }); }}
                      >
                        Find courses
                      </Button>
                    )}
                    {item.completed && <Badge variant="success">Completed</Badge>}
                  </div>
                ))
              }
            </motion.div>
          )}

          {activeTab === 'gap' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <Card>
                <CardContent className="p-5">
                  <p className="mb-3 text-sm font-semibold text-success">You have ({gapData.matched_skills?.length})</p>
                  {gapData.matched_skills?.map(s => (
                    <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>
                  ))}
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="mb-3 text-sm font-semibold text-danger">Missing ({gapData.missing_skills?.length})</p>
                  {gapData.missing_skills?.map(s => (
                    <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>
                  ))}
                </CardContent>
              </Card>
            </motion.div>
          )}

          {activeTab === 'certifications' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-2">
              {gapData.certifications?.length > 0
                ? gapData.certifications.map((cert, i) => (
                  <a key={i} href={cert.url} target="_blank" rel="noopener noreferrer" className="block">
                    <Card>
                      <CardContent className="flex items-center gap-3 p-4">
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium text-foreground">{cert.name}</p>
                          <p className="text-xs text-muted-foreground">{cert.provider}</p>
                        </div>
                        <Badge variant={cert.free ? 'success' : 'warning'}>{cert.free ? 'FREE' : 'PAID'}</Badge>
                        <ExternalLink size={14} className="text-muted-foreground" />
                      </CardContent>
                    </Card>
                  </a>
                ))
                : <p className="text-sm text-muted-foreground">No certifications for this role yet.</p>
              }
            </motion.div>
          )}
        </>
      )}
    </div>
  );
}
