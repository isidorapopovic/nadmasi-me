import { useEffect, useState } from 'react';
import { AdminPage } from './pages/AdminPage';
import { CompaniesPage } from './pages/CompaniesPage';
import { ContractsPage } from './pages/ContractsPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { IntelligencePage } from './pages/IntelligencePage';
import { OverviewPage } from './pages/OverviewPage';
import { TenderAssessmentPage } from './pages/TenderAssessmentPage';
import { TenderDetailPage } from './pages/TenderDetailPage';
import { TenderExplorerPage } from './pages/TenderExplorerPage';

function getCurrentRoute(): string {
  const hash = window.location.hash.replace(/^#/, '');
  return hash || '/';
}

const NAV_ITEMS = [
  { path: '/', label: 'Pregled' },
  { path: '/tenders', label: 'Postupci' },
  { path: '/assess', label: 'Procena tendera' },
  { path: '/companies', label: 'Subjekti' },
  { path: '/contracts', label: 'Ugovori' },
  { path: '/intelligence', label: 'Analitika i AI' },
  { path: '/evaluation', label: 'Evaluacija' },
  { path: '/admin', label: 'Administracija' },
];

export function App() {
  const [route, setRoute] = useState<string>(getCurrentRoute);

  useEffect(() => {
    const onHashChange = () => setRoute(getCurrentRoute());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const navigate = (path: string) => {
    window.location.hash = path;
    setRoute(path);
  };

  const tenderDetailMatch = route.match(/^\/tenders\/([^/]+)$/);

  return (
    <div className="layout">
      <nav className="sidebar" aria-label="Glavna navigacija">
        <div className="brand">
          <p className="brand-title">Javne nabavke RS</p>
          <p className="brand-sub">Analitička platforma</p>
        </div>
        <div className="nav-list">
          {NAV_ITEMS.map((item) => {
            const active =
              item.path === '/'
                ? route === '/'
                : route === item.path || route.startsWith(`${item.path}/`);
            return (
              <button
                key={item.path}
                className={active ? 'nav-btn active' : 'nav-btn'}
                onClick={() => navigate(item.path)}
              >
                {item.label}
              </button>
            );
          })}
        </div>
      </nav>
      <main className="main">
        {tenderDetailMatch ? (
          <TenderDetailPage
            tenderId={tenderDetailMatch[1]}
            onBack={() => navigate('/tenders')}
          />
        ) : route === '/tenders' ? (
          <TenderExplorerPage onOpenTender={(id) => navigate(`/tenders/${id}`)} />
        ) : route === '/assess' ? (
          <TenderAssessmentPage />
        ) : route === '/companies' ? (
          <CompaniesPage />
        ) : route === '/contracts' ? (
          <ContractsPage />
        ) : route === '/intelligence' ? (
          <IntelligencePage />
        ) : route === '/evaluation' ? (
          <EvaluationPage />
        ) : route === '/admin' ? (
          <AdminPage />
        ) : (
          <OverviewPage
            onOpenTender={(id) => navigate(`/tenders/${id}`)}
            onNavigate={navigate}
          />
        )}
      </main>
    </div>
  );
}
