import { useEffect, useState } from 'react';
import { api, type PaginatedResponse, type TenderSummary } from '../api/client';
import {
  formatDate,
  formatInt,
  formatMoney,
  labelStatus,
  labelVat,
  statusBadgeClass,
} from '../lib/format';

interface Props {
  onOpenTender: (id: string) => void;
}

export function TenderExplorerPage({ onOpenTender }: Props) {
  const [search, setSearch] = useState('');
  const [cpv, setCpv] = useState('');
  const [status, setStatus] = useState('');
  const [currency, setCurrency] = useState('');
  const [pubFrom, setPubFrom] = useState('');
  const [pubTo, setPubTo] = useState('');
  const [estMin, setEstMin] = useState('');
  const [estMax, setEstMax] = useState('');
  const [sortBy, setSortBy] = useState('published_date');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedResponse<TenderSummary> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .listTenders({
        search: search || undefined,
        cpv: cpv || undefined,
        status: status || undefined,
        currency: currency || undefined,
        published_from: pubFrom || undefined,
        published_to: pubTo || undefined,
        estimated_min: estMin || undefined,
        estimated_max: estMax || undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: 25,
      })
      .then((res) => {
        if (!cancelled) {
          setData(res);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Greška pri pretrazi');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [search, cpv, status, currency, pubFrom, pubTo, estMin, estMax, sortBy, sortDir, page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Pretraživač postupaka</h1>
          <p className="page-subtitle">
            Pretraga funkcioniše za ćirilicu i latinicu; nepoznate vrednosti su označene sa „—“
          </p>
        </div>
      </div>

      <div className="panel">
        <div className="filters-bar">
          <div className="field">
            <label htmlFor="t-search">Pretraga (naziv / ref. broj)</label>
            <input
              id="t-search"
              className="input"
              value={search}
              placeholder="npr. vodovod ili водовод"
              onChange={(e) => {
                setPage(1);
                setSearch(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-cpv">CPV prefiks</label>
            <input
              id="t-cpv"
              className="input"
              value={cpv}
              placeholder="npr. 4212"
              onChange={(e) => {
                setPage(1);
                setCpv(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-status">Status</label>
            <select
              id="t-status"
              className="select"
              value={status}
              onChange={(e) => {
                setPage(1);
                setStatus(e.target.value);
              }}
            >
              <option value="">Svi statusi</option>
              <option value="ACTIVE">Aktivan</option>
              <option value="OPEN">Otvoren</option>
              <option value="AWARDED">Dodeljen</option>
              <option value="COMPLETED">Završen</option>
              <option value="CANCELLED">Otkazan</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="t-cur">Valuta</label>
            <select
              id="t-cur"
              className="select"
              value={currency}
              onChange={(e) => {
                setPage(1);
                setCurrency(e.target.value);
              }}
            >
              <option value="">Sve</option>
              <option value="RSD">RSD</option>
              <option value="EUR">EUR</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="t-pubfrom">Objavljeno od</label>
            <input
              id="t-pubfrom"
              type="date"
              className="input"
              value={pubFrom}
              onChange={(e) => {
                setPage(1);
                setPubFrom(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-pubto">Objavljeno do</label>
            <input
              id="t-pubto"
              type="date"
              className="input"
              value={pubTo}
              onChange={(e) => {
                setPage(1);
                setPubTo(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-emin">Procena min</label>
            <input
              id="t-emin"
              type="number"
              className="input"
              value={estMin}
              onChange={(e) => {
                setPage(1);
                setEstMin(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-emax">Procena max</label>
            <input
              id="t-emax"
              type="number"
              className="input"
              value={estMax}
              onChange={(e) => {
                setPage(1);
                setEstMax(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="t-sort">Sortiranje</label>
            <select
              id="t-sort"
              className="select"
              value={`${sortBy}:${sortDir}`}
              onChange={(e) => {
                const [col, dir] = e.target.value.split(':');
                setSortBy(col);
                setSortDir(dir);
              }}
            >
              <option value="published_date:desc">Objava (najnovije)</option>
              <option value="published_date:asc">Objava (najstarije)</option>
              <option value="deadline:asc">Rok (najbliži)</option>
              <option value="estimated_value:desc">Vrednost (najveća)</option>
              <option value="estimated_value:asc">Vrednost (najmanja)</option>
            </select>
          </div>
        </div>
      </div>

      <div className="panel">
        {loading ? (
          <div className="state-box">Učitavanje postupaka...</div>
        ) : error ? (
          <div className="state-box state-error">{error}</div>
        ) : !data || data.items.length === 0 ? (
          <div className="state-box">Nema postupaka koji odgovaraju zadatim filterima.</div>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Ref. broj</th>
                    <th>Naziv postupka</th>
                    <th>CPV</th>
                    <th>Objavljeno</th>
                    <th>Rok za ponude</th>
                    <th className="num">Procenjena vrednost</th>
                    <th>PDV</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((t) => (
                    <tr key={t.id}>
                      <td className="mono">{t.portal_reference_number ?? t.source_natural_id}</td>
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
                      <td className="mono">{formatDate(t.published_date_local)}</td>
                      <td className="mono">{formatDate(t.submission_deadline_local_date)}</td>
                      <td className="num">{formatMoney(t.estimated_value, t.currency)}</td>
                      <td>{labelVat(t.vat_basis)}</td>
                      <td>
                        <span className={statusBadgeClass(t.status_code)}>{labelStatus(t.status_code)}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>Ukupno rezultata: {formatInt(data.total)}</span>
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
