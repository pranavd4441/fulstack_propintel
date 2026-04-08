/**
 * moduleConfig.js
 *
 * The single source of truth for every module, action, and its form schema.
 *
 * To add a new module:  add an entry to MODULES below.
 * To add a new action:  add it under the relevant module's `actions` array.
 * No component code needs to change.
 *
 * Field types
 * ───────────
 *   text        — plain text input
 *   number      — numeric input
 *   select      — static dropdown (options array required)
 *   remote      — dynamic dropdown fetched from backend
 *   year        — number input with sensible year constraints
 *   captcha     — special: rendered by CaptchaInput component
 *
 * Remote field config
 * ───────────────────
 *   fetchModule / fetchAction  — which dispatcher call to load options
 *   dependsOn                  — field key whose value is passed as a param
 *   valueKey / labelKey        — which keys to use from the returned list
 */

// ── Shared location fields (reused across modules) ────────────────────────────

const LOCATION_FIELDS = [
  {
    key:          'district',
    label:        'District',
    type:         'remote',
    fetchModule:  'scraper',
    fetchAction:  'get_districts',
    responseKey:  'districts',
    valueKey:     'value',
    labelKey:     'text',
    placeholder:  'Select district…',
    required:     true,
  },
  {
    key:          'taluka',
    label:        'Taluka',
    type:         'remote',
    fetchModule:  'scraper',
    fetchAction:  'get_talukas',
    responseKey:  'talukas',
    valueKey:     'value',
    labelKey:     'text',
    dependsOn:    'district',
    placeholder:  'Select taluka…',
    required:     true,
  },
  {
    key:          'village',
    label:        'Village',
    type:         'remote',
    fetchModule:  'scraper',
    fetchAction:  'get_villages',
    responseKey:  'villages',
    valueKey:     'value',
    labelKey:     'text',
    dependsOn:    ['district', 'taluka'],
    placeholder:  'Select village…',
    required:     true,
  },
  {
    key:         'property_no',
    label:       'Survey / Property number',
    type:        'text',
    placeholder: 'e.g. 123/1A',
    required:    true,
  },
];

const YEAR_RANGE_FIELDS = [
  {
    key:         'year_start',
    label:       'Year from',
    type:        'year',
    defaultValue: new Date().getFullYear(),
    min:         2000,
    max:         new Date().getFullYear(),
    required:    true,
  },
  {
    key:         'year_end',
    label:       'Year to',
    type:        'year',
    defaultValue: new Date().getFullYear() - 4,
    min:         2000,
    max:         new Date().getFullYear(),
    required:    true,
  },
];

// ── Module registry ───────────────────────────────────────────────────────────

