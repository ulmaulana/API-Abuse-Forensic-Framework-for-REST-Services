import { ChevronDown, Info, KeyRound, Loader2, Play, Radar, RotateCcw, Route, ScrollText } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { DetailGrid } from "../components/DetailGrid";
import { DetectionPanel } from "../components/DetectionPanel";

const EMPTY_OVERRIDES = {
  http_method: "GET",
  endpoint_template: "",
  status_code: "",
  source_ip: "",
  jwt_claims: {
    sub: "",
    role: "",
    jti: "",
  },
  jwt_valid: "",
  jwt_error_reason: "",
  expected_role: "",
  actual_role: "",
  object_id_accessed: "",
  object_owner_id: "",
  request_rate_per_minute: "",
  sequence_pattern: "",
};

const SCENARIO_DETAILS = {
  normal: {
    title: "Aktivitas normal",
    summary: "Request sah dari pengguna atau service yang tidak menunjukkan bukti penyalahgunaan API.",
    why: "Skenario ini menjadi baseline agar model dapat membedakan trafik wajar dari trafik abuse.",
    signals: ["Status response sukses", "JWT valid jika endpoint membutuhkan autentikasi", "Role sesuai dengan fungsi endpoint", "Request rate dan urutan endpoint masih wajar"],
    action: "Lanjutkan monitoring tanpa eskalasi.",
  },
  failed_authentication: {
    title: "Gagal autentikasi",
    summary: "Percobaan login gagal karena kredensial atau proses autentikasi tidak berhasil.",
    why: "Event ini penting untuk mendeteksi brute force awal atau percobaan akses akun yang tidak sah.",
    signals: ["Endpoint login diakses", "Status HTTP 401", "JWT valid tidak tersedia", "Authorization result bernilai denied"],
    action: "Pantau frekuensi login gagal dan pertimbangkan throttling akun atau IP.",
  },
  expired_token_usage: {
    title: "Penggunaan token kedaluwarsa",
    summary: "Request memakai JWT yang sudah melewati masa berlaku tetapi masih digunakan untuk mengakses API.",
    why: "Token expired yang terus dipakai dapat menandakan client bermasalah, session hijacking lama, atau mekanisme refresh token yang tidak benar.",
    signals: ["JWT tersedia tetapi tidak valid", "Alasan error mengarah ke expired token", "Status HTTP 401", "Endpoint membutuhkan token valid"],
    action: "Tolak token expired dan periksa alur refresh token.",
  },
  invalid_token_usage: {
    title: "Penggunaan token tidak valid",
    summary: "Request membawa JWT malformed atau token yang tidak bisa diproses oleh sistem.",
    why: "Token tidak valid dapat berasal dari client rusak, percobaan bypass autentikasi, atau probing terhadap mekanisme JWT.",
    signals: ["JWT tidak valid", "jwt_error_reason seperti malformed_token", "Status HTTP 401", "Authorization result bernilai denied"],
    action: "Blokir token malformed dan audit sumber request.",
  },
  jwt_tampering: {
    title: "Manipulasi JWT",
    summary: "Payload atau signature JWT dimodifikasi, misalnya actor mencoba mengubah role menjadi admin.",
    why: "Signature yang tidak valid pada endpoint sensitif adalah indikator kuat percobaan manipulasi identitas atau privilege.",
    signals: ["JWT ada tetapi signature tidak valid", "jwt_error_reason mengarah ke signature invalid", "Endpoint sensitif atau admin diakses", "Request ditolak dengan 401 atau 403"],
    action: "Investigasi integritas token dan rotasi kredensial jika diperlukan.",
  },
  jwt_replay: {
    title: "JWT replay",
    summary: "JWT yang sama digunakan ulang dari konteks berbeda seperti IP atau User-Agent lain.",
    why: "Token yang valid secara kriptografis tetap berisiko jika dipakai ulang dari sumber yang tidak sesuai dengan sesi awal.",
    signals: ["jwt_jti sama", "Source IP atau User-Agent berubah", "Token masih valid", "Korelasi sequence menunjukkan konteks akses berbeda"],
    action: "Korelasi penggunaan token, lalu revoke token jika replay terkonfirmasi.",
  },
  bola_idor: {
    title: "BOLA / IDOR",
    summary: "Actor mengakses object milik user lain, misalnya order atau invoice yang owner-nya berbeda.",
    why: "Kasus ini menunjukkan kelemahan object-level authorization karena API tidak cukup memeriksa kepemilikan data.",
    signals: ["jwt_sub berbeda dari object_owner_id", "is_cross_user_object_access bernilai true", "Endpoint object seperti order atau invoice diakses", "Object dapat terbaca atau diproses"],
    action: "Audit kontrol otorisasi object dan cek akses silang antar-user.",
  },
  bfla: {
    title: "BFLA",
    summary: "User dengan role rendah mencoba mengakses fungsi admin atau staff.",
    why: "Kasus ini menunjukkan kelemahan function-level authorization karena endpoint sensitif diuji oleh role yang tidak berhak.",
    signals: ["Endpoint admin diakses", "actual_role berbeda dari expected_role", "Status HTTP 401 atau 403", "Authorization result bernilai denied"],
    action: "Investigasi akses berulang ke endpoint admin dari actor tersebut.",
  },
  rate_limit_abuse: {
    title: "Penyalahgunaan rate limit",
    summary: "Actor mengirim request berulang dengan frekuensi tinggi ke endpoint tertentu.",
    why: "Satu request bisa terlihat normal, tetapi sequence dengan request rate tinggi dapat mengindikasikan otomasi atau abuse.",
    signals: ["request_rate_per_minute tinggi", "Endpoint sama diakses berulang", "delta_time_from_previous sangat kecil", "sequence_index meningkat cepat"],
    action: "Terapkan rate limiting dan review burst traffic dari actor.",
  },
  endpoint_enumeration: {
    title: "Endpoint enumeration",
    summary: "Actor mencoba banyak ID object secara berurutan untuk menemukan resource yang valid.",
    why: "Pola ini umum pada probing API, terutama saat attacker menebak order_id, invoice_id, atau resource identifier lain.",
    signals: ["Banyak endpoint object berpola mirip", "Status 404 sering muncul", "ID object berubah berurutan", "Request rate relatif tinggi"],
    action: "Blokir pola enumerasi dan perkuat validasi authorization pada endpoint object.",
  },
  mass_assignment: {
    title: "Mass assignment",
    summary: "Request mencoba mengirim field sensitif yang tidak seharusnya bisa diubah oleh client.",
    why: "Jika server menerima field berlebih seperti role atau privilege, actor bisa mencoba mengubah hak akses lewat payload biasa.",
    signals: ["Method PUT atau PATCH", "Endpoint update profile/user", "abuse_subcategory mengarah ke mass assignment", "Authorization result dapat bernilai denied atau allowed tergantung kontrol server"],
    action: "Gunakan allowlist field di server dan audit payload update.",
  },
  privilege_escalation_attempt: {
    title: "Percobaan eskalasi privilege",
    summary: "Actor role rendah mencoba melakukan aksi yang membutuhkan privilege lebih tinggi.",
    why: "Skenario ini menguji apakah endpoint sensitif benar-benar membatasi operasi admin/staff.",
    signals: ["Role aktual lebih rendah dari role yang dibutuhkan", "Endpoint atau method bersifat privileged", "Status HTTP 401 atau 403", "Authorization result bernilai denied"],
    action: "Review authorization check untuk operasi privileged.",
  },
  suspicious_request_sequence: {
    title: "Urutan request mencurigakan",
    summary: "Urutan endpoint dalam satu sesi membentuk pola tidak wajar walaupun beberapa request individual tampak biasa.",
    why: "Analisis sequence membantu menemukan abuse yang tidak terlihat jika setiap request dinilai secara terpisah.",
    signals: ["sequence_pattern berpindah dari profile ke object lalu admin", "Request rate tinggi", "Actor sama melakukan banyak aksi", "Transisi endpoint tidak lazim"],
    action: "Review timeline actor dan validasi konteks sesi.",
  },
  data_exfiltration_pattern: {
    title: "Pola eksfiltrasi data",
    summary: "Actor mengakses banyak object data seperti invoice atau order dalam waktu singkat.",
    why: "Akses berulang ke banyak object sensitif dapat menunjukkan percobaan pengambilan data massal.",
    signals: ["Banyak endpoint invoice/order diakses", "request_rate_per_minute tinggi", "sequence_index besar", "Object endpoint muncul berulang dalam sequence"],
    action: "Investigasi akses data berulang dan pertimbangkan revoke session.",
  },
};

