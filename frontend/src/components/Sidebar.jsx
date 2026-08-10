import React, { useEffect, useState } from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  LayoutDashboard, User, Target, Gauge, Route as RouteIcon,
  Compass, Scale, GraduationCap, ListChecks, Bookmark, Briefcase,
  Sun, Moon, LogIn, LogOut, Info, Menu,
} from 'lucide-react';
import { useTheme } from '../lib/useTheme';
import { cn } from '../lib/utils';

// Every item now routes to its own dedicated page.
const NAV_ITEMS = [
  { label: 'Overview',        icon: LayoutDashboard, to: '/dashboard' },
  { label: 'My Profile',      icon: User,             to: '/profile' },
  { label: 'Career Matches',  icon: Target,           to: '/career-matches' },
  { label: 'New Analysis',    icon: Gauge,            to: '/analyze' },
  { label: 'Roadmap',         icon: RouteIcon,        to: '/roadmap' },
  { label: 'Explore Roles',   icon: Compass,          to: '/job-market' },
  { label: 'Job Postings',    icon: Briefcase,        to: '/job-postings' },
  { label: 'Compare Roles',   icon: Scale,            to: '/compare' },
  { label: 'Courses',         icon: GraduationCap,    to: '/courses' },
  { label: 'Progress',        icon: ListChecks,       to: '/progress' },
  { label: 'Saved Analyses',  icon: Bookmark,         to: '/saved-analyses' },
  { label: 'About',           icon: Info,             to: '/about' },
];

export default function Sidebar() {
  const navigate = useNavigate();
  const [theme, toggleTheme] = useTheme();
  const [open, setOpen] = useState(false);
  // Below md the aside is a drawer (framer-motion x-transform); at md+ it
  // must stay put with no transform. A media-query flag drives that split
  // because an inline transform style (framer-motion) can't be overridden
  // by a Tailwind class at any breakpoint.
  const [isDesktop, setIsDesktop] = useState(
    () => window.matchMedia('(min-width: 768px)').matches
  );

  useEffect(() => {
    const mq = window.matchMedia('(min-width: 768px)');
    const onChange = (e) => setIsDesktop(e.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  const isLoggedIn = !!localStorage.getItem('token');
  const userName   = localStorage.getItem('name');

  const handleAuthClick = () => {
    if (isLoggedIn) {
      localStorage.clear();
      navigate('/login');
    } else {
      navigate('/login');
    }
  };

  return (
    <>
      {/* Mobile hamburger trigger */}
      <button
        onClick={() => setOpen(o => !o)}
        className="fixed left-4 top-4 z-[60] flex h-10 w-10 items-center justify-center rounded-md bg-navy text-navy-foreground shadow-card-hover md:hidden"
        aria-label="Toggle menu"
      >
        <Menu size={20} />
      </button>

      {/* Backdrop (mobile only, click to close) */}
      <AnimatePresence>
        {open && (
          <motion.div
            className="fixed inset-0 z-30 bg-black/20 md:hidden"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setOpen(false)}
          />
        )}
      </AnimatePresence>

      <motion.aside
        initial={false}
        animate={{ x: isDesktop || open ? 0 : '-100%' }}
        transition={{ type: 'tween', duration: 0.25, ease: 'easeOut' }}
        className="fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy text-navy-foreground"
      >
        {/* Logo */}
        <Link to={isLoggedIn ? '/dashboard' : '/'} className="flex items-center gap-2 px-5 py-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-sm font-bold text-primary-foreground">
            E
          </div>
          <span className="font-['DM_Serif_Display'] text-lg">EvidPath</span>
        </Link>

        {/* Nav */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-2">
          {NAV_ITEMS.map(({ label, icon: Icon, to }) => (
            <NavLink
              key={label}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                  isActive
                    ? 'bg-white/10 font-medium text-white'
                    : 'text-white/60 hover:bg-white/5 hover:text-white/90'
                )
              }
            >
              <Icon size={17} strokeWidth={2} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Footer: theme toggle + auth */}
        <div className="space-y-1 border-t border-white/10 px-3 py-3">
          <button
            onClick={toggleTheme}
            className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm text-white/60 transition-colors hover:bg-white/5 hover:text-white/90"
          >
            {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
            {theme === 'dark' ? 'Light mode' : 'Dark mode'}
          </button>
          <button
            onClick={handleAuthClick}
            className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm text-white/60 transition-colors hover:bg-white/5 hover:text-white/90"
          >
            {isLoggedIn ? <LogOut size={17} /> : <LogIn size={17} />}
            {isLoggedIn ? `Log out (${userName || 'account'})` : 'Log in'}
          </button>
        </div>
      </motion.aside>
    </>
  );
}
