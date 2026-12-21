import { FormEvent, useState } from 'react';
import { api } from '../api/client';

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || '');
      const comma = res.indexOf(',');
      resolve(comma >= 0 ? res.slice(comma + 1) : res);
    };
    reader.onerror = () => reject(new Error('Neuspešno čitanje datoteke.'));
    reader.readAsDataURL(file);
  });
}

export function TenderAssessmentPage() {
  const [file, setFile] = useState<File | null>(null);
  const [fileB64, setFileB64] = useState<string>('');
  const [companyName, setCompanyName] = useState('');
  const [certs, setCerts] = useState('ISO 9001');
  const [hasGuarantee, setHasGuarantee] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<Awaited<ReturnType<typeof api.assessDocument>> | null>(null);

  const [question, setQuestion] = useState('');
  const [qa, setQa] = useState<Awaited<ReturnType<typeof api.askDocument>> | null>(null);

  // Phase 14 Multi-Document Bundle Workspace state
  const [bundleFiles, setBundleFiles] = useState<File[]>([]);
  const [confirmedAmendment, setConfirmedAmendment] = useState(false);
  const [bundleQuestion, setBundleQuestion] = useState('');
  const [bundleCategoryFilter, setBundleCategoryFilter] = useState<string>('ALL');
  const [bundleReport, setBundleReport] = useState<Awaited<ReturnType<typeof api.assessBundle>> | null>(null);

  async function handleBundleAssess(e: FormEvent) {
    e.preventDefault();
    if (bundleFiles.length === 0) {
      setError('Izaberite jedan ili više dokumenata za analizu paketa.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const docs = await Promise.all(
        bundleFiles.map(async (f, idx) => ({
          filename: f.name,
          content_base64: await fileToBase64(f),
          version_number: idx + 1,
          confirmed_amendment: idx > 0 && confirmedAmendment,
        })),
      );
      const res = await api.assessBundle({
        procedure_id: `bundle-${Date.now()}`,
        documents: docs,
        question: bundleQuestion.trim() || undefined,
      });
      setBundleReport(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri analizi paketa dokumenata');
    } finally {
      setLoading(false);
    }
  }

  async function handleAssess(e: FormEvent) {
    e.preventDefault();
    if (!file) {
      setError('Izaberite konkursnu dokumentaciju (PDF, DOCX, XLSX ili TXT).');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const b64 = await fileToBase64(file);
      setFileB64(b64);
      const res = await api.assessDocument({
        filename: file.name,
        content_base64: b64,
        company_name: companyName,
        certifications_held: certs
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        has_bank_guarantee_capacity: hasGuarantee,
      });
      setReport(res);
      setQa(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri proceni dokumenta');
    } finally {
      setLoading(false);
    }
  }

  async function handleAsk(e: FormEvent) {
    e.preventDefault();
    if (!file || !fileB64 || question.trim().length < 3) return;
    try {
      const res = await api.askDocument({
        filename: file.name,
        content_base64: fileB64,
        question: question.trim(),
      });
      setQa(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Greška pri upitu');
    }
  }

  function downloadMarkdown() {
    if (!report) return;
    const blob = new Blob([report.markdown_report], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `procena-${report.document_id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Procena konkursne dokumentacije (MVP)</h1>
          <p className="page-subtitle">
            Otpremite konkursnu dokumentaciju (PDF, DOCX, XLSX, TXT) za nezavisnu proveru uslova, kontrolnu listu, rizike diskvalifikacije i citirana pitanja
          </p>
        </div>
      </div>

      <div className="panel">
        <form onSubmit={handleAssess} style={{ display: 'grid', gap: 12, maxWidth: 680 }}>
          <div className="field">
            <label htmlFor="tender-doc-file">Konkursna dokumentacija (PDF / DOCX / XLSX / TXT)</label>
            <input
              id="tender-doc-file"
              type="file"
              accept=".pdf,.docx,.xlsx,.txt"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="field">
            <label htmlFor="company-name">Naziv kompanije</label>
            <input
              id="company-name"
              className="input"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="npr. Alfa Sistemi DOO"
            />
          </div>
          <div className="field">
            <label htmlFor="company-certs">Posedovani sertifikati (odvojeni zarezom)</label>
            <input
              id="company-certs"
              className="input"
              value={certs}
              onChange={(e) => setCerts(e.target.value)}
              placeholder="ISO 9001, ISO 27001"
            />
          </div>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <input
              type="checkbox"
              checked={hasGuarantee}
              onChange={(e) => setHasGuarantee(e.target.checked)}
            />
            Kompanija ima obezbeđen kapacitet za bankarsku garanciju
          </label>
          <div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Analiza u toku...' : 'Pokreni procenu tendera'}
            </button>
          </div>
        </form>
        {error && <div className="state-box state-error" style={{ marginTop: 12 }}>{error}</div>}
      </div>

      {report && (
        <>
          <div className="panel">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <h2 className="panel-title" style={{ margin: 0 }}>
                Rezultat procene: {report.filename}
              </h2>
              <button className="btn" onClick={downloadMarkdown}>
                Preuzmi izveštaj (.md)
              </button>
            </div>
            <p className="page-subtitle" style={{ marginTop: 6 }}>
              {report.disclaimer_sr}
            </p>
          </div>

          <div className="panel">
            <h2 className="panel-title">Rizici diskvalifikacije i neusklađenosti</h2>
            {report.disqualification_risks.length === 0 ? (
              <div className="state-box">Nisu detektovani rizici na osnovu unetog profila.</div>
            ) : (
              <ul>
                {report.disqualification_risks.map((r, i) => (
                  <li key={i}>
                    <strong>[{r.severity}] {r.risk_type}:</strong> {r.detail_sr}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="panel">
            <h2 className="panel-title">Kontrolna lista potrebne dokumentacije</h2>
            {report.required_document_checklist.length === 0 ? (
              <div className="state-box">Nema automatski prepoznatih stavki — proverite dokument ručno.</div>
            ) : (
              <ul>
                {report.required_document_checklist.map((item, i) => (
                  <li key={i}>
                    <strong>{item.document_item}</strong> ({item.priority}) — <em>{item.evidence_excerpt}</em>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="panel">
            <h2 className="panel-title">Postavite pitanje o otpremljenom dokumentu (citirani odgovori)</h2>
            <form onSubmit={handleAsk} style={{ display: 'flex', gap: 8 }}>
              <label htmlFor="doc-qa-q" className="sr-only">
                Pitanje o dokumentu
              </label>
              <input
                id="doc-qa-q"
                className="input"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="npr. Da li je potrebna bankarska garancija?"
                style={{ flex: 1 }}
              />
              <button className="btn" type="submit">
                Pitaj
              </button>
            </form>
            {qa && (
              <div className="state-box" style={{ marginTop: 10 }}>
                <p>{qa.answer_sr}</p>
                <p className="page-subtitle">{qa.human_review_notice}</p>
              </div>
            )}
          </div>
        </>
      )}
      <div className="panel" style={{ marginTop: 16 }}>
        <h2 className="panel-title">Paket dokumenata nabavke (Phase 14 — više dokumenata i izmene)</h2>
        <p className="page-subtitle">
          Otpremite više dokumenata istog postupka (npr. konkursna dokumentacija + izmena) za klasifikaciju, 14-kategorijsku ekstrakciju zahteva, poređenje izmena i validirane citate.
        </p>
        <form onSubmit={handleBundleAssess} style={{ display: 'grid', gap: 10, maxWidth: 680 }}>
          <div className="field">
            <label htmlFor="bundle-files">Dokumenti postupka (višestruki izbor)</label>
            <input
              id="bundle-files"
              type="file"
              multiple
              accept=".pdf,.docx,.xlsx,.xml,.html,.txt"
              onChange={(e) => setBundleFiles(Array.from(e.target.files ?? []))}
            />
          </div>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <input
              type="checkbox"
              checked={confirmedAmendment}
              onChange={(e) => setConfirmedAmendment(e.target.checked)}
            />
            Poslednji dokument predstavlja potvrđenu izmenu konkursne dokumentacije
          </label>
          <div className="field">
            <label htmlFor="bundle-q">Pitanje nad celim paketom (opciono)</label>
            <input
              id="bundle-q"
              className="input"
              value={bundleQuestion}
              onChange={(e) => setBundleQuestion(e.target.value)}
              placeholder="npr. Koji su finansijski uslovi i rok za podnošenje ponuda?"
            />
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Obrada paketa...' : `Analiziraj paket (${bundleFiles.length} dat.)`}
            </button>
          </div>
        </form>

        {bundleReport && (
          <div style={{ marginTop: 16, display: 'grid', gap: 12 }}>
            <div className="state-box">
              <strong>Paket {bundleReport.bundle_id}:</strong> {bundleReport.documents.length} dokumenta,{' '}
              {bundleReport.total_chunks} semantičkih segmenata, {bundleReport.total_requirements} izvučenih zahteva.
              {bundleReport.missing_information.length > 0 && (
                <div style={{ marginTop: 6 }}>
                  <strong>Nedostajuće informacije:</strong> {bundleReport.missing_information.join(' ')}
                </div>
              )}
            </div>

            <div>
              <label htmlFor="req-cat-filter" style={{ marginRight: 8 }}>Filter kategorije zahteva:</label>
              <select
                id="req-cat-filter"
                className="input"
                value={bundleCategoryFilter}
                onChange={(e) => setBundleCategoryFilter(e.target.value)}
                style={{ width: 260, display: 'inline-block' }}
              >
                <option value="ALL">Sve kategorije ({bundleReport.requirements.length})</option>
                {Array.from(new Set(bundleReport.requirements.map((r) => r.category))).map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </div>

            <ul>
              {bundleReport.requirements
                .filter((r) => bundleCategoryFilter === 'ALL' || r.category === bundleCategoryFilter)
                .slice(0, 25)
                .map((r) => (
                  <li key={r.requirement_id}>
                    <strong>[{r.category} / {r.obligation}]</strong> {r.original_text}{' '}
                    <span className="mono">({r.document_id} @ {r.structural_locator}, conf {r.confidence})</span>
                  </li>
                ))}
            </ul>

            {bundleReport.amendment_comparison && (
              <div className="state-box">
                <strong>Poređenje izmena ({bundleReport.amendment_comparison.relationship_status}):</strong>{' '}
                {bundleReport.amendment_comparison.total_changes} detektovanih promena.
                <ul>
                  {bundleReport.amendment_comparison.changes.map((c, idx) => (
                    <li key={idx}>[{c.change_type}] {c.summary}</li>
                  ))}
                </ul>
              </div>
            )}

            {bundleReport.grounded_qa && (
              <div className="state-box">
                <strong>Citirani odgovor ({bundleReport.grounded_qa.query_class}, conf {bundleReport.grounded_qa.confidence}):</strong>
                <p>{bundleReport.grounded_qa.answer}</p>
                {bundleReport.grounded_qa.contradictions.length > 0 && (
                  <p><strong>Kontradikcije:</strong> {bundleReport.grounded_qa.contradictions.join(' ')}</p>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
