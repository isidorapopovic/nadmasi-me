/**
 * Serbian Latin (`sr-Latn-RS`) formatting & exhaustive enum label helpers.
 * Unknown/null values NEVER render as 0 — always explicit "—".
 */

const numFmt = new Intl.NumberFormat('sr-Latn-RS', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const intFmt = new Intl.NumberFormat('sr-Latn-RS');

const dateFmt = new Intl.DateTimeFormat('sr-Latn-RS', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
});

const dateTimeFmt = new Intl.DateTimeFormat('sr-Latn-RS', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});

export function formatMoney(amount: string | number | null | undefined, currency: string): string {
  if (amount === null || amount === undefined || amount === '') {
    return '—';
  }
  const parsed = typeof amount === 'number' ? amount : Number(amount);
  if (Number.isNaN(parsed)) {
    return '—';
  }
  return `${numFmt.format(parsed)} ${currency}`;
}

export function formatInt(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—';
  }
  return intFmt.format(value);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  const d = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return Number.isNaN(d.getTime()) ? value : dateFmt.format(d);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : dateTimeFmt.format(d);
}

export function formatText(value: string | null | undefined): string {
  if (!value || value.trim() === '') {
    return '—';
  }
  return value;
}

const STATUS_LABELS: Record<string, string> = {
  ACTIVE: 'Aktivan',
  OPEN: 'Otvoren',
  PUBLISHED: 'Objavljen',
  PENDING: 'Na čekanju',
  EVALUATION: 'U oceni',
  SUSPENDED: 'Obustavljen',
  AWARDED: 'Dodeljen',
  COMPLETED: 'Završen',
  CANCELLED: 'Otkazan',
  CLOSED: 'Zatvoren',
  ACCEPTED: 'Prihvaćena',
  REJECTED: 'Odbijena',
  SUCCEEDED: 'Uspešno',
  PARTIAL: 'Delimično',
  FAILED: 'Neuspešno',
  FAILED_DQ: 'Blokirano (kvalitet)',
  RUNNING: 'U toku',
};

const VAT_LABELS: Record<string, string> = {
  VAT_EXCLUDED: 'Bez PDV-a',
  VAT_INCLUDED: 'Sa PDV-om',
  UNKNOWN: 'PDV nije naveden',
};

const CONTRACT_TYPE_LABELS: Record<string, string> = {
  CONTRACT: 'Ugovor',
  FRAMEWORK_AGREEMENT: 'Okvirni sporazum',
  UNKNOWN: 'Nije navedeno',
};

const NOTICE_TYPE_LABELS: Record<string, string> = {
  CALL_FOR_TENDERS: 'Javni poziv',
  CORRIGENDUM: 'Ispravka / izmena',
  AMENDMENT: 'Izmena',
  AWARD_NOTICE: 'Oglas o dodeli',
};

const DOC_CATEGORY_LABELS: Record<string, string> = {
  TENDER_DOCS: 'Konkursna dokumentacija',
  NOTICE_PDF: 'Oglas (PDF)',
  AWARD_DECISION: 'Odluka o dodeli',
  CONTRACT: 'Ugovor',
  AMENDMENT: 'Aneks / izmena',
  OTHER: 'Ostalo',
};

const DOWNLOAD_STATUS_LABELS: Record<string, string> = {
  PENDING: 'Na čekanju',
  DOWNLOADED: 'Preuzeto',
  SKIPPED_QUOTA: 'Preskočeno (kvota)',
  SKIPPED_TYPE: 'Odbijeno (tip)',
  FAILED: 'Neuspešno',
};

export const labelStatus = (code: string | null | undefined): string =>
  code ? STATUS_LABELS[code.toUpperCase()] ?? code : '—';

export const labelVat = (code: string | null | undefined): string =>
  code ? VAT_LABELS[code.toUpperCase()] ?? code : '—';

export const labelContractType = (code: string | null | undefined): string =>
  code ? CONTRACT_TYPE_LABELS[code.toUpperCase()] ?? code : '—';

export const labelNoticeType = (code: string | null | undefined): string =>
  code ? NOTICE_TYPE_LABELS[code.toUpperCase()] ?? code : '—';

export const labelDocCategory = (code: string | null | undefined): string =>
  code ? DOC_CATEGORY_LABELS[code.toUpperCase()] ?? code : '—';

export const labelDownloadStatus = (code: string | null | undefined): string =>
  code ? DOWNLOAD_STATUS_LABELS[code.toUpperCase()] ?? code : '—';

export function statusBadgeClass(code: string | null | undefined): string {
  const s = (code ?? '').toUpperCase();
  if (['ACTIVE', 'OPEN', 'PUBLISHED', 'SUCCEEDED', 'ACCEPTED'].includes(s)) return 'badge badge-open';
  if (['AWARDED', 'COMPLETED'].includes(s)) return 'badge badge-awarded';
  if (['CANCELLED', 'REJECTED', 'FAILED', 'FAILED_DQ', 'SUSPENDED'].includes(s)) return 'badge badge-cancel';
  return 'badge badge-muted';
}
