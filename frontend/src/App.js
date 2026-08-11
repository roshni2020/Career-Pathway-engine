import React from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import Home      from './pages/Home';
import Landing   from './pages/Landing';
import About     from './pages/About';
import Analysis  from './pages/Analysis';
import Roadmap   from './pages/Roadmap';
import Courses   from './pages/Courses';
import Compare   from './pages/Compare';
import Discover  from './pages/Discover';
import JobMarket from './pages/JobMarket';
import JobPostings from './pages/JobPostings';
import Login     from './pages/Login';
import ForgotPassword from './pages/ForgotPassword';
import ResetPassword from './pages/ResetPassword';
import Dashboard from './pages/Dashboard';
import SkillROI  from './pages/SkillROI';
import SavedAnalyses  from './pages/SavedAnalyses';
import RoleOverview   from './pages/RoleOverview';
import Profile        from './pages/Profile';
import Progress       from './pages/Progress';
import CareerMatches  from './pages/CareerMatches';
import ChatBot   from './components/ChatBot';
import Sidebar   from './components/Sidebar';
import ProtectedRoute from './components/ProtectedRoute';
import './index.css';

// Home, About, and Login stay open for anyone to try. Everything else needs
// an account — this wrapper is the single place that decides that, rather
// than each page checking auth itself.
function gated(element) {
  return <ProtectedRoute>{element}</ProtectedRoute>;
}

export default function App() {
  return (
    <Router future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AppShell />
    </Router>
  );
}

function AppShell() {
  const { pathname } = useLocation();
  const isPublic = ['/', '/login', '/forgot-password', '/reset-password'].includes(pathname);
  return (
      <div className="min-h-screen bg-background text-foreground">
        {!isPublic && <Sidebar />}
        <main className={isPublic ? 'min-h-screen' : 'min-h-screen md:ml-64'}>
          <Routes>
            <Route path="/"          element={<Landing />} />
            <Route path="/login"     element={<Login />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password" element={<ResetPassword />} />
            <Route path="/analyze"   element={gated(<Home />)} />
            <Route path="/about"     element={gated(<About />)} />
            <Route path="/analysis"  element={gated(<Analysis />)} />
            <Route path="/roadmap"   element={gated(<Roadmap />)} />
            <Route path="/courses"   element={gated(<Courses />)} />
            <Route path="/compare"   element={gated(<Compare />)} />
            <Route path="/discover"  element={gated(<Discover />)} />
            <Route path="/job-market" element={gated(<JobMarket />)} />
            <Route path="/job-postings" element={gated(<JobPostings />)} />
            <Route path="/dashboard" element={gated(<Dashboard />)} />
            <Route path="/skill-roi" element={gated(<SkillROI />)} />
            <Route path="/saved-analyses" element={gated(<SavedAnalyses />)} />
            <Route path="/role-overview"  element={gated(<RoleOverview />)} />
            <Route path="/profile"        element={gated(<Profile />)} />
            <Route path="/progress"       element={gated(<Progress />)} />
            <Route path="/career-matches" element={gated(<CareerMatches />)} />
          </Routes>
        </main>
        {!isPublic && <ChatBot />}
      </div>
  );
}
