import React, { useState, useEffect, Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams, useNavigate } from 'react-router-dom';
import AppShell from './components/layout/AppShell';
import AuthPage from './components/auth/AuthPage';
import OAuthCallback from './components/auth/OAuthCallback';
import PageWrapper from './components/layout/PageWrapper';
import Spinner from './components/ui/spinner';
import { getProfile, logout as apiLogout } from './services/api';


const Home             = lazy(() => import('./components/pages/Home'));
const Assess           = lazy(() => import('./components/pages/Assess'));
const Reports          = lazy(() => import('./components/pages/Reports'));
const Migrate          = lazy(() => import('./components/pages/Migrate'));
const AnalysisReport   = lazy(() => import('./components/pages/AnalysisReport'));
const MigrationSelector = lazy(() => import('./components/pages/MigrationSelector'));
const MigrationReport  = lazy(() => import('./components/pages/MigrationReport'));
const CodeMigrationSelector = lazy(() => import('./components/pages/CodeMigrationSelector'));
const CodeMigrationPipeline = lazy(() => import('./components/pages/CodeMigrationPipeline'));
const CodeMigrationReport   = lazy(() => import('./components/pages/CodeMigrationReport'));

function ProjectAnalysis() {
  const { id } = useParams();
  const navigate = useNavigate();
  return (
    <AnalysisReport
      projectId={id}
      onSelectMigration={(pid) => navigate(`/projects/${pid}/migrate`)}
      onViewMigration={(pid) => navigate(`/projects/${pid}/migration-report`)}
      onCodeMigrate={(pid) => navigate(`/projects/${pid}/code-migrate`)}
    />
  );
}

function ProjectMigrate() {
  const { id } = useParams();
  const navigate = useNavigate();
  return (
    <MigrationSelector
      projectId={id}
      onMigrationStarted={(pid) => navigate(`/projects/${pid}/migration-report`)}
    />
  );
}

function ProjectMigrationReport() {
  const { id } = useParams();
  return <MigrationReport projectId={id} />;
}

function ProjectCodeMigrate() {
  const { id } = useParams();
  const navigate = useNavigate();
  return (
    <CodeMigrationSelector
      projectId={id}
      onMigrationStarted={(pid) => navigate(`/projects/${pid}/code-migration-pipeline`)}
    />
  );
}

function ProjectCodeMigrationPipeline() {
  const { id } = useParams();
  const navigate = useNavigate();
  return (
    <CodeMigrationPipeline
      projectId={id}
      onViewReport={(pid) => navigate(`/projects/${pid}/code-migration-report`)}
    />
  );
}

function ProjectCodeMigrationReport() {
  const { id } = useParams();
  return <CodeMigrationReport projectId={id} />;
}

const SuspensePage = ({ children }) => (
  <Suspense fallback={<Spinner size="md" text="Loading…" />}>
    {children}
  </Suspense>
);

export default function App() {
  const [authenticated, setAuthenticated] = useState(!!localStorage.getItem('token'));
  const [user, setUser] = useState(null);
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'dark');

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute('data-theme', theme);
    root.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = () => setTheme(prev => prev === 'dark' ? 'light' : 'dark');

  useEffect(() => {
    if (authenticated) {
      getProfile()
        .then(setUser)
        .catch(() => {
          localStorage.removeItem('token');
          setAuthenticated(false);
        });
    }
  }, [authenticated]);

  const handleLogout = async () => {
    await apiLogout();
    setAuthenticated(false);
    setUser(null);
  };


  const isOAuthCallback = window.location.pathname.startsWith('/auth/') &&
    window.location.pathname.includes('/callback') &&
    new URLSearchParams(window.location.search).has('code');

  if (isOAuthCallback) {
    return <OAuthCallback onAuth={() => setAuthenticated(true)} />;
  }

  if (!authenticated) {
    return (
      <AuthPage
        onAuth={() => setAuthenticated(true)}
        theme={theme}
        toggleTheme={toggleTheme}
      />
    );
  }

  return (
    <BrowserRouter>
      <AppShell user={user} theme={theme} toggleTheme={toggleTheme} onLogout={handleLogout}>
        <Routes>
          <Route path="/" element={
            <PageWrapper><SuspensePage><Home /></SuspensePage></PageWrapper>
          } />
          <Route path="/assess" element={
            <PageWrapper><SuspensePage><Assess /></SuspensePage></PageWrapper>
          } />
          <Route path="/reports" element={
            <PageWrapper><SuspensePage><Reports /></SuspensePage></PageWrapper>
          } />
          <Route path="/migrate" element={
            <PageWrapper><SuspensePage><Migrate /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/report" element={
            <PageWrapper><SuspensePage><ProjectAnalysis /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/migrate" element={
            <PageWrapper><SuspensePage><ProjectMigrate /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/migration-report" element={
            <PageWrapper><SuspensePage><ProjectMigrationReport /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/code-migrate" element={
            <PageWrapper><SuspensePage><ProjectCodeMigrate /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/code-migration-pipeline" element={
            <PageWrapper><SuspensePage><ProjectCodeMigrationPipeline /></SuspensePage></PageWrapper>
          } />
          <Route path="/projects/:id/code-migration-report" element={
            <PageWrapper><SuspensePage><ProjectCodeMigrationReport /></SuspensePage></PageWrapper>
          } />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
