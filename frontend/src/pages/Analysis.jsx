import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  CheckCircle2, XCircle, TrendingUp, Sparkles, ExternalLink,
  MessageSquareQuote, ArrowRight, GraduationCap, ArrowLeft, LineChart,
} from 'lucide-react';
import { analyzeProjects, getSkillGap, getJobDemand, saveAnalysis, initChecklist } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { cn, getLastQuery } from '../lib/utils';

// Escape raw HTML before applying the markdown-lite transforms below, so
// literal '<'/'>' in AI-generated text can't inject markup into the page.
function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function ScoreRing({ score }) {
  const size = 128, stroke = 10, r = (size - stroke) / 2, c = 2 * Math.PI * r;
  const offset = c - (score / 100) * c;
  const colorClass = score >= 70 ? 'text-success' : score >= 40 ? 'text-warning' : 'text-danger';

  return (
    <div className="relative flex-shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} strokeWidth={stroke} className="fill-none stroke-muted" />
        <circle
          cx={size / 2} cy={size / 2} r={r} strokeWidth={stroke}
          strokeDasharray={c} strokeDashoffset={offset} strokeLinecap="round"
          className={cn('fill-none transition-all duration-700', colorClass)}
          stroke="currentColor"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={cn('font-[\'DM_Serif_Display\'] text-3xl', colorClass)}>{score.toFixed(0)}%</span>
        <span className="text-[11px] text-muted-foreground">skill coverage</span>
      </div>
    </div>
  );
}

