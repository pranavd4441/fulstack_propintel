/**
 * DynamicField.jsx
 *
 * Renders one form field based on its config object from moduleConfig.js.
 * Supports: text, number, year, select (static), remote (dynamic dropdown).
 *
 * Props
 * ─────
 *   fieldConfig  — field definition from moduleConfig.js
 *   value        — current field value
 *   onChange     — (key, value) => void
 *   formValues   — all current form values (needed for dependsOn resolution)
 *   disabled     — boolean
 */
import { useRemoteOptions } from '../hooks/useApi';

export default function DynamicField({ fieldConfig, value, onChange, formValues, disabled }) {
  const {
    key, label, type, placeholder, required,
    options: staticOptions,
    fetchModule, fetchAction, responseKey, valueKey, labelKey,
    dependsOn, min, max,
  } = fieldConfig;

  const baseClass =
    'w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-gray-800 ' +
    'placeholder-gray-400 focus:border-purple-400 focus:outline-none focus:ring-2 ' +
    'focus:ring-purple-100 disabled:bg-gray-50 disabled:text-gray-400 transition-colors';

  // ── Remote dropdown ─────────────────────────────────────────────────────────
  if (type === 'remote') {
    // Resolve dependency values
    const deps = Array.isArray(dependsOn) ? dependsOn : (dependsOn ? [dependsOn] : []);
    const depParams = {};
    deps.forEach(dep => { depParams[dep] = formValues[dep]; });
    const enabled = deps.length === 0 || deps.every(d => Boolean(formValues[d]));

    const { options, loading } = useRemoteOptions(
      fetchModule, fetchAction, depParams, responseKey, enabled,
    );

    return (
      <FieldWrapper label={label} required={required} fieldKey={key}>
        <select
          id={key}
          value={value ?? ''}
          disabled={disabled || loading || !enabled}
          onChange={e => {
            const selectedOption = options.find(
              opt => String(opt[valueKey]) === String(e.target.value),
            );
            onChange(key, e.target.value, {
              [`${key}_name`]: selectedOption ? selectedOption[labelKey] : '',
            });
          }}
          className={baseClass}
        >
          <option value="">
            {loading ? 'Loading…' : !enabled ? `Select ${deps[deps.length - 1]} first` : placeholder ?? `Select ${label}…`}
          </option>
          {options.map(opt => (
            <option key={opt[valueKey]} value={opt[valueKey]}>
              {opt[labelKey]}
            </option>
          ))}
        </select>
      </FieldWrapper>
    );
  }

  // ── Static select ───────────────────────────────────────────────────────────
  if (type === 'select') {
    return (
      <FieldWrapper label={label} required={required} fieldKey={key}>
        <select
          id={key}
          value={value ?? ''}
          disabled={disabled}
          onChange={e => onChange(key, e.target.value)}
          className={baseClass}
        >
          <option value="">{placeholder ?? `Select…`}</option>
          {(staticOptions ?? []).map(opt => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>
      </FieldWrapper>
    );
  }

  // ── Year / number ───────────────────────────────────────────────────────────
  if (type === 'number' || type === 'year') {
    return (
      <FieldWrapper label={label} required={required} fieldKey={key}>
        <input
          id={key}
          type="number"
          min={min}
          max={max}
          value={value ?? ''}
          disabled={disabled}
          placeholder={placeholder ?? ''}
          onChange={e => onChange(key, e.target.value)}
          className={baseClass}
        />
      </FieldWrapper>
    );
  }

  // ── Text (default) ──────────────────────────────────────────────────────────
  return (
    <FieldWrapper label={label} required={required} fieldKey={key}>
      <input
        id={key}
        type="text"
        value={value ?? ''}
        disabled={disabled}
        placeholder={placeholder ?? ''}
        onChange={e => onChange(key, e.target.value)}
        className={baseClass}
      />
    </FieldWrapper>
  );
}

function FieldWrapper({ label, required, fieldKey, children }) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={fieldKey} className="text-xs font-medium text-gray-600">
        {label}
        {required && <span className="text-red-400 ml-0.5">*</span>}
      </label>
      {children}
    </div>
  );
}
