import React from 'react';
import { CheckCircle2, FileText, Route, ShieldCheck, Sparkles } from 'lucide-react';
import Login from './Login';

const BENEFITS = [
  ['Resume + project evidence', 'Extract supported skills without treating the result as a hiring prediction.'],
  ['Role-specific skill coverage', 'See what you already cover and which skills matter most next.'],
  ['Actionable learning roadmap', 'Move through prioritized learning phases instead of arbitrary job-title steps.'],
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-background px-6 py-10 lg:px-12">
      <header className="mx-auto mb-14 flex max-w-6xl items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary font-bold text-primary-foreground">E</div>
          <span className="font-['DM_Serif_Display'] text-xl">EvidPath</span>
        </div>
        <span className="text-sm text-muted-foreground">Free career-learning guidance</span>
      </header>

      <main className="mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-[1.15fr_0.85fr]">
        <section>
          <p className="mb-4 inline-flex items-center gap-2 rounded-full bg-primary/10 px-3 py-1 text-sm text-primary">
            <Sparkles size={14} /> Evidence-based career planning
          </p>
          <h1 className="mb-5 max-w-2xl font-['DM_Serif_Display'] text-5xl leading-tight text-foreground lg:text-6xl">
            Turn your experience into a clear learning plan.
          </h1>
          <p className="mb-8 max-w-xl text-lg text-muted-foreground">
            Upload your resume, explain what you built, and compare your evidence with a target role. Sign in to access every feature and save your progress.
          </p>
          <div className="grid gap-4 sm:grid-cols-3">
            {BENEFITS.map(([title, text], index) => {
              const Icon = [FileText, ShieldCheck, Route][index];
              return (
                <div key={title} className="rounded-xl border border-border bg-card p-4">
                  <Icon className="mb-3 text-primary" size={20} />
                  <p className="mb-1 text-sm font-semibold text-foreground">{title}</p>
                  <p className="text-xs leading-relaxed text-muted-foreground">{text}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-6 flex items-start gap-2 text-xs text-muted-foreground">
            <CheckCircle2 className="mt-0.5 flex-shrink-0 text-success" size={14} />
            Scores are learning guidance based on parsed evidence—not hiring predictions or verification of proficiency.
          </p>
        </section>

        <Login embedded />
      </main>
    </div>
  );
}
