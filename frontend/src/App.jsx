import { useEffect, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

// ============================================================
// FORMAT TOKEN
// ============================================================

const formatToken = (token) => {
  if (!token) return "";

  return token
    .replace(/^##/, "")
    .replace(/^Ġ/, " ")
    .replace(/^\[CLS\]$/, "")
    .replace(/^\[SEP\]$/, "")
    .replace(/^\[PAD\]$/, "")
    .trim();
};

function App() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [robustness, setRobustness] = useState(null);

  const [loading, setLoading] = useState(false);
  const [robustnessLoading, setRobustnessLoading] = useState(false);
  const [explanationLoading, setExplanationLoading] = useState(false);

  const [monitoringEvents, setMonitoringEvents] = useState([]);
  const [showRobustness, setShowRobustness] = useState(false);

  const [monitorSummary, setMonitorSummary] = useState({
    total_events: 0,
    blocked_requests: 0,
    allowed_requests: 0,
    denied_requests: 0,
  });

  const [monitoringError, setMonitoringError] = useState("");

  // Demo login
  const [demoUsername, setDemoUsername] = useState("demo");
  const [demoPassword, setDemoPassword] = useState("Demo@123");
  const [loginResult, setLoginResult] = useState(null);
  const [loginLoading, setLoginLoading] = useState(false);

  // Demo product search
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResult, setSearchResult] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);


  // ============================================================
  // LIVE REQUEST MONITORING
  // Refresh every 3 seconds
  // ============================================================

  useEffect(() => {
    let active = true;

    const refreshMonitoring = async () => {
      try {
        const [eventsResponse, summaryResponse] =
          await Promise.all([
            fetch(`${API_URL}/monitor/events?limit=10`),
            fetch(`${API_URL}/monitor/summary`),
          ]);

        if (!eventsResponse.ok || !summaryResponse.ok) {
          throw new Error("Monitoring API request failed");
        }

        const [eventsData, summaryData] = await Promise.all([
          eventsResponse.json(),
          summaryResponse.json(),
        ]);

        if (active) {
          setMonitoringEvents(eventsData.events ?? []);
          setMonitorSummary(summaryData);
          setMonitoringError("");
        }
      } catch (error) {
        console.error("Monitoring refresh failed:", error);

        if (active) {
          setMonitoringError(
            "Unable to load live monitoring data. Check that FastAPI is running."
          );
        }
      }
    };

    refreshMonitoring();

    const intervalId = window.setInterval(
      refreshMonitoring,
      3000
    );

    return () => {
      active = false;
      window.clearInterval(intervalId);
    };
  }, []);

  
  // ============================================================
  // DETECT SQL INJECTION + INTEGRATED GRADIENTS
  // ============================================================

  const detectSQLInjection = async (queryToAnalyze = query) => {
    if (!queryToAnalyze.trim()) {
      alert("Please enter a SQL query.");
      return;
    }

    setLoading(true);
    setResult(null);
    setExplanation(null);
    setExplanationLoading(false);
    setRobustness(null);
    setRobustnessLoading(false);

    try {
      // 1. Predict SQL injection
      const response = await fetch(`${API_URL}/predict`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: queryToAnalyze,
        }),
      });

      if (!response.ok) {
        throw new Error(`Prediction API failed: ${response.status}`);
      }

      const predictionData = await response.json();

      // Keep the exact analyzed query in the result
      setResult({
        ...predictionData,
        query: queryToAnalyze,
      });

    } catch (error) {
      console.error("SQL injection detection error:", error);

      setResult({
        error:
          "Unable to connect to the backend. Make sure FastAPI is running on port 8000.",
      });

      return;
    } finally {
      setLoading(false);
    }

    // 2. Calculate Integrated Gradients independently.
    // Run this for BOTH normal and blocked SQL injection queries.
    setExplanation(null);
    setExplanationLoading(true);

    try {
      const explanationUrl =
        `${API_URL}/explainability?query=${encodeURIComponent(
          queryToAnalyze
        )}`;

      console.log("IG request query:", queryToAnalyze);
      console.log("IG request URL:", explanationUrl);

      const explanationResponse = await fetch(explanationUrl);

      console.log("IG HTTP status:", explanationResponse.status);

      const explanationData = await explanationResponse.json();

      console.log("IG response data:", explanationData);

      if (!explanationResponse.ok) {
        throw new Error(
          explanationData.detail ||
          explanationData.error ||
          `Explainability API failed: ${explanationResponse.status}`
        );
      }

      if (!Array.isArray(explanationData.top_tokens)) {
        throw new Error(
          "The API response does not contain a top_tokens array."
        );
      }

      setExplanation(explanationData);

    } catch (error) {
      console.error("IG ERROR:", error);

      setExplanation({
        error:
          error.message ||
          "Could not calculate Integrated Gradients.",
      });

    } finally {
      setExplanationLoading(false);
    }
  };



  // ============================================================
  // DEMO LOGIN
  // ============================================================

  const handleDemoLogin = async (e) => {
    e.preventDefault();
    setLoginLoading(true);
    setLoginResult(null);

    try {
      const response = await fetch(`${API_URL}/demo/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          username: demoUsername,
          password: demoPassword,
        }),
      });

      const data = await response.json();
      console.log("Demo search response:", data);
console.log("Search status:", data.status);
console.log("Search prediction:", data.prediction);
console.log("Detection method:", data.detection_method);

      if (!response.ok) {
        throw new Error(data.detail || "Login request failed");
      }

      setLoginResult(data);
      setResult(null);
      setExplanation(null);
      setRobustness(null);

    } catch (error) {
      console.error("Demo login error:", error);
      setLoginResult({
        status: "error",
        message: "Could not connect to the backend.",
      });
    } finally {
      setLoginLoading(false);
    }
  };


  
  // ============================================================
// DEMO PRODUCT SEARCH
// ============================================================

const handleDemoSearch = async (e) => {
  e.preventDefault();

  if (!searchTerm.trim()) {
    setSearchResult({
      status: "invalid",
      message: "Enter a product name to search.",
    });
    return;
  }

  setSearchLoading(true);
  setSearchResult(null);

  // Clear results from the previous query.
  setResult(null);
  setExplanation(null);
  setExplanationLoading(false);
  setRobustness(null);
  setRobustnessLoading(false);

  try {
    const response = await fetch(`${API_URL}/demo/search`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        term: searchTerm.trim(),
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Search request failed");
    }

    setSearchResult(data);

    // Show the robustness section after a demo search.
    setShowRobustness(true);

    if (!data.analysis_query) {
      console.warn("No analysis_query returned by the backend.");
      return;
    }

    const analyzedQuery = data.analysis_query;
    setQuery(analyzedQuery);

    // Normalize the response to avoid case-sensitive status checks.
    const status = String(data.status || "").toLowerCase();
    const action = String(data.action || "").toLowerCase();
    const prediction = String(data.prediction || "").toLowerCase();

    const isBlocked =
      status.includes("block") ||
      action.includes("block") ||
      prediction.includes("sql injection");

    if (isBlocked) {
      // IMPORTANT:
      // Do not call detectSQLInjection() here. Its separate /predict
      // response could overwrite the blocked result with "Normal".

      setResult({
        query: analyzedQuery,
        prediction: "SQL Injection",
        label: 1,
        confidence: null,
        detection_method:
          data.detection_method || "Search input safeguard",
        model_prediction: data.model_prediction || "Not available",
        model_confidence:
          data.model_confidence ?? null,
        rule_triggered: true,
      });

      // Calculate Integrated Gradients for the blocked query too.
      setExplanation(null);
      setExplanationLoading(true);

      try {
        const explanationResponse = await fetch(
          `${API_URL}/explainability?query=${encodeURIComponent(
            analyzedQuery
          )}`
        );

        if (!explanationResponse.ok) {
          throw new Error(
            `Explainability API returned ${explanationResponse.status}`
          );
        }

        const explanationData = await explanationResponse.json();

        if (explanationData.error) {
          setExplanation({ error: explanationData.error });
        } else {
          setExplanation(explanationData);
        }
      } catch (explanationError) {
        console.error(
          "Integrated Gradients failed:",
          explanationError
        );

        setExplanation({
          error:
            "The request was blocked, but Integrated Gradients could not be calculated.",
        });
      } finally {
        setExplanationLoading(false);
      }
    } else {
      // Only run the regular prediction flow for an allowed search.
      await detectSQLInjection(analyzedQuery);
    }
  } catch (error) {
    console.error("Demo search error:", error);

    setSearchResult({
      status: "error",
      message: error.message || "Could not connect to the backend.",
    });

    setResult({
      error: "Could not complete the product search. Check that FastAPI is running.",
    });

    setExplanation(null);
  } finally {
    setSearchLoading(false);
  }
};

  // ============================================================
  // LOAD ROBUSTNESS RESULTS
  // ============================================================

  
const loadRobustness = async () => {
  setRobustnessLoading(true);
  setRobustness(null);

  try {
    const response = await fetch(
      "http://127.0.0.1:8000/robustness"
    );

    if (!response.ok) {
      throw new Error(
        `Robustness API failed: ${response.status}`
      );
    }

    const data = await response.json();

    console.log("Robustness API response:", data);

    // Support the expected response structure.
    if (
      data.overall_accuracy === undefined ||
      data.variation_accuracy === undefined
    ) {
      throw new Error(
        "The API response does not contain overall_accuracy and variation_accuracy. Check the backend response."
      );
    }

    setRobustness(data);
  } catch (error) {
    console.error("Robustness error:", error);

    setRobustness({
      error: error.message || "Failed to load robustness results."
    });
  } finally {
    setRobustnessLoading(false);
  }
};


  // ============================================================
  // CLEAR
  // ============================================================

  const clearAll = () => {
    setQuery("");
    setResult(null);
    setExplanation(null);
    setRobustness(null);
    setExplanationLoading(false);
    setRobustnessLoading(false);
    setShowRobustness(false);
  };

  // ============================================================
  // PAGE
  // ============================================================

  return (
    <div className="app">

      {/* ======================================================
          HEADER
      ====================================================== */}

      <header className="header">

        <div>
          <h1>
            SQL Injection Detection
          </h1>

          <p>
            Transformer-Based Explainable AI Security Framework
          </p>
        </div>

        <div className="status">
          <span className="status-dot"></span>
          Model Active
        </div>

      </header>


      {/* ======================================================
          MAIN
      ====================================================== */}

      <main className="container">

        {/* ====================================================
            QUERY ANALYZER
        ==================================================== */}

        <section className="card">

          <div className="section-title">

            <div>

              <h2>
                🔍 SQL Query Analyzer
              </h2>

              <p>
                Enter a SQL query to detect potential SQL
                injection.
              </p>

            </div>

          </div>


          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Example: SELECT * FROM users WHERE id = 10"
          />


          <div className="button-row">

            <button
              className="detect-btn"
              onClick={detectSQLInjection}
              disabled={loading}
            >
              {loading
                ? "Analyzing..."
                : "🛡️ Detect SQL Injection"}
            </button>


            <button
              className="clear-btn"
              onClick={clearAll}
            >
              Clear
            </button>

          </div>

        </section>


        {/* ====================================================
    DEMO APPLICATION
==================================================== */}

        <section className="demo-application card">

          <h2>🖥️ Demo Application Traffic</h2>

          <p>
            Submit login and product-search requests to test
            automatic SQL injection detection.
          </p>

          <div className="demo-forms-grid">

            {/* DEMO LOGIN */}

            <form className="demo-form" onSubmit={handleDemoLogin}>

              <h3>🔐 Demo Login</h3>

              <label htmlFor="demo-username">Username</label>

              <input
                id="demo-username"
                className="demo-input"
                value={demoUsername}
                onChange={(e) => setDemoUsername(e.target.value)}
                maxLength={120}
                required
              />

              <label htmlFor="demo-password">Password</label>

              <input
                id="demo-password"
                className="demo-input"
                type="password"
                value={demoPassword}
                onChange={(e) => setDemoPassword(e.target.value)}
                maxLength={200}
                required
              />

              <button
                className="detect-btn"
                type="submit"
                disabled={loginLoading}
              >
                {loginLoading ? "Checking..." : "Submit Login"}
              </button>

              {loginResult && (
                <div className="demo-response">
                  <strong>
                    {loginResult.status === "blocked"
                      ? "🚨 Request Blocked"
                      : loginResult.status === "authenticated"
                        ? "✅ Login Successful"
                        : loginResult.status === "denied"
                          ? "Login Denied"
                          : "Request Result"}
                  </strong>

                  <p>{loginResult.message}</p>

                  {loginResult.prediction && (
                    <p>Detection: {loginResult.prediction}</p>
                  )}
                </div>
              )}

            </form>


            {/* PRODUCT SEARCH */}

            <form className="demo-form" onSubmit={handleDemoSearch}>

              <h3>🔎 Product Search</h3>

              <label htmlFor="search-term">Product name</label>

              <input
                id="search-term"
                className="demo-input"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Try keyboard"
                maxLength={200}
                required
              />

              <button
                className="detect-btn"
                type="submit"
                disabled={searchLoading}
              >
                {searchLoading ? "Searching..." : "Search Products"}
              </button>

              {searchResult && (
                <div className="demo-response">

                  <strong>
                    {searchResult.status === "blocked"
                      ? "🚨 Request Blocked"
                      : searchResult.status === "allowed"
                        ? "✅ Search Allowed"
                        : "Search Result"}
                  </strong>

                  <p>{searchResult.message}</p>

                  {searchResult.prediction && (
                    <p>Detection: {searchResult.prediction}</p>
                  )}

                  {searchResult.results?.length > 0 && (
                    <ul>
                      {searchResult.results.map((product) => (
                        <li key={product.id}>
                          {product.name} — {product.category}
                        </li>
                      ))}
                    </ul>
                  )}

                </div>
              )}

            </form>

          </div>

        </section>



        {/* ====================================================
    DETECTION RESULT
==================================================== */}

        {result && !result.error && (
          <section className="result-card">
            <h2>Detection Result</h2>

            <div className="result-content">
              <div
                className={`result-badge ${Number(result.label) === 1 ? "danger" : "safe"
                  }`}
              >
                {Number(result.label) === 1
                  ? "🚨 SQL INJECTION DETECTED"
                  : "✅ NORMAL SQL QUERY"}
              </div>

              <div className="confidence">
                <span>
                  {result.detection_method || result.rule_triggered
                    ? "Detection Method"
                    : "Model Confidence"}
                </span>

                <strong>
                  {result.detection_method || result.rule_triggered
                    ? result.detection_method || "Rule Safeguard"
                    : result.confidence != null
                      ? `${(
                        Number(result.confidence) * 100
                      ).toFixed(2)}%`
                      : "N/A"}
                </strong>

                {(result.rule_triggered ||
                  result.detection_method === "Search input safeguard" ||
                  result.detection_method === "Rule-based safeguard") && (
                    <div className="model-original-prediction">
                      Original DistilBERT prediction:{" "}
                      {result.model_prediction ?? "Unavailable"}

                      {result.model_confidence != null &&
                        ` (${(
                          Number(result.model_confidence) * 100
                        ).toFixed(2)}%)`}
                    </div>
                  )}
              </div>
            </div>

            <div className="prediction-box">
              <span>Prediction:</span>
              <strong>{result.prediction}</strong>
            </div>

            <div className="query-display">
              <h3>Analyzed Query</h3>
              <code>{result.query}</code>
            </div>
          </section>
        )}

        {/* ====================================================
            ERROR
        ==================================================== */}

        {result?.error && (

          <section className="error-card">

            ❌ {result.error}

          </section>

        )}


        

{/* INTEGRATED GRADIENTS LOADING */}
{explanationLoading && (
  <section className="explainability-card">
    <h2>🧠 Integrated Gradients</h2>
    <p>Calculating token-level explanation...</p>
    <div className="explanation-loading">
      Analyzing important tokens...
    </div>
  </section>
)}

{/* INTEGRATED GRADIENTS RESULTS */}
{explanation && !explanation.error && (
  <section className="explainability-card">
    <h2>🧠 Integrated Gradients</h2>
    <p>
      Important tokens identified by the Transformer model.
    </p>

    {explanation.top_tokens?.length > 0 ? (
      <div className="token-list">
        {explanation.top_tokens.slice(0, 10).map((item, index) => {
          const score = Number(item.importance);
          const width = Math.min(Math.abs(score) * 100, 100);

          return (
            <div className="token-item" key={index}>
              <div className="token-info">
                <span className="token-name">
                  {formatToken(item.token)}
                </span>
                <strong>{score.toFixed(4)}</strong>
              </div>

              <div className="token-bar-container">
                <div
                  className={`token-bar ${
                    score >= 0 ? "positive" : "negative"
                  }`}
                  style={{ width: `${width}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    ) : (
      <p>No token importance scores were returned.</p>
    )}
  </section>
)}

