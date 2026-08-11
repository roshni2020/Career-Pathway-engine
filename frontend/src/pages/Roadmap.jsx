import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import ReactFlow, { Background, Controls, MiniMap, useNodesState, useEdgesState } from 'reactflow';
import 'reactflow/dist/style.css';
import { Route as RouteIcon, Sparkles, GraduationCap } from 'lucide-react';
import { getProfile, getRoadmap } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { cn, getLastQuery } from '../lib/utils';

// Custom node component — reads the new design tokens instead of the old
// dark-theme accent variables, so it matches the light/dark app shell.
function CareerNode({ data }) {
  const styles = {
    start:          { border: 'border-primary',  bg: 'bg-primary/5',  label: 'text-primary',  text: 'YOU' },
    stepping_stone: { border: 'border-warning',   bg: 'bg-warning/5',  label: 'text-warning-foreground', text: 'STEP' },
    target:         { border: 'border-success',   bg: 'bg-success/5',  label: 'text-success',  text: 'GOAL' },
  };
  const s = styles[data.type] || styles.stepping_stone;

  return (
    <div className={cn('min-w-[200px] max-w-[260px] rounded-xl border-2 bg-card p-4', s.border, s.bg)}>
      <div className={cn('mb-1 text-[10px] font-bold tracking-wider', s.label)}>{s.text}</div>
      <div className="mb-1 text-sm font-semibold text-foreground">{data.role}</div>
      <div className={cn('mb-2 text-sm', s.label)}>{data.score}% skill coverage</div>
      {data.skills_to_learn?.length > 0 && (
        <div className="text-xs text-muted-foreground">Learn: {data.skills_to_learn.map(s => s.Skill).join(', ')}</div>
      )}
    </div>
  );
}

const nodeTypes = { careerNode: CareerNode };

export default function Roadmap() {
  const { state: routeState } = useLocation();
  const navigate   = useNavigate();
  const [state, setState] = useState(() => (routeState?.skills && routeState?.role) ? routeState : getLastQuery());
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');
  const [nodes,   setNodes,   onNodesChange] = useNodesState([]);
  const [edges,   setEdges,   onEdgesChange] = useEdgesState([]);

  useEffect(() => {
    if (!state?.skills?.length || !state?.role) {
      const userId = localStorage.getItem('user_id');
      if (!userId) { navigate('/login'); return; }
      getProfile(userId)
        .then(({ data: profile }) => {
          if (profile.skills?.length && profile.target_role) {
            setState({ skills: profile.skills, role: profile.target_role });
          } else {
            setError('Run a New Analysis first so your roadmap has skills and a target role.');
            setLoading(false);
          }
        })
        .catch(() => { setError('Could not load your saved profile.'); setLoading(false); });
      return;
    }

    setLoading(true);
    getRoadmap({ skills: state.skills, target_role: state.role, n_steps: 3, explain: false })
      .then(r => {
        setData(r.data);
        const flowNodes = r.data.nodes.map((n, i) => ({
          id: n.id, type: 'careerNode', position: { x: i * 300, y: 100 }, data: { ...n },
        }));
        const flowEdges = r.data.edges.map((e, i) => ({
          id: `e${i}`, source: e.from, target: e.to, animated: true,
          style: { stroke: '#4F46E5', strokeWidth: 2 },
          markerEnd: { type: 'arrowclosed', color: '#4F46E5' },
        }));
        setNodes(flowNodes);
        setEdges(flowEdges);
      })
      .catch(e => setError(e.response?.data?.detail || 'Could not build roadmap'))
      .finally(() => setLoading(false));
  }, [navigate, setEdges, setNodes, state]);

  if (loading) return <div className="spinner" style={{ marginTop: 80 }} />;
  if (error) return (
    <div className="mx-auto max-w-lg p-10 text-center">
      <p className="mb-4 text-danger">{error}</p>
      <Button onClick={() => navigate('/analyze')}>Start New Analysis</Button>
    </div>
  );
  if (!data)   return null;

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-5xl p-8">
      <div className="mb-8 flex items-center gap-2">
        <RouteIcon size={22} className="text-primary" />
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Career Roadmap</h1>
          <p className="text-sm text-muted-foreground">
            Your path to <strong className="text-foreground">{data.target_role}</strong>
            &nbsp;· Current skill coverage {data.user_score?.toFixed(1)}%
          </p>
          {data.projected_score != null && (
            <p className="text-xs text-muted-foreground">
              Complete the shown phases to reach about {data.projected_score.toFixed(1)}% coverage.
              {data.remaining_skill_count > 0 && ` ${data.remaining_skill_count} lower-priority skills remain after these phases.`}
            </p>
          )}
        </div>
      </div>

      {/* React Flow Graph */}
      <Card className="mb-6 h-[380px] overflow-hidden">
        <ReactFlow
          nodes={nodes} edges={edges}
          onNodesChange={onNodesChange} onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes} fitView attributionPosition="bottom-right"
        >
          <Background color="#E4E1D8" gap={20} />
          <Controls />
          <MiniMap nodeColor="#4F46E5" maskColor="rgba(0,0,0,0.06)" />
        </ReactFlow>
      </Card>

      {/* AI Narrative */}
      {data.narrative && (
        <Card className="mb-6 border-primary/30 bg-primary/5">
          <CardContent className="p-5">
            <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-primary"><Sparkles size={13} /> AI CAREER NARRATIVE</p>
            <p className="text-sm leading-relaxed text-foreground">{data.narrative}</p>
          </CardContent>
        </Card>
      )}

      {/* Step by step */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {data.nodes.map(n => (
          <Card key={n.id} className={cn(
            n.type === 'target' ? 'border-success/40' : n.type === 'start' ? 'border-primary/40' : 'border-warning/40'
          )}>
            <CardContent className="p-4">
              <p className={cn(
                'mb-1.5 text-[11px] font-bold tracking-wider',
                n.type === 'target' ? 'text-success' : n.type === 'start' ? 'text-primary' : 'text-warning-foreground'
              )}>
                {n.type === 'start' ? 'YOU NOW' : n.type === 'target' ? 'GOAL' : 'STEP'}
              </p>
              <p className="mb-1 font-medium text-foreground">{n.role}</p>
              <p className="mb-2 text-sm text-muted-foreground">{n.score}% skill coverage</p>
              {n.skills_to_learn?.length > 0 && (
                <>
                  <p className="mb-1.5 text-xs text-muted-foreground">Skills to learn:</p>
                  <div className="flex flex-wrap gap-1">
                    {n.skills_to_learn.map(s => <Badge key={s.Skill} variant="success">{s.Skill}</Badge>)}
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="flex gap-3">
        <Button onClick={() => navigate('/courses', {
          state: { skills: data.nodes.flatMap(n => n.skills_to_learn.map(s => s.Skill)), role: state.role }
        })}>
          <GraduationCap size={15} /> Find Courses for These Skills
        </Button>
        <Button variant="secondary" onClick={() => navigate(-1)}>← Back</Button>
      </div>
    </motion.div>
  );
}
