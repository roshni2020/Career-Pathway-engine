import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

// Pages like Analysis/Roadmap/Courses/Discover/SkillROI need {skills, role}
// from router state. That only exists when navigated to via a Button that
// passed it — a sidebar link or page refresh has none, and previously just
// bounced back to Home. Persisting the last query means direct navigation
// still works.
const LAST_QUERY_KEY = 'last_query';

export function saveLastQuery(skills, role) {
  if (!skills?.length) return;
  localStorage.setItem(LAST_QUERY_KEY, JSON.stringify({ skills, role }));
}

export function getLastQuery() {
  try {
    return JSON.parse(localStorage.getItem(LAST_QUERY_KEY)) || null;
  } catch {
    return null;
  }
}
