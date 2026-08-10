import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Scale, Handshake } from 'lucide-react';
import { compareRoles, getRoles } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';

export default function Compare() {
  const [role1,   setRole1]   = useState('');
  const [role2,   setRole2]   = useState('');
  const [roles,   setRoles]   = useState([]);
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  useEffect(() => {
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
  }, []);

  const handleCompare = async () => {
    if (!role1 || !role2) { setError('Please select both roles.'); return; }
    if (role1 === role2)  { setError('Please select two different roles.'); return; }
    setLoading(true); setError(''); setData(null);
    try {
      const r = await compareRoles({ role1, role2 });
      setData(r.data);
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not compare roles');
    }
    setLoading(false);
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Scale size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Compare Roles</h1>
          <p className="text-sm text-muted-foreground">See skill overlap and differences between two career paths</p>
        </div>
      </div>

      <Card className="mb-6">
        <CardContent className="p-5">
          <div className="mb-4 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">ROLE 1</label>
              <input list="roles1" value={role1} onChange={e => setRole1(e.target.value)} placeholder="e.g. Software Developers" />
              <datalist id="roles1">{roles.map(r => <option key={r} value={r} />)}</datalist>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">ROLE 2</label>
              <input list="roles2" value={role2} onChange={e => setRole2(e.target.value)} placeholder="e.g. Database Administrators" />
              <datalist id="roles2">{roles.map(r => <option key={r} value={r} />)}</datalist>
            </div>
          </div>
          {error && <p className="mb-3 text-sm text-danger">{error}</p>}
          <Button onClick={handleCompare} disabled={loading}>
            {loading ? 'Comparing...' : 'Compare Roles →'}
          </Button>
        </CardContent>
      </Card>

      {loading && <div className="spinner" />}

      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <Card className="mb-6 border-primary/30 text-center">
            <CardContent className="p-8">
              <p className="mb-2 text-sm text-muted-foreground">Similarity Score</p>
              <p className="font-['DM_Serif_Display'] text-5xl text-primary">{data.similarity_score}%</p>
              <p className="mt-2 text-sm text-muted-foreground">of skills are shared between these roles</p>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <Card>
              <CardContent className="p-5">
                <p className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-success">
                  <Handshake size={15} /> Common ({data.common_skills.length})
                </p>
                {data.common_skills.map(s => (
                  <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <p className="mb-3 text-sm font-semibold text-warning-foreground">
                  Only in {data.role1.split(' ').slice(0, 2).join(' ')} ({data.only_role1.length})
                </p>
                {data.only_role1.length > 0
                  ? data.only_role1.map(s => <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>)
                  : <p className="text-sm text-muted-foreground">None unique</p>}
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <p className="mb-3 text-sm font-semibold text-primary">
                  Only in {data.role2.split(' ').slice(0, 2).join(' ')} ({data.only_role2.length})
                </p>
                {data.only_role2.length > 0
                  ? data.only_role2.map(s => <div key={s} className="border-b border-border py-1.5 text-sm text-muted-foreground last:border-0">{s}</div>)
                  : <p className="text-sm text-muted-foreground">None unique</p>}
              </CardContent>
            </Card>
          </div>
        </motion.div>
      )}
    </motion.div>
  );
}
