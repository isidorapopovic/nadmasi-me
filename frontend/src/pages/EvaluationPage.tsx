import { FormEvent, useEffect, useState } from 'react';
import { api } from '../api/client';

export function EvaluationPage() {
  const [items, setItems] = useState<
    Array<{
      id: string;
      question: string;
      script: 'latin' | 'cyrillic';
      expected_answer: string;
      document_id: string;
      page_number: number | null;
      evidence_quotation: string;
      reviewer_name: string;
      reviewer_comment: string;
      human_approved: boolean;
      approved_by: string | null;
    }>
  >([]);
  const [approvedCount, setApprovedCount] = useState(0);
  const [question, setQuestion] = useState('');
  const [script, setScript] = useState<'latin' | 'cyrillic'>('latin');
  const [expectedAnswer, setExpectedAnswer] = useState('');
  const [documentId, setDocumentId] = useState('');
  const [pageNumber, setPageNumber] = useState('1');
  const [evidence, setEvidence] = useState('');
  const [reviewer, setReviewer] = useState('');
  const [comment, setComment] = useState('');
  const [adminToken, setAdminToken] = useState('');
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api
      .listEvalAnnotations()
      .then((res) => {
        setItems(res.items);
        setApprovedCount(res.approved);
        setError(null);
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Greška'));
  };

  useEffect(() => {
    load();
  }, []);

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    if (!adminToken.trim()) {
      setError('Unesite administratorski Bearer token za upis anotacija.');
      return;
    }
    try {
      await api.createEvalAnnotation({
        question,
        script,
        expected_answer: expectedAnswer,
        document_id: documentId,
        page_number: pageNumber ? Number(pageNumber) : null,
        evidence_quotation: evidence,
        reviewer_name: reviewer,
        reviewer_comment: comment,
      }, adminToken.trim());
      setQuestion('');
      setExpectedAnswer('');
      setEvidence('');
      setComment('');
      load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri čuvanju');
    }
  }

  async function handleDecision(
    id: string,
    action:
      | 'APPROVE'
      | 'REJECT'
      | 'CORRECT'
      | 'MARK_UNANSWERABLE'
      | 'FLAG_AMBIGUOUS'
      | 'REQUEST_EXPERT_REVIEW',
  ) {
    if (!adminToken.trim()) {
      setError('Unesite administratorski Bearer token za recenziju.');
      return;
    }
    const name = reviewer.trim() || 'Human Reviewer';
    try {
      await api.decideEvalAnnotation(
        id,
        {
          action,
          reviewer_name: name,
          comment: comment.trim() || undefined,
        },
        adminToken.trim(),
      );
      load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri snimanju odluke recenzenta');
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Ljudska evaluacija i anotacija (cilj: 100 pitanja)</h1>
          <p className="page-subtitle">
            Evidencija stvarnih pitanja na latinici i ćirilici. Zapisi se označavaju kao verifikovani tek nakon izričitog ljudskog odobrenja.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <a className="btn" href="/api/v1/eval/export?fmt=csv" download>
            Izvoz CSV
          </a>
          <a className="btn" href="/api/v1/eval/export?fmt=json" download>
            Izvoz JSON izveštaja
          </a>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Ukupno anotacija</p>
          <p className="kpi-value">{items.length} / 100</p>
        </div>
        <div className="panel" style={{ marginBottom: 0 }}>
          <p className="kpi-label">Ljudski odobreno</p>
          <p className="kpi-value">{approvedCount}</p>
        </div>
      </div>

      {error && <div className="state-box state-error" style={{ marginTop: 12 }}>{error}</div>}

      <div className="panel" style={{ marginTop: 16 }}>
        <h2 className="panel-title">Dodaj novo pitanje za evaluaciju</h2>
        <form onSubmit={handleAdd} style={{ display: 'grid', gap: 10, maxWidth: 720 }}>
          <div className="field">
            <label htmlFor="ev-q">Pitanje (srpska latinica ili ćirilica)</label>
            <input id="ev-q" className="input" value={question} onChange={(e) => setQuestion(e.target.value)} required />
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <div className="field">
              <label htmlFor="ev-script">Pismo</label>
              <select
                id="ev-script"
                className="input"
                value={script}
                onChange={(e) => setScript(e.target.value as 'latin' | 'cyrillic')}
              >
                <option value="latin">Latinica</option>
                <option value="cyrillic">Ćirilica</option>
              </select>
            </div>
            <div className="field" style={{ flex: 1 }}>
              <label htmlFor="ev-doc">ID dokumenta</label>
              <input id="ev-doc" className="input" value={documentId} onChange={(e) => setDocumentId(e.target.value)} required />
            </div>
            <div className="field" style={{ width: 110 }}>
              <label htmlFor="ev-page">Strana</label>
              <input id="ev-page" type="number" min={1} className="input" value={pageNumber} onChange={(e) => setPageNumber(e.target.value)} />
            </div>
          </div>
          <div className="field">
            <label htmlFor="ev-ans">Očekivani odgovor</label>
            <input id="ev-ans" className="input" value={expectedAnswer} onChange={(e) => setExpectedAnswer(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="ev-quote">Tačan citat iz dokumenta</label>
            <input id="ev-quote" className="input" value={evidence} onChange={(e) => setEvidence(e.target.value)} required />
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <div className="field" style={{ flex: 1 }}>
              <label htmlFor="ev-rev">Ime recenzenta</label>
              <input id="ev-rev" className="input" value={reviewer} onChange={(e) => setReviewer(e.target.value)} required />
            </div>
            <div className="field" style={{ flex: 1 }}>
              <label htmlFor="ev-token">Administratorski Bearer token</label>
              <input id="ev-token" type="password" className="input" value={adminToken} onChange={(e) => setAdminToken(e.target.value)} autoComplete="off" />
            </div>
            <div className="field" style={{ flex: 1 }}>
              <label htmlFor="ev-com">Komentar recenzenta</label>
              <input id="ev-com" className="input" value={comment} onChange={(e) => setComment(e.target.value)} />
            </div>
          </div>
          <div>
            <button type="submit" className="btn btn-primary">
              Sačuvaj anotaciju (neodobreno)
            </button>
          </div>
        </form>
      </div>

      <div className="panel">
        <h2 className="panel-title">Lista anotacija</h2>
        {items.length === 0 ? (
          <div className="state-box">Još nema unetih ljudskih anotacija.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Pitanje i citat</th>
                  <th>Dokument / lokator</th>
                  <th>Status</th>
                  <th>Odluka recenzenta</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.id}>
                    <td>
                      <div><strong>{it.question}</strong></div>
                      <div className="page-subtitle" style={{ marginTop: 4 }}>
                        Odgovor: {it.expected_answer || '— (nedostaje)'}
                      </div>
                      <div className="page-subtitle">
                        Citat: {it.evidence_quotation || '— (nedostaje)'}
                      </div>
                    </td>
                    <td className="mono">{it.document_id} (str. {it.page_number ?? '—'})</td>
                    <td>
                      <span className={it.human_approved ? 'badge badge-open' : 'badge badge-muted'}>
                        {it.human_approved ? `Odobrio: ${it.approved_by}` : 'Čeka ljudsku verifikaciju'}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        {!it.human_approved && (
                          <button className="btn" onClick={() => handleDecision(it.id, 'APPROVE')}>
                            Odobri
                          </button>
                        )}
                        <button className="btn" onClick={() => handleDecision(it.id, 'REJECT')}>
                          Odbij
                        </button>
                        <button className="btn" onClick={() => handleDecision(it.id, 'MARK_UNANSWERABLE')}>
                          Neodgovorivo
                        </button>
                        <button className="btn" onClick={() => handleDecision(it.id, 'FLAG_AMBIGUOUS')}>
                          Nejasno
                        </button>
                        <button className="btn" onClick={() => handleDecision(it.id, 'REQUEST_EXPERT_REVIEW')}>
                          Ekspert
                        </button>
                      </div>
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
