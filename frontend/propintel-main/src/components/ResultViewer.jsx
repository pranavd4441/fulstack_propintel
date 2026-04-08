/**
 * ResultViewer.jsx
 *
 * Renders the result of a property lookup based on the result type.
 *
 * Result types
 * ────────────
 *   full_report  — complete report with bhulekh + igr + risk sections
 *   bhulekh      — 7/12 extract only
 *   igr          — IGR transaction history
 *   risk         — risk score + factors
 *   json         — generic JSON tree viewer
 */

const RISK_COLORS = {
  LOW:      { bg: 'bg-green-50',  border: 'border-green-200', badge: 'bg-green-100 text-green-800',  bar: 'bg-green-500' },
  MEDIUM:   { bg: 'bg-amber-50',  border: 'border-amber-200', badge: 'bg-amber-100 text-amber-800',  bar: 'bg-amber-500' },
  HIGH:     { bg: 'bg-orange-50', border: 'border-orange-200',badge: 'bg-orange-100 text-orange-800',bar: 'bg-orange-500' },
  CRITICAL: { bg: 'bg-red-50',    border: 'border-red-200',   badge: 'bg-red-100 text-red-800',      bar: 'bg-red-600' },
};

export default function ResultViewer({ data, resultType, onReset }) {
  if (!data) return null;

  return (
    <div className="space-y-4">
      {/* Header bar */}
      <div className="flex items-center justify-between">
        <h3 className="text-base font-semibold text-gray-800">Results</h3>
        {onReset && (
          <button
            onClick={onReset}
            className="text-xs text-gray-400 hover:text-gray-600 underline transition-colors"
          >
            New search
          </button>
        )}
      </div>

      {/* Route to correct renderer */}
      {resultType === 'full_report' && <FullReportView report={data?.report ?? data} />}
      {resultType === 'bhulekh'     && <BhulekhView data={data} />}
      {resultType === 'igr'         && <IgrView data={data?.report?.igr_history ?? data} />}
      {resultType === 'risk'        && <RiskView data={data} />}
      {resultType === 'json'        && <JsonView data={data} />}
    </div>
  );
}

// ── Full report ───────────────────────────────────────────────────────────────

function FullReportView({ report }) {
  if (!report) return <JsonView data={report} />;

  return (
    <div className="space-y-4">
      {/* Location card */}
      {report.location && (
        <SectionCard title="Property" icon="📍">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
            {Object.entries(report.location).map(([k, v]) => v && (
              <div key={k} className="contents">
                <dt className="text-gray-500 capitalize">{k.replace(/_/g, ' ')}</dt>
                <dd className="text-gray-800 font-medium">{v}</dd>
              </div>
            ))}
          </dl>
        </SectionCard>
      )}

      {/* Risk assessment */}
      {report.risk_assessment && report.risk_assessment.status === 'success' && (
        <RiskView data={report.risk_assessment} />
      )}

      {/* Bhulekh */}
      {report.bhulekh_extract && (
        <BhulekhView data={report.bhulekh_extract} />
      )}

      {/* IGR */}
      {report.igr_history && (
        <IgrView data={report.igr_history} />
      )}
    </div>
  );
}

// ── Risk view ─────────────────────────────────────────────────────────────────

