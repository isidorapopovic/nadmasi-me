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

async function apiPost<T>(
  path: string,
  body: Record<string, unknown>,
  bearerToken?: string,
): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (bearerToken) {
    headers.Authorization = `Bearer ${bearerToken}`;
  }
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody && typeof errBody.detail === 'string') {
        detail = `${detail}: ${errBody.detail}`;
      }
    } catch {
      // ignore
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
  competitionIntelligence: () =>
    apiGet<{
      generated_at_utc: string;
      methodology: string;
      items: Array<{
        cpv_code: string;
        currency: string;
        tender_count: number;
        disclosed_bid_tender_count: number;
        single_bid_count: number;
        single_bid_rate: number | null;
        avg_bidder_count: number | null;
        cancellation_rate: number;
        hhi_concentration: number | null;
        data_completeness_score: number;
      }>;
    }>('/intelligence/competition'),
  hybridSearch: (q: string, mode: 'lexical' | 'semantic' | 'hybrid' = 'hybrid') =>
    apiGet<{
      query: string;
      mode: string;
      total: number;
      items: Array<{
        chunk_id: string;
        document_id: string;
        tender_id: string | null;
        tender_title: string | null;
        page_number: number | null;
        sheet_name: string | null;
        source_url: string | null;
        snippet: string;
        lexical_score: number;
        semantic_score: number;
        rrf_score: number;
      }>;
    }>('/search/hybrid', { q, mode }),
  documentQa: (question: string) =>
    apiGet<{
      question: string;
      answer_sr: string;
      abstained: boolean;
      grounding_verified: boolean;
      human_review_notice: string;
      citations: Array<{
        chunk_id: string;
        document_id: string;
        page_number: number | null;
        quoted_excerpt: string;
      }>;
    }>('/ai/qa', { question }),
  competitorIntelligence: () =>
    apiGet<{
      methodology_note_sr: string;
      actors: Array<{
        company_id: string;
        legal_name_raw: string;
        pib: string | null;
        observed_bids_count: number;
        observed_awards_count: number;
        observed_contracts_count: number;
        observed_win_rate: number | null;
      }>;
    }>('/intelligence/competitors'),
  sourceCoverage: () =>
    apiGet<{
      data_categories: string[];
      sources: Array<{
        source_id: string;
        name: string;
        owner: string;
        classification: string;
        automated_ingestion_permitted: boolean;
        license_code: string;
        formats: string[];
        historical_coverage: string;
        notes: string;
      }>;
    }>('/sources/coverage'),
  uploadAdminExport: (
    payload: { filename: string; content_base64: string; source_system?: string; natural_id_field?: string },
    token: string,
  ) =>
    apiPost<{
      manifest: {
        file_name: string;
        file_sha256: string;
        file_format: string;
        total_rows: number;
        valid_rows: number;
        duplicate_rows: number;
        quarantined_rows: number;
        quarantine_errors: string[];
      };
      preview_ids: string[];
    }>('/admin/uploads/export', payload, token),
  listEvalAnnotations: () =>
    apiGet<{
      total: number;
      approved: number;
      target_questions: number;
      items: Array<{
        id: string;
        question: string;
        script: 'latin' | 'cyrillic';
        expected_answer: string;
        document_id: string;
        page_number: number | null;
        evidence_quotation: string;
        reviewer_name: string;
        reviewer_comment: string;
        should_abstain: boolean;
        human_approved: boolean;
        approved_by: string | null;
        approved_at_utc: string | null;
      }>;
    }>('/eval/annotations'),
  createEvalAnnotation: (payload: Record<string, unknown>, token: string) =>
    apiPost<Record<string, unknown>>('/eval/annotations', payload, token),
  approveEvalAnnotation: (id: string, reviewer_name: string, token: string, comment?: string) =>
    apiPost<Record<string, unknown>>(`/eval/annotations/${id}/approve`, { reviewer_name, comment }, token),
  decideEvalAnnotation: (
    id: string,
    payload: {
      action:
        | 'APPROVE'
        | 'REJECT'
        | 'CORRECT'
        | 'CORRECT_ANSWER'
        | 'CORRECT_EVIDENCE'
        | 'CHANGE_LOCATOR'
        | 'MARK_UNANSWERABLE'
        | 'FLAG_AMBIGUOUS'
        | 'REQUEST_EXPERT_REVIEW';
      reviewer_name: string;
      expected_answer?: string;
      evidence_quotation?: string;
      page_number?: number;
      structural_locator?: string;
      comment?: string;
    },
    token: string,
  ) => apiPost<Record<string, unknown>>(`/eval/annotations/${id}/decision`, payload, token),
  assessBundle: (payload: {
    procedure_id: string;
    documents: Array<{
      filename: string;
      content_base64: string;
      version_number: number;
      confirmed_amendment: boolean;
    }>;
    question?: string;
  }) =>
    apiPost<{
      bundle_id: string;
      procedure_id: string;
      documents: Array<{
        document_id: string;
        filename: string;
        category: string;
        version_number: number;
        parse_status: string;
        pages: number | null;
        chunk_count: number;
        requirement_count: number;
        content_sha256: string;
      }>;
      total_chunks: number;
      total_requirements: number;
      requirements: Array<{
        requirement_id: string;
        category: string;
        original_text: string;
        obligation: string;
        numeric_threshold: number | null;
        unit: string | null;
        currency: string | null;
        applicable_deadline: string | null;
        evidence_quotation: string;
        document_id: string;
        structural_locator: string;
        confidence: number;
        human_review_status: string;
      }>;
      amendment_comparison: {
        confirmed_amendment: boolean;
        relationship_status: string;
        total_changes: number;
        changes: Array<{
          change_type: string;
          category: string;
          summary: string;
          old_value: string | null;
          new_value: string | null;
        }>;
      } | null;
      grounded_qa: {
        question: string;
        query_class: string;
        abstained: boolean;
        answer: string;
        confidence: number;
        contradictions: string[];
        review_recommendation: string;
        citations: Array<{
          document_id: string;
          structural_locator: string;
          section_heading: string;
          quotation: string;
          citation_verified: boolean;
        }>;
      } | null;
      missing_information: string[];
    }>('/commercial/assess-bundle', payload),
  assessDocument: (payload: Record<string, unknown>) =>
    apiPost<{
      document_id: string;
      filename: string;
      document_sha256: string;
      parse_status: string;
      page_count: number | null;
      required_document_checklist: Array<{ document_item: string; priority: string; evidence_excerpt: string }>;
      detected_deadlines: Array<{ detected_dates: string[]; page_number: number | null; excerpt: string }>;
      required_certifications_detected: string[];
      disqualification_risks: Array<{ risk_type: string; severity: string; detail_sr: string }>;
      eligibility: {
        mandatory_requirements: Array<{ category: string; quoted_excerpt: string; page_number: number | null }>;
        optional_requirements: Array<{ category: string; quoted_excerpt: string; page_number: number | null }>;
        scoring_criteria: Array<{ category: string; quoted_excerpt: string; page_number: number | null }>;
      };
      disclaimer_sr: string;
      markdown_report: string;
    }>('/commercial/assess-document', payload),
  askDocument: (payload: { filename: string; content_base64: string; question: string }) =>
    apiPost<{
      question: string;
      abstained: boolean;
      answer_sr: string;
      human_review_notice: string;
      citations: Array<{ document_id: string; line_number: number; quoted_excerpt: string }>;
    }>('/commercial/ask-document', payload),
  liveMetrics: () =>
    apiGet<{
      totals: {
        unique_procedures: number;
        notices: number;
        awards: number;
        contracts: number;
        suppliers: number;
        contracting_authorities: number;
        lifecycle_events: number;
      };
      scope_split: {
        serbian_domestic_procedures: number;
        international_serbia_procedures: number;
      };
      missing_fields: {
        tenders_missing_cpv: number;
        tenders_missing_estimated_value: number;
        tenders_missing_published_date: number;
      };
      source_breakdown: Array<{
        source_system: string;
        scope: string;
        procedures_count: number;
        earliest_published_date: string | null;
        latest_published_date: string | null;
      }>;
      entity_resolution_review_queue: {
        pending_count: number;
        items: Array<{
          id: string;
          left_company_id: string;
          right_company_id: string;
          confidence_score: number;
          status: string;
        }>;
      };
    }>('/sources/live-metrics'),
};
