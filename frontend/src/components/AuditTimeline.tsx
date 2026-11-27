import type { AuditEvent } from "../api/types";

export function AuditTimeline({ events }: { events: AuditEvent[] }) {
  if (!events.length) return <p className="muted">No review events recorded.</p>;
  return (
    <ol className="timeline">
      {events.map((event) => (
        <li key={event.id}>
          <strong>{event.action} by {event.actor}</strong>
          <p>{event.comment || "No comment provided."}</p>
          <time>{new Date(event.created_at).toLocaleString()}</time>
        </li>
      ))}
    </ol>
  );
}