export function Simulation({ scenarios, scenarioTemplates = {}, simulation, onRun, onReset, isLoading }) {
  const [scenario, setScenario] = useState("bfla");
  const [overrides, setOverrides] = useState(() => buildOverridesFromTemplate(scenarioTemplates.bfla));
  const [infoOpen, setInfoOpen] = useState(false);

  useEffect(() => {
    if (scenarios?.length && !scenarios.includes(scenario)) {
      const nextScenario = scenarios[0];
      setScenario(nextScenario);
      setOverrides(buildOverridesFromTemplate(scenarioTemplates[nextScenario]));
    }
  }, [scenarios, scenario]);

  useEffect(() => {
    setOverrides(buildOverridesFromTemplate(scenarioTemplates[scenario]));
    setInfoOpen(false);
  }, [scenario, scenarioTemplates]);

  const event = simulation?.event;
  const result = simulation?.result;
  const cleanOverrides = useMemo(() => pruneEmpty(overrides), [overrides]);
  const scenarioInfo = SCENARIO_DETAILS[scenario] || SCENARIO_DETAILS.normal;

  const setField = (key, value) => {
    setOverrides((current) => ({ ...current, [key]: value }));
  };

  const setJwtField = (key, value) => {
    setOverrides((current) => ({
      ...current,
      jwt_claims: { ...current.jwt_claims, [key]: value },
    }));
  };

  const selectScenario = (value) => {
    setScenario(value);
    setOverrides(buildOverridesFromTemplate(scenarioTemplates[value]));
  };

  const resetScenario = () => {
    setOverrides(buildOverridesFromTemplate(scenarioTemplates[scenario]));
    onReset?.();
  };

  return (
    <div className="grid gap-5 2xl:grid-cols-[minmax(560px,0.82fr)_minmax(520px,1fr)]">
      <section className="panel p-4 lg:p-5">
        <div className="space-y-4">
          <div>
            <h2 className="text-lg font-bold">API Abuse Simulation</h2>
            <p className="mt-1 text-sm text-muted">
              Select a scenario, adjust key fields, then run detection through the FastAPI backend.
            </p>
          </div>

          <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_auto_auto] md:items-end">
            <label className="block min-w-0">
              <span className="field-label">Scenario</span>
              <select className="input mt-1 w-full" value={scenario} onChange={(event) => selectScenario(event.target.value)}>
                {(scenarios || []).map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </label>

            <button className="btn-primary w-full md:w-auto" type="button" onClick={() => onRun(scenario, cleanOverrides)} disabled={isLoading}>
              {isLoading ? <Loader2 size={17} className="animate-spin" /> : <Play size={17} />}
              {isLoading ? "Running" : "Run Simulation"}
            </button>
            <button className="btn-secondary w-full md:w-auto" type="button" onClick={resetScenario}>
              <RotateCcw size={17} />
              Reset
            </button>
          </div>
        </div>

        <div className="mt-4">
          <div className="grid gap-3 md:grid-cols-2">
            <Field label="HTTP method" value={overrides.http_method} onChange={(value) => setField("http_method", value)} />
            <Field label="Endpoint template" value={overrides.endpoint_template} onChange={(value) => setField("endpoint_template", value)} />
            <Field label="Status code" value={overrides.status_code} onChange={(value) => setField("status_code", value)} />
            <Field label="Source IP" value={overrides.source_ip} onChange={(value) => setField("source_ip", value)} />
            <Field label="JWT subject" value={overrides.jwt_claims.sub} onChange={(value) => setJwtField("sub", value)} />
            <Field label="JWT role" value={overrides.jwt_claims.role} onChange={(value) => setJwtField("role", value)} />
            <Field label="JWT JTI" value={overrides.jwt_claims.jti} onChange={(value) => setJwtField("jti", value)} />
            <Field label="JWT valid" value={overrides.jwt_valid} onChange={(value) => setField("jwt_valid", value)} placeholder="true / false" />
            <Field label="JWT error reason" value={overrides.jwt_error_reason} onChange={(value) => setField("jwt_error_reason", value)} />
            <Field label="Expected role" value={overrides.expected_role} onChange={(value) => setField("expected_role", value)} />
            <Field label="Actual role" value={overrides.actual_role} onChange={(value) => setField("actual_role", value)} />
            <Field label="Object accessed" value={overrides.object_id_accessed} onChange={(value) => setField("object_id_accessed", value)} />
            <Field label="Object owner" value={overrides.object_owner_id} onChange={(value) => setField("object_owner_id", value)} />
            <Field label="Request rate/min" value={overrides.request_rate_per_minute} onChange={(value) => setField("request_rate_per_minute", value)} />
            <Field label="Sequence pattern" value={overrides.sequence_pattern} onChange={(value) => setField("sequence_pattern", value)} />
          </div>
        </div>

        <div className="mt-5 border-t border-line pt-5">
          <h3 className="text-sm font-bold">Scenario Explanation</h3>
          <div className="mt-3 rounded-md border border-line bg-canvas p-4 text-sm">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="font-semibold text-ink">{scenarioInfo.title}</div>
                <div className="mt-1 text-muted">{scenarioInfo.summary}</div>
              </div>
              <ScenarioInfoToggle scenario={scenario} expanded={infoOpen} onToggle={() => setInfoOpen((value) => !value)} />
            </div>
            {infoOpen ? (
              <div className="mt-4 border-t border-line pt-4">
                <p className="text-muted">{scenarioInfo.why}</p>
                <p className="mt-3 font-semibold text-ink">Indikator utama:</p>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-muted">
                  {scenarioInfo.signals.map((signal) => (
                    <li key={signal}>{signal}</li>
                  ))}
                </ul>
                <p className="mt-3 font-semibold text-ink">Tindakan:</p>
                <p className="mt-1 text-muted">{scenarioInfo.action}</p>
              </div>
            ) : null}
          </div>
        </div>
      </section>

      <div className="space-y-6">
        {isLoading ? (
          <SimulationProgress scenarioTitle={scenarioInfo.title} />
        ) : (
          <>
            <DetectionPanel result={result} />
            {event ? (
              <div className="grid gap-4">
                <DetailGrid
                  title="Access Log"
                  rows={[
                    { label: "Timestamp", value: event.timestamp },
                    { label: "Source IP", value: event.source_ip },
                    { label: "Method", value: event.http_method },
                    { label: "Endpoint", value: event.endpoint_template },
                    { label: "Status", value: event.status_code },
                    { label: "Latency", value: `${event.latency_ms} ms` },
                  ]}
                />
                <DetailGrid
                  title="JWT Claim"
                  rows={[
                    { label: "Subject", value: event.jwt_claims?.sub },
                    { label: "Role", value: event.jwt_claims?.role || event.jwt_role },
                    { label: "JTI", value: event.jwt_claims?.jti },
                    { label: "Present", value: event.jwt_present },
                    { label: "Valid", value: event.jwt_valid },
                    { label: "Error", value: event.jwt_error_reason },
                  ]}
                />
                <DetailGrid
                  title="Request Sequence"
                  rows={[
                    { label: "Index", value: event.sequence_index },
                    { label: "Previous", value: event.previous_endpoint },
                    { label: "Current", value: event.endpoint_template },
                    { label: "Next", value: event.next_endpoint },
                    { label: "Rate/min", value: event.request_rate_per_minute },
                    { label: "Pattern", value: event.sequence_pattern },
                  ]}
                />
              </div>
            ) : null}
          </>
        )}
      </div>
    </div>
  );
}

