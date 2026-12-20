import { useEffect, useState } from 'react';
import { api, type ContractRecord, type PaginatedResponse } from '../api/client';
import {
  formatDate,
  formatInt,
  formatMoney,
  formatText,
  labelContractType,
  labelStatus,
  labelVat,
  statusBadgeClass,
} from '../lib/format';

export function ContractsPage() {
  const [currency, setCurrency] = useState('');
  const [valueMin, setValueMin] = useState('');
  const [valueMax, setValueMax] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<PaginatedResponse<ContractRecord> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .listContracts({
        currency: currency || undefined,
        value_min: valueMin || undefined,
        value_max: valueMax || undefined,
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
        if (!cancelled) setError(err instanceof Error ? err.message : 'Greška');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [currency, valueMin, valueMax, page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Ugovori o javnim nabavkama</h1>
          <p className="page-subtitle">Dodeljeni ugovori i okvirni sporazumi sa jasnim PDV statusom</p>
        </div>
      </div>

      <div className="panel">
        <div className="filters-bar" style={{ maxWidth: 640 }}>
          <div className="field">
            <label htmlFor="ctr-cur">Valuta</label>
            <select
              id="ctr-cur"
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
            <label htmlFor="ctr-min">Vrednost min</label>
            <input
              id="ctr-min"
              type="number"
              className="input"
              value={valueMin}
              onChange={(e) => {
                setPage(1);
                setValueMin(e.target.value);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="ctr-max">Vrednost max</label>
            <input
              id="ctr-max"
              type="number"
              className="input"
              value={valueMax}
              onChange={(e) => {
                setPage(1);
                setValueMax(e.target.value);
              }}
            />
          </div>
        </div>
      </div>

      <div className="panel">
        {loading ? (
          <div className="state-box">Učitavanje ugovora...</div>
        ) : error ? (
          <div className="state-box state-error">{error}</div>
        ) : !data || data.items.length === 0 ? (
          <div className="state-box">Nema evidentiranih ugovora za zadate filtere.</div>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Broj ugovora</th>
                    <th>Vrsta</th>
                    <th>Datum zaključenja</th>
                    <th>Važi do</th>
                    <th className="num">Ugovorena vrednost</th>
                    <th>PDV</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((c) => (
                    <tr key={c.id}>
                      <td className="mono">{formatText(c.contract_number)}</td>
                      <td>{labelContractType(c.contract_type)}</td>
                      <td className="mono">{formatDate(c.signed_date_local)}</td>
                      <td className="mono">{formatDate(c.effective_to_date)}</td>
                      <td className="num">{formatMoney(c.final_contract_value, c.currency)}</td>
                      <td>{labelVat(c.vat_basis)}</td>
                      <td>
                        <span className={statusBadgeClass(c.status_code)}>{labelStatus(c.status_code)}</span>
                      </td>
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
