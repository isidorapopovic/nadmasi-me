import { FormEvent, useEffect, useState } from 'react';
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
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadManifest, setUploadManifest] = useState<Awaited<ReturnType<typeof api.uploadAdminExport>> | null>(null);
  const [liveMetrics, setLiveMetrics] = useState<Awaited<ReturnType<typeof api.liveMetrics>> | null>(null);

  useEffect(() => {
    api.liveMetrics().then(setLiveMetrics).catch(() => {});
  }, []);

  async function handleExportUpload(e: FormEvent) {
    e.preventDefault();
    if (!token.trim() || !uploadFile) {
      setError('Unesite Bearer token i izaberite datoteku (CSV, XLSX, JSON, XML ili PDF).');
      return;
    }
    setError(null);
    try {
      const b64 = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const s = String(reader.result || '');
          const idx = s.indexOf(',');
          resolve(idx >= 0 ? s.slice(idx + 1) : s);
        };
        reader.onerror = () => reject(new Error('Neuspešno čitanje datoteke'));
        reader.readAsDataURL(uploadFile);
      });
      const res = await api.uploadAdminExport(
        { filename: uploadFile.name, content_base64: b64 },
        token.trim(),
      );
      setUploadManifest(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri otpremanju');
    }
  }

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

      <div className="panel">
        <h2 className="panel-title">Autorizovano otpremanje izvoza (CSV / XLSX / JSON / XML / PDF)</h2>
        <form onSubmit={handleExportUpload} style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
          <div className="field">
            <label htmlFor="admin-export-file">Datoteka izvoza</label>
            <input
              id="admin-export-file"
              type="file"
              accept=".csv,.xlsx,.json,.xml,.pdf"
              onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <button type="submit" className="btn">
            Validiraj i generiši manifest
          </button>
        </form>
        {uploadManifest && (
          <div className="state-box" style={{ marginTop: 12 }}>
            <strong>Manifest:</strong> {uploadManifest.manifest.file_name} ({uploadManifest.manifest.file_format}) ·{' '}
            Validno: {uploadManifest.manifest.valid_rows} · Duplikati: {uploadManifest.manifest.duplicate_rows} ·{' '}
            Karantin: {uploadManifest.manifest.quarantined_rows}
          </div>
        )}
      </div>

      {liveMetrics && (
        <div className="panel">
          <h2 className="panel-title">Kvalitet podataka, obuhvat izvora i red za spajanje subjekata (živa baza)</h2>
          <div className="kpi-grid" style={{ marginBottom: 14 }}>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Jedinstveni postupci</p>
              <p className="kpi-value">{formatInt(liveMetrics.totals.unique_procedures)}</p>
            </div>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Domaći RS postupci</p>
              <p className="kpi-value">{formatInt(liveMetrics.scope_split.serbian_domestic_procedures)}</p>
            </div>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Međunarodni (Srbija)</p>
              <p className="kpi-value">{formatInt(liveMetrics.scope_split.international_serbia_procedures)}</p>
            </div>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">Događaji životnog ciklusa</p>
              <p className="kpi-value">{formatInt(liveMetrics.totals.lifecycle_events)}</p>
            </div>
            <div className="panel" style={{ marginBottom: 0 }}>
              <p className="kpi-label">ER red za ljudsku proveru</p>
              <p className="kpi-value">{formatInt(liveMetrics.entity_resolution_review_queue.pending_count)}</p>
            </div>
          </div>
          <p className="page-subtitle" style={{ marginBottom: 10 }}>
            Nedostajući podaci — bez CPV: <strong>{formatInt(liveMetrics.missing_fields.tenders_missing_cpv)}</strong> ·{' '}
            bez procenjene vrednosti: <strong>{formatInt(liveMetrics.missing_fields.tenders_missing_estimated_value)}</strong> ·{' '}
            bez datuma objave: <strong>{formatInt(liveMetrics.missing_fields.tenders_missing_published_date)}</strong>
          </p>
          {liveMetrics.source_breakdown.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Izvor</th>
                    <th>Opseg</th>
                    <th className="num">Postupci</th>
                    <th>Najraniji datum</th>
                    <th>Najnoviji datum</th>
                  </tr>
                </thead>
                <tbody>
                  {liveMetrics.source_breakdown.map((s) => (
                    <tr key={s.source_system}>
                      <td className="mono">{s.source_system}</td>
                      <td>{s.scope === 'INTERNATIONAL_INVOLVING_SERBIA' ? 'Međunarodni (Srbija)' : s.scope === 'SERBIAN_DOMESTIC' ? 'Domaći RS' : s.scope}</td>
                      <td className="num">{formatInt(s.procedures_count)}</td>
                      <td className="mono">{s.earliest_published_date ?? '—'}</td>
                      <td className="mono">{s.latest_published_date ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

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
