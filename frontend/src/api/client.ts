/**
 * Typed client for the Phase 6 FastAPI backend (`/api/v1/*`).
 * Zero hardcoded mock records.
 */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface TenderSummary {
  id: string;
  source_system: string;
  source_natural_id: string;
  portal_reference_number: string | null;
  contracting_authority_id: string | null;
  title_raw: string;
  primary_cpv_code: string | null;
  object_type_code: string | null;
  procedure_type_code: string | null;
  status_code: string | null;
  estimated_value: string | null;
  currency: string;
  vat_basis: string;
  is_divided_into_lots: boolean;
  is_framework_agreement: boolean;
  published_date_local: string | null;
  submission_deadline_local_date: string | null;
  submission_deadline_at_utc: string | null;
  source_url: string | null;
}

export interface TenderDetail extends TenderSummary {
  description_raw: string | null;
  first_seen_at_utc: string;
  last_seen_at_utc: string;
}

export interface TenderNotice {
  id: string;
  tender_id: string | null;
  source_natural_id: string;
  notice_type_code: string | null;
  notice_number: string | null;
  title_raw: string;
  published_date_local: string | null;
  published_at_utc: string | null;
  source_url: string | null;
}

export interface TenderLot {
  id: string;
  tender_id: string;
  source_natural_id: string;
  lot_number: string | null;
  title_raw: string;
  cpv_code: string | null;
  estimated_value: string | null;
  currency: string;
  vat_basis: string;
  status_code: string | null;
}

export interface TenderDocument {
  id: string;
  tender_id: string | null;
  document_category: string;
  original_filename: string;
  mime_type: string | null;
  byte_size: number | null;
  download_status: string;
  source_url: string | null;
}

export interface TenderVersion {
  id: string;
  version_number: number;
  title_raw: string;
  status_code: string | null;
  estimated_value: string | null;
  currency: string;
  submission_deadline_at_utc: string | null;
  change_summary: Record<string, unknown> | null;
  observed_at_utc: string;
}

export interface TenderAmendments {
  versions: TenderVersion[];
  corrigenda: TenderNotice[];
}

export interface TenderBid {
  id: string;
  tender_id: string;
  lot_id: string | null;
  bidder_company_id: string | null;
  bid_value: string | null;
  currency: string;
  vat_basis: string;
  is_joint_bid: boolean;
  rank: number | null;
  status_code: string | null;
  rejection_reason_raw: string | null;
  submitted_at_utc: string | null;
}

export interface ContractRecord {
  id: string;
  tender_id: string | null;
  lot_id: string | null;
  award_id: string | null;
  contracting_authority_id: string | null;
  supplier_company_id: string | null;
  contract_number: string | null;
  contract_type: string;
  signed_date_local: string | null;
  effective_from_date: string | null;
  effective_to_date: string | null;
  final_contract_value: string | null;
  currency: string;
  vat_basis: string;
  status_code: string | null;
  source_url: string | null;
}

export interface Company {
  id: string;
  source_natural_id: string;
  pib: string | null;
  mb: string | null;
  legal_name_raw: string;
  is_contracting_authority: boolean;
  is_economic_operator: boolean;
  authority_type_code: string | null;
  registry_status: string | null;
  country_code: string;
  city_raw: string | null;
  address_raw: string | null;
}

export interface CurrencyAggregate {
  currency: string;
  count: number;
  total_value: string;
}

export interface AnalyticsOverview {
  total_tenders: number;
  active_tenders: number;
  completed_tenders: number;
  total_awards: number;
  total_contracts: number;
  total_companies: number;
  estimated_by_currency: CurrencyAggregate[];
  contracted_by_currency: CurrencyAggregate[];
}

export interface HealthResponse {
  status: string;
  db_connected: boolean;
}

export interface IngestionStatusResponse {
  recent_runs: Array<{
    id: string;
    run_type: string;
    source_system: string;
    entity_type: string;
    status: string;
    started_at_utc: string;
    finished_at_utc: string | null;
    records_fetched: number;
    records_inserted: number;
    records_updated: number;
    records_failed: number;
  }>;
  open_failed_records: number;
}

export interface DataFreshnessResponse {
  last_successful_run_utc: string | null;
  checkpoints: Array<{
    source_system: string;
    entity_type: string;
    last_successful_published_at_utc: string | null;
    last_successful_source_id: string | null;
    updated_at_utc: string;
  }>;
}

const API_BASE = '/api/v1';

async function apiGet<T>(
  path: string,
  params?: Record<string, string | number | undefined>,
  bearerToken?: string,
): Promise<T> {
  const url = new URL(`${API_BASE}${path}`, window.location.origin);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') {
        url.searchParams.set(k, String(v));
      }
    });
  }
  const headers: Record<string, string> = {};
  if (bearerToken) {
    headers.Authorization = `Bearer ${bearerToken}`;
  }
  const res = await fetch(url.toString(), { headers });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody && typeof errBody.detail === 'string') {
        detail = `${detail}: ${errBody.detail}`;
      }
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => apiGet<HealthResponse>('/health'),
  analyticsOverview: () => apiGet<AnalyticsOverview>('/analytics/overview'),
  listTenders: (params: Record<string, string | number | undefined>) =>
    apiGet<PaginatedResponse<TenderSummary>>('/tenders', params),
  activeTenders: (page = 1, pageSize = 10) =>
    apiGet<PaginatedResponse<TenderSummary>>('/tenders/active', { page, page_size: pageSize }),
  completedTenders: (page = 1, pageSize = 10) =>
    apiGet<PaginatedResponse<TenderSummary>>('/tenders/completed', { page, page_size: pageSize }),
  tenderDetail: (id: string) => apiGet<TenderDetail>(`/tenders/${id}`),
  tenderNotices: (id: string) => apiGet<TenderNotice[]>(`/tenders/${id}/notices`),
  tenderLots: (id: string) => apiGet<TenderLot[]>(`/tenders/${id}/lots`),
  tenderDocuments: (id: string) => apiGet<TenderDocument[]>(`/tenders/${id}/documents`),
  tenderAmendments: (id: string) => apiGet<TenderAmendments>(`/tenders/${id}/amendments`),
  tenderBids: (id: string) => apiGet<TenderBid[]>(`/tenders/${id}/bids`),
  listContracts: (params: Record<string, string | number | undefined>) =>
    apiGet<PaginatedResponse<ContractRecord>>('/contracts', params),
  listBuyers: (params: Record<string, string | number | undefined>) =>
    apiGet<PaginatedResponse<Company>>('/buyers', params),
  listSuppliers: (params: Record<string, string | number | undefined>) =>
    apiGet<PaginatedResponse<Company>>('/suppliers', params),
  ingestionStatus: (token: string) =>
    apiGet<IngestionStatusResponse>('/admin/ingestion-status', undefined, token),
  dataFreshness: (token: string) =>
    apiGet<DataFreshnessResponse>('/admin/data-freshness', undefined, token),
};
