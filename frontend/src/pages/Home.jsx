import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FileText, CheckCircle2, Route, Compass, ArrowRight } from 'lucide-react';
import { uploadResume, getRoles, getProfile, analyzeProjects } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { ErrorText } from '../components/ui/feedback';
import { cn, saveLastQuery } from '../lib/utils';

export default function Home() {
  const navigate   = useNavigate();
  const fileRef    = useRef();
  const [skills,   setSkills]   = useState('');
  const [role,     setRole]     = useState('');
  const [roles,    setRoles]    = useState([]);
  const [loading,  setLoading]  = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [parsed,   setParsed]   = useState(null);
  const [error,    setError]    = useState('');
  const [projects, setProjects] = useState('');
  const [evidence, setEvidence] = useState([]);
  const [projectSummary, setProjectSummary] = useState(null);
  const [savedProfile, setSavedProfile] = useState(null);

  React.useEffect(() => {
    getRoles().then(r => setRoles(r.data.roles)).catch(() => {});
    const userId = localStorage.getItem('user_id');
    if (userId) getProfile(userId).then(({ data }) => {
      if (!data.skills?.length) return;
      setSavedProfile(data);
      setSkills(data.skills.join(', '));
      if (data.target_role) setRole(data.target_role);
    }).catch(() => {});
  }, []);

  const handleAnalyse = () => {
    if (!skills.trim() || !role.trim()) {
      setError('Please enter your skills and select a target role.');
      return;
    }
    const skillList = skills.split(',').map(s => s.trim()).filter(Boolean);
    saveLastQuery(skillList, role);
    navigate('/analysis', { state: { skills: skillList, role } });
  };

  const handleFile = async (file) => {
    if (!file || !file.name.endsWith('.pdf')) {
      setError('Please upload a PDF file.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await uploadResume(file, role);
      setParsed(res.data);
      setSavedProfile({ skills: res.data.skills, source: 'resume_upload', resume_filename: file.name });
      setSkills(res.data.skills.join(', '));
    } catch (e) {
      setError(e.response?.data?.detail || (e.request
        ? 'Could not reach the EvidPath API. Please try again.'
        : 'Could not parse resume.'));
    }
    setLoading(false);
  };

  const handleProjects = async () => {
    if (!projects.trim() || !role.trim()) {
      setError('Enter project details and select a target role first.'); return;
    }
    setLoading(true); setError('');
    try {
      const resumeSkills = skills.split(',').map(s => s.trim()).filter(Boolean);
      const res = await analyzeProjects({
        resume_skills: resumeSkills, target_role: role, project_descriptions: projects,
      });
      setEvidence(res.data.evidence);
      setProjectSummary(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || 'Project analysis failed. Log in and try again.');
    }
    setLoading(false);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
      className="mx-auto max-w-3xl px-8 py-16"
    >
      {/* Hero */}
      <div className="mb-10 text-center">
        <h1 className="mb-4 font-['DM_Serif_Display'] text-5xl leading-tight text-foreground">
          Know Your <span className="text-primary">Career Gap</span>
        </h1>
        <p className="mx-auto max-w-lg text-base text-muted-foreground">
          Upload your CV or type your skills. Get a personalised skill gap analysis,
          career roadmap, and free course recommendations — powered by real occupational data.
        </p>
      </div>

      {savedProfile?.skills?.length > 0 && !parsed && (
        <Card className="mb-4 border-success/30 bg-success/5">
          <CardContent className="p-5">
            <p className="text-sm font-medium text-success">Saved profile loaded</p>
            <p className="mt-1 text-xs text-muted-foreground">
              {savedProfile.resume_filename || 'Your saved skills'} · {savedProfile.skills.length} skills
              {savedProfile.target_role && ` · ${savedProfile.target_role}`}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Upload zone */}
      <Card
        onClick={() => fileRef.current.click()}
        onDragOver={e => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={e => { e.preventDefault(); setDragOver(false); handleFile(e.dataTransfer.files[0]); }}
        className={cn(
          'mb-4 cursor-pointer border-2 border-dashed text-center transition-colors',
          dragOver ? 'border-primary bg-primary/5' : 'border-border'
        )}
      >
        <CardContent className="p-8">
          <input type="file" accept=".pdf" ref={fileRef} className="hidden" onChange={e => handleFile(e.target.files[0])} />
          {loading ? (
            <div className="spinner" />
          ) : (
            <>
              <FileText className="mx-auto mb-2 text-muted-foreground" size={28} />
              <p className="text-sm text-muted-foreground">
                Drop your CV here or <span className="font-medium text-primary">click to upload</span>
              </p>
              <p className="mt-1 text-xs text-muted-foreground">PDF only</p>
            </>
          )}
        </CardContent>
      </Card>

      {/* Parsed result */}
      {parsed && (
        <Card className="mb-4 border-success/30 bg-success/5">
          <CardContent className="p-5">
            <p className="mb-1.5 flex items-center gap-1.5 text-sm font-medium text-success">
              <CheckCircle2 size={15} /> Resume parsed — {parsed.skills.length} skills extracted, {parsed.mapped_skills.length} mapped to O*NET
            </p>
            <p className="text-xs text-muted-foreground">{parsed.summary}</p>
            <p className="mt-1 text-xs text-muted-foreground">Seniority: {parsed.seniority_level} · {parsed.years_experience} years experience</p>
          </CardContent>
        </Card>
      )}

      {/* Manual input */}
      <Card className="mb-4">
        <CardContent className="space-y-4 p-5">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">YOUR SKILLS (comma separated)</label>
            <textarea
              rows={3}
              placeholder="e.g. Python, SQL, Critical Thinking, Data Analysis, Machine Learning"
              value={skills}
              onChange={e => setSkills(e.target.value)}
              className="resize-y"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">PROJECT EVIDENCE (optional)</label>
            <textarea rows={5} value={projects} onChange={e => setProjects(e.target.value)}
              placeholder="Describe what you built, the tools you used, and how you tested or deployed it." />
            <Button variant="secondary" onClick={handleProjects} disabled={loading} className="mt-2">
              Analyse project evidence
            </Button>
            {evidence.length > 0 && (
              <div className="mt-3 space-y-1 text-xs text-muted-foreground">
                {evidence.map(item => <p key={item.skill}><strong>{item.skill}:</strong> {item.evidence}</p>)}
              </div>
            )}
            {projectSummary && (
              <p className="mt-3 text-sm font-medium text-primary">
                Combined summary: {projectSummary.combined_score}% ({projectSummary.skill_gap_score}% skill coverage × 60% + {projectSummary.project_evidence_score}% project evidence × 40%)
              </p>
            )}
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">TARGET ROLE</label>
            <input
              list="roles-list"
              placeholder="e.g. Software Developers, Data Scientists..."
              value={role}
              onChange={e => setRole(e.target.value)}
            />
            <datalist id="roles-list">{roles.map(r => <option key={r} value={r} />)}</datalist>
          </div>
        </CardContent>
      </Card>

      {error && <div className="mb-4"><ErrorText>{error}</ErrorText></div>}

      <p className="mb-4 text-xs text-muted-foreground">
        This score is learning guidance based on parsed or entered evidence. It is not a hiring prediction and does not verify proficiency, experience level, or suitability for a specific job.
      </p>

      {/* Action buttons */}
      <div className="flex flex-wrap gap-3">
        <Button onClick={handleAnalyse} className="flex-1">
          Analyse Skill Gap <ArrowRight size={15} />
        </Button>
        <Button
          variant="secondary"
          onClick={() => {
            const skillList = skills.split(',').map(s => s.trim()).filter(Boolean);
            saveLastQuery(skillList, role);
            navigate('/roadmap', { state: { skills: skillList, role } });
          }}
        >
          <Route size={15} /> Build Roadmap
        </Button>
        <Button
          variant="secondary"
          onClick={() => {
            const skillList = skills.split(',').map(s => s.trim()).filter(Boolean);
            saveLastQuery(skillList, role);
            navigate('/discover', { state: { skills: skillList } });
          }}
        >
          <Compass size={15} /> Discover Roles
        </Button>
      </div>
    </motion.div>
  );
}
