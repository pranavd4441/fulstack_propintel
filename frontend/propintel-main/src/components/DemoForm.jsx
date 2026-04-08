/**
 * DemoForm.jsx
 *
 * The main property lookup panel.
 * Replaces the static demo form with a fully functional system panel.
 *
 * Features
 * ────────
 * - Module + action selector (driven by moduleConfig.js)
 * - Dynamic form fields (dropdowns cascade from backend)
 * - Two-phase Bhulekh CAPTCHA flow
 * - Live result rendering
 * - Error feedback
 *
 * Drop-in replacement: same props surface as before (none required).
 */
import { useState, useCallback } from 'react';
import { MODULES, MODULE_COLORS } from '../config/moduleConfig';
import { usePropertyLookup, LOOKUP_STATE } from '../hooks/usePropertyLookup';
import { useApi } from '../hooks/useApi';
import { buildNormalizedActionParams } from '../services/propertyParams';
import DynamicField from './DynamicField';
import CaptchaInput from './CaptchaInput';
import ResultViewer from './ResultViewer';
import Loader, { ButtonSpinner } from './Loader';

export default function DemoForm() {
  // ── Module / action selection ───────────────────────────────────────────────
  const [selectedModule, setSelectedModule] = useState('property');
  const [selectedAction, setSelectedAction] = useState('lookup_full');
  const [formValues,     setFormValues]     = useState({});

  const moduleList  = Object.entries(MODULES);
  const moduleConf  = MODULES[selectedModule];
  const actionConf  = moduleConf?.actions?.[selectedAction];
  const colors      = MODULE_COLORS[moduleConf?.color ?? 'purple'];

  // ── Lookup state machine ────────────────────────────────────────────────────
  const {
    state, report, error, captchaB64, igrResult,
    startLookup, submitCaptcha, reset,
    isLoading, needsCaptcha, isComplete, hasError,
  } = usePropertyLookup();

  // ── Generic API hook for non-property actions (risk engine, utils) ──────────
  const { call: genericCall, data: genericData, loading: genericLoading,
          error: genericError, reset: genericReset } = useApi();

  // ── Field change handler ────────────────────────────────────────────────────
  const handleFieldChange = useCallback((key, value, extraUpdates = {}) => {
    setFormValues(prev => {
      const next = { ...prev, [key]: value, ...extraUpdates };
      // When a parent dropdown changes, clear dependent children
      const fields = actionConf?.fields ?? [];
      fields.forEach(f => {
        const deps = Array.isArray(f.dependsOn) ? f.dependsOn : (f.dependsOn ? [f.dependsOn] : []);
        if (deps.includes(key)) {
          next[f.key] = '';
          next[`${f.key}_name`] = '';
        }
      });
      return next;
    });
  }, [actionConf]);

  // ── Module/action change ────────────────────────────────────────────────────
  const handleModuleChange = (mod) => {
    setSelectedModule(mod);
    const firstAction = Object.keys(MODULES[mod]?.actions ?? {})[0] ?? '';
    setSelectedAction(firstAction);
    reset();
    genericReset();
  };

  const handleActionChange = (act) => {
    setSelectedAction(act);
    reset();
    genericReset();
  };

  // ── Form submit ─────────────────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!actionConf) return;

    // Validate required fields
    const missing = (actionConf.fields ?? [])
      .filter(f => f.required && !formValues[f.key])
      .map(f => f.label);
    if (missing.length) {
      alert(`Please fill in: ${missing.join(', ')}`);
      return;
    }

    if (actionConf.dispatchModule === 'property') {
      // Use the lookup state machine
      await startLookup(formValues, actionConf);
    } else {
      // Generic dispatch (risk engine, scraper utils, etc.)
      const params = buildNormalizedActionParams(formValues, actionConf);
      await genericCall(actionConf.dispatchModule, actionConf.dispatchAction, params);
    }
  };

  const isSubmitting = isLoading || genericLoading;
  const showResult   = isComplete || !!genericData;
  const currentError = error ?? genericError;
  const resultData   = report ?? genericData;

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="rounded-2xl border border-gray-200 bg-white shadow-lg overflow-hidden">

        {/* ── Header ───────────────────────────────────────────────────────── */}
        <div className="bg-gradient-to-r from-purple-600 to-purple-800 px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-white/20 flex items-center justify-center text-white text-sm">
              {moduleConf?.icon}
            </div>
            <div>
              <h2 className="text-white font-semibold text-base">Property Intelligence</h2>
              <p className="text-purple-200 text-xs">Powered by PropIntel backend</p>
            </div>
          </div>
        </div>

        <div className="p-6 space-y-5">

          {/* ── Module tabs ──────────────────────────────────────────────── */}
          <div className="flex gap-1 p-1 bg-gray-100 rounded-xl">
            {moduleList.map(([key, mod]) => (
              <button
                key={key}
                onClick={() => handleModuleChange(key)}
                className={`flex-1 text-xs font-medium py-1.5 px-2 rounded-lg transition-all ${
                  selectedModule === key
                    ? 'bg-white text-gray-800 shadow-sm'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                <span className="mr-1">{mod.icon}</span>
                {mod.label}
              </button>
            ))}
          </div>

          {/* ── Action selector ──────────────────────────────────────────── */}
          {moduleConf && (
            <div className="space-y-1">
              <label className="text-xs font-medium text-gray-500">Action</label>
              <div className="grid grid-cols-1 gap-1.5">
                {Object.entries(moduleConf.actions).map(([key, action]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => handleActionChange(key)}
                    className={`text-left px-3 py-2.5 rounded-lg border text-sm transition-all ${
                      selectedAction === key
                        ? `${colors.bg} ${colors.border} ${colors.text} font-medium`
                        : 'border-gray-100 bg-gray-50 text-gray-600 hover:border-gray-200 hover:bg-gray-100'
                    }`}
                  >
                    <span className="font-medium">{action.label}</span>
                    <span className="block text-xs text-gray-400 mt-0.5">{action.description}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* ── Form ─────────────────────────────────────────────────────── */}
          {actionConf && !showResult && !needsCaptcha && (
            <form onSubmit={handleSubmit} className="space-y-4">
              {actionConf.fields.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {actionConf.fields.map(field => (
                    <div
                      key={field.key}
                      className={field.key === 'property_no' ? 'sm:col-span-2' : ''}
                    >
                      <DynamicField
                        fieldConfig={field}
                        value={formValues[field.key] ?? field.defaultValue ?? ''}
                        onChange={handleFieldChange}
                        formValues={formValues}
                        disabled={isSubmitting}
                      />
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-gray-400 text-center italic py-2">
                  No input fields required for this action.
                </p>
              )}

              {/* Error */}
              {currentError && (
                <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
                  {currentError}
                </div>
              )}

              {/* Loading state */}
              {isSubmitting && (
                <Loader
                  message={
                    state === LOOKUP_STATE.LOADING
                      ? 'Running scrapers… this may take 30–60 seconds.'
                      : 'Loading…'
                  }
                />
              )}

              {/* Submit */}
              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-xl bg-purple-600 py-3 text-sm font-semibold text-white
                           hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed
                           flex items-center justify-center transition-colors"
              >
                {isSubmitting && <ButtonSpinner />}
                {isSubmitting ? 'Running…' : `Run — ${actionConf.label}`}
              </button>
            </form>
          )}

          {/* ── CAPTCHA phase ─────────────────────────────────────────────── */}
          {needsCaptcha && (
            <div className="space-y-4">
              {/* Pre-render IGR data while user solves CAPTCHA */}
              {igrResult && igrResult.total_records > 0 && (
                <div>
                  <p className="text-xs text-gray-400 mb-2">
                    IGR data loaded — solving CAPTCHA to complete 7/12 extract…
                  </p>
                  <ResultViewer
                    data={igrResult}
                    resultType="igr"
                  />
                </div>
              )}

              <CaptchaInput
                imageB64={captchaB64}
                onSubmit={submitCaptcha}
                loading={state === LOOKUP_STATE.SUBMITTING}
                isRetry={state === LOOKUP_STATE.CAPTCHA_WRONG}
              />

              <button
                onClick={reset}
                className="text-xs text-gray-400 hover:text-gray-600 underline w-full text-center"
              >
                Cancel and start over
              </button>
            </div>
          )}

          {/* ── Results ──────────────────────────────────────────────────── */}
          {showResult && resultData && (
            <ResultViewer
              data={resultData}
              resultType={actionConf?.resultType ?? 'json'}
              onReset={() => { reset(); genericReset(); }}
            />
          )}

          {/* ── Error terminal ───────────────────────────────────────────── */}
          {hasError && currentError && !showResult && (
            <div className="space-y-3">
              <div className="rounded-lg bg-red-50 border border-red-200 p-4">
                <p className="text-sm font-semibold text-red-700 mb-1">Error</p>
                <p className="text-sm text-red-600">{currentError}</p>
              </div>
              <button
                onClick={() => { reset(); genericReset(); }}
                className="text-xs text-gray-400 hover:text-gray-600 underline w-full text-center"
              >
                Try again
              </button>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}
