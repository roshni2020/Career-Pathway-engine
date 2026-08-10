import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Compass, TrendingUp } from 'lucide-react';
import { getRoles, getJobDemand } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';

export default function JobMarket() {
  const [roles,   setRoles]   = useState([]);
  const [role,    setRole]    = useState('');
  const [skills,  setSkills]  = useState('');
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  useEffect(() => {
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
  }, []);

  const handleSearch = () => {
    if (!role.trim()) { setError('Enter a role to search.'); return; }
    setError('');
    setLoading(true);
    setData(null);
    const skillList = skills.split(',').map(s => s.trim()).filter(Boolean);
    getJobDemand({ target_role: role, skills: skillList.length ? skillList : undefined })
      .then(r => setData(r.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not fetch live job data'))
      .finally(() => setLoading(false));
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Compass size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Live Job Market</h1>
          <p className="text-sm text-muted-foreground">Real-time posting counts from Adzuna — see current demand for a role and its skills.</p>
        </div>
      </div>

      <Card className="mb-6">
        <CardContent className="space-y-4 p-5">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">ROLE</label>
            <input list="roles-list" placeholder="e.g. Software Developers, Data Scientists..." value={role} onChange={e => setRole(e.target.value)} />
            <datalist id="roles-list">{roles.map(r => <option key={r} value={r} />)}</datalist>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">SKILLS (optional, comma separated — shows demand per skill)</label>
            <input placeholder="e.g. Python, Critical Thinking" value={skills} onChange={e => setSkills(e.target.value)} />
          </div>

          <Button onClick={handleSearch} disabled={loading}>
            {loading ? 'Searching...' : 'Search Live Postings →'}
          </Button>
        </CardContent>
      </Card>

      {error && <p className="mb-4 text-sm text-danger">{error}</p>}
      {loading && <div className="spinner" style={{ marginTop: 40 }} />}

      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <Card>
            <CardContent className="flex flex-wrap items-center gap-6 p-5">
              <div>
                <p className="mb-1 flex items-center gap-1 text-xs font-semibold text-muted-foreground"><TrendingUp size={12} /> LIVE POSTINGS</p>
                <p className="text-2xl font-semibold text-foreground">{data.live_postings.toLocaleString()}</p>
                <p className="text-xs text-muted-foreground">for "{data.target_role}"</p>
              </div>
              {data.skill_demand && (
                <div className="min-w-60 flex-1">
                  <p className="mb-2 text-xs font-semibold text-muted-foreground">DEMAND BY SKILL</p>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(data.skill_demand)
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
        </motion.div>
      )}
    </motion.div>
  );
}
