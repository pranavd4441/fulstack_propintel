function normalizePrimitiveValue(field, value) {
  if (field.type === "number" || field.type === "year") {
    return Number(value);
  }

  if (value === "true") {
    return true;
  }

  if (value === "false") {
    return false;
  }

  return value;
}

function addLocationAliases(params) {
  const next = { ...params };

  if (next.district != null && next.district !== "") {
    next.district_id = next.district;
  }

  if (next.district_name != null && next.district_name !== "") {
    next.district_label = next.district_name;
  }

  if (next.taluka != null && next.taluka !== "") {
    next.taluka_id = next.taluka;
  }

  if (next.taluka_name != null && next.taluka_name !== "") {
    next.taluka_label = next.taluka_name;
  }

  if (next.village != null && next.village !== "") {
    next.village_code = next.village;
    next.village_id = next.village;
  }

  if (next.village_name != null && next.village_name !== "") {
    next.village_label = next.village_name;
  }

  if (next.property_no != null && next.property_no !== "") {
    next.survey_number = next.property_no;
  }

  if (next.survey_number != null && next.survey_number !== "") {
    next.property_no = next.survey_number;
  }

  return next;
}

export function buildNormalizedActionParams(formValues = {}, actionConfig) {
  const extraParams = { ...(actionConfig?.extraParams ?? {}) };
  const baseParams = {};
  const mode = extraParams.mode;

  if (mode) {
    delete extraParams.mode;
  }

  for (const field of actionConfig?.fields ?? []) {
    const rawValue = formValues[field.key];

    if (rawValue === undefined || rawValue === "") {
      continue;
    }

    const value = normalizePrimitiveValue(field, rawValue);

    if (field.isExtraParam) {
      extraParams[field.key] = value;
    } else {
      baseParams[field.key] = value;
    }
  }

  ["year_start", "year_end", "year"].forEach((key) => {
    if (formValues[key] !== undefined && formValues[key] !== "") {
      extraParams[key] = Number(formValues[key]);
      delete baseParams[key];
    }
  });

  const normalizedBaseParams = addLocationAliases(baseParams);

  ["district_name", "taluka_name", "village_name"].forEach((key) => {
    if (formValues[key] !== undefined && formValues[key] !== "") {
      normalizedBaseParams[key] = formValues[key];
    }
  });

  if (Object.keys(extraParams).length === 0) {
    return mode
      ? { ...normalizedBaseParams, mode }
      : normalizedBaseParams;
  }

  return {
    ...normalizedBaseParams,
    ...(mode ? { mode } : {}),
    extra_params: extraParams,
  };
}
