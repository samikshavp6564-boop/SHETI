import React, { useRef, useState } from "react";
import Spinner from "./components/Spinner.jsx";
import ResultView from "./components/ResultView.jsx";
import { compressImage } from "./utils/compressImage.js";
import { LANGUAGES, translations } from "./utils/translations.js";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const STAGE = {
  HOME: "home",
  PREVIEW: "preview",
  LOADING: "loading",
  RESULT: "result",
  ERROR: "error",
};

export default function App() {
  const [stage, setStage] = useState(STAGE.HOME);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [compressedBlob, setCompressedBlob] = useState(null);
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [lang, setLang] = useState("en");
  const cameraInputRef = useRef(null);
  const galleryInputRef = useRef(null);

  const t = translations[lang] || translations.en;

  const handleFileChange = async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;

    try {
      const blob = await compressImage(file);
      if (!blob) throw new Error("Compression failed");
      setCompressedBlob(blob);
      setPreviewUrl(URL.createObjectURL(blob));
      setStage(STAGE.PREVIEW);
    } catch (err) {
      setErrorMsg(t.errorCompression);
      setStage(STAGE.ERROR);
    } finally {
      e.target.value = "";
    }
  };

  const handleAnalyze = async () => {
    if (!compressedBlob) return;
    setStage(STAGE.LOADING);
    setErrorMsg("");

    try {
      const formData = new FormData();
      formData.append("file", compressedBlob, "plant.jpg");

      const res = await fetch(`${API_URL}/analyze?lang=${lang}`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        let message = t.errorAnalyze;
        try {
          const errBody = await res.json();
          message = errBody.error || errBody.message || message;
        } catch (_) {
          // ignore parse error
        }
        throw new Error(message);
      }

      const data = await res.json();
      setResult(data.data);
      setStage(STAGE.RESULT);
    } catch (err) {
      setErrorMsg(err.message || t.errorFailed);
      setStage(STAGE.ERROR);
    }
  };

  const handleReset = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setCompressedBlob(null);
    setResult(null);
    setErrorMsg("");
    setStage(STAGE.HOME);
  };

  const handleRetry = () => {
    if (compressedBlob) {
      handleAnalyze();
    } else {
      handleReset();
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>{t.appTitle}</h1>
        <div className="language-selector">
          <label htmlFor="lang-select">{t.languageLabel}:</label>
          <select
            id="lang-select"
            value={lang}
            onChange={(e) => setLang(e.target.value)}
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.native}
              </option>
            ))}
          </select>
        </div>
      </header>

      <main className="main">
        {stage === STAGE.HOME && (
          <div className="home">
            <p className="subtitle">{t.subtitle}</p>
            <button
              className="btn primary-btn capture-btn"
              onClick={() => cameraInputRef.current.click()}
            >
              {t.capturePhoto}
            </button>
            <input
              ref={cameraInputRef}
              type="file"
              accept="image/*"
              capture="environment"
              style={{ display: "none" }}
              onChange={handleFileChange}
            />
            <button
              className="btn secondary-btn upload-btn"
              onClick={() => galleryInputRef.current.click()}
            >
              {t.uploadPhoto}
            </button>
            <input
              ref={galleryInputRef}
              type="file"
              accept="image/*"
              style={{ display: "none" }}
              onChange={handleFileChange}
            />
          </div>
        )}

        {stage === STAGE.PREVIEW && (
          <div className="preview">
            <img src={previewUrl} alt="Selected plant" className="preview-img" />
            <button className="btn primary-btn" onClick={handleAnalyze}>
              {t.analyzePhoto}
            </button>
            <button className="btn secondary-btn" onClick={handleReset}>
              {t.retakePhoto}
            </button>
          </div>
        )}

        {stage === STAGE.LOADING && (
          <div className="loading">
            <Spinner />
            <p>{t.analyzing}</p>
          </div>
        )}

        {stage === STAGE.RESULT && result && (
          <ResultView result={result} onReset={handleReset} lang={lang} />
        )}

        {stage === STAGE.ERROR && (
          <div className="error">
            <p className="error-msg">⚠️ {errorMsg}</p>
            <button className="btn primary-btn" onClick={handleRetry}>
              {t.retry}
            </button>
            <button className="btn secondary-btn" onClick={handleReset}>
              {t.startOver}
            </button>
          </div>
        )}
      </main>
    </div>
  );
}