export default function Analysis() {
  const { state: routeState } = useLocation();
  const navigate     = useNavigate();
  const [state]      = useState(() => (routeState?.skills && routeState?.role) ? routeState : getLastQuery());
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');
  const [tab,     setTab]     = useState('gap');
  const [demand,  setDemand]  = useState(null);
  const [projectData, setProjectData] = useState(null);
  const [projectError, setProjectError] = useState('');
  const [projectLoading, setProjectLoading] = useState(Boolean(state?.projects));

  useEffect(() => {
    if (!state?.skills || !state?.role) { navigate('/'); return; }
    // The score is deterministic; do not block it on an optional LLM explanation.
    getSkillGap({ skills: state.skills, target_role: state.role, explain: false })
      .then(r => {
        setData(r.data);
        // Persist to history when logged in — best-effort, doesn't block the UI
        // or affect the page if the user is a guest or the save fails.
        const userId = localStorage.getItem('user_id');
        if (userId) {
          saveAnalysis({
            user_id:     parseInt(userId),
            target_role: state.role,
            skills:      state.skills,
            match_score: r.data.match_score,
            result_json: r.data,
          }).catch(() => {});
          initChecklist({
            user_id: parseInt(userId), target_role: state.role,
            skills: r.data.missing_skills || [],
          }).catch(() => {});
        }
      })
      .catch(e => setError(e.response?.data?.detail || (e.request
        ? 'Could not reach the EvidPath API. Check your connection and try again.'
        : 'Analysis could not be completed.')))
      .finally(() => setLoading(false));
  }, [navigate, state]);

  useEffect(() => {
    if (!state?.projects) return;
    analyzeProjects({
      resume_skills: state.skills,
      target_role: state.role,
      project_descriptions: state.projects,
    })
      .then(response => setProjectData(response.data))
      .catch(requestError => setProjectError(requestError.response?.data?.detail || 'Project evidence could not be analysed.'))
      .finally(() => setProjectLoading(false));
  }, [state]);

  useEffect(() => {
    if (!data) return;
    getJobDemand({ target_role: state.role, skills: data.missing_skills?.slice(0, 5) })
      .then(r => setDemand(r.data))
      .catch(() => setDemand(null));
  }, [data, state]);

  if (loading) return (
    <div className="py-24 text-center">
      <div className="spinner" />
      <p className="mt-4 text-sm text-muted-foreground">Analysing your skills...</p>
    </div>
  );
  if (error) return <p className="p-10 text-danger">{error}</p>;
  if (!data) return null;

  const isCustom = data.source === 'custom';
  const coverageLabel = data.match_score >= 70 ? 'Strong coverage of this role profile'
    : data.match_score >= 60 ? 'Good coverage with some learning gaps'
    : data.match_score >= 40 ? 'Developing coverage of this role profile'
    : 'Early coverage — use the gaps as a learning guide';
  const tabs = [
    { id: 'gap',   label: 'Skill Gap' },
    { id: 'certs', label: `Certifications ${data.certifications?.length ? `(${data.certifications.length})` : ''}` },
    { id: 'tips',  label: 'Interview Tips' },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
      className="mx-auto max-w-4xl p-8"
    >
      {/* Header */}
      <div className="mb-8 flex items-center gap-6">
        <ScoreRing score={data.match_score} />
        <div>
          <h1 className="mb-1 text-2xl font-semibold text-foreground">Skill Gap Analysis</h1>
          <p className="text-sm text-muted-foreground">
            Target: <strong className="font-medium text-foreground">{data.target_role}</strong>
            {isCustom && <Badge className="ml-2" variant="default">Custom Role</Badge>}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {data.matched_skills?.length} matched · {data.missing_skills?.length} missing
            {data.skill_coverage != null && ` · ${data.skill_coverage.toFixed(0)}% raw coverage`}
          </p>
          <p className="mt-1 text-sm font-medium text-primary">{coverageLabel}</p>
        </div>
      </div>

      <p className="mb-6 text-xs text-muted-foreground">
        This score measures skill coverage against a learning-oriented role profile. It is not a hiring prediction and does not verify proficiency or guarantee suitability for a specific job.
      </p>

      {/* Live job-market demand */}
      {demand && (
        <Card className="mb-6">
          <CardContent className="flex flex-wrap items-center gap-6 p-5">
            <div>
              <p className="mb-1 flex items-center gap-1 text-xs font-semibold text-muted-foreground"><TrendingUp size={12} /> LIVE POSTINGS</p>
              <p className="text-xl font-semibold text-foreground">{demand.live_postings.toLocaleString()}</p>
            </div>
            {demand.skill_demand && (
              <div className="min-w-60 flex-1">
                <p className="mb-2 text-xs font-semibold text-muted-foreground">MOST IN-DEMAND MISSING SKILLS</p>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(demand.skill_demand)
                    .filter(([, count]) => count != null)
                    .sort((a, b) => b[1] - a[1])
                    .map(([skill, count]) => (
                      <Badge key={skill} variant="muted">{skill} · {count.toLocaleString()}</Badge>
                    ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* AI Explanation */}
      {data.explanation && (
        <Card className="mb-6 border-primary/30 bg-primary/5">
          <CardContent className="p-5">
            <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-primary"><Sparkles size={13} /> AI INSIGHT</p>
            <p
              className="text-sm leading-relaxed text-foreground"
              dangerouslySetInnerHTML={{
                __html: escapeHtml(data.explanation)
                  .replace(/\*\*(.*?)\*\*/g, '<strong class="text-primary">$1</strong>')
                  .replace(/\n/g, '<br/>'),
              }}
            />
            {data.sources?.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2 border-t border-primary/20 pt-3">
                {data.sources.map(source => (
                  <a
                    key={source.id}
                    href={source.url || undefined}
                    target={source.url ? '_blank' : undefined}
                    rel="noreferrer"
                    className="flex items-center gap-1 text-xs text-primary hover:underline"
                  >
                    [{source.id}] {source.role}{source.url && <ExternalLink size={11} />}
                  </a>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <div className="mb-6 flex gap-1 border-b border-border">
        {tabs.map(t => (
          <button
            key={t.id} onClick={() => setTab(t.id)}
            className={cn(
              'border-b-2 px-4 py-2 text-sm transition-colors',
              tab === t.id ? 'border-primary font-medium text-primary' : 'border-transparent text-muted-foreground'
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'gap' && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-2">
            <Card>
              <CardContent className="p-5">
                <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-success">
                  <CheckCircle2 size={15} /> You have ({data.matched_skills?.length})
                </p>
                {data.matched_skills?.map(s => (
                  <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>
                ))}
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-danger">
                  <XCircle size={15} /> Missing ({data.missing_skills?.length})
                </p>
                {data.missing_skills?.map(s => (
                  <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>
                ))}
              </CardContent>
            </Card>
          </div>

          <Card className="mb-6">
            <CardContent className="p-5">
              <p className="mb-4 text-sm font-semibold text-foreground">Learn these first (ranked by importance)</p>
              {data.recommended_next_skills?.map((s, i) => (
                <div key={s.Skill} className="flex items-center gap-3 border-b border-border py-2 text-sm last:border-0">
                  <span className="w-6 text-xs text-muted-foreground">#{i + 1}</span>
                  <span className="flex-1 text-foreground">{s.Skill}</span>
                  <Badge>{typeof s.Importance === 'number' ? s.Importance.toFixed(2) : s.Importance} / 5</Badge>
                </div>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      )}

      {tab === 'certs' && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid gap-3">
          {data.certifications?.length > 0 ? (
            data.certifications.map((cert, i) => (
              <a key={i} href={cert.url} target="_blank" rel="noopener noreferrer">
                <Card>
                  <CardContent className="flex items-center gap-4 p-4">
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-foreground">{cert.name}</p>
                      <p className="text-xs text-muted-foreground">{cert.provider}</p>
                    </div>
                    <Badge variant={cert.free ? 'success' : 'warning'}>{cert.free ? 'FREE' : 'PAID'}</Badge>
                    <ExternalLink size={14} className="flex-shrink-0 text-muted-foreground" />
                  </CardContent>
                </Card>
              </a>
            ))
          ) : (
            <Card><CardContent className="p-10 text-center text-sm text-muted-foreground">No certifications available for this role.</CardContent></Card>
          )}
        </motion.div>
      )}

      {tab === 'tips' && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid gap-3">
          {data.interview_tips?.length > 0 ? (
            data.interview_tips.map((tip, i) => (
              <Card key={i}>
                <CardContent className="flex items-start gap-4 p-4">
                  <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-success/10 text-sm font-bold text-success">{i + 1}</div>
                  <p className="pt-1 text-sm leading-relaxed text-foreground">{tip}</p>
                </CardContent>
              </Card>
            ))
          ) : (
            <Card><CardContent className="p-10 text-center text-sm text-muted-foreground">No interview tips available for this role.</CardContent></Card>
          )}

          <Card className="border-primary/30">
            <CardContent className="p-5">
              <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-primary"><MessageSquareQuote size={14} /> General Tips</p>
              {[
                "Research the company's tech stack and recent projects before the interview",
                "Prepare 2-3 examples from past projects using the STAR method",
                "Ask about the team's development process and tools they use",
                "Be honest about what you don't know — show willingness to learn",
              ].map((tip, i) => (
                <div key={i} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">→ {tip}</div>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      )}

      {state.projects && (
        <Card className="mt-6 border-primary/30">
          <CardContent className="p-5">
            <p className="mb-4 flex items-center gap-2 text-sm font-semibold text-foreground">
              Project Evidence <Badge>BETA</Badge>
            </p>
            {projectLoading && <p className="text-sm text-muted-foreground">Analysing project evidence…</p>}
            {projectError && <p className="text-sm text-danger">{projectError} Your skill coverage result is still valid.</p>}
            {projectData && (
              <>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {[
                    ['Skill coverage', projectData.skill_gap_score],
                    ['Project evidence', projectData.project_evidence_score],
                    ['Combined summary', projectData.combined_score],
                  ].map(([label, score], index) => (
                    <div key={label} className={index === 2 ? 'rounded-md bg-primary/10 p-4' : 'rounded-md bg-muted p-4'}>
                      <p className={index === 2 ? 'text-xs text-primary' : 'text-xs text-muted-foreground'}>{label}</p>
                      <p className={index === 2 ? 'text-2xl font-semibold text-primary' : 'text-2xl font-semibold text-foreground'}>{score.toFixed(0)}%</p>
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-xs text-muted-foreground">
                  Formula: 60% skill coverage + 40% project evidence. This Beta score measures evidence across building, AI, data, quality, and delivery; it is not a professional project assessment.
                </p>
                {projectData.project_skills?.length > 0 && (
                  <div className="mt-4">
                    <p className="mb-2 text-xs font-medium text-foreground">Skills parsed from your project</p>
                    <div className="flex flex-wrap gap-1.5">{projectData.project_skills.map(skill => <Badge key={skill} variant="muted">{skill}</Badge>)}</div>
                  </div>
                )}
                {projectData.evidence?.length > 0 && (
                  <div className="mt-4 space-y-1 border-t border-border pt-3 text-xs text-muted-foreground">
                    {projectData.evidence.map(item => <p key={item.skill}><strong className="text-foreground">{item.skill}:</strong> {item.evidence}</p>)}
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Action buttons */}
      <div className="mt-6 flex flex-wrap gap-3">
        <Button onClick={() => navigate('/roadmap', { state: { skills: state.skills, role: state.role } })}>
          Build Career Roadmap <ArrowRight size={15} />
        </Button>
        <Button variant="secondary" onClick={() => navigate('/courses', { state: { skills: data.missing_skills?.slice(0, 5), role: state.role } })}>
          <GraduationCap size={15} /> Find Courses
        </Button>
        <Button variant="secondary" onClick={() => navigate('/skill-roi', { state: { skills: state.skills, role: state.role } })}>
          <LineChart size={15} /> Skill ROI
        </Button>
        <Button variant="secondary" onClick={() => navigate(-1)}>
          <ArrowLeft size={15} /> Back
        </Button>
      </div>
    </motion.div>
  );
}