{/* INTEGRATED GRADIENTS ERROR */}
{explanation?.error && !explanationLoading && (
  <section className="explainability-card">
    <h2>🧠 Integrated Gradients</h2>
    <p>Unable to generate token-level explanations.</p>
    <p>{explanation.error}</p>
  </section>
)}



        {/* ====================================================
            ATTENTION ANALYSIS
        ==================================================== */}

        {result && !result.error && (

          <section className="attention-card">

            <h2>
              🔥 Attention Analysis
            </h2>

            <p>
              Transformer attention visualization for the
              analyzed SQL query.
            </p>


            <div className="attention-container">

              <img
                key={query}
                src={`${API_URL}/attention?query=${encodeURIComponent(query)}`}
                alt="SQL Injection Attention Heatmap"
                className="attention-image"
              />

            </div>

          </section>

        )}


        
{/* ====================================================
    ROBUSTNESS
==================================================== */}

{showRobustness && (
  <section className="robustness-card">
    <h2>🧪 Robustness Testing</h2>

    <p>
      Tests model behavior against different query variations.
    </p>

    <button
      className="robustness-btn"
      onClick={loadRobustness}
      disabled={robustnessLoading}
    >
      {robustnessLoading
        ? "Loading..."
        : "View Robustness Results"}
    </button>

    {robustness?.error && (
      <div className="error-card">
        ❌ {robustness.error}
      </div>
    )}

    {robustness && !robustness.error && !robustnessLoading && (
      <div className="robustness-results">
        <div className="robustness-main">
          <span>Overall Robustness Accuracy</span>
          <strong> : {robustness.overall_accuracy}%</strong>
        </div>

        <div className="variation-grid">
          {Object.entries(
            robustness.variation_accuracy || {}
          ).map(([variation, accuracy]) => (
            <div className="variation-item" key={variation}>
              <span>{variation} : </span>
              <strong>{accuracy}%</strong>
            </div>
          ))}
        </div>
      </div>
    )}
  </section>
)}
        {/* ====================================================
    LIVE REQUEST MONITORING
==================================================== */}

        <section className="monitoring-card">

          <div className="monitoring-header">
            <h2>📡 Live Request Monitoring</h2>

            <span className="live-indicator">
              ● Auto-refreshing every 3 seconds
            </span>
          </div>

          <p>
            Requests processed by the demo login and search endpoints.
          </p>

          <div className="monitoring-summary-grid">

            <div className="monitor-stat">
              <span>Total Events</span>
              <strong>{monitorSummary.total_events}</strong>
            </div>

            <div className="monitor-stat">
              <span>Blocked Requests</span>
              <strong>{monitorSummary.blocked_requests}</strong>
            </div>

            <div className="monitor-stat">
              <span>Allowed Requests</span>
              <strong>{monitorSummary.allowed_requests}</strong>
            </div>

            <div className="monitor-stat">
              <span>Denied Logins</span>
              <strong>{monitorSummary.denied_requests}</strong>
            </div>

          </div>

          {monitoringError && (
            <p className="monitoring-error">
              {monitoringError}
            </p>
          )}

          {!monitoringError && monitoringEvents.length === 0 && (
            <p>No requests recorded yet. Test the demo login or search endpoint.</p>
          )}

          {monitoringEvents.length > 0 && (
            <div className="monitor-table-wrapper">

              <table className="monitor-table">

                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Endpoint</th>
                    <th>Input Summary</th>
                    <th>Prediction</th>
                    <th>Confidence</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {monitoringEvents.map((event) => (
                    <tr key={event.id}>

                      <td>
                        {new Date(event.timestamp).toLocaleTimeString()}
                      </td>

                      <td>{event.endpoint}</td>

                      <td className="monitor-input">
                        {event.input_summary}
                      </td>

                      <td>{event.prediction}</td>

                      <td>
                        {(Number(event.confidence) * 100).toFixed(2)}%
                      </td>

                      <td>
                        <span
                          className={
                            event.action === "BLOCKED"
                              ? "monitor-action blocked"
                              : "monitor-action allowed"
                          }
                        >
                          {event.action}
                        </span>
                      </td>

                    </tr>
                  ))}
                </tbody>

              </table>

            </div>
          )}

        </section>


        {/* ====================================================
            FEATURES
        ==================================================== */}

        <section className="features-grid">

          <div className="feature-card">

            <div className="feature-icon">
              🧠
            </div>

            <h3>
              Integrated Gradients
            </h3>

            <p>
              Identifies important tokens that influenced
              the Transformer prediction.
            </p>

            <span className="tag">
              Token-Level Explanation
            </span>

          </div>


          <div className="feature-card">

            <div className="feature-icon">
              🔥
            </div>

            <h3>
              Attention Analysis
            </h3>

            <p>
              Visualizes attention weights to understand
              how the Transformer focuses on query tokens.
            </p>

            <span className="tag">
              Attention Heatmap
            </span>

          </div>


          <div className="feature-card">

            <div className="feature-icon">
              🧪
            </div>

            <h3>
              Robustness Testing
            </h3>

            <p>
              Tests model behavior against whitespace,
              case and comment variations.
            </p>

            <span className="tag">
              98% Robustness Accuracy
            </span>

          </div>

        </section>


        {/* ====================================================
            MODEL INFORMATION
        ==================================================== */}

        <section className="model-card">

          <h2>
            🤖 Model Information
          </h2>


          <div className="model-grid">

            <div>

              <span>
                Architecture
              </span>

              <strong>
                DistilBERT
              </strong>

            </div>


            <div>

              <span>
                Task
              </span>

              <strong>
                Binary Classification
              </strong>

            </div>


            <div>

              <span>
                Training Samples
              </span>

              <strong>
                14,400
              </strong>

            </div>


            <div>

              <span>
                Test Samples
              </span>

              <strong>
                3,000
              </strong>

            </div>


            <div>

              <span>
                Explainability
              </span>

              <strong>
                Integrated Gradients
              </strong>

            </div>


            <div>

              <span>
                Attention
              </span>

              <strong>
                Transformer Attention
              </strong>

            </div>

          </div>

        </section>

      </main>


      {/* ======================================================
          FOOTER
      ====================================================== */}

      <footer>

        <p>
          Transformer-Based Explainable AI Framework
          for Robust SQL Injection Detection
        </p>

      </footer>

    </div>
  );
}

export default App;