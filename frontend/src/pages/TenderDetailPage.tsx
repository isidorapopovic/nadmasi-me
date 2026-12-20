import { useEffect, useState } from 'react';
import {
  api,
  type TenderAmendments,
  type TenderBid,
  type TenderDetail,
  type TenderDocument,
  type TenderLot,
  type TenderNotice,
} from '../api/client';
import {
  formatDate,
  formatDateTime,
  formatMoney,
  formatText,
  labelDocCategory,
  labelDownloadStatus,
  labelNoticeType,
  labelStatus,
  labelVat,
  statusBadgeClass,
} from '../lib/format';

interface Props {
  tenderId: string;
  onBack: () => void;
}

export function TenderDetailPage({ tenderId, onBack }: Props) {
  const [tender, setTender] = useState<TenderDetail | null>(null);
  const [notices, setNotices] = useState<TenderNotice[]>([]);
  const [lots, setLots] = useState<TenderLot[]>([]);
  const [docs, setDocs] = useState<TenderDocument[]>([]);
  const [amendments, setAmendments] = useState<TenderAmendments | null>(null);
  const [bids, setBids] = useState<TenderBid[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      api.tenderDetail(tenderId),
      api.tenderNotices(tenderId),
      api.tenderLots(tenderId),
      api.tenderDocuments(tenderId),
      api.tenderAmendments(tenderId),
      api.tenderBids(tenderId),
    ])
      .then(([d, n, l, doc, a, b]) => {
        if (cancelled) return;
        setTender(d);
        setNotices(n);
        setLots(l);
        setDocs(doc);
        setAmendments(a);
        setBids(b);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Postupak nije pronađen');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [tenderId]);

  if (loading) return <div className="state-box">Učitavanje detalja postupka...</div>;
  if (error || !tender) return <div className="state-box state-error">{error ?? 'Nema podataka'}</div>;

  const isActive = ['ACTIVE', 'OPEN', 'PUBLISHED', 'PENDING', 'EVALUATION'].includes(
    (tender.status_code ?? '').toUpperCase(),
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <button className="btn" onClick={onBack} style={{ marginBottom: 8 }}>
            Nazad na postupke
          </button>
          <h1 className="page-title">{tender.title_raw}</h1>
          <p className="page-subtitle mono">
            ID: {tender.source_natural_id} · Ref: {formatText(tender.portal_reference_number)}
          </p>
        </div>
        <span className={statusBadgeClass(tender.status_code)}>{labelStatus(tender.status_code)}</span>
      </div>

      <div className="panel">
        <h2 className="panel-title">Osnovni podaci i rokovi</h2>
        <div className="detail-grid">
          <div>
            <div className="detail-item-label">Procenjena vrednost</div>
            <div className="detail-item-val mono">
              {formatMoney(tender.estimated_value, tender.currency)} ({labelVat(tender.vat_basis)})
            </div>
          </div>
          <div>
            <div className="detail-item-label">CPV oznaka</div>
            <div className="detail-item-val mono">{formatText(tender.primary_cpv_code)}</div>
          </div>
          <div>
            <div className="detail-item-label">Datum objave</div>
            <div className="detail-item-val mono">{formatDate(tender.published_date_local)}</div>
          </div>
          <div>
            <div className="detail-item-label">Rok za podnošenje ponuda</div>
            <div className="detail-item-val mono">
              {formatDateTime(tender.submission_deadline_at_utc) !== '—'
                ? formatDateTime(tender.submission_deadline_at_utc)
                : formatDate(tender.submission_deadline_local_date)}
            </div>
          </div>
          <div>
            <div className="detail-item-label">Poslednja provera zapisa</div>
            <div className="detail-item-val mono">{formatDateTime(tender.last_seen_at_utc)}</div>
          </div>
          <div>
            <div className="detail-item-label">Zvanični izvor</div>
            <div className="detail-item-val">
              {tender.source_url ? (
                <a href={tender.source_url} target="_blank" rel="noreferrer">
                  Otvori izvor
                </a>
              ) : (
                'Nije naveden'
              )}
            </div>
          </div>
        </div>
        {tender.description_raw && (
          <p style={{ marginTop: 12, maxWidth: '78ch', color: 'var(--ink-secondary)' }}>
            {tender.description_raw}
          </p>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Partije ({lots.length})</h2>
        {lots.length === 0 ? (
          <p className="page-subtitle">Postupak nije podeljen u partije ili podaci nisu dostupni.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Br.</th>
                  <th>Naziv partije</th>
                  <th>CPV</th>
                  <th className="num">Procenjena vrednost</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {lots.map((l) => (
                  <tr key={l.id}>
                    <td className="mono">{l.lot_number ?? '—'}</td>
                    <td>{l.title_raw}</td>
                    <td className="mono">{l.cpv_code ?? '—'}</td>
                    <td className="num">{formatMoney(l.estimated_value, l.currency)}</td>
                    <td>
                      <span className={statusBadgeClass(l.status_code)}>{labelStatus(l.status_code)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Oglasi ({notices.length})</h2>
        {notices.length === 0 ? (
          <p className="page-subtitle">Nema evidentiranih oglasa.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Broj</th>
                  <th>Tip</th>
                  <th>Naslov</th>
                  <th>Objavljeno</th>
                </tr>
              </thead>
              <tbody>
                {notices.map((n) => (
                  <tr key={n.id}>
                    <td className="mono">{n.notice_number ?? n.source_natural_id}</td>
                    <td>{labelNoticeType(n.notice_type_code)}</td>
                    <td>{n.title_raw}</td>
                    <td className="mono">{formatDate(n.published_date_local)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Podnete ponude ({bids.length})</h2>
        {bids.length === 0 ? (
          <p className="page-subtitle">
            {isActive
              ? 'Podaci o ponudama nisu još javno objavljeni (to ne znači da nema ponuda).'
              : 'Nema evidentiranih ponuda u bazi.'}
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rang</th>
                  <th className="num">Vrednost ponude</th>
                  <th>PDV</th>
                  <th>Zajednička</th>
                  <th>Status</th>
                  <th>Razlog odbijanja</th>
                </tr>
              </thead>
              <tbody>
                {bids.map((b) => (
                  <tr key={b.id}>
                    <td className="mono">{b.rank ?? '—'}</td>
                    <td className="num">{formatMoney(b.bid_value, b.currency)}</td>
                    <td>{labelVat(b.vat_basis)}</td>
                    <td>{b.is_joint_bid ? 'Da' : 'Ne'}</td>
                    <td>
                      <span className={statusBadgeClass(b.status_code)}>{labelStatus(b.status_code)}</span>
                    </td>
                    <td>{formatText(b.rejection_reason_raw)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Dokumenta ({docs.length})</h2>
        {docs.length === 0 ? (
          <p className="page-subtitle">Nema evidentiranih dokumenata.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Naziv fajla</th>
                  <th>Kategorija</th>
                  <th>Status</th>
                  <th>Izvor</th>
                </tr>
              </thead>
              <tbody>
                {docs.map((d) => (
                  <tr key={d.id}>
                    <td>{d.original_filename}</td>
                    <td>{labelDocCategory(d.document_category)}</td>
                    <td>{labelDownloadStatus(d.download_status)}</td>
                    <td>
                      {d.source_url ? (
                        <a href={d.source_url} target="_blank" rel="noreferrer">
                          Link
                        </a>
                      ) : (
                        '—'
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Istorija verzija i izmena ({amendments?.versions.length ?? 0})</h2>
        {!amendments || amendments.versions.length === 0 ? (
          <p className="page-subtitle">Nema zabeleženih verzija.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Verzija</th>
                  <th>Zabeleženo (UTC)</th>
                  <th>Status</th>
                  <th className="num">Procenjena vrednost</th>
                </tr>
              </thead>
              <tbody>
                {amendments.versions.map((v) => (
                  <tr key={v.id}>
                    <td className="mono">v{v.version_number}</td>
                    <td className="mono">{formatDateTime(v.observed_at_utc)}</td>
                    <td>
                      <span className={statusBadgeClass(v.status_code)}>{labelStatus(v.status_code)}</span>
                    </td>
                    <td className="num">{formatMoney(v.estimated_value, v.currency)}</td>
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
