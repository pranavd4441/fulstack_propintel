/**
 * useApi.js
 *
 * Generic hook for calling the PropIntel dispatcher.
 * Handles loading state, error state, and response data.
 *
 * Usage
 * ─────
 * const { call, data, loading, error, reset } = useApi();
 *
 * // Trigger a call
 * await call('risk_engine', 'calculate', { owner_name: 'Ramesh' });
 *
 * // The hook also accepts an optional onSuccess / onError callback
 * const { call } = useApi({ onSuccess: (data) => console.log(data) });
 */
import { useState, useCallback, useRef } from 'react';
import { dispatch, ApiError } from '../services/apiService';
import { getDistricts, getTalukas, getVillages } from '../services/api';

export function useApi({ onSuccess, onError } = {}) {
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState(null);

  // Allow cancellation: if the component unmounts mid-request, don't setState
  const mountedRef = useRef(true);
  // eslint-disable-next-line no-unused-vars
  const _ = (() => { mountedRef.current = true; return () => { mountedRef.current = false; }; })();

  const call = useCallback(async (module, action, params = {}) => {
    setLoading(true);
    setError(null);

    try {
      const result = await dispatch(module, action, params);
      if (mountedRef.current) {
        setData(result);
        onSuccess?.(result);
      }
      return result;
    } catch (err) {
      if (mountedRef.current) {
        const msg = err instanceof ApiError ? err.message : 'Unexpected error';
        setError(msg);
        onError?.(err);
      }
      return null;
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [onSuccess, onError]);

  const reset = useCallback(() => {
    setData(null);
    setError(null);
    setLoading(false);
  }, []);

  return { call, data, loading, error, reset };
}

/**
 * useRemoteOptions
 *
 * Fetches dropdown options from the backend when a dependency changes.
 * Used by the dynamic form renderer for "remote" type fields.
 *
 * @param {string} module
 * @param {string} action
 * @param {object} params        - params to pass (e.g. { district: "1" })
 * @param {string} responseKey   - key in the response that holds the array
 * @param {boolean} enabled      - whether to fetch (false = skip)
 */
import { useEffect } from 'react';

export function useRemoteOptions(module, action, params, responseKey, enabled = true) {
  const [options,  setOptions]  = useState([]);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);

  // Stable key from params to detect changes
  const paramsKey = JSON.stringify(params);

  useEffect(() => {
    if (!enabled) {
      setOptions([]);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    const loadOptions = async () => {
      if (module === 'scraper' && action === 'get_districts') {
        return getDistricts();
      }

      if (module === 'scraper' && action === 'get_talukas') {
        return getTalukas(params.district ?? params.district_id);
      }

      if (module === 'scraper' && action === 'get_villages') {
        return getVillages(
          params.district ?? params.district_id,
          params.taluka ?? params.taluka_id,
        );
      }

      const data = await dispatch(module, action, params);
      return Array.isArray(data?.[responseKey]) ? data[responseKey] : [];
    };

    loadOptions()
      .then(result => {
        if (!cancelled) {
          setOptions(Array.isArray(result) ? result : []);
        }
      })
      .catch(err => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [module, action, paramsKey, responseKey, enabled]);

  return { options, loading, error };
}
