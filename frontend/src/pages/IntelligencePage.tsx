import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { formatInt } from '../lib/format';

export function IntelligencePage() {
  const [compItems, setCompItems] = useState<
    Array<{
      cpv_code: string;
      currency: string;
      tender_count: number;
      single_bid_rate: number | null;
      avg_bidder_count: number | null;
      cancellation_rate: number;
      hhi_concentration: number | null;
      data_completeness_score: number;
    }>
  >([]);
  const [methodology, setMethodology] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [query, setQuery] = useState('');
  const [searchMode, setSearchMode] = useState<'hybrid' | 'lexical' | 'semantic'>('hybrid');
  const [searchHits, setSearchHits] = useState<
    Array<{
      chunk_id: string;
      document_id: string;
      tender_title: string | null;
      page_number: number | null;
      snippet: string;
      rrf_score: number;
    }>
  >([]);
  const [searchRan, setSearchRan] = useState(false);

  const [question, setQuestion] = useState('');
  const [qaResult, setQaResult] = useState<{
    answer_sr: string;
    abstained: boolean;
    human_review_notice: string;
    citations: Array<{ chunk_id: string; document_id: string; page_number: number | null; quoted_excerpt: string }>;
  } | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .competitionIntelligence()
      .then((res) => {
        setCompItems(res.items);
        setMethodology(res.methodology);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : 'Greška pri učitavanju analitike');
      })
      .finally(() => setLoading(false));
  }, []);

  const runSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim().length < 2) return;
    try {
      const res = await api.hybridSearch(query.trim(), searchMode);
      setSearchHits(res.items);
      setSearchRan(true);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri pretrazi');
    }
  };

  const runQa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (question.trim().length < 3) return;
    try {
      const res = await api.documentQa(question.trim());
      setQaResult(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri upitu');
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Analitika, indikatori i pretraga dokumenata</h1>
          <p className="page-subtitle">
            Statistički pokazatelji konkurencije, hibridna pretraga (latinica/ćirilica) i citirani odgovori — zahtevaju ljudsku proveru
          </p>
        </div>
      </div>

      {error && <div className="state-box state-error">{error}</div>}

      <div className="panel">
        <h2 className="panel-title">Pokazatelji konkurencije i koncentracije (CPV × valuta)</h2>
        {methodology && <p className="page-subtitle" style={{ marginBottom: 10 }}>{methodology}</p>}
        {loading ? (
          <div className="state-box">Učitavanje pokazatelja...</div>
        ) : compItems.length === 0 ? (
          <div className="state-box">Nema dovoljno podataka za prikaz indikatora konkurencije.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>CPV</th>
                  <th>Valuta</th>
                  <th className="num">Postupci</th>
                  <th className="num">Udeo 1 ponude</th>
                  <th className="num">Prosek ponuda</th>
                  <th className="num">HHI</th>
                  <th className="num">Potpunost podataka</th>
                </tr>
              </thead>
              <tbody>
                {compItems.map((row) => (
                  <tr key={`${row.cpv_code}-${row.currency}`}>
                    <td className="mono">{row.cpv_code}</td>
                    <td>{row.currency}</td>
                    <td className="num">{formatInt(row.tender_count)}</td>
                    <td className="num">
                      {row.single_bid_rate !== null ? `${(row.single_bid_rate * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="num">{row.avg_bidder_count !== null ? row.avg_bidder_count : '—'}</td>
                    <td className="num">{row.hhi_concentration !== null ? row.hhi_concentration : '—'}</td>
                    <td className="num">{`${Math.round(row.data_completeness_score * 100)}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="panel-title">Hibridna pretraga konkursne dokumentacije</h2>
        <form onSubmit={runSearch} style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap' }}>
          <label htmlFor="hybrid-query" className="sr-only">
            Upit za pretragu dokumentacije
          </label>
          <input
            id="hybrid-query"
            className="input"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Npr. bankarska garancija, ISO 9001, сервери..."
            style={{ flex: 1, minWidth: 240 }}
          />
          <label htmlFor="hybrid-mode" className="sr-only">
            Režim pretrage
          </label>
          <select
            id="hybrid-mode"
            className="input"
            value={searchMode}
            onChange={(e) => setSearchMode(e.target.value as 'hybrid' | 'lexical' | 'semantic')}
          >
            <option value="hybrid">Hibridna (RRF)</option>
            <option value="lexical">Leksička (FTS)</option>
            <option value="semantic">Semantička</option>
          </select>
          <button className="btn" type="submit">
            Pretraži
          </button>
        </form>
        {searchRan && searchHits.length === 0 && (
          <div className="state-box">Nema pronađenih odlomaka za uneti upit.</div>
        )}
        {searchHits.map((hit) => (
          <div key={hit.chunk_id} style={{ padding: '8px 0', borderBottom: '1px solid #e2e8f0' }}>
            <strong>{hit.tender_title ?? 'Dokument'}</strong>{' '}
            <span className="mono">
              ({hit.page_number ? `str. ${hit.page_number}` : 'dokument'} · RRF {hit.rrf_score.toFixed(4)})
            </span>
            <p style={{ margin: '4px 0 0' }}>{hit.snippet}</p>
          </div>
        ))}
      </div>

      <div className="panel">
        <h2 className="panel-title">Citirani odgovori iz dokumentacije (Q&amp;A)</h2>
        <form onSubmit={runQa} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
          <label htmlFor="qa-question" className="sr-only">
            Pitanje o konkursnoj dokumentaciji
          </label>
          <input
            id="qa-question"
            className="input"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Postavite pitanje (npr. Koji su obavezni sertifikati?)"
            style={{ flex: 1 }}
          />
          <button className="btn" type="submit">
            Pitaj
          </button>
        </form>
        {qaResult && (
          <div className="state-box">
            <p>{qaResult.answer_sr}</p>
            <p className="page-subtitle" style={{ marginTop: 8 }}>
              {qaResult.human_review_notice}
            </p>
            {qaResult.citations.length > 0 && (
              <ul>
                {qaResult.citations.map((c) => (
                  <li key={c.chunk_id} className="mono">
                    [{c.document_id} · {c.page_number ? `str. ${c.page_number}` : 'doc'}] {c.quoted_excerpt}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
