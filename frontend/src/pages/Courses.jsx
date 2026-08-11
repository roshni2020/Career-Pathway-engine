import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { GraduationCap, Sparkles, Eye } from 'lucide-react';
import { getCourses, getProfile } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { getLastQuery } from '../lib/utils';

function CourseCard({ course }) {
  return (
    <a href={course.url} target="_blank" rel="noopener noreferrer" className="mb-3 block">
      <Card className="transition-colors hover:border-primary/40">
        <CardContent className="flex items-start justify-between gap-3 p-4">
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium text-foreground">{course.title}</p>
            <p className="text-xs text-muted-foreground">{course.channel}</p>
          </div>
          <div className="flex-shrink-0 text-right">
            <Badge variant="success" className="mb-1">{course.duration}</Badge>
            <p className="flex items-center gap-1 text-[11px] text-muted-foreground">
              <Eye size={11} /> {course.view_count?.toLocaleString()}
            </p>
          </div>
        </CardContent>
      </Card>
    </a>
  );
}

export default function Courses() {
  const { state: routeState } = useLocation();
  const navigate   = useNavigate();
  const [state, setState] = useState(() => routeState?.skills?.length ? routeState : getLastQuery());
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  useEffect(() => {
    if (!state?.skills?.length) {
      const userId = localStorage.getItem('user_id');
      if (!userId) { navigate('/login'); return; }
      getProfile(userId)
        .then(({ data: profile }) => {
          if (profile.skills?.length) {
            setState({ skills: profile.skills, role: profile.target_role });
          } else {
            setError('Run a New Analysis first so courses can use your missing skills.');
            setLoading(false);
          }
        })
        .catch(() => { setError('Could not load your saved profile.'); setLoading(false); });
      return;
    }

    setLoading(true);
    getCourses({ skills: state.skills.slice(0, 6), target_role: state.role, explain: true, max_per_skill: 2 })
      .then(r => setData(r.data))
      .catch(e => setError(e.response?.data?.detail || 'Could not fetch courses'))
      .finally(() => setLoading(false));
  }, [navigate, state]);

  if (loading) return (
    <div className="py-24 text-center">
      <div className="spinner" />
      <p className="mt-4 text-sm text-muted-foreground">Fetching courses from YouTube...</p>
    </div>
  );
  if (error) return (
    <div className="mx-auto max-w-lg p-10 text-center">
      <p className="mb-4 text-danger">{error}</p>
      <Button onClick={() => navigate('/analyze')}>Start New Analysis</Button>
    </div>
  );
  if (!data) return null;

  const skills = Object.keys(data.courses_by_skill);

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <GraduationCap size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Learning Resources</h1>
          <p className="text-sm text-muted-foreground">
            Free YouTube courses for your missing skills
            {state.role && <> · targeting <strong className="text-foreground">{state.role}</strong></>}
          </p>
        </div>
      </div>

      {skills.map(skill => (
        <div key={skill} className="mb-8">
          <div className="mb-3 flex items-center gap-2">
            <h2 className="text-lg font-semibold text-foreground">{skill}</h2>
            <Badge>{data.courses_by_skill[skill]?.length || 0} courses</Badge>
          </div>

          {data.explanations?.[skill] && (
            <Card className="mb-3 border-primary/20 bg-primary/5">
              <CardContent className="p-4">
                <p className="flex items-start gap-1.5 text-sm leading-relaxed text-muted-foreground">
                  <Sparkles size={13} className="mt-0.5 flex-shrink-0 text-primary" /> {data.explanations[skill]}
                </p>
              </CardContent>
            </Card>
          )}

          {data.courses_by_skill[skill]?.length > 0
            ? data.courses_by_skill[skill].map((c, i) => <CourseCard key={i} course={c} />)
            : <p className="text-sm text-muted-foreground">No courses found for this skill.</p>}
        </div>
      ))}

      <Button variant="secondary" onClick={() => navigate(-1)}>← Back</Button>
    </motion.div>
  );
}
