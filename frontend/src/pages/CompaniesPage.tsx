import { useEffect, useState } from 'react';
import { api, type Company, type PaginatedResponse } from '../api/client';
import { formatInt, formatText } from '../lib/format';

export function CompaniesPage() {
  const [tab, setTab] = useState<'buyers' | 'suppliers'>('buyers');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<PaginatedResponse<Company> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const fetcher = tab === 'buyers' ? api.listBuyers : api.listSuppliers;
    fetcher({ search: search || undefined, page, page_size: 25 })
      .then((res) => {
        if (!cancelled) {
          setData(res);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Greška');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [tab, search, page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Privredni subjekti i naručioci</h1>
          <p className="page-subtitle">Izvorni nazivi sačuvani su doslovno (ćirilica / latinica)</p>
        </div>
      </div>

      <div className="panel">
        <div className="tabs">
          <button
            className={tab === 'buyers' ? 'btn btn-primary' : 'btn'}
            onClick={() => {
              setTab('buyers');
              setPage(1);
            }}
          >
            Naručioci
          </button>
          <button
            className={tab === 'suppliers' ? 'btn btn-primary' : 'btn'}
            onClick={() => {
              setTab('suppliers');
              setPage(1);
            }}
          >
            Ponuđači / Dobavljači
          </button>
        </div>

        <div className="field" style={{ maxWidth: 340, marginBottom: 12 }}>
          <label htmlFor="c-search">Pretraga (naziv, PIB ili MB)</label>
          <input
            id="c-search"
            className="input"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
          />
        </div>

        {loading ? (
          <div className="state-box">Učitavanje subjekata...</div>
        ) : error ? (
          <div className="state-box state-error">{error}</div>
        ) : !data || data.items.length === 0 ? (
          <div className="state-box">Nema pronađenih subjekata.</div>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Zvanični naziv</th>
                    <th>PIB</th>
                    <th>MB</th>
                    <th>Grad</th>
                    <th>Država</th>
                    <th>Status registra</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((c) => (
                    <tr key={c.id}>
                      <td>{c.legal_name_raw}</td>
                      <td className="mono">{formatText(c.pib)}</td>
                      <td className="mono">{formatText(c.mb)}</td>
                      <td>{formatText(c.city_raw)}</td>
                      <td className="mono">{c.country_code}</td>
                      <td>{formatText(c.registry_status)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>Ukupno: {formatInt(data.total)}</span>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <button className="btn" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                  Prethodna
                </button>
                <span className="mono">
                  {page} / {totalPages}
                </span>
                <button
                  className="btn"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Sledeća
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