export const MODULES = {

  // ── Property unified lookup ─────────────────────────────────────────────────
  property: {
    label: 'Property lookup',
    icon:  '🏠',
    color: 'purple',
    actions: {

      lookup_712: {
        label:       '7/12 extract only',
        description: 'Fetch Bhulekh Satbara extract for a single property',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: '712_only' },
        fields:      LOCATION_FIELDS,
        resultType:  'bhulekh',
      },

      lookup_igr: {
        label:       'IGR transaction history',
        description: 'Fetch IGR registration records across a year range',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: 'igr_only' },
        fields: [
          ...LOCATION_FIELDS,
          ...YEAR_RANGE_FIELDS,
        ],
        resultType: 'igr',
      },

      lookup_igr_year: {
        label:       'IGR — specific year',
        description: 'Fetch IGR records for one specific year',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: 'igr_year' },
        fields: [
          ...LOCATION_FIELDS,
          {
            key:         'year',
            label:       'Year',
            type:        'year',
            defaultValue: new Date().getFullYear(),
            min:         2000,
            max:         new Date().getFullYear(),
            required:    true,
            isExtraParam: true,
          },
        ],
        resultType: 'igr',
      },

      lookup_full: {
        label:       'Full property report',
        description: '7/12 + IGR history + risk assessment combined',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: 'full_report' },
        fields: [
          ...LOCATION_FIELDS,
          ...YEAR_RANGE_FIELDS,
        ],
        resultType: 'full_report',
      },

      lookup_712_risk: {
        label:       '7/12 + risk assessment',
        description: 'Bhulekh extract with risk scoring',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: '712_and_risk' },
        fields:      LOCATION_FIELDS,
        resultType:  'full_report',
      },

      lookup_igr_risk: {
        label:       'IGR + risk assessment',
        description: 'IGR history with risk scoring',
        dispatchModule: 'property',
        dispatchAction: 'lookup',
        extraParams: { mode: 'igr_and_risk' },
        fields: [
          ...LOCATION_FIELDS,
          ...YEAR_RANGE_FIELDS,
        ],
        resultType: 'full_report',
      },
    },
  },

  // ── Risk engine (standalone) ────────────────────────────────────────────────
  risk_engine: {
    label: 'Risk engine',
    icon:  '⚠️',
    color: 'amber',
    actions: {

      calculate: {
        label:       'Calculate risk score',
        description: 'Run risk assessment on manually-entered property data',
        dispatchModule: 'risk_engine',
        dispatchAction: 'calculate',
        fields: [
          { key: 'owner_name',               label: 'Owner name',             type: 'text',   required: false },
          { key: 'encumbrance',              label: 'Encumbrance present?',   type: 'select', options: [{value:'true',label:'Yes'},{value:'false',label:'No'}], required: false },
          { key: 'litigation_pending',       label: 'Litigation pending?',    type: 'select', options: [{value:'true',label:'Yes'},{value:'false',label:'No'}], required: false },
          { key: 'igr_record_available',     label: 'IGR record found?',      type: 'select', options: [{value:'true',label:'Yes'},{value:'false',label:'No'}], required: false },
          { key: 'government_acquisition',   label: 'Government acquisition?',type: 'select', options: [{value:'true',label:'Yes'},{value:'false',label:'No'}], required: false },
          { key: 'stated_area_sqft',         label: 'Stated area (sq ft)',    type: 'number', required: false },
          { key: 'recorded_area_sqft',       label: 'Recorded area (sq ft)',  type: 'number', required: false },
          { key: 'months_since_last_transfer', label: 'Months since transfer',type: 'number', required: false },
        ],
        resultType: 'risk',
      },

      describe_rules: {
        label:       'View scoring rules',
        description: 'List all risk engine rules and their weights',
        dispatchModule: 'risk_engine',
        dispatchAction: 'describe_rules',
        fields:      [],
        resultType:  'json',
      },
    },
  },

  // ── Dropdown utilities ──────────────────────────────────────────────────────
  scraper_utils: {
    label: 'Dropdown lookup',
    icon:  '📋',
    color: 'teal',
    actions: {

      get_districts: {
        label:          'List districts',
        description:    'Fetch all available districts from Bhulekh',
        dispatchModule: 'scraper',
        dispatchAction: 'get_districts',
        fields:         [],
        resultType:     'json',
      },

      get_talukas: {
        label:          'List talukas',
        description:    'Fetch talukas for a district',
        dispatchModule: 'scraper',
        dispatchAction: 'get_talukas',
        fields: [
          { key: 'district', label: 'District code', type: 'text', required: true },
        ],
        resultType: 'json',
      },
    },
  },

};

// ── Helper: find action config by dispatch module+action ──────────────────────

export function findActionConfig(dispatchModule, dispatchAction, extraParams = {}) {
  for (const mod of Object.values(MODULES)) {
    for (const action of Object.values(mod.actions)) {
      if (
        action.dispatchModule === dispatchModule &&
        action.dispatchAction === dispatchAction &&
        JSON.stringify(action.extraParams ?? {}) === JSON.stringify(extraParams)
      ) {
        return action;
      }
    }
  }
  return null;
}

// ── Color map for module badges ───────────────────────────────────────────────
export const MODULE_COLORS = {
  purple: { bg: 'bg-purple-50', border: 'border-purple-200', text: 'text-purple-700', badge: 'bg-purple-100 text-purple-800' },
  amber:  { bg: 'bg-amber-50',  border: 'border-amber-200',  text: 'text-amber-700',  badge: 'bg-amber-100 text-amber-800' },
  teal:   { bg: 'bg-teal-50',   border: 'border-teal-200',   text: 'text-teal-700',   badge: 'bg-teal-100 text-teal-800' },
  blue:   { bg: 'bg-blue-50',   border: 'border-blue-200',   text: 'text-blue-700',   badge: 'bg-blue-100 text-blue-800' },
  coral:  { bg: 'bg-red-50',    border: 'border-red-200',    text: 'text-red-700',    badge: 'bg-red-100 text-red-800' },
};