function RiskView({ data }) {
  const level  = data?.risk_level ?? 'LOW';
  const score  = data?.risk_score ?? 0;
  const colors = RISK_COLORS[level] ?? RISK_COLORS.LOW;
  const factors = data?.risk_factors ?? [];
  const docs    = data?.recommended_documents ?? [];

  return (
    <SectionCard title="Risk assessment" icon="⚠️">
      {/* Score bar */}
      <div className={`rounded-lg ${colors.bg} border ${colors.border} p-4 space-y-3`}>
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-600">Risk score</span>
          <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${colors.badge}`}>
            {level}
          </span>
        </div>
        <div className="flex items-end gap-3">
          <span className="text-4xl font-bold text-gray-800">{score}</span>
          <span className="text-sm text-gray-400 mb-1">/ 100</span>
        </div>
        <div className="w-full bg-gray-100 rounded-full h-2">
          <div
            className={`${colors.bar} h-2 rounded-full transition-all duration-700`}
            style={{ width: `${score}%` }}
          />
        </div>
      </div>

      {/* Risk factors */}
      {factors.length > 0 && (
        <div className="space-y-1">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Risk factors</p>
          <ul className="space-y-1">
            {factors.map((f, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-700">
                <span className="text-red-400 mt-0.5 flex-shrink-0">✕</span>
                {f}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Recommended docs */}
      {docs.length > 0 && (
        <div className="space-y-1">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Recommended documents</p>
          <ul className="space-y-1">
            {docs.map((d, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-700">
                <span className="text-blue-400 mt-0.5 flex-shrink-0">→</span>
                {d}
              </li>
            ))}
          </ul>
        </div>
      )}
    </SectionCard>
  );
}

// ── Bhulekh view ──────────────────────────────────────────────────────────────

function BhulekhView({ data }) {
  const status = data?.status;
  const text   = data?.data?.text ?? data?.raw_extract?.text;

  return (
    <SectionCard title="7/12 extract (Bhulekh)" icon="📄">
      <StatusBadge status={status} />
      {text ? (
        <pre className="mt-2 rounded-lg bg-gray-50 border border-gray-100 p-3 text-xs
                        text-gray-700 whitespace-pre-wrap break-words font-mono overflow-auto max-h-64">
          {text}
        </pre>
      ) : (
        <p className="text-sm text-gray-400 mt-2 italic">
          {status === 'error' ? data.error : 'No extract data available.'}
        </p>
      )}
    </SectionCard>
  );
}

// ── IGR view ──────────────────────────────────────────────────────────────────

function IgrView({ data }) {
  if (!data) return null;
  const status     = data.status;
  const byYear     = data.results_by_year ?? {};
  const total      = data.total_records ?? 0;
  const years      = data.years_searched ?? [];
  const failed     = data.failed_years ?? [];
  const noData     = data.no_data_years ?? [];

  return (
    <SectionCard title="IGR transaction history" icon="📋">
      <StatusBadge status={status} />

      {status === 'success' && (
        <div className="space-y-3 mt-2">
          {/* Summary row */}
          <div className="flex flex-wrap gap-3 text-sm">
            <Chip label={`${total} record${total !== 1 ? 's' : ''} found`} color="blue" />
            <Chip label={`${years.length} year${years.length !== 1 ? 's' : ''} searched`} color="gray" />
            {failed.length > 0 && <Chip label={`${failed.length} failed`} color="red" />}
          </div>

          {/* Year-by-year records */}
          {Object.entries(byYear).map(([year, records]) => (
            records.length > 0 && (
              <div key={year}>
                <p className="text-xs font-semibold text-gray-500 mb-1">{year}</p>
                <div className="space-y-2">
                  {records.map((rec, i) => (
                    <IgrRecord key={i} rec={rec} />
                  ))}
                </div>
              </div>
            )
          ))}

          {total === 0 && (
            <p className="text-sm text-gray-400 italic">No transactions found for the searched years.</p>
          )}
        </div>
      )}

      {status === 'error' && (
        <p className="text-sm text-red-500 mt-2">{data.error}</p>
      )}
    </SectionCard>
  );
}

function IgrRecord({ rec }) {
  return (
    <div className="rounded-lg border border-gray-100 bg-gray-50 p-3 text-xs space-y-1">
      <div className="flex items-center justify-between">
        <span className="font-semibold text-gray-700">Doc #{rec.doc_no}</span>
        <span className="text-gray-400">{rec.registration_date}</span>
      </div>
      <p className="text-gray-600">{rec.deed_name}</p>
      <div className="grid grid-cols-2 gap-x-3 text-gray-500">
        <span>Seller: <span className="text-gray-700">{rec.seller_name}</span></span>
        <span>Buyer: <span className="text-gray-700">{rec.purchaser_name}</span></span>
      </div>
      {rec.property_description && (
        <p className="text-gray-500 truncate">{rec.property_description}</p>
      )}
    </div>
  );
}

// ── Generic JSON viewer ───────────────────────────────────────────────────────

function JsonView({ data }) {
  return (
    <SectionCard title="Response data" icon="{}">
      <pre className="rounded-lg bg-gray-50 border border-gray-100 p-3 text-xs
                      text-gray-700 overflow-auto max-h-96 font-mono">
        {JSON.stringify(data, null, 2)}
      </pre>
    </SectionCard>
  );
}

// ── Shared UI primitives ──────────────────────────────────────────────────────

function SectionCard({ title, icon, children }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4 space-y-3 shadow-sm">
      <div className="flex items-center gap-2">
        <span className="text-base">{icon}</span>
        <h4 className="text-sm font-semibold text-gray-700">{title}</h4>
      </div>
      {children}
    </div>
  );
}

function StatusBadge({ status }) {
  const map = {
    success:    'bg-green-100 text-green-700',
    error:      'bg-red-100 text-red-700',
    not_run:    'bg-gray-100 text-gray-500',
    scraped:    'bg-green-100 text-green-700',
    captcha_needed: 'bg-amber-100 text-amber-700',
    dropdown_only:  'bg-gray-100 text-gray-600',
  };
  if (!status) return null;
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${map[status] ?? 'bg-gray-100 text-gray-500'}`}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}

function Chip({ label, color }) {
  const colors = {
    blue: 'bg-blue-50 text-blue-700 border-blue-100',
    gray: 'bg-gray-50 text-gray-600 border-gray-200',
    red:  'bg-red-50 text-red-600 border-red-100',
  };
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border ${colors[color] ?? colors.gray}`}>
      {label}
    </span>
  );
}