function SimulationProgress({ scenarioTitle }) {
  const stages = [
    { label: "Access log", description: "Normalisasi request event", icon: ScrollText },
    { label: "JWT claim", description: "Validasi subject, role, dan token", icon: KeyRound },
    { label: "Sequence", description: "Korelasi pola endpoint", icon: Route },
  ];

  return (
    <section className="panel overflow-hidden p-6" aria-live="polite" aria-busy="true">
      <div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
        <div>
          <div className="text-sm font-semibold uppercase text-muted">Running Simulation</div>
          <h3 className="mt-1 text-2xl font-bold text-ink">{scenarioTitle}</h3>
          <p className="mt-2 max-w-xl text-sm leading-6 text-muted">
            Correlating access log, JWT claim, and request sequence before revealing the final verdict.
          </p>
        </div>
        <div className="relative flex h-20 w-20 shrink-0 items-center justify-center">
          <span className="absolute h-20 w-20 rounded-full border border-teal/20" />
          <span className="absolute h-16 w-16 animate-ping rounded-full bg-teal/10" />
          <span className="relative flex h-12 w-12 items-center justify-center rounded-full bg-teal text-white shadow-panel">
            <Radar size={24} />
          </span>
        </div>
      </div>

      <div className="mt-6 grid gap-3 md:grid-cols-3">
        {stages.map((stage, index) => {
          const Icon = stage.icon;
          return (
            <div key={stage.label} className="rounded-md border border-line bg-canvas p-4">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-teal/10 text-teal">
                  <Icon size={18} />
                </span>
                <div className="min-w-0">
                  <div className="text-sm font-bold text-ink">{stage.label}</div>
                  <div className="mt-0.5 text-xs text-muted">{stage.description}</div>
                </div>
              </div>
              <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-line">
                <div
                  className="h-full rounded-full bg-teal transition-all"
                  style={{
                    width: "100%",
                    animation: `simulation-progress 1.15s ease-in-out ${index * 160}ms infinite`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function ScenarioInfoToggle({ scenario, expanded, onToggle }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className="inline-flex h-8 shrink-0 items-center gap-1 rounded-full border border-teal/30 bg-teal/10 px-2 text-teal transition hover:bg-teal/15 focus:outline-none focus:ring-2 focus:ring-teal/40"
      aria-label={`Detail skenario ${scenario}`}
      aria-expanded={expanded}
    >
      <Info size={16} />
      <ChevronDown size={14} className={`transition-transform ${expanded ? "rotate-180" : ""}`} />
    </button>
  );
}

function Field({ label, value, onChange, placeholder = "" }) {
  return (
    <label className="block">
      <span className="field-label">{label}</span>
      <input className="input mt-1 w-full" value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function buildOverridesFromTemplate(template = {}) {
  return {
    ...EMPTY_OVERRIDES,
    http_method: toInputValue(template.http_method, EMPTY_OVERRIDES.http_method),
    endpoint_template: toInputValue(template.endpoint_template),
    status_code: toInputValue(template.status_code),
    source_ip: toInputValue(template.source_ip),
    jwt_claims: {
      sub: toInputValue(template.jwt_claims?.sub),
      role: toInputValue(template.jwt_claims?.role),
      jti: toInputValue(template.jwt_claims?.jti),
    },
    jwt_valid: toInputValue(template.jwt_valid),
    jwt_error_reason: toInputValue(template.jwt_error_reason),
    expected_role: toInputValue(template.expected_role),
    actual_role: toInputValue(template.actual_role),
    object_id_accessed: toInputValue(template.object_id_accessed),
    object_owner_id: toInputValue(template.object_owner_id),
    request_rate_per_minute: toInputValue(template.request_rate_per_minute),
    sequence_pattern: toInputValue(template.sequence_pattern),
  };
}

function toInputValue(value, fallback = "") {
  if (value === undefined || value === null) return fallback;
  return String(value);
}

function pruneEmpty(value) {
  if (Array.isArray(value)) return value.map(pruneEmpty);
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value)
        .map(([key, child]) => [key, pruneEmpty(child)])
        .filter(([, child]) => child !== "" && child !== undefined && child !== null),
    );
  }
  if (value === "true") return true;
  if (value === "false") return false;
  if (value !== "" && !Number.isNaN(Number(value)) && /^-?\d+(\.\d+)?$/.test(String(value))) {
    return Number(value);
  }
  return value;
}
