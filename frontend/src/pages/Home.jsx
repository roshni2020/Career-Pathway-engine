import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { CheckCircle2, FileText, ArrowRight } from 'lucide-react';
import { getProfile, getRoles, uploadResume } from '../api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { ErrorText } from '../components/ui/feedback';
import { cn, saveLastQuery } from '../lib/utils';

const splitSkills = value => value.split(',').map(skill => skill.trim()).filter(Boolean);

export default function Home() {
  const navigate = useNavigate();
  const fileRef = useRef();
  const [skills, setSkills] = useState('');
  const [role, setRole] = useState('');
  const [roles, setRoles] = useState([]);
  const [projects, setProjects] = useState('');
  const [savedProfile, setSavedProfile] = useState(null);
  const [parsed, setParsed] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getRoles().then(response => setRoles(response.data.roles)).catch(() => {});
    const userId = localStorage.getItem('user_id');
    if (!userId) return;
    getProfile(userId).then(({ data }) => {
      if (!data.skills?.length) return;
      setSavedProfile(data);
      setSkills(data.skills.join(', '));
      if (data.target_role) setRole(data.target_role);
    }).catch(() => {});
  }, []);

  const handleFile = async file => {
    if (!file?.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF file.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const response = await uploadResume(file, role);
      setParsed(response.data);
      setSavedProfile({
        skills: response.data.skills,
        source: 'resume_upload',
        resume_filename: file.name,
        target_role: role,
      });
      setSkills(response.data.skills.join(', '));
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Could not parse this résumé.');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyse = () => {
    const skillList = splitSkills(skills);
    if (!skillList.length || !role.trim()) {
      setError('Enter at least one skill and select a target role.');
      return;
    }
    saveLastQuery(skillList, role);
    navigate('/analysis', {
      state: { skills: skillList, role: role.trim(), projects: projects.trim() },
    });
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto max-w-3xl px-6 py-10">
      <div className="mb-8">
        <h1 className="mb-2 font-['DM_Serif_Display'] text-4xl text-foreground">
          New <span className="text-primary">career analysis</span>
        </h1>
        <p className="max-w-xl text-sm text-muted-foreground">
          Type your skills or load them from a PDF. Add project details for a separate evidence score.
        </p>
      </div>

      {savedProfile?.skills?.length > 0 && (
        <Card className="mb-4 border-success/30 bg-success/5">
          <CardContent className="p-4">
            <p className="flex items-center gap-1.5 text-sm font-medium text-success">
              <CheckCircle2 size={15} /> Saved skills loaded
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              {savedProfile.resume_filename || 'Manually entered profile'} · {savedProfile.skills.length} skills
              {savedProfile.target_role && ` · ${savedProfile.target_role}`}
            </p>
          </CardContent>
        </Card>
      )}

      <Card className="mb-4">
        <CardContent className="space-y-5 p-5">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">TARGET ROLE</label>
            <input list="roles-list" placeholder="e.g. AI Engineer, Data Scientist" value={role} onChange={event => setRole(event.target.value)} />
            <datalist id="roles-list">{roles.map(item => <option key={item} value={item} />)}</datalist>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-muted-foreground">YOUR SKILLS</label>
            <textarea
              rows={3}
              placeholder="Python, SQL, Git, FastAPI, Docker"
              value={skills}
              onChange={event => setSkills(event.target.value)}
              className="resize-y"
            />
            <p className="mt-1 text-xs text-muted-foreground">Comma-separated. Typed skills work without uploading a résumé.</p>
          </div>

          <div
            onClick={() => fileRef.current.click()}
            onDragOver={event => { event.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={event => { event.preventDefault(); setDragOver(false); handleFile(event.dataTransfer.files[0]); }}
            className={cn('cursor-pointer rounded-md border border-dashed p-4 transition-colors', dragOver ? 'border-primary bg-primary/5' : 'border-border')}
          >
            <input type="file" accept=".pdf" ref={fileRef} className="hidden" onChange={event => handleFile(event.target.files[0])} />
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              <FileText size={17} />
              {loading ? 'Reading résumé…' : 'Optional: replace the typed skills by uploading a PDF'}
            </p>
            {parsed && <p className="mt-1 text-xs text-success">{parsed.skills.length} skills extracted from the PDF.</p>}
          </div>

          <div>
            <label className="mb-1.5 flex items-center gap-2 text-xs font-medium text-muted-foreground">
              PROJECT EVIDENCE (OPTIONAL) <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] text-primary">BETA</span>
            </label>
            <textarea
              rows={4}
              value={projects}
              onChange={event => setProjects(event.target.value)}
              placeholder="What did you build? Which tools did you use? How did you test or deploy it?"
            />
            <p className="mt-1 text-xs text-muted-foreground">
              If provided, results show skill coverage, project evidence, and the explicit 60/40 combined summary.
            </p>
          </div>
        </CardContent>
      </Card>

      {error && <div className="mb-4"><ErrorText>{error}</ErrorText></div>}

      <p className="mb-4 text-xs text-muted-foreground">
        Scores are learning guidance based on the evidence you provide. They are not hiring predictions and do not verify proficiency.
      </p>

      <Button onClick={handleAnalyse} disabled={loading} className="w-full">
        {projects.trim() ? 'Analyse skills + project evidence' : 'Analyse skill coverage'} <ArrowRight size={15} />
      </Button>
    </motion.div>
  );
}
