import React from "react";
import { translations } from "../utils/translations.js";

function ConfidenceBadge({ confidence, t }) {
  const level = (confidence || "").toLowerCase();
  const cls =
    level === "high"
      ? "badge badge-high"
      : level === "medium"
      ? "badge badge-medium"
      : "badge badge-low";
  return (
    <span className={cls}>
      {confidence || "unknown"} {t.confidence}
    </span>
  );
}

export default function ResultView({ result, onReset, lang = "en" }) {
  const t = translations[lang] || translations.en;
  const {
    disease_name,
    confidence,
    symptoms_observed,
    fertilizers = [],
    organic_traditional_remedy,
    prevention_tip,
  } = result;

  return (
    <div className="results">
      <div className="card disease-card">
        <h2>{disease_name || t.diagnosisUnavailable}</h2>
        <ConfidenceBadge confidence={confidence} t={t} />
      </div>

      {symptoms_observed && (
        <div className="card">
          <h3>{t.symptomsObserved}</h3>
          <p>{symptoms_observed}</p>
        </div>
      )}

      {fertilizers.length > 0 && (
        <div className="card">
          <h3>{t.fertilizerRecommendations}</h3>
          {fertilizers.map((f, idx) => (
            <div className="sub-card" key={idx}>
              <h4>{f.name}</h4>
              <p className="cost">
                {t.approxCost} {f.approx_cost}
              </p>
              <p className="steps">{f.application_steps}</p>
            </div>
          ))}
        </div>
      )}

      {organic_traditional_remedy && (
        <div className="card organic-card">
          <h3>{t.traditionalRemedy}</h3>
          <h4>{organic_traditional_remedy.method_name}</h4>
          {organic_traditional_remedy.ingredients && (
            <p className="ingredients">
              <strong>{t.ingredients}</strong>{" "}
              {organic_traditional_remedy.ingredients}
            </p>
          )}
          {organic_traditional_remedy.steps && (
            <p className="steps">{organic_traditional_remedy.steps}</p>
          )}
        </div>
      )}

      {prevention_tip && (
        <div className="card tip-card">
          <h3>{t.preventionTip}</h3>
          <p>{prevention_tip}</p>
        </div>
      )}

      <button className="btn primary-btn" onClick={onReset}>
        {t.scanAnother}
      </button>
    </div>
  );
}