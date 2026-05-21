import { useEffect, useMemo, useState } from "react";
import { api } from "./api/client";
import { Shell } from "./components/Shell";
import { AccessLogs } from "./pages/AccessLogs";
import { CorrelationGraph } from "./pages/CorrelationGraph";
import { Dashboard } from "./pages/Dashboard";
import { Detections } from "./pages/Detections";
import { ForensicTimeline } from "./pages/ForensicTimeline";
import { Investigation } from "./pages/Investigation";
import { JwtClaims } from "./pages/JwtClaims";
import { Reports } from "./pages/Reports";
import { SequenceAnalysis } from "./pages/SequenceAnalysis";
import { Simulation } from "./pages/Simulation";
import { NAV_ITEMS } from "./data/navigation";
import { caseKey } from "./utils/filters";

const VALID_PAGE_IDS = new Set(NAV_ITEMS.map((item) => item.id));
const SIMULATION_REVEAL_DELAY_MS = 1400;

function wait(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function getInitialPage() {
  const hashPage = window.location.hash.replace("#", "");
  return VALID_PAGE_IDS.has(hashPage) ? hashPage : "dashboard";
}

export default function App() {
  const [activePage, setActivePage] = useState(getInitialPage);
  const [health, setHealth] = useState("checking");
  const [dashboardAnalytics, setDashboardAnalytics] = useState(null);
  const [fullAnalytics, setFullAnalytics] = useState(null);
  const [correlation, setCorrelation] = useState(null);
  const [timeline, setTimeline] = useState(null);
  const [cases, setCases] = useState([]);
  const [scenarios, setScenarios] = useState([]);
  const [scenarioTemplates, setScenarioTemplates] = useState({});
  const [simulation, setSimulation] = useState(null);
  const [reports, setReports] = useState([]);
  const [selectedReport, setSelectedReport] = useState(null);
  const [loadingSimulation, setLoadingSimulation] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    refreshAll();
  }, []);

  useEffect(() => {
    if (window.location.hash.replace("#", "") !== activePage) {
      window.history.replaceState(null, "", `#${activePage}`);
    }
  }, [activePage]);

  const predictionRows = useMemo(() => fullAnalytics?.prediction_rows || [], [fullAnalytics]);
  const datasetRows = useMemo(() => fullAnalytics?.dataset_rows || [], [fullAnalytics]);
  const sampleRows = useMemo(() => datasetRows.slice(0, 500), [datasetRows]);
  const caseMap = useMemo(() => new Map(cases.map((item) => [item.case_id, item])), [cases]);

  async function refreshAll() {
    setError("");
    try {
      const [healthResult, scenarioResult, reportResult, dashboard, graph, timelineResult, caseResult, liveResult] =
        await Promise.all([
          api.health(),
          api.scenarios(),
          api.listReports(),
          api.analyticsDashboard(),
          api.analyticsCorrelation(),
          api.analyticsTimeline(),
          api.listCases(),
          api.liveSimulation(),
        ]);
      setHealth(healthResult.status);
      setScenarios(scenarioResult.scenarios || []);
      setScenarioTemplates(scenarioResult.templates || {});
      setReports(reportResult.reports || []);
      setDashboardAnalytics(dashboard);
      setCorrelation(graph);
      setTimeline(timelineResult);
      setCases(caseResult.cases || []);
      const latest = liveResult.events?.[0];
      setSimulation(latest ? { scenario: latest.scenario, event: latest.event, result: latest.result } : null);
      api.analyticsFull().then(setFullAnalytics).catch((err) => setError(`Full dataset load failed: ${err.message}`));
    } catch (err) {
      setHealth("offline");
      setError(err.message);
    }
  }

  async function runSimulation(scenario, overrides) {
    setLoadingSimulation(true);
    setError("");
    setActivePage("simulation");
    try {
      const [payload] = await Promise.all([api.runSimulation(scenario, overrides), wait(SIMULATION_REVEAL_DELAY_MS)]);
      setSimulation(payload);
      await refreshEventAnalytics();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingSimulation(false);
    }
  }

  async function refreshEventAnalytics() {
    const [dashboard, graph, timelineResult, full] = await Promise.all([
      api.analyticsDashboard(),
      api.analyticsCorrelation(),
      api.analyticsTimeline(),
      api.analyticsFull(),
    ]);
    setDashboardAnalytics(dashboard);
    setCorrelation(graph);
    setTimeline(timelineResult);
    setFullAnalytics(full);
  }

  async function resetSimulationData() {
    setError("");
    try {
      await api.resetSimulation();
      setSimulation(null);
      setDashboardAnalytics(null);
      setFullAnalytics({ dataset_rows: [], prediction_rows: [], meta: { source: "live_simulation" } });
      setCorrelation(null);
      setTimeline(null);
      await refreshEventAnalytics();
    } catch (err) {
      setError(err.message);
    }
  }

  async function selectReport(report) {
    setError("");
    if (report.type === "png") {
      setSelectedReport(report);
      return;
    }
    try {
      const payload = await api.readReport(report.name);
      setSelectedReport(payload);
    } catch (err) {
      setError(err.message);
    }
  }

  async function saveCase(payload) {
    setError("");
    try {
      const response = await api.saveCase({ ...payload, case_id: caseKey(payload.event) });
      setCases((current) => {
        const next = current.filter((item) => item.case_id !== response.case.case_id);
        return [...next, response.case];
      });
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <Shell activePage={activePage} onNavigate={setActivePage} health={health}>
      {error ? <div className="mb-6 rounded-lg border border-coral/30 bg-coral/10 p-4 text-sm text-coral">{error}</div> : null}
      {activePage === "dashboard" ? <Dashboard analytics={dashboardAnalytics} recent={predictionRows} /> : null}
      {activePage === "correlation" ? <CorrelationGraph graph={correlation} /> : null}
      {activePage === "timeline" ? (
        <ForensicTimeline events={timeline?.events || []} caseMap={caseMap} onSaveCase={saveCase} />
      ) : null}
      {activePage === "investigation" ? <Investigation rows={predictionRows} cases={cases} onSaveCase={saveCase} /> : null}
      {activePage === "simulation" ? (
        <Simulation
          scenarios={scenarios}
          scenarioTemplates={scenarioTemplates}
          simulation={simulation}
          onRun={runSimulation}
          onReset={resetSimulationData}
          isLoading={loadingSimulation}
        />
      ) : null}
      {activePage === "access-logs" ? <AccessLogs rows={sampleRows} /> : null}
      {activePage === "jwt-claims" ? <JwtClaims rows={sampleRows} /> : null}
      {activePage === "sequence-analysis" ? <SequenceAnalysis rows={sampleRows} /> : null}
      {activePage === "detections" ? <Detections simulation={simulation} recent={predictionRows} /> : null}
      {activePage === "reports" ? (
        <Reports reports={reports} selectedReport={selectedReport} onSelectReport={selectReport} onRefresh={refreshAll} />
      ) : null}
    </Shell>
  );
}
