import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Layers, Award, MessageSquareQuote, ExternalLink, Gauge, Info } from 'lucide-react';
import { getRoles, getOverview } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';

function SkillList({ skills }) {
  return (
    <div className="space-y-1.5">
      {skills.map(s => (
        <div key={s.Skill} className="flex items-center gap-3 border-b border-border py-1.5 text-sm last:border-0">
          <span className="flex-1 text-foreground">{s.Skill}</span>
          <Badge>{typeof s.Importance === 'number' ? s.Importance.toFixed(2) : s.Importance} / 5</Badge>
        </div>
      ))}
    </div>
  );
}

export default function RoleOverview() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [initialRole] = useState(() => searchParams.get('role'));
  const [roles,   setRoles]   = useState([]);
  const [role,    setRole]    = useState(searchParams.get('role') || '');
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  useEffect(() => {
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
  }, []);

  const search = (targetRole) => {
    const r = targetRole ?? role;
    if (!r.trim()) { setError('Enter a role to look up.'); return; }
    setError(''); setLoading(true); setData(null);
    getOverview({ role_name: r })
      .then(res => setData(res.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not load role overview'))
      .finally(() => setLoading(false));
  };

  // Auto-search if a role came in via ?role= link from another page
  useEffect(() => {
    if (!initialRole) return;
    setLoading(true);
    getOverview({ role_name: initialRole })
      .then(res => setData(res.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not load role overview'))
      .finally(() => setLoading(false));
  }, [initialRole]);

  const isCustom       = data?.source === 'custom';
  const found          = data && (data.found_in_occupation_data || data.found_in_career_dataset);
  const notFound       = data && !found;
  const hasExactSkills = data && found && data.has_exact_skill_data;
  const hasFallback    = data && data.found_in_occupation_data && !data.has_exact_skill_data;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Layers size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Role Overview</h1>
          <p className="text-sm text-muted-foreground">Look up any role's full description, skill profile, and certifications</p>
        </div>
      </div>

      <Card className="mb-6">
        <CardContent className="p-5">
          <label className="mb-1.5 block text-xs font-medium text-muted-foreground">ROLE</label>
          <div className="flex gap-3">
            <input
              list="overview-roles" value={role} onChange={e => setRole(e.target.value)}
              placeholder="e.g. Data Scientist, AI Engineer..."
              onKeyDown={e => e.key === 'Enter' && search()}
            />
            <datalist id="overview-roles">{roles.map(r => <option key={r} value={r} />)}</datalist>
            <Button onClick={() => search()} disabled={loading} className="flex-shrink-0">
              {loading ? 'Loading...' : 'View'}
            </Button>
          </div>
          {error && <p className="mt-3 text-sm text-danger">{error}</p>}
        </CardContent>
      </Card>

      {loading && <div className="spinner" />}

      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
          {/* Not found — known gap for newer roles with no O*NET occupation entry */}
          {notFound && (
            <Card className="border-warning/40 bg-warning/5">
              <CardContent className="flex items-start gap-3 p-5">
                <Info size={18} className="mt-0.5 flex-shrink-0 text-warning-foreground" />
                <div>
                  <p className="text-sm font-medium text-foreground">No description available yet for "{data.searched_role}"</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    This role doesn't have an occupation-dataset entry yet, but skill-gap analysis and roadmaps still work for it.
                  </p>
                  <Button
                    variant="secondary" size="sm" className="mt-3"
                    onClick={() => navigate('/', { state: {} })}
                  >
                    Run a skill-gap analysis instead
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Custom role (AI Engineer, MLOps Engineer, etc.) */}
          {isCustom && (
            <>
              <Card>
                <CardContent className="p-5">
                  <div className="mb-2 flex items-center gap-2">
                    <h2 className="text-xl font-semibold text-foreground">{data.role}</h2>
                    <Badge>Custom Role</Badge>
                  </div>
                  <p className="mb-3 text-sm leading-relaxed text-muted-foreground">{data.description}</p>
                  <div className="flex flex-wrap gap-4 text-xs text-muted-foreground">
                    <span>Experience: {data.experience_years}</span>
                    <span>Levels: {data.seniority_levels?.join(', ')}</span>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-5">
                  <p className="mb-3 text-sm font-semibold text-foreground">Technical skills</p>
                  <div className="flex flex-wrap gap-1.5">
                    {data.technical_skills?.map(s => <Badge key={s} variant="default">{s}</Badge>)}
                  </div>
                  {data.soft_skills?.length > 0 && (
                    <>
                      <p className="mb-3 mt-4 text-sm font-semibold text-foreground">Soft skills</p>
                      <div className="flex flex-wrap gap-1.5">
                        {data.soft_skills.map(s => <Badge key={s} variant="muted">{s}</Badge>)}
                      </div>
                    </>
                  )}
                </CardContent>
              </Card>

              {data.certifications?.length > 0 && (
                <Card>
                  <CardContent className="p-5">
                    <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-foreground"><Award size={15} /> Certifications</p>
                    <div className="grid gap-2">
                      {data.certifications.map((cert, i) => (
                        <a key={i} href={cert.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 rounded-md border border-border p-3 transition-colors hover:border-primary/40">
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium text-foreground">{cert.name}</p>
                            <p className="text-xs text-muted-foreground">{cert.provider}</p>
                          </div>
                          <Badge variant={cert.free ? 'success' : 'warning'}>{cert.free ? 'FREE' : 'PAID'}</Badge>
                          <ExternalLink size={13} className="flex-shrink-0 text-muted-foreground" />
                        </a>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}

              {data.interview_tips?.length > 0 && (
                <Card>
                  <CardContent className="p-5">
                    <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-foreground"><MessageSquareQuote size={15} /> Interview tips</p>
                    {data.interview_tips.map((tip, i) => (
                      <div key={i} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">→ {tip}</div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </>
          )}

          {/* O*NET role with exact skill data */}
          {hasExactSkills && (
            <>
              <Card>
                <CardContent className="p-5">
                  <h2 className="mb-2 text-xl font-semibold text-foreground">{data.matched_role}</h2>
                  <p className="text-sm leading-relaxed text-muted-foreground">{data.description}</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-foreground"><Gauge size={15} /> Skill profile ({data.skills.length})</p>
                  <SkillList skills={data.skills} />
                </CardContent>
              </Card>
            </>
          )}

          {/* O*NET role, no exact skill row — nearest matches instead */}
          {hasFallback && (
            <>
              <Card>
                <CardContent className="p-5">
                  <h2 className="mb-2 text-xl font-semibold text-foreground">{data.matched_role}</h2>
                  <p className="text-sm leading-relaxed text-muted-foreground">{data.description}</p>
                  <p className="mt-3 text-xs text-muted-foreground">No exact skill breakdown for this title — showing the closest matching roles instead.</p>
                </CardContent>
              </Card>
              {data.closest_roles_with_skills?.map(r => (
                <Card key={r}>
                  <CardContent className="p-5">
                    <p className="mb-3 text-sm font-semibold text-foreground">{r}</p>
                    <SkillList skills={data.fallback_skills?.[r] || []} />
                  </CardContent>
                </Card>
              ))}
            </>
          )}
        </motion.div>
      )}
    </motion.div>
  );
}
