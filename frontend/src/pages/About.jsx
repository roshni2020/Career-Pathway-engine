import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Gauge, Route, GraduationCap, FileText, TrendingUp,
  MessageSquareQuote, ListChecks, Compass, FolderCheck,
} from 'lucide-react';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { sendFeedback } from '../api';

const FEATURES = [
  { icon: FileText,          title: 'Resume parsing',      desc: 'Upload a PDF and get your skills extracted automatically — no manual typing.' },
  { icon: Gauge,              title: 'Skill gap analysis',  desc: 'See exactly how you match a target role, backed by real O*NET occupational data.' },
  { icon: FolderCheck,         title: 'Project evidence',    desc: 'Add evidence from projects without allowing AI to invent the numerical score.' },
  { icon: Route,               title: 'Career roadmaps',     desc: 'A step-by-step path through realistic stepping-stone roles to your target job.' },
  { icon: GraduationCap,       title: 'Free course finder',  desc: 'Curated YouTube courses for each missing skill, ranked and explained.' },
  { icon: TrendingUp,          title: 'Live job market data', desc: 'Real posting counts and skill demand, not just static importance scores.' },
  { icon: Compass,             title: 'Hidden role discovery', desc: 'Roles you qualify for that you might not have considered.' },
  { icon: ListChecks,          title: 'Progress checklist',  desc: 'Track which skills you have actually learned on the way to your goal.' },
  { icon: MessageSquareQuote,  title: 'Career AI chat',      desc: 'Ask questions about roles, gaps, and roadmaps, grounded in your own profile.' },
];

export default function About() {
  const [feedback, setFeedback] = useState('');
  const [feedbackStatus, setFeedbackStatus] = useState('');
  const submitFeedback = async () => {
    try {
      const response = await sendFeedback({ message: feedback });
      setFeedback('');
      setFeedbackStatus(response.data.email_sent
        ? 'Thank you — your feedback was received and emailed.'
        : 'Thank you — your feedback was received.');
    } catch (e) {
      setFeedbackStatus(e.response?.data?.detail || 'Log in to send feedback.');
    }
  };
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
      className="mx-auto max-w-3xl px-8 py-16"
    >
      <div className="mb-10 text-center">
        <h1 className="mb-4 font-['DM_Serif_Display'] text-4xl leading-tight text-foreground">
          About <span className="text-primary">EvidPath</span>
        </h1>
        <p className="mx-auto max-w-xl text-base text-muted-foreground">
          Most career advice is generic. This tool isn't — it compares your actual skills
          against real occupational data and modern tech-role requirements, then shows you
          exactly what's missing and how to close the gap.
        </p>
      </div>

      <Card className="mb-8">
        <CardContent className="p-6">
          <h2 className="mb-2 text-lg font-semibold text-foreground">The idea</h2>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Job descriptions list requirements; they rarely tell you how close you already are,
            or what to learn next in what order. EvidPath closes that loop: parse a resume or
            list your skills, pick a target role — from the U.S. Department of Labor's O*NET
            database or a curated set of modern tech roles (AI Engineer, DevOps, Data Engineer,
            and more) — and get a match score, a ranked list of skills to learn, a roadmap of
            realistic stepping-stone roles, free courses for each gap, and live job-market
            demand to sanity-check that the role is actually worth targeting.
          </p>
        </CardContent>
      </Card>

      <h2 className="mb-4 text-lg font-semibold text-foreground">What's inside</h2>
      <div className="mb-10 grid grid-cols-1 gap-4 sm:grid-cols-2">
        {FEATURES.map(({ icon: Icon, title, desc }) => (
          <Card key={title}>
            <CardContent className="flex gap-3 p-4">
              <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
                <Icon size={16} />
              </div>
              <div>
                <p className="mb-0.5 text-sm font-medium text-foreground">{title}</p>
                <p className="text-xs leading-relaxed text-muted-foreground">{desc}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="border-primary/30 bg-primary/5">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 p-6">
          <div>
            <p className="text-sm font-medium text-foreground">Sign in to build your evidence-based career plan.</p>
            <p className="text-xs text-muted-foreground">Your résumé-derived skills, target roles, analyses, and checklist stay tied to your profile.</p>
          </div>
          <div className="flex gap-2">
            <Link to="/analyze"><Button variant="secondary">New analysis</Button></Link>
            <Link to="/login"><Button>Log in / Sign up</Button></Link>
          </div>
        </CardContent>
      </Card>
      <Card className="mt-6">
        <CardContent className="p-6">
          <h2 className="mb-2 text-lg font-semibold text-foreground">Send feedback</h2>
          <textarea rows={4} maxLength={3000} value={feedback} onChange={e => setFeedback(e.target.value)}
            placeholder="What worked, and what should improve?" />
          <Button className="mt-3" onClick={submitFeedback} disabled={!feedback.trim()}>Send feedback</Button>
          {feedbackStatus && <p className="mt-2 text-xs text-muted-foreground">{feedbackStatus}</p>}
        </CardContent>
      </Card>
    </motion.div>
  );
}
