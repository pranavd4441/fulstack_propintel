import React, { useEffect, useRef, useState } from "react";
import * as api from "../services/api.js";
import "../styles/property.css";

const INITIAL_FORM = {
  district: "",
  taluka: "",
  village: "",
  survey_number: "",
};

const INITIAL_LOADING = {
  districts: false,
  talukas: false,
  villages: false,
  session: false,
  captcha: false,
};

function hasResultData(result) {
  return Boolean(
    result.rawExtract ||
      result.pdfBase64 ||
      result.pdfPath ||
      result.images.length > 0
  );
}

function getResultMessage(result) {
  if (result.pdfBase64 || result.pdfPath) {
    return "7/12 extract is ready.";
  }

  if (result.rawExtract) {
    return "7/12 extract data loaded successfully.";
  }

  if (result.images.length > 0) {
    return "Extracted images are ready.";
  }

  return "Request completed.";
}

function findSelectedOption(options, value) {
  return options.find((option) => String(option.value) === String(value)) || null;
}

export default function PropertyLookup() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [districts, setDistricts] = useState([]);
  const [talukas, setTalukas] = useState([]);
  const [villages, setVillages] = useState([]);
  const [phase, setPhase] = useState("form");
  const [sessionId, setSessionId] = useState("");
  const [captchaImage, setCaptchaImage] = useState("");
  const [captchaAnswer, setCaptchaAnswer] = useState("");
  const [result, setResult] = useState({
    rawExtract: null,
    images: [],
    pdfBase64: "",
    pdfPath: "",
  });
  const [loading, setLoading] = useState(INITIAL_LOADING);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const captchaInputRef = useRef(null);
  const captchaSectionRef = useRef(null);

  const clearFeedback = () => {
    setError("");
    setMessage("");
  };

  const setLoadingState = (key, value) => {
    setLoading((current) => ({
      ...current,
      [key]: value,
    }));
  };

  const resetResult = () => {
    setResult({
      rawExtract: null,
      images: [],
      pdfBase64: "",
      pdfPath: "",
    });
  };

  const buildLookupParams = () => {
    const selectedDistrict = findSelectedOption(districts, form.district);
    const selectedTaluka = findSelectedOption(talukas, form.taluka);
    const selectedVillage = findSelectedOption(villages, form.village);

    return {
      district: form.district,
      district_id: form.district,
      district_name: selectedDistrict?.text || "",
      taluka: form.taluka,
      taluka_id: form.taluka,
      taluka_name: selectedTaluka?.text || "",
      village: form.village,
      village_code: form.village,
      village_name: selectedVillage?.text || "",
      survey_number: form.survey_number.trim(),
      property_no: form.survey_number.trim(),
    };
  };

  useEffect(() => {
    const loadDistricts = async () => {
      setLoadingState("districts", true);
      clearFeedback();

      try {
        const options = await api.getDistricts();
        setDistricts(options);
      } catch (loadError) {
        setError(`Unable to load districts. ${loadError.message}`);
      } finally {
        setLoadingState("districts", false);
      }
    };

    loadDistricts();
  }, []);

  useEffect(() => {
    if (phase === "captcha" && captchaInputRef.current) {
      captchaInputRef.current.focus();
    }

    if (phase === "captcha" && captchaSectionRef.current) {
      captchaSectionRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [phase, captchaImage]);

  const handleDistrictChange = async (event) => {
    const district = event.target.value;

    setForm((current) => ({
      ...current,
      district,
      taluka: "",
      village: "",
    }));
    setTalukas([]);
    setVillages([]);
    setPhase("form");
    setSessionId("");
    setCaptchaImage("");
    setCaptchaAnswer("");
    resetResult();
    clearFeedback();

    if (!district) {
      return;
    }

    setLoadingState("talukas", true);

    try {
      const options = await api.getTalukas(district);
      setTalukas(options);
    } catch (loadError) {
      setError(`Unable to load talukas. ${loadError.message}`);
    } finally {
      setLoadingState("talukas", false);
    }
  };

  const handleTalukaChange = async (event) => {
    const taluka = event.target.value;

    setForm((current) => ({
      ...current,
      taluka,
      village: "",
    }));
    setVillages([]);
    setPhase("form");
    setSessionId("");
    setCaptchaImage("");
    setCaptchaAnswer("");
    resetResult();
    clearFeedback();

    if (!taluka || !form.district) {
      return;
    }

    setLoadingState("villages", true);

    try {
      const options = await api.getVillages(form.district, taluka);
      setVillages(options);
    } catch (loadError) {
      setError(`Unable to load villages. ${loadError.message}`);
    } finally {
      setLoadingState("villages", false);
    }
  };

  const handleVillageChange = (event) => {
    const village = event.target.value;
    setForm((current) => ({
      ...current,
      village,
    }));
    setPhase("form");
    setSessionId("");
    setCaptchaImage("");
    setCaptchaAnswer("");
    resetResult();
    clearFeedback();
  };

  const handleSurveyChange = (event) => {
    const surveyNumber = event.target.value;
    setForm((current) => ({
      ...current,
      survey_number: surveyNumber,
    }));
    setPhase("form");
    setSessionId("");
    setCaptchaImage("");
    setCaptchaAnswer("");
    resetResult();
    clearFeedback();
  };

  const startCaptchaSession = async (customMessage = "CAPTCHA loaded. Enter the code to continue.") => {
    setLoadingState("session", true);
    clearFeedback();
    resetResult();

    try {
      const data = await api.startSession(buildLookupParams());

      if (!data.session_id || !data.captcha_image_b64) {
        throw new Error("Backend did not return a session ID and CAPTCHA image.");
      }

      setSessionId(data.session_id);
      setCaptchaImage(data.captcha_image_b64);
      setCaptchaAnswer("");
      setPhase("captcha");
      setMessage(customMessage);
    } catch (sessionError) {
      setError(`Unable to start 7/12 session. ${sessionError.message}`);
    } finally {
      setLoadingState("session", false);
    }
  };

  const handleSearch = async (event) => {
    event.preventDefault();

    if (
      !form.district ||
      !form.taluka ||
      !form.village ||
      !form.survey_number.trim()
    ) {
      setError("Select district, taluka, village, and survey number before searching.");
      setMessage("");
      return;
    }

    await startCaptchaSession();
  };

  const handleSubmitCaptcha = async (event) => {
    event.preventDefault();
    clearFeedback();

    if (!captchaAnswer.trim()) {
      setError("Enter the CAPTCHA code shown in the image.");
      return;
    }

    if (!sessionId) {
      setError("Session expired. Start the search again.");
      setPhase("form");
      return;
    }

    setLoadingState("captcha", true);

    try {
      const data = await api.submitCaptcha(sessionId, captchaAnswer.trim());

      if (data.captcha_wrong || data.status === "captcha_wrong") {
        if (data.captcha_image_b64) {
          setCaptchaImage(data.captcha_image_b64);
          if (data.session_id) {
            setSessionId(data.session_id);
          }
          setCaptchaAnswer("");
          setError("CAPTCHA was incorrect. Please try the new image.");
          return;
        }

        await startCaptchaSession("CAPTCHA was incorrect. A new CAPTCHA has been loaded.");
        return;
      }

      const nextResult = {
        rawExtract: data.raw_extract,
        images: data.images || [],
        pdfBase64: data.pdf || "",
        pdfPath: data.pdf_path || "",
      };

      setResult(nextResult);
      setPhase("result");
      setMessage(getResultMessage(nextResult));
    } catch (submitError) {
      setError(`Unable to submit CAPTCHA. ${submitError.message}`);
    } finally {
      setLoadingState("captcha", false);
    }
  };

  const handleRefreshCaptcha = async () => {
    await startCaptchaSession("A fresh CAPTCHA has been loaded.");
  };

  const handleReset = () => {
    setForm(INITIAL_FORM);
    setTalukas([]);
    setVillages([]);
    setPhase("form");
    setSessionId("");
    setCaptchaImage("");
    setCaptchaAnswer("");
    resetResult();
    clearFeedback();
  };

  const handleDownloadPDF = () => {
    if (result.pdfBase64) {
      api.downloadPDF(
        result.pdfBase64,
        `7_12_${form.survey_number}_${Date.now()}.pdf`
      );
      return;
    }

    if (result.pdfPath) {
      window.open(result.pdfPath, "_blank", "noopener,noreferrer");
    }
  };

  const isBusy =
    loading.districts ||
    loading.talukas ||
    loading.villages ||
    loading.session ||
    loading.captcha;

  return (
    <div className="property-lookup">
      <div className="property-container">
        <h1 className="property-title">7/12 (Bhulekh) Extract</h1>

        {error ? <div className="alert alert-error">{error}</div> : null}
        {message ? <div className="alert alert-success">{message}</div> : null}

        {phase === "form" ? (
          <form onSubmit={handleSearch} className="property-form">
            <div className="form-group">
              <label htmlFor="district">District *</label>
              <select
                id="district"
                value={form.district}
                onChange={handleDistrictChange}
                disabled={loading.districts || loading.session}
                required
              >
                <option value="">
                  {loading.districts ? "Loading districts..." : "Select District"}
                </option>
                {districts.map((district) => (
                  <option key={district.value} value={district.value}>
                    {district.text}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="taluka">Taluka *</label>
              <select
                id="taluka"
                value={form.taluka}
                onChange={handleTalukaChange}
                disabled={!form.district || loading.talukas || loading.session}
                required
              >
                <option value="">
                  {!form.district
                    ? "Select District First"
                    : loading.talukas
                      ? "Loading talukas..."
                      : "Select Taluka"}
                </option>
                {talukas.map((taluka) => (
                  <option key={taluka.value} value={taluka.value}>
                    {taluka.text}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="village">Village *</label>
              <select
                id="village"
                value={form.village}
                onChange={handleVillageChange}
                disabled={!form.taluka || loading.villages || loading.session}
                required
              >
                <option value="">
                  {!form.taluka
                    ? "Select Taluka First"
                    : loading.villages
                      ? "Loading villages..."
                      : "Select Village"}
                </option>
                {villages.map((village) => (
                  <option key={village.value} value={village.value}>
                    {village.text}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="survey_number">Survey Number *</label>
              <input
                id="survey_number"
                type="text"
                value={form.survey_number}
                onChange={handleSurveyChange}
                placeholder="e.g. 254"
                disabled={loading.session}
                required
              />
            </div>

            <button type="submit" disabled={isBusy} className="btn btn-primary">
              {loading.session ? "Starting Session..." : "Load CAPTCHA"}
            </button>
          </form>
        ) : null}

        {phase === "captcha" ? (
          <div ref={captchaSectionRef} className="captcha-section animated-in">
            <h2>Enter CAPTCHA</h2>

            <div className="captcha-image-container">
              {captchaImage ? (
                <img
                  src={`data:image/png;base64,${captchaImage}`}
                  alt="7/12 CAPTCHA"
                  className="captcha-image"
                />
              ) : (
                <div className="loading-placeholder">Loading CAPTCHA...</div>
              )}
            </div>

            <form onSubmit={handleSubmitCaptcha} className="captcha-form">
              <div className="form-group">
                <label htmlFor="captcha">CAPTCHA Code *</label>
                <input
                  id="captcha"
                  ref={captchaInputRef}
                  type="text"
                  value={captchaAnswer}
                  onChange={(event) => setCaptchaAnswer(event.target.value)}
                  placeholder="Enter the text shown in the image"
                  disabled={loading.captcha || loading.session}
                  autoComplete="off"
                  className="captcha-input"
                  required
                />
              </div>

              <div className="button-group">
                <button
                  type="submit"
                  disabled={loading.captcha || loading.session}
                  className="btn btn-primary"
                >
                  {loading.captcha ? "Submitting..." : "Submit CAPTCHA"}
                </button>

                <button
                  type="button"
                  onClick={handleRefreshCaptcha}
                  disabled={loading.captcha || loading.session}
                  className="btn btn-secondary"
                >
                  {loading.session ? "Refreshing..." : "Retry CAPTCHA"}
                </button>

                <button
                  type="button"
                  onClick={handleReset}
                  disabled={loading.captcha || loading.session}
                  className="btn btn-outline"
                >
                  Back to Form
                </button>
              </div>
            </form>
          </div>
        ) : null}

        {phase === "result" ? (
          <div className="results-section animated-in">
            <h2>Extraction Complete</h2>

            {result.pdfBase64 || result.pdfPath ? (
              <div className="result-card">
                <h3>PDF Extract</h3>
                <p>
                  {result.pdfBase64
                    ? "Download the generated 7/12 PDF file."
                    : "Open the generated PDF from the backend path."}
                </p>
                <button onClick={handleDownloadPDF} className="btn btn-primary">
                  {result.pdfBase64 ? "Download PDF" : "Open PDF"}
                </button>
              </div>
            ) : null}

            {result.images.length > 0 ? (
              <div className="result-card">
                <h3>Extracted Images</h3>
                <p>{result.images.length} image(s) returned by the backend.</p>
                <div className="images-grid">
                  {result.images.map((image, index) => (
                    <div key={`${index + 1}`} className="image-item">
                      <img
                        src={`data:image/png;base64,${image}`}
                        alt={`Extract ${index + 1}`}
                      />
                      <button
                        onClick={() =>
                          api.downloadImage(
                            image,
                            `7_12_image_${index + 1}_${Date.now()}.png`
                          )
                        }
                        className="btn btn-small"
                      >
                        Download Image
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            {result.rawExtract ? (
              <div className="result-card">
                <h3>Raw Extract Data</h3>
                <pre className="extract-json">
                  {JSON.stringify(result.rawExtract, null, 2)}
                </pre>
              </div>
            ) : null}

            {!hasResultData(result) ? (
              <div className="result-card">
                <h3>No extract content returned</h3>
                <p>The request succeeded, but no extract payload was included in the response.</p>
              </div>
            ) : null}

            <div className="button-group">
              <button type="button" onClick={handleReset} className="btn btn-primary">
                Start New Search
              </button>
              <button
                type="button"
                onClick={handleRefreshCaptcha}
                className="btn btn-secondary"
              >
                Fetch Another CAPTCHA
              </button>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
