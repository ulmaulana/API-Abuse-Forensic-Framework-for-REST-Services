import {
  Activity,
  ClipboardList,
  GitBranch,
  FileText,
  Gauge,
  KeyRound,
  Network,
  Radar,
  ShieldAlert,
} from "lucide-react";

export const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: Gauge },
  { id: "simulation", label: "Simulation", icon: Radar },
  { id: "correlation", label: "Correlation Graph", icon: Network },
  { id: "timeline", label: "Forensic Timeline", icon: GitBranch },
  { id: "investigation", label: "Investigation", icon: ShieldAlert },
  { id: "access-logs", label: "Access Logs", icon: ClipboardList },
  { id: "jwt-claims", label: "JWT Claims", icon: KeyRound },
  { id: "sequence-analysis", label: "Sequence", icon: Activity },
  { id: "detections", label: "Detections", icon: ShieldAlert },
  { id: "reports", label: "Reports", icon: FileText },
];
