import { FormEvent, useState } from 'react';
import {
  api,
  type DataFreshnessResponse,
  type IngestionStatusResponse,
} from '../api/client';
import { formatDateTime, formatInt, labelStatus, statusBadgeClass } from '../lib/format';

export function AdminPage() {
  const [token, setToken] = useState('');
  const [statusData, setStatusData] = useState<IngestionStatusResponse | null>(null);
  const [freshness, setFreshness] = useState<DataFreshnessResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleLoad(e: FormEvent) {
    e.preventDefault();
    if (!token.trim()) {
      setError('Unesite administratorski Bearer token.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [st, fr] = await Promise.all([
        api.ingestionStatus(token.trim()),
        api.dataFreshness(token.trim()),
      ]);
      setStatusData(st);
      setFreshness(fr);
    } catch (err: unknown) {
      setStatusData(null);
      setFreshness(null);
      setError(err instanceof Error ? err.message : 'Pristup odbijen');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Administracija sistema</h1>
          <p className="page-subtitle">
            Zaštićeni operativni pregled (token se drži samo u memoriji, ne čuva se u pregledaču)
          </p>
        </div>
      </div>

      <div className="panel">
        <form onSubmit={handleLoad} style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
          <div className="field" style={{ flex: '1 1 280px', maxWidth: 420 }}>
            <label htmlFor="admin-token">Administratorski Bearer token</label>
            <input
              id="admin-token"
              type="password"
              className="input"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="ADMIN_API_TOKEN"
              autoComplete="off"
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? 'Provera...' : 'Učitaj status'}
          </button>
        </form>
        {error && (
          <div className="state-box state-error" style={{ marginTop: 12 }}>
            {error}
          </div>
        )}
      </div>

      {freshness && statusData && (
        <>
          <div className="kpi-grid">
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Poslednje uspešno izvršavanje (UTC)</p>
              <p className="kpi-value" style={{ fontSize: 16 }}>
                {formatDateTime(freshness.last_successful_run_utc)}
              </p>
            </div>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Otvoreni neuspešni zapisi</p>
              <p className="kpi-value">{formatInt(statusData.open_failed_records)}</p>
            </div>
          </div>

          <div className="panel">
            <h2 className="panel-title">Poslednji ciklusi preuzimanja</h2>
            {statusData.recent_runs.length === 0 ? (
              <p className="page-subtitle">Nema zabeleženih ciklusa.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Tip</th>
                      <th>Izvor</th>
                      <th>Početak (UTC)</th>
                      <th className="num">Ubačeno</th>
                      <th className="num">Ažurirano</th>
                      <th className="num">Greške</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {statusData.recent_runs.map((r) => (
                      <tr key={r.id}>
                        <td>{r.run_type}</td>
                        <td className="mono">{r.source_system}</td>
                        <td className="mono">{formatDateTime(r.started_at_utc)}</td>
                        <td className="num">{formatInt(r.records_inserted)}</td>
                        <td className="num">{formatInt(r.records_updated)}</td>
                        <td className="num">{formatInt(r.records_failed)}</td>
                        <td>
                          <span className={statusBadgeClass(r.status)}>{labelStatus(r.status)}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
