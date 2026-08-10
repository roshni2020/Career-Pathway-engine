import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Briefcase, MapPin, ExternalLink, DollarSign } from 'lucide-react';
import { getRoles, getJobPostings } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { getLastQuery } from '../lib/utils';

function timeAgo(iso) {
  if (!iso) return null;
  const days = Math.floor((Date.now() - new Date(iso)) / 86400000);
  if (days <= 0) return 'today';
  if (days === 1) return '1 day ago';
  return `${days} days ago`;
}

function ListingCard({ job }) {
  return (
    <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="mb-3 block">
      <Card className="transition-colors hover:border-primary/40">
        <CardContent className="p-4">
          <div className="mb-1 flex items-start justify-between gap-3">
            <p className="font-medium text-foreground">{job.title}</p>
            <ExternalLink size={14} className="mt-0.5 flex-shrink-0 text-muted-foreground" />
          </div>
          <p className="mb-2 text-sm text-muted-foreground">{job.company}</p>
          <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
            {job.location && <span className="flex items-center gap-1"><MapPin size={11} /> {job.location}</span>}
            {job.salary_min && (
              <span className="flex items-center gap-1">
                <DollarSign size={11} /> {Math.round(job.salary_min).toLocaleString()}
                {job.salary_max ? `–${Math.round(job.salary_max).toLocaleString()}` : ''}
              </span>
            )}
            {timeAgo(job.created) && <span>{timeAgo(job.created)}</span>}
          </div>
        </CardContent>
      </Card>
    </a>
  );
}

export default function JobPostings() {
  const lastQuery = getLastQuery();
  const [role,     setRole]     = useState(lastQuery?.role || '');
  const [location, setLocation] = useState('');
  const [roles,    setRoles]    = useState([]);
  const [data,     setData]     = useState(null);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState('');

  useEffect(() => {
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
  }, []);

  const search = () => {
    if (!role.trim()) { setError('Enter a role to search.'); return; }
    setError('');
    setLoading(true);
    setData(null);
    getJobPostings({ target_role: role, location: location.trim() || undefined })
      .then(r => setData(r.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not fetch job postings'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (role) search();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <Briefcase size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Job Postings</h1>
          <p className="text-sm text-muted-foreground">Real, live listings — apply directly, no middleman.</p>
        </div>
      </div>

      <Card className="mb-6">
        <CardContent className="flex flex-wrap items-end gap-4 p-5">
          <div className="min-w-52 flex-1">
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">ROLE</label>
            <input list="roles-list" placeholder="e.g. Software Developers" value={role} onChange={e => setRole(e.target.value)} />
            <datalist id="roles-list">{roles.map(r => <option key={r} value={r} />)}</datalist>
          </div>
          <div className="min-w-40 flex-1">
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">LOCATION (optional)</label>
            <input placeholder="e.g. Remote, New York" value={location} onChange={e => setLocation(e.target.value)} />
          </div>
          <Button onClick={search} disabled={loading}>{loading ? 'Searching...' : 'Search →'}</Button>
        </CardContent>
      </Card>

      {error && <p className="mb-4 text-sm text-danger">{error}</p>}
      {loading && <div className="spinner" style={{ marginTop: 40 }} />}

      {data && (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          <div className="md:col-span-2">
            {data.listings.length > 0 ? (
              data.listings.map((job, i) => <ListingCard key={i} job={job} />)
            ) : (
              <Card><CardContent className="p-10 text-center text-sm text-muted-foreground">No live postings found — try a broader role or a different location.</CardContent></Card>
            )}
          </div>

          <div>
            <p className="mb-3 text-xs font-semibold text-muted-foreground">MORE PLACES TO LOOK</p>
            <Card>
              <CardContent className="space-y-1 p-3">
                {data.search_sites.map(site => (
                  <a
                    key={site.name} href={site.url} target="_blank" rel="noopener noreferrer"
                    className="flex items-center justify-between rounded-md px-2 py-2 text-sm text-foreground transition-colors hover:bg-muted"
                  >
                    {site.name} <ExternalLink size={13} className="text-muted-foreground" />
                  </a>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </motion.div>
  );
}
