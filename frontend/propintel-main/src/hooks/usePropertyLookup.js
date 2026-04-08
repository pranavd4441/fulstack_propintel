/**
 * usePropertyLookup.js
 *
 * Manages the complete property lookup lifecycle including the
 * two-phase Bhulekh CAPTCHA flow.
 *
 * States
 * ──────
 *   idle            — nothing running
 *   loading         — IGR / phase-1 request in flight
 *   captcha_required — waiting for user to solve CAPTCHA
 *   captcha_wrong   — user submitted wrong answer, new image shown
 *   submitting      — phase-2 CAPTCHA submit in flight
 *   complete        — final report ready
 *   error           — terminal error
 */
import { useState, useCallback } from 'react';
import { dispatch, ApiError } from '../services/apiService';
import { buildNormalizedActionParams } from '../services/propertyParams';

export const LOOKUP_STATE = {
  IDLE:             'idle',
  LOADING:          'loading',
  CAPTCHA_REQUIRED: 'captcha_required',
  CAPTCHA_WRONG:    'captcha_wrong',
  SUBMITTING:       'submitting',
  COMPLETE:         'complete',
  ERROR:            'error',
};

export function usePropertyLookup() {
  const [state,       setState]      = useState(LOOKUP_STATE.IDLE);
  const [report,      setReport]     = useState(null);
  const [error,       setError]      = useState(null);
  const [captchaB64,  setCaptchaB64] = useState(null);
  const [sessionId,   setSessionId]  = useState(null);
  const [igrResult,   setIgrResult]  = useState(null);
  const [lookupInputs, setLookupInputs] = useState(null);

  // ── Phase 1: start lookup ─────────────────────────────────────────────────
  const startLookup = useCallback(async (formValues, actionConfig) => {
    setState(LOOKUP_STATE.LOADING);
    setError(null);
    setReport(null);
    setCaptchaB64(null);
    setSessionId(null);

    const params = buildNormalizedActionParams(formValues, actionConfig);
    const extraParams = params.extra_params ?? { ...(actionConfig.extraParams ?? {}) };

    try {
      const data = await dispatch(
        actionConfig.dispatchModule,
        actionConfig.dispatchAction,
        params,
      );

      if (data?.status === 'captcha_required') {
        setCaptchaB64(data.captcha_image_b64);
        setSessionId(data.session_id);
        setIgrResult(data.igr_result ?? null);
        setLookupInputs({ ...params, mode: extraParams.mode });
        setState(LOOKUP_STATE.CAPTCHA_REQUIRED);
      } else if (data?.status === 'complete') {
        setReport(data.report);
        setState(LOOKUP_STATE.COMPLETE);
      } else {
        // Non-property dispatch (risk engine, etc.) — data IS the result
        setReport(data);
        setState(LOOKUP_STATE.COMPLETE);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'An unexpected error occurred.');
      setState(LOOKUP_STATE.ERROR);
    }
  }, []);

  // ── Phase 2: submit CAPTCHA answer ────────────────────────────────────────
  const submitCaptcha = useCallback(async (captchaAnswer) => {
    if (!sessionId) return;
    setState(LOOKUP_STATE.SUBMITTING);

    try {
      const data = await dispatch('property', 'submit_captcha', {
        session_id:     sessionId,
        captcha_answer: captchaAnswer.trim().toUpperCase(),
        igr_result:     igrResult,
        ...(lookupInputs ?? {}),
      });

      if (data?.status === 'captcha_wrong') {
        setCaptchaB64(data.captcha_image_b64);
        setSessionId(data.session_id);
        setState(LOOKUP_STATE.CAPTCHA_WRONG);
      } else if (data?.status === 'complete') {
        setReport(data.report);
        setState(LOOKUP_STATE.COMPLETE);
      } else {
        setError('Unexpected response from server.');
        setState(LOOKUP_STATE.ERROR);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Submission failed.');
      setState(LOOKUP_STATE.ERROR);
    }
  }, [sessionId, igrResult, lookupInputs]);

  const reset = useCallback(() => {
    setState(LOOKUP_STATE.IDLE);
    setReport(null);
    setError(null);
    setCaptchaB64(null);
    setSessionId(null);
    setIgrResult(null);
    setLookupInputs(null);
  }, []);

  return {
    state,
    report,
    error,
    captchaB64,
    igrResult,      // available during CAPTCHA phase so UI can pre-render IGR
    startLookup,
    submitCaptcha,
    reset,
    isLoading:   state === LOOKUP_STATE.LOADING || state === LOOKUP_STATE.SUBMITTING,
    needsCaptcha: state === LOOKUP_STATE.CAPTCHA_REQUIRED || state === LOOKUP_STATE.CAPTCHA_WRONG,
    isComplete:  state === LOOKUP_STATE.COMPLETE,
    hasError:    state === LOOKUP_STATE.ERROR,
  };
}
