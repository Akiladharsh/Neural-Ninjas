import { Badge } from "./ui/Badge";
import type { Severity } from "../api/types";

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <Badge tone={severity}>{severity}</Badge>;
}

