import { useEffect, useState } from 'react';
import {
  api,
  type AnalyticsOverview,
  type HealthResponse,
  type TenderSummary,
} from '../api/client';
import { formatDate, formatInt, formatMoney, labelStatus, statusBadgeClass } from '../lib/format';

interface Props {
  onOpenTender: (id: string) => void;
  onNavigate: (path: string) => void;
}

export function OverviewPage({ onOpenTender, onNavigate }: Props) {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [active, setActive] = useState<TenderSummary[]>([]);
  const [completed, setCompleted] = useState<TenderSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      api.analyticsOverview(),
      api.health(),
      api.activeTenders(1, 8),
      api.completedTenders(1, 8),
    ])
      .then(([ov, hl, act, cmp]) => {
        if (cancelled) return;
        setOverview(ov);
        setHealth(hl);
        setActive(act.items);
        setCompleted(cmp.items);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Greška pri učitavanju');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <div className="state-box">Učitavanje pregleda...</div>;
  if (error) return <div className="state-box state-error">API nije dostupan: {error}</div>;
  if (!overview) return null;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Pregled javnih nabavki</h1>
          <p className="page-subtitle">
            Sažetak aktivnih postupaka, dodela i ugovora sa striktno odvojenim valutama
          </p>
        </div>
        <span className={health?.db_connected ? 'badge badge-open' : 'badge badge-cancel'}>
          {health?.db_connected ? 'API i baza povezani' : 'Baza nedostupna'}
        </span>
      </div>

      <div className="panel" style={{ marginBottom: 16 }}>
        <p className="page-subtitle" style={{ margin: 0 }}>
          <strong>Obuhvat izvora i svežina:</strong>{' '}
          <code>data.gov.rs</code> (istorijski 2013–2020, licenca <code>sodl</code>) ·{' '}
          <code>TED Europa v3</code> (aktuelni EU/IPA postupci za Srbiju, komercijalna upotreba dozvoljena) ·{' '}
          korisnički otpremljeni izvozi i dokumentacija (<code>Procena tendera</code> radi nezavisno od portala).
        </p>
      </div>

      <div className="kpi-grid">
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Ukupno postupaka</p>
          <p className="kpi-value">{formatInt(overview.total_tenders)}</p>
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Aktivni postupci</p>
          <p className="kpi-value">{formatInt(overview.active_tenders)}</p>
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Završeni / otkazani</p>
          <p className="kpi-value">{formatInt(overview.completed_tenders)}</p>
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Evidentirani ugovori</p>
          <p className="kpi-value">{formatInt(overview.total_contracts)}</p>
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Privredni subjekti</p>
          <p className="kpi-value">{formatInt(overview.total_companies)}</p>
        </div>
      </div>

      <div className="detail-grid" style={{ marginBottom: 16 }}>
        <div className="panel" style={{ marginBottom: 0 }}>
          <h2 className="panel-title">Procenjena vrednost po valuti</h2>
          {overview.estimated_by_currency.length === 0 ? (
            <p className="page-subtitle">Nema unetih procenjenih vrednosti.</p>
          ) : (
            overview.estimated_by_currency.map((c) => (
              <div key={c.currency} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
                <span>
                  {c.currency} ({formatInt(c.count)})
                </span>
                <strong className="mono">{formatMoney(c.total_value, c.currency)}</strong>
              </div>
            ))
          )}
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <h2 className="panel-title">Ugovorena vrednost po valuti</h2>
          {overview.contracted_by_currency.length === 0 ? (
            <p className="page-subtitle">Nema evidentiranih ugovorenih vrednosti.</p>
          ) : (
            overview.contracted_by_currency.map((c) => (
              <div key={c.currency} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
                <span>
                  {c.currency} ({formatInt(c.count)})
                </span>
                <strong className="mono">{formatMoney(c.total_value, c.currency)}</strong>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
          <h2 className="panel-title" style={{ margin: 0 }}>Aktivne prilike i predstojeći rokovi</h2>
          <button className="btn" onClick={() => onNavigate('/tenders')}>
            Svi postupci
          </button>
        </div>
        {active.length === 0 ? (
          <div className="state-box">Trenutno nema aktivnih postupaka u bazi.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Naziv postupka</th>
                  <th>CPV</th>
                  <th>Rok</th>
                  <th className="num">Procenjena vrednost</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {active.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <a
                        href={`#/tenders/${t.id}`}
                        onClick={(e) => {
                          e.preventDefault();
                          onOpenTender(t.id);
                        }}
                      >
                        {t.title_raw}
                      </a>
                    </td>
                    <td className="mono">{t.primary_cpv_code ?? '—'}</td>
                    <td className="mono">{formatDate(t.submission_deadline_local_date)}</td>
                    <td className="num">{formatMoney(t.estimated_value, t.currency)}</td>
                    <td>
                      <span className={statusBadgeClass(t.status_code)}>{labelStatus(t.status_code)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Nedavne dodele i završeni postupci</h2>
        {completed.length === 0 ? (
          <div className="state-box">Nema završenih postupaka u bazi.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Naziv postupka</th>
                  <th>Objavljeno</th>
                  <th className="num">Procenjena vrednost</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {completed.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <a
                        href={`#/tenders/${t.id}`}
                        onClick={(e) => {
                          e.preventDefault();
                          onOpenTender(t.id);
                        }}
                      >
                        {t.title_raw}
                      </a>
                    </td>
                    <td className="mono">{formatDate(t.published_date_local)}</td>
                    <td className="num">{formatMoney(t.estimated_value, t.currency)}</td>
                    <td>
                      <span className={statusBadgeClass(t.status_code)}>{labelStatus(t.status_code)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